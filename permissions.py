from __future__ import annotations

from typing import Dict, Tuple


BASIC_FIELDS = {
    "employee_id",
    "name",
    "department",
    "manager",
    "location",
    "status",
}

SENSITIVE_FIELDS = {
    "salary",
    "performance_rating",
    "personal_email",
}

ALL_FIELDS = BASIC_FIELDS | SENSITIVE_FIELDS


def is_sensitive_field(field: str) -> bool:
    return field in SENSITIVE_FIELDS


def can_access_employee_field(
    requester: Dict[str, str] | None,
    target_employee: Dict[str, str],
    field: str,
) -> Tuple[bool, str]:
    if requester is None:
        return False, "Unknown requester. Please provide a valid requester_id."

    role = requester.get("role")
    requester_employee_id = requester.get("employee_id")
    target_employee_id = target_employee.get("employee_id")

    if field == "profile_summary":
        if role in {"hr_admin", "manager", "employee"}:
            return True, "Authenticated users can view basic employee profile information."
        return False, "Guests cannot access employee profile information."

    if field not in ALL_FIELDS:
        return False, f"Unsupported field requested: {field}"

    if field in BASIC_FIELDS:
        if role in {"hr_admin", "manager", "employee"}:
            return True, "Authenticated users can view basic employee fields."
        return False, "Guests cannot access employee information."

    if field in SENSITIVE_FIELDS:
        if role == "hr_admin":
            return True, "HR admins can access sensitive employee fields."

        if role == "manager" and target_employee_id in requester.get("direct_reports", []):
            return True, "Managers can access sensitive fields for direct reports."

        if role == "employee" and requester_employee_id == target_employee_id:
            return True, "Employees can access their own sensitive fields."

        return False, f"Access denied. Your role '{role}' cannot access '{field}' for this employee."

    return False, "Access denied."

def can_schedule_interview(requester: dict | None) -> tuple[bool, str]:
    if requester is None:
        return False, "Unknown requester."

    if requester.get("role") in {"hr_admin", "recruiter"}:
        return True, "HR admins and recruiters can schedule interviews."

    return False, "Access denied. Only HR admins or recruiters can schedule interviews."

def can_generate_payslip(
    requester: dict | None,
    target_employee: dict,
) -> tuple[bool, str]:
    if requester is None:
        return False, "Unknown requester."

    if requester.get("role") == "hr_admin":
        return True, "HR admins can generate employee payslips."

    if (
        requester.get("role") == "employee"
        and requester.get("employee_id") == target_employee.get("employee_id")
    ):
        return True, "Employees can generate their own payslip."

    return False, "Access denied. Only HR admins or the employee themselves can generate this payslip."