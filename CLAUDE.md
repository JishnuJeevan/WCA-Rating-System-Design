# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Memory

All project memory lives in `.claude/memory/` (local to this repo). Never write memory for this project to the global `~/.claude/` folder. The index is at `.claude/memory/MEMORY.md`.

## Project Overview

This is a **greenfield implementation project**. No application code exists yet. The goal is to build a WCA Performance Rating System using historical WCA competition data, eventually served through a public website.

The full specification is in `docs/System Requirements - WCA Performance Rating System.pdf`. The guiding principle: this system measures **competition performance** (how well did a competitor do relative to the field in this competition?), not estimated skill (Elo-style).

**Build order: data analysis script first → validate formula and parameters → then build the website.**

**Scope note (settled 2026-07-10, after extensive real-data testing — see `analysis/report.md` §7 addendum): this project does not build a leaderboard, ranking, or "who's best right now" feature of any kind.** It ships exactly two ratings — Career Rating (lifetime, cumulative) and Performance Rating (per-competition, no aggregation) — both of which are retrospective, self-comparison numbers, not cross-competitor standings. Every accumulation-based approach tried for a "current standing" rating (a plain career sum, a hard sliding window, a half-life-weighted average, and several considered-but-not-built variants) was found, with real data, to be either biased toward longevity/volume (Career Rating) or exploitable by competing less (any aggregated Performance Rating — a competitor with one great result and few competitions to dilute it against outranks genuinely dominant, highly active competitors). This isn't a formula bug to keep iterating on — it's a structural property of any formula that sums or averages past outcomes, chess-style rating systems included, and it doesn't transfer to cubing anyway (see the report addendum for why). Anyone wanting a "who's best right now" answer should be pointed to WCA's own official ranking (personal best average/single) for the simple case, or Phase 3's simulation-based standings (see `.claude/memory/project_phase3_prediction.md`) for a fuller, probabilistic one — not a rating this project computes.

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
Career Rating = Sum of all Competition Ratings (cumulative running total)
```
Competition Rating can be negative (a below-average result nets a negative Round
Score, see below), so Career Rating is **not strictly monotonic** — it can dip after a
bad competition. What it does have is no upper bound: unlike a percentage-based score
(e.g. Kinch Score, capped at 100%), a strong, long career can keep pushing Career
Rating arbitrarily high with no ceiling. `analysis/06_rating_distribution.ipynb` /
`analysis/report.md` §6 confirms this empirically — median Career Rating for 3x3x3
actually *worsens* through a competitor's first ~10-19 competitions before recovering,
because a below-field-average competitor's typical per-competition contribution is
itself negative and accumulates rather than dilutes with more attendance.

### Performance Rating
```
Performance Rating = Competition Rating, shown per-event

