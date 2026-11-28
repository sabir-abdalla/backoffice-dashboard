from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.payroll_calculator import calculate_payroll

router = APIRouter(prefix="/payroll", tags=["payroll"])


@router.get("/stacked", response_model=list[schemas.StackedPayrollRow])
def payroll_stacked(
    fiscal_year: int = Query(..., ge=2000, le=2100),
    department_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    query = (
        db.query(
            models.Department.id.label("department_id"),
            models.Department.name_en,
            models.Department.name_ja,
            func.coalesce(func.sum(models.PayrollRun.base_salary), 0).label("base"),
            func.coalesce(func.sum(models.PayrollRun.overtime), 0).label("overtime"),
            func.coalesce(func.sum(models.PayrollRun.bonus), 0).label("bonus"),
            func.coalesce(
                func.sum(
                    models.PayrollRun.social_insurance_employee
                    + models.PayrollRun.social_insurance_employer
                ),
                0,
            ).label("social"),
        )
        .select_from(models.PayrollRun)
        .join(
            models.Employee,
            models.Employee.id == models.PayrollRun.employee_id,
        )
        .join(
            models.Department,
            models.Department.id == models.Employee.department_id,
        )
        .filter(models.PayrollRun.fiscal_year == fiscal_year)
    )
    if department_id is not None:
        query = query.filter(models.Department.id == department_id)

    rows = query.group_by(
        models.Department.id, models.Department.name_en, models.Department.name_ja
    ).order_by(models.Department.name_en).all()

    return [
        schemas.StackedPayrollRow(
            department_id=row.department_id,
            name_en=row.name_en,
            name_ja=row.name_ja,
            base=float(row.base or 0),
            overtime=float(row.overtime or 0),
            bonus=float(row.bonus or 0),
            social=float(row.social or 0),
        )
        for row in rows
    ]


@router.post("/preview", response_model=schemas.PayrollPreviewOut)
def preview(body: schemas.PayrollPreviewRequest):
    return calculate_payroll(
        body.base_salary,
        body.overtime,
        body.bonus,
        body.age,
        body.dependents,
    )
