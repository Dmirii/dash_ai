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

    # The downloaded README must carry the same current arithmetic as index.json.
    trace = index["calculation"]
    assert f"{trace['value']:.2f}" in readme
    assert f"{trace['unrounded_value']:.8f}" in readme
    for metric in trace["included_metrics"] + trace["excluded_metrics"]:
        assert metric["id"] in readme
    for metric in trace["excluded_metrics"]:
        assert metric["reason"]["en"] in readme


def test_readme_credits_only_sources_in_the_current_composite():
    """The CSV README credits its inputs, not every contextual series nearby."""
    index, _ = payloads()
    exports.write_readme(index, {})
    readme = (PUBLIC / "README.md").read_text(encoding="utf-8")
    included_sources = {
        metric["source"]
        for metric in index["calculation"]["included_metrics"]
        if metric.get("source")
    }
    for name in included_sources:
        assert name in readme, name
    for metric in index["calculation"]["excluded_metrics"]:
        source = metric.get("source")
        if source and source not in included_sources:
            assert f"- {source}" not in readme, f"{source} does not contribute to the published CSV"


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


def test_position_sentence_never_calls_a_silver_medal_a_record():
    """The sentence that replaced the percentile must survive every case.

    The page shipped "at or near its own record" while one month stood higher,
    because the sentence was built from a percentile that saturates on a rising
    series. These cases pin the replacements.
    """
    from aidx import publish

    def sentence(**kw):
        base = {"percentile": 98.8, "months_total": 82}
        base.update(kw)
        return publish._position_sentence(base, "en")

    assert "record" in sentence(months_above=0).lower()
    assert "not the high" in sentence(months_above=1)
    # Prose, not a numeral: "exactly one of 82" reads as a sentence.
    assert "one of 82" in sentence(months_above=1)
    assert "5 of 82" in sentence(months_above=5)
    # No case may claim the record while months_above > 0.
    for above in (1, 2, 7):
        assert "the record" not in sentence(months_above=above).lower()
    # Russian and Chinese exist and carry the count too.
    assert "рекорд" in publish._position_sentence({"months_above": 1, "months_total": 82}, "ru").lower()
    assert "82" in publish._position_sentence({"months_above": 1, "months_total": 82}, "zh")


def test_the_published_index_carries_the_count_behind_its_position():
    """A crawler reading llms.txt must get the same qualifier as a reader."""
    index, _ = payloads()
    s = index["summary"]
    assert isinstance(s.get("months_above"), int)
    assert isinstance(s.get("months_total"), int)
    assert 0 <= s["months_above"] < s["months_total"]
    page = pathlib.Path(__file__).resolve().parents[2] / "site" / "public" / "en" / "index.txt"
    body = page.read_text(encoding="utf-8")
    asserted = (
        "record" in body.lower()
        if s["months_above"] == 0
        else "months are higher" in body or "Second-best" in body
    )
    assert asserted, "the Markdown mirror still states a bare percentile"


def test_usage_layer_is_not_presented_as_a_share_of_adoption():
    """A layer at 100.00 must not read as "AI is fully adopted".

    The card showed The 100 for a layer whose only inputs are downloads of three
    packages. The word and the number together promised something the data does
    not contain, so the layer is named for what it measures and the scale is
    stated where the number appears.
    """
    i18n = pathlib.Path(__file__).resolve().parents[2] / "site" / "src" / "i18n.ts"
    text = i18n.read_text(encoding="utf-8")
    for phrase in ('"pillar.adoption": "Внедрение"', '"pillar.adoption": "Adoption"', '"pillar.adoption": "普及度"'):
        assert phrase not in text, f"the layer is still called adoption: {phrase}"
    # And the scale note exists in every language.
    assert text.count('"kpi.pillar.scale"') == 3
    assert "верхний p95-якорь" in text
    assert "upper p95 normalisation anchor" in text
    assert "p95 归一化上界" in text


def test_published_concentration_of_the_index_is_measured_not_asserted():
    """One registry may not quietly own the number.

    Two npm packages correlate at 0.63, so weighting them as independent
    signals handed one ecosystem 40% of the index. The build now publishes the
    share, grouped by ecosystem, and flags it when it passes the limit.
    """
    index, _ = payloads()
    c = index["summary"].get("concentration")
    assert c, "index.json does not publish concentration"
    assert set(c) >= {"top", "share", "limit", "over_limit"}
    assert c["top"] == "npm"
    assert 0.2 <= c["share"] <= c["limit"] <= 0.6
    assert c["over_limit"] is False


def test_no_methodology_history_in_reader_facing_text():
    """The page describes the current index, not how the method changed.

    A reader arriving today does not need to know which layer was removed in
    which release: "we removed innovation" is changelog, and it reads as an
    excuse. It is kept in docs/, not on the page.
    """
    i18n = pathlib.Path(__file__).resolve().parents[2] / "site" / "src" / "i18n.ts"
    text = i18n.read_text(encoding="utf-8")
    banned = [
        "Третий слой, инновации, убран",
        "A third layer, innovation, is gone",
        "已移除：它从未有过历史",
        "был объявлен и никогда не работал",
    ]
    for phrase in banned:
        assert phrase not in text, phrase
