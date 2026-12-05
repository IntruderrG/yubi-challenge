"""Price elasticity of demand: constant-elasticity model  Q = A * P^eps.

Taking logs makes it linear:  ln Q = a + eps * ln P,  so eps is the OLS slope.
Interpretation: a 1% price rise changes quantity demanded by about eps %.
The 95% confidence interval is a seeded percentile bootstrap (deterministic).
"""
import math
import random
from dataclasses import dataclass
from typing import List, Sequence, Tuple


@dataclass(frozen=True)
class ElasticityResult:
    elasticity: float
    intercept: float
    r_squared: float
    ci_low: float
    ci_high: float
    n: int

    @property
    def kind(self) -> str:
        e = abs(self.elasticity)
        if abs(e - 1) < 0.05:
            return "unit-elastic"
        return "elastic" if e > 1 else "inelastic"


def _ols(x: List[float], y: List[float]) -> Tuple[float, float, float]:
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0:
        raise ValueError("prices have no variation; elasticity is undefined")
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_tot = sum((b - my) ** 2 for b in y)
    ss_res = sum((b - (intercept + slope * a)) ** 2 for a, b in zip(x, y))
    r2 = 1.0 if ss_tot == 0 else 1 - ss_res / ss_tot
    return slope, intercept, r2


def estimate_elasticity(prices: Sequence[float], quantities: Sequence[float],
                        n_boot: int = 1000, seed: int = 42,
                        confidence: float = 0.95) -> ElasticityResult:
    if len(prices) != len(quantities):
        raise ValueError("prices and quantities must have the same length")
    if len(prices) < 3:
        raise ValueError("need at least 3 observations")
    if any(p <= 0 for p in prices) or any(q <= 0 for q in quantities):
        raise ValueError("prices and quantities must be positive")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be in (0, 1)")

    lx = [math.log(p) for p in prices]
    ly = [math.log(q) for q in quantities]
    slope, intercept, r2 = _ols(lx, ly)

    rng = random.Random(seed)
    n = len(lx)
    est: List[float] = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        bx, by = [lx[i] for i in idx], [ly[i] for i in idx]
        try:
            est.append(_ols(bx, by)[0])
        except ValueError:          # degenerate resample (all same price)
            continue
    est.sort()
    if not est:
        raise ValueError("bootstrap failed: prices have too little variation")
    alpha = (1 - confidence) / 2
    lo = est[int(alpha * (len(est) - 1))]
    hi = est[int((1 - alpha) * (len(est) - 1))]
    return ElasticityResult(slope, intercept, r2, lo, hi, n)


def demand_change_pct(elasticity: float, price_change_pct: float) -> float:
    """Exact % change in quantity for a % change in price under Q = A*P^eps."""
    factor = 1 + price_change_pct / 100
    if factor <= 0:
        raise ValueError("price cannot fall by 100% or more")
    return (factor ** elasticity - 1) * 100


def synthetic_orders(true_elasticity: float, n: int = 300, seed: int = 7,
                     base_price: float = 100.0, base_qty: float = 1000.0,
                     noise: float = 0.10) -> Tuple[List[float], List[float]]:
    """Reproducible demo data: Q = base_qty * (P/base_price)^eps * lognormal noise."""
    rng = random.Random(seed)
    prices = [base_price * rng.uniform(0.8, 1.2) for _ in range(n)]
    qtys = [base_qty * (p / base_price) ** true_elasticity * math.exp(rng.gauss(0, noise))
            for p in prices]
    return prices, qtys