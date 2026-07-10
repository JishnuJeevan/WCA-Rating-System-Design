# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Memory

All project memory lives in `.claude/memory/` (local to this repo). Never write memory for this project to the global `~/.claude/` folder. The index is at `.claude/memory/MEMORY.md`.

## Project Overview

This is a **greenfield implementation project**. No application code exists yet. The goal is to build a WCA Performance Rating System using historical WCA competition data, eventually served through a public website.

The full specification is in `docs/System Requirements - WCA Performance Rating System.pdf`. The guiding principle: this system measures **competition performance** (how well did a competitor do relative to the field in this competition?), not estimated skill (Elo-style).

**Build order: data analysis script first → validate formula and parameters → then build the website.**

## Data

The WCA public export (v2.0.2, June 29 2026) is in `data/WCA_export_v2_180_20260629T000014Z.tsv/`. Files are large — `results.tsv` is ~600MB, `result_attempts.tsv` is ~450MB — so memory-efficient processing matters.

Key tables and their columns:

| File | Key columns |
|------|-------------|
| `WCA_export_results.tsv` | `id`, `pos`, `best`, `average`, `competition_id`, `round_type_id`, `event_id`, `person_id`, `format_id` |
| `WCA_export_result_attempts.tsv` | `value`, `attempt_number`, `result_id` |
| `WCA_export_competitions.tsv` | `id`, `year`, `month`, `day`, `country_id` |
| `WCA_export_persons.tsv` | `wca_id`, `name`, `country_id` |
| `WCA_export_events.tsv` | `id`, `format` (time/number/multi) |

Special values in `results.average` and `result_attempts.value`:
- `-1` = DNF (Did Not Finish)
- `-2` = DNS (Did Not Start)
- `0` = no result (e.g. `average` for a best-of-3 round)
- Positive integers = centiseconds for most events; move count for FMC; encoded multi-blind score

## Rating System Formulas

Ratings are **per-event** and must **not** be compared across events (3x3 times are different scale than FMC moves). Process competitions **chronologically** per event.

### Base Score
```
Base Score = 1 / Average
```
- Lower times → higher Base Score (inverse relationship)
- DNF result → see DNF Handling below
- Average is in centiseconds for time events; moves for FMC
- **Exception for BLD events** (`333bf`, `444bf`, `555bf`, `333mbf`): always use `best`, not `average` — see Key Design Decisions

### Round Score
```
Round Score =
  Base Score
  + Sum(Base Scores of every competitor beaten)
  - Sum(Base Scores of every competitor that finished ahead)
```
Rewards both fast solving and finishing ahead of strong opponents, using only data from within the round itself (no historical ratings needed).

### Competition Rating
```
Competition Rating = Sum of all Round Scores across all rounds in that competition
```

### Career Rating
```
Career Rating = Sum of all Competition Ratings (cumulative, never decreases)
```

### Performance Rating
```
Performance Rating = normalized weighted average of last N competitions

weight(competition) = 0.5 ^ (days_since_competition / half_life_days)

Normalized weight = weight / sum(all weights)
```

- **N is configurable**: 5, 10, or 20 (user-selectable on the website). **Default: N=10** — resolved by `analysis/04_n_parameter.ipynb`, see `analysis/report.md` §4. Rankings were not stable across N (top-100 3x3x3 top-10 overlap only 5-6/10 between N=5 and N=10/N=20); N=5 was volatile enough to rank a world-top-100 competitor dead last off an ordinary short cold streak. N=10 resolves most of that instability and tracks N=20 closely, so it is the default shown on load; all three values remain user-selectable.
- **half_life_days**: either 365 or 730 — resolved by `analysis/05_half_life.ipynb`, see `analysis/report.md` §5. **Decision: 730** (fixed system constant, not user-selectable). Aggregate top-100 3x3x3 rankings are stable under either value (9/10 top-10 overlap, Spearman 0.994); the deciding factor is the minority with sparse/gapped competition histories, where 730 anchors a frozen rating closer to a competitor's established pre-gap level instead of letting one comeback result swing it as fast as 365 would — and it aligns with the WCA World Championship's 2-year cycle. Considered and rejected: SCR's `0.99^days` decay, which is the same formula family but equivalent to a ~69-day half-life, far too aggressive given this system's explicit no-inactivity-penalty design.
- Weights are **normalized** so it is a weighted average of recent form, not a weighted sum. This ensures fair comparison regardless of how frequently a competitor competes or their geographic access to competitions.
- No inactivity penalty — rating freezes until the competitor attends another competition.

