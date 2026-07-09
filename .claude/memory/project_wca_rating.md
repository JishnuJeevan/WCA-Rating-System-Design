---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, resolved decisions, and current phase
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status:** `pipeline.py` is written and validated against real WCA data. Notebooks 01 (DNF handling), 02 (competition strength), 03 (rating farming), 04 (N parameter), and 05 (half-life) are complete, executed, and their decisions are locked into CLAUDE.md/report.md/pipeline.py defaults. Notebooks 06–07 are still empty scaffolds — that's the next work.

**How to apply:** All formulas and decisions are in CLAUDE.md — treat it as the source of truth over this memory file if they ever disagree. When resuming, continue with notebook 06 (rating distribution). See [[feedback_prefer_real_data]] before reaching for synthetic/constructed data in any of the remaining notebooks.

## Formula summary

- **Base Score** = 1 / Average (centiseconds for time events; moves for FMC; encoded value for 333mbf)
- **Round Score** = Base Score + Sum(Base Scores beaten) - Sum(Base Scores ahead)
- **Competition Rating** = Sum of Round Scores in that competition
- **Career Rating** = Cumulative sum of all Competition Ratings (never decreases)
- **Performance Rating** = normalized half-life weighted average of last N competitions
  - weight = 0.5 ^ (days_since / half_life_days)
  - Weights normalized so it's a weighted average (not sum) → fair across competition frequencies
  - N is configurable: 5, 10, or 20 (user picks on website); **default N=10** (resolved, notebook 04)
  - half_life_days: **730** (fixed, not user-selectable; resolved, notebook 05)
  - < 5 competitions → show "provisional" tag but still include in rankings

## Open decisions (resolve via data analysis)

