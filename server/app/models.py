from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name_en = Column(String(100), nullable=False, unique=True)
    name_ja = Column(String(100), nullable=False)

    employees = relationship("Employee", back_populates="department")


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (
        Index("ix_employees_department_id", "department_id"),
        Index("ix_employees_termination_date", "termination_date"),
        CheckConstraint("age >= 15 AND age <= 100", name="ck_employee_age"),
        CheckConstraint("dependents >= 0", name="ck_employee_dependents"),
    )

    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    full_name = Column(String(150), nullable=False)
    nationality = Column(String(50), nullable=False)
    visa_type = Column(String(50), nullable=False)
    age = Column(Integer, nullable=False)
    dependents = Column(Integer, nullable=False, default=0)
    hire_date = Column(Date, nullable=False)
    termination_date = Column(Date, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    department = relationship("Department", back_populates="employees")
    payroll_runs = relationship("PayrollRun", back_populates="employee")


class PayrollRun(Base):
    __tablename__ = "payroll_runs"
    __table_args__ = (
        # One payroll row per employee, fiscal year and calendar month.
        UniqueConstraint(
            "employee_id", "fiscal_year", "month", name="uq_payroll_employee_period"
        ),
        # The Japanese fiscal year starts in April: month stays the calendar month.
        CheckConstraint("month >= 1 AND month <= 12", name="ck_payroll_month"),
        Index("ix_payroll_fiscal_year", "fiscal_year"),
        Index("ix_payroll_employee_fiscal_year", "employee_id", "fiscal_year"),
    )

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    # Fiscal year label: FY 2026 runs April 2026 -> March 2027.
    fiscal_year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    base_salary = Column(Numeric(12, 2), nullable=False)
    overtime = Column(Numeric(12, 2), nullable=False, default=0)
    bonus = Column(Numeric(12, 2), nullable=False, default=0)
    social_insurance_employee = Column(Numeric(12, 2), nullable=False, default=0)
    social_insurance_employer = Column(Numeric(12, 2), nullable=False, default=0)
    withholding_tax = Column(Numeric(12, 2), nullable=False, default=0)
    net_pay = Column(Numeric(12, 2), nullable=False, default=0)

    employee = relationship("Employee", back_populates="payroll_runs")


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_expense_amount_positive"),
        Index("ix_expenses_status_submitted", "status", "submitted_date"),
        Index("ix_expenses_submitted_date", "submitted_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    category = Column(String(50), nullable=False)
    description = Column(Text)
    submitted_date = Column(Date, nullable=False)
    # pending / approved / rejected
    status = Column(String(20), nullable=False, default="pending")
