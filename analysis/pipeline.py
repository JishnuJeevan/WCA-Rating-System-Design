# Core formula logic for the WCA Performance Rating System.
# Imported by all analysis notebooks — no analysis code lives here.
#
# Formulas per CLAUDE.md (current, shipped design):
#   Base Score          = 1 / average  (fall back to `best` when average == 0)
#   Round Score          = base_score + sum(base scores beaten) - sum(base scores ahead)
#   Competition Rating   = sum of round scores within a competition
#   Career Rating        = cumulative sum of Competition Ratings, chronological
#   Performance Rating   = Competition Rating, shown per-event -- NO aggregation.
#                          There is no separate function for this: it is just
#                          the `competition_rating` column from
#                          compute_competition_ratings() below, displayed as a
#                          per-event history/chart. Not used for ranking.
#
# History (kept, not deleted, so this isn't re-derived from scratch later --
# see CLAUDE.md's Performance Rating section and analysis/report.md's §7
# addendum for the full reasoning): Performance Rating went through two
# aggregated designs before landing on "no aggregation at all" above.
#   1. A hard N-window (5/10/20) of the most recent Competition Ratings
#      (`04_n_parameter.ipynb`). Produced a "cliff-edge" artifact -- a strong
#      result kept full weight right up until it aged past the window, then
#      vanished in one step.
#   2. A half-life-weighted, normalized average over a competitor's FULL
#      career history, no window (`05_half_life.ipynb`, `07_performance_
#      recency.ipynb` -- this was briefly the "shipped" design). Fixed the
#      cliff-edge, but not the deeper problem: ANY aggregated average, in any
#      shape, rewards competing *less* once a competitor has one standout
#      result, since there's nothing left to dilute it against. Verified on
#      real data: competitors with as few as 1-7 total competitions out-ranked
#      the reigning 3x3x3 World Champion (117 competitions) under this design.
# Both `performance_rating(n=...)` and `performance_score(...)` below are kept,
# UNCHANGED and fully functional, purely for historical reproducibility of
# notebooks 01-07, which call them intentionally to document what was tried.
# Neither is called by anything downstream of notebook 07 -- do not use either
# one for new work. If you're tempted to reach for a window or a half-life to
# fix a "current form" problem, read the reasoning above first; it's already
# been tried twice with real data.
#
# Only `results.tsv` (average/best/pos) and `competitions.tsv` (dates) are
# needed — `result_attempts.tsv` is not used, since Base Score is computed
# from the already-aggregated average/best columns.

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DNF = -1
DNS = -2
NO_RESULT = 0

# Events where a DNF is often a deliberate high-risk attempt rather than a
# mistake (elite BLD competitors DNF often). For these, default to "exclude"
# mode so DNF is neutral rather than punished. All other events default to
# "zero" mode, since DNF there is rare and usually does reflect a bad attempt.
# This default is a working hypothesis — validate it in
# analysis/01_dnf_handling.ipynb before relying on it.
BLD_EVENTS = {"333bf", "444bf", "555bf", "333mbf"}


def default_dnf_mode(event_id: str) -> str:
    return "exclude" if event_id in BLD_EVENTS else "zero"

RESULTS_COLUMNS = [
    "id",
    "pos",
    "best",
    "average",
    "competition_id",
    "round_type_id",
    "event_id",
    "person_id",
    "format_id",
]

COMPETITIONS_COLUMNS = ["id", "year", "month", "day"]


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_results_for_event(data_dir: Path | str, event_id: str, chunksize: int = 500_000) -> pd.DataFrame:
    """Load only the rows for a single event from the (large) results TSV.

    Reads in chunks and filters by event_id per chunk to keep peak memory low —
    results.tsv is ~600MB but any single event is a small slice of it.
    """
    data_dir = Path(data_dir)
    path = data_dir / "WCA_export_results.tsv"

    chunks = []
    for chunk in pd.read_csv(
        path,
        sep="\t",
        usecols=RESULTS_COLUMNS,
        dtype={
            "id": "int64",
            "pos": "int32",
            "best": "int64",
            "average": "int64",
            "competition_id": "string",
            "round_type_id": "string",
            "event_id": "string",
            "person_id": "string",
            "format_id": "string",
        },
        chunksize=chunksize,
    ):
        chunks.append(chunk[chunk["event_id"] == event_id])

    return pd.concat(chunks, ignore_index=True)


