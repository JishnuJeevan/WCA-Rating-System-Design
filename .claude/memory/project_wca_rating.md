---
name: project-wca-rating
description: Full design state of the WCA Performance Rating System — formulas, open decisions, and what data analysis needs to be done before building the website
metadata:
  type: project
---

This is a greenfield implementation project to build a WCA Performance Rating System with a public website.

**Why:** Measure competition performance (not Elo-style skill) — "how well did this competitor perform relative to everyone else in this competition?"

**Current status:** Design phase complete. Data analysis scripts must be written and run before the website is built. No code exists yet.

**How to apply:** All formulas and decisions are in CLAUDE.md. When resuming, go straight to writing the data analysis Python scripts.

## Formula summary

- **Base Score** = 1 / Average (centiseconds). DNF handling is an open question (see below).
- **Round Score** = Base Score + Sum(Base Scores beaten) - Sum(Base Scores ahead)
- **Competition Rating** = Sum of Round Scores in that competition
- **Career Rating** = Cumulative sum of all Competition Ratings (never decreases)
- **Performance Rating** = normalized half-life weighted average of last N competitions
  - weight = 0.5 ^ (days_since / half_life_days)
  - Weights normalized so it's a weighted average (not sum) → fair across competition frequencies
  - N is configurable: 5, 10, or 20 (user picks on website)
  - half_life_days: 365 or 730 — to be determined by analysis
  - < 5 competitions → show "provisional" tag but still include in rankings

## Open decisions (resolve via data analysis)

1. **DNF handling**: Two options — (a) DNF = Base Score 0, producing large negative Round Scores in strong fields; (b) exclude DNF from scoring pool, Round Score = 0. Option (b) is better for BLD events. Test both.
2. **N value**: 5, 10, or 20? Test whether rankings are stable across values.
3. **half_life_days**: 365 (sensitive to recent form) vs 730 (aligns with World Championship 2-year cycle). Test both.
4. **Rating distribution**: Are values human-readable? Do we need a display offset?

## Key confirmed design decisions

- Competition size naturally affects rating (intentional — winning Worlds > winning local)
- No cross-event normalization (each event has its own scale)
- No record bonuses (WR/CR/NR)
- No inactivity penalty
- Career Rating = longevity/consistency signal; Performance Rating = recent form signal
- Performance Rating is what determines rankings for Nationals/Continentals/Worlds

## Next session

Start with the data analysis scripts (Python + pandas). See CLAUDE.md "Data Analysis" section for the 7 specific analyses to run in order.
