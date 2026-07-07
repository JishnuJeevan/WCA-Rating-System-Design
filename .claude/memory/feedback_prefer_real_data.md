---
name: feedback_prefer_real_data
description: In analysis notebooks, prefer real competitors/competitions over synthetic/constructed data whenever a real match can be found
metadata:
  type: feedback
---

When a CLAUDE.md analysis scenario names a hypothetical (e.g. "a US invite-only competition with 20 sub-5-second solvers"), search the real WCA export for an actual competition/competitor that plausibly matches before building a synthetic stand-in. Don't default to constructing synthetic data just because no exact literal match turns up on the first pass.

**Why:** In notebook 02's bonus test (competition strength check), the first pass built a synthetic 20-person round from real personal-best averages because no single real competition matched "20 sub-5s solvers" literally. The user rejected this — they had a real pair in mind (`CubingUSA All Stars 2025`, an actual invite-only 32-person elite field, vs `CubingUSA Nationals 2023`, ~1000 people) and pointed to the exact WCA competition URLs. Redone with real data, the same competitor (Max Park) won both, which made for a cleaner, more convincing natural experiment than the synthetic field — and the user's real pair was better evidence than what was constructed. See [[project_wca_rating]] §"Competition strength check decision" for the resulting numbers.

**How to apply:** Before reaching for a synthetic/constructed field in any of the remaining notebooks (03–07), spend a search pass looking for a real competitor or competition that satisfies the scenario — e.g. via WCA rank tables, field-size groupings, or competition name patterns — and prefer that over inventing data, even if it takes more digging. If the user names specific real competitions or competitors, use those directly rather than a constructed proxy, even if some construction work is already in progress.