(no aggregation across competitions — no window, no half-life, no running average)
```

**Retired, in order, before landing here: a hard N-window (5/10/20), then a full-career half-life-weighted average with no window.** Both were fully designed, implemented, and validated with real data (`04_n_parameter.ipynb`, `05_half_life.ipynb`, `07_performance_recency.ipynb`) before being abandoned — this history is preserved deliberately (not deleted) so the reasoning doesn't get re-litigated from scratch later. Full write-up: `analysis/report.md` §7 addendum.

- **Why aggregation was abandoned entirely, not just re-shaped again**: every aggregated version tested has the same underlying flaw — averaging (in any shape) rewards competing *less*, not more, once a competitor has one standout result, because there's nothing left to dilute it against. Concretely: Jiahao Zhu (7 competitions, 2 of them Worlds) and Xudong Liu (1 competition ever) both out-ranked Yiheng Wang (117 competitions, official world_rank #1, reigning World Champion) under the full-career half-life formula — Yiheng's own peak result gets averaged down by 116 more ordinary ones, while a low-volume competitor's peak has nothing to compete against. This was tested under three different aggregation shapes (fixed window, full-career half-life, and considered-but-rejected fixes like sample-size shrinkage and outlier capping) and failed the same way every time — not a tunable parameter problem, a structural one.
- **Chess-style rating systems don't transfer here.** Cubing rounds are ranked fields (like a race), not 1-on-1 matches, but multi-competitor rating systems for that do exist (Plackett-Luce, TrueSkill) — that's not the blocker. The real reason: chess has no objective measurement of skill, which is *why* Elo-style relative-comparison rating exists at all — cubing has an objective one (the time itself), so building any relative-comparison rating (chess-style or this project's own Round-Score-based one) throws away the actual advantage cubing has over chess. See the report addendum for the full argument.
- **Performance Rating is therefore just the Competition Rating this project already computes, shown per-event** — a competitor's own history/chart of results over time, the same way a chess tournament's own "performance rating" is a per-event figure, not a career-spanning blend. Nothing new to compute; this is a display decision, not a formula.
- **Not used for ranking or cross-competitor comparison anywhere in this system.** It answers "how did I do at this specific event, given who I was up against" — a question about one competition, not "how do I compare to others right now." See the Project Overview scope note and Live Rating below for where that question actually gets answered.

### Live Rating / Seeding — DEFERRED to the post-launch prediction phase
Public-facing rating: would be used for the site-wide leaderboard **and** for seeding/displaying contenders at a specific competition — the same underlying number serving both (seeding is just the general ranking filtered to that competition's registrants, not a separate calculation).

**Not being built in the current analysis phase.** Every accumulation-based candidate tested (fixed calendar window, activity-filtered window, full-career half-life) hit the same structural wall: any formula built on "who did you beat" is gated by opponent access, so it can't fairly rate a genuinely fast competitor who lacks access to big competitions (SCR's fixes for this were rejected earlier — inactivity decay contradicts this project's no-inactivity-penalty design; the underlying issue is field-size/opportunity bias, not recency). Decided in-chat: this needs a **prediction model**, not another rating formula — specifically a **Monte Carlo simulation fit to each competitor's own solve-time distribution** (immune to the access problem, since it's based on personal times, not on who happened to show up), which produces both a win probability and an estimated time range. Bradley-Terry/Plackett-Luce was also considered and **demoted to an optional cross-check only** (decided in-chat 2026-07-10, see `.claude/memory/project_phase3_prediction.md`): it discards the actual time values (uses rank order only), so it structurally cannot produce the time-range half of the required output, no matter how it's tuned. **Further decided 2026-07-10: don't build this simulation model from scratch.** A working, technically sound open-source implementation of exactly this approach already exists (`wca-odds-next` / odds.nmckee.org — skew-normal per-competitor distributions, the same half-life recency weighting this project already uses, DNF modeled separately) — any model this project built would only ever be "a derivation with some estimate," no more accurate than what's already running. Phase 3 is therefore an **integrate/link/adapt decision, not a build-and-backtest research project** — see `.claude/memory/project_phase3_prediction.md` for the full reasoning and options. Seeding is now explicitly part of that Phase 3 scope rather than a Phase 1 rating.

Distinct from Performance Rating: Performance Rating answers "how did I do at this one event" (per-competition, self-referential, no comparison built in); Live Rating/seeding would answer "how do I currently compare to everyone else" (public, cross-competitor comparison) — a genuinely different, prediction-shaped question that no accumulation formula in this document (Career Rating, the retired Performance Score designs, or a hypothetical chess-style rating) was ever going to answer fairly. The evidence trail (Tanish Dhiman vs. Yiheng Wang/Max Park, the fixed-window correlation tests, SCR's rolling-lookback idea) is preserved here for whoever picks this up in Phase 3, not deleted. **This project itself will not build this feature** — see the Project Overview scope note; when it exists, it'll be via Phase 3's integration with an existing simulation tool, not a formula shipped from this analysis phase.

### Provisional Rating
Applies to **Career Rating only** — Performance Rating has no aggregation to be "provisional" about; it's just a per-event number, honest by construction regardless of how many competitions someone has.
- Fewer than **5 competitions**: show Career Rating with a "provisional" tag — flags that it's still early, not yet representative of a settled trajectory
- 5 or more competitions: no tag
- Threshold is fixed at 5 career competitions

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
- **This project ships exactly two ratings, and neither is a ranking** — see the Project Overview scope note. Career Rating (lifetime accumulated output, rewards longevity) and Performance Rating (per-competition record, no aggregation, "how did I do at this event") answer two different retrospective questions and must not be conflated. A third concept, Live Rating (public, cross-competitor "who's best right now," used for a leaderboard and competition seeding), was explored at length and deliberately **not built by this project** — every accumulation-based shape of it (including an aggregated Performance Rating) was found structurally incapable of answering that question fairly, and the actual answer (Phase 3's simulation-based approach) is a different kind of tool entirely, not a rating formula. See `analysis/report.md` §7 addendum for the full reasoning.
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
5. Performance Rating **is** the Competition Rating from step 3, shown per-event — no further computation needed
6. Live Ratings — deferred to Phase 3 (see "Live Rating / Seeding — DEFERRED" above); not part of the current pipeline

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
  07_performance_recency.ipynb  # concludes aggregated Performance Score/Rating is retired entirely — see report.md §7 addendum
  08_display_scale.ipynb        # RESOLVED — decision note only, no real-data pipeline run: show raw values as-is, no transform
  09_stability_check.ipynb      # RETIRED, not needed — nothing left to test stability of once there's no aggregation
```