def load_results_for_events(
    data_dir: Path | str, event_ids: list[str], chunksize: int = 500_000
) -> dict[str, pd.DataFrame]:
    """Like load_results_for_event, but for many events in a single pass over results.tsv.

    Reading the ~600MB file once and splitting by event_id in memory is much
    cheaper than calling load_results_for_event once per event (one full file
    scan per call) when an analysis needs many/all events at once.
    """
    data_dir = Path(data_dir)
    path = data_dir / "WCA_export_results.tsv"
    wanted = set(event_ids)

    buckets: dict[str, list[pd.DataFrame]] = {e: [] for e in event_ids}
    for chunk in pd.read_csv(
        path,
        sep="\t",
        usecols=RESULTS_COLUMNS,
        dtype={
            "id": "int64",
            "pos": "int32",
            "best": "int64",
            "average": "int64",
            "competition_id": "string",
            "round_type_id": "string",
            "event_id": "string",
            "person_id": "string",
            "format_id": "string",
        },
        chunksize=chunksize,
    ):
        for event_id, sub in chunk[chunk["event_id"].isin(wanted)].groupby("event_id", sort=False):
            buckets[event_id].append(sub)

    return {
        e: pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=RESULTS_COLUMNS)
        for e, frames in buckets.items()
    }


def load_events_with_dates(data_dir: Path | str, event_ids: list[str]) -> dict[str, pd.DataFrame]:
    """Convenience: load_results_for_events, joined to competition dates and sorted
    chronologically, per event -- the multi-event counterpart to load_event_with_dates."""
    results_by_event = load_results_for_events(data_dir, event_ids)
    comp_dates = load_competition_dates(data_dir)
    out = {}
    for event_id, results in results_by_event.items():
        merged = results.merge(comp_dates, on="competition_id", how="left")
        out[event_id] = merged.sort_values(["date", "competition_id", "round_type_id"]).reset_index(drop=True)
    return out


def load_competition_dates(data_dir: Path | str) -> pd.DataFrame:
    """Load competition_id -> date, for chronological sorting and half-life weighting."""
    data_dir = Path(data_dir)
    path = data_dir / "WCA_export_competitions.tsv"

    comps = pd.read_csv(
        path,
        sep="\t",
        usecols=COMPETITIONS_COLUMNS,
        dtype={"id": "string", "year": "int32", "month": "int32", "day": "int32"},
    )
    comps["date"] = pd.to_datetime(
        dict(year=comps["year"], month=comps["month"], day=comps["day"])
    )
    return comps[["id", "date"]].rename(columns={"id": "competition_id"})


