---
name: feedback-scope-discipline
description: When not to spend analysis effort — out-of-scope notebooks and questions that are true by construction
metadata:
  type: feedback
---

Two related corrections from the same review cycle (2026-07-10/11), both about recognizing when *not* to build or revive an analysis notebook.

**1. Out-of-scope additions get caught and removed, not built out further.** A 10th notebook (`10_swiss_comparison.ipynb`, exploring a chess-style Swiss/round-robin comparison) was added along with a `report.md` §10 and a `steps/todo.md` line — all planning-only, no code run. The user removed it outright: "I will do that as a separate project. It's beyond the scope of this one." All three additions (notebook file, report section, todo line) had to be reverted together, not just the notebook.

**2. Not every open question needs a real-data notebook — some are true by construction.** Revisited retired `09_stability_check.ipynb` using a real example (Juliette Sébastien, 2014SEBA01, DNF-eliminated in the Euro2024 Semi Final). The pull was genuinely informative — it showed Round Score is summed per-round, not per-competition, so her earlier strong rounds weren't wiped out by the later DNF (Competition Rating netted **+1.12**, one of her best ever, despite the elimination) — but the user then pointed out the deeper point: "Multiple negative scores will affect ratings. You don't need analysis to show that." Correct — Career Rating is a plain cumulative sum, so "negative terms lower the total" is arithmetic, not an empirical property of the formula. The *only* reason `09` was ever a legitimate analysis was that the old half-life-weighted aggregate had genuinely non-obvious decay/recovery interactions; a plain running sum has none of that, so there was nothing left to test. Per the user's explicit request, this exploration was **not** written into `report.md`/the notebook — it stays here only, so a future session doesn't repeat the same dead-end pull.

**Why:** the user is moving toward wrapping up this project ([[project_wca_rating]]) and wants effort spent only on genuinely open, data-dependent questions — not on scope creep (new comparison ideas) or on re-deriving things that follow from the formula's definition alone (no data needed to know a sum decreases when you add a negative number).

**How to apply:** before adding a new analysis notebook or reviving a retired one, ask two questions: (a) is this in scope for the project as currently defined in `CLAUDE.md`'s Project Overview, or is it a "separate project" tangent? (b) does the question actually depend on real data / have a non-obvious interaction to discover, or does it follow directly from the formula's definition (e.g. cumulative sum arithmetic)? If either answer disqualifies it, don't build/revive the notebook — at most, note the reasoning in memory (as here) rather than in the project's public docs, unless the user asks for it to be written up.
