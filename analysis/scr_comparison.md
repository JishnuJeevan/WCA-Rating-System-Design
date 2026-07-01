# SCR vs WCA Performance Rating System — Comparison

Source: https://speedcuberatings.com/about (fetched 2026-07-01)

---

## What SCR Does

SCR (Speedcube Ratings, designed by James Macdiarmid) rates competitors per event using a Kinch-style percentage score. Updated hourly from WCA public data. Currently top-100 only.

### Formula Steps

1. **Data window**: at least 3 round results from the last 24 months (lookback starts from most recent competition, not current date)
2. **Normalization**: `score = 100 × (World Record / competitor's result)` — WR holder scores 100, all others proportionally lower
3. **Context bonus**: `score × (1 + 0.01 × (placement + record))` — rewards medal finishes and records; sharp scaling for national/continental/world-level competitions; max ~+17% for WR final performances
4. **Recency weighting**: `0.99 ^ days_since` — a result from 90 days ago carries ~40% of current weight
5. **Raw rating**: weighted mean of all normalized, bonus-adjusted scores
6. **Inactivity decay**: after grace periods (90 days for frequent events, 180 for BLD/large cubes, 365 for rare events), ratings decay by `0.9995 ^ (days − grace)`
7. **Ranking**: standard tied-rank semantics

### Known Limitations (per SCR)

- DNFs are not yet factored in — dropped before calculation; understates reliability in BLD, FMC, Clock
- Top-100 only

---

## Core Philosophical Difference

| | SCR | Ours |
|---|---|---|
| **Question answered** | How close to the world record are you? | How did you perform relative to your field? |
| **Benchmark** | World Record | Other competitors in the same round |
| **Field strength** | Approximated via context bonus | Measured directly (sum of Base Scores beaten/lost to) |

---

## Strengths of SCR

- Simple and intuitive — percentages are universally understood
- Self-correcting when WRs are broken (in theory — all old scores adjust)
- Recency decay (`0.99^days`) is clean and continuous
- Context bonus partially accounts for competition prestige

## Weaknesses of SCR

- **Context bonus is a heuristic** — winning a weak national championship gets the same national multiplier as winning a genuinely elite one; field strength is not truly measured
- **DNFs ignored** — admitted limitation; especially problematic for BLD where DNF ≠ bad performance
- **WR dependency** — when a WR is broken, all historical scores silently drop; a competitor's rating can fall without competing
- **Inactivity decay** — ratings actively decrease when you stop competing; past performance is penalized for absence
- **Top-100 only** — not a full ranking system

---

## Strengths of Our System (by contrast)

- **True field-strength measurement** — Round Score literally sums Base Scores of beaten competitors and subtracts those who finished ahead; no approximation needed
- **No WR dependency** — formulas never reference the world record; scores don't shift when WRs are broken
- **DNF handling is first-class** — explicitly tested (notebook 01) before finalizing; configurable approach
- **Covers all competitors**, not just top 100
- **Separates Career Rating (longevity) and Performance Rating (recent form)** — two distinct questions answered separately rather than collapsed into one number
- **No inactivity penalty** — Performance Rating freezes until the competitor attends another competition; past performance is not un-done by absence

---

## Potential Borrowings from SCR

- **`0.99^days` recency decay** — cleaner and more continuous than a stepped half-life; worth considering as an alternative to the half-life parameter we're testing in notebook 05