### Provisional Rating
- Fewer than **5 competitions**: show rating with a "provisional" tag; still included in rankings but visually flagged
- 5 or more competitions: full Performance Rating with no tag
- Threshold is fixed at 5 regardless of the N setting

## DNF Handling

**Resolved by `analysis/01_dnf_handling.ipynb` — see `analysis/report.md` §1 for full write-up.**

Two approaches were tested:

1. **`zero`**: DNF = Base Score of 0, competitor stays in the scoring pool and finishes behind everyone. Round Score becomes `0 + 0 - Sum(all other Base Scores)` — a large negative number in a strong field.

2. **`exclude`**: DNF competitors are removed from the scoring pool entirely. They neither count as "beaten" nor "finished ahead." Their Round Score = 0 (neutral).

**Decision: `exclude` for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`); `zero` for every other event.** This is the `pipeline.py` default (`dnf_mode="auto"` → `default_dnf_mode(event_id)`), and both modes remain available as an explicit override.

Why: DNF rates are 34–63% for BLD events vs 0.8% for a standard event like 3x3 — 50-90x more common, and often reflects a risky attempt rather than a mistake. Under `zero` mode, even top-10-world-ranked competitors in 4x4x4/5x5x5 Blindfolded lost ~30% of their career rating on average, and two were pushed to a **negative** career rating outright — clearly unfair given their skill level. For non-BLD events, DNF is rare and typically does reflect a real mistake, so punishing it under `zero` mode is appropriate and carries little risk of this kind of distortion.

## Key Design Decisions (Do Not Change Without Good Reason)

- **Competition size naturally affects rating** — large competitions give more Base Scores to sum, so winning Worlds is worth more than winning a 20-person local. This is intentional. The key test is whether a US invite-only competition with 20 sub-5-second solvers scores comparably to Worlds.
- **No normalization across events** — separate scales per event are acceptable; ratings from different events must not be compared directly
- **No record bonuses** — WR/CR/NR get no additional points; the fast time is already rewarded by the Base Score
- **No titles/ranks initially** — Grandmaster/Master/Expert tiers should only be defined after analysing the actual rating distribution
- **Career Rating rewards longevity; Performance Rating rewards recent form** — these answer different questions and should not be conflated
- **333mbf Base Score uses the encoded value directly** — the WCA encodes multi-blind results so that a smaller value is always a better result (per the WCA export README). `1/encoded_value` therefore works the same as all other events; no special formula needed.
- **Rounds with no average use `best` (single)** — when `average = 0` (Bo1/Bo2/Bo3 formats, or head-to-head finals where the WCA database does not record individual times), use the `best` column as the Base Score input. This also applies to the head-to-head format specifically: until the WCA stores per-solve times for those finals, `best` is the only available result.
- **BLD events always use `best`, never `average`** — `analysis/01_dnf_handling.ipynb` found that BLD events (`333bf`, `444bf`, `555bf`, `333mbf`) frequently populate `average` with an unranked mean-of-3, even in Best-of-3 rounds where WCA officially ranks (`pos`) by best single. Reading `average` directly (even with the `average = 0` fallback above) misclassified 34–56% of BLD results as full DNFs when the competitor actually had a valid, ranked best single. Fix: for BLD events, `effective_value()` always returns `best`, regardless of format or whether `average` is populated. All other events keep the `average`-with-`best`-fallback rule unchanged.
- **Ties broken by `best` single** — when two competitors share the same `average`, the one with the better `best` single is ranked higher (i.e., counts as having beaten the tied competitor). This mirrors official WCA tiebreak rules.
- **No special handling for "dual" rounds (best-of-two-averages)** — checked `WCA_export_formats.tsv` (v2.0.2, June 29 2026): WCA has no dedicated format for this; only Best of 1/2/3/5, Average of 5, Mean of 3, and Head-to-Head exist. Each half of a dual round is stored as its own independent round with a normal `average`/`pos`, so the pipeline treats them as two ordinary rounds — no fallback-to-`best` logic needed here.

## Implementation Requirements

The pipeline for each event must run in this order:

1. Load and sort competitions chronologically
2. For each competition, for each round: compute Base Scores → apply DNF handling → compute Round Scores
3. Accumulate Competition Ratings per competitor
4. Accumulate Career Ratings per competitor (running total)
5. Update Performance Ratings (half-life weighted, normalized, sliding N-competition window)

## Data Analysis — Must Be Done Before Building the Website

All analysis lives in the `analysis/` folder, kept separate from the website code that will be built later.

### Code Structure

```
analysis/
  pipeline.py                   # Core formula logic — imported by all notebooks
  01_dnf_handling.ipynb
  02_competition_strength.ipynb
  03_rating_farming.ipynb
  04_n_parameter.ipynb
  05_half_life.ipynb
  06_rating_distribution.ipynb
  07_display_scale.ipynb
  08_stability_check.ipynb
