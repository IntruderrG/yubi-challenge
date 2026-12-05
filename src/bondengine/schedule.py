"""Cash-flow schedule generation.

Dates are built BACKWARD from maturity (market convention). Each date is computed
directly from maturity (not by repeatedly adding months), so month-end clamping
never drifts: 31 Aug -> 28 Feb -> 31 Aug, not 31 Aug -> 28 Feb -> 28 Aug.
"""
import calendar
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import List

from .bond import Bond
from .businessdays import adjust
from .daycount import year_fraction


@dataclass(frozen=True)
class CashFlow:
    pay_date: date          # business-day adjusted
    accrual_start: date     # unadjusted
    accrual_end: date       # unadjusted
    ref_start: date         # full regular period containing this accrual
    ref_end: date
    coupon: Decimal
    principal: Decimal

    @property
    def amount(self) -> Decimal:
        return self.coupon + self.principal


def _last_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def shift_months(anchor: date, months: int, eom: bool) -> date:
    """anchor moved by `months`; day clamped to month length.
    If eom and anchor is a month-end, result is also a month-end."""
    total = anchor.year * 12 + (anchor.month - 1) + months
    year, month = divmod(total, 12)
    month += 1
    last = _last_day(year, month)
    if eom and anchor.day == _last_day(anchor.year, anchor.month):
        return date(year, month, last)
    return date(year, month, min(anchor.day, last))


def regular_dates(bond: Bond) -> List[date]:
    """Unadjusted period boundaries from the last date on/before issue up to maturity."""
    step = 12 // bond.frequency
    dates = [bond.maturity_date]
    k = 1
    while dates[-1] > bond.issue_date:
        dates.append(shift_months(bond.maturity_date, -k * step, bond.end_of_month))
        k += 1
    dates.reverse()
    return dates  # dates[0] <= issue_date < dates[1] < ... < maturity


def generate_schedule(bond: Bond) -> List[CashFlow]:
    bounds = regular_dates(bond)
    flows: List[CashFlow] = []
    last_index = len(bounds) - 1
    for i in range(1, len(bounds)):
        ref_start, ref_end = bounds[i - 1], bounds[i]
        accrual_start = max(ref_start, bond.issue_date)   # short first stub
        full = accrual_start == ref_start
        if full:
            coupon = bond.face * bond.coupon_rate / Decimal(bond.frequency)
        else:
            coupon = bond.face * bond.coupon_rate * year_fraction(
                accrual_start, ref_end, bond.day_count,
                ref_start=ref_start, ref_end=ref_end, frequency=bond.frequency)
        flows.append(CashFlow(
            pay_date=adjust(ref_end, bond.bdc, bond.holidays),
            accrual_start=accrual_start, accrual_end=ref_end,
            ref_start=ref_start, ref_end=ref_end,
            coupon=coupon,
            principal=bond.face if i == last_index else Decimal(0),
        ))
    return flows