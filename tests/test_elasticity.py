import math

import pytest

from bondengine.elasticity import (demand_change_pct, estimate_elasticity,
                                   synthetic_orders)


def test_exact_power_law_recovered():
    prices = [90, 95, 100, 105, 110, 120]
    qtys = [1000 * (p / 100) ** -1.5 for p in prices]
    r = estimate_elasticity(prices, qtys)
    assert abs(r.elasticity + 1.5) < 1e-9
    assert r.r_squared > 0.999999


def test_noisy_data_recovers_truth_inside_ci():
    p, q = synthetic_orders(true_elasticity=-1.5, n=500, noise=0.10)
    r = estimate_elasticity(p, q)
    assert abs(r.elasticity + 1.5) < 0.15
    assert r.ci_low <= -1.5 <= r.ci_high
    assert r.ci_low < r.elasticity < r.ci_high
    assert r.kind == "elastic"


def test_inelastic_classification():
    p, q = synthetic_orders(true_elasticity=-0.4, n=400)
    assert estimate_elasticity(p, q).kind == "inelastic"


def test_deterministic_with_same_seed():
    p, q = synthetic_orders(-1.2)
    assert estimate_elasticity(p, q, seed=1) == estimate_elasticity(p, q, seed=1)


def test_demand_change_formula():
    assert demand_change_pct(-2, 10) == pytest.approx((1.1 ** -2 - 1) * 100)
    assert demand_change_pct(-1, 0) == 0


def test_demand_change_rejects_impossible_price_drop():
    with pytest.raises(ValueError):
        demand_change_pct(-1, -100)


def test_bad_inputs_rejected():
    with pytest.raises(ValueError):
        estimate_elasticity([1, 2], [1, 2])                    # too few points
    with pytest.raises(ValueError):
        estimate_elasticity([1, 2, 3], [1, 2])                 # length mismatch
    with pytest.raises(ValueError):
        estimate_elasticity([1, -2, 3], [1, 2, 3])             # non-positive
    with pytest.raises(ValueError):
        estimate_elasticity([5, 5, 5], [1, 2, 3])              # no price variation


def test_positive_slope_possible():
    prices = [1, 2, 3, 4]
    qtys = [math.exp(0.5 * math.log(p)) for p in prices]
    assert estimate_elasticity(prices, qtys).elasticity > 0