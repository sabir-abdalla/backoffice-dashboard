from datetime import date

from sqlalchemy import func

from app import models
from app.database import SessionLocal
from app.fiscal import month_start_end
from app.services.seed import seed


def test_seed_is_idempotent():
    db = SessionLocal()
    try:
        employee_count = db.query(func.count(models.Employee.id)).scalar()
        assert employee_count == 120
        assert seed(db) is False
        assert db.query(func.count(models.Employee.id)).scalar() == employee_count
    finally:
        db.close()


def test_payroll_rows_only_cover_employment_periods():
    db = SessionLocal()
    try:
        rows = (
            db.query(models.PayrollRun, models.Employee)
            .join(models.Employee, models.Employee.id == models.PayrollRun.employee_id)
            .all()
        )
        assert rows

        for run, employee in rows:
            calendar_year = run.fiscal_year if run.month >= 4 else run.fiscal_year + 1
            period_start, period_end = month_start_end(calendar_year, run.month)
            assert employee.hire_date <= period_end
            assert (
                employee.termination_date is None
                or employee.termination_date >= period_start
            )
            # No payroll for future months.
            assert period_start <= date.today()
    finally:
        db.close()


def test_payroll_periods_are_unique():
    db = SessionLocal()
    try:
        duplicates = (
            db.query(
                models.PayrollRun.employee_id,
                models.PayrollRun.fiscal_year,
                models.PayrollRun.month,
                func.count(),
            )
            .group_by(
                models.PayrollRun.employee_id,
                models.PayrollRun.fiscal_year,
                models.PayrollRun.month,
            )
            .having(func.count() > 1)
            .count()
        )
        assert duplicates == 0
    finally:
        db.close()


def test_employment_flags_are_consistent():
    db = SessionLocal()
    try:
        today = date.today()
        for employee in db.query(models.Employee).all():
            expected_active = (
                employee.termination_date is None
                or employee.termination_date > today
            )
            assert employee.is_active == expected_active
            if employee.termination_date is not None:
                assert employee.termination_date > employee.hire_date
    finally:
        db.close()


def test_expenses_are_valid():
    db = SessionLocal()
    try:
        today = date.today()
        expenses = db.query(models.Expense).all()
        assert expenses
        for expense in expenses:
            assert expense.amount > 0
            assert expense.status in {"pending", "approved", "rejected"}
            assert expense.submitted_date <= today
    finally:
        db.close()
