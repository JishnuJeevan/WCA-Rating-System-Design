---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, resolved decisions, and current phase
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status:** `pipeline.py` is written and validated against real WCA data. Notebooks 01 (DNF handling), 02 (competition strength), 03 (rating farming), 04 (N parameter), 05 (half-life), and 06 (rating distribution) are complete, executed, and their decisions are locked into CLAUDE.md/report.md. Notebook 07 (`07_performance_recency.ipynb`) was **repurposed** mid-project — no longer designs Live Rating, now formalizes the Performance Score half-life redesign below — and is still an empty scaffold (next up). Notebooks 08 (`08_display_scale.ipynb`, renumbered from 07) and 09 (`09_stability_check.ipynb`, renumbered from 08) are also empty scaffolds.

**How to apply:** All formulas and decisions are in CLAUDE.md — treat it as the source of truth over this memory file if they ever disagree. When resuming, continue with notebook 07 (Performance Score Formula Validation — see below), then 08, then 09. See [[feedback_prefer_real_data]] before reaching for synthetic/constructed data in any of the remaining notebooks.

**Known CLAUDE.md inconsistency (not yet fixed as of 2026-07-10):** two lines in CLAUDE.md — the "Three distinct ratings..." bullet under Key Design Decisions, and step 6 of Implementation Requirements — still say Live Rating's "formula TBD in `analysis/07_performance_recency.ipynb`". That's stale: §7 of CLAUDE.md and the Appendix both make clear notebook 07 was repurposed for Performance Score validation and Live Rating is deferred to Phase 3. Worth a small CLAUDE.md fix next time it's touched.

## Formula summary (current, post-redesign)

