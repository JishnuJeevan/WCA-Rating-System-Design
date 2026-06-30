# TODO

## Phase 1 — Data Analysis (current phase)

- [ ] Write `analysis/pipeline.py` — implement all formula functions:
  - Base Score (`1 / average`; fall back to `best` when `average = 0`)
  - Round Score (base score + beaten - ahead; DNF handling configurable)
  - Competition Rating (sum of round scores)
  - Career Rating (cumulative sum of competition ratings)
  - Performance Rating (half-life weighted average of last N competitions, normalized)

- [ ] Run analysis notebooks in order. After each: update the Findings cell in the notebook and write the corresponding section in `analysis/report.md`.
  - [ ] `01_dnf_handling.ipynb` — **do this first**, its decision affects all other analyses
  - [ ] `02_competition_strength.ipynb`
  - [ ] `03_rating_farming.ipynb`
  - [ ] `04_n_parameter.ipynb`
  - [ ] `05_half_life.ipynb`
  - [ ] `06_rating_distribution.ipynb`
  - [ ] `07_stability_check.ipynb`

- [ ] Lock in the three open parameters based on analysis results:
  - DNF handling approach (1 or 2)
  - N value (5, 10, or 20)
  - half_life_days (365 or 730)

## Phase 2 — Website (after analysis is complete)

- [ ] Design website architecture (TBD after analysis)
- [ ] Build and deploy public website
