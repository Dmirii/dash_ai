# -*- coding: utf-8 -*-
"""The CSV and the citation are what other people quote. If they drift from the
page, the index is wrong in public without any job going red."""
from __future__ import annotations

import csv
import io
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from aidx import exports  # noqa: E402

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "site" / "public" / "data"


def payloads() -> tuple[dict, dict]:
    index = json.loads((PUBLIC / "index.json").read_text(encoding="utf-8"))
    meta = json.loads((PUBLIC / "meta.json").read_text(encoding="utf-8"))
    return index, meta


def test_csv_matches_the_published_json_row_for_row():
    index, _ = payloads()
    exports.write_csv(index)
    rows = list(csv.DictReader(io.StringIO((PUBLIC / "aidx.csv").read_text(encoding="utf-8"))))
    assert len(rows) == len(index["series"])
    by_date = {row["date"]: row for row in rows}
    for point in index["series"]:
        assert abs(float(by_date[point["date"][:10]]["aidx"]) - point["value"]) < 0.005


def test_csv_keeps_the_index_additive():
    """0.4*attention + 0.6*adoption must reproduce the value within rounding."""
    index, _ = payloads()
    exports.write_csv(index)
    rows = list(csv.DictReader(io.StringIO((PUBLIC / "aidx.csv").read_text(encoding="utf-8"))))
    for row in rows:
        rebuilt = 0.4 * float(row["layer.attention"]) + 0.6 * float(row["layer.adoption"])
        assert abs(rebuilt - float(row["aidx"])) <= 0.01, row["date"]


def test_csv_leaves_excluded_metrics_empty_not_zero():
    """Zero is a measurement; an excluded series is the absence of one."""
    index, _ = payloads()
    exports.write_csv(index)
    rows = list(csv.DictReader(io.StringIO((PUBLIC / "aidx.csv").read_text(encoding="utf-8"))))
    assert "metric.adoption.pypi_transformers" in rows[0]
    assert all(row["metric.adoption.pypi_transformers"] == "" for row in rows)


def test_citation_quotes_the_same_number_with_one_decimal():
    """The page shows 89.0; a quote that says 89 is a different number."""
    index, meta = payloads()
    exports.write_cite(index, meta)
    cite = json.loads((PUBLIC / "cite.json").read_text(encoding="utf-8"))
    expected = f"{index['summary']['value']:.1f}"
    assert cite["value"] == index["summary"]["value"]
    assert cite["date"] == index["summary"]["date"]
    for lang in ("ru", "en", "zh"):
        assert expected in cite["text"][lang], lang


def test_citation_names_the_method_version_and_the_licence():
    index, meta = payloads()
    exports.write_cite(index, meta)
    cite = json.loads((PUBLIC / "cite.json").read_text(encoding="utf-8"))
    for lang in ("ru", "en", "zh"):
        assert cite["methodology_version"] in cite["text"][lang]
    assert cite["license"] == "CC BY 4.0"
    assert cite["csv_url"].endswith("/data/aidx.csv")


def test_russian_citation_uses_words_not_iso_dates():
    """'октябрь 2026' reads as prose; '2026-10-01' does not belong in a quote."""
    assert exports._ru_month("2026-10-01") == "октябрь 2026"
    assert exports._ru_month("2026-01-01") == "январь 2026"
    # An unparseable date must not raise inside a build.
    assert exports._ru_month("") == ""
