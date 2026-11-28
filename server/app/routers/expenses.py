from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..fiscal import fiscal_bounds

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.post("/submit", response_model=schemas.ExpenseOut, status_code=201)
def submit_expense(body: schemas.ExpenseSubmit, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, body.employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    expense = models.Expense(
        employee_id=employee.id,
        amount=body.amount,
        category=body.category,
        description=body.description,
        submitted_date=body.submitted_date,
        status="pending",
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


@router.patch("/{expense_id}/approve", response_model=schemas.ExpenseOut)
def approve_expense(
    expense_id: int,
    action: str = Query(..., pattern="^(approve|reject)$"),
    db: Session = Depends(get_db),
):
    expense = db.get(models.Expense, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")

    expense.status = "approved" if action == "approve" else "rejected"
    db.commit()
    db.refresh(expense)
    return expense


@router.get("/report", response_model=list[schemas.ExpenseReportRow])
def expense_report(
    fiscal_year: int = Query(..., ge=2000, le=2100),
    db: Session = Depends(get_db),
):
    start, end = fiscal_bounds(fiscal_year)
    rows = (
        db.query(
            models.Expense.category,
            models.Expense.status,
            func.coalesce(func.sum(models.Expense.amount), 0),
        )
        .filter(models.Expense.submitted_date >= start)
        .filter(models.Expense.submitted_date < end)
        .group_by(models.Expense.category, models.Expense.status)
        .order_by(models.Expense.category, models.Expense.status)
        .all()
    )
    return [
        schemas.ExpenseReportRow(category=category, status=status, total=float(total or 0))
        for category, status, total in rows
    ]


@router.get("/pending", response_model=list[schemas.ExpenseOut])
def pending_expenses(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Expense)
        .filter(models.Expense.status == "pending")
        .order_by(
            models.Expense.submitted_date.desc(), models.Expense.id.desc()
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
