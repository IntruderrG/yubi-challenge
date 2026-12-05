from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, settings, strategies as st

from bondengine.bond import Bond
from bondengine.pricing import accrued_interest, price_from_yield


def mk(**kw):
    base = dict(face=Decimal(100), coupon_rate=Decimal("0.06"),
                issue_date=date(2024, 1, 15), maturity_date=date(2027, 1, 15), frequency=2)
    base.update(kw)
    return Bond(**base)


def test_par_bond_prices_at_100():
    r = price_from_yield(mk(), date(2024, 1, 15), Decimal("0.06"))
    assert abs(r.clean - 100) < Decimal("1e-20")


def test_clean_plus_accrued_is_dirty():
    r = price_from_yield(mk(), date(2025, 4, 20), Decimal("0.07"))
    assert r.clean + r.accrued == r.dirty


def test_accrued_three_months_30_360():
    assert accrued_interest(mk(), date(2024, 4, 15)) == Decimal("1.5")


def test_accrued_zero_on_coupon_date():
    assert accrued_interest(mk(), date(2024, 7, 15)) == 0


def test_zero_coupon_formula():
    b = mk(coupon_rate=Decimal(0))
    r = price_from_yield(b, date(2024, 1, 15), Decimal("0.05"))
    expected = Decimal(100) / (Decimal("1.025") ** 6)
    assert abs(r.dirty - expected) < Decimal("1e-20")


def test_price_falls_when_yield_rises():
    s = date(2024, 5, 3)
    assert (price_from_yield(mk(), s, Decimal("0.05")).clean
            > price_from_yield(mk(), s, Decimal("0.06")).clean
            > price_from_yield(mk(), s, Decimal("0.07")).clean)


def test_negative_yield_allowed():
    assert price_from_yield(mk(), date(2024, 1, 15), Decimal("-0.01")).clean > 100


def test_settle_at_or_after_maturity_raises():
    with pytest.raises(ValueError):
        price_from_yield(mk(), date(2027, 1, 15), Decimal("0.06"))


def test_settle_before_issue_raises():
    with pytest.raises(ValueError):
        price_from_yield(mk(), date(2023, 12, 1), Decimal("0.06"))


@settings(max_examples=60, deadline=None)
@given(settle=st.dates(min_value=date(2024, 1, 15), max_value=date(2026, 12, 31)),
       y=st.decimals(min_value=Decimal("-0.02"), max_value=Decimal("0.30"), places=4))
def test_invariants_random(settle, y):
    r = price_from_yield(mk(), settle, y)
    assert 0 <= r.accrued <= Decimal(3) + Decimal("0.0001")
    assert r.clean + r.accrued == r.dirty
    assert r.dirty > 0