"""Deterministic demo-data seeding.

The seed is idempotent: it only runs when the database is empty, and a unique
constraint on department names makes a concurrent second seed roll back instead
of duplicating the whole dataset.
"""

import logging
import random
from datetime import date, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models
from ..fiscal import fiscal_months, month_start_end
from .payroll_calculator import calculate_payroll

logger = logging.getLogger(__name__)

DEPARTMENTS = [
    ("Engineering", "エンジニアリング"),
    ("Sales", "営業"),
    ("Finance", "財務"),
    ("HR & Admin", "人事・総務"),
    ("Operations", "オペレーション"),
]

NATIONALITIES = ["JP", "US", "VN", "BR", "IN", "KR", "CN", "PH"]
VISA_TYPES = ["Engineer", "Highly Skilled", "Spouse", "Student"]
EXPENSE_CATEGORIES = [
    "Travel",
    "Meals",
    "Supplies",
    "Software",
    "Training",
    "Transport",
]
SALARIES = [250_000, 300_000, 350_000, 400_000, 450_000, 500_000, 600_000]
OVERTIME = [0, 0, 0, 10_000, 25_000, 40_000]
BONUSES = [0, 100_000, 200_000]
EXPENSE_AMOUNTS = [1_200, 3_500, 8_000, 15_000, 42_000, 98_000]
EXPENSE_STATUSES = ["pending", "approved", "rejected"]
EXPENSE_WEIGHTS = [0.25, 0.60, 0.15]

EMPLOYEE_COUNT = 120
EXPENSES_PER_YEAR = 500

# Fixed seed so every fresh deployment gets the same demo data.
DEFAULT_RNG_SEED = 20260401


def seed(
    db: Session,
    fiscal_years: tuple[int, ...] = (2024, 2025, 2026),
    rng_seed: int = DEFAULT_RNG_SEED,
) -> bool:
    """Populate an empty database. Returns True when data was inserted."""
    if db.query(models.Department.id).first() is not None:
        return False

    try:
        _populate(db, fiscal_years, random.Random(rng_seed))
        db.commit()
    except IntegrityError:
        # A second process won the race; its rows are the ones that count.
        db.rollback()
        logger.info("Seed data was created by another process; skipping.")
        return False

    logger.info("Seeded demo data for fiscal years %s.", list(fiscal_years))
    return True


def _populate(db: Session, fiscal_years: tuple[int, ...], rng: random.Random) -> None:
    today = date.today()

    departments = []
    for name_en, name_ja in DEPARTMENTS:
        department = models.Department(name_en=name_en, name_ja=name_ja)
        db.add(department)
        departments.append(department)
    db.flush()

    earliest_hire = date(2019, 1, 1)
    latest_hire = today - timedelta(days=30)

    employees: list[models.Employee] = []
    for index in range(EMPLOYEE_COUNT):
        department = rng.choice(departments)
        nationality = rng.choice(NATIONALITIES)
        visa_type = (
            "Permanent Resident"
            if nationality == "JP"
            else rng.choice(VISA_TYPES)
        )
        hire_date = earliest_hire + timedelta(
            days=rng.randint(0, (latest_hire - earliest_hire).days)
        )

        termination_date = None
        if rng.random() < 0.15:
            longest_tenure = (today - hire_date).days - 30
            if longest_tenure > 180:
                termination_date = hire_date + timedelta(
                    days=rng.randint(180, longest_tenure)
                )

        employee = models.Employee(
            department_id=department.id,
            full_name=f"Employee {index + 1:03d}",
            nationality=nationality,
            visa_type=visa_type,
            age=rng.randint(23, 60),
            dependents=rng.randint(0, 3),
            hire_date=hire_date,
            termination_date=termination_date,
            is_active=termination_date is None,
        )
        db.add(employee)
        employees.append(employee)
    db.flush()

    for fiscal_year in fiscal_years:
        for calendar_year, calendar_month in fiscal_months(fiscal_year):
            period_start, period_end = month_start_end(calendar_year, calendar_month)
            if period_start > today:
                # Never generate payroll for months that have not happened yet.
                continue
            for employee in employees:
                # Only pay people who were employed during that month.
                if employee.hire_date > period_end:
                    continue
                if (
                    employee.termination_date is not None
                    and employee.termination_date < period_start
                ):
                    continue

                base = rng.choice(SALARIES)
                overtime = rng.choice(OVERTIME)
                bonus = rng.choice(BONUSES) if calendar_month in (6, 12) else 0
                calc = calculate_payroll(
                    base, overtime, bonus, employee.age, employee.dependents
                )
                db.add(
                    models.PayrollRun(
                        employee_id=employee.id,
                        fiscal_year=fiscal_year,
                        month=calendar_month,
                        base_salary=base,
                        overtime=overtime,
                        bonus=bonus,
                        social_insurance_employee=calc["social_insurance_employee"],
                        social_insurance_employer=calc["social_insurance_employer"],
                        withholding_tax=calc["withholding_tax"],
                        net_pay=calc["net_pay"],
                    )
                )

    for fiscal_year in fiscal_years:
        period_start = date(fiscal_year, 4, 1)
        period_end = min(date(fiscal_year + 1, 3, 31), today)
        if period_end < period_start:
            continue
        span = (period_end - period_start).days
        for _ in range(EXPENSES_PER_YEAR):
            day = period_start + timedelta(days=rng.randint(0, span))
            employed = [
                employee
                for employee in employees
                if employee.hire_date <= day
                and (
                    employee.termination_date is None
                    or employee.termination_date >= day
                )
            ]
            employee = rng.choice(employed)
            db.add(
                models.Expense(
                    employee_id=employee.id,
                    amount=rng.choice(EXPENSE_AMOUNTS),
                    category=rng.choice(EXPENSE_CATEGORIES),
                    description=f"{rng.choice(EXPENSE_CATEGORIES)} expense",
                    submitted_date=day,
                    status=rng.choices(EXPENSE_STATUSES, weights=EXPENSE_WEIGHTS)[0],
                )
            )
