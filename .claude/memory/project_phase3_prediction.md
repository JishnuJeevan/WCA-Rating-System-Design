---
name: project_phase3_prediction
description: Future phase (after analysis + website launch) — competition winner/time prediction via ranking models and/or simulation, to be tested against real data before becoming a website feature
metadata:
  type: project
---

Planned sequencing, decided explicitly by the user: **analysis (7 notebooks) → build and launch the website → THEN do a second analysis round for prediction → add prediction as a website feature.** Not folded into the original 7-notebook analysis phase, and not built before the website — it comes after the core rating system is established and live.

The prediction feature itself: predict competition winners with a win probability, and estimate the average/time range a competitor might achieve. Two candidate approaches to build and backtest against real historical competitions before picking one (train on data before competition X, predict X, compare to what actually happened):

1. **Ranking model** (Bradley-Terry / Plackett-Luce) — analytical, not simulated. Takes a strength parameter per competitor (derived from Performance Rating, see [[project_wca_rating]]) and computes win/placement probability directly via formula (e.g. `P(i beats j) = strength_i / (strength_i + strength_j)` for Bradley-Terry). Gives win probability only — no concept of an actual time/average, so no time range on its own.

2. **Simulation (Monte Carlo)** — fit each competitor a personal performance distribution (e.g. lognormal fit to recent averages, or resample from actual past solves), draw a random time per competitor per simulated round, rank the draws, repeat many times. Win probability = fraction of simulations where a competitor finishes 1st; time/average range falls out directly from the distribution of drawn times. One model produces both outputs.

**Why:** User's reasoning — better to get the rating system established and live first (real usage, stability) before investing in the more open-ended, exploratory validation work prediction requires. Also, prediction consumes Performance Rating as an input signal, so it depends on those parameters (N, half-life) already being finalized from the main analysis phase.

**How to apply:** Do not start this until the website is built and launched with the core rating system (see [[project_wca_rating]] for analysis status). When starting, implement both approaches, backtest both against real competition outcomes, and let the data decide which is more accurate rather than assuming one upfront — same evidence-based approach used for DNF handling, N, and half-life in the original analysis phase.
