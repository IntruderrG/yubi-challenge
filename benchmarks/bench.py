"""Benchmarks. Run:  python benchmarks/bench.py   (from repo root)"""
import os
import platform
import statistics
import sys
import time
from datetime import date
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np  # noqa: E402

from bondengine.batch import prepare_batch, price_batch  # noqa: E402
from bondengine.pricing import price_from_yield  # noqa: E402
from bondengine.sampledata import generate_bonds  # noqa: E402
from bondengine.yield_solver import solve_yield  # noqa: E402


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p / 100 * len(xs)))]


def timeit(fn):
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


def main():
    print("=== Environment ===")
    print(f"python {platform.python_version()} | numpy {np.__version__} | "
          f"{platform.system()} {platform.machine()} | cpus {os.cpu_count()}")
    print("data: seeded random bonds (seed=1), 400..10950-day tenors, freq {1,2,4,12}, "
          "6 day-count conventions, yields -1%..15%\n")

    # 1. exact Decimal path: per-bond latency (schedule generation included)
    items = generate_bonds(2000, seed=1)
    lat = [timeit(lambda b=b, s=s, y=y: price_from_yield(b, s, y)) * 1e6 for b, s, y in items]
    print("=== Exact Decimal path: price one bond (incl. schedule build) ===")
    print(f"n=2000  p50 {pct(lat, 50):.0f} us | p95 {pct(lat, 95):.0f} us | p99 {pct(lat, 99):.0f} us"
          f" | throughput {1e6 / statistics.mean(lat):,.0f} bonds/s")

    # 2. yield solver
    sub = items[:300]
    iters = []
    t_solve = []
    for b, s, y in sub:
        clean = price_from_yield(b, s, y).clean
        t0 = time.perf_counter()
        r = solve_yield(b, s, clean)
        t_solve.append((time.perf_counter() - t0) * 1e3)
        iters.append(r.iterations)
    print("\n=== Yield solver (price -> yield) ===")
    print(f"n=300  iterations mean {statistics.mean(iters):.1f}, max {max(iters)} | "
          f"latency p50 {pct(t_solve, 50):.1f} ms, p99 {pct(t_solve, 99):.1f} ms")

    # 3. batch: prepare (cold) and price (hot)
    N = 10_000
    big = generate_bonds(N, seed=2)
    settle = date(2020, 6, 30)
    bonds = [b for b, _, _ in big]
    ytms = np.array([float(y) for _, _, y in big])
    t0 = time.perf_counter()
    prep = prepare_batch(bonds, settle)
    t_prep = time.perf_counter() - t0
    valid = int(prep.valid.sum())
    print(f"\n=== NumPy batch path (N={N:,}, {valid:,} valid on settle {settle}) ===")
    print(f"prepare (cold, Python schedule build): {t_prep:.2f} s  ->  {N / t_prep:,.0f} bonds/s")

    reps = 100
    runs = []
    for _ in range(reps):
        t = time.perf_counter()
        price_batch(prep, ytms)
        runs.append(time.perf_counter() - t)
    per_call = statistics.median(runs)
    print(f"price (hot): {N:,} bonds per call | p50 {per_call * 1e3:.2f} ms | "
          f"p99 {pct(runs, 99) * 1e3:.2f} ms | {N / per_call:,.0f} prices/s")

    scen = 50
    t0 = time.perf_counter()
    for s in range(scen):
        price_batch(prep, ytms + (s - 25) * 1e-4)
    t_scen = time.perf_counter() - t0
    print(f"{scen}-scenario yield ladder over {N:,} bonds = {N * scen:,} prices in "
          f"{t_scen:.2f} s -> {N * scen / t_scen:,.0f} prices/s")

    exact_per_bond = statistics.mean(lat) / 1e6
    print(f"speedup of hot batch pricing vs exact Decimal per-bond path: "
          f"{exact_per_bond / (per_call / N):,.0f}x")

    # 4. parity on a sample
    _, dirty = price_batch(prep, ytms)
    worst = 0.0
    checked = 0
    for i in range(0, N, 20):
        if prep.valid[i]:
            exact = price_from_yield(bonds[i], settle, Decimal(repr(float(ytms[i])))).dirty
            worst = max(worst, abs(float(exact) - dirty[i]))
            checked += 1
    print(f"\n=== Parity (float64 vs Decimal) ===\nchecked {checked} bonds, max |dirty diff| = {worst:.2e} per 100 face")


if __name__ == "__main__":
    main()