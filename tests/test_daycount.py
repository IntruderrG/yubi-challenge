from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from bondengine.daycount import DayCount, day_count_days, year_fraction

dates = st.dates(min_value=date(1990, 1, 1), max_value=date(2100, 12, 31))


def test_30_360_bond_feb_end():
    assert day_count_days(date(2024, 1, 31), date(2024, 2, 29), DayCount.THIRTY_360_BOND) == 29


def test_bond_vs_european_differ_on_31st():
    a, b = date(2024, 1, 15), date(2024, 3, 31)
    assert day_count_days(a, b, DayCount.THIRTY_360_BOND) == 76
    assert day_count_days(a, b, DayCount.THIRTY_E_360) == 75


def test_act_360_and_365f_leap_year():
    a, b = date(2024, 1, 1), date(2024, 7, 1)
    assert year_fraction(a, b, DayCount.ACT_360) == Decimal(182) / Decimal(360)
    assert year_fraction(a, b, DayCount.ACT_365F) == Decimal(182) / Decimal(365)


def test_act_act_isda_full_leap_year_is_exactly_one():
    assert year_fraction(date(2024, 1, 1), date(2025, 1, 1), DayCount.ACT_ACT_ISDA) == 1


def test_act_act_icma_semiannual_quarter():
    yf = year_fraction(
        date(2024, 1, 15), date(2024, 4, 15), DayCount.ACT_ACT_ICMA,
        ref_start=date(2024, 1, 15), ref_end=date(2024, 7, 15), frequency=2,
    )
    assert yf == Decimal("0.25")


def test_icma_requires_reference_period():
    with pytest.raises(ValueError):
        year_fraction(date(2024, 1, 1), date(2024, 2, 1), DayCount.ACT_ACT_ICMA)


def test_reversed_dates_raise():
    with pytest.raises(ValueError):
        year_fraction(date(2024, 2, 1), date(2024, 1, 1), DayCount.ACT_360)


@given(d=dates)
def test_zero_length_is_zero(d):
    for conv in (DayCount.THIRTY_360_BOND, DayCount.THIRTY_E_360,
                 DayCount.ACT_360, DayCount.ACT_365F, DayCount.ACT_ACT_ISDA):
        assert year_fraction(d, d, conv) == 0


@given(st.lists(dates, min_size=3, max_size=3).map(sorted))
def test_act_act_isda_is_additive(ds):
    a, b, c = ds
    whole = year_fraction(a, c, DayCount.ACT_ACT_ISDA)
    parts = year_fraction(a, b, DayCount.ACT_ACT_ISDA) + year_fraction(b, c, DayCount.ACT_ACT_ISDA)
    assert abs(whole - parts) < Decimal("1e-20")


@given(st.lists(dates, min_size=2, max_size=2).map(sorted))
def test_year_fraction_never_negative(ds):
    a, b = ds
    for conv in (DayCount.THIRTY_360_BOND, DayCount.THIRTY_E_360,
                 DayCount.ACT_360, DayCount.ACT_365F, DayCount.ACT_ACT_ISDA):
        assert year_fraction(a, b, conv) >= 0