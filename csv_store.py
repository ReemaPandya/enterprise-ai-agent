from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Optional


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def load_employees() -> List[Dict[str, str]]:
    with open(DATA_DIR / "employees.csv", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def load_users() -> Dict[str, Dict[str, str]]:
    with open(DATA_DIR / "users.csv", newline="", encoding="utf-8") as file:
        users = {}
        for row in csv.DictReader(file):
            row["direct_reports"] = [
                item.strip()
                for item in row.get("direct_reports", "").split(";")
                if item.strip()
            ]
            users[row["requester_id"]] = row
        return users


def find_employee_by_name_or_id(
    employees: List[Dict[str, str]],
    target: Optional[str],
) -> Optional[Dict[str, str]]:
    if not target:
        return None

    normalized_target = target.strip().lower()

    for employee in employees:
        if employee["employee_id"].lower() == normalized_target:
            return employee

    for employee in employees:
        if employee["name"].lower() == normalized_target:
            return employee

    # Light fallback: allow first-name or last-name matching for demo friendliness.
    for employee in employees:
        name_parts = employee["name"].lower().split()
        if normalized_target in name_parts:
            return employee

    return None


def find_employee_by_id(
    employees: List[Dict[str, str]],
    employee_id: str,
) -> Optional[Dict[str, str]]:
    for employee in employees:
        if employee["employee_id"] == employee_id:
            return employee
    return None