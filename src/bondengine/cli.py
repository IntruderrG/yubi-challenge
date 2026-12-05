"""Command line entry point:  python -m bondengine.cli data/sample_bonds.json

Reads a JSON file of bonds, prices each (from yield, or solves yield from a clean
price), reports risk, prices off the curve, cross-checks the NumPy fast path and
shows an elasticity demo. A bad bond is reported, never fatal.
"""
import argparse
import json
import sys
from datetime import date
from decimal import Decimal
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from .batch import prepare_batch, price_batch
from .bond import Bond
from .curve import ZeroCurve, price_from_curve
from .daycount import DayCount
from .elasticity import demand_change_pct, estimate_elasticity, synthetic_orders
from .pricing import price_from_yield
from .risk import risk_measures
from .yield_solver import solve_yield


def parse_bond(d: Dict) -> Bond:
    return Bond(
        face=Decimal(d["face"]), coupon_rate=Decimal(d["coupon_rate"]),
        issue_date=date.fromisoformat(d["issue_date"]),
        maturity_date=date.fromisoformat(d["maturity_date"]),
        frequency=int(d["frequency"]), day_count=DayCount(d["day_count"]),
    )


def load(path: str) -> Tuple[date, Optional[ZeroCurve], List[Dict]]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    settle = date.fromisoformat(data["settle"])
    curve = ZeroCurve.from_quotes(settle, data["curve"]) if data.get("curve") else None
    return settle, curve, data["bonds"]


def q(x: Decimal, places: str = "0.0001") -> str:
    return str(x.quantize(Decimal(places)))


def run(path: str, out: Callable[[str], None] = print) -> int:
    settle, curve, rows = load(path)
    out(f"Settlement date: {settle}   ({len(rows)} bonds)\n")
    out(f"{'id':<14}{'ytm %':>9}{'clean':>11}{'accrued':>10}{'dirty':>11}"
        f"{'mod.dur':>9}{'convex':>9}{'dv01':>9}{'curve clean':>13}")
    ok_bonds, ok_ytms = [], []
    failures = 0
    for d in rows:
        try:
            bond = parse_bond(d)
            if "ytm" in d:
                ytm = Decimal(d["ytm"])
                res = price_from_yield(bond, settle, ytm)
            else:
                ytm = solve_yield(bond, settle, Decimal(d["clean_price"])).ytm
                res = price_from_yield(bond, settle, ytm)
            rk = risk_measures(bond, settle, ytm)
            cc = q(price_from_curve(bond, settle, curve).clean) if curve else "-"
            out(f"{d['id']:<14}{q(ytm * 100):>9}{q(res.clean):>11}{q(res.accrued):>10}"
                f"{q(res.dirty):>11}{q(rk.modified, '0.001'):>9}{q(rk.convexity, '0.01'):>9}"
                f"{q(rk.dv01):>9}{cc:>13}")
            ok_bonds.append(bond)
            ok_ytms.append(float(ytm))
        except (ValueError, KeyError) as e:
            failures += 1
            out(f"{d.get('id', '?'):<14}ERROR: {e}")

    # fast path cross-check on the bonds that priced
    if ok_bonds:
        prep = prepare_batch(ok_bonds, settle)
        _, dirty = price_batch(prep, np.array(ok_ytms))
        exact = [float(price_from_yield(b, settle, Decimal(repr(y))).dirty)
                 for b, y in zip(ok_bonds, ok_ytms)]
        out(f"\nNumPy fast path vs exact Decimal path: max |diff| = "
            f"{np.max(np.abs(dirty - np.array(exact))):.2e}")

    # elasticity demo on reproducible synthetic orders
    p, qty = synthetic_orders(true_elasticity=-1.5, n=500, seed=7)
    e = estimate_elasticity(p, qty)
    out(f"\nElasticity demo (synthetic orders, true eps = -1.5, n = {e.n}):")
    out(f"  estimate = {e.elasticity:.3f}   95% CI [{e.ci_low:.3f}, {e.ci_high:.3f}]   "
        f"R^2 = {e.r_squared:.3f}   ({e.kind})")
    out(f"  a 1% price cut changes order volume by {demand_change_pct(e.elasticity, -1):+.2f}%")
    out(f"\nDone: {len(rows) - failures} priced, {failures} rejected with a reason.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="bondengine")
    ap.add_argument("file", help="bonds JSON file, e.g. data/sample_bonds.json")
    args = ap.parse_args(argv)
    return run(args.file)


if __name__ == "__main__":
    sys.exit(main())