`pipeline.py` contains all formula implementations (base score, round score, competition rating, career rating). The old `performance_rating()`/`performance_score()` aggregation functions remain in the file for historical reproducibility of notebooks 01-07, but are retired — not called by anything downstream of notebook 07. Performance Rating is just the Competition Rating column, shown per-event. The notebooks import from it and focus purely on analysis — no formula logic is duplicated across notebooks.

### Report Convention

After completing each analysis notebook:
1. Add a short **"Findings" markdown cell** at the bottom of the notebook — 2-3 bullets covering what was observed and what decision was made.
2. Add/update the corresponding section in **`analysis/report.md`** with paper-ready prose (observations, assumptions validated or invalidated, conclusion). This is the document to reference when writing the paper.

The following analyses need to be run as Jupyter notebooks against the real WCA data. Results will determine the final formula parameters.

### 1. DNF Handling Comparison
**Affects: Both** — DNF handling determines Round Scores, which feed into Competition Ratings, which are the building blocks of both Career and Performance Scores. The decision made here propagates to everything downstream.
- Compute ratings for BLD events (333bf, 444bf, 555bf, 333mbf) under both DNF approaches
- Compare the Round Score distribution: how negative do DNF scores get under approach 1?
- Check if top BLD competitors (e.g. by WCA ranking) have sensible ratings under each approach
- **Decision**: pick the approach that feels fair for BLD without distorting 3x3

### 2. Competition Strength Check
**Affects: Both** — Competition Ratings are the unit of accumulation for Career Rating and the input to Performance Score's weighted average. If a Competition Rating from Worlds doesn't outweigh one from a small local, both ratings are broken at the source.
- Find a specific competitor who has both attended Worlds and won a small local competition
- Compare the Competition Ratings from each
- **Expected**: Worlds should score higher. If not, the formula has a problem.
- **Bonus test**: US invite-only competition (top 20 nationally, all sub-5-second solvers) vs winning a 200-person regional — which scores higher and by how much?

### 3. Rating Farming Check
**Affects: Career Rating only** — Career Rating is a cumulative running total (see the Career Rating section above — it can dip after a bad competition, but has no upper bound), so it is inherently biased toward competitors who compete more. This analysis checks whether that bias becomes exploitable (i.e., grinding many weak local competitions inflates Career Rating unrealistically). Performance Score is less susceptible: even under its current full-career half-life weighting, decay still limits how much any single old, weak competition can matter.
- Find a world-class competitor (e.g. top-10 3x3 globally) who has attended many small local competitions
- Plot their Career Rating over time — does it grow unrealistically fast from weak-field competitions?
- Compare against a competitor of similar ability who only attends major competitions

