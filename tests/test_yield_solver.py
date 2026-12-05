from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, settings, strategies as st

from bondengine.bond import Bond
from bondengine.pricing import price_from_yield
from bondengine.yield_solver import solve_yield


def mk(**kw):
    base = dict(face=Decimal(100), coupon_rate=Decimal("0.06"),
                issue_date=date(2024, 1, 15), maturity_date=date(2027, 1, 15), frequency=2)
    base.update(kw)
    return Bond(**base)


def test_par_price_gives_coupon_yield():
    r = solve_yield(mk(), date(2024, 1, 15), Decimal(100))
    assert abs(r.ytm - Decimal("0.06")) < Decimal("1e-10")


def test_discount_bond_has_higher_yield_than_coupon():
    assert solve_yield(mk(), date(2024, 1, 15), Decimal(95)).ytm > Decimal("0.06")


def test_premium_bond_has_lower_yield():
    assert solve_yield(mk(), date(2024, 1, 15), Decimal(105)).ytm < Decimal("0.06")


def test_negative_yield_solves():
    p = price_from_yield(mk(), date(2024, 1, 15), Decimal("-0.01")).clean
    assert abs(solve_yield(mk(), date(2024, 1, 15), p).ytm - Decimal("-0.01")) < Decimal("1e-10")


def test_zero_coupon_closed_form():
    b = mk(coupon_rate=Decimal(0))
    r = solve_yield(b, date(2024, 1, 15), Decimal(90))
    expected = 2 * ((Decimal(100) / Decimal(90)) ** (Decimal(1) / 6) - 1)
    assert abs(r.ytm - expected) < Decimal("1e-10")


def test_impossible_prices_raise():
    with pytest.raises(ValueError):
        solve_yield(mk(), date(2024, 1, 15), Decimal("1e60"))     # above max attainable
    with pytest.raises(ValueError):
        solve_yield(mk(), date(2024, 1, 15), Decimal("0.0001"))   # below min attainable
    with pytest.raises(ValueError):
        solve_yield(mk(), date(2024, 1, 15), Decimal("0"))        # non-positive


def test_bad_guess_still_converges():
    r = solve_yield(mk(), date(2024, 1, 15), Decimal(97), guess=Decimal("5"))
    assert abs(price_from_yield(mk(), date(2024, 1, 15), r.ytm).clean - 97) < Decimal("1e-10")


@settings(max_examples=40, deadline=None)
@given(settle=st.dates(min_value=date(2024, 1, 15), max_value=date(2026, 12, 31)),
       y=st.decimals(min_value=Decimal("-0.02"), max_value=Decimal("0.40"), places=4))
def test_price_yield_round_trip(settle, y):
    b = mk()
    clean = price_from_yield(b, settle, y).clean
    r = solve_yield(b, settle, clean)
    assert abs(r.ytm - y) < Decimal("1e-9")