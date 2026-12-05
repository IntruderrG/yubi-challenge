"""Term sheet: the bond's contract terms, validated on construction."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import FrozenSet

from .businessdays import BusinessDayConvention
from .daycount import DayCount

VALID_FREQUENCIES = (1, 2, 4, 12)


@dataclass(frozen=True)
class Bond:
    face: Decimal
    coupon_rate: Decimal            # annual, e.g. Decimal("0.06") for 6%
    issue_date: date
    maturity_date: date
    frequency: int = 2              # coupons per year
    day_count: DayCount = DayCount.THIRTY_360_BOND
    bdc: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING
    end_of_month: bool = True
    holidays: FrozenSet[date] = field(default_factory=frozenset)

    def __post_init__(self):
        if self.face <= 0:
            raise ValueError("face must be positive")
        if self.coupon_rate < 0:
            raise ValueError("coupon_rate cannot be negative")
        if self.frequency not in VALID_FREQUENCIES:
            raise ValueError(f"frequency must be one of {VALID_FREQUENCIES}")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity must be after issue date")