"""Business-day adjustment (weekends + an optional holiday set)."""
from datetime import date, timedelta
from enum import Enum
from typing import AbstractSet


class BusinessDayConvention(str, Enum):
    NONE = "NONE"
    FOLLOWING = "FOLLOWING"
    MODIFIED_FOLLOWING = "MODIFIED_FOLLOWING"
    PRECEDING = "PRECEDING"


def is_business_day(d: date, holidays: AbstractSet[date] = frozenset()) -> bool:
    return d.weekday() < 5 and d not in holidays


def _roll(d: date, step: int, holidays: AbstractSet[date]) -> date:
    while not is_business_day(d, holidays):
        d += timedelta(days=step)
    return d


def adjust(d: date, conv: BusinessDayConvention,
           holidays: AbstractSet[date] = frozenset()) -> date:
    if conv is BusinessDayConvention.NONE:
        return d
    if conv is BusinessDayConvention.FOLLOWING:
        return _roll(d, 1, holidays)
    if conv is BusinessDayConvention.PRECEDING:
        return _roll(d, -1, holidays)
    if conv is BusinessDayConvention.MODIFIED_FOLLOWING:
        rolled = _roll(d, 1, holidays)
        if rolled.month != d.month:      # never cross into the next month
            rolled = _roll(d, -1, holidays)
        return rolled
    raise ValueError(f"unsupported convention {conv}")