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
  - [ ] `03_rating_farming.ipynb`
  - [ ] `04_n_parameter.ipynb`
  - [ ] `05_half_life.ipynb`
  - [ ] `06_rating_distribution.ipynb`
  - [ ] `07_stability_check.ipynb`

- [ ] Lock in the remaining open parameters based on analysis results:
  - [x] DNF handling approach — `exclude` for BLD, `zero` otherwise
  - [ ] N value (5, 10, or 20)
  - [ ] half_life_days (365 or 730)

## Phase 2 — Website (after analysis is complete)

- [ ] Design website architecture (TBD after analysis)
- [ ] Build and deploy public website
