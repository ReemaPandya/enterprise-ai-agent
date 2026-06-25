from __future__ import annotations

from typing import Dict, Any


STANDARD_DEDUCTION_NEW_REGIME = 75000

# AY 2026-27 new regime slabs.
# Source: Income Tax Department slabs for AY 2026-27.
NEW_REGIME_SLABS = [
    (400000, 0.00),
    (800000, 0.05),
    (1200000, 0.10),
    (1600000, 0.15),
    (2000000, 0.20),
    (2400000, 0.25),
    (float("inf"), 0.30),
]


def calculate_new_regime_tax(taxable_income: float) -> float:
    """
    Simplified new-regime income tax calculator for demo.
    Excludes complex cases like surcharge marginal relief and special-rate income.
    """
    if taxable_income <= 0:
        return 0

    previous_limit = 0
    tax = 0

    for upper_limit, rate in NEW_REGIME_SLABS:
        if taxable_income > previous_limit:
            slab_amount = min(taxable_income, upper_limit) - previous_limit
            tax += slab_amount * rate
            previous_limit = upper_limit
        else:
            break

    # Demo rebate handling under new regime.
    # For AY 2026-27, rebate applies if taxable income does not exceed 12 lakh.
    if taxable_income <= 1200000:
        tax = 0

    health_education_cess = tax * 0.04
    return round(tax + health_education_cess, 2)


def professional_tax_for_state(state: str) -> float:
    """
    Simplified professional tax for demo.
    Real PT varies by state and salary slab.
    """
    state = (state or "").lower()

    if state in {"maharashtra", "karnataka"}:
        return 200

    return 0


def generate_payslip(employee: Dict[str, str], month: str) -> Dict[str, Any]:
    basic = float(employee.get("basic_monthly", 0))
    hra = float(employee.get("hra_monthly", 0))
    special_allowance = float(employee.get("special_allowance_monthly", 0))
    bonus = float(employee.get("bonus_monthly", 0))

    gross_monthly = basic + hra + special_allowance + bonus
    annual_salary = float(employee.get("salary", gross_monthly * 12))

    taxable_income = max(annual_salary - STANDARD_DEDUCTION_NEW_REGIME, 0)
    annual_tax = calculate_new_regime_tax(taxable_income)
    monthly_tds = round(annual_tax / 12, 2)

    # Simplified employee PF: 12% of basic, capped at 15,000 wage base.
    employee_pf = round(min(basic, 15000) * 0.12, 2)

    professional_tax = professional_tax_for_state(employee.get("state", ""))

    total_deductions = employee_pf + professional_tax + monthly_tds
    net_pay = round(gross_monthly - total_deductions, 2)

    return {
        "employee_id": employee["employee_id"],
        "employee_name": employee["name"],
        "month": month,
        "earnings": {
            "basic": basic,
            "hra": hra,
            "special_allowance": special_allowance,
            "bonus": bonus,
            "gross_monthly": gross_monthly,
        },
        "deductions": {
            "employee_pf": employee_pf,
            "professional_tax": professional_tax,
            "estimated_monthly_tds": monthly_tds,
            "total_deductions": round(total_deductions, 2),
        },
        "tax_summary": {
            "annual_salary": annual_salary,
            "standard_deduction": STANDARD_DEDUCTION_NEW_REGIME,
            "estimated_taxable_income": taxable_income,
            "estimated_annual_tax_with_cess": annual_tax,
            "tax_regime": "new_regime_demo",
        },
        "net_pay": net_pay,
        "disclaimer": "Demo estimate only. Real payroll requires official declarations, payroll policy, state rules, and tax validation.",
    }