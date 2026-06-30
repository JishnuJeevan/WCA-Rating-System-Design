---
name: feedback-analysis-notebooks
description: Notebook + report structure for the 7 analysis notebooks
metadata:
  type: feedback
---

Each analysis notebook must end with a short "Findings" markdown cell (2-3 bullets: what was observed, what decision was made). This is the quick summary that lives with the code.

A separate `analysis/report.md` holds one paper-ready prose section per analysis. This is the document the user will reference when writing the paper. Update the relevant section in `report.md` after completing each analysis notebook.

**Why:** User intends to write a paper on this rating system. The report needs to be ready as analyses are completed, not written after the fact. Keeping it separate from the notebook means it's a clean, readable document not cluttered by code and cell outputs.

**How to apply:** Whenever an analysis notebook is completed or updated, always (1) add/update the "Findings" cell at the bottom of the notebook, and (2) add/update the corresponding section in `analysis/report.md` with paper-ready prose covering: observations, whether assumptions held, and the decision or conclusion reached.
