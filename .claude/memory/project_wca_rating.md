---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, resolved decisions, and current phase
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status:** `pipeline.py` is written and validated against real WCA data. Notebooks 01 (DNF handling) and 02 (competition strength) are complete, executed, and their decisions are locked into CLAUDE.md/report.md. Notebooks 03–07 are still empty scaffolds — that's the next work.

**How to apply:** All formulas and decisions are in CLAUDE.md — treat it as the source of truth over this memory file if they ever disagree. When resuming, continue with notebook 03 (rating farming check). See [[feedback_prefer_real_data]] before reaching for synthetic/constructed data in any of the remaining notebooks.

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
2. ~~**Competition strength**~~ — **Resolved** (notebook 02, no formula change): confirms Worlds >> small local for the same competitor, and that field size dominates field speed (a 32-person elite invite scores far below a 1014-person open comp, same winner). See below.
3. **N value**: 5, 10, or 20? Test whether rankings are stable across values.
4. **half_life_days**: 365 (sensitive to recent form) vs 730 (aligns with World Championship 2-year cycle). Test both.
5. **Rating distribution**: Are values human-readable? Do we need a display offset?

## DNF handling decision (notebook 01, resolved)

`dnf_mode="exclude"` for BLD events, `dnf_mode="zero"` for everything else — this is `pipeline.py`'s `default_dnf_mode(event_id)`, used automatically when `dnf_mode="auto"` (the default).

**Why:** DNF rates are 34–63% for BLD events vs 0.8% for standard events (50-90x more common) — DNF in BLD is a structurally different, much more frequent outcome, not usually a mistake. Under `zero` mode, top-10-world-ranked 4x4x4/5x5x5 Blindfolded competitors lost ~30% of career rating on average, and two were pushed to a **negative** career rating outright. 3x3x3 Blindfolded elites were barely affected (~3.4% loss) since their personal DNF rate is low — the split is real, not incidental.

**Also fixed along the way — a Base Score input bug**: BLD events' `average` field is frequently an unranked mean-of-3 (WCA ranks these rounds by best single, not the mean, even in Best-of-3 format). Reading `average` directly misclassified 34–56% of BLD results as full DNFs. Fix: `effective_value()` in `pipeline.py` now always uses `best` for BLD events regardless of format; non-BLD events unchanged (average, falling back to best when `average == 0`). Full write-up in `analysis/report.md` §1, notebook is `analysis/01_dnf_handling.ipynb`.

## Competition strength check decision (notebook 02, resolved, no formula change)

**Main test**: found 466 real competitors who both attended a World Championship and won a small (≤20-person) local, via `WCA_export_championships.tsv`. Used Max Park (world #13): his Competition Rating at WC2019 (807-person field) is 33x his RenoFall2018 local win (20-person field); WC2025 (1823-person field, largest Worlds yet) is 76x. Confirms the rating scale behaves correctly at the extremes.

**Bonus test**: initially built a *synthetic* 20-person elite field from real personal-best averages — user rejected this and pointed to two real competitions instead (see [[feedback_prefer_real_data]]). Redone with real data: Max Park won both `CubingUSA All Stars 2025` (invite-only, 32 competitors in 3x3x3, genuinely elite — round 1 top 8 ran 5.03s–6.37s) and `CubingUSA Nationals 2023` (1014 competitors in 3x3x3, open). His Nationals rating is **16.6x** his All Stars rating, despite All Stars being the faster field.

**Why this happens (mechanism, not a bug)**: a round winner's Round Score reduces algebraically to *the sum of every Base Score in the round, including their own* (nothing is ahead of 1st place, so `sum_ahead=0` and `sum_beaten`=total−own). That sum scales with the **number** of competitors far more than with how fast any individual is. This matches CLAUDE.md's documented "competition size naturally affects rating" design decision — confirmed and quantified, not changed. Worth surfacing field size alongside Competition Rating on the website so a small elite field isn't misread as "weak." Full write-up in `analysis/report.md` §2, notebook is `analysis/02_competition_strength.ipynb`.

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
  02_competition_strength.ipynb # Done — executed, findings cell + report.md §2 written
  03_rating_farming.ipynb       # Empty scaffold — next up
  04_n_parameter.ipynb          # Empty scaffold
  05_half_life.ipynb            # Empty scaffold
  06_rating_distribution.ipynb  # Empty scaffold
  07_stability_check.ipynb      # Empty scaffold
  report.md                     # Paper-ready write-up, one section per analysis — §1, §2 written
```

See [[feedback-analysis-notebooks]] for the report convention (Findings cell in notebook + prose in report.md).

## pipeline.py implementation notes (useful when extending it)

- Only `results.tsv` + `competitions.tsv` are needed — `result_attempts.tsv` is unused, since Base Score comes from the already-aggregated average/best columns.
- `compute_round_scores` uses the WCA `pos` column directly for beaten/ahead ordering rather than re-deriving order from average/best — `pos` already implements the official best-single tiebreak.
- `load_results_for_event` reads `results.tsv` in 500k-row chunks, filtering to one event per chunk, to keep peak memory low despite the ~600MB file.
- `dnf_mode="auto"` (default everywhere) resolves per-event via `default_dnf_mode()`; pass `"exclude"`/`"zero"` explicitly to force a mode for comparison.

## Next session

Continue with analysis #3 (rating farming check) — find a world-class competitor who has attended many small local competitions, plot their Career Rating over time, and compare against a similarly-skilled competitor who only attends majors. Per [[feedback_prefer_real_data]], look for real competitors/competitions matching the scenario before considering any constructed data.
