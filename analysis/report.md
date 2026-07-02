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
