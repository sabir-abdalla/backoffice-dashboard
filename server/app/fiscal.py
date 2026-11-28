"""japanese fiscal years run from april to march."""

from calendar import monthrange
from datetime import date


def fiscal_bounds(fiscal_year: int) -> tuple[date, date]:
    return date(fiscal_year, 4, 1), date(fiscal_year + 1, 4, 1)


def fiscal_months(fiscal_year: int) -> list[tuple[int, int]]:
    return [(fiscal_year, month) for month in range(4, 13)] + [
        (fiscal_year + 1, month) for month in range(1, 4)
    ]


def month_start_end(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, monthrange(year, month)[1])


def month_label(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"
