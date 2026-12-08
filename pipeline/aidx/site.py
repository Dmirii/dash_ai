# -*- coding: utf-8 -*-
"""Assemble the public JSON payload that the static dashboard consumes.

Outputs (committed to the repo, served by GitHub Pages):
  site/public/data/meta.json        freshness, sources, methodology
  site/public/data/index.json       composite index + components
  site/public/data/market.json      market overlay series
  site/public/data/correlations.json
  site/public/data/events.json      trilingual event timeline + event study
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

from . import config, index as index_mod, methods, store

OUT_DIR = pathlib.Path(__file__).resolve().parents[2] / "site" / "public" / "data"
EVENTS_FILE = pathlib.Path(__file__).resolve().parents[1] / "data" / "events.json"


def _write(name: str, payload: object) -> pathlib.Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return path


def _series_payload(ids: list[str]) -> dict:
    out = {}
    for mid in ids:
        meta = config.METRICS[mid]
        values = store.load(mid)
        out[mid] = {
            "label": meta["label"],
            "unit": meta["unit"],
            "format": meta["format"],
            "granularity": meta.get("granularity", "month"),
            "manual": bool(meta.get("manual")),
            "source": meta["source"],
            "source_url": meta["source_url"],
            "points": [[d, v] for d, v in sorted(values.items())],
        }
    return out


def build(generated_at: dt.datetime | None = None) -> dict[str, pathlib.Path]:
    generated = (generated_at or dt.datetime.now(dt.timezone.utc)).replace(microsecond=0)
    built = index_mod.build()
    market_ids = [m for m, meta in config.METRICS.items() if meta["pillar"] == "market"]
    component_ids = [m for m, meta in config.METRICS.items() if meta["pillar"] != "market"]

    events_raw = json.loads(EVENTS_FILE.read_text(encoding="utf-8")) if EVENTS_FILE.exists() else []
    events = index_mod.event_study(built, events_raw)

    freshness = {}
    for mid in config.METRICS:
        values = store.load(mid)
        freshness[mid] = {
            "last": max(values) if values else None,
            "points": len(values),
        }

    # ---- ensemble of methodologies -------------------------------------
    per_variant: dict[str, dict] = {}
    for variant in methods.VARIANTS:
        payload = built if variant["id"] == "balanced" else index_mod.build(variant["id"])
        per_variant[variant["id"]] = payload
    ensemble = methods.ensemble_summary(per_variant, partial=bool((built.get("summary") or {}).get("partial")))

    method_payload = {
        "default": "balanced",
        "variants": [
            {
                "id": variant["id"],
                "label": variant["label"],
                "rationale": variant["rationale"],
                "weights": methods.resolved_weights(variant, list(config.PILLARS)),
                "latest_value": (per_variant[variant["id"]].get("summary") or {}).get("value"),
                "series": [
                    [row["date"], row["value"]]
                    for row in per_variant[variant["id"]]["series"]
                    if row["value"] is not None
                ],
            }
            for variant in methods.VARIANTS
        ],
        "ensemble": ensemble,
        "note": (
            "The same data under five defensible weightings. A conclusion that only "
            "holds for one variant is not a conclusion."
        ),
    }

    meta = {
        "generated_at": generated.isoformat(),
        "methodology_version": config.METHODOLOGY_VERSION,
        "composite_start": config.COMPOSITE_START,
        "history_start": config.HISTORY_START,
        "primary_language": "ru",
        "languages": ["ru", "en", "zh"],
        "metrics": {
            mid: {
                "pillar": meta_["pillar"],
                "label": meta_["label"],
                "unit": meta_["unit"],
                "format": meta_["format"],
                "granularity": meta_.get("granularity", "month"),
                "manual": bool(meta_.get("manual")),
                "source": meta_["source"],
                "source_url": meta_["source_url"],
                "freshness": freshness[mid],
            }
            for mid, meta_ in config.METRICS.items()
        },
        "normalization": config.NORMALIZATION,
        "ensemble": ensemble,
    }

    paths = {
        "meta": _write("meta.json", meta),
        "index": _write("index.json", built),
        "methods": _write("methods.json", method_payload),
        "market": _write("market.json", _series_payload(market_ids)),
        "components": _write("components.json", _series_payload(component_ids)),
        "regional": _write("regional.json", index_mod.regional()),
        "correlations": _write("correlations.json", index_mod.correlations(built)),
        "matrix": _write("matrix.json", index_mod.matrix()),
        "forecast": _write("forecast.json", index_mod.forecast(built)),
        "events": _write("events.json", {"events": events}),
    }
    return paths


if __name__ == "__main__":
    for name, path in build().items():
        print(f"{name:14s} -> {path.relative_to(path.parents[3])}")
