# WCA Performance Rating System

A performance-based rating system for WCA (World Cube Association) speedcubing competitions, built on historical WCA competition data.

## What It Measures

This system measures **competition performance** — how well a competitor did relative to the field in each competition — not estimated skill. Ratings are per-event and should not be compared across events.

Two ratings are computed per competitor per event:

- **Career Rating** — cumulative sum of all competition ratings; rewards longevity
- **Performance Rating** — normalized weighted average of the last N competitions with time-decay; rewards recent form

## Project Structure

```
data/           # WCA public export (not committed — too large)
docs/           # System requirements and design documents
analysis/       # Data analysis scripts and notebooks (done before the website)
  pipeline.py   # Core formula logic, imported by all notebooks
  01–07 *.ipynb # One notebook per analysis
  report.md     # Paper-ready write-up of findings from each analysis
```

## Status

Currently in the **data analysis phase**. Seven analyses must be completed before the website is built — see `CLAUDE.md` for details.

## Data

Uses the WCA public export (v2.0.2, June 29 2026). The raw data files are not included in this repository due to size (~1GB total).
