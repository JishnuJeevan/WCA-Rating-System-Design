---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, resolved decisions, and current phase
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status:** `pipeline.py` is written and validated against real WCA data. Notebook 01 (DNF handling) is complete, executed, and its decision is locked into CLAUDE.md and the pipeline default. Notebooks 02–07 are still empty scaffolds — that's the next work.

**How to apply:** All formulas and decisions are in CLAUDE.md — treat it as the source of truth over this memory file if they ever disagree. When resuming, continue with notebook 02 (competition strength check).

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

1. ~~**DNF handling**~~ — **Resolved** (notebook 01): `exclude` mode for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`), `zero` mode for all other events. See below.
2. **N value**: 5, 10, or 20? Test whether rankings are stable across values.
3. **half_life_days**: 365 (sensitive to recent form) vs 730 (aligns with World Championship 2-year cycle). Test both.
4. **Rating distribution**: Are values human-readable? Do we need a display offset?

## DNF handling decision (notebook 01, resolved)

`dnf_mode="exclude"` for BLD events, `dnf_mode="zero"` for everything else — this is `pipeline.py`'s `default_dnf_mode(event_id)`, used automatically when `dnf_mode="auto"` (the default).

**Why:** DNF rates are 34–63% for BLD events vs 0.8% for standard events (50-90x more common) — DNF in BLD is a structurally different, much more frequent outcome, not usually a mistake. Under `zero` mode, top-10-world-ranked 4x4x4/5x5x5 Blindfolded competitors lost ~30% of career rating on average, and two were pushed to a **negative** career rating outright. 3x3x3 Blindfolded elites were barely affected (~3.4% loss) since their personal DNF rate is low — the split is real, not incidental.

**Also fixed along the way — a Base Score input bug**: BLD events' `average` field is frequently an unranked mean-of-3 (WCA ranks these rounds by best single, not the mean, even in Best-of-3 format). Reading `average` directly misclassified 34–56% of BLD results as full DNFs. Fix: `effective_value()` in `pipeline.py` now always uses `best` for BLD events regardless of format; non-BLD events unchanged (average, falling back to best when `average == 0`). Full write-up in `analysis/report.md` §1, notebook is `analysis/01_dnf_handling.ipynb`.

## Resolved design decisions (this session)

- **333mbf Base Score**: use 1/encoded_value as-is. The WCA encoding guarantees smaller value = better result, so the formula works identically to all other events.
- **Rounds with no average (average = 0)**: use `best` single as the Base Score input. Applies to Bo1/Bo2/Bo3 format rounds and head-to-head finals (WCA database does not record individual times for head-to-head yet).
- **Ties**: break by `best` single — the competitor with the better single is ranked higher and counts as having beaten the tied competitor. Mirrors WCA's own tiebreak rule.
- Competition size naturally affects rating (intentional — winning Worlds > winning local)
- No cross-event normalization (each event has its own scale)
- No record bonuses (WR/CR/NR)
- No inactivity penalty
- Career Rating = longevity/consistency signal; Performance Rating = recent form signal

## Code structure

```
analysis/
  pipeline.py                   # Core formula logic — done, validated against real data
  01_dnf_handling.ipynb         # Done — executed, findings cell + report.md §1 written
  02_competition_strength.ipynb # Empty scaffold — next up
  03_rating_farming.ipynb       # Empty scaffold
  04_n_parameter.ipynb          # Empty scaffold
  05_half_life.ipynb            # Empty scaffold
  06_rating_distribution.ipynb  # Empty scaffold
  07_stability_check.ipynb      # Empty scaffold
  report.md                     # Paper-ready write-up, one section per analysis — §1 written
```

See [[feedback-analysis-notebooks]] for the report convention (Findings cell in notebook + prose in report.md).

## pipeline.py implementation notes (useful when extending it)

- Only `results.tsv` + `competitions.tsv` are needed — `result_attempts.tsv` is unused, since Base Score comes from the already-aggregated average/best columns.
- `compute_round_scores` uses the WCA `pos` column directly for beaten/ahead ordering rather than re-deriving order from average/best — `pos` already implements the official best-single tiebreak.
- `load_results_for_event` reads `results.tsv` in 500k-row chunks, filtering to one event per chunk, to keep peak memory low despite the ~600MB file.
- `dnf_mode="auto"` (default everywhere) resolves per-event via `default_dnf_mode()`; pass `"exclude"`/`"zero"` explicitly to force a mode for comparison.

## Next session

Continue with analysis #2 (competition strength check) — verify a Worlds Competition Rating outweighs a small local, and test the US invite-only vs 200-person-regional case from CLAUDE.md.
