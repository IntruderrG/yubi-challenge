"""Reproducible random bond universe for tests and benchmarks (seeded, no hardcoding)."""
import random
from datetime import date, timedelta
from decimal import Decimal
from typing import List, Tuple

from .bond import Bond
from .daycount import DayCount

_DAYCOUNTS = [DayCount.THIRTY_360_BOND, DayCount.THIRTY_E_360, DayCount.ACT_360,
              DayCount.ACT_365F, DayCount.ACT_ACT_ISDA, DayCount.ACT_ACT_ICMA]


def generate_bonds(n: int, seed: int = 1) -> List[Tuple[Bond, date, Decimal]]:
    """n random (bond, settle, ytm). Arbitrary maturity days on purpose: this produces
    stubs, month-end clamps and leap-year dates that stress the schedule logic."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        issue = date(2012, 1, 1) + timedelta(days=rng.randint(0, 365 * 13))
        maturity = issue + timedelta(days=rng.randint(400, 365 * 30))
        settle = issue + timedelta(days=rng.randint(0, (maturity - issue).days - 1))
        bond = Bond(
            face=Decimal(100),
            coupon_rate=Decimal(rng.randint(0, 48)) / Decimal(400),   # 0% .. 12%
            issue_date=issue, maturity_date=maturity,
            frequency=rng.choice([1, 2, 2, 4, 12]),
            day_count=rng.choice(_DAYCOUNTS),
        )
        ytm = Decimal(rng.randint(-100, 1500)) / Decimal(10000)       # -1% .. 15%
        out.append((bond, settle, ytm))
    return out