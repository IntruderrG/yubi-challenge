# Yubi Challenge: Problem 1, High-Precision Bond Pricing Engine

A deterministic bond pricing engine. Money math uses `Decimal` (no float drift).
A NumPy fast path prices many bonds at once, and an automated parity test proves
both paths agree.

## Run (one command)

    make run

Builds the container, runs the full test suite, prices the sample bonds and prints
benchmarks. Total runtime is well under 3 minutes.

Without `make`:

    docker build -t yubi-bond-engine .
    docker run --rm yubi-bond-engine

Local run, Python 3.12:

    pip install -r requirements.txt
    python -m pytest -q
    PYTHONPATH=src python -m bondengine.cli data/sample_bonds.json
    python benchmarks/bench.py

## Execution flow

    bonds JSON ──► Bond (validated term sheet)
                      │
                      ▼
              schedule.py: dates built backward from maturity,
              month-end rules, business-day adjustment, stub periods
                      │
          ┌───────────┼─────────────────┬───────────────┐
          ▼           ▼                 ▼               ▼
     pricing.py   yield_solver.py   curve.py        risk.py
     clean/dirty  price -> yield    price off a     duration,
     accrued      Newton+bisection  zero curve      convexity, DV01
          │
          ▼
     batch.py: prepare once (Python), price many (NumPy)
     elasticity.py: demand elasticity with bootstrap CI

## Modules (`src/bondengine/`)

| Module            | Purpose                                                    |
| ----------------- | ---------------------------------------------------------- |
| `daycount.py`     | 30/360, 30E/360, ACT/360, ACT/365F, ACT/ACT ISDA & ICMA    |
| `businessdays.py` | Following, Modified Following, Preceding, holiday sets     |
| `bond.py`         | Validated term sheet                                       |
| `schedule.py`     | Cash-flow schedule (backward from maturity, EOM, stubs)    |
| `pricing.py`      | Clean / dirty price and accrued interest                   |
| `yield_solver.py` | YTM: Newton-Raphson with bisection fallback                |
| `risk.py`         | Macaulay / modified duration, convexity, DV01              |
| `curve.py`        | Zero curve, interpolation, curve-based pricing with spread |
| `elasticity.py`   | Constant-elasticity demand model, bootstrap CI             |
| `batch.py`        | Vectorised NumPy pricing with NaN isolation of bad bonds   |
| `cli.py`          | Command-line runner                                        |

## Key conventions

- All money math is `Decimal` (precision 40). The NumPy path is float64 and is
  checked against the exact path in tests.
- Full coupon periods pay `face x rate / frequency`. Day-count fractions are used
  for stub periods and accrued interest.
- A coupon whose period ends on the settlement date has already been paid, so
  accrued interest is 0 that day.
- Yield is annual, compounded at the coupon frequency (street convention).

## Tests

    python -m pytest -q

Covers unit tests, edge cases (leap years, month-ends, stubs, zero coupon,
negative yields, matured bonds), property-based tests (Hypothesis) and the
Decimal-vs-NumPy parity invariant.
