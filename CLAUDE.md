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

### Performance Score
```
Performance Score = half-life-weighted, normalized average of ALL competitions
                     in a competitor's career (no fixed-N window)

weight(competition) = 0.5 ^ (days_since_competition / half_life_days)

Normalized weight = weight / sum(all weights)
```

- **No fixed N-competition window — every competition in a competitor's career is included, weighted only by recency decay.** This supersedes the original design (a hard sliding window of the last N competitions, with N user-selectable between 5/10/20).
  - **Why the change**: `04_n_parameter.ipynb` originally resolved N=10 as the default hard-window size (see `analysis/report.md` §4 — that empirical finding, N=10 beats N=5 for stability under a hard-window approach, remains valid and documented, it's just no longer the shipped mechanism). Real-data testing in-chat afterward found a hard N-window produces a "cliff-edge" artifact: a strong result contributes full (decayed) weight right up until it is the 11th-most-recent competition, then vanishes entirely in one step. Concretely, Yiheng Wang's Performance Score peaked at 0.463 immediately after winning WC2025, then cliffed to 0.154 — a 59% single-step drop — the moment WC2025 aged out of his N=10 window, despite him winning every single competition before and after (no actual decline). A pure half-life-weighted average over full history removes that artifact (results fade out smoothly instead of vanishing abruptly) and, spot-checked against a top-30-by-official-world-rank cohort, correlates meaningfully better with true current standing (Spearman ρ against official world rank: 0.145 under N=10 vs. 0.358 under full-career half-life).
  - **N-selectability (5/10/20) is retired** — there is no more N to pick. The website no longer needs this control for Performance Score.
- **half_life_days**: either 365 or 730 — resolved by `analysis/05_half_life.ipynb`, see `analysis/report.md` §5. **Decision: 730** (fixed system constant, not user-selectable). Aggregate top-100 3x3x3 rankings are stable under either value (9/10 top-10 overlap, Spearman 0.994); the deciding factor is the minority with sparse/gapped competition histories, where 730 anchors a frozen rating closer to a competitor's established pre-gap level instead of letting one comeback result swing it as fast as 365 would — and it aligns with the WCA World Championship's 2-year cycle. Considered and rejected: SCR's `0.99^days` decay, which is the same formula family but equivalent to a ~69-day half-life, far too aggressive given this system's explicit no-inactivity-penalty design. Now the *sole* recency mechanism for Performance Score (previously paired with the hard N-window above).
- Weights are **normalized** so it is a weighted average of recent form, not a weighted sum. This ensures fair comparison regardless of how frequently a competitor competes or their geographic access to competitions.
- No inactivity penalty — rating freezes until the competitor attends another competition.
- **Does not fix field-size/access effects on its own** — full-career half-life weighting narrows but does not close the gap between a competitor who happened to attend several huge-field competitions recently and a competitor with genuinely higher current standing. Spot-checked: Tanish Dhiman (43 competitions, official world_rank #437) still ranks #11 of 280,123 under full-career Performance Score — ahead of Yiheng Wang (official world_rank #1, ranks #45 under this metric) and Max Park (official world_rank #13, ranks #150). This is why Live Rating (below) still needs its own, separately-designed mechanism — switching Performance Score's window shape does not substitute for it.
- **Private by default** — shown on a competitor's own profile as a personal form indicator ("am I improving"), not used for cross-competitor public rankings. Reason: it's a fair comparison of a competitor against their own history, but not a fair comparison *between* different competitors, since different people's histories aren't equally loaded with big-field opportunities (competition-calendar timing, geographic access — not skill), per the Tanish/Yiheng/Max Park spot-check above. See Live Rating below for the rating designed to answer "how do I compare to others right now." Whether to also show Performance Score publicly alongside an explicit caveat is an open, non-blocking question — not decided either way.

### Live Rating / Seeding — DEFERRED to the post-launch prediction phase
Public-facing rating: would be used for the site-wide leaderboard **and** for seeding/displaying contenders at a specific competition — the same underlying number serving both (seeding is just the general ranking filtered to that competition's registrants, not a separate calculation).

**Not being built in the current analysis phase.** Every accumulation-based candidate tested (fixed calendar window, activity-filtered window, full-career half-life) hit the same structural wall: any formula built on "who did you beat" is gated by opponent access, so it can't fairly rate a genuinely fast competitor who lacks access to big competitions (SCR's fixes for this were rejected earlier — inactivity decay contradicts this project's no-inactivity-penalty design; the underlying issue is field-size/opportunity bias, not recency). Decided in-chat: this needs a **prediction model**, not another rating formula — e.g. Bradley-Terry/Plackett-Luce, or a Monte Carlo simulation fit to each competitor's own solve-time distribution (immune to the access problem, since it's based on personal times, not on who happened to show up). This is the same shape of work already scoped for **Phase 3** (see `.claude/memory/project_phase3_prediction.md` — win-probability/time-range prediction, planned for after website launch, backtested against real competitions before shipping). Seeding is now explicitly part of that Phase 3 scope rather than a Phase 1 rating.

Distinct from Performance Score: Performance Score answers "am I improving" (private, self-comparison only); Live Rating/seeding would answer "how do I currently compare to everyone else" (public, cross-competitor comparison) — a genuinely different, prediction-shaped question that the opponent-accumulation formulas in this document were never going to answer fairly. The evidence trail (Tanish Dhiman vs. Yiheng Wang/Max Park, the fixed-window correlation tests, SCR's rolling-lookback idea) is preserved here for whoever picks this up in Phase 3, not deleted.

### Provisional Rating
- Fewer than **5 competitions**: show rating with a "provisional" tag; still included in rankings but visually flagged
- 5 or more competitions: full rating (Performance Score and/or Live Rating, whichever is displayed) with no tag
- Threshold is fixed at 5 career competitions, independent of any other rating's parameters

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
- **Three distinct ratings answer three distinct questions and must not be conflated**: Career Rating (lifetime accumulated output, rewards longevity), Performance Score (private, personal recent-form trend — half-life-weighted average over full career history, no fixed N-window, "am I improving"), Live Rating (public, cross-competitor current standing — recency/activity-aware, used for the general leaderboard and competition seeding alike, formula TBD in `analysis/07_performance_recency.ipynb`)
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
5. Update Performance Scores (half-life weighted, normalized average over full career history — no fixed N-window)
6. Update Live Ratings (formula TBD — `analysis/07_performance_recency.ipynb`)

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
  07_performance_recency.ipynb
  08_display_scale.ipynb
  09_stability_check.ipynb
```

`pipeline.py` contains all formula implementations (base score, round score, competition rating, career rating, performance rating). The notebooks import from it and focus purely on analysis — no formula logic is duplicated across notebooks.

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

### 7. Performance Score Formula Validation
**Affects: Performance Score only.** Formalizes a decision that was made in-chat (real data, but ad-hoc scripts, not a notebook) rather than through this project's normal process. Every other formula decision here has a notebook with executed code/plots, a Findings cell, and a `report.md` section — this one (switching Performance Score from a hard N-window to full-career half-life weighting) doesn't yet, and per the user's priority ("get the ratings correct first"), it should before being treated as final.

**Priority: do this first**, before Display Scale — getting Career Rating and Performance Score correct comes before display formatting. (Live Rating/seeding, previously planned for this slot, is deferred — see "Live Rating / Seeding — DEFERRED" above and the appendix at the end of this document.)

What to reproduce and document properly:
- The cliff-edge artifact of a hard N-window: a strong result contributes full (decayed) weight right up until it's the (N+1)-th-most-recent competition, then vanishes in one step. Reproduce the Yiheng Wang case (Performance Score peaked at 0.463 right after WC2025, then cliffed to 0.154 the moment WC2025 aged out of his N=10 window, despite winning every competition before and after — no actual decline in results).
- The correlation comparison between the old N=10 hard-window and the new full-career half-life approach, against official WCA world ranking — redo properly (top-100 cohort, consistent snapshot-date methodology matching `04`/`05`'s, not just the quick top-30 spot-check from chat). Confirm/refine the ρ=0.145 (N=10) vs. ρ=0.358 (full-career) finding.
- Document the acknowledged limitation clearly: full-career half-life weighting does not fix field-size/opponent-access effects (Tanish Dhiman still ranks #11/280,123 despite official world_rank #437). This is fine and expected — Performance Score is explicitly a private, personal-form indicator now, not a public standings mechanism (see the deferred Live Rating appendix).
- Sanity-check whether `half_life_days=730` still holds up as the right constant now that it's the *sole* recency mechanism (previously paired with the N-window). No strong reason so far to change it, but worth confirming rather than assuming.
- **Decision**: confirm (or revise) full-career half-life weighting as Performance Score's shipped formula, with the same rigor (Findings cell + `report.md` section) as every other resolved decision in this project.

### 8. Display Scale
**Affects: Both** — `06_rating_distribution.ipynb` already decided *not* to standardize the scale across events; this analysis picks the actual per-event conversion mechanism so raw ratings can be shown as human-readable whole numbers.

Two things to decide, both raised directly by `06`'s findings:
- **Bottom (negative values)**: decide whether to show raw negative Career/Performance Scores honestly (e.g. plus/minus style, like a hockey/basketball +/- stat) or re-center/soften them (e.g. Elo-style baseline). `06` found the lowest Career Ratings belong to some of the most dedicated, longest-tenured competitors in the dataset (e.g. Chris Martin, 277 competitions — more than Max Park), not casual one-off beginners, which raises the stakes on this choice. Any softening mechanism must remain continuous/monotonic (not a hard clamp) so that real improvement is still visible in the displayed number, however deep in the negative tail a competitor is.
- **Top (growth rate)**: decide whether Career Rating's display should grow linearly and unbounded as a competitor's career continues (so an all-time-great can show an arbitrarily large number, similar to a lifetime point/XP total) or use a soft compression so even the best-ever career stays within a more Elo-like range. A purely linear scale calibrated for good resolution among typical competitors (via MAD/IQR, not std, since the raw distribution is heavily right-skewed) mathematically forces the extreme tail into very large numbers (confirmed in-chat: tens of thousands to hundreds of thousands under several candidate UNIT values) — there is no single linear scale that gives both good typical-competitor resolution and a modest top-end ceiling.
- Calibrate the actual per-event linear transform (`display = raw * scale_e + offset_e`) once the above are decided, including which spread statistic to anchor `scale_e` on and how to pick the shared global constants (`BASE`, and whatever replaces `UNIT`)
- **Decision**: a concrete conversion mechanism (and per-event constants) for both Career and Performance Score display

### 9. Stability Check
**Affects: Performance Score only** — Career Rating can never drop, so stability is not a concern for it. This analysis validates that Performance Score is sensitive enough to reflect recent bad form but not so volatile that one bad competition is catastrophic. Lowest priority of the three remaining analyses — run last.
- Pick a competitor with a long history. Simulate them having one very bad competition (e.g. DNF all rounds).
- How much does their Performance Score drop?
- Does it recover after one good competition?
- **Expected**: Performance Score should be somewhat sensitive to recent results but not catastrophically unstable

## Appendix: Deferred — Live Rating / Seeding (Phase 3)

Live Rating (public leaderboard + competition seeding) is **not** part of the current analysis phase. See "Live Rating / Seeding — DEFERRED" in the Rating System Formulas section above for why: every accumulation-based candidate tested is structurally gated by opponent access (a formula built on "who did you beat" can't fairly rate a genuinely fast competitor who lacks access to big competitions), so this needs a **prediction model**, not another rating formula. That work is already scoped in `.claude/memory/project_phase3_prediction.md` — win-probability/time-range prediction (Bradley-Terry/Plackett-Luce, Monte Carlo simulation fit to personal solve-time distributions, and/or an ML-learned model), planned for after website launch and backtested against real competitions before shipping. Seeding is now explicitly part of that Phase 3 scope, not a Phase 1 rating.

The exploratory work already done in-chat is preserved here so it isn't lost before Phase 3 picks it up:

- Restricting the last-N window to a fixed calendar range (tested: Jan 2026 - May 2026, 3x3x3) correlates weakly with true elite standing — Spearman ρ = 0.507 against official WCA world ranking — because 64.8% of competitors have only 1 competition inside any given 5-month window, so "last N" collapses to "last 1" for most people, not a real N=10 average.
- Requiring at least 10 competitions inside that same fixed window raises the correlation sharply (ρ = 0.952), confirming recency + a real activity floor is a genuinely good signal for "current contender" status. But a hard threshold on a fixed global window excludes even clearly elite, active competitors purely on calendar-timing luck (Max Park, world #13, had only 7 competitions in that specific window) and skews heavily toward competitors from regions with the densest competition calendars (USA, Poland, Sweden, Spain, China dominated the qualifying group; South America was nearly absent) — the same regional-access fairness issue already found in `03_rating_farming.ipynb`, resurfacing in a new form.
- `analysis/scr_comparison.md` documents how SCR handles a similar problem: a per-person rolling lookback (>=3 round results within the last 24 months, counted back from *that competitor's own* last competition, not a fixed global date) plus a separate, active inactivity decay. The inactivity-decay half was already rejected (`CLAUDE.md`'s no-inactivity-penalty design, validated in `05_half_life.ipynb`) — only the rolling-lookback idea is a candidate to borrow, and even that is still an accumulation-style fix, likely insufficient on its own (see below).
- Switching Performance Score itself to full-career half-life weighting (§7) does not solve this either: Tanish Dhiman (43 competitions, official world_rank #437) still ranks #11 of 280,123 under full-career Performance Score, ahead of Yiheng Wang (official world_rank #1, ranks #45) and Max Park (official world_rank #13, ranks #150). This confirmed the problem is field-size/opponent-access bias, not a recency/windowing problem — no amount of window-shape tuning fixes it, which is why Phase 3's prediction-model approach (fit to personal solve-time distributions, not to who was beaten) is the right tool, not another accumulation formula.

When Phase 3 starts, revisit this appendix and `.claude/memory/project_phase3_prediction.md` together.
