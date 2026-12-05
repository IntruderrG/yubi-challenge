"""Market data: a zero-rate curve, and pricing a bond off it.

Zero rates are continuously compounded and linearly interpolated in tenor, with flat
extrapolation outside the quoted range. Tenors are measured ACT/365F from the
valuation date. Discount factor: DF(t) = exp(-z(t) * t).
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import List, Sequence, Tuple

from .bond import Bond
from .pricing import PriceResult, _remaining, accrued_interest
from .schedule import generate_schedule


@dataclass(frozen=True)
class ZeroCurve:
    valuation_date: date
    points: Tuple[Tuple[Decimal, Decimal], ...]   # (tenor_years, zero_rate), ascending tenor

    def __post_init__(self):
        if not self.points:
            raise ValueError("curve needs at least one point")
        tenors = [t for t, _ in self.points]
        if any(t <= 0 for t in tenors):
            raise ValueError("tenors must be positive")
        if any(b <= a for a, b in zip(tenors, tenors[1:])):
            raise ValueError("tenors must be strictly increasing")

    @classmethod
    def from_quotes(cls, valuation_date: date,
                    quotes: Sequence[Tuple[str, str]]) -> "ZeroCurve":
        pts = sorted(((Decimal(t), Decimal(r)) for t, r in quotes))
        return cls(valuation_date, tuple(pts))

    def zero_rate(self, t: Decimal) -> Decimal:
        pts: List[Tuple[Decimal, Decimal]] = list(self.points)
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
            if t0 <= t <= t1:
                return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
        raise AssertionError("unreachable")

    def discount_factor(self, d: date, spread: Decimal = Decimal(0)) -> Decimal:
        t = Decimal(max((d - self.valuation_date).days, 0)) / Decimal(365)
        z = self.zero_rate(t) + spread
        return (-z * t).exp()


def price_from_curve(bond: Bond, settle: date, curve: ZeroCurve,
                     spread: Decimal = Decimal(0)) -> PriceResult:
    """PV every remaining cash flow on the curve (+ optional parallel spread)."""
    flows = generate_schedule(bond)
    rem = _remaining(flows, settle)
    if not rem:
        raise ValueError("settlement is on/after maturity")
    dirty = sum((cf.amount * curve.discount_factor(cf.pay_date, spread) for cf in rem),
                Decimal(0))
    accrued = accrued_interest(bond, settle, flows)
    return PriceResult(clean=dirty - accrued, dirty=dirty, accrued=accrued)