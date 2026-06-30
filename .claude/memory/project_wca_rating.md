---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, resolved decisions, and current phase
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status:** Design phase complete. Code structure scaffolded. Data analysis is the next step — 7 Jupyter notebooks to run before the website is built. No formula code written yet.

**How to apply:** All formulas and decisions are in CLAUDE.md. When resuming, move to writing the pipeline.py formula code and filling in the analysis notebooks.

## Formula summary

- **Base Score** = 1 / Average (centiseconds for time events; moves for FMC; encoded value for 333mbf)
- **Round Score** = Base Score + Sum(Base Scores beaten) - Sum(Base Scores ahead)
- **Competition Rating** = Sum of Round Scores in that competition
- **Career Rating** = Cumulative sum of all Competition Ratings (never decreases)
- **Performance Rating** = normalized half-life weighted average of last N competitions
  - weight = 0.5 ^ (days_since / half_life_days)
  - Weights normalized so it's a weighted average (not sum) → fair across competition frequencies
  - N is configurable: 5, 10, or 20 (user picks on website)
  - half_life_days: 365 or 730 — to be determined by analysis
  - < 5 competitions → show "provisional" tag but still include in rankings

## Open decisions (resolve via data analysis)

1. **DNF handling**: Two options — (a) DNF = Base Score 0, producing large negative Round Scores in strong fields; (b) exclude DNF from scoring pool, Round Score = 0. Option (b) is better for BLD events. Test both.
2. **N value**: 5, 10, or 20? Test whether rankings are stable across values.
3. **half_life_days**: 365 (sensitive to recent form) vs 730 (aligns with World Championship 2-year cycle). Test both.
4. **Rating distribution**: Are values human-readable? Do we need a display offset?

## Resolved design decisions (this session)

- **333mbf Base Score**: use 1/encoded_value as-is. The WCA encoding guarantees smaller value = better result, so the formula works identically to all other events.
- **Rounds with no average (average = 0)**: use `best` single as the Base Score input. Applies to Bo1/Bo2/Bo3 format rounds and head-to-head finals (WCA database does not record individual times for head-to-head yet).
- **Ties**: break by `best` single — the competitor with the better single is ranked higher and counts as having beaten the tied competitor. Mirrors WCA's own tiebreak rule.
- Competition size naturally affects rating (intentional — winning Worlds > winning local)
- No cross-event normalization (each event has its own scale)
- No record bonuses (WR/CR/NR)
- No inactivity penalty
- Career Rating = longevity/consistency signal; Performance Rating = recent form signal

## Code structure (scaffolded, no code written yet)

```
analysis/
  pipeline.py                   # Core formula logic — to be written first
  01_dnf_handling.ipynb
  02_competition_strength.ipynb
  03_rating_farming.ipynb
  04_n_parameter.ipynb
  05_half_life.ipynb
  06_rating_distribution.ipynb
  07_stability_check.ipynb
  report.md                     # Paper-ready write-up, one section per analysis
```

See [[feedback-analysis-notebooks]] for the report convention (Findings cell in notebook + prose in report.md).

## Next session

1. Write `pipeline.py` — implement all formula functions (base score, round score, competition rating, career rating, performance rating) with DNF handling configurable.
2. Start with analysis #1 (DNF handling) since its decision unblocks everything else.
3. After each notebook, update the Findings cell and `analysis/report.md`.
