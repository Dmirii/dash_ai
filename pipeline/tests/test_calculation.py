# -*- coding: utf-8 -*-
"""The published calculation must be auditable without changing its method."""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from aidx import config, index as index_mod  # noqa: E402

PUBLIC_INDEX = pathlib.Path(__file__).resolve().parents[2] / "site" / "public" / "data" / "index.json"
LANGS = {"ru", "en", "zh"}


def test_trace_reconciles_to_the_published_number_and_layer_contributions():
    payload = index_mod.build()
    trace = payload["calculation"]
    summary = payload["summary"]

    assert trace["date"] == summary["date"]
    assert trace["value"] == summary["value"]
    assert round(trace["unrounded_value"], trace["rounding_digits"]) == summary["value"]
    assert abs(sum(layer["contribution"] for layer in trace["layers"].values()) - trace["unrounded_value"]) < 1e-10
    assert abs(sum(metric["contribution"] for metric in trace["included_metrics"]) - trace["unrounded_value"]) < 1e-10

    expected = {
        mid
        for pillar in config.PILLARS.values()
        for mid in pillar["metrics"]
        if len(index_mod.store.load(mid)) >= config.MIN_SERIES_POINTS
        and payload["summary"]["components"].get(mid) is not None
    }
    assert {metric["id"] for metric in trace["included_metrics"]} == expected


def test_trace_explains_history_threshold_and_non_composite_series():
    payload = index_mod.build()
    trace = payload["calculation"]
    included_ids = [metric["id"] for metric in trace["included_metrics"]]
    excluded_ids = [metric["id"] for metric in trace["excluded_metrics"]]
    assert len(included_ids + excluded_ids) == len(set(included_ids + excluded_ids))
    assert set(included_ids + excluded_ids) == set(config.METRICS)
    excluded = {metric["id"]: metric for metric in trace["excluded_metrics"]}

    pypi = excluded["adoption.pypi_transformers"]
    assert pypi["reason_code"] == "insufficient_history"
    assert pypi["history_points"] < pypi["required_points"] == config.MIN_SERIES_POINTS
    assert all(set(pypi["reason"]) >= LANGS and pypi["reason"][lang] for lang in LANGS)

    assert excluded["attention.crypto_news"]["reason_code"] == "control_series"
    for mid in ("attention.wikipedia_en", "attention.wikipedia_ru", "attention.wikipedia_zh"):
        item = excluded[mid]
        assert item["reason_code"] == "aggregated_component"
        assert item["related_metric"] == "attention.wikipedia_ai"
        assert all(item["reason"].get(lang) for lang in LANGS)

    assert excluded["innovation.hf_models_cum"]["history_points"] == 0
    assert excluded["innovation.hf_models_cum"]["reason_code"] == "outside_current_composite"
    assert excluded["research.ai_articles_year"]["history_points"] > 0
    assert excluded["research.ai_articles_year"]["reason_code"] == "research_context"
    assert excluded["market.btc_usd"]["reason_code"] == "market_context"


def test_trace_exposes_normalization_bounds_sample_sizes_and_additive_weights():
    payload = index_mod.build()
    trace = payload["calculation"]
    assert trace["normalization"]["low_percentile"] == config.NORMALIZATION["low_percentile"]
    assert trace["normalization"]["high_percentile"] == config.NORMALIZATION["high_percentile"]
    assert trace["normalization"]["period_start"] == config.COMPOSITE_START

    layer_weight_total = 0.0
    for pillar_id, layer in trace["layers"].items():
        configured = payload["variant"]["weights"][pillar_id]
        assert layer["configured_weight"] == configured
        if layer["score"] is None:
            assert layer["effective_weight"] == 0
            continue
        layer_weight_total += layer["effective_weight"]
        assert abs(layer["contribution"] - layer["score"] * layer["effective_weight"]) < 1e-10

        metrics = [metric for metric in trace["included_metrics"] if metric["pillar"] == pillar_id]
        assert metrics
        assert abs(sum(metric["effective_weight_in_layer"] for metric in metrics) - 1.0) < 1e-10
        assert abs(
            sum(metric["normalized_value"] * metric["effective_weight_in_layer"] for metric in metrics)
            - layer["score"]
        ) < 1e-10

        for metric in metrics:
            bounds = metric["normalization_bounds"]
            assert bounds["sample_points"] > 0
            assert bounds["sample_from"] <= bounds["sample_to"]
            assert bounds["low_value"] <= bounds["high_value"]
            raw = metric["current_raw_value"]
            score = max(0.0, min(100.0, 100.0 * (raw - bounds["low_value"]) / (bounds["high_value"] - bounds["low_value"])))
            assert abs(score - metric["normalized_value"]) < 1e-9
            assert round(metric["normalized_value"], 2) == payload["summary"]["components"][metric["id"]]

    assert abs(layer_weight_total - 1.0) < 1e-10


