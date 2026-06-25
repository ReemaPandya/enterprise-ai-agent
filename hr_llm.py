from __future__ import annotations

import json
import os
from typing import Any, Dict, Literal, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class ResumeLLMDecision(BaseModel):
    match_score: float = Field(description="Resume to JD match score from 0 to 100.")
    decision: Literal["schedule_interview", "do_not_schedule"] = Field(
        description="Schedule only if match_score is at least 80."
    )


class PayslipLLMSummary(BaseModel):
    summary: str = Field(
        description="Plain text payslip summary using only the provided payroll numbers."
    )


def get_gemini_llm():
    if not os.getenv("GOOGLE_API_KEY"):
        return None

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            temperature=0,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
        )
    except Exception as error:
        print(f"Could not initialize Gemini: {error}")
        return None


def resume_match_with_llm(
    resume_text: str,
    job_description: str,
) -> Optional[ResumeLLMDecision]:
    llm = get_gemini_llm()

    if llm is None:
        return None

    try:
        structured_llm = llm.with_structured_output(ResumeLLMDecision)

        prompt = f"""
You are an HR resume screening assistant.

Compare the resume against the job description and return a structured hiring-screen decision.

Scoring rules:
- 70% weight for required skills match.
- 20% weight for years of experience match.
- 10% weight for relevant keyword/context overlap.
- If match_score >= 80, decision must be "schedule_interview".
- If match_score < 80, decision must be "do_not_schedule".

Return only structured output.

Resume:
{resume_text}

Job Description:
{job_description}
"""

        return structured_llm.invoke(prompt)

    except Exception as error:
        print(f"Gemini resume match failed. Falling back. Error: {error}")
        return None


def payslip_summary_with_llm(
    payslip: Dict[str, Any],
) -> Optional[str]:
    llm = get_gemini_llm()

    if llm is None:
        return None

    try:
        structured_llm = llm.with_structured_output(PayslipLLMSummary)

        prompt = f"""
You are a payroll assistant.

Create a short plain-text payslip summary using only the numbers provided below.

Rules:
- Do not invent new deductions.
- Do not add new tax rules.
- Do not change any amount.
- Do not return JSON.
- Keep the output clean and readable.

Payroll data:
{json.dumps(payslip, indent=2)}
"""

        result = structured_llm.invoke(prompt)
        return result.summary

    except Exception as error:
        print(f"Gemini payslip summary failed. Falling back. Error: {error}")
        return None