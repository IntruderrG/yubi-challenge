"""Clean / dirty price and accrued interest (street-convention yield, periodic compounding)."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, getcontext
from typing import List

from .bond import Bond
from .daycount import day_count_days, year_fraction
from .schedule import CashFlow, generate_schedule

getcontext().prec = 40


@dataclass(frozen=True)
class PriceResult:
    clean: Decimal
    dirty: Decimal
    accrued: Decimal


def _remaining(flows: List[CashFlow], settle: date) -> List[CashFlow]:
    # a coupon whose accrual ends ON the settle date has already gone to the seller
    return [cf for cf in flows if cf.accrual_end > settle]


def accrued_interest(bond: Bond, settle: date, flows: List[CashFlow] = None) -> Decimal:
    flows = flows or generate_schedule(bond)
    rem = _remaining(flows, settle)
    if not rem:
        raise ValueError("settlement is on/after maturity")
    cf = rem[0]
    if settle < cf.accrual_start:
        raise ValueError("settlement is before issue date")
    return bond.face * bond.coupon_rate * year_fraction(
        cf.accrual_start, settle, bond.day_count,
        ref_start=cf.ref_start, ref_end=cf.ref_end, frequency=bond.frequency)


def price_from_yield(bond: Bond, settle: date, ytm: Decimal,
                     flows: List[CashFlow] = None) -> PriceResult:
    """ytm is an annual rate compounded `bond.frequency` times per year (e.g. 0.07)."""
    flows = flows or generate_schedule(bond)
    rem = _remaining(flows, settle)
    if not rem:
        raise ValueError("settlement is on/after maturity")
    if settle < rem[0].accrual_start:
        raise ValueError("settlement is before issue date")
    f = Decimal(bond.frequency)
    base = Decimal(1) + ytm / f
    if base <= 0:
        raise ValueError("yield too negative: discount base <= 0")

    first = rem[0]
    period_days = day_count_days(first.ref_start, first.ref_end, bond.day_count)
    w = Decimal(day_count_days(settle, first.accrual_end, bond.day_count)) / Decimal(period_days)

    dirty = sum((cf.amount / base ** (w + k) for k, cf in enumerate(rem)), Decimal(0))
    accrued = accrued_interest(bond, settle, flows)
    return PriceResult(clean=dirty - accrued, dirty=dirty, accrued=accrued)