---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, resolved decisions, and current phase
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status (2026-07-11): Phase 1 analysis is complete, and the user has paused the project here** — "the ratings didn't accomplish what I wanted," explicitly not in the mood to build the full Phase 2 website right now. `pipeline.py` is written and validated against real WCA data. Notebooks 01-07 are complete, executed, decisions locked into CLAUDE.md/report.md. Notebook 08 (`08_display_scale.ipynb`) is resolved — see "Display scale decision" below. Notebook 09 (`09_stability_check.ipynb`) is **retired**, reconsidered once and reconfirmed — see "Notebook 09 reconsidered" below. A stray notebook 10 (Swiss/round-robin comparison) was added, then removed the same review cycle as out of scope — see [[feedback_scope_discipline]].

**One thing was still built despite the pause**: `prototype/website_preview.ipynb` — a standalone, unshipped, local-only preview notebook (not part of the Phase 1 sequence, not Phase 2 either) so the user can look at roughly what the site would show without committing to building it. Three sections: (1) top-100 leaderboard by Career Rating, filterable by event + region (region = World, continent, **or a specific country** — matches WCA's own rankings page granularity), (2) person lookup (WCA ID or name) showing Career Rating + world/continent/country rank per event, (3) that person's full competition history **across every event they've competed in** (not gated behind picking one event — each event gets its own block, per-round Round Score breakdown via a dropdown per competition). Uses `ipywidgets` **7.8.5** specifically (installed via pip, not previously a project dependency) — 8.x was tried first and its Dropdown/Select popups silently failed to open in VS Code's Jupyter extension (a known front-end/widget-protocol compatibility gap, not specific to this notebook); downgrading to 7.x fixed it. A one-time ~5-minute full-population precompute across all 17 events is cached to `data/_prototype_cache/current_career_ratings.csv.gz` (gitignored, since `data/` already is).

**Two real bugs caught and fixed while building/iterating on it** (worth remembering for any future work in this repo, not just this prototype): (1) reading that cache CSV back without `dtype=str` on `event_id`/`person_id` let pandas' chunked parser silently split numeric-looking event ids (`"222"`, `"333"`, etc.) into mixed `int`/`str` buckets, corrupting the leaderboard for exactly those events (333's top read back as 8.44 instead of the correct 36.24/Max Park) — always pin `dtype=str` on ID-like columns for any CSV round-trip of WCA data; (2) a naive per-loop closure for the per-event round-detail dropdowns would have made every event's dropdown show the LAST event's rounds regardless of selection (classic late-binding bug) — fixed with a small factory function capturing each loop iteration's variables explicitly.

The leaderboard-by-Career-Rating-and-rank design reintroduces a ranking/leaderboard concept the shipped project scope explicitly avoids — acceptable here only because this is an unshipped personal prototype, not a shift in the project's actual scope decision.

**Status as of 2026-07-11: user has stopped here** ("I'll stop the project here"), undecided on whether to share the prototype with others ("I don't know if I should share this with other. But I'll think about it and see") — not a decision to revisit unprompted. Prototype is in a working, validated state (tested end-to-end with real data/multiple people/events, no known open bugs) if they do come back to it.

**How to apply:** All formulas and decisions are in CLAUDE.md — treat it as the source of truth over this memory file if they ever disagree. Phase 1 has nothing left open, and Phase 2 hasn't started. If the user wants to resume, ask whether they mean continuing from the prototype (expand `prototype/website_preview.ipynb`) or starting Phase 2 properly (see `steps/todo.md`'s Phase 2 section for the two-rating (not three) architecture and the required "why there's no leaderboard" messaging) — don't assume which, and don't assume they've decided to share/ship the prototype just because it exists. See [[feedback_prefer_real_data]] before reaching for synthetic/constructed data in any future analysis work, and [[feedback_scope_discipline]] before adding a new notebook/feature to this project.

## THE BIG DECISION (2026-07-10): aggregation is retired, this project ships two ratings, no leaderboard

