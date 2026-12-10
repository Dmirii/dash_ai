# -*- coding: utf-8 -*-
"""The CSV and the citation are what other people quote. If they drift from the
page, the index is wrong in public without any job going red."""
from __future__ import annotations

import csv
import io
import json
import pathlib
import re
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


def test_readme_matches_the_csv_and_the_published_number():
    """The README is the human half of the download, so it may not drift.

    OWID ships a human-readable README beside the machine files; the failure
    mode that guidance prevents is a folder of data nobody can attribute. So
    the README has to name the same month and value as the CSV and the
    citation, and the same method version as meta.json.
    """
    index, meta = payloads()
    exports.write_readme(index, meta)
    readme = (PUBLIC / "README.md").read_text(encoding="utf-8")
    cite = json.loads((PUBLIC / "cite.json").read_text(encoding="utf-8"))

    # Same number as the page and the citation.
    assert f"{cite['value']:.1f}" in readme
    assert f"methodology version **{cite['methodology_version']}**" in readme
    # Same month as the citation. The README is English, so ISO — a Russian
    # month name in an English document reads like a translation slip.
    assert cite["date"][:7] in readme
    # Columns documented must be the columns shipped.
    header = (PUBLIC / "aidx.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
    for column in ("date", "aidx"):
        assert column in header
    assert "`aidx`" in readme and "`date`" in readme
    # And the licence a reader needs in order to reuse it at all.
    assert "CC BY 4.0" in readme


def test_readme_lists_only_sources_that_returned_data():
    """A source with zero points is a claim, not an input.

    Hugging Face is the live case: its metric is in meta.json with
    `points: 0`, because the collector was removed. Listing it in the credits
    would say the index is built from a source it no longer reads.
    """
    index, meta = payloads()
    exports.write_readme(index, meta)
    readme = (PUBLIC / "README.md").read_text(encoding="utf-8")
    silent = {
        m.get("source")
        for m in meta["metrics"].values()
        if m.get("source") and (m.get("freshness") or {}).get("points", 0) == 0
    }
    living = {
        m.get("source")
        for m in meta["metrics"].values()
        if m.get("source") and (m.get("freshness") or {}).get("points", 0) > 0
    }
    for name in living:
        assert name in readme, name
    for name in silent:
        assert name not in readme, f"{name} has no data but is credited"


def test_credits_name_sources_that_actually_feed_the_index():
    """A credit line may only list sources present in meta.json.

    Written after the first draft of Fig. 1 credited "Google Trends" and
    "arXiv" — neither has ever been an input to this index. The number in the
    sentence was computed, so it looked verified; the list beside it was
    invented. This test pins the list to the registry.
    """
    _, meta = payloads()
    i18n = pathlib.Path(__file__).resolve().parents[2] / "site" / "src" / "i18n.ts"
    text = i18n.read_text(encoding="utf-8")
    known = " ".join(
        f"{m.get('source','')} {m.get('source_url','')}" for m in meta["metrics"].values()
    ).lower()
    # Sources that were plausible enough to be invented once.
    for invented in ("google trends", "arxiv", "linkedin", "github"):
        assert invented not in known, f"{invented} unexpectedly became a real source; update the test"
        assert not re.search(
            rf'fig\.src[^"]*"\s*:\s*"[^"]*{invented}', text, re.IGNORECASE
        ), f"credit line still mentions {invented}"
    # And the sources it does name must exist above.
    for source in ("GDELT", "Wikimedia", "npm", "PyPI", "OpenAlex", "Binance"):
        assert source.lower() in known, source
        assert source in text, source