def test_trace_point_counts_and_anchors_match_the_normalisation_sample():
    payload = index_mod.build()
    trace = payload["calculation"]
    metrics = {mid: index_mod.store.load(mid) for mid in config.METRICS}
    months = index_mod.store.month_keys(config.COMPOSITE_START, index_mod._latest_month(metrics))
    period_end = trace["normalization"]["period_end"]

    for metric in trace["included_metrics"]:
        mid = metric["id"]
        aligned = index_mod.align(metrics[mid], months)
        sample = index_mod._normalization_sample(aligned)
        bounds = metric["normalization_bounds"]
        assert metric["history_points"] == len(metrics[mid])
        assert metric["points_in_normalization_window"] == sum(
            config.COMPOSITE_START <= month <= period_end for month in metrics[mid]
        )
        assert bounds["sample_points"] == len(sample)
        assert bounds["sample_from"] == min(sample)
        assert bounds["sample_to"] == max(sample)
        assert metric["current_raw_value"] == aligned[trace["date"]]
        assert metric["current_source_value"] == metrics[mid].get(trace["date"])
        assert metric["carried_forward"] is (trace["date"] not in metrics[mid])


def test_published_index_includes_the_trace_without_changing_its_series():
    published = json.loads(PUBLIC_INDEX.read_text(encoding="utf-8"))
    computed = index_mod.build()

    assert "calculation" in published
    assert published["calculation"]["date"] == published["summary"]["date"]
    assert published["calculation"]["value"] == published["summary"]["value"]
    assert published["calculation"] == computed["calculation"]
    # The trace is additive metadata. The historical values and the published
    # headline must remain exactly those produced by the existing calculation.
    assert published["series"] == computed["series"]
    assert published["summary"] == computed["summary"]


def test_localized_static_mirrors_match_the_published_trace():
    published = json.loads(PUBLIC_INDEX.read_text(encoding="utf-8"))
    trace = published["calculation"]
    root = PUBLIC_INDEX.parents[1]
    expected_headings = {
        "ru": "## Опубликованный расчёт",
        "en": "## Published calculation",
        "zh": "## 已发布的计算过程",
    }
    for lang, heading in expected_headings.items():
        body = (root / lang / "index.txt").read_text(encoding="utf-8")
        assert heading in body
        assert trace["date"] in body
        assert f"{trace['value']:.2f}" in body
        for metric in trace["included_metrics"] + trace["excluded_metrics"]:
            assert metric["id"] in body, (lang, metric["id"])
        for metric in trace["excluded_metrics"]:
            reason = metric["reason"].get(lang)
            assert reason and reason in body, (lang, metric["id"])

    methodology = (root / "methodology.md").read_text(encoding="utf-8")
    assert trace["date"] in methodology
    assert f"{trace['value']:.2f}" in methodology
    assert "Якоря рассчитываются" in methodology
    assert "anchors are computed over" not in methodology
    for metric in trace["included_metrics"] + trace["excluded_metrics"]:
        assert metric["id"] in methodology
