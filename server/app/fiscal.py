"""Japanese fiscal-year helpers.

FY 2026 runs from 1 April 2026 to 31 March 2027. Payroll rows keep the calendar
month (1-12) and store the fiscal-year label separately.
"""

from calendar import monthrange
from datetime import date


def fiscal_bounds(fiscal_year: int) -> tuple[date, date]:
    """Return ``(start, end)`` of the fiscal year as a half-open interval."""
    return date(fiscal_year, 4, 1), date(fiscal_year + 1, 4, 1)


def fiscal_months(fiscal_year: int) -> list[tuple[int, int]]:
    """Calendar ``(year, month)`` pairs from April to the following March."""
    return [(fiscal_year, month) for month in range(4, 13)] + [
        (fiscal_year + 1, month) for month in range(1, 4)
    ]


def month_start_end(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, monthrange(year, month)[1])


def month_label(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"
