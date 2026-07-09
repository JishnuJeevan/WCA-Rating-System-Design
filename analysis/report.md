# WCA Performance Rating System — Analysis Report

Paper-ready write-up of findings from each analysis notebook in `analysis/`. See the
corresponding notebook for the full code and raw output; this document holds the
prose conclusions.

## 1. DNF Handling (`01_dnf_handling.ipynb`)

### Base Score input correction

Before comparing DNF handling strategies, a data-modeling issue in the Base Score
input had to be corrected. The rating system's original rule computed Base Score
from `average`, falling back to `best` only when `average = 0` (intended to cover
Best-of-1/2/3 finals, where the WCA database does not record an average). This rule
holds for standard events — in 3x3x3, Best-of-3 rounds have `average = 0` in 100% of
recorded results. It does not hold for blindfolded events: in 3x3x3 Blindfolded,
Best-of-3 rounds populate `average` with a mean-of-3 value in 98% of results, even
though WCA regulations rank these rounds by best single, not by that mean. As a
result, a competitor who solved 1 of 3 attempts (a real, ranked result reflected in
`best`) but failed the other two would have `average = -1` (a mean-of-3 requires all
three attempts to succeed), and the original rule would misclassify them as a full
DNF. This was not a rare edge case: it affected 55.8% of all 3x3x3 Blindfolded
results ever recorded, 44.0% of 4x4x4 Blindfolded, and 33.7% of 5x5x5 Blindfolded.