This supersedes everything below about "Performance Score" — read this first. Full reasoning and real-data evidence: `analysis/report.md` §7's addendum, `CLAUDE.md`'s Performance Rating section and Project Overview scope note.

**What happened, in sequence, all the same day:**
1. Notebook 07 was executed and *confirmed* full-career half-life weighting (no N-window) as the shipped Performance Score formula — see "Notebook 07 results" below.
2. In further discussion right after, real examples showed the "confirmed" formula still had the same core flaw as the N-window it replaced: **any aggregated average, regardless of shape, rewards competing less.** Jiahao Zhu (7 competitions, 2 of them Worlds) and Xudong Liu (1 competition ever) both out-ranked Yiheng Wang (117 competitions, official world_rank #1, reigning World Champion) under the "confirmed" formula. A competitor's own peak result gets averaged down by everything else they compete in; a competitor with almost nothing else to average against keeps their peak undiluted. This was tested under three genuinely different aggregation shapes (fixed sum/Career Rating, N-window, full-career half-life) and failed the same way every time.
3. This ruled out fixing Performance Score with yet another aggregation shape (sample-size shrinkage, Glicko-style uncertainty, outlier capping were all considered and rejected — each either reintroduces the already-rejected inactivity penalty, needs an arbitrary tuning constant, or only narrows the gap without closing it).
4. **Chess-style rating systems don't transfer to this sport**, and it's worth knowing exactly why, not just that they don't: cubing rounds are ranked fields (like a race), not 1-on-1 matches, but multi-competitor rating math for that already exists (Plackett-Luce, TrueSkill) — that's not the blocker. The real reason: chess has no direct measurement of skill, which is *why* Elo-style relative-comparison rating exists — cubing has one (the time itself), so building any relative-comparison rating throws away the actual advantage cubing has over chess.
5. **Decision: Performance Score is retired entirely as an aggregated, continuously-updating number.** Replaced by **Performance Rating** = the Competition Rating this project already computes, shown per-event (a chart/history, like a chess tournament's own "performance rating" — per-event, not career-blended). Not used for ranking anywhere.
6. **This project does not build a leaderboard, standings, or "who's best right now" feature at all.** Two ratings ship: Career Rating (lifetime) and Performance Rating (per-event). For "who's best right now," point users to WCA's own official ranking (personal best average/single — already exists) or Phase 3's simulation-based standings.
7. Separately investigated the same day: [[project_phase3_prediction]] — Phase 3 itself is now an integrate/link decision, not a build-from-scratch one, since a working simulation tool for exactly this (`wca-odds-next` / odds.nmckee.org) was found to already exist, with source verified directly.

**What this means practically:**
- `09_stability_check.ipynb` is **retired** — it was testing how sensitive an aggregated Performance Score is to one bad result; there's no aggregation left to be unstable.
- `08_display_scale.ipynb` is still needed, now covering Career Rating + per-competition Performance Rating.
- `pipeline.py`'s `performance_rating()`/`performance_score()` functions are kept, unchanged, purely for historical reproducibility of notebooks 01-07 — not used going forward. Performance Rating needs no new function; it's just the `competition_rating` column from `compute_competition_ratings()`, displayed per-event.
- The website (Phase 2) shows exactly two ratings, no leaderboard. See `steps/todo.md`'s Phase 2 section for the messaging note the user specifically wants — this needs to be explained to end users, not just decided internally, since people will ask why the site doesn't rank them.

## Notebook 07 results (2026-07-10, executed against real data — `report.md` §7)

*(This is the record of what was found before the further discussion above superseded the "confirmed" decision at the bottom. Numbers are still accurate and worth keeping.)*

- **Cliff-edge artifact reproduced exactly** with real dates/values: Yiheng Wang's old-design score peaked 0.463 right after WC2025 (2025-07-03), cliffed to 0.154 (67% drop) when WC2025 exited his N=10 window (2025-09-20), despite winning every competition in between. Full-career formula glides smoothly (0.289→0.267) instead. A milder second instance appears around WC2023 too.
- **The ad-hoc ρ=0.145-vs-0.358 correlation claim did NOT replicate.** Redone properly (full population, n=274,171 with an official world rank, not the original top-30 spot check): agreement with official world rank is 0.237 (old N=10) vs. 0.239 (full-career HL=365) vs. 0.234 (full-career HL=730) — statistically indistinguishable across all three. Established-only (≥5 comps, n=48,094) subset: ~0.65 for all three, same near-tie. The original number was almost certainly a restricted-range artifact from testing only 30 already-elite people. Worth remembering generally: ad-hoc in-chat numbers on small/restricted cohorts should be treated as provisional until redone at proper population scale.
- **User follow-up test (top-30 cross-check, requested explicitly)**: computed the top 30 by official world rank alongside the top 30 by Performance Score — only **7 of 30 overlap**. Several of the top-30-by-Performance-Score have official world ranks in the thousands/tens of thousands, reached on 1-5 competitions (e.g. Yu Qiao, world_rank #10,827, 3 comps; Yiheng Zhu, world_rank #15,161, 2 comps). Restricted specifically to the top-30-by-world-rank cohort, correlation *does* echo the original claim's direction (agreement 0.199 old N=10 vs. 0.363 full-career) but is barely significant at that sample size (p=0.29 vs p=0.049) — this is exactly the small-sample fragility the full-population test was designed to catch, and it's what led directly into the "THE BIG DECISION" investigation above.
- **Field-size/opponent-access limitation re-verified**: Tanish Dhiman (43 comps, official world_rank #437) narrows from **#1** (old N=10) to **#11/274,171** (full-career) — real improvement, still absurd. Yiheng Wang (world_rank #1) improves #254→#45; Max Park (world_rank #13) improves #262→#150.
- **`half_life_days=730` re-checked as sole recency mechanism, still holds** (for whatever it's worth now that aggregation itself is retired): top-100-by-world-rank stability under the full-career formula is 9/10 top-10 overlap, Spearman 0.986 — essentially unchanged from notebook 05's N=10-paired finding (9/10, 0.994).

## Formula summary (current, shipped)

- **Base Score** = 1 / Average (centiseconds for time events; moves for FMC; encoded value for 333mbf)
- **Round Score** = Base Score + Sum(Base Scores beaten) - Sum(Base Scores ahead)
- **Competition Rating** = Sum of Round Scores in that competition
- **Career Rating** = Cumulative running total of all Competition Ratings — can dip after a bad competition (not strictly monotonic), but has no upper bound. `06_rating_distribution.ipynb` found this is not just theoretical: 3x3x3 median Career Rating actually worsens from -0.03 (1 comp) to a trough of -0.29 (10-19 comps) before recovering past 50+ comps.
- **Performance Rating** = Competition Rating, shown per-event. **No aggregation of any kind** — see THE BIG DECISION above for why this replaced the half-life-weighted "Performance Score" design. Not used for ranking.
- **Live Rating / standings** — **not built by this project.** Deferred to Phase 3, which is itself now an integrate/link decision (see [[project_phase3_prediction]]), not a formula from this analysis phase.
- **Provisional tag**: applies to Career Rating only now (Performance Rating has no aggregation to be provisional about). < 5 career competitions → tagged.

## Open decisions (resolve via data analysis)

1. ~~**DNF handling**~~ — **Resolved** (notebook 01): `exclude` mode for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`), `zero` mode for all other events.
2. ~~**Competition strength**~~ — **Resolved** (notebook 02, no formula change): confirms Worlds >> small local for the same competitor, and that field size dominates field speed.
3. ~~**Rating farming**~~ — **Resolved** (notebook 03, no formula change): Career Rating is biased toward competing more (as expected) but not exploitably so.
4. ~~**N value**~~ — **Resolved, then superseded** (notebook 04): default N=10 under the old hard-window design; the hard window itself was later retired in favor of full-career half-life weighting, which was *itself* then retired (see THE BIG DECISION). Original N=10-vs-N=5 finding stays valid as documentation of why the hard window specifically was unstable.
5. ~~**half_life_days**~~ — **Resolved, then moot**: 730 was the right constant while there was still a half-life formula (notebook 05). There is no half-life parameter in the shipped system anymore.
6. ~~**Rating distribution**~~ — **Resolved** (notebook 06): values are human-readable, but median is negative in every one of the 17 events, and per-event scale varies wildly (`333mbf` ~26-50M× smaller than 2x2x2). Feeds directly into notebook 08 (display scale).
7. ~~**Performance Score formula validation**~~ — **Resolved, then superseded same day** (notebook 07): confirmed full-career half-life weighting as shipped, then found hours later to have the same flaw as what it replaced. See THE BIG DECISION and "Notebook 07 results" above.
8. ~~**Display scale**~~ — **Resolved** (notebook 08, 2026-07-11, no real-data pipeline run needed): show raw Career/Performance Rating values as-is, no `scale_e`/`offset_e` transform. See "Display scale decision" below.
9. ~~**Stability check**~~ — **Retired**, reconsidered once (2026-07-11) and reconfirmed. Nothing left to test stability of once Performance Rating has no aggregation. See "Notebook 09 reconsidered" below and [[feedback_scope_discipline]].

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

**Second real example (added after user follow-up)**: attendance *frequency* vs. longevity. **Ryan Pilat** (USA, world rank #39, PB 5.44s, competing since 2016, 15.3 comps/year) vs. **Feliks Zemdegs** (Australia, world rank #47, PB 5.53s, competing since 2009, 9.8 comps/year) — Ryan is now marginally faster and competes 50%+ more often per year, but his Career Rating (21.02) is still 33% behind Feliks's (28.03), because Feliks's 17-year tenure and 3x more large-field comps (35 vs 11) outweigh Ryan's higher attendance rate. This same Feliks example resurfaced later (2026-07-10) as the concrete illustration of why Career Rating alone can't answer "who's best right now" either — Feliks ranks **#10 by Career Rating** among the full 3x3x3 population, well ahead of Yiheng Wang and Tymon Kolasiński by that measure, despite being official world_rank #47. Career Rating is doing exactly what it's designed to do (reward longevity), which is precisely why it was never a candidate for a "current standing" answer.

**Decision**: no formula change. Career Rating's cumulative, unbounded-ceiling design is inherently biased toward competing more (expected, documented in CLAUDE.md), but not exploitable — per-competition reward scales with field strength strongly enough that grinding weak fields, or simply competing more often, cannot substitute for attending stronger competitions over a longer career. Full write-up in `analysis/report.md` §3, notebook is `analysis/03_rating_farming.ipynb`.

**Threshold re-run (user follow-up):** "small" was redefined from ≤30 to ≤50 competitors — 50 is the practical minimum registration cap most small/local WCA competitions actually use, so it's a more realistic cutoff than the original ≤30 guess. Large stayed ≥200. Same decision holds; magnitudes shifted (Sato's small-comp share of his total rating went from 6.6% to 29.8%), but large comps are still ~11x more valuable per competition than small ones.

## N parameter decision (notebook 04, resolved, then superseded twice)

Computed Performance Ratings (half_life=365 placeholder, since half-life wasn't resolved yet at this point) for the top-100-by-world-rank 3x3x3 universe (101 competitors after ties) under N=5, N=10, N=20. Rankings were **not** stable across N: top-10 overlap only 6/10 (N5 vs N10) and 5/10 (N5 vs N20), vs. 9/10 for N10 vs N20; Spearman 0.764 / 0.667 / 0.887 respectively. **Ben Zhao** (world rank #70) ranked dead last (101/101) under N=5 from an ordinary short cold streak, but recovered to 37th under N=10, 27th under N=20.

**Original decision**: default to N=10. All three N values remained user-selectable; this only set the default.

**First supersession (post-06, in-chat, real data):** any hard N-window — 5, 10, or 20 — produces a cliff-edge artifact (see Yiheng Wang case above). Performance Score moved to half-life weighting over full career history with no N-window at all.

**Second supersession (THE BIG DECISION, same day as notebook 07):** the full-career half-life replacement was itself retired — see above. There is no window *or* half-life parameter in the shipped system at all anymore; Performance Rating is unaggregated. The original N=10-vs-N=5 finding is preserved as documentation of why a hard window specifically was unstable, not deleted. Full write-up in `report.md` §4 (superseded addendum) and §7 (further addendum), notebooks are `analysis/04_n_parameter.ipynb` and `analysis/07_performance_recency.ipynb`.

## Half-life decision (notebook 05, resolved, then moot)

N held fixed at 10 throughout (under the old hard-window design). Computed Performance Ratings for the top-100 universe under `half_life_days=365` vs `730`. Aggregate rankings are far more stable than the N comparison was: top-10 overlap 9/10, Spearman 0.994, mean |rank shift| 2.04. Most elite competitors compete often enough that their last-10-comp window is tightly clustered in time (e.g. Yiheng Wang, world #1: 59-day window, 0.84% relative HL difference).

Sensitivity concentrates in competitors with spread-out competition windows: **Yezhen Han** (world #49, inactive 881 days as of snapshot, last-10-window spanning 1561 days) shows a 14.2% relative difference and swings from rank 2 to rank 8 between HL=365/730. **Comeback case: Nikodem Buda** (real 421-day break, non-COVID) — right after his comeback, HL=365 already rates him higher than HL=730 (0.0765 vs 0.0533) because it lets a strong comeback result outweigh weaker pre-gap history faster.

Also proved (0 mismatches across 202 checks) that normalized weighting makes an aggregated Performance Score mathematically frozen the instant someone stops competing — this specific "freeze" property is actually part of *why* the aggregated approach was ultimately abandoned (see THE BIG DECISION): freezing means a competitor who stops right after a peak keeps 100% of it forever, while one who keeps competing keeps diluting their own.

**Considered and rejected: SCR's `0.99^days` decay.** Not a different formula — any `0.99^days` decay equals `0.5^(days/H)` with `H ≈ 69 days`. Rejected because SCR pairs that aggressive decay with a separate explicit inactivity-decay penalty, which contradicts this system's no-inactivity-penalty design.

**Original decision**: `half_life_days = 730` (fixed system constant). **Now moot** — there is no half-life parameter in the shipped system anymore, since Performance Rating has no aggregation at all. Kept as documented history of why the aggregated approach didn't work either, even with the "right" half-life. Full write-up in `report.md` §5, notebook is `analysis/05_half_life.ipynb`.

## Rating distribution decision (notebook 06, resolved, no formula change — but caught a doc bug)

Computed Career Rating and (then-current) Performance Score for **every** competitor (not a top-N slice) across all 17 current WCA events. Median raw rating is negative in every single event, not just BLD — `1/time`'s convexity means a competitor must out-finish more than half the field *by count* to net a positive Round Score, and most competitors are casual/one-off. Career Rating (a cumulative sum) gets *more* negative through low-to-mid experience — 3x3x3 median worsens from -0.03 (1 comp) to a trough of -0.29 (10-19 comps), only turning positive at 50+ comps (+1.42, though 37.8% of that group is still negative).

This also caught a real documentation bug: CLAUDE.md previously said Career Rating "never decreases" — false, since a below-average competition nets a negative Round Score. Fixed in CLAUDE.md and `report.md` §3 to say it can dip after a bad competition but has no upper bound.

Values are human-readable: 3x3x3 Career Rating spans roughly -21 to +36 even at the extremes, both fine at 2-3 decimal places with no offset/multiplier needed (heavily right-skewed). Rating scale is wildly inconsistent across events — `333mbf` ~26-50M× smaller than 2x2x2, since its input is an encoded value in the hundreds of millions/billions rather than centiseconds — confirming per-event display scaling is needed (feeds notebook 08).

**Decision**: no formula change; both findings (negative-median framing, per-event scale mismatch) become website display/framing requirements for notebook 08. Full write-up in `report.md` §6, notebook is `analysis/06_rating_distribution.ipynb`.

## Display scale decision (notebook 08, resolved 2026-07-11 — documented as a note, no full pipeline run)

**Decision: show the raw Career Rating / Performance Rating number as-is.** No `scale_e`/`offset_e` linear transform, no `BASE`/`UNIT` constants, no whole-number conversion. This closes both open questions `06` raised, by taking the simplest option already on the table for each: negative values shown honestly/unsoftened (not Elo-recentered — `06` found the lowest Career Ratings belong to some of the most dedicated, longest-tenured competitors, e.g. Chris Martin, 277 comps, not casual beginners), and growth stays linear/unbounded (no top-end compression).

The one real formatting need that survives: **per-event decimal precision**, not scaling — `333mbf`'s ~1.29e-6 ceiling vs. `222`'s ~64.04 means a fixed decimal count won't render every event legibly. `08_display_scale.ipynb` includes a small illustrative `suggested_decimals()` snippet built directly on `06`'s already-published max-value table (no data reload, no pipeline re-run) — anchors ~3 significant figures per event's known max.

Why no full pipeline run: unlike 01-07, this had no parameters to calibrate or behavior to backtest against real data — `06` already had everything needed. First time in this project a notebook was resolved as a documentation note instead of an executed analysis; see [[feedback_scope_discipline]] for the general principle this established.

Also caught and fixed along the way: the notebook's `source` cells were initially written with literal `\n` (backslash-n text) instead of real line breaks via the NotebookEdit tool, rendering as one unbroken line per cell. Rebuilt via a script writing proper nbformat JSON (list-of-lines `source`, real newlines) instead of relying on NotebookEdit's `new_source` string escaping.

## Notebook 09 reconsidered (2026-07-11) — retirement reconfirmed, not written up

User proposed reviving `09_stability_check.ipynb` using a real case: Juliette Sébastien (2014SEBA01), DNF-eliminated in the Euro2024 **Semi Final** (not "second round" as first described — she actually placed 37th/490 in the real Second round; the DNF/123rd-of-125/elimination was in round_type_id `3`, Semi Final). Real pipeline pull (full 3x3x3 event, `load_event_with_dates` + `compute_all_round_scores` + `compute_competition_ratings` + `compute_career_ratings`, filtered to her) found:

- Her Euro2024 Competition Rating was **+1.12** (net positive, one of her best-ever single competitions) despite the Semi Final DNF — because Round Score is summed **per round**: Round 1 (+0.873, beat ~1112/1118), Round 2 (+0.402, beat ~453/490), Semi Final DNF (-0.151). The bad round didn't retroactively poison the rounds she'd already banked at the same competition.
- Her Career Rating shows **no dip at all** through Euro2024 (20.019 → 21.143 → 21.428, straight climb).
- Across her whole 192-competition, 12-year career, only **2** competitions were ever net-negative — both from 2014-2015, nothing since. No recent "bad competition causes a dip" example exists in her data at all.

User's conclusion, which is correct and is the actual reason to keep 09 retired: "Multiple negative scores will affect ratings. You don't need analysis to show that" — Career Rating is a plain cumulative sum, so this is arithmetic, not an empirical property to validate. The old notebook 9 only made sense when Performance Score was a half-life-weighted aggregate with genuine decay/recovery interactions to test; a running sum has none of that. **Per the user's explicit request, none of this (the Juliette numbers, the round-level finding, the reconfirmation) was written into `report.md` or the notebook** — it lives only here, so a future session doesn't repeat the same pull. See [[feedback_scope_discipline]] for the general lesson.

## Resolved design decisions

- **333mbf Base Score**: use 1/encoded_value as-is. The WCA encoding guarantees smaller value = better result, so the formula works identically to all other events.
- **Rounds with no average (average = 0)**: use `best` single as the Base Score input. Applies to Bo1/Bo2/Bo3 format rounds and head-to-head finals (WCA database does not record individual times for head-to-head yet).
- **Ties**: break by `best` single — the competitor with the better single is ranked higher and counts as having beaten the tied competitor. Mirrors WCA's own tiebreak rule.
- Competition size naturally affects rating (intentional — winning Worlds > winning local)
- No cross-event normalization (each event has its own scale)
- No record bonuses (WR/CR/NR)
- No inactivity penalty
- **Two ratings ship, neither is a ranking**: Career Rating = lifetime accumulated output (longevity); Performance Rating = per-competition record, no aggregation ("how did I do at this event"). No third, cross-competitor rating is built by this project — see THE BIG DECISION above.

## Code structure

```
analysis/
  pipeline.py                   # Core formula logic — validated against real data. performance_rating()/performance_score() are RETIRED, kept only for notebooks 01-07's reproducibility. Performance Rating needs no function — it's compute_competition_ratings()'s output, shown per-event.
  01_dnf_handling.ipynb         # Done — executed, findings cell + report.md §1 written
  02_competition_strength.ipynb # Done — executed, findings cell + report.md §2 written
  03_rating_farming.ipynb       # Done — executed, findings cell + report.md §3 written (re-run with ≤50 small threshold)
  04_n_parameter.ipynb          # Done — executed, findings cell + report.md §4 written (+ superseded addendum)
  05_half_life.ipynb            # Done — executed, findings cell + report.md §5 written
  06_rating_distribution.ipynb  # Done — executed, findings cell + report.md §6 written
  07_performance_recency.ipynb  # Done — executed 2026-07-10, findings cell + report.md §7 written + a further addendum cell recording same-day supersession
  08_display_scale.ipynb        # Done — resolved as a documentation note (no full pipeline run), findings cell + report.md §8 written
  09_stability_check.ipynb      # RETIRED — nothing left to test, see THE BIG DECISION. Reconsidered 2026-07-11, retirement reconfirmed (not written up, see memory only)
  10_swiss_comparison.ipynb     # REMOVED 2026-07-11 — out of scope ("a separate project"), see [[feedback_scope_discipline]]
  report.md                     # Paper-ready write-up, one section per analysis — §1-§8 written, §7 has a long addendum
```

See [[feedback_analysis_notebooks]] for the report convention (Findings cell in notebook + prose in report.md).

## pipeline.py implementation notes (useful when extending it)

- Only `results.tsv` + `competitions.tsv` are needed — `result_attempts.tsv` is unused, since Base Score comes from the already-aggregated average/best columns.
- `compute_round_scores` uses the WCA `pos` column directly for beaten/ahead ordering rather than re-deriving order from average/best — `pos` already implements the official best-single tiebreak.
- `load_results_for_event` reads `results.tsv` in 500k-row chunks, filtering to one event per chunk, to keep peak memory low despite the ~600MB file.
- `dnf_mode="auto"` (default everywhere) resolves per-event via `default_dnf_mode()`; pass `"exclude"`/`"zero"` explicitly to force a mode for comparison.
- `performance_rating(n=10, ...)` and `performance_score(...)` (and their `_timeseries` variants) are all **retired** — do not use for new work. Kept, unchanged, purely so notebooks 01-07 remain reproducible. Performance Rating going forward is just `compute_competition_ratings()`'s `competition_rating` column, shown per-event, no further function needed.

## Next session

**Phase 1 analysis is complete as of 2026-07-11** — all 9 planned notebooks resolved (08 as a documentation note, 09 retired/reconfirmed), and a stray 10th notebook was added and removed the same cycle (out of scope, see [[feedback_scope_discipline]]). Nothing is open in Phase 1. Next work is **Phase 2 (website)** — see `steps/todo.md`'s Phase 2 section for the two-rating (not three) architecture and the required "why there's no leaderboard" user-facing messaging. Before starting Phase 2, re-read `CLAUDE.md`'s Project Overview scope note in full — this project ships exactly two ratings and no ranking/leaderboard feature, settled after extensive back-and-forth, and that decision should not get re-litigated from scratch by a fresh session picking up the website work.
