from datetime import date
from decimal import Decimal

import numpy as np

from bondengine.batch import prepare_batch, price_batch
from bondengine.bond import Bond
from bondengine.pricing import price_from_yield
from bondengine.sampledata import generate_bonds


def test_parity_with_exact_decimal_path():
    """The fast float path must agree with the exact Decimal path on random bonds."""
    worst = 0.0
    for seed in range(5):
        items = generate_bonds(120, seed=seed)
        settle = items[0][1]
        bonds = [b for b, _, _ in items]
        ytms = np.array([float(y) for _, _, y in items])
        prep = prepare_batch(bonds, settle)
        clean, dirty = price_batch(prep, ytms)
        for i, (b, _, y) in enumerate(items):
            if not prep.valid[i]:
                assert np.isnan(clean[i])
                continue
            exact = price_from_yield(b, settle, y)
            worst = max(worst, abs(float(exact.dirty) - dirty[i]),
                        abs(float(exact.clean) - clean[i]))
    assert worst < 1e-8, worst


def test_invalid_bond_is_nan_and_does_not_poison_batch():
    good = Bond(Decimal(100), Decimal("0.06"), date(2024, 1, 15), date(2027, 1, 15), 2)
    matured = Bond(Decimal(100), Decimal("0.06"), date(2020, 1, 15), date(2023, 1, 15), 2)
    prep = prepare_batch([good, matured, good], date(2024, 5, 3))
    clean, _ = price_batch(prep, 0.07)
    assert list(prep.errors) == [1]
    assert np.isnan(clean[1]) and np.isfinite(clean[0]) and clean[0] == clean[2]


def test_scalar_or_vector_yield_and_shapes():
    good = Bond(Decimal(100), Decimal("0.06"), date(2024, 1, 15), date(2027, 1, 15), 2)
    prep = prepare_batch([good, good], date(2024, 1, 15))
    c1, d1 = price_batch(prep, 0.06)
    c2, d2 = price_batch(prep, np.array([0.06, 0.05]))
    assert c1.shape == c2.shape == (2,)
    assert abs(c1[0] - 100) < 1e-9 and c2[1] > c2[0]


def test_yield_below_discount_limit_is_nan_not_crash():
    good = Bond(Decimal(100), Decimal("0.06"), date(2024, 1, 15), date(2027, 1, 15), 2)
    prep = prepare_batch([good], date(2024, 1, 15))
    clean, _ = price_batch(prep, -2.5)      # 1 + y/2 < 0
    assert np.isnan(clean[0])


def test_empty_batch():
    prep = prepare_batch([], date(2024, 1, 15))
    clean, dirty = price_batch(prep, 0.05)
    assert clean.shape == (0,)