The fix: for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`), Base Score is now
always computed from `best`, regardless of format, matching how WCA actually ranks
these rounds. This corrected the measured 3x3x3 Blindfolded DNF rate from a spurious
~90% (an artifact of the misclassification) to a realistic 34.5%.

### DNF rate by event

With the corrected Base Score input, DNF rates were measured across the four BLD
events and 3x3x3 Cube as a non-BLD baseline:

| Event | DNF rate |
|---|---|
| 3x3x3 Blindfolded | 34.5% |
| 4x4x4 Blindfolded | 50.1% |
| 5x5x5 Blindfolded | 63.0% |
| 3x3x3 Multi-Blind | 36.6% |
| 3x3x3 Cube (baseline) | 0.8% |

BLD events DNF 50–90x more often than a standard event. This confirms the premise
motivating this analysis: a DNF in a BLD event is a structurally different outcome
than a DNF in a standard event, where it overwhelmingly reflects an execution
mistake rather than a difficult, high-variance attempt.

### Round Score distribution under each DNF mode

Two DNF handling strategies were compared:

- **`zero`**: a DNF competitor receives Base Score 0 but remains in the round's
  scoring pool, so every finisher counts them as "beaten." Because their own Base
  Score is 0, this does not benefit finishers, but the DNF competitor's own Round
  Score becomes `0 + (small sum of anyone ranked below them) − (sum of everyone who
  finished ahead)` — a substantial negative number in a competitive field.
- **`exclude`**: a DNF competitor is removed from the round's scoring pool entirely.
  They are not counted as "beaten" by anyone and do not count anyone as "ahead" of
  them. Their Round Score is a neutral 0.

Under `exclude`, every DNF result produces Round Score exactly 0 by construction.
Under `zero`, DNF Round Scores spread substantially negative — for 3x3x3
Blindfolded, the 1st percentile of DNF Round Scores is approximately −0.014, roughly
equivalent to the combined Base Score of beating twenty sub-20-second finishers in a
single round. Given DNF occurs in over a third of all 3x3x3 Blindfolded results, this
is not a rare tail penalty but a routine one under `zero` mode.

### Impact on top-10 world-ranked competitors

The decisive test was whether `zero` mode produces sensible ratings for elite BLD
competitors. The effect varies sharply by event:

- **3x3x3 Blindfolded**: top-10 world-ranked competitors DNF rarely (0–13% of
  rounds), reflecting high execution accuracy at the elite level. `zero` mode costs
  them only ~3.4% of career rating on average relative to `exclude` — the two modes
  are nearly interchangeable for this group.
- **4x4x4 / 5x5x5 Blindfolded**: even top-10 world-ranked competitors DNF 5–36% of
  rounds, since these events are intrinsically harder regardless of skill. `zero`
  mode costs this group ~30% of career rating on average, and for two competitors —
  a #9-ranked 4x4x4 Blindfolded competitor and a #8-ranked 5x5x5 Blindfolded
  competitor — `zero` mode pushes their entire career rating **negative**, i.e. a
  top-10-in-the-world competitor scoring worse than someone who has never attempted
  the event.

### Decision

`dnf_mode = "exclude"` for BLD events (`333bf`, `444bf`, `555bf`, `333mbf`);
`dnf_mode = "zero"` for all other events. This is now the default behavior of
`pipeline.py`'s `compute_round_scores` via `default_dnf_mode(event_id)`
(`dnf_mode="auto"`). The `zero` mode's effect on 4x4x4/5x5x5 Blindfolded — pushing
elite competitors' career ratings negative — is clear evidence that punishing DNF is
unfair in events where even the best competitors in the world fail regularly. For
non-BLD events, DNF is rare (well under 1%) and typically reflects a genuine
mistake, so `zero` mode's punishment is both appropriate and low-risk of this kind of
distortion. Both modes remain available as an explicit override in `pipeline.py` for
further testing.

## 2. Competition Strength Check (`02_competition_strength.ipynb`)

Competition Rating is the unit of accumulation for both Career Rating (cumulative
sum) and Performance Rating (weighted average of the last N). If a Competition
Rating from Worlds doesn't outweigh one from a small local, both ratings are broken
at the source, so this is the load-bearing assumption checked before analyzing N,
half-life, or the rating distribution.

### Main test: the same competitor at Worlds vs. a small local win

Using 3x3x3, every competitor who both won (`pos == 1` in the Final) a small
competition (field size ≤ 20) and separately appears in a World Championship's
results was identified via `WCA_export_championships.tsv`
(`championship_type == 'world'`). 466 competitors satisfy both conditions; the
strongest-ranked is **Max Park** (world rank #13, multiple-time world champion),
who won `RenoFall2018` — a 20-person Northern California local — and has attended
every World Championship from 2013 to 2025.

| Competition | Field size | Competition Rating |
|---|---|---|
| RenoFall2018 (won, local) | 20 | 0.0316 |
| WC2019 (Worlds) | 807 | 1.052 |
| WC2025 (Worlds) | 1823 | 2.391 |

For the same competitor at a comparable skill level, WC2019 scores **33x** higher
than the small local win, and WC2025 (the largest Worlds yet) scores **76x**
higher. Plotting Competition Rating against field size across Max Park's entire
3x3x3 history shows Worlds appearances sitting far above the bulk of local/national
competitions, tracking field size closely throughout. The main test passes: the
rating scale behaves correctly at the extremes.

### Bonus test: a real invite-only comp vs. a large open Nationals

Two real competitions were compared directly, rather than a constructed field:
**CubingUSA All Stars 2025** — an invite-only competition, 81 competitors across
all 17 events (32 in 3x3x3) — vs. **CubingUSA Nationals 2023** — a large open
competition, ~1000 competitors across all events (1014 in 3x3x3). Max Park won
both outright, making him a clean same-competitor, same-era natural experiment.
All Stars' field was genuinely elite — round 1 top 8 in 3x3x3 ran 5.03s–6.37s.

| Competition | Field size (3x3x3) | Max Park's Competition Rating |
|---|---|---|
| CubingUSA All Stars 2025 (invite-only) | 32 | 0.0791 |
| CubingUSA Nationals 2023 (open) | 1014 | 1.3090 |

Nationals scores **16.6x higher**, despite All Stars being the faster, more
elite field and Max Park winning both. This is a direct consequence of what a
winner's Round Score reduces to: for the 1st-place finisher, `sum_ahead` is zero
and `sum_beaten` covers everyone else in the pool, so their Round Score equals the
sum of every Base Score in the round, including their own. That sum grows with the
**number** of competitors far more than with how fast any one of them is — 1014
competitors, even at ordinary open-competition speeds, produce a much larger sum
than 32 competitors at elite speeds. This matches the "competition size naturally
affects rating" design decision already documented in `CLAUDE.md` — the same
mechanism that makes Worlds so thoroughly outscore any local in the main test
above.

### Decision

No formula change — both tests produced the expected, documented behavior. The
main test confirms Competition Rating scales correctly with competition strength
at the extremes. The bonus test confirms and quantifies that field **size**
dominates field **speed**, which is intentional per `CLAUDE.md`'s design
decisions, but is worth surfacing explicitly on the website (e.g. showing field
size alongside Competition Rating) so a small elite field isn't misread as "weak"
relative to a larger, slower one.

## 3. Rating Farming Check (`03_rating_farming.ipynb`)

Career Rating is a cumulative sum that never decreases, so it is inherently biased
toward competitors who compete more often. This analysis checks whether that bias is
*exploitable* — whether a competition history dominated by many small, weak-field
local competitions can inflate Career Rating unrealistically. Performance Rating is
out of scope here: it only looks at the last N competitions with decay weighting, so
old small competitions fall out of its window and cannot affect it the same way.

**Threshold note**: this analysis originally defined "small" as ≤30 competitors. It
was re-run with "small" redefined as ≤50 competitors — the practical minimum
registration cap most local/small WCA competitions actually run at, so ≤50 better
reflects what a genuinely small competition looks like in practice. "Large" stays
≥200 in both passes. The numbers below are from the ≤50 pass; differences from the
original ≤30 pass are called out inline.

### Finding real subjects

Using `WCA_export_ranks_average.tsv` (274,171 ranked 3x3x3 competitors total, so
top-100 is comfortably world-class), the current top 10 turn out to be dominated by
competitors — mostly Chinese — who almost never attend small competitions,
plausibly because the competitions available to them are already large
regional/national events. Broadening to top 100 surfaces **Caio Hideaki Sato**
(Brazil, world rank #39), whose competition history is dominated by small fields —
not by choice, but because South America's competitive scene is structurally
smaller than Asia's or the US's. Even the region's own continental championship,
`SAC2026` (South American Championship), had only 413 competitors in 3x3x3, versus
1000+ at a typical US or Chinese national championship. Sato has attended 134
3x3x3 competitions, **59** of them small fields (≤50 competitors) and only 3 large
ones (≥200) — at the old ≤30 threshold this was 16 small comps, so the wider
threshold roughly quadruples his small-comp count. As a majors-only comparison at a
similar ability level, **Seung Hyuk Nahm** (Korea, world rank #31) has attended 90
competitions, **3** of them small (0 at the old ≤30 threshold) and 28 large ones —
still reflecting Korea/Asia's much larger competitive scene, just not *quite* as
starkly as "zero small competitions ever."

### Career Rating trajectories

Both competitors' Career Rating trajectories climb steadily over their careers, with
no visible jump or change in slope around Sato's small competitions, even though far
more of his history is now marked "small." Despite attending 44 *more* competitions
than Nahm — including 59 small ones Nahm has only 3 of — Sato's final Career Rating
(7.82) ends up substantially **lower** than Nahm's (22.45). These totals are
identical to the ≤30 pass, since Career Rating itself does not depend on the small/
large threshold — only how competitions get bucketed for this analysis does.

### Per-competition contribution

The direct test is how much a small competition is worth compared to a large one,
for the same person:

| Competitor | Small comps (≤50) | Large comps (≥200) | Avg. rating per small comp | Avg. rating per large comp |
|---|---|---|---|---|
| Caio Sato (rank #39) | 59 | 3 | 0.039 | 0.428 |
| Seung Hyuk Nahm (rank #31) | 3 | 28 | 0.041 | 0.548 |

For Sato, a large competition is worth **~11x** as much Career Rating as a small
one (down slightly from ~13x at the ≤30 threshold, since the wider cutoff pulls in
some medium-small competitions worth a bit more than his very smallest ones). His 59
small competitions — 44% of everything he's ever attended — contribute 29.8% of his
final Career Rating (2.33 of 7.82); removing them entirely would cost him about 30%
of his total. This is a much bigger share than the under-10% seen at the ≤30
threshold, simply because 44% of his competitions now count as "small" instead of
12% — the wider, more realistic threshold captures more of what he actually attends,
not a new loophole. Nahm's per-large-competition value (0.548) stays on the same
scale as Sato's (0.428), and his 3 small comps land at almost the identical
per-comp value as Sato's (0.041 vs. 0.039) — confirming the two are measured
consistently and the gap between them reflects the competitive **scene each has
access to**, not attendance volume. Breaking this down by year (unaffected by the
threshold change, since it groups by year rather than size class), Sato's
per-competition rate holds flat around 0.04–0.09 in every year of his career
regardless of whether he attended 5 or 23 competitions that year, and Nahm's stays
consistently 3–6x higher (0.13–0.41) — attendance volume does not itself buy a
higher rate of return.

### Second example: attendance frequency and longevity, not just field size

A related concern is attendance *frequency* rather than field size — does competing
much more often let a newer competitor out-accumulate a competitor with a much longer
career? **Ryan Pilat** (USA, world rank #39, PB average 5.44s, competing since 2016,
15.3 competitions/year) and **Feliks Zemdegs** (Australia, world rank #47, PB average
5.53s, competing since 2009, 9.8 competitions/year) are a clean real pair: Ryan is now
marginally faster and ranked slightly higher, and competes over 50% more often per
year, but has 7 fewer years of tenure.

| Competitor | Career span | Comps/year | Small comps (≤50) | Large comps (≥200) | Career Rating |
|---|---|---|---|---|---|
| Ryan Pilat | 10.0 yrs | 15.3 | 25 | 11 | 21.02 |
| Feliks Zemdegs | 16.9 yrs | 9.8 | 29 | 35 | 28.03 |

Despite competing far more often per year, Ryan's Career Rating is still **33% behind**
Feliks's — an outcome completely unchanged from the ≤30 pass, since Career Rating
doesn't depend on this threshold. What *does* change is the small-comp picture: at
≤30, Feliks looked like the one attending more small comps by a wide margin (7 vs. 1);
at the more realistic ≤50 threshold their small-comp counts are actually close (29 vs.
25). Feliks's 17-year tenure and 3x more large-field competitions (35 vs. 11) are what
drive the gap, not small-competition attendance either way — raw frequency doesn't
track field-size exposure, and neither threshold changes that conclusion.

This pair also gives a real illustration of Career Rating and Performance Rating
correctly diverging (`CLAUDE.md`'s "rewards longevity" vs. "rewards recent form"
distinction): their most recent Performance Ratings (N=5, half-life=365) overlap —
Ryan's last five readings run 0.108–0.227, Feliks's run 0.146–0.268 — consistent with
their near-identical current PBs and world ranks. Performance Rating correctly shows
them as roughly even *right now*, while Career Rating correctly favors Feliks for his
much larger accumulated competitive output. Neither number contradicts the other; they
answer different questions.

### Decision

No formula change. Career Rating's "never decreases" property is inherently biased
toward competing more, as expected and documented in `CLAUDE.md`, but that bias is
not exploitable in practice: the per-competition reward scales with field strength
strongly enough (consistent with the competition strength check in §2 above) that
a competition history dominated by small fields — whether by choice or by the
limits of a competitor's local scene — cannot meaningfully substitute for attending
stronger competitions over a longer career. This conclusion is robust to the choice
of "small" threshold: re-running with ≤50 competitors (the practical minimum
registration cap most small competitions use, versus the original ≤30) changes the
magnitude of Sato's small-comp contribution (29.8% of his total vs. under 10%
before) but not the direction or the decision — large comps still outweigh small
ones by roughly an order of magnitude per competition either way. This also means
competitors from regions with structurally smaller competitive scenes (e.g. South
America vs. Asia/US) are not unfairly penalized relative to their actual skill:
their Career Rating simply reflects the competitions genuinely available to them.

## 4. N Parameter Test (`04_n_parameter.ipynb`)

Performance Rating is a half-life-weighted, normalized average of a competitor's last
N Competition Ratings, where N (5, 10, or 20) is a user-selectable website setting.
`CLAUDE.md` asked whether the top-100 3x3x3 ranking order is stable across N — if so,
default to N=5 for simplicity. Half-life is a separate open parameter (§5); this
analysis fixes `half_life_days=365` throughout as a working placeholder so N is the
only variable under test.

### Setup

Using the same top-100-by-current-world-rank universe as §3 (`WCA_export_ranks_average.tsv`,
event `333`) — 101 competitors after ties at rank 100 — Performance Rating was computed
for every competitor as of a single shared snapshot date (2026-06-27, the latest 3x3x3
competition in the dataset), under N=5, N=10, and N=20. Nearly everyone has enough
history for the comparison to be meaningful: all 101 have ≥5 competitions banked, 99
have ≥10, and 88 have ≥20 (median 59 total competitions, minimum 8).

### Rankings are not stable across N

| Comparison | Top-10 overlap | Spearman rank correlation | Mean \|rank shift\| (max) |
|---|---|---|---|
| N=5 vs. N=10 | 6/10 | 0.764 | 14.38 (64) |
| N=5 vs. N=20 | 5/10 | 0.667 | 17.68 (74) |
| N=10 vs. N=20 | 9/10 | 0.887 | 10.50 (38) |

N=10 and N=20 largely agree with each other; N=5 is the clear outlier in every
measure. Only half of the N=5 top 10 survives at N=20.

### N=5 can badly misrank a genuinely elite competitor

**Ben Zhao** (world rank #70) illustrates the failure mode concretely: he ranks
**dead last (101st)** of the top-101 cohort under N=5, but 37th under N=10 and 27th
under N=20. His competition history explains why — his 5 most recent competitions
before the snapshot all scored low (Competition Rating 0.03–0.10), immediately
following several much stronger results further back (1.06 in mid-2024, 2.13 in
mid-2025) that a 5-competition window excludes but a 10- or 20-competition window
still captures. A world-top-100 competitor landing in last place among his peers
purely from an ordinary short cold streak is a real defect of N=5, not the intended
"responsive to recent form" behavior.

### N=10 captures most of the benefit of N=20

Mean absolute rank shift drops from 14.38 (N5→N10) and 17.68 (N5→N20) to just 10.50
(N10→N20) — most of the settling from N=5's instability has already happened by
N=10. Combined with 88 of 101 competitors having at least 20 competitions banked
versus 99 with at least 10, N=20 is achievable for nearly everyone here but buys
little additional stability over N=10 for a meaningfully longer history requirement.

### Decision

Default to **N=10**, not N=5. `CLAUDE.md`'s guidance was to default to N=5 for
simplicity *if* rankings prove stable across N — they do not: 50–60% top-10 overlap
and the Ben Zhao case show N=5 lets an ordinary short slump dominate a rating and
badly misrank a clearly elite competitor. N=10 already resolves most of that
instability (Ben Zhao recovers to a plausible 37th), tracks N=20 closely (Spearman
0.887, the highest of any pair), and requires half as much competition history to
fill its window. All three values remain available as an explicit user-selectable
setting on the website per `CLAUDE.md`; this decision only concerns the initial
default shown to users.

## 5. Half-Life Parameter Test (`05_half_life.ipynb`)

Performance Rating weights each Competition Rating in the last-N window by
`0.5 ^ (days_since_competition / half_life_days)`. Unlike N, `half_life_days` is not
a user-selectable website setting — `CLAUDE.md` calls for a single fixed value,
either 365 or 730. N is held fixed at 10 (§4) throughout this analysis.

### Why not adopt SCR's `0.99^days` decay instead

Speedcube Ratings' recency weight, `0.99^days_since`, is not a different formula from
ours — any `0.99^days` decay can be rewritten as `0.5^(days/H)` with
`H = ln(0.5)/ln(0.99) ≈ 69 days`. Adopting it would just mean setting
`half_life_days ≈ 69`, a third and much more aggressive candidate than the two
`CLAUDE.md` specifies. That value doesn't fit this project: SCR pairs its 69-day
recency weight with a *separate*, explicit inactivity-decay mechanism, on the
assumption that competitors compete often enough for a 69-day half-life to be barely
noticeable. `CLAUDE.md` explicitly rejects that model ("no inactivity penalty —
rating freezes until the competitor attends another competition"), and §3 already
documented real, elite competitors (Caio Sato, Seung Hyuk Nahm) who go many months
between competitions for structural reasons tied to their local competitive scene,
not lack of skill. A 69-day half-life would treat that normal gap as most of a
career's worth of decay. This analysis therefore tests between the project's own two
intended candidates, 365 and 730, rather than importing SCR's constant.

### Aggregate ranking stability is high either way

Across the same top-100-by-world-rank 3x3x3 universe used in §3–§4 (101 competitors
after ties), Performance Rating (N=10) was computed under `half_life_days=365` and
`half_life_days=730`:

| Comparison | Top-10 overlap | Spearman rank correlation | Mean \|rank shift\| (max) |
|---|---|---|---|
| N=5 vs. N=10 (§4, for reference) | 6/10 | 0.764 | 14.38 (64) |
| HL=365 vs. HL=730 | 9/10 | 0.994 | 2.04 (12) |

Half-life is a far gentler lever than N for this population. Most top-100 competitors
compete often enough that their last-10-competition window is tightly clustered in
time — e.g. Yiheng Wang (world rank #1), whose last 10 competitions span just 59
days, shows only a 0.84% relative difference in Performance Rating between the two
half-lives.

### Sensitivity concentrates in sparsely-competing histories

Where a competitor's last-10-competition window is spread across a long stretch of
calendar time, the two half-lives diverge more (confirmed by a clear positive
correlation between window span and relative HL sensitivity across the group).
**Yezhen Han** (world rank #49) illustrates this concretely: inactive for 881 days
(~2.4 years) as of the snapshot date, with a last-10-window spanning 1561 days, their
Performance Rating differs by 14.2% between the two half-lives — enough to swing
their rank from 2nd to 8th in the group. Because their strongest results came right
before they stopped competing, the shorter half-life (365) weights those more
heavily relative to older results in the same window, producing a higher frozen
rating than the longer half-life (730), which spreads weight more evenly across the
full multi-year window.

This also confirms a property of the formula itself: normalized weighting means
extending the evaluation date past a competitor's last competition multiplies every
weight in their window by the same constant, which cancels out of the weighted
average. Performance Rating is therefore mathematically frozen the instant someone
stops competing — verified directly for all 101 top-100 competitors (0 mismatches
across 202 checks comparing evaluation at a shared snapshot date vs. each person's
own last competition date). The half-life choice only affects *which* frozen value a
long-inactive competitor is left with, based on how their pre-inactivity window was
shaped — not whether their rating keeps decaying while they're away, which it never
does under either value.

### The comeback case

The clearest test of "active vs. 1-2-years-inactive" is a competitor who genuinely
returns after a long gap. **Nikodem Buda** took a real 421-day break (2024-05-31 to
2025-07-26 — well clear of the COVID-era competition hiatus that dominates most
large gaps in the dataset) and came back with a strong result. Right at his comeback
competition, `HL=365` already rates him noticeably higher than `HL=730` (0.0765 vs.
0.0533, N=10) because it lets a strong comeback result outweigh a weaker pre-gap
history faster; `HL=730` is slower to move a competitor off their established
pre-gap level, whether the new result is better or worse.

### Decision

`half_life_days = 730`. Aggregate rankings are stable under either value, so the
deciding factor is how each treats the minority of competitors with sparse or
gapped competition histories — and 730 is the more defensible choice there. It
aligns with the WCA World Championship's 2-year cycle (`CLAUDE.md`), and it is the
more conservative option for a system that explicitly promises no inactivity
penalty: it anchors a competitor's frozen rating closer to their established
pre-gap level rather than letting a single comeback result swing it as fast as
`HL=365` would. This mirrors the reasoning behind defaulting N to 10 rather than 5
(§4) — favor stability against the ordinary, often structural, irregularity of WCA
competition schedules over maximum responsiveness to the single most recent result.
Unlike N, half-life is not user-selectable, so this is a fixed system constant.
