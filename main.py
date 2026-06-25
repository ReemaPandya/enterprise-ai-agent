from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from pydantic import BaseModel, Field, field_validator
from hr_llm import payslip_summary_with_llm, resume_match_with_llm
from agent import parse_question
from csv_store import (
    find_employee_by_id,
    find_employee_by_name_or_id,
    load_employees,
    load_users,
)
from payroll import generate_payslip
from permissions import (
    BASIC_FIELDS,
    can_access_employee_field,
    can_generate_payslip,
    can_schedule_interview,
)
from resume_matcher import (
    calculate_resume_match,
    extract_text_from_resume,
    schedule_resume_interview,
)


app = FastAPI(
    title="Enterprise AI HR Assistant",
    description="FastAPI + Gemini/LangChain assistant with employee lookup, RBAC, resume matching, and payslip generation.",
    version="2.0.0",
)


# ---------------------------------------------------------
# Request / Response Models for Original /ask API
# ---------------------------------------------------------

class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    requester_id: Optional[str] = Field(
        default="anonymous",
        description="ID of the user asking the question. Optional for challenge compatibility.",
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        cleaned = value.strip()

        blocked_terms = [
            "delete all",
            "drop table",
            "shutdown",
            "bypass security",
            "dump all salaries",
            "export all employees",
        ]

        if any(term in cleaned.lower() for term in blocked_terms):
            raise ValueError("This request is blocked by enterprise guardrails.")

        return cleaned


class AskResponse(BaseModel):
    answer: str
    intent: str
    allowed: bool
    action_taken: Optional[str] = None
    requester_id: Optional[str] = None
    target_employee: Optional[str] = None
    requested_field: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None
    source: Optional[str] = None
    llm_used: bool = False
    parser: str = "fallback"


# ---------------------------------------------------------
# Shared UI Styling
# ---------------------------------------------------------

APP_STYLE = """
<style>
    body {
        font-family: Arial, sans-serif;
        background: #f4f6f8;
        margin: 0;
        padding: 0;
        color: #111827;
    }

    .navbar {
        background: #111827;
        color: white;
        padding: 16px 32px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    .navbar a {
        color: white;
        text-decoration: none;
        margin-left: 18px;
        font-weight: bold;
    }

    .container {
        max-width: 900px;
        margin: 40px auto;
        background: white;
        padding: 32px;
        border-radius: 16px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.08);
    }

    .cards {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 24px;
        margin-top: 24px;
    }

    .card {
        border: 1px solid #e5e7eb;
        padding: 24px;
        border-radius: 14px;
        background: #f9fafb;
    }

    .card h2 {
        margin-top: 0;
    }

    .button-link, button {
        display: inline-block;
        margin-top: 18px;
        background: #2563eb;
        color: white;
        padding: 12px 18px;
        border: none;
        border-radius: 10px;
        font-size: 15px;
        text-decoration: none;
        cursor: pointer;
    }

    .button-link:hover, button:hover {
        background: #1d4ed8;
    }

    label {
        display: block;
        margin-top: 18px;
        font-weight: bold;
    }

    input, textarea, select {
        width: 100%;
        padding: 12px;
        margin-top: 8px;
        border-radius: 8px;
        border: 1px solid #d1d5db;
        font-size: 14px;
        box-sizing: border-box;
    }

    textarea {
        height: 180px;
    }

    .hint {
        color: #6b7280;
        font-size: 14px;
        line-height: 1.5;
    }

    .result {
        margin-top: 24px;
        padding: 20px;
        background: #111827;
        color: #e5e7eb;
        border-radius: 12px;
        white-space: pre-wrap;
        font-size: 15px;
    }
</style>
"""


def nav() -> str:
    return """
    <div class="navbar">
        <div><strong>Enterprise AI HR Assistant</strong></div>
        <div>
            <a href="/ui">Home</a>
            <a href="/ui/resume-match">Resume Match</a>
            <a href="/ui/payslip">Payslip</a>
            <a href="/docs">API Docs</a>
        </div>
    </div>
    """


# ---------------------------------------------------------
# Basic Routes
# ---------------------------------------------------------

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/ui")


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


# ---------------------------------------------------------
# UI Routes
# ---------------------------------------------------------

@app.get("/ui", response_class=HTMLResponse)
def ui_home() -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
    <title>Enterprise AI HR Assistant</title>
    {APP_STYLE}
</head>
<body>
    {nav()}

    <div class="container">
        <h1>Enterprise AI HR Assistant</h1>
        <p class="hint">
            This app extends the original employee-data assistant into HR workflows.
            It supports resume-to-JD matching, interview scheduling decisions, and demo payslip generation with RBAC checks.
        </p>

        <div class="cards">
            <div class="card">
                <h2>Resume Match</h2>
                <p class="hint">
                    Upload a resume, paste a job description, and get a simple decision:
                    schedule an interview or do not schedule.
                </p>
                <a class="button-link" href="/ui/resume-match">Open Resume Matcher</a>
            </div>

            <div class="card">
                <h2>Payslip Generator</h2>
                <p class="hint">
                    Generate a demo payslip summary with PF, professional tax, estimated monthly TDS, deductions, and net pay.
                </p>
                <a class="button-link" href="/ui/payslip">Open Payslip Generator</a>
            </div>
        </div>
    </div>
</body>
</html>
"""


@app.get("/ui/resume-match", response_class=HTMLResponse)
def resume_match_ui() -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
    <title>Resume Match</title>
    {APP_STYLE}
</head>
<body>
    {nav()}

    <div class="container">
        <h1>Resume Match and Interview Decision</h1>
        <p class="hint">
            Upload a resume and paste a job description. The backend calculates the match score internally.
            The UI only shows the final decision.
        </p>

        <form id="resumeForm">
            <label>Requester ID</label>
            <select name="requester_id">
                <option value="u4004">u4004 - Recruiter</option>
                <option value="u1001">u1001 - HR Admin</option>
                <option value="u3003">u3003 - Employee</option>
            </select>

            <label>Candidate Name</label>
            <input name="candidate_name" value="Riya Sharma" required>

            <label>Candidate Email</label>
            <input name="candidate_email" value="riya@example.com" required>

            <label>Job Title</label>
            <input name="job_title" value="Backend Engineer" required>

            <label>Upload Resume</label>
            <input type="file" name="resume" accept=".pdf,.docx,.txt" required>

            <label>Job Description</label>
            <textarea name="job_description" required>Backend Engineer role requiring Python, FastAPI, REST API development, PostgreSQL, Docker, AWS, Git, and 3 years of experience.</textarea>

            <button type="submit">Check Match</button>
        </form>

        <div id="resumeResult" class="result">Result will appear here.</div>
    </div>

    <script>
        document.getElementById("resumeForm").addEventListener("submit", async function(event) {{
            event.preventDefault();

            const formData = new FormData(event.target);

            const response = await fetch("/api/resume-match", {{
                method: "POST",
                body: formData
            }});

            const text = await response.text();
            document.getElementById("resumeResult").textContent = text;
        }});
    </script>
</body>
</html>
"""


@app.get("/ui/payslip", response_class=HTMLResponse)
def payslip_ui() -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
    <title>Payslip Generator</title>
    {APP_STYLE}
</head>
<body>
    {nav()}

    <div class="container">
        <h1>Payslip Generator</h1>
        <p class="hint">
            Generate a demo payslip summary. Access is restricted to HR admins or the employee themselves.
            Output is plain text, not JSON.
        </p>

        <form id="payslipForm">
            <label>Requester ID</label>
            <select name="requester_id">
                <option value="u1001">u1001 - HR Admin</option>
                <option value="u3003">u3003 - Employee</option>
                <option value="u2002">u2002 - Manager</option>
            </select>

            <label>Employee Name</label>
            <input name="employee_name" value="Ava Patel" required>

            <label>Month</label>
            <input name="month" value="June 2026" required>

            <button type="submit">Generate Payslip</button>
        </form>

        <div id="payslipResult" class="result">Payslip result will appear here.</div>
    </div>

    <script>
        document.getElementById("payslipForm").addEventListener("submit", async function(event) {{
            event.preventDefault();

            const formData = new FormData(event.target);

            const response = await fetch("/api/payslip", {{
                method: "POST",
                body: formData
            }});

            const text = await response.text();
            document.getElementById("payslipResult").textContent = text;
        }});
    </script>
</body>
</html>
"""


# ---------------------------------------------------------
# Original AI Challenge Endpoint: POST /ask
# ---------------------------------------------------------

@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    employees = load_employees()
    users = load_users()

    requester = users.get(payload.requester_id or "anonymous")
    employee_names = [employee["name"] for employee in employees]
    employee_ids = [employee["employee_id"] for employee in employees]

    parsed_result = parse_question(
        question=payload.question,
        employee_names=employee_names,
        employee_ids=employee_ids,
    )

    # Supports both versions:
    # 1. parse_question() returns ParsedQuestion
    # 2. parse_question() returns (ParsedQuestion, llm_used, parser)
    if isinstance(parsed_result, tuple):
        parsed, llm_used, parser = parsed_result
    else:
        parsed = parsed_result
        llm_used = False
        parser = "legacy_parser"

    if parsed.intent != "employee_lookup":
        return AskResponse(
            answer=(
                "I can help with employee information questions. "
                "Please ask about an employee's manager, department, location, status, salary, performance rating, or email."
            ),
            intent=parsed.intent,
            allowed=False,
            action_taken=None,
            requester_id=payload.requester_id,
            reason="Unsupported or unclear intent.",
            llm_used=llm_used,
            parser=parser,
        )

    if parsed.target_name == "self":
        if requester is None:
            return AskResponse(
                answer="I do not know who you are. Please provide a valid requester_id.",
                intent=parsed.intent,
                allowed=False,
                action_taken="permission_check",
                requester_id=payload.requester_id,
                requested_field=parsed.field,
                reason="Unknown requester.",
                llm_used=llm_used,
                parser=parser,
            )

        target_employee = find_employee_by_id(employees, requester["employee_id"])
    else:
        target_employee = find_employee_by_name_or_id(employees, parsed.target_name)

    if target_employee is None:
        return AskResponse(
            answer="I could not identify the target employee. Please provide the employee's full name or employee ID.",
            intent=parsed.intent,
            allowed=False,
            action_taken="employee_lookup",
            requester_id=payload.requester_id,
            requested_field=parsed.field,
            reason="Employee not found.",
            source="employees.csv",
            llm_used=llm_used,
            parser=parser,
        )

    allowed, reason = can_access_employee_field(
        requester=requester,
        target_employee=target_employee,
        field=parsed.field,
    )

    if not allowed:
        return AskResponse(
            answer=f"Access denied. You do not have permission to view '{parsed.field}' for {target_employee['name']}.",
            intent=parsed.intent,
            allowed=False,
            action_taken="permission_check",
            requester_id=payload.requester_id,
            target_employee=target_employee["name"],
            requested_field=parsed.field,
            reason=reason,
            source="employees.csv",
            llm_used=llm_used,
            parser=parser,
        )

    if parsed.field == "profile_summary":
        visible_data = {
            field: target_employee[field]
            for field in BASIC_FIELDS
            if field in target_employee
        }

        answer = (
            f"{target_employee['name']} works in {target_employee['department']}, "
            f"is based in {target_employee['location']}, reports to {target_employee['manager']}, "
            f"and currently has status: {target_employee['status']}."
        )
    else:
        visible_data = {
            "employee_id": target_employee["employee_id"],
            "name": target_employee["name"],
            parsed.field: target_employee[parsed.field],
        }

        answer = f"{target_employee['name']}'s {parsed.field} is {target_employee[parsed.field]}."

    return AskResponse(
        answer=answer,
        intent=parsed.intent,
        allowed=True,
        action_taken="employee_csv_lookup",
        requester_id=payload.requester_id,
        target_employee=target_employee["name"],
        requested_field=parsed.field,
        data=visible_data,
        reason=reason,
        source="employees.csv",
        llm_used=llm_used,
        parser=parser,
    )
@app.post("/api/payslip", response_class=PlainTextResponse)
async def generate_employee_payslip(
    requester_id: str = Form(...),
    employee_name: str = Form(...),
    month: str = Form(...),
):
    users = load_users()
    employees = load_employees()

    requester = users.get(requester_id)
    target_employee = find_employee_by_name_or_id(employees, employee_name)

    if target_employee is None:
        return "Payslip not generated. Employee not found."

    allowed, reason = can_generate_payslip(requester, target_employee)

    if not allowed:
        return "Payslip not generated. Access denied."

    payslip = generate_payslip(target_employee, month)

    llm_summary = payslip_summary_with_llm(payslip)

    if llm_summary is not None:
        print("Payslip summary generated using Gemini.")
        return llm_summary

    print("Payslip summary generated using fallback formatting.")

    return (
        f"Payslip generated for {payslip['employee_name']} for {payslip['month']}.\n\n"
        f"Gross Pay: ₹{payslip['earnings']['gross_monthly']}\n"
        f"Employee PF: ₹{payslip['deductions']['employee_pf']}\n"
        f"Professional Tax: ₹{payslip['deductions']['professional_tax']}\n"
        f"Estimated Monthly TDS: ₹{payslip['deductions']['estimated_monthly_tds']}\n"
        f"Total Deductions: ₹{payslip['deductions']['total_deductions']}\n"
        f"Net Pay: ₹{payslip['net_pay']}\n\n"
        f"Note: Demo payroll estimate only."
    )

# ---------------------------------------------------------
# Module 2: Resume Upload + JD Match + Interview Decision
# ---------------------------------------------------------

@app.post("/api/resume-match", response_class=PlainTextResponse)
async def match_resume(
    requester_id: str = Form(...),
    candidate_name: str = Form(...),
    candidate_email: str = Form(...),
    job_title: str = Form(...),
    job_description: str = Form(...),
    resume: UploadFile = File(...),
):
    users = load_users()
    requester = users.get(requester_id)

    allowed, reason = can_schedule_interview(requester)

    file_bytes = await resume.read()

    try:
        resume_text = extract_text_from_resume(
            filename=resume.filename or "",
            file_bytes=file_bytes,
        )
    except ValueError:
        return "Do not schedule an interview."

    # First try Gemini-based resume matching
    llm_decision = resume_match_with_llm(
        resume_text=resume_text,
        job_description=job_description,
    )

    if llm_decision is not None:
        match_score = llm_decision.match_score
        decision = llm_decision.decision
        print(f"Resume matcher used Gemini. Score: {match_score}, Decision: {decision}")
    else:
        # Fallback if Gemini key is missing or Gemini fails
        match = calculate_resume_match(
            resume_text=resume_text,
            job_description=job_description,
        )
        match_score = match["match_score"]
        decision = "schedule_interview" if match_score >= 80 else "do_not_schedule"
        print(f"Resume matcher used fallback parser. Score: {match_score}, Decision: {decision}")

    if decision == "schedule_interview" and allowed:
        schedule_resume_interview(
            candidate_name=candidate_name,
            candidate_email=candidate_email,
            job_title=job_title,
            match_score=match_score,
        )

        return "Schedule an interview."

    return "Do not schedule an interview."