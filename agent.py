from __future__ import annotations

import os
import re
from typing import List, Literal, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class ParsedQuestion(BaseModel):
    intent: Literal["employee_lookup", "unknown"] = Field(
        description="The user's intent."
    )
    target_name: Optional[str] = Field(
        default=None,
        description="Employee name or employee ID being asked about. Use 'self' for questions about myself.",
    )
    field: Literal[
        "profile_summary",
        "employee_id",
        "name",
        "department",
        "manager",
        "location",
        "status",
        "salary",
        "performance_rating",
        "personal_email",
        "unknown",
    ] = Field(
        description="The specific employee field requested."
    )


FIELD_KEYWORDS = {
    "manager": ["manager", "boss", "reports to"],
    "department": ["department", "team", "org"],
    "location": ["location", "based", "office", "city"],
    "status": ["status", "active", "leave"],
    "salary": ["salary", "pay", "compensation"],
    "performance_rating": ["performance", "rating", "review"],
    "personal_email": ["personal email", "email"],
    "employee_id": ["employee id", "id"],
}


def fallback_parse_question(
    question: str,
    employee_names: List[str],
    employee_ids: List[str],
) -> ParsedQuestion:
    """
    Deterministic fallback parser.

    This makes the demo reliable even if:
    - Gemini API key is missing
    - API quota is exhausted
    - network is down
    - model returns unexpected output
    """
    q = question.lower()

    employee_related_terms = [
        "employee",
        "manager",
        "department",
        "salary",
        "performance",
        "rating",
        "email",
        "location",
        "status",
        "ava",
        "noah",
        "mia",
        "my",
        "me",
    ]

    if not any(term in q for term in employee_related_terms):
        return ParsedQuestion(
            intent="unknown",
            target_name=None,
            field="unknown",
        )

    target_name = None

    if re.search(r"\b(my|me|myself)\b", q):
        target_name = "self"

    for employee_id in employee_ids:
        if employee_id.lower() in q:
            target_name = employee_id
            break

    if target_name is None:
        for name in employee_names:
            if name.lower() in q:
                target_name = name
                break

    if target_name is None:
        for name in employee_names:
            for part in name.lower().split():
                if re.search(rf"\b{re.escape(part)}\b", q):
                    target_name = name
                    break
            if target_name:
                break

    requested_field = "profile_summary"

    for field, keywords in FIELD_KEYWORDS.items():
        if any(keyword in q for keyword in keywords):
            requested_field = field
            break

    return ParsedQuestion(
        intent="employee_lookup",
        target_name=target_name,
        field=requested_field,
    )


def parse_question(
    question: str,
    employee_names: List[str],
    employee_ids: List[str],
) -> ParsedQuestion:
    """
    Gemini + LangChain parser.

    If GOOGLE_API_KEY exists, Gemini parses the natural-language question
    into structured data.

    If anything fails, the app falls back to deterministic parsing.
    """
    if not os.getenv("GOOGLE_API_KEY"):
        return fallback_parse_question(question, employee_names, employee_ids)

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            temperature=0,
        )

        structured_llm = llm.with_structured_output(ParsedQuestion)

        prompt = f"""
You are an enterprise assistant parser.

Your job is to convert a user question into structured data.

Return only structured data matching the schema.

Rules:
- Use intent = "employee_lookup" only when the user asks about employee data.
- Use intent = "unknown" if the question is not about employee data.
- If the user asks about themselves, use target_name = "self".
- If the user asks about salary, use field = "salary".
- If the user asks about manager, use field = "manager".
- If the user asks about department or team, use field = "department".
- If the user asks about location, office, or city, use field = "location".
- If the user asks about active/on leave status, use field = "status".
- If the user asks about performance or review, use field = "performance_rating".
- If the user asks about personal email, use field = "personal_email".
- If no specific field is requested, use field = "profile_summary".
- If unsure, use field = "unknown".

Known employee names:
{employee_names}

Known employee IDs:
{employee_ids}

User question:
{question}
"""

        return structured_llm.invoke(prompt)

    except Exception:
        return fallback_parse_question(question, employee_names, employee_ids)