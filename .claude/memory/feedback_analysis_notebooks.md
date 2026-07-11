---
name: feedback-analysis-notebooks
description: Notebook + report + todo structure for the 7 analysis notebooks
metadata:
  type: feedback
---

Each analysis notebook must end with a short "Findings" markdown cell (2-3 bullets: what was observed, what decision was made). This is the quick summary that lives with the code.

A separate `analysis/report.md` holds one paper-ready prose section per analysis. This is the document the user will reference when writing the paper. Update the relevant section in `report.md` after completing each analysis notebook.

There is also a **`steps/todo.md`** checklist tracking the whole project (Phase 1 analysis notebooks + open parameters + Phase 2 website). It is easy to forget since it lives outside `analysis/` — check it off explicitly, don't rely on memory/report.md alone to signal progress.

**Why:** User intends to write a paper on this rating system. The report needs to be ready as analyses are completed, not written after the fact. Keeping it separate from the notebook means it's a clean, readable document not cluttered by code and cell outputs. `steps/todo.md` is the user's own at-a-glance progress tracker across sessions — after finishing notebook 03, the user had to point out it was never checked off, even though the notebook, report.md, and memory were all already updated.

**How to apply:** Whenever an analysis notebook is completed or updated, always do all three: (1) add/update the "Findings" cell at the bottom of the notebook, (2) add/update the corresponding section in `analysis/report.md` with paper-ready prose covering observations, whether assumptions held, and the decision reached, and (3) check off the corresponding `- [ ]` line(s) in `steps/todo.md` (notebook item, and any "open decisions" line it resolves), with a one-line summary of the decision inline — matching the style already used there for notebooks 01/02/03.

**Exception, established at notebook 08 (2026-07-11):** not every remaining item needs a full executed-against-real-data analysis. If a question has no parameters to calibrate and no data-dependent behavior to backtest — it's a pure decision, or (per [[feedback_scope_discipline]]) follows from the formula's definition alone — document it directly as a markdown note in the notebook (decision + reasoning, optionally a small illustrative snippet built on another notebook's already-published numbers) instead of reloading/reprocessing real data. Still do all three outputs (notebook note, `report.md` section, `steps/todo.md` checkbox) — the exception is about skipping the real-data pipeline run, not about skipping the paper trail.
