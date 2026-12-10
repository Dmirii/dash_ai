# -*- coding: utf-8 -*-
"""The adoption forecast decides what the site says about the future.

An index that quietly extrapolates is worse than one that refuses: a reader
cannot see the fit, the sample or the caveat. These tests pin the refusals.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from aidx import adoption_model as m  # noqa: E402

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "site" / "public" / "data"


def test_every_anchor_names_its_population_question_and_source():
    """A figure without all three is not quotable, and this page quotes it."""
    for entry in m.ANCHORS:
        assert entry["population"].strip()
        assert entry["question"].strip()
        assert entry["source"].strip()
        assert entry["url"].startswith("http")
        assert len(entry["points"]) >= 2


def test_a_series_whose_definition_moved_is_never_fitted():
    """McKinsey's 2017–2025 line changed definition three times.

    It is the most-quoted figure in the field and it is not one series. Falling
    outside the fit is the correct treatment, not an omission.
    """
    built = m.build(2026)
    large = next(s for s in built["spheres"] if s["sphere"] == "business_large")
    assert large["forecast"] is False
    assert "everywhere" not in large
    assert "definition" in large["reason"]


def test_a_series_with_two_points_is_not_given_a_date():
    """Two points fit a line exactly, which is the problem: no residuals, no
    interval, and a date that looks as solid as one from four points."""
    built = m.build(2026)
    health = next(s for s in built["spheres"] if s["sphere"] == "health")
    assert "everywhere" not in health
    assert "needs 3 points" in health["reason"]


def test_the_forecast_never_claims_that_all_of_life_is_covered():
    """'Everywhere' is a stated threshold on a named population."""
    built = m.build(2026)
    assert built["methodology"]["everywhere_threshold"] == 90.0
    claims = " ".join(built["methodology"]["not_claimed"]).lower()
    assert "90% of a surveyed population" in claims
    assert "structural non-users" in claims


def test_no_pooled_date_is_published():
    """The first version returned the median of per-sphere dates: with 2025 and
    2039 in the same set it printed 2026, a number describing nothing."""
    built = m.build(2026)
    pooled = built["pooled"]
    assert pooled is not None
    assert "year" not in pooled
    assert pooled["no_single_date"] is True
    assert pooled["latest"] - pooled["earliest"] > 10


def test_the_fit_is_not_silently_worse_than_it_looks():
    """Residuals are published so a reader can see the curve missing its points."""
    built = m.build(2026)
    for sphere in built["spheres"]:
        if sphere.get("everywhere"):
            assert sphere["fit"]["max_residual_pp"] is not None
            assert sphere["fit"]["points_used"] >= 3
            # A logistic on four yearly points that misses by more than 10pp is
            # not describing the series, it is dressing it.
            assert sphere["fit"]["max_residual_pp"] < 10


def test_intervals_are_wider_for_the_extrapolated_sphere():
    """Business is forecast 14 years past its last measurement; education is
    already past the threshold. Their uncertainty must not look alike."""
    built = m.build(2026)
    by = {s["sphere"]: s for s in built["spheres"]}
    biz = by["business"]["everywhere"]["ci90"]
    edu = by["education"]["everywhere"]["ci90"]
    assert biz[1] - biz[0] > 10
    assert edu[1] - edu[0] < 2


def test_published_payload_matches_the_module():
    path = PUBLIC / "adoption.json"
    assert path.exists(), "adoption.json is not published"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert set(payload) >= {"methodology", "spheres", "pooled", "as_of_year"}
    spheres = {s["sphere"] for s in payload["spheres"]}
    assert spheres == {a["sphere"] for a in m.ANCHORS}
    for sphere in payload["spheres"]:
        # Every published sphere carries its provenance, dated or not.
        assert sphere["source"] and sphere["population"] and sphere["question"]
