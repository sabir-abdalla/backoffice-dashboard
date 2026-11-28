"""Payroll calculation helpers.

IMPORTANT
---------
This module is an *illustrative approximation* of Japanese payroll, built for a
demo dashboard. It is not a statutory calculation. The withholding-tax schedule
below is a simplified progressive approximation of the monthly 源泉徴収税額表
(甲欄). Before using this for real payroll, replace both the contribution rates
and the tax schedule with the official 2026 tables published by the NTA.

Contribution split (2026, Tokyo reference):
  health 9.85% (employee 4.925% / employer 4.925%)
  pension 18.3% (employee 9.15% / employer 9.15%)
  unemployment 1.35% (employee 0.50% / employer 0.85%)
  long-term care 1.62% (employee 0.81% / employer 0.81%), ages 40-64
  child-support contribution 0.115% is paid by the employer only
"""

from decimal import Decimal, ROUND_HALF_UP

ZERO = Decimal("0")

# --- employee shares -------------------------------------------------------
HEALTH_EE = Decimal("0.04925")
PENSION_EE = Decimal("0.0915")
UNEMPLOYMENT_EE = Decimal("0.005")
LTCI_EE = Decimal("0.0081")

# --- employer shares -------------------------------------------------------
HEALTH_ER = Decimal("0.04925")
PENSION_ER = Decimal("0.0915")
UNEMPLOYMENT_ER = Decimal("0.0085")
CHILD_SUPPORT_ER = Decimal("0.00115")

# --- caps on the standard remuneration ------------------------------------
HEALTH_MONTHLY_CAP = Decimal("1390000")
PENSION_MONTHLY_CAP = Decimal("650000")
# Simplified per-payment caps for 標準賞与額 (the real rules are annual).
HEALTH_BONUS_CAP = Decimal("5730000")
PENSION_BONUS_CAP = Decimal("1500000")

# Taxable salary at or below this amount is not withheld (2026 reform).
MONTHLY_ZERO_TAX = Decimal("105000")
DEPENDENT_MONTHLY_DEDUCTION = Decimal("38000")

# Marginal brackets for the simplified monthly withholding approximation.
# (upper bound of the band, marginal rate)
TAX_BRACKETS = (
    (Decimal("162500"), Decimal("0.05")),
    (Decimal("275000"), Decimal("0.10")),
    (Decimal("579000"), Decimal("0.20")),
    (Decimal("1500000"), Decimal("0.23")),
    (Decimal("3000000"), Decimal("0.33")),
    (Decimal("10000000"), Decimal("0.40")),
    (None, Decimal("0.45")),
)


def round_yen(value: Decimal) -> Decimal:
    """Round a Decimal amount to whole yen, half up."""
    return value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _as_decimal(value) -> Decimal:
    return Decimal(str(value))


def _capped(value: Decimal, cap: Decimal) -> Decimal:
    """Clamp to [0, cap]; negative inputs never produce negative contributions."""
    return min(max(value, ZERO), cap)


def calc_social_insurance(
    base_salary: Decimal,
    overtime: Decimal,
    bonus: Decimal,
    age: int,
) -> dict:
    """Monthly employee and employer social-insurance contributions.

    ``base_salary + overtime`` is treated as the monthly standard remuneration;
    ``bonus`` is treated as a standard bonus payment, subject to its own caps.
    """
    monthly = base_salary + overtime
    monthly_health = _capped(monthly, HEALTH_MONTHLY_CAP)
    monthly_pension = _capped(monthly, PENSION_MONTHLY_CAP)
    bonus_health = _capped(bonus, HEALTH_BONUS_CAP)
    bonus_pension = _capped(bonus, PENSION_BONUS_CAP)

    health_base = monthly_health + bonus_health
    pension_base = monthly_pension + bonus_pension
    # Unemployment insurance covers total wages and has no cap.
    wage_base = max(monthly, ZERO) + max(bonus, ZERO)

    health = round_yen(health_base * HEALTH_EE)
    pension = round_yen(pension_base * PENSION_EE)
    unemployment = round_yen(wage_base * UNEMPLOYMENT_EE)
    long_term_care = (
        round_yen(health_base * LTCI_EE) if 40 <= age <= 64 else ZERO
    )
    employee_total = health + pension + unemployment + long_term_care

    employer_health = round_yen(health_base * HEALTH_ER)
    employer_pension = round_yen(pension_base * PENSION_ER)
    employer_unemployment = round_yen(wage_base * UNEMPLOYMENT_ER)
    child_support = round_yen(health_base * CHILD_SUPPORT_ER)
    employer_total = (
        employer_health
        + employer_pension
        + employer_unemployment
        + long_term_care
        + child_support
    )

    return {
        "health": health,
        "pension": pension,
        "unemployment": unemployment,
        "long_term_care": long_term_care,
        "employee": employee_total,
        "employer": employer_total,
        # Child support is employer-only; exposed for visibility.
        "child_support": child_support,
    }


def calc_withholding_tax(taxable_salary: Decimal, dependents: int = 0) -> Decimal:
    """Simplified monthly withholding tax (源泉徴収), rounded to whole yen.

    The schedule is progressive and cumulative: every band crossed contributes
    its own slice of tax. This keeps the result monotonically non-decreasing in
    salary, which is required for a withholding schedule to make sense.
    """
    dependents = max(int(dependents), 0)
    taxable = _as_decimal(taxable_salary) - (
        DEPENDENT_MONTHLY_DEDUCTION * dependents
    )
    taxable = max(taxable, ZERO)
    if taxable <= MONTHLY_ZERO_TAX:
        return ZERO

    lower = MONTHLY_ZERO_TAX
    tax = ZERO
    for upper, rate in TAX_BRACKETS:
        if upper is None or taxable <= upper:
            tax += (taxable - lower) * rate
            break
        tax += (upper - lower) * rate
        lower = upper
    return round_yen(tax)


def calculate_payroll(
    base_salary: float,
    overtime: float,
    bonus: float,
    age: int,
    dependents: int,
) -> dict:
    """Full payroll preview for one employee for one month."""
    base = _as_decimal(base_salary)
    ot = _as_decimal(overtime)
    bn = _as_decimal(bonus)
    if min(base, ot, bn) < ZERO:
        raise ValueError("salary, overtime and bonus must not be negative")
    if not 15 <= int(age) <= 100:
        raise ValueError("age must be between 15 and 100")

    gross = base + ot + bn
    social = calc_social_insurance(base, ot, bn, int(age))
    after_social = gross - social["employee"]
    tax = calc_withholding_tax(after_social, int(dependents))
    net = after_social - tax

    return {
        "gross": float(gross),
        "social_insurance_employee": float(social["employee"]),
        "social_insurance_employer": float(social["employer"]),
        "withholding_tax": float(tax),
        "net_pay": float(net),
    }
