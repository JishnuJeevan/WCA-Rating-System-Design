# TODO

## Phase 1 — Data Analysis (current phase)

- [x] Write `analysis/pipeline.py` — implement all formula functions:
  - Base Score (`1 / average`; fall back to `best` when `average = 0`; BLD events always use `best`)
  - Round Score (base score + beaten - ahead; DNF handling configurable, `auto` mode picks per-event default)
  - Competition Rating (sum of round scores)
  - Career Rating (cumulative sum of competition ratings)
  - Performance Rating (half-life weighted average of last N competitions, normalized)

- [ ] Run analysis notebooks in order. After each: update the Findings cell in the notebook and write the corresponding section in `analysis/report.md`.
  - [x] `01_dnf_handling.ipynb` — **do this first**, its decision affects all other analyses. Decision: `exclude` for BLD events, `zero` for all others. Also fixed a Base Score input bug found along the way (BLD events must use `best`, not `average`).
  - [x] `02_competition_strength.ipynb` — main test: Max Park's Worlds Competition Ratings (33x–76x higher than his 20-person local win) confirm Worlds outweighs a small local. Bonus test: Max Park won both CubingUSA All Stars 2025 (invite-only, 32-person elite field) and CubingUSA Nationals 2023 (1014-person open field) — Nationals scored 16.6x higher, confirming field size dominates field speed by design. No formula change.
  - [x] `03_rating_farming.ipynb` — Career Rating's cumulative bias toward competing more is not exploitable. Real example: Caio Hideaki Sato (Brazil, world #39, smaller regional scene — South America's own continental champs, SAC2026, had only 413 competitors vs. 1000+ at a typical US/Chinese national) has 59 small-field (≤50) competitions out of 134 total, contributing 29.8% of his final Career Rating (a large comp is still worth ~11x a small one for him). Comparison: Seung Hyuk Nahm (Korea, world #31, majors-only, 3 small comps) ends up with a higher Career Rating (22.45 vs. 7.82) despite fewer total competitions. Second real example: Ryan Pilat (weekly, 10yr career) vs. Feliks Zemdegs (monthly, 17yr career) — Ryan is now marginally faster with overlapping recent Performance Ratings, but still 33% behind on Career Rating, since tenure + large-comp exposure (not attendance frequency) drive the total. Re-run with small redefined as ≤50 (from ≤30, since 50 is the practical minimum registration cap for small comps) — same decision, magnitudes shifted (see `report.md` §3). No formula change.
  - [x] `04_n_parameter.ipynb` — Rankings are NOT stable across N: top-100 3x3x3 top-10 overlap is only 6/10 (N=5 vs N=10) and 5/10 (N=5 vs N=20), vs. 9/10 for N=10 vs N=20. Ben Zhao (world #70) ranks dead last (101/101) under N=5 due to an ordinary short cold streak, but 37th under N=10 and 27th under N=20 once stronger older results re-enter the window. Decision: default to N=10 (not N=5 as `CLAUDE.md` suggested for the stable case) — N=10 resolves most of N=5's instability and tracks N=20 closely (Spearman 0.887) without needing as much history. All three N values remain user-selectable.
  - [ ] `05_half_life.ipynb`
  - [ ] `06_rating_distribution.ipynb`
  - [ ] `07_stability_check.ipynb`

- [ ] Lock in the remaining open parameters based on analysis results:
  - [x] DNF handling approach — `exclude` for BLD, `zero` otherwise
  - [x] N value (5, 10, or 20) — default N=10 (all three remain user-selectable)
  - [ ] half_life_days (365 or 730)

## Phase 2 — Website (after analysis is complete)

- [ ] Design website architecture (TBD after analysis)
- [ ] Build and deploy public website