def load_event_with_dates(data_dir: Path | str, event_id: str) -> pd.DataFrame:
    """Convenience: results for one event, joined to competition dates, sorted chronologically."""
    results = load_results_for_event(data_dir, event_id)
    comp_dates = load_competition_dates(data_dir)
    merged = results.merge(comp_dates, on="competition_id", how="left")
    return merged.sort_values(["date", "competition_id", "round_type_id"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Base Score
# ---------------------------------------------------------------------------


def effective_value(best: int, average: int, event_id: str) -> int:
    """The value used to compute Base Score.

    BLD events (BLD_EVENTS) always use `best`, regardless of format. WCA
    ranks BLD rounds by best single even under Mo3/Ao5-style formats — the
    `average`/mean field is a secondary stat, not what determines `pos`.
    Historically most BLD rounds ran under Bo3 (sort_by=single) and *did*
    populate `average` with a mean-of-3 despite it being unranked, so the
    old "average == 0 -> best" fallback silently misclassified competitors
    with a valid, ranked best single (but a failed mean) as full DNFs —
    confirmed against real data for 55.8% of all 3BLD results ever recorded.

    All other events: average, falling back to best when average == 0
    (Bo1/Bo2/Bo3 formats, head-to-head finals where average is genuinely
    never recorded).
    """
    if event_id in BLD_EVENTS:
        return best
    return best if average == NO_RESULT else average


def base_score(value: int) -> float:
    """1 / value for a completed result; 0 for DNF/DNS/no-result.

    DNF handling (whether a DNF competitor's base score of 0 also affects
    round-score computation for others) is decided by `dnf_mode` in
    compute_round_scores, not here — this just answers "what is this single
    result worth on its own".
    """
    if value is None or value <= 0:
        return 0.0
    return 1.0 / value


# ---------------------------------------------------------------------------
# Round Score
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RoundResult:
    person_id: str
    pos: int
    value: int  # effective_value: average, or best when average == 0
    base_score: float
    in_pool: bool  # counted as "beaten"/"ahead" for other competitors
    round_score: float


def compute_round_scores(round_df: pd.DataFrame, dnf_mode: str = "auto") -> list[RoundResult]:
    """Compute Round Scores for every competitor in a single round.

    round_df: rows from `results` sharing one (competition_id, event_id,
    round_type_id) — i.e. exactly one round.

    dnf_mode:
      "auto" (default) — resolve per event via default_dnf_mode: "exclude"
        for BLD_EVENTS, "zero" for everything else. This is a working
        hypothesis, to be validated in 01_dnf_handling.ipynb.
      "exclude" (CLAUDE.md approach 2) — DNF competitors are excluded from
        the scoring pool entirely; their Round Score is 0.
      "zero" (CLAUDE.md approach 1) — DNF competitors get Base Score 0 but
        stay in the pool, i.e. every finisher counts them as "beaten".

    DNS (-2) is always excluded from the pool regardless of dnf_mode — a
    competitor who didn't start has no performance to score.

    Ranking (who counts as "beaten" vs "ahead") uses the WCA `pos` column
    directly rather than re-deriving order from average/best. `pos` already
    implements the official WCA tiebreak (better `best` single wins ties),
    matching the "ties broken by best single" rule in CLAUDE.md.
    """
    if dnf_mode == "auto":
        dnf_mode = default_dnf_mode(round_df["event_id"].iloc[0])
    if dnf_mode not in ("exclude", "zero"):
        raise ValueError(f"unknown dnf_mode: {dnf_mode!r}")

    rows = []
    for r in round_df.itertuples(index=False):
        value = effective_value(r.best, r.average, r.event_id)
        rows.append((r.person_id, r.pos, value))

    # Sort by official WCA position (ties already resolved by best single).
    rows.sort(key=lambda t: t[1])

    pool = []  # (person_id, pos, value, base_score)
    excluded = []  # (person_id, pos, value)
    for person_id, pos, value in rows:
        is_dns = value == DNS
        is_dnf = value == DNF
        if is_dns or (is_dnf and dnf_mode == "exclude"):
            excluded.append((person_id, pos, value))
            continue
        bs = base_score(value)
        pool.append((person_id, pos, value, bs))

    total = sum(bs for *_, bs in pool)
    results = []
    running_ahead = 0.0
    for person_id, pos, value, bs in pool:
        sum_ahead = running_ahead
        sum_beaten = total - running_ahead - bs
        round_score = bs + sum_beaten - sum_ahead
        results.append(RoundResult(person_id, pos, value, bs, True, round_score))
        running_ahead += bs

    for person_id, pos, value in excluded:
        results.append(RoundResult(person_id, pos, value, 0.0, False, 0.0))

    return results


def compute_all_round_scores(event_df: pd.DataFrame, dnf_mode: str = "auto") -> pd.DataFrame:
    """Apply compute_round_scores to every round in an event's results.

    dnf_mode: see compute_round_scores. "auto" (default) resolves per-event,
    so this also works correctly if event_df spans multiple events.

    Returns event_df with extra columns: value, base_score, in_pool, round_score.
    """
    out_frames = []
    group_cols = ["competition_id", "round_type_id"]
    for _, round_df in event_df.groupby(group_cols, sort=False):
        round_results = compute_round_scores(round_df, dnf_mode=dnf_mode)
        rr_df = pd.DataFrame(round_results)
        merged = round_df.merge(
            rr_df[["person_id", "value", "base_score", "in_pool", "round_score"]],
            on="person_id",
            how="left",
        )
        out_frames.append(merged)
    return pd.concat(out_frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Competition Rating
# ---------------------------------------------------------------------------


def compute_competition_ratings(scored_event_df: pd.DataFrame) -> pd.DataFrame:
    """Sum round scores per (person_id, competition_id).

    Requires the `date` column (from load_event_with_dates) to carry
    competition date through for downstream career/performance calcs.

    The `competition_rating` column this returns IS the shipped Performance
    Rating (see CLAUDE.md's Performance Rating section) -- shown per-event,
    no aggregation on top of it. No separate performance-rating function is
    needed for new work; this is the whole computation.
    """
    agg = (
        scored_event_df.groupby(["person_id", "competition_id", "date"], as_index=False)[
            "round_score"
        ]
        .sum()
        .rename(columns={"round_score": "competition_rating"})
    )
    return agg.sort_values(["person_id", "date"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Career Rating
# ---------------------------------------------------------------------------


def compute_career_ratings(competition_ratings_df: pd.DataFrame) -> pd.DataFrame:
    """Cumulative sum of Competition Ratings per person, in chronological order."""
    df = competition_ratings_df.sort_values(["person_id", "date"]).copy()
    df["career_rating"] = df.groupby("person_id")["competition_rating"].cumsum()
    return df


# ---------------------------------------------------------------------------
# Performance Rating
# ---------------------------------------------------------------------------


def performance_rating(
    competition_ratings: list[float],
    dates: list[_dt.date],
    as_of: _dt.date,
    n: int = 10,
    half_life_days: int = 730,
) -> float | None:
    """RETIRED -- do not use for new work. Kept only for historical
    reproducibility of notebooks 01-07. Performance Rating is no longer an
    aggregated value at all; see the module docstring at the top of this file
    and CLAUDE.md's Performance Rating section.

    Half-life-weighted, normalized average of the last N Competition Ratings
    at or before `as_of`.

    n defaults to 10 here for backwards compatibility with notebooks 01-06,
    which already call this with n=10 -- see analysis/04_n_parameter.ipynb /
    report.md §4 for that original finding (N=10 beat N=5 under a hard-window
    approach; still valid documentation, no longer the shipped mechanism).

    This is the retired hard-window design. `performance_score()` below was a
    second, also-retired attempt (full career history, no N cutoff) -- kept
    side by side so notebook 07 could compute both and compare them directly.

    half_life_days defaults to 730 (fixed, not user-selectable) -- see
    analysis/05_half_life.ipynb / report.md §5. 365 vs 730 barely affects
    frequently-competing competitors, but 730 is the more conservative choice
    for competitors with sparse or gapped histories: it anchors their frozen
    rating closer to their established pre-gap level instead of letting one
    comeback result swing it as fast as 365 would, and it aligns with the WCA
    World Championship's 2-year cycle.

    Returns None if the person has no qualifying competitions before `as_of`.
    """
    pairs = sorted(
        ((d, cr) for d, cr in zip(dates, competition_ratings) if d <= as_of),
        key=lambda t: t[0],
    )
    window = pairs[-n:]
    if not window:
        return None

    weights = []
    for d, _cr in window:
        days_since = (as_of - d).days
        weights.append(0.5 ** (days_since / half_life_days))

    total_weight = sum(weights)
    return sum(w * cr for w, (_d, cr) in zip(weights, window)) / total_weight


def performance_score(
    competition_ratings: list[float],
    dates: list[_dt.date],
    as_of: _dt.date,
    half_life_days: int = 730,
) -> float | None:
    """RETIRED -- do not use for new work. Kept only for historical
    reproducibility of notebook 07. Briefly the shipped Performance Score
    formula; superseded the same day it was confirmed, once found to have the
    same "competing less looks better" flaw as the N-window it replaced. See
    the module docstring at the top of this file and CLAUDE.md's Performance
    Rating section for the full reasoning.

    Half-life-weighted, normalized average over a competitor's FULL career
    history at or before `as_of` -- no fixed N-window.

    Identical math to performance_rating() except every qualifying
    competition is included in the weighted average, not just the last N.

    half_life_days defaults to 730 -- see analysis/05_half_life.ipynb /
    report.md §5. That decision was made back when the formula still had an
    N=10 window paired with it; notebook 07 re-checks it now that half-life
    is the sole recency mechanism.

    Returns None if the person has no qualifying competitions before `as_of`.
    """
    pairs = sorted(
        ((d, cr) for d, cr in zip(dates, competition_ratings) if d <= as_of),
        key=lambda t: t[0],
    )
    if not pairs:
        return None

    weights = [0.5 ** ((as_of - d).days / half_life_days) for d, _cr in pairs]
    total_weight = sum(weights)
    return sum(w * cr for w, (_d, cr) in zip(weights, pairs)) / total_weight


def performance_score_timeseries(
    competition_ratings_df_for_person: pd.DataFrame,
    half_life_days: int = 730,
) -> pd.DataFrame:
    """RETIRED -- see performance_score()'s docstring above.

    Performance Score (full career, no N-window) evaluated as-of each of
    the person's own competition dates -- the performance_score() counterpart
    to performance_rating_timeseries() below.

    competition_ratings_df_for_person: rows for a single person_id, with
    `date` and `competition_rating` columns, any order.
    """
    df = competition_ratings_df_for_person.sort_values("date").reset_index(drop=True)
    dates = df["date"].dt.date.tolist()
    ratings = df["competition_rating"].tolist()

    out = []
    for i, as_of in enumerate(dates):
        ps = performance_score(ratings[: i + 1], dates[: i + 1], as_of, half_life_days=half_life_days)
        out.append(ps)

    df["performance_score"] = out
    df["provisional"] = [is_provisional(i + 1) for i in range(len(df))]
    return df


def is_provisional(num_competitions: int) -> bool:
    """Fewer than 5 competitions -> provisional, regardless of the N setting."""
    return num_competitions < 5


def performance_rating_timeseries(
    competition_ratings_df_for_person: pd.DataFrame,
    n: int = 10,
    half_life_days: int = 730,
) -> pd.DataFrame:
    """RETIRED -- see performance_rating()'s docstring above. Note the name
    collision: this function's output is NOT what CLAUDE.md now calls
    "Performance Rating" (that's just the plain `competition_rating` column,
    no aggregation) -- this is the old hard-window aggregate, kept for
    notebooks 01-06's reproducibility only.

    Evaluated as-of each of the person's own competition dates (i.e. "what
    was their hard-window rating right after each competition").

    n defaults to 10 -- see analysis/04_n_parameter.ipynb / report.md §4.
    half_life_days defaults to 730 -- see analysis/05_half_life.ipynb / report.md §5.

    competition_ratings_df_for_person: rows for a single person_id, with
    `date` and `competition_rating` columns, any order.
    """
    df = competition_ratings_df_for_person.sort_values("date").reset_index(drop=True)
    dates = df["date"].dt.date.tolist()
    ratings = df["competition_rating"].tolist()

    out = []
    for i, as_of in enumerate(dates):
        pr = performance_rating(ratings[: i + 1], dates[: i + 1], as_of, n=n, half_life_days=half_life_days)
        out.append(pr)

    df["performance_rating"] = out
    df["provisional"] = [is_provisional(i + 1) for i in range(len(df))]
    return df
