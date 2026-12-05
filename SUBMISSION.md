# Submission: Problem 1 – High-Precision Bond Pricing Engine

**Candidate Name:** [Gauravendra Dev Tripathi]
**Institution & Roll Identifier:** VIT Bhopal | [23BAI10662]
**GitHub Repository Link:** [https://github.com/IntruderrG/yubi-challenge/tree/main]
**Target Commit Hash:** [080fe5cd39517d85b8924a2a4f3e2dd04e60c53f]

## 1. Problem Definition

Price bonds deterministically and fast from term sheets: schedules, day-counts, accrued interest, clean/dirty price, yield, risk, curve pricing and price elasticity. "Correct" means reproducible results with provable invariants; "fast" means repricing large books as yields move.

## 2. Solution Approach with Use Case

Use case: a desk reprices its book whenever yields move.

1. Load a JSON of bonds (terms plus a yield or clean price), a settlement date and a zero curve.
2. Each term sheet is validated; a bad bond is rejected with a reason and never stops the run.
3. Schedules are built backward from maturity.
4. The engine prices exactly (Decimal) or solves yield from a quoted price, then reports accrued, risk and curve price.
5. For a whole book, schedules are prepared once and repriced with NumPy.

Trade-offs: Decimal (exact) and float64 (fast) are tied by a parity test. Newton gives speed, bisection guarantees convergence.

## 3. User Interface

Command-line only: JSON in, text table out.

## 4. System Architecture & Technical Approach

- **Pricing:** Dirty = Σ CFₖ / (1+y/f)^(w+k), where w is the fraction of the current period remaining. Accrued = face·c·yearfrac(period start, settle); clean = dirty − accrued. Full coupons pay face·c/f; stubs use the day-count fraction.
- **Schedule:** each date is computed directly from maturity, so month-end clamping never drifts. Supports end-of-month rule, business-day adjustment, short first stubs.
- **Yield:** price is strictly decreasing in yield, so the root is unique. Newton runs inside a bracket (−f, 10]; if a step leaves it, bisect.
- **Risk:** ±1bp central differences on dirty price give duration, convexity, DV01.
- **Curve:** continuously compounded zero rates, linear interpolation, flat extrapolation, DF = exp(−z·t).
- **Elasticity:** the brief leaves it undefined, so I assumed Q = A·P^ε; ln Q = a + ε·ln P, ε by OLS, 95% interval by seeded bootstrap. The demo uses synthetic orders, not real data.
- **Structures:** frozen dataclasses, Decimal (precision 40), padded 2-D NumPy arrays so one expression prices a batch.

## 5. Invariants, Concurrency & Edge Conditions

Tested by 67 tests, including Hypothesis property tests:

- Par bond on a coupon date prices at 100.
- clean + accrued = dirty exactly; 0 ≤ accrued ≤ coupon.
- Price falls as yield rises; price → yield → price round-trips within 1e-9.
- Zero-coupon duration equals maturity; convexity matches closed form.
- float64 matches Decimal within 1e-8 (observed 2.8e-12).
- Deterministic: all randomness seeded.
- An invalid bond becomes a NaN row and never affects others.

Edge cases: leap-day and month-end maturities, stubs, weekend/holiday rolls, zero coupon, negative yields, settlement on a coupon date, matured or pre-issue settlement, impossible prices.

## 6. Empirical Benchmarks

Environment: Windows AMD64, 12 CPUs, Python 3.12.10, NumPy 2.1.3.
