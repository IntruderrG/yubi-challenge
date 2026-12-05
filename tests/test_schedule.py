from datetime import date
from decimal import Decimal

from bondengine.bond import Bond
from bondengine.businessdays import BusinessDayConvention as B, adjust
from bondengine.schedule import generate_schedule, shift_months


def mk(**kw):
    base = dict(face=Decimal(100), coupon_rate=Decimal("0.06"),
                issue_date=date(2024, 1, 15), maturity_date=date(2027, 1, 15), frequency=2)
    base.update(kw)
    return Bond(**base)


def test_basic_semiannual_schedule():
    fl = generate_schedule(mk())
    assert len(fl) == 6
    assert fl[0].accrual_end == date(2024, 7, 15)
    assert fl[-1].principal == 100
    assert all(cf.coupon == Decimal(3) for cf in fl)


def test_principal_only_at_maturity():
    fl = generate_schedule(mk())
    assert sum(cf.principal for cf in fl) == 100


def test_month_end_roll_does_not_drift():
    b = mk(issue_date=date(2023, 8, 31), maturity_date=date(2025, 2, 28))
    ends = [cf.accrual_end for cf in generate_schedule(b)]
    assert ends == [date(2024, 2, 29), date(2024, 8, 31), date(2025, 2, 28)]


def test_shift_months_clamps():
    assert shift_months(date(2024, 8, 31), 6, eom=False) == date(2025, 2, 28)
    assert shift_months(date(2024, 1, 30), 1, eom=False) == date(2024, 2, 29)


def test_short_first_stub():
    b = mk(issue_date=date(2024, 3, 1))
    fl = generate_schedule(b)
    assert fl[0].accrual_start == date(2024, 3, 1)
    assert fl[0].accrual_end == date(2024, 7, 15)
    assert fl[0].coupon < Decimal(3)


def test_modified_following_stays_in_month():
    sat_month_end = date(2024, 8, 31)  # Saturday
    assert adjust(sat_month_end, B.FOLLOWING) == date(2024, 9, 2)
    assert adjust(sat_month_end, B.MODIFIED_FOLLOWING) == date(2024, 8, 30)


def test_holiday_pushes_payment():
    b = mk(holidays=frozenset({date(2024, 7, 15)}))
    assert generate_schedule(b)[0].pay_date == date(2024, 7, 16)


def test_zero_coupon_has_no_coupons():
    fl = generate_schedule(mk(coupon_rate=Decimal(0)))
    assert all(cf.coupon == 0 for cf in fl)