# -*- coding: utf-8 -*-
"""The rules that decide which month is the headline.

These are the only rules that can make the published number wrong while every
job stays green, so they are tested directly instead of being trusted because
the pipeline "looks fine". No network, no data files: synthetic rows only.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from aidx.index import coverage, pick_headline, suspicious  # noqa: E402

METRICS = ["a", "b", "c"]


def month(date: str, values: dict[str, float | None]) -> dict:
    """One assembled row; a missing value means the source did not report."""
    return {"date": date, "value": 50.0, "components": {m: values.get(m) for m in METRICS}}


def stable_history(n: int = 30, start_year: int = 2020) -> list[dict]:
    """A quiet history around 100 — the reference distribution for the MAD test.

    Deliberately not constant: a perfectly flat series has MAD = 0, and the
    outlier rule cannot fire on it (see the dedicated test below). Real series
    move, so the fixture moves too.
    """
    rows = []
    for i in range(n):
        year, m = divmod(i, 12)
        jitter = 100.0 + (i * 7 % 23)  # deterministic, no RNG in the fixture
        rows.append(month(f"{start_year + year}-{m + 1:02d}-01", {k: jitter for k in METRICS}))
    return rows


# --- coverage -------------------------------------------------------------


def test_coverage_counts_only_reported_values():
    assert coverage(month("2026-01-01", {"a": 1.0, "b": None, "c": 2.0})) == 2


def test_coverage_of_an_empty_row_is_zero():
    assert coverage(month("2026-01-01", {})) == 0


# --- suspicious -----------------------------------------------------------


def test_disabled_series_do_not_raise_keyerror():
    """A row built by an older payload may lack a metric entirely."""
    build = {k: 100.0 for k in METRICS}
    build["c"] = None  # pragma: no cover - shape guard
    row = {"date": "2026-01-01", "value": 50.0, "components": dict(build)}
    assert suspicious(row, stable_history()) == []


def test_a_thin_month_is_flagged():
    """A source that answered with a few days reads far below its own history."""
    history = stable_history()
    thin = month("2022-07-01", {k: 10.0 for k in METRICS})
    assert suspicious(thin, history + [thin]) == METRICS


def test_a_normal_month_is_not_flagged():
    history = stable_history()
    row = month("2022-07-01", {k: 95.0 for k in METRICS})
    assert suspicious(row, history + [row]) == []


def test_a_record_is_never_flagged():
    """Adoption sets a record almost every month; growth is not an artefact."""
    history = stable_history()
    row = month("2022-07-01", {k: 400.0 for k in METRICS})
    assert suspicious(row, history + [row]) == []


def test_short_history_is_never_flagged():
    """Under 12 points there is no distribution to be an outlier of."""
    history = stable_history(8)
    row = month("2020-09-01", {k: 1.0 for k in METRICS})
    assert suspicious(row, history + [row]) == []


# --- pick_headline --------------------------------------------------------


def test_complete_newest_month_takes_the_headline():
    series = stable_history() + [month("2022-07-01", {k: 110.0 for k in METRICS})]
    headline, provisional = pick_headline(series)
    assert headline["date"] == "2022-07-01"
    assert provisional is None


def test_a_month_with_a_missing_component_does_not_take_the_headline():
    thin = month("2022-07-01", {"a": 110.0, "b": None, "c": 110.0})
    series = stable_history() + [thin]
    headline, provisional = pick_headline(series)
    assert headline["date"] == "2022-06-01"
    assert provisional is thin


def test_a_thin_value_does_not_take_the_headline_but_is_still_published():
    """The 2026-11 case: GDELT answered with a few days, the month reads 3x low."""
    thin = month("2022-07-01", {k: 10.0 for k in METRICS})
    series = stable_history() + [thin]
    headline, provisional = pick_headline(series)
    assert headline["date"] == "2022-06-01"
    assert provisional is thin


def test_the_month_unsticks_once_the_source_backfills():
    """This is the promise made on the page: it takes over once sources catch up.

    A thin month is provisional, not banished. When the same month arrives with
    a plausible value it becomes the headline — otherwise the site would freeze
    on an old month forever, and no test would ever notice.
    """
    thin = month("2022-07-01", {k: 10.0 for k in METRICS})
    history = stable_history()
    stale_headline, _ = pick_headline(history + [thin])
    assert stale_headline["date"] == "2022-06-01"

    backfilled = month("2022-07-01", {k: 3000.0 for k in METRICS})
    fresh_headline, provisional = pick_headline(history + [backfilled])
    assert fresh_headline["date"] == "2022-07-01"
    assert provisional is None


def test_two_thin_months_in_a_row_do_not_sneak_into_the_headline():
    """The bug this test exists for.

    The rule looks for a single cliff — one month far below its history. Two
    such months in a row look like a "level", so a naive implementation would
    publish the second one as if the collapse were real. A collection gap that
    spans a month boundary must not become a headline number.
    """
    thin = [month("2022-07-01", {k: 10.0 for k in METRICS}),
            month("2022-08-01", {k: 10.0 for k in METRICS})]
    series = stable_history() + thin
    headline, provisional = pick_headline(series)
    assert headline["date"] == "2022-06-01"
    assert provisional["date"] == "2022-08-01"
    assert suspicious(series[-1], series) == METRICS


def test_a_real_fall_is_withheld_then_published_after_it_repeats():
    """A drop is data, not an artefact — but one low point cannot be told apart
    from a thin collection, so it is withheld while it is the only one. Once the
    drop has repeated, waiting longer would hide a real fall, so it is published.
    """
    history = stable_history(36)
    fall = month("2023-01-01", {k: 40.0 for k in METRICS})
    headline, provisional = pick_headline(history + [fall])
    assert headline["date"] == "2022-12-01"
    assert provisional is fall

    fall2 = month("2023-02-01", {k: 40.0 for k in METRICS})
    headline2, provisional2 = pick_headline(history + [fall, fall2])
    assert headline2["date"] == "2022-12-01"
    assert provisional2["date"] == "2023-02-01"

    # Third low month confirms the level. The headline then moves to the *first*
    # month of the fall, so the number does not lag two months behind the data.
    fall3 = month("2023-03-01", {k: 40.0 for k in METRICS})
    headline3, provisional3 = pick_headline(history + [fall, fall2, fall3])
    assert headline3["date"] == "2023-01-01"
    assert provisional3["date"] == "2023-03-01"


def test_a_stale_headline_is_detectable():
    """If the headline falls far behind, that must be visible, not implied.

    The dashboard computes the age of `meta.generated_at`; this test pins the
    weaker guarantee that a long gap is at least representable in the payload.
    """
    thin = [month(f"2022-{m:02d}-01", {k: 10.0 for k in METRICS}) for m in (7, 8)]
    headline, provisional = pick_headline(stable_history() + thin)
    assert provisional is not None
    assert provisional["date"] > headline["date"]
    gap = int(provisional["date"][:4]) * 12 + int(provisional["date"][5:7])
    gap -= int(headline["date"][:4]) * 12 + int(headline["date"][5:7])
    assert gap >= 1


def test_a_flat_series_cannot_be_an_outlier_of_itself():
    """MAD = 0 means there is no distribution to be far below.

    Documented rather than "fixed": for a series that never moves, a low month
    is not distinguishable from a collection gap by this rule, so it is kept.
    The average age of a source (checked separately) is what catches a source
    that stops delivering altogether.
    """
    flat = [month(f"2020-{i + 1:02d}-01", {k: 100.0 for k in METRICS}) for i in range(12)]
    thin = month("2021-01-01", {k: 1.0 for k in METRICS})
    assert suspicious(thin, flat + [thin]) == []


# --- stalest source -------------------------------------------------------


def test_stalest_source_is_measured_against_today_not_the_headline():
    """The trap: when a source dies, the headline falls back to an older month.

    Comparing the source to the headline would then report zero lag exactly when
    the source has stopped — the check would be blind in the only case it exists
    for. It must be measured against the current month.
    """
    from aidx import index as idx_module

    months = [f"{y}-{m:02d}-01" for y in (2024, 2025, 2026) for m in range(1, 13)]
    alive = {m: 1.0 for m in months}
    # 24 months of history, then silence: it still qualifies for the index, so
    # nothing excludes it — it just never delivers again.
    dead = {m: 1.0 for m in months if m < "2026-01-01"}
    assert len(dead) >= 24
    metrics = {"attention.ai_news": alive, "attention.wikipedia_ai": dead}

    result = idx_module._stalest_source(metrics)
    assert result is not None
    assert result["metric"] == "attention.wikipedia_ai"
    # 2025-12 to 2026-12: a year of silence, and the check sees it even though
    # the headline month would have said "zero lag".
    assert result["lag_months"] >= 12

def test_stalest_source_ignores_series_below_the_history_threshold():
    """An excluded series must not make the whole index look dead."""
    from aidx import index as idx_module

    long_enough = {f"2024-{m:02d}-01": 1.0 for m in range(1, 13)} | {
        f"2025-{m:02d}-01": 1.0 for m in range(1, 13)
    }
    too_short = {"2026-01-01": 1.0}
    metrics = {"attention.ai_news": long_enough, "attention.wikipedia_ai": too_short}
    result = idx_module._stalest_source(metrics)
    assert result is not None
    assert result["metric"] == "attention.ai_news"


# --- provisional deadline -------------------------------------------------


def test_a_month_one_month_back_is_not_overdue():
    """November on 10 December is late, not broken: sources are still catching up."""
    from aidx import index as idx_module

    assert idx_module._months_between("2026-11-01", "2026-12-01") == 1
    assert idx_module._months_between("2026-12-01", "2026-12-01") == 0


def test_two_months_of_silence_counts_as_overdue():
    """The invariant behind `provisional_overdue >= 2`.

    A month that ended two whole months ago has had its chance: if it is still
    provisional, the sources are not catching up and the page must say so rather
    than repeating "it takes over once they catch up" forever.
    """
    from aidx import index as idx_module

    assert idx_module._months_between("2026-10-01", "2026-12-01") == 2
    assert idx_module._months_between("2026-09-01", "2026-12-01") >= 2


def test_overdue_is_none_when_there_is_no_provisional_month():
    """Nothing provisional means nothing to warn about."""
    from aidx import index as idx_module

    payload = idx_module.build(None)
    summary = payload["summary"]
    if summary.get("provisional") is None:
        assert summary.get("provisional_overdue") is None
    else:
        assert isinstance(summary.get("provisional_overdue"), bool)
