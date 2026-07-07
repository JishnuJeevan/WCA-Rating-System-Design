---
name: project_phase3_prediction
description: Future phase (after analysis + website launch) — competition winner/time prediction via ranking models, simulation, and/or ML, to be tested against real data before becoming a website feature
metadata:
  type: project
---

Planned sequencing, decided explicitly by the user: **analysis (7 notebooks) → build and launch the website → THEN do a second analysis round for prediction → add prediction as a website feature.** Not folded into the original 7-notebook analysis phase, and not built before the website — it comes after the core rating system is established and live.

The prediction feature itself: predict competition winners with a win probability, and estimate the average/time range a competitor might achieve. Two candidate approaches to build and backtest against real historical competitions before picking one (train on data before competition X, predict X, compare to what actually happened):

1. **Ranking model** (Bradley-Terry / Plackett-Luce) — analytical, not simulated. Takes a strength parameter per competitor (derived from Performance Rating, see [[project_wca_rating]]) and computes win/placement probability directly via formula (e.g. `P(i beats j) = strength_i / (strength_i + strength_j)` for Bradley-Terry). Gives win probability only — no concept of an actual time/average, so no time range on its own.

2. **Simulation (Monte Carlo)** — fit each competitor a personal performance distribution (e.g. lognormal fit to recent averages, or resample from actual past solves), draw a random time per competitor per simulated round, rank the draws, repeat many times. Win probability = fraction of simulations where a competitor finishes 1st; time/average range falls out directly from the distribution of drawn times. One model produces both outputs.

3. **ML-learned strength/distribution model** — e.g. gradient-boosted trees (or similar) trained on features like recent averages, competition field strength, event, head-to-head history, to predict expected time or win probability directly from data rather than a fixed formula. Not necessarily a standalone fourth pipeline — its output (a learned strength score or predicted distribution) can feed into either the ranking-model formula or the Monte Carlo draw in place of the hand-derived Performance-Rating-based strength/distribution. Added as a third backtested candidate rather than a required piece, since the dataset is comparatively small and the simpler formula-based approaches may already perform well — don't over-invest in it before the backtest justifies it.

**Why:** User's reasoning — better to get the rating system established and live first (real usage, stability) before investing in the more open-ended, exploratory validation work prediction requires. Also, prediction consumes Performance Rating as an input signal, so it depends on those parameters (N, half-life) already being finalized from the main analysis phase.

**How to apply:** Do not start this until the website is built and launched with the core rating system (see [[project_wca_rating]] for analysis status). When starting, implement all three candidates, backtest all against real competition outcomes, and let the data decide which is more accurate rather than assuming one upfront — same evidence-based approach used for DNF handling, N, and half-life in the original analysis phase.

**Backtesting metric — cross-entropy (log-loss), not accuracy:** Score all candidate models with `-log(p_winner)`, where `p_winner` is the probability the model assigned to the competitor who actually won. This penalizes confident-wrong predictions much more harshly than plain accuracy (did-it-pick-the-winner) would, so it's a better fit for comparing probabilistic forecasters. Plain Shannon entropy of a model's own predicted distribution (`-Σ p_i·log(p_i)`) is a separate, related quantity — it measures how close/uncertain a single race looks *without* needing the real outcome (near 0 = clear favorite, high = toss-up), and could double as a "how close is this race" indicator on the website. For the Monte Carlo and ML approaches, predicted win *counts*/*scores* must be normalized into probabilities before either metric applies.
