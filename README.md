# Enterprise AI HR Assistant

This project is a FastAPI-based AI HR assistant that demonstrates how an enterprise system can use an LLM while still keeping sensitive business logic controlled by backend guardrails. The application uses LangChain and Gemini for natural-language understanding and text generation, CSV files as mock enterprise data sources, and role-based access control to restrict sensitive operations.

The assistant started as a simple `/ask` API for secure employee information lookup and was extended into two HR workflows: resume-to-job-description matching with interview scheduling decisions, and payslip generation with payroll deductions. The goal of the project is to show an end-to-end AI-powered business assistant that can process user requests, interact with business data, perform actions, and return safe, meaningful responses.

## Key Features

* FastAPI backend with clean API routes and Swagger documentation.
* LangChain + Gemini integration for LLM-powered parsing and response generation.
* CSV-backed mock enterprise data for employees, users, resumes, and interview records.
* Role-based access control for sensitive employee and HR operations.
* Resume upload and job description matching workflow.
* Interview scheduling decision based on candidate-job match score.
* Payslip generation workflow with gross pay, PF, professional tax, estimated TDS, total deductions, and net pay.
* Simple browser-based UI for navigating workflows.
* Fallback logic so the application can still work even if Gemini is unavailable.

## Workflows

### 1. Secure Employee Lookup

The original workflow allows a user to ask employee-related questions through the `/ask` endpoint. Gemini parses the natural-language question into structured fields such as employee name, requested field, and intent. Before returning data, the backend checks the requester’s role and determines whether the requested field is basic or sensitive.

For example, a user can ask for an employee’s manager or department, but sensitive fields such as salary, performance rating, or personal email are only returned if the requester has permission.

### 2. Resume Match and Interview Decision

The resume matching workflow allows a recruiter or HR admin to upload a resume and paste a job description. The system extracts resume text, compares it against the job description, calculates a match score, and returns a simple decision: schedule an interview or do not schedule an interview.

If the candidate meets the matching threshold and the requester is authorized, the system records the interview scheduling action. The UI intentionally shows only the final decision to keep the output clean and business-friendly.

### 3. Payslip Generation

The payslip workflow allows an HR admin or the employee themselves to generate a demo payslip. The backend calculates gross pay, employee PF, professional tax, estimated monthly TDS, total deductions, and net pay from employee CSV data.

Gemini is used to generate a clean plain-text payslip summary from the calculated payroll values. The actual calculations and permission checks remain deterministic in Python, which keeps sensitive payroll behavior predictable and auditable.

## Architecture

```text
User / UI
   |
   v
FastAPI Routes
   |
   v
LangChain + Gemini
   |
   v
Intent Parsing / Summary Generation
   |
   v
RBAC Permission Checks
   |
   v
CSV Data Access
   |
   v
Business Workflow Response
```

## Technology Stack

* Python
* FastAPI
* LangChain
* Gemini API
* Pydantic
* CSV files as mock data storage
* HTML, CSS, and JavaScript for the simple UI

## Main Routes

```text
GET  /ui
GET  /ui/resume-match
GET  /ui/payslip
POST /ask
POST /api/resume-match
POST /api/payslip
```

## Engineering Improvements

The main engineering improvement is request validation and RBAC guardrails. The LLM is used for understanding user intent and generating readable summaries, but it does not directly decide whether sensitive data should be returned. Access decisions are handled by deterministic backend permission logic.

This makes the system safer for enterprise use because sensitive operations such as viewing salary, generating payslips, or scheduling interviews require the correct requester role.

## Tradeoffs

CSV files were used instead of a real database to keep the project lightweight, easy to inspect, and simple to demo. In production, this data layer would be replaced with Postgres, Workday, Salesforce, or another internal enterprise system.

The resume matching workflow uses a simple scoring approach and LLM support instead of a full semantic ranking system. This makes the decision easier to explain, but a production system could improve accuracy using embeddings, vector search, and deeper candidate-job analysis.

For payroll, the project uses a simplified demo calculation. Real payroll systems require official tax validation, employee declarations, exemptions, state-specific rules, audit logs, and integration with payroll providers.

## Running the Project

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
GOOGLE_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Run the app:

```bash
uvicorn main:app --reload
```

Open the UI:

```text
http://127.0.0.1:8000/ui
```

Open API documentation:

```text
http://127.0.0.1:8000/docs
```

## Note

This project is a demo implementation built for an AI Solutions Engineer challenge. Payroll, resume screening, and access-control logic are simplified for demonstration purposes and should be extended with production-grade security, audit logging, compliance checks, and enterprise data integrations before real-world use.
