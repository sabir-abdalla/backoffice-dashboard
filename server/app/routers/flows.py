from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..fiscal import fiscal_bounds, fiscal_months, month_label, month_start_end

router = APIRouter(tags=["dashboard"])

# Node identifiers are stable API keys; the client translates them.
MONEY_FLOW_NODES = [
    ("client", "Client payments"),
    ("payroll", "Payroll"),
    ("expenses", "Expenses"),
    ("tax", "Withholding tax"),
    ("social", "Social insurance"),
    ("net", "Net pay"),
    ("operating", "Operating expenses"),
]


@router.get("/headcount-turnover", response_model=list[schemas.HeadcountPoint])
def headcount_turnover(
    fiscal_year: int = Query(..., ge=2000, le=2100),
    db: Session = Depends(get_db),
):
    """Headcount at each fiscal month end and terminations during that month."""
    employees = db.query(
        models.Employee.hire_date, models.Employee.termination_date
    ).all()

    points = []
    for year, month in fiscal_months(fiscal_year):
        _, month_end = month_start_end(year, month)
        headcount = sum(
            1
            for hire_date, termination_date in employees
            if hire_date <= month_end
            and (termination_date is None or termination_date > month_end)
        )
        turnover = sum(
            1
            for _, termination_date in employees
            if termination_date is not None
            and termination_date.year == year
            and termination_date.month == month
        )
        points.append(
            schemas.HeadcountPoint(
                month=month_label(year, month),
                headcount=headcount,
                turnover=turnover,
            )
        )
    return points


@router.get(
    "/nationality-distribution", response_model=list[schemas.NationalitySlice]
)
def nationality_distribution(
    department_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    count = func.count(models.Employee.id)
    query = db.query(models.Employee.nationality, count)
    if department_id is not None:
        query = query.filter(models.Employee.department_id == department_id)
    rows = query.group_by(models.Employee.nationality).order_by(count.desc()).all()
    return [schemas.NationalitySlice(label=nationality, value=value) for nationality, value in rows]


@router.get("/money-flow", response_model=schemas.SankeyGraph)
def money_flow(
    fiscal_year: int = Query(..., ge=2000, le=2100),
    db: Session = Depends(get_db),
):
    """Balanced money-flow graph for the fiscal year.

    Every internal node must balance: the payroll node receives gross pay and
    pays out withholding tax, employee social insurance and net pay. Employer
    social insurance is funded directly by client payments, so it is a separate
    link instead of making the payroll node overflow.
    """
    payroll = (
        db.query(
            func.coalesce(func.sum(models.PayrollRun.base_salary), 0),
            func.coalesce(func.sum(models.PayrollRun.overtime), 0),
            func.coalesce(func.sum(models.PayrollRun.bonus), 0),
            func.coalesce(func.sum(models.PayrollRun.social_insurance_employee), 0),
            func.coalesce(func.sum(models.PayrollRun.social_insurance_employer), 0),
            func.coalesce(func.sum(models.PayrollRun.withholding_tax), 0),
            func.coalesce(func.sum(models.PayrollRun.net_pay), 0),
        )
        .filter(models.PayrollRun.fiscal_year == fiscal_year)
        .one()
    )

    start, end = fiscal_bounds(fiscal_year)
    approved_expenses = (
        db.query(func.coalesce(func.sum(models.Expense.amount), 0))
        .filter(models.Expense.status == "approved")
        .filter(models.Expense.submitted_date >= start)
        .filter(models.Expense.submitted_date < end)
        .scalar()
    )

    base, overtime, bonus, social_employee, social_employer, tax, net = [
        float(value or 0) for value in payroll
    ]
    gross_payroll = base + overtime + bonus
    operating_expenses = float(approved_expenses or 0)

    links = [
        {"source": 0, "target": 1, "value": gross_payroll},        # client -> payroll
        {"source": 0, "target": 2, "value": operating_expenses},   # client -> expenses
        {"source": 0, "target": 4, "value": social_employer},      # client -> employer social
        {"source": 1, "target": 3, "value": tax},                  # payroll -> tax
        {"source": 1, "target": 4, "value": social_employee},      # payroll -> employee social
        {"source": 1, "target": 5, "value": net},                  # payroll -> net pay
        {"source": 2, "target": 6, "value": operating_expenses},   # expenses -> operating
    ]

    return schemas.SankeyGraph(
        nodes=[schemas.SankeyNode(key=key, name=name) for key, name in MONEY_FLOW_NODES],
        links=[
            schemas.SankeyLink(**link) for link in links if link["value"] > 0
        ],
    )


@router.get("/expense-heatmap", response_model=list[schemas.HeatmapCell])
def expense_heatmap(
    fiscal_year: int = Query(..., ge=2000, le=2100),
    db: Session = Depends(get_db),
):
    start, end = fiscal_bounds(fiscal_year)
    rows = (
        db.query(models.Expense.submitted_date, func.count(models.Expense.id))
        .filter(models.Expense.submitted_date >= start)
        .filter(models.Expense.submitted_date < end)
        .group_by(models.Expense.submitted_date)
        .order_by(models.Expense.submitted_date)
        .all()
    )
    return [schemas.HeatmapCell(date=day.isoformat(), count=count) for day, count in rows]
