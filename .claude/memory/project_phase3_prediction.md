---
name: project_phase3_prediction
description: Future phase (after analysis + website launch) — competition win probability + time-range prediction. Decided 2026-07-10 NOT to build a from-scratch simulation model — a working, technically sound open-source implementation (wca-odds-next / odds.nmckee.org) already exists; Phase 3 is now an integrate/link/adapt decision, not a build-and-backtest research project.
metadata:
  type: project
---

Planned sequencing, decided explicitly by the user: **analysis (7 notebooks) → build and launch the website → THEN revisit prediction/standings → add it as a feature, in whatever form makes sense.** Not folded into the original 7-notebook analysis phase, and not built before the website — it comes after the core rating system is established and live.

The prediction feature itself: predict competition winners with a win probability, and estimate the average/time range a competitor might achieve.

## Decided 2026-07-10: don't build our own simulation model — reuse/link to an existing one instead

**User's reasoning, directly**: any simulation model — ours or anyone else's — can only ever produce an *estimate*, never an exact number. Since a working, technically sound implementation of exactly this already exists and is open source (`wca-odds-next`, running at odds.nmckee.org), building an independent one from scratch would just be "a derivation with some estimate" — no more accurate than what's already there, just redundant effort. This reframes Phase 3 from a build-and-backtest research project into an integration/reuse decision.

**What already exists** (verified directly from source, 2026-07-10 — `github.com/mckeenicholas/wca-odds-next`, Rust backend + Vue frontend, Postgres-backed, synced from real WCA data):
- Fits a **skew-normal distribution** (not plain normal/lognormal) per competitor from their real individual solve times — chosen because solve times are asymmetric (a hard floor near someone's best-possible time, a long tail upward from mistakes). Parameters fit via method of moments (weighted mean/variance/skewness), not full MLE — cheap and fast.
- **Half-life recency weighting on the input data** — `weight = e^(-ln(2)/half_life × days_since)`, mathematically identical to this project's own `0.5^(days/H)` formula. Half-life is a tunable parameter.
- **Outlier trimming** (beyond 2 standard deviations) before fitting, so one freak result doesn't distort the distribution.
- **DNF modeled as a separate probability**, decoupled from the continuous time fit — rolled first during simulation, before deciding whether to even draw a time.
- **Monte Carlo simulation**: draws the right number of solves per competitor per simulated round from their fitted distribution, computes the average under real WCA rules, ranks by (average, best) — same tie-break as this project uses (best single breaks ties) — repeats thousands of times. Win probability and time-range histograms both fall out of the same simulation loop.
- Supports manual time overrides for hypothetical "what if" scenarios.
- No Bradley-Terry/Plackett-Luce anywhere in it — independently arrived at the same simulation-over-ranking-model conclusion this project reached in-chat before finding it.

**Why this project's own work isn't made redundant by this**: `wca-odds-next` only answers "who's likely to win, and how fast, right now" — it has no concept of cumulative lifetime achievement or "how good was this result given the field actually faced." Its data model (checked directly) has no career/history-accumulation field at all, only distribution-fit parameters for prediction. Career Rating and Performance Rating answer a genuinely different, retrospective question that this tool doesn't touch — that work (all 7 notebooks) stays fully valuable regardless of what this tool does. Only the *standings/prediction* piece of the original Phase 3 scope is affected.

**How to apply, when this phase actually starts**: don't spend time building or backtesting a from-scratch simulation model (Monte Carlo, Bradley-Terry/Plackett-Luce, or ML-learned) — that research question is already answered, publicly, by a working implementation. Instead, decide between: (a) link out to an existing tool like this one from wherever standings/seeding needs to live (the "separate site" idea from [[project_wca_rating]]), (b) fork/adapt the open-source implementation as a starting point if standings need to live under this project's own roof, or (c) reach out to the author about integration. Check the repo's license before assuming reuse rights. If a genuinely new reason to build in-house ever emerges (e.g. a specific integration need this tool can't support), the technical approach above (skew-normal + method-of-moments + half-life + separate DNF probability) is a validated, working starting point, not something to re-derive from first principles.

**Retired from this plan**: the original "implement and backtest 3 candidates (BT/PL, Monte Carlo, ML) with cross-entropy log-loss" plan is no longer the approach — kept here only as history of how this conclusion was reached (BT/PL was demoted first for structurally discarding time data and being unable to produce a time range, then the whole build-it-ourselves premise was dropped once a working equivalent was found already built). The cross-entropy/log-loss backtesting metric described previously remains valid *if* this project ever does end up building or evaluating a model of its own, but is no longer an expected near-term task.