```

`pipeline.py` contains all formula implementations (base score, round score, competition rating, career rating, performance rating). The notebooks import from it and focus purely on analysis — no formula logic is duplicated across notebooks.

### Report Convention

After completing each analysis notebook:
1. Add a short **"Findings" markdown cell** at the bottom of the notebook — 2-3 bullets covering what was observed and what decision was made.
2. Add/update the corresponding section in **`analysis/report.md`** with paper-ready prose (observations, assumptions validated or invalidated, conclusion). This is the document to reference when writing the paper.

The following analyses need to be run as Jupyter notebooks against the real WCA data. Results will determine the final formula parameters.

### 1. DNF Handling Comparison
**Affects: Both** — DNF handling determines Round Scores, which feed into Competition Ratings, which are the building blocks of both Career and Performance Ratings. The decision made here propagates to everything downstream.
- Compute ratings for BLD events (333bf, 444bf, 555bf, 333mbf) under both DNF approaches
- Compare the Round Score distribution: how negative do DNF scores get under approach 1?
- Check if top BLD competitors (e.g. by WCA ranking) have sensible ratings under each approach
- **Decision**: pick the approach that feels fair for BLD without distorting 3x3

### 2. Competition Strength Check
**Affects: Both** — Competition Ratings are the unit of accumulation for Career Rating and the input to Performance Rating's weighted average. If a Competition Rating from Worlds doesn't outweigh one from a small local, both ratings are broken at the source.
- Find a specific competitor who has both attended Worlds and won a small local competition
- Compare the Competition Ratings from each
- **Expected**: Worlds should score higher. If not, the formula has a problem.
- **Bonus test**: US invite-only competition (top 20 nationally, all sub-5-second solvers) vs winning a 200-person regional — which scores higher and by how much?

### 3. Rating Farming Check
**Affects: Career Rating only** — Career Rating is cumulative and never decreases, so it is inherently biased toward competitors who compete more. This analysis checks whether that bias becomes exploitable (i.e., grinding many weak local competitions inflates Career Rating unrealistically). Performance Rating is not susceptible because it only looks at the last N competitions with decay weighting.
- Find a world-class competitor (e.g. top-10 3x3 globally) who has attended many small local competitions
- Plot their Career Rating over time — does it grow unrealistically fast from weak-field competitions?
- Compare against a competitor of similar ability who only attends major competitions

### 4. N Parameter Test (5 vs 10 vs 20)
**Affects: Performance Rating only** — N is a parameter exclusive to the Performance Rating formula (sliding window of last N competitions). Career Rating accumulates all competitions regardless.
- Compute Performance Ratings for the top 100 competitors in 3x3 using N=5, N=10, N=20
- Compare the ranking order — do the top 10 stay the same? How much does it shift?
- **Decision**: if rankings are stable across N values, default to N=5 for simplicity

### 5. Half-Life Parameter Test (365 vs 730 days)
**Affects: Performance Rating only** — The half-life decay weight is part of the Performance Rating formula. Career Rating treats all Competition Ratings equally regardless of when they occurred.
- Compute Performance Ratings using half_life=365 and half_life=730
- Compare rankings for active competitors vs competitors who have been inactive for 1-2 years
- **Decision**: 730 aligns with the World Championship cycle (every 2 years); 365 is more sensitive to recent form. Pick based on what feels right for the rankings.

### 6. Rating Distribution
**Affects: Both** — Checks whether the raw numbers for both Career and Performance Ratings are human-readable on the website, and confirms they behave differently across events as expected.
- After computing Career Ratings and Performance Ratings for all competitors in 3x3:
  - What are the min, max, median, and mean values?
  - What does the distribution look like? (histogram)
  - Are the numbers human-readable or do they need a display offset/multiplier?
- Repeat for at least one other event (e.g. 2x2, FMC) to understand cross-event scale differences

### 7. Stability Check
**Affects: Performance Rating only** — Career Rating can never drop, so stability is not a concern for it. This analysis validates that Performance Rating is sensitive enough to reflect recent bad form but not so volatile that one bad competition is catastrophic.
- Pick a competitor with a long history. Simulate them having one very bad competition (e.g. DNF all rounds).
- How much does their Performance Rating drop?
- Does it recover after one good competition?
- **Expected**: Performance Rating should be somewhat sensitive to recent results but not catastrophically unstable
