# -*- coding: utf-8 -*-
"""Run collectors and persist series. `python -m aidx.collect` refreshes all."""
from __future__ import annotations

import datetime as dt
import sys

from . import config, sources, store

TODAY = dt.date.today().isoformat()

# metric_id -> (collector, aggregation note, sampled flag)
SPEC: dict[str, tuple] = {
    "attention.wikipedia_ai": (sources.wikipedia_ai_views, "monthly sum", False),
    "attention.ai_news": (
        lambda: sources.gdelt_timeline(sources.GDELT_QUERIES["attention.ai_news"], 2017),
        "monthly mean of daily volume",
        True,
    ),
    "attention.crypto_news": (
        lambda: sources.gdelt_timeline(
            sources.GDELT_QUERIES["attention.crypto_news"], 2017
        ),
        "monthly mean of daily volume",
        True,
    ),
    "adoption.npm_openai": (lambda: sources.npm_downloads("openai"), "monthly sum", False),
    "adoption.npm_langchain": (
        lambda: sources.npm_downloads("langchain"),
        "monthly sum",
        False,
    ),
    "adoption.pypi_transformers": (
        lambda: sources.pypi_downloads("transformers"),
        "monthly sum",
        False,
    ),
    "innovation.hf_models_cum": (sources.hf_new_models_per_day, "mean new models/day", True),
    "research.ai_articles_year": (sources.openalex_ai_works, "yearly count", False),
    "market.btc_usd": (sources.btc_usd_monthly, "month-end close", False),
    "market.usd_rub": (sources.usd_rub_monthly, "monthly average", False),
    "market.ai_chips": (
        lambda: sources.basket_index(["NVDA", "AMD", "TSM", "AVGO", "MU", "ASML"]),
        "equal-weight basket, 100 = start",
        False,
    ),
    "market.dram_contract": (lambda: sources.manual_series("market.dram_contract"), "curated monthly", True),
    "market.memory_basket": (
        lambda: sources.basket_index(["MU", "005930.KS", "000660.KS", "285A.T"]),
        "equal-weight basket, 100 = start",
        False,
    ),
}


def run(only: list[str] | None = None) -> dict[str, int]:
    """Collect everything (or a subset) and merge into the committed CSVs."""
    report: dict[str, int] = {}
    for metric_id, (fn, note, sampled) in SPEC.items():
        if only and metric_id not in only and metric_id.split(".")[0] not in only:
            continue
        print(f"[collect] {metric_id} ({note}{', sampled' if sampled else ''})", flush=True)
        try:
            fresh = fn()
        except Exception as exc:  # noqa: BLE001 - one broken source is survivable
            print(f"  !! {metric_id}: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue
        if not fresh:
            print(f"  .. no data for {metric_id}", file=sys.stderr)
            continue
        merged = store.merge(metric_id, fresh)
        # The running month is a partial sum (a few days of downloads look like a
        # collapse), and several sources date their last point to the current
        # month. Keep every series to completed months only — including points
        # stored earlier, so a partial month cannot linger after the fact.
        this_month = TODAY[:7]
        running = [k for k in merged if k[:7] >= this_month]
        for key in running:
            merged.pop(key)
        if running:
            print(f"  .. dropped the running month {this_month} (partial)", file=sys.stderr)
        if not merged:
            print(f"  .. nothing left for {metric_id} after dropping partial months", file=sys.stderr)
            continue

        # A dropped point is worse than a stale one: a walk that quietly loses
        # its first months breaks the correlation scan, a wrong one only skews it.
        existing = store.load(metric_id)
        lost = sorted(set(existing) - set(merged))
        if lost and len(existing) >= 24:
            print(
                f"  !! {metric_id}: refresh would drop {len(lost)} stored month(s) "
                f"({lost[0][:7]} .. {lost[-1][:7]}), keeping the stored series",
                file=sys.stderr,
            )
            continue
        if len(existing) >= 24 and len(merged) < 0.9 * len(existing):
            print(
                f"  !! {metric_id}: refresh would drop {len(existing) - len(merged)} "
                f"of {len(existing)} months, keeping the stored series",
                file=sys.stderr,
            )
            continue
        store.save(metric_id, merged)
        report[metric_id] = len(fresh)
        print(f"  +{len(fresh)} points, {len(merged)} total", flush=True)
    return report


if __name__ == "__main__":
    subset = sys.argv[1:] or None
    result = run(subset)
    print(f"\nupdated {len(result)} series on {TODAY}")