1. ~~**DNF handling**~~ — **Resolved** (notebook 01): `exclude` mode for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`), `zero` mode for all other events. See below.
2. ~~**Competition strength**~~ — **Resolved** (notebook 02, no formula change): confirms Worlds >> small local for the same competitor, and that field size dominates field speed (a 32-person elite invite scores far below a 1014-person open comp, same winner). See below.
3. ~~**Rating farming**~~ — **Resolved** (notebook 03, no formula change): Career Rating is biased toward competing more (as expected) but not exploitably so — see below.
4. ~~**N value**~~ — **Resolved** (notebook 04): default N=10, not N=5. See below.
5. ~~**half_life_days**~~ — **Resolved** (notebook 05): 730. See below.
6. **Rating distribution**: Are values human-readable? Do we need a display offset?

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

**Second real example (added after user follow-up)**: attendance *frequency* vs. longevity. **Ryan Pilat** (USA, world rank #39, PB 5.44s, competing since 2016, 15.3 comps/year) vs. **Feliks Zemdegs** (Australia, world rank #47, PB 5.53s, competing since 2009, 9.8 comps/year) — Ryan is now marginally faster and competes 50%+ more often per year, but his Career Rating (21.02) is still 33% behind Feliks's (28.03), because Feliks's 17-year tenure and 3x more large-field comps (35 vs 11) outweigh Ryan's higher attendance rate. Bonus: their recent Performance Ratings (N=5, half-life=365) overlap (~0.11–0.23 vs ~0.15–0.27) — a real illustration of Career Rating (favors Feliks, tenure/volume) vs. Performance Rating (roughly even, recent form) correctly diverging per CLAUDE.md's "should not be conflated" rule.

**Decision**: no formula change. Career Rating's cumulative "never decreases" design is inherently biased toward competing more (expected, documented in CLAUDE.md), but not exploitable — per-competition reward scales with field strength strongly enough that grinding weak fields, or simply competing more often, cannot substitute for attending stronger competitions over a longer career. Full write-up in `analysis/report.md` §3, notebook is `analysis/03_rating_farming.ipynb`.

**Threshold re-run (user follow-up):** "small" was redefined from ≤30 to ≤50 competitors — 50 is the practical minimum registration cap most small/local WCA competitions actually use, so it's a more realistic cutoff than the original ≤30 guess. Large stayed ≥200. Same decision holds; magnitudes shifted (Sato's small-comp share of his total rating went from 6.6% to 29.8%, since far more of his history now counts as "small"), but large comps are still ~11x more valuable per competition than small ones. All three named examples (Sato, Nahm, Pilat/Zemdegs) were recomputed and `report.md` §3 rewritten with the new numbers.

## N parameter decision (notebook 04, resolved — default N=10, not N=5)

Computed Performance Ratings (half_life=365 placeholder, since half-life wasn't resolved yet at this point) for the top-100-by-world-rank 3x3x3 universe (101 competitors after ties) under N=5, N=10, N=20. Rankings are **not** stable across N, contrary to what CLAUDE.md's "if stable, default to N=5" premise assumed: top-10 overlap only 6/10 (N5 vs N10) and 5/10 (N5 vs N20), vs. 9/10 for N10 vs N20; Spearman 0.764 / 0.667 / 0.887 respectively.

**Key example: Ben Zhao** (world rank #70) ranks **dead last (101/101)** of the top-101 cohort under N=5 — an ordinary short cold streak (his 5 most recent comps were all weak) hides several much stronger results from mid-2024/mid-2025 that a 5-window excludes but a 10- or 20-window still captures. Under N=10 he recovers to a plausible 37th, under N=20 to 27th.

**Decision**: default to **N=10**. N=5 is too volatile — able to badly misrank a genuinely elite competitor off one ordinary slump. N=10 resolves most of that instability and tracks N=20 closely (Spearman 0.887, needs half the history). All three N values (5/10/20) remain user-selectable on the website; this only sets the default. `pipeline.py`'s `performance_rating`/`performance_rating_timeseries` now default to `n=10`. Full write-up in `report.md` §4, notebook is `analysis/04_n_parameter.ipynb`.

## Half-life decision (notebook 05, resolved — 730, not 365)

N held fixed at 10 throughout. Computed Performance Ratings for the same top-100 universe under `half_life_days=365` vs `730`. Aggregate rankings are **far more stable** than the N comparison was: top-10 overlap 9/10, Spearman 0.994, mean |rank shift| 2.04 (vs N's 5-6/10 overlap, 0.667-0.764). Most elite competitors compete often enough that their last-10-comp window is tightly clustered in time (e.g. Yiheng Wang, world #1: 59-day window, 0.84% relative HL difference), so half-life barely matters for them.

Sensitivity concentrates in competitors with spread-out competition windows: **Yezhen Han** (world #49, inactive 881 days as of snapshot, last-10-window spanning 1561 days) shows a 14.2% relative PR difference and swings from rank 2 to rank 8 between HL=365/730. **Comeback case: Nikodem Buda** (real 421-day break, non-COVID) — right after his comeback, HL=365 already rates him higher than HL=730 (0.0765 vs 0.0533) because it lets a strong comeback result outweigh weaker pre-gap history faster.

Also proved (and verified numerically, 0 mismatches across 202 checks) that normalized weighting makes Performance Rating **mathematically frozen** the instant someone stops competing — evaluating everyone at one shared "today" snapshot date gives identical results to freezing each person at their own last competition date, since the extra distance-to-today is a constant multiplier that cancels out of the normalized weighted average. This is a nice free proof that the formula already implements CLAUDE.md's "no inactivity penalty" rule without any special-casing.

**Considered and rejected: SCR's `0.99^days` decay.** User asked directly whether to use it instead. It's not a different formula — any `0.99^days` decay equals `0.5^(days/H)` with `H = ln(0.5)/ln(0.99) ≈ 69 days`, so "using SCR's formula" is equivalent to "set half_life_days≈69." Rejected because SCR pairs that aggressive decay with a *separate* explicit inactivity-decay penalty (on the assumption competitors compete often enough for 69 days to barely matter), which contradicts this system's explicit no-inactivity-penalty design — and real elite competitors (Sato, Nahm, §3 above) go many months between comps for structural, not skill, reasons. This note is written directly into the top of `05_half_life.ipynb` per user request, plus `scr_comparison.md` (both project and memory versions) and `report.md` §5.

**Decision**: `half_life_days = 730` (fixed system constant, not user-selectable, per CLAUDE.md). Aggregate stability is high under either value, so the deciding factor is the minority with sparse/gapped histories — 730 anchors their frozen rating closer to their established pre-gap level rather than letting one comeback result swing it fast, and aligns with the WCA World Championship's 2-year cycle. Mirrors the N=10 decision's philosophy: favor stability over maximum responsiveness. `pipeline.py` defaults now `half_life_days=730`. Full write-up in `report.md` §5, notebook is `analysis/05_half_life.ipynb`.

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
  pipeline.py                   # Core formula logic — done, validated against real data (n=10, half_life_days=730 defaults)
  01_dnf_handling.ipynb         # Done — executed, findings cell + report.md §1 written
  02_competition_strength.ipynb # Done — executed, findings cell + report.md §2 written
  03_rating_farming.ipynb       # Done — executed, findings cell + report.md §3 written (re-run with ≤50 small threshold)
  04_n_parameter.ipynb          # Done — executed, findings cell + report.md §4 written
  05_half_life.ipynb            # Done — executed, findings cell + report.md §5 written
  06_rating_distribution.ipynb  # Empty scaffold — next up
  07_stability_check.ipynb      # Empty scaffold
  report.md                     # Paper-ready write-up, one section per analysis — §1-§5 written
```

See [[feedback-analysis-notebooks]] for the report convention (Findings cell in notebook + prose in report.md).

## pipeline.py implementation notes (useful when extending it)

- Only `results.tsv` + `competitions.tsv` are needed — `result_attempts.tsv` is unused, since Base Score comes from the already-aggregated average/best columns.
- `compute_round_scores` uses the WCA `pos` column directly for beaten/ahead ordering rather than re-deriving order from average/best — `pos` already implements the official best-single tiebreak.
- `load_results_for_event` reads `results.tsv` in 500k-row chunks, filtering to one event per chunk, to keep peak memory low despite the ~600MB file.
- `dnf_mode="auto"` (default everywhere) resolves per-event via `default_dnf_mode()`; pass `"exclude"`/`"zero"` explicitly to force a mode for comparison.

## Next session

Continue with analysis #6 (rating distribution) — compute Career and Performance Ratings (N=10, half_life_days=730, both now resolved) for all 3x3x3 competitors and at least one other event (e.g. 2x2 or FMC): min/max/median/mean, histogram, human-readability check for the website display. Then #7 (stability check).
