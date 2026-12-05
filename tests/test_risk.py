from datetime import date
from decimal import Decimal

from bondengine.bond import Bond
from bondengine.pricing import price_from_yield
from bondengine.risk import risk_measures


def mk(**kw):
    base = dict(face=Decimal(100), coupon_rate=Decimal("0.06"),
                issue_date=date(2024, 1, 15), maturity_date=date(2027, 1, 15), frequency=2)
    base.update(kw)
    return Bond(**base)


def test_zero_coupon_macaulay_equals_maturity():
    r = risk_measures(mk(coupon_rate=Decimal(0)), date(2024, 1, 15), Decimal("0.05"))
    assert abs(r.macaulay - 3) < Decimal("1e-6")


def test_zero_coupon_convexity_closed_form():
    y = Decimal("0.05")
    expected = Decimal(6 * 7) / (4 * (1 + y / 2) ** 2)
    r = risk_measures(mk(coupon_rate=Decimal(0)), date(2024, 1, 15), y)
    assert abs(r.convexity - expected) < Decimal("1e-5")


def test_coupon_bond_duration_below_maturity():
    r = risk_measures(mk(), date(2024, 1, 15), Decimal("0.06"))
    assert 0 < r.macaulay < 3
    assert r.modified < r.macaulay


def test_dv01_predicts_one_bp_move():
    s, y = date(2024, 5, 3), Decimal("0.07")
    r = risk_measures(mk(), s, y)
    actual = (price_from_yield(mk(), s, y).dirty - price_from_yield(mk(), s, y + Decimal("0.0001")).dirty)
    assert abs(r.dv01 - actual) < Decimal("1e-5")


def test_longer_bond_has_longer_duration():
    s, y = date(2024, 1, 15), Decimal("0.06")
    short = risk_measures(mk(maturity_date=date(2026, 1, 15)), s, y).modified
    long_ = risk_measures(mk(maturity_date=date(2034, 1, 15)), s, y).modified
    assert long_ > short