### 4. N Parameter Test (5 vs 10 vs 20) — **superseded, see Performance Score above**
**Affects: Performance Score only** — N was a parameter exclusive to the (now-retired) hard-sliding-window version of Performance Score. Career Rating accumulates all competitions regardless.
- Compute Performance Scores for the top 100 competitors in 3x3 using N=5, N=10, N=20
- Compare the ranking order — do the top 10 stay the same? How much does it shift?
- **Original decision**: N=10 (not N=5) — see `analysis/report.md` §4 for the full write-up; this finding is preserved as documentation of why a hard N-window was unstable, but is no longer the shipped mechanism. **Superseded decision**: Performance Score now uses a half-life-weighted average over full career history with no N-window at all (see Performance Score section above) — a hard N-window of any size (5, 10, or 20) produces a "cliff-edge" artifact when a strong result ages out in one step, confirmed on real data (Yiheng Wang's Performance Score cliffed from 0.463 to 0.154 in a single competition despite no actual decline in results). N-selectability is retired from the website; there is no N control for Performance Score anymore.

### 5. Half-Life Parameter Test (365 vs 730 days)
**Affects: Performance Score only** — The half-life decay weight is part of the Performance Score formula. Career Rating treats all Competition Ratings equally regardless of when they occurred.
- Compute Performance Scores using half_life=365 and half_life=730
- Compare rankings for active competitors vs competitors who have been inactive for 1-2 years
- **Decision**: 730 aligns with the World Championship cycle (every 2 years); 365 is more sensitive to recent form. Pick based on what feels right for the rankings.

### 6. Rating Distribution
**Affects: Both** — Checks whether the raw numbers for both Career and Performance Scores are human-readable on the website, and confirms they behave differently across events as expected.
- After computing Career Ratings and Performance Scores for all competitors in 3x3:
  - What are the min, max, median, and mean values?
  - What does the distribution look like? (histogram)
  - Are the numbers human-readable or do they need a display offset/multiplier?
- Repeat for at least one other event (e.g. 2x2, FMC) to understand cross-event scale differences

### 7. Performance Score Formula Validation — **resolved, see Performance Score above**
**Affects: Performance Score only.** Formalizes a decision that was made in-chat (real data, but ad-hoc scripts, not a notebook) rather than through this project's normal process. Every other formula decision here has a notebook with executed code/plots, a Findings cell, and a `report.md` section — this one (switching Performance Score from a hard N-window to full-career half-life weighting) doesn't yet, and per the user's priority ("get the ratings correct first"), it should before being treated as final.

**Priority: do this first**, before Display Scale — getting Career Rating and Performance Score correct comes before display formatting. (Live Rating/seeding, previously planned for this slot, is deferred — see "Live Rating / Seeding — DEFERRED" above and the appendix at the end of this document.)

What to reproduce and document properly:
- The cliff-edge artifact of a hard N-window: a strong result contributes full (decayed) weight right up until it's the (N+1)-th-most-recent competition, then vanishes in one step. Reproduce the Yiheng Wang case (Performance Score peaked at 0.463 right after WC2025, then cliffed to 0.154 the moment WC2025 aged out of his N=10 window, despite winning every competition before and after — no actual decline in results).
- The correlation comparison between the old N=10 hard-window and the new full-career half-life approach, against official WCA world ranking — redo properly (top-100 cohort, consistent snapshot-date methodology matching `04`/`05`'s, not just the quick top-30 spot-check from chat). Confirm/refine the ρ=0.145 (N=10) vs. ρ=0.358 (full-career) finding.
- Document the acknowledged limitation clearly: full-career half-life weighting does not fix field-size/opponent-access effects (Tanish Dhiman still ranks #11/280,123 despite official world_rank #437). This is fine and expected — Performance Score is explicitly a private, personal-form indicator now, not a public standings mechanism (see the deferred Live Rating appendix).
- Sanity-check whether `half_life_days=730` still holds up as the right constant now that it's the *sole* recency mechanism (previously paired with the N-window). No strong reason so far to change it, but worth confirming rather than assuming.
- **Decision at the time this notebook was executed**: confirmed — full-career half-life weighting (`half_life_days=730`, no N-window) stays as Performance Score's shipped formula, on cliff-edge-fix grounds alone (the correlation-improvement claim did not replicate at proper scale). Full write-up in `report.md` §7.
- **Superseded the same day, in further discussion immediately after this notebook**: the "confirmed" decision above was itself found to still have the flaw it was trying to fix — Jiahao Zhu (7 competitions) and Xudong Liu (1 competition) both out-rank Yiheng Wang (117 competitions, official world_rank #1) under this "confirmed" formula, for the same underlying reason as the retired N-window (an aggregated average, in *any* shape, rewards competing less once you have one standout result). Aggregation is now retired entirely — see the Performance Rating section above and `report.md` §7's addendum for the full reasoning, including why chess-style ratings don't transfer to this sport either. This notebook's findings (the cliff-edge reproduction, the corrected correlation numbers, the field-access confirmation) remain accurate and are kept as the record of what was tried.

### 8. Display Scale — resolved, documented directly in the notebook (see below)
**Affects: Both.** `06_rating_distribution.ipynb` already decided *not* to standardize the scale across events; this was meant to pick the actual per-event conversion mechanism so raw ratings could be shown as human-readable whole numbers.

**Decision (made 2026-07-11, in-chat, written up as a note directly in `08_display_scale.ipynb` rather than a full analysis — see below for why): show the raw Career Rating / Performance Rating number as-is. No `scale_e`/`offset_e` linear transform, no `BASE`/`UNIT` constants, no whole-number conversion.** This resolves both open questions directly, by picking the simplest option already on the table for each:
- **Bottom (negative values)**: show them honestly, unsoftened — the plus/minus-style option, not an Elo-style re-centered baseline. Nothing to re-center; the raw number already is the honest number.
- **Top (growth rate)**: linear and unbounded — an all-time-great career shows an arbitrarily large raw number, same as it already does today. No soft compression.

The one piece of real formatting work this still requires: **per-event decimal precision**, not a scale transform. `06`'s cross-event table found raw magnitude spans ~26-50 million× between events (`333mbf`'s encoded-value scale puts its Career Rating ceiling around `1.29e-6`, vs. `64.04` for `222`), so a single fixed decimal-place count won't render every event legibly — `333mbf` (and `444bf`/`555bf` to a lesser degree) needs either many more decimal places or scientific notation to avoid showing as `0.000`. Ordinary `time`-format events and `333fm` are already comfortably human-readable at 2-3 decimal places per `06`'s own numbers (e.g. `-0.051`, `36.24`, `1.102`) with no formatting work needed.

**Why no real-data pipeline run**: unlike `01`-`07`, this isn't a question that needs real-data validation — `06_rating_distribution.ipynb` already computed the min/max/median needed to see the cross-event magnitude spread, and the decision itself is "don't transform the number," which has no parameters to calibrate or behavior to backtest. `08_display_scale.ipynb` documents the decision as a markdown note plus a small illustrative snippet (using `06`'s already-published max-value table, not a data reload) that derives a suggested per-event decimal count. Given the project is wrapping up here (see the scope note in Project Overview), that was enough — no need to re-run the full pipeline for a non-transform decision. `10_swiss_comparison.ipynb`'s planning content was removed for the same reason (see git history) — out of scope for this project, not a gap to fill later.

### 9. Stability Check — **RETIRED, not needed**
Originally scoped to test how sensitive a half-life-weighted, aggregated Performance Score is to one bad competition (does it recover after a good one, is it catastrophically volatile). **No longer applicable**: aggregation was retired entirely (see Performance Rating above, `report.md` §7 addendum) — Performance Rating is now just the Competition Rating for one event, shown as-is. There's no decaying, blended number left for a bad result to destabilize, so there's nothing left for this analysis to test. Dropped from the plan; not a gap to fill later.

## Appendix: Deferred — Live Rating / Seeding (Phase 3)

Live Rating (public leaderboard + competition seeding) is **not** part of the current analysis phase. See "Live Rating / Seeding — DEFERRED" in the Rating System Formulas section above for why: every accumulation-based candidate tested is structurally gated by opponent access (a formula built on "who did you beat" can't fairly rate a genuinely fast competitor who lacks access to big competitions), so this needs a **prediction model**, not another rating formula. That work is already scoped in `.claude/memory/project_phase3_prediction.md`: win-probability/time-range prediction via a Monte Carlo simulation fit to personal solve-time distributions is the right *shape* of solution (Bradley-Terry/Plackett-Luce was considered and demoted to an optional cross-check only, since it discards actual time values and so cannot produce the required time-range output) — but as of 2026-07-10, the plan is **not** to build that simulation from scratch, since a working open-source implementation of exactly this approach already exists (`wca-odds-next` / odds.nmckee.org). Phase 3 is an integrate/link/adapt decision, not a build-and-backtest research project. Seeding is now explicitly part of that Phase 3 scope, not a Phase 1 rating.

The exploratory work already done in-chat is preserved here so it isn't lost before Phase 3 picks it up:

- Restricting the last-N window to a fixed calendar range (tested: Jan 2026 - May 2026, 3x3x3) correlates weakly with true elite standing — Spearman ρ = 0.507 against official WCA world ranking — because 64.8% of competitors have only 1 competition inside any given 5-month window, so "last N" collapses to "last 1" for most people, not a real N=10 average.
- Requiring at least 10 competitions inside that same fixed window raises the correlation sharply (ρ = 0.952), confirming recency + a real activity floor is a genuinely good signal for "current contender" status. But a hard threshold on a fixed global window excludes even clearly elite, active competitors purely on calendar-timing luck (Max Park, world #13, had only 7 competitions in that specific window) and skews heavily toward competitors from regions with the densest competition calendars (USA, Poland, Sweden, Spain, China dominated the qualifying group; South America was nearly absent) — the same regional-access fairness issue already found in `03_rating_farming.ipynb`, resurfacing in a new form.
- `analysis/scr_comparison.md` documents how SCR handles a similar problem: a per-person rolling lookback (>=3 round results within the last 24 months, counted back from *that competitor's own* last competition, not a fixed global date) plus a separate, active inactivity decay. The inactivity-decay half was already rejected (`CLAUDE.md`'s no-inactivity-penalty design, validated in `05_half_life.ipynb`) — only the rolling-lookback idea is a candidate to borrow, and even that is still an accumulation-style fix, likely insufficient on its own (see below).
- Switching Performance Score itself to full-career half-life weighting (§7) does not solve this either: Tanish Dhiman (43 competitions, official world_rank #437) still ranks #11 of 280,123 under full-career Performance Score, ahead of Yiheng Wang (official world_rank #1, ranks #45) and Max Park (official world_rank #13, ranks #150). This confirmed the problem is field-size/opponent-access bias, not a recency/windowing problem — no amount of window-shape tuning fixes it, which is why Phase 3's prediction-model approach (fit to personal solve-time distributions, not to who was beaten) is the right tool, not another accumulation formula.
- **Chess-Elo brainstorm (2026-07-12), independently reconfirms the above rather than reopening it**: explored building a genuine chess-Elo-style rating from scratch — a z-score/std-dev variant (rejected immediately: rewards beating a weak field, unlike real chess Elo), then a multiplayer-Elo/Bradley-Terry variant whose "expected win probability" is derived from each competitor's own fitted time distribution rather than an abstract rating difference (to avoid discarding real time data the way plain chess-Elo does). Working through cold-start — a Bayesian-updated prior seeded from the *global population* for that event, not the specific competition's registered field (which would reintroduce field-access bias into the prior itself) and not cross-event (skill doesn't reliably transfer between dissimilar events, e.g. a fast 3x3x3 average with no Square-1 practice) — led to the same conclusion from a different direction: once "expected" comes from a real fitted distribution, a separate win/loss points tally is a lossy compression of information the distribution already holds directly. Dropping the points and using the distribution itself (point estimate, spread, trajectory, on-demand pairwise win probability, on-demand field simulation) turns out to be functionally identical to `wca-odds-next`'s already-documented approach above. One possible refinement surfaced but not pursued: `wca-odds-next`'s method-of-moments fit doesn't document how it handles a competitor with very few results, where an explicit Bayesian population-prior cold start might do better — a note for whoever does the Phase 3 integration, not a build task for this project. Also surfaced: PB average is an extreme order statistic subject to regression to the mean (a competitor's post-PB "decline" is often just reversion to their typical performance, not a real one) — a concrete, user-facing argument for why the distribution-based prediction tool is a better answer than PB alone, useful for the "why doesn't this site rank me" messaging Phase 2 needs. Full reasoning trail: `.claude/memory/project_phase3_prediction.md`.

When Phase 3 starts, revisit this appendix and `.claude/memory/project_phase3_prediction.md` together.
