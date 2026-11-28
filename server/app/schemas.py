from datetime import date
from math import isfinite
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DepartmentOut(BaseModel):
    id: int
    name_en: str
    name_ja: str

    model_config = ConfigDict(from_attributes=True)


class StackedPayrollRow(BaseModel):
    department_id: int
    name_en: str
    name_ja: str
    base: float
    overtime: float
    bonus: float
    social: float


class HeadcountPoint(BaseModel):
    month: str
    headcount: int
    turnover: int


class NationalitySlice(BaseModel):
    label: str
    value: int


class SankeyNode(BaseModel):
    key: str
    name: str


class SankeyLink(BaseModel):
    source: int
    target: int
    value: float


class SankeyGraph(BaseModel):
    nodes: List[SankeyNode]
    links: List[SankeyLink]


class HeatmapCell(BaseModel):
    date: str
    count: int


class ExpenseReportRow(BaseModel):
    category: str
    status: str
    total: float


EXPENSE_CATEGORIES = (
    "Travel",
    "Meals",
    "Supplies",
    "Software",
    "Training",
    "Transport",
)


class ExpenseSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employee_id: int = Field(gt=0)
    amount: float = Field(gt=0, le=10_000_000)
    category: str = Field(min_length=1, max_length=50)
    description: Optional[str] = Field(default=None, max_length=500)
    submitted_date: date

    @field_validator("amount")
    @classmethod
    def amount_is_finite(cls, value: float) -> float:
        if not isfinite(value):
            raise ValueError("amount must be a finite number")
        return value

    @field_validator("submitted_date")
    @classmethod
    def not_in_the_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("submitted_date must not be in the future")
        return value


class ExpenseOut(BaseModel):
    id: int
    employee_id: int
    amount: float
    category: str
    description: Optional[str]
    submitted_date: date
    status: str

    model_config = ConfigDict(from_attributes=True)


class PayrollPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_salary: float = Field(ge=0, le=100_000_000)
    overtime: float = Field(default=0, ge=0, le=50_000_000)
    bonus: float = Field(default=0, ge=0, le=100_000_000)
    age: int = Field(default=30, ge=15, le=100)
    dependents: int = Field(default=0, ge=0, le=20)

    @field_validator("base_salary", "overtime", "bonus")
    @classmethod
    def money_is_finite(cls, value: float) -> float:
        if not isfinite(value):
            raise ValueError("amounts must be finite numbers")
        return value


class PayrollPreviewOut(BaseModel):
    gross: float
    social_insurance_employee: float
    social_insurance_employer: float
    withholding_tax: float
    net_pay: float
