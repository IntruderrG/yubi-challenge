from datetime import date
from decimal import Decimal

import pytest

from bondengine.bond import Bond
from bondengine.curve import ZeroCurve, price_from_curve
from bondengine.pricing import price_from_yield

V = date(2024, 1, 15)


def mk(**kw):
    base = dict(face=Decimal(100), coupon_rate=Decimal("0.06"),
                issue_date=V, maturity_date=date(2027, 1, 15), frequency=2)
    base.update(kw)
    return Bond(**base)


def flat(rate):
    return ZeroCurve.from_quotes(V, [("1", rate), ("10", rate)])


def test_zero_rates_give_undiscounted_sum():
    r = price_from_curve(mk(), V, flat("0"))
    assert r.dirty == Decimal(118)            # 100 principal + 6 coupons of 3


def test_flat_curve_discount_factor():
    df = flat("0.05").discount_factor(date(2025, 1, 14))   # 365 days
    assert abs(df - (Decimal("-0.05")).exp()) < Decimal("1e-20")


def test_linear_interpolation_and_flat_extrapolation():
    c = ZeroCurve.from_quotes(V, [("1", "0.04"), ("3", "0.06")])
    assert c.zero_rate(Decimal("2")) == Decimal("0.05")
    assert c.zero_rate(Decimal("0.1")) == Decimal("0.04")
    assert c.zero_rate(Decimal("30")) == Decimal("0.06")


def test_higher_rates_lower_price():
    assert (price_from_curve(mk(), V, flat("0.03")).dirty
            > price_from_curve(mk(), V, flat("0.05")).dirty
            > price_from_curve(mk(), V, flat("0.08")).dirty)


def test_spread_lowers_price():
    c = flat("0.05")
    assert price_from_curve(mk(), V, c, Decimal("0.01")).dirty < price_from_curve(mk(), V, c).dirty


def test_zero_spread_equals_no_spread():
    c = flat("0.05")
    assert price_from_curve(mk(), V, c, Decimal(0)).dirty == price_from_curve(mk(), V, c).dirty


def test_curve_price_close_to_equivalent_yield_price():
    # 5% continuous == 2 * (exp(0.025) - 1) semiannual-compounded yield
    y = 2 * (Decimal("0.025").exp() - 1)
    a = price_from_curve(mk(), V, flat("0.05")).dirty
    b = price_from_yield(mk(), V, y).dirty
    assert abs(a - b) < Decimal("0.1")         # differ only by day-count of time


def test_clean_plus_accrued_is_dirty():
    r = price_from_curve(mk(), date(2024, 5, 3), flat("0.05"))
    assert r.clean + r.accrued == r.dirty


def test_bad_curves_rejected():
    with pytest.raises(ValueError):
        ZeroCurve(V, ())
    with pytest.raises(ValueError):
        ZeroCurve.from_quotes(V, [("2", "0.05"), ("2", "0.06")])
    with pytest.raises(ValueError):
        ZeroCurve.from_quotes(V, [("-1", "0.05")])


def test_matured_settlement_raises():
    with pytest.raises(ValueError):
        price_from_curve(mk(), date(2027, 1, 15), flat("0.05"))