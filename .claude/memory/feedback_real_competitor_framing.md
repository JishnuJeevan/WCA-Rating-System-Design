---
name: feedback_real_competitor_framing
description: When a real named competitor's stats fit an unflattering pattern (e.g. "farming" weak fields), check for a structural/contextual explanation before labeling them that way in analysis writeups
metadata:
  type: feedback
---

When an analysis notebook picks a real, named WCA competitor to illustrate a system property, and their data pattern could be read as a deliberate or unflattering strategy (e.g. "grinding weak competitions to inflate rating"), do not label them with that framing without first checking whether a structural/contextual factor explains the pattern instead — e.g. their home region simply has a smaller competitive scene, not that they're gaming anything.

**Why:** In notebook 03 (rating farming check), Caio Hideaki Sato (Brazil, world rank #39) was initially labeled a "farmer" because 16 of his 134 competitions had small fields (≤30). The user corrected this: Brazil/South America's competitive scene is structurally smaller than Asia's or the US's — even the region's own continental championship (`SAC2026`) had only 413 competitors in 3x3x3, vs. 1000+ at a typical US/Chinese national. Sato wasn't choosing to farm weak fields; those were simply the competitions available to him. The underlying system-property finding (no unrealistic Career Rating inflation from a small-field-dominated history) still held — only the framing of the real person needed to change, not the analysis or its conclusion.

**How to apply:** Before writing up a real competitor's profile in an analysis notebook or `report.md`, especially when the finding could read as a value judgment on that person's competing strategy, do a quick sanity check on *why* their data looks that way (home country/region, era, event scarcity, etc.) and reflect that in the wording. Keep the underlying quantitative finding intact — only reframe how the specific real person is described. See [[project_wca_rating]] §"Rating farming check decision" for the corrected wording, and [[feedback_prefer_real_data]] for the related principle of using real people/competitions in these analyses.