- **Base Score** = 1 / Average (centiseconds for time events; moves for FMC; encoded value for 333mbf)
- **Round Score** = Base Score + Sum(Base Scores beaten) - Sum(Base Scores ahead)
- **Competition Rating** = Sum of Round Scores in that competition
- **Career Rating** = Cumulative running total of all Competition Ratings — can dip after a bad competition (not strictly monotonic), but has no upper bound. `06_rating_distribution.ipynb` found this is not just theoretical: 3x3x3 median Career Rating actually worsens from -0.03 (1 comp) to a trough of -0.29 (10-19 comps) before recovering past 50+ comps.
- **Performance Score** (renamed from "Performance Rating" — the name change happened alongside the formula redesign, both are now applied everywhere in CLAUDE.md/report.md/scr_comparison.md):
  - Half-life-weighted, **normalized average over a competitor's FULL career history — no fixed N-window.** `weight = 0.5 ^ (days_since / half_life_days)`, then normalized so it's a weighted average, not a sum.
  - **Superseded design**: originally a hard sliding window of the last N competitions (N ∈ {5, 10, 20}, user-selectable, default N=10 per notebook 04). Retired post-06 after in-chat real-data testing found a "cliff-edge" artifact — a strong result contributes full weight right up until it's the (N+1)-th-most-recent competition, then vanishes in one step even with zero actual decline (Yiheng Wang: 0.463 → 0.154 in one competition when WC2025 aged out of his N=10 window). N-selectability is gone from the website entirely.
  - `half_life_days = 730` (fixed, not user-selectable, resolved notebook 05) — now the *sole* recency mechanism (previously paired with the N-window).
  - **Private by default** — shown only on a competitor's own profile ("am I improving"), not used for public cross-competitor rankings. Reason: full-career half-life weighting still doesn't fix field-size/opponent-access effects — Tanish Dhiman (43 comps, official world_rank #437) still ranks #11 of 280,123 under this formula, ahead of Yiheng Wang (world_rank #1, ranks #45) and Max Park (world_rank #13, ranks #150).
  - **Not yet formalized with a notebook** — this whole redesign was decided in-chat with ad-hoc scripts, not through the project's normal notebook+Findings+report.md process. That's exactly what `07_performance_recency.ipynb` (repurposed) is for now.
- **Live Rating** — public, cross-competitor current standing; used for the site-wide leaderboard *and* competition seeding (same number, seeding just filters to that competition's registrants). **Deferred to Phase 3** (post-launch prediction phase) — not part of the current analysis phase at all. See "Live Rating design — deferred to Phase 3" section below and [[project_phase3_prediction]].
- **Provisional tag**: < 5 career competitions → tagged but still ranked. Fixed threshold, independent of any other rating's parameters.

## Open decisions (resolve via data analysis)

1. ~~**DNF handling**~~ — **Resolved** (notebook 01): `exclude` mode for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`), `zero` mode for all other events.
2. ~~**Competition strength**~~ — **Resolved** (notebook 02, no formula change): confirms Worlds >> small local for the same competitor, and that field size dominates field speed.
3. ~~**Rating farming**~~ — **Resolved** (notebook 03, no formula change): Career Rating is biased toward competing more (as expected) but not exploitably so.
4. ~~**N value**~~ — **Resolved, then superseded** (notebook 04): default N=10 under the old hard-window design; the hard window itself was later retired (see Formula summary above) in favor of full-career half-life weighting. Original N=10-vs-N=5 finding stays valid as documentation of *why* the hard window was unstable.
5. ~~**half_life_days**~~ — **Resolved** (notebook 05): 730.
6. ~~**Rating distribution**~~ — **Resolved** (notebook 06): values are human-readable (3x3x3 Career Rating spans roughly -21 to +36, Performance Score roughly -1.2 to +0.5, both fine at 2-3 decimal places), but median is negative in every one of the 17 events, and per-event scale varies wildly (`333mbf` ~26-50M× smaller than 2x2x2). Feeds directly into notebook 08 (display scale).
7. **Performance Score formula validation** — open, `07_performance_recency.ipynb`. Formalizes the full-career half-life redesign (see Formula summary above) with the same rigor (Findings cell + report.md section) as every other resolved decision. Top priority of the three remaining notebooks.
8. **Display scale** — open, `08_display_scale.ipynb` (renumbered from 07). Do after #7 per user priority ("get the ratings correct first").
9. **Stability check** — open, `09_stability_check.ipynb` (renumbered from 08). Lowest priority, run last.

## DNF handling decision (notebook 01, resolved)

`dnf_mode="exclude"` for BLD events, `dnf_mode="zero"` for everything else — this is `pipeline.py`'s `default_dnf_mode(event_id)`, used automatically when `dnf_mode="auto"` (the default).

**Why:** DNF rates are 34–63% for BLD events vs 0.8% for standard events (50-90x more common) — DNF in BLD is a structurally different, much more frequent outcome, not usually a mistake. Under `zero` mode, top-10-world-ranked 4x4x4/5x5x5 Blindfolded competitors lost ~30% of career rating on average, and two were pushed to a **negative** career rating outright. 3x3x3 Blindfolded elites were barely affected (~3.4% loss) since their personal DNF rate is low — the split is real, not incidental.

**Also fixed along the way — a Base Score input bug**: BLD events' `average` field is frequently an unranked mean-of-3 (WCA ranks these rounds by best single, not the mean, even in Best-of-3 format). Reading `average` directly misclassified 34–56% of BLD results as full DNFs. Fix: `effective_value()` in `pipeline.py` now always uses `best` for BLD events regardless of format; non-BLD events unchanged (average, falling back to best when `average == 0`). Full write-up in `analysis/report.md` §1, notebook is `analysis/01_dnf_handling.ipynb`.

## Competition strength check decision (notebook 02, resolved, no formula change)

**Main test**: found 466 real competitors who both attended a World Championship and won a small (≤20-person) local, via `WCA_export_championships.tsv`. Used Max Park (world #13): his Competition Rating at WC2019 (807-person field) is 33x his RenoFall2018 local win (20-person field); WC2025 (1823-person field, largest Worlds yet) is 76x. Confirms the rating scale behaves correctly at the extremes.

**Bonus test**: initially built a *synthetic* 20-person elite field from real personal-best averages — user rejected this and pointed to two real competitions instead (see [[feedback_prefer_real_data]]). Redone with real data: Max Park won both `CubingUSA All Stars 2025` (invite-only, 32 competitors in 3x3x3, genuinely elite — round 1 top 8 ran 5.03s–6.37s) and `CubingUSA Nationals 2023` (1014 competitors in 3x3x3, open). His Nationals rating is **16.6x** his All Stars rating, despite All Stars being the faster field.

**Why this happens (mechanism, not a bug)**: a round winner's Round Score reduces algebraically to *the sum of every Base Score in the round, including their own* (nothing is ahead of 1st place, so `sum_ahead=0` and `sum_beaten`=total−own). That sum scales with the **number** of competitors far more than with how fast any individual is. This matches CLAUDE.md's documented "competition size naturally affects rating" design decision — confirmed and quantified, not changed. Worth surfacing field size alongside Competition Rating on the website so a small elite field isn't misread as "weak." Full write-up in `analysis/report.md` §2, notebook is `analysis/02_competition_strength.ipynb`.

## Rating farming check decision (notebook 03, resolved, no formula change)

Current top-10 world-ranked 3x3x3 competitors (mostly Chinese) almost never attend small competitions, so top-100 was searched instead (274,171 total ranked 3x3x3 competitors, so top-100 is still comfortably world-class). Found **Caio Hideaki Sato** (Brazil, world rank #39): 134 total competitions, 59 small (≤50-competitor field, redefined from an initial ≤30 pass — see below), only 3 large (≥200). **Important framing note (user correction):** do not call Sato a "farmer" — he isn't deliberately grinding weak fields, South America's competitive scene is just structurally smaller than Asia's/the US's (even the region's own continental championship, SAC2026, had only 413 competitors in 3x3x3 vs. 1000+ at a typical US/Chinese national). Report and notebook now frame him as a "smaller regional scene" competitor, not a farmer. Compared against real majors-only competitor of similar ability, **Seung Hyuk Nahm** (Korea, world rank #31): 90 total competitions, 3 small, 28 large.

Result: Sato's Career Rating (7.82) ends up **lower** than Nahm's (22.45) despite Sato attending 44 more competitions. For Sato, a large competition is worth ~11x a small one (0.428 vs. 0.039 avg rating); his 59 small comps (44% of his total) contribute 29.8% of his final Career Rating. Nahm's per-large-comp value (0.548) is on the same scale as Sato's (0.428) — the gap between them is field strength, not gaming via volume. Per-competition rate stays flat year to year for each competitor regardless of how many they attend that year.

**Second real example (added after user follow-up)**: attendance *frequency* vs. longevity. **Ryan Pilat** (USA, world rank #39, PB 5.44s, competing since 2016, 15.3 comps/year) vs. **Feliks Zemdegs** (Australia, world rank #47, PB 5.53s, competing since 2009, 9.8 comps/year) — Ryan is now marginally faster and competes 50%+ more often per year, but his Career Rating (21.02) is still 33% behind Feliks's (28.03), because Feliks's 17-year tenure and 3x more large-field comps (35 vs 11) outweigh Ryan's higher attendance rate. Bonus: their recent Performance Scores (N=5, half-life=365 — under the old hard-window design at the time this was run) overlap (~0.11–0.23 vs ~0.15–0.27) — a real illustration of Career Rating (favors Feliks, tenure/volume) vs. Performance Score (roughly even, recent form) correctly diverging per CLAUDE.md's "should not be conflated" rule.

**Decision**: no formula change. Career Rating's cumulative, unbounded-ceiling design is inherently biased toward competing more (expected, documented in CLAUDE.md), but not exploitable — per-competition reward scales with field strength strongly enough that grinding weak fields, or simply competing more often, cannot substitute for attending stronger competitions over a longer career. Full write-up in `analysis/report.md` §3, notebook is `analysis/03_rating_farming.ipynb`.

**Threshold re-run (user follow-up):** "small" was redefined from ≤30 to ≤50 competitors — 50 is the practical minimum registration cap most small/local WCA competitions actually use, so it's a more realistic cutoff than the original ≤30 guess. Large stayed ≥200. Same decision holds; magnitudes shifted (Sato's small-comp share of his total rating went from 6.6% to 29.8%), but large comps are still ~11x more valuable per competition than small ones.

## N parameter decision (notebook 04, resolved, then superseded)

Computed Performance Ratings (half_life=365 placeholder, since half-life wasn't resolved yet at this point) for the top-100-by-world-rank 3x3x3 universe (101 competitors after ties) under N=5, N=10, N=20. Rankings were **not** stable across N: top-10 overlap only 6/10 (N5 vs N10) and 5/10 (N5 vs N20), vs. 9/10 for N10 vs N20; Spearman 0.764 / 0.667 / 0.887 respectively. **Ben Zhao** (world rank #70) ranked dead last (101/101) under N=5 from an ordinary short cold streak, but recovered to 37th under N=10, 27th under N=20.

**Original decision**: default to N=10. All three N values remained user-selectable; this only set the default.

**Superseded (post-06, in-chat, real data):** any hard N-window — 5, 10, or 20 — produces a cliff-edge artifact (see Formula summary above, Yiheng Wang case). Performance Score now uses half-life weighting over full career history with no N-window at all, and correlates better with official world rank (ρ=0.145 under old N=10 vs. ρ=0.358 under full-career, quick top-30 spot-check — needs the proper top-100 redo that notebook 07 is now for). N-selectability is retired from the website entirely. The original N=10-vs-N=5 finding is preserved as documentation of why the hard window was unstable, not deleted — it's just no longer the shipped mechanism. Full write-up in `report.md` §4 (including a "superseded" addendum), notebook is `analysis/04_n_parameter.ipynb`.

## Half-life decision (notebook 05, resolved — 730, not 365)

N held fixed at 10 throughout (under the old hard-window design). Computed Performance Ratings for the top-100 universe under `half_life_days=365` vs `730`. Aggregate rankings are far more stable than the N comparison was: top-10 overlap 9/10, Spearman 0.994, mean |rank shift| 2.04. Most elite competitors compete often enough that their last-10-comp window is tightly clustered in time (e.g. Yiheng Wang, world #1: 59-day window, 0.84% relative HL difference).

Sensitivity concentrates in competitors with spread-out competition windows: **Yezhen Han** (world #49, inactive 881 days as of snapshot, last-10-window spanning 1561 days) shows a 14.2% relative difference and swings from rank 2 to rank 8 between HL=365/730. **Comeback case: Nikodem Buda** (real 421-day break, non-COVID) — right after his comeback, HL=365 already rates him higher than HL=730 (0.0765 vs 0.0533) because it lets a strong comeback result outweigh weaker pre-gap history faster.

Also proved (0 mismatches across 202 checks) that normalized weighting makes Performance Score mathematically frozen the instant someone stops competing — this property survived the later full-career redesign unchanged, since it only depends on normalization, not on the N-window.

**Considered and rejected: SCR's `0.99^days` decay.** Not a different formula — any `0.99^days` decay equals `0.5^(days/H)` with `H ≈ 69 days`. Rejected because SCR pairs that aggressive decay with a separate explicit inactivity-decay penalty, which contradicts this system's no-inactivity-penalty design.

**Decision**: `half_life_days = 730` (fixed system constant, not user-selectable). Aggregate stability is high under either value, so the deciding factor is the minority with sparse/gapped histories — 730 anchors their frozen rating closer to their established pre-gap level, and aligns with the WCA World Championship's 2-year cycle. `pipeline.py` defaults `half_life_days=730`. Still the sole recency mechanism post-redesign — notebook 07 is sanity-checking whether it still holds up now that it's no longer paired with an N-window. Full write-up in `report.md` §5, notebook is `analysis/05_half_life.ipynb`.

## Rating distribution decision (notebook 06, resolved, no formula change — but caught a doc bug)

Computed Career Rating and Performance Score for **every** competitor (not a top-N slice) across all 17 current WCA events. Median raw rating is negative in every single event, not just BLD — `1/time`'s convexity means a competitor must out-finish more than half the field *by count* to net a positive Round Score, and most competitors are casual/one-off. Career Rating (a cumulative sum) gets *more* negative through low-to-mid experience — 3x3x3 median worsens from -0.03 (1 comp) to a trough of -0.29 (10-19 comps), only turning positive at 50+ comps (+1.42, though 37.8% of that group is still negative) — while Performance Score (an average) improves cleanly and monotonically instead (-0.034 → -0.035 → -0.032 → -0.021 → -0.001 → +0.025 across the same buckets).

This also caught a real documentation bug: CLAUDE.md previously said Career Rating "never decreases" — false, since a below-average competition nets a negative Round Score. Fixed in CLAUDE.md and `report.md` §3 to say it can dip after a bad competition but has no upper bound.

Values are human-readable: 3x3x3 Career Rating spans roughly -21 to +36 even at the extremes, Performance Score roughly -1.2 to +0.5, both fine at 2-3 decimal places with no offset/multiplier needed (both heavily right-skewed). Rating scale is wildly inconsistent across events — `333mbf` ~26-50M× smaller than 2x2x2, since its input is an encoded value in the hundreds of millions/billions rather than centiseconds — confirming per-event display scaling is needed (feeds notebook 08).

**Decision**: no formula change; both findings (negative-median framing, per-event scale mismatch) become website display/framing requirements for notebooks 07 (indirectly) and 08. Full write-up in `report.md` §6, notebook is `analysis/06_rating_distribution.ipynb`.

## Performance Score redesign (decided in-chat post-06, not yet formalized — notebook 07 is for this)

After notebook 06, real-data testing (ad-hoc scripts, not a notebook) found the hard N-window design had a cliff-edge artifact and didn't correlate well with true current standing. Performance Score was redefined as a half-life-weighted average over **full career history with no N-window at all** — see Formula summary above for the mechanics and the Yiheng Wang cliff-edge case. This is documented in full in CLAUDE.md's Performance Score section, but per the user's stated priority ("get the ratings correct first"), it needs the same rigor (executed notebook, Findings cell, report.md section) as every other resolved decision before being treated as fully final — that's `07_performance_recency.ipynb`'s new job (repurposed from its original Live Rating design scope).

## Live Rating design — deferred to Phase 3 (not part of current analysis phase)

Originally, `07_performance_recency.ipynb` was scoped to design **Live Rating** — the public, cross-competitor rating for the site-wide leaderboard and competition seeding. In-chat exploration found every accumulation-based candidate (fixed calendar window, activity-filtered window, full-career half-life) is structurally gated by opponent access — a formula built on "who did you beat" can't fairly rate a fast competitor who lacks access to big competitions. Concretely: even after the full-career Performance Score redesign, Tanish Dhiman (43 comps, official world_rank #437) still ranks #11 of 280,123, ahead of Yiheng Wang (world_rank #1, ranks #45) and Max Park (world_rank #13, ranks #150). A fixed 5-month calendar window correlated weakly with official world rank (Spearman ρ=0.507, since 64.8% of competitors have only 1 competition in any 5-month window); requiring ≥10 in-window competitions fixed the correlation (ρ=0.952) but excluded genuinely elite/active competitors on calendar-timing luck (Max Park had only 7 in-window comps) and skewed toward the densest-competition-calendar regions (USA, Poland, Sweden, Spain, China) — the same regional-access fairness issue as notebook 03, in a new form.

**Decided in-chat**: this needs a **prediction model**, not another accumulation formula — Bradley-Terry/Plackett-Luce, or a Monte Carlo simulation fit to each competitor's own solve-time distribution (immune to the opponent-access problem, since it's based on personal times, not who showed up). This is the same shape of work already scoped for **Phase 3** in [[project_phase3_prediction]] (win-probability/time-range prediction, planned for after website launch, backtested before shipping). Seeding is now explicitly part of that Phase 3 scope, not a Phase 1 rating. `07_performance_recency.ipynb` was repurposed for Performance Score formula validation instead (see above) — the exploratory work above is preserved in CLAUDE.md's Appendix for whoever picks up Phase 3.

## Resolved design decisions

- **333mbf Base Score**: use 1/encoded_value as-is. The WCA encoding guarantees smaller value = better result, so the formula works identically to all other events.
- **Rounds with no average (average = 0)**: use `best` single as the Base Score input. Applies to Bo1/Bo2/Bo3 format rounds and head-to-head finals (WCA database does not record individual times for head-to-head yet).
- **Ties**: break by `best` single — the competitor with the better single is ranked higher and counts as having beaten the tied competitor. Mirrors WCA's own tiebreak rule.
- Competition size naturally affects rating (intentional — winning Worlds > winning local)
- No cross-event normalization (each event has its own scale)
- No record bonuses (WR/CR/NR)
- No inactivity penalty
- **Three distinct ratings, must not be conflated**: Career Rating = lifetime accumulated output (longevity); Performance Score = private, personal recent-form trend, half-life-weighted average over full career history, no N-window ("am I improving"); Live Rating = public, cross-competitor current standing, deferred to Phase 3 (prediction-model-based, not accumulation-based)

## Code structure

```
analysis/
  pipeline.py                   # Core formula logic — validated against real data; still exposes the old hard-window `performance_rating(n=10, ...)` API, has NOT been updated with a real full-career/no-window implementation yet (only docstring notes) — flagged to fix separately from this memory/todo update
  01_dnf_handling.ipynb         # Done — executed, findings cell + report.md §1 written
  02_competition_strength.ipynb # Done — executed, findings cell + report.md §2 written
  03_rating_farming.ipynb       # Done — executed, findings cell + report.md §3 written (re-run with ≤50 small threshold)
  04_n_parameter.ipynb          # Done — executed, findings cell + report.md §4 written (+ superseded addendum)
  05_half_life.ipynb            # Done — executed, findings cell + report.md §5 written
  06_rating_distribution.ipynb  # Done — executed, findings cell + report.md §6 written
  07_performance_recency.ipynb  # Empty scaffold — repurposed for Performance Score formula validation (was Live Rating design). Next up.
  08_display_scale.ipynb        # Empty scaffold (renumbered from 07)
  09_stability_check.ipynb      # Empty scaffold (renumbered from 08)
  report.md                     # Paper-ready write-up, one section per analysis — §1-§6 written
```

See [[feedback_analysis_notebooks]] for the report convention (Findings cell in notebook + prose in report.md).

## pipeline.py implementation notes (useful when extending it)

- Only `results.tsv` + `competitions.tsv` are needed — `result_attempts.tsv` is unused, since Base Score comes from the already-aggregated average/best columns.
- `compute_round_scores` uses the WCA `pos` column directly for beaten/ahead ordering rather than re-deriving order from average/best — `pos` already implements the official best-single tiebreak.
- `load_results_for_event` reads `results.tsv` in 500k-row chunks, filtering to one event per chunk, to keep peak memory low despite the ~600MB file.
- `dnf_mode="auto"` (default everywhere) resolves per-event via `default_dnf_mode()`; pass `"exclude"`/`"zero"` explicitly to force a mode for comparison.
- `performance_rating()` still defaults to `n=10` (old hard-window API) for backwards compatibility with notebooks 01-06. To get the new shipped full-career-no-window behavior, callers currently have to pass an explicitly huge `n` (e.g. 100_000) — there's no real dedicated implementation yet. **This is unfinished work**, not a design decision — notebook 07 (and any real usage of the new formula) needs either a proper new function or a `n=None` full-career mode added to `pipeline.py`.

## Next session

Continue with notebook 07 (`07_performance_recency.ipynb`, repurposed) — formalize the Performance Score full-career half-life redesign: reproduce the Yiheng Wang cliff-edge case, redo the N=10-vs-full-career correlation comparison properly (top-100 cohort, consistent snapshot methodology), document the field-size/access limitation, and sanity-check `half_life_days=730` still holds as the sole recency mechanism. Before treating that as final, `pipeline.py` likely needs a real implementation of the no-N-window formula (see note above) rather than the `n=100_000` workaround. Then notebook 08 (display scale), then 09 (stability check, lowest priority).
