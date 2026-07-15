---
name: project-openskill-spinoff
description: Separate sibling project spun off 2026-07-15 — an OpenSkill/Plackett-Luce rank-only rating, explicitly not part of this project's scope
metadata:
  type: project
---

On 2026-07-15, after reading an outside discussion doc on Plackett-Luce/Elo/Glicko/
TrueSkill (`docs/speedcubing-rating-system-overview.md`), the user decided to build a
**separate, standalone project** — `OpenSkill-SpeedCubing-Ratings` — rather than
folding this into `WCA-Rating-System-Design`. It was scaffolded as a subfolder here
temporarily and the user intends to move it out to its own location/repo.

**Why:** the user wants a public, continuously-updating "who's best right now" rating
using an OpenSkill (Plackett-Luce-based) model fit on **finishing rank only, not raw
solve times** — reasoning being that a much-faster competitor will win essentially
every shared round anyway, so rank transitively encodes speed, and a rank-based
system avoids this project's cross-event unit-conversion problem entirely. TrueSkill
itself was ruled out (Microsoft patent); OpenSkill (MIT-licensed, closed-form,
Plackett-Luce-based) was chosen instead, confirmed to scale to WCA's large round
sizes (hundreds of competitors) via the same closed-form approach used for
100-player battle-royale esports ranking.

**Relation to this project's own scope decision**: this is *exactly* the kind of
public leaderboard/ranking feature [[project_wca_rating]]'s "THE BIG DECISION"
(2026-07-10) found this project structurally couldn't build fairly via accumulation,
and which [[project_phase3_prediction]] deferred to a future simulation-based
integration rather than a formula. The user is now pursuing the rank-only/Elo-family
shape of that same question as its own separate project instead — a path this
project's own analysis explicitly considered and declined (see `report.md` §7's
addendum on why chess-style relative-comparison rating throws away cubing's
objective time data). Reused all of this project's prior reasoning (field-access
bias, per-event ratings, population-prior cold start from the 2026-07-12 chess-Elo
brainstorm) directly rather than re-deriving it.

**How to apply:** if the user references "the OpenSkill project" or asks to compare
approaches, it's this spinoff, not a phase of this project. Full design decisions and
build order for it live in that project's own `CLAUDE.md` (self-contained, since it's
being moved out of this repo and won't have access to this repo's memory going
forward) — not duplicated here beyond this summary. Do not treat the spinoff as
reopening this project's own "no leaderboard" scope decision; that decision stands
unchanged for this project specifically.
