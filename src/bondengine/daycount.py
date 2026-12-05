"""Day-count conventions. All year fractions are returned as exact Decimals."""
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional


class DayCount(str, Enum):
    THIRTY_360_BOND = "30/360"
    THIRTY_E_360 = "30E/360"
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_year(year: int) -> int:
    return 366 if _is_leap(year) else 365


def _thirty_360(start: date, end: date, european: bool) -> int:
    d1, d2 = start.day, end.day
    if european:
        d1, d2 = min(d1, 30), min(d2, 30)
    else:
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + (d2 - d1)


def day_count_days(start: date, end: date, conv: DayCount) -> int:
    if end < start:
        raise ValueError(f"end {end} is before start {start}")
    if conv is DayCount.THIRTY_360_BOND:
        return _thirty_360(start, end, european=False)
    if conv is DayCount.THIRTY_E_360:
        return _thirty_360(start, end, european=True)
    return (end - start).days


def year_fraction(start: date, end: date, conv: DayCount,
                  ref_start: Optional[date] = None, ref_end: Optional[date] = None,
                  frequency: Optional[int] = None) -> Decimal:
    days = day_count_days(start, end, conv)
    if conv in (DayCount.THIRTY_360_BOND, DayCount.THIRTY_E_360, DayCount.ACT_360):
        return Decimal(days) / Decimal(360)
    if conv is DayCount.ACT_365F:
        return Decimal(days) / Decimal(365)
    if conv is DayCount.ACT_ACT_ISDA:
        if start == end:
            return Decimal(0)
        if start.year == end.year:
            return Decimal(days) / Decimal(_days_in_year(start.year))
        first = (date(start.year + 1, 1, 1) - start).days
        last = (end - date(end.year, 1, 1)).days
        whole_years = end.year - start.year - 1
        return (Decimal(first) / Decimal(_days_in_year(start.year)) + Decimal(whole_years)
                + Decimal(last) / Decimal(_days_in_year(end.year)))
    if conv is DayCount.ACT_ACT_ICMA:
        if ref_start is None or ref_end is None or not frequency:
            raise ValueError("ACT/ACT ICMA needs ref_start, ref_end and frequency")
        if not (ref_start <= start <= end <= ref_end):
            raise ValueError("accrual interval must lie inside the reference period")
        return Decimal(days) / (Decimal(frequency) * Decimal((ref_end - ref_start).days))
    raise ValueError(f"unsupported convention {conv}")