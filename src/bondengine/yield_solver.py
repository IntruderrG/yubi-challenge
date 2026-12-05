"""Yield-to-maturity solver: Newton-Raphson with a bisection safety net.

Price is strictly decreasing in yield, so a root inside a valid bracket is unique.
Every iteration keeps the bracket [lo, hi] up to date; if a Newton step would leave
it (or the slope is ~0) we bisect instead. That guarantees convergence.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional

from .bond import Bond
from .pricing import price_from_yield
from .schedule import generate_schedule

TOL = Decimal("1e-14")          # price tolerance (per 100 face)
MAX_ITER = 200
HI = Decimal("10")              # 1000% - far beyond any real yield


@dataclass(frozen=True)
class SolveResult:
    ytm: Decimal
    iterations: int
    newton_steps: int
    bisect_steps: int


def solve_yield(bond: Bond, settle: date, clean_price: Decimal,
                guess: Optional[Decimal] = None) -> SolveResult:
    if clean_price <= 0:
        raise ValueError("price must be positive")
    flows = generate_schedule(bond)
    f = Decimal(bond.frequency)

    def err(y: Decimal) -> Decimal:
        return price_from_yield(bond, settle, y, flows).clean - clean_price

    lo = -f + Decimal("1e-6")   # discount base 1 + y/f must stay > 0
    hi = HI
    if err(lo) < 0:
        raise ValueError("price is above the maximum attainable for this bond")
    if err(hi) > 0:
        raise ValueError("price is below the minimum attainable for this bond")

    y = guess if guess is not None else bond.coupon_rate
    if not (lo < y < hi):
        y = (lo + hi) / 2
    newton = bisect = 0
    h = Decimal("1e-8")

    for i in range(1, MAX_ITER + 1):
        e = err(y)
        if abs(e) < TOL:
            return SolveResult(y, i, newton, bisect)
        if e > 0:
            lo = y          # price too high -> yield must rise
        else:
            hi = y
        slope = (err(y + h) - err(y - h)) / (2 * h)
        step_ok = False
        if slope < 0:
            y_new = y - e / slope
            if lo < y_new < hi:
                y, step_ok = y_new, True
                newton += 1
        if not step_ok:
            y = (lo + hi) / 2
            bisect += 1
    raise RuntimeError("yield solver did not converge")