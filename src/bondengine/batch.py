"""Vectorised pricing for many bonds at once (NumPy float64 fast path).

Two phases, like a kitchen: PREPARE (slow, per-bond Python/Decimal: build the
calendar, count days) happens once; PRICE (fast, pure NumPy) can then be repeated
for any yields/scenarios. Terms rarely change, yields change every second, so the
hot path is the PRICE phase.

Padding: every bond is padded to the longest schedule with zero-amount flows, so the
whole batch is one rectangular array and a single array expression prices it.
Invalid bonds (matured, before issue) become NaN rows; they never break the batch.
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Sequence, Tuple

import numpy as np

from .bond import Bond
from .daycount import day_count_days
from .pricing import _remaining, accrued_interest
from .schedule import generate_schedule


@dataclass(frozen=True, eq=False)
class PreparedBatch:
    amounts: np.ndarray     # (n, m) cash flow amounts, 0-padded
    exps: np.ndarray        # (n, m) discount exponents (w + k), 0-padded
    freq: np.ndarray        # (n,) coupons per year
    accrued: np.ndarray     # (n,) accrued interest
    valid: np.ndarray       # (n,) bool
    errors: Dict[int, str] = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.freq)


def _prepare_one(bond: Bond, settle: date) -> Tuple[List[float], List[float], float]:
    flows = generate_schedule(bond)
    rem = _remaining(flows, settle)
    if not rem:
        raise ValueError("settlement is on/after maturity")
    first = rem[0]
    if settle < first.accrual_start:
        raise ValueError("settlement is before issue date")
    period_days = day_count_days(first.ref_start, first.ref_end, bond.day_count)
    w = Decimal(day_count_days(settle, first.accrual_end, bond.day_count)) / Decimal(period_days)
    amounts = [float(cf.amount) for cf in rem]
    exps = [float(w + k) for k in range(len(rem))]
    return amounts, exps, float(accrued_interest(bond, settle, flows))


def prepare_batch(bonds: Sequence[Bond], settle: date) -> PreparedBatch:
    rows: List[Tuple[List[float], List[float], float]] = []
    errors: Dict[int, str] = {}
    for i, b in enumerate(bonds):
        try:
            rows.append(_prepare_one(b, settle))
        except ValueError as e:
            errors[i] = str(e)
            rows.append(([], [], 0.0))
    n = len(bonds)
    m = max((len(r[0]) for r in rows), default=1) or 1
    amounts = np.zeros((n, m))
    exps = np.zeros((n, m))
    accrued = np.zeros(n)
    for i, (a, e, acc) in enumerate(rows):
        amounts[i, :len(a)] = a
        exps[i, :len(e)] = e
        accrued[i] = acc
    valid = np.array([i not in errors for i in range(n)], dtype=bool)
    freq = np.array([b.frequency for b in bonds], dtype=float)
    return PreparedBatch(amounts, exps, freq, accrued, valid, errors)


def price_batch(prep: PreparedBatch, ytms) -> Tuple[np.ndarray, np.ndarray]:
    """Returns (clean, dirty). ytms: scalar or array of length n. NaN where invalid."""
    y = np.broadcast_to(np.asarray(ytms, dtype=float), (prep.n,))
    base = 1.0 + y / prep.freq
    ok = prep.valid & (base > 0)
    safe = np.where(ok, base, 1.0)
    dirty = (prep.amounts * safe[:, None] ** (-prep.exps)).sum(axis=1)
    dirty = np.where(ok, dirty, np.nan)
    return dirty - prep.accrued, dirty