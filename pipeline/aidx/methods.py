# -*- coding: utf-8 -*-
"""Ensemble of methodologies.

One weighting scheme is a claim, not a fact. Instead of hiding that, the index
is published as a family of defensible variants plus the spread between them:
if the story survives every reasonable weighting, the story is real; if it only
works at one specific weight, the dashboard says so.

Adding a variant must never change the default: `balanced` stays the headline
number, everything else is a sensitivity check.
"""
from __future__ import annotations

VARIANTS: list[dict] = [
    {
        "id": "balanced",
        "label": {"ru": "Базовая", "en": "Balanced", "zh": "均衡"},
        "weights": {"attention": 0.30, "adoption": 0.40, "innovation": 0.30},
        "rationale": {
            "ru": "Внедрение весит больше внимания: скачивания SDK ближе к реальному использованию, чем новостной шум.",
            "en": "Adoption outweighs attention: SDK downloads are closer to real use than news volume.",
            "zh": "普及度高于关注度：SDK 下载比新闻热度更接近真实使用。",
        },
    },
    {
        "id": "adoption_led",
        "label": {"ru": "Внедрением", "en": "Adoption-led", "zh": "普及主导"},
        "weights": {"attention": 0.20, "adoption": 0.55, "innovation": 0.25},
        "rationale": {
            "ru": "Радикально: индекс меряет только то, чем люди реально пользуются, внимание почти отброшено.",
            "en": "Radical: the index measures what people actually use; attention is nearly discarded.",
            "zh": "激进版：只衡量真实使用，几乎忽略关注度。",
        },
    },
    {
        "id": "attention_led",
        "label": {"ru": "Вниманием", "en": "Attention-led", "zh": "关注主导"},
        "weights": {"attention": 0.50, "adoption": 0.30, "innovation": 0.20},
        "rationale": {
            "ru": "Хайп-версия: показывает, насколько быстро растёт общественный интерес, даже если продукт отстаёт.",
            "en": "Hype version: how fast public interest grows even when the product lags.",
            "zh": "热度版：公众兴趣的增长速度，即便产品滞后。",
        },
    },
    {
        "id": "innovation_led",
        "label": {"ru": "Инновациями", "en": "Innovation-led", "zh": "创新主导"},
        "weights": {"attention": 0.20, "adoption": 0.30, "innovation": 0.50},
        "rationale": {
            "ru": "Взгляд исследователя: важнее, что создаётся, а не что скачивается или обсуждается.",
            "en": "Researcher view: what gets built matters more than what gets downloaded or discussed.",
            "zh": "研究者视角：创造比下载或讨论更重要。",
        },
    },
    {
        "id": "equal",
        "label": {"ru": "Равные веса", "en": "Equal weights", "zh": "等权"},
        "weights": {},  # filled at runtime: 1/3 each
        "rationale": {
            "ru": "Нулевая гипотеза: у нас нет оснований предпочесть один слой другому — поровну.",
            "en": "The null hypothesis: no reason to prefer one layer over another — so equal split.",
            "zh": "零假设：没有理由偏好某一层——那就等权。",
        },
    },
]


def resolved_weights(variant: dict, pillar_ids: list[str]) -> dict[str, float]:
    """Return the variant's weights, filling in the equal-weight case."""
    weights = dict(variant.get("weights") or {})
    if not weights:
        share = 1.0 / len(pillar_ids)
        return {pid: share for pid in pillar_ids}
    return {pid: float(weights.get(pid, 0.0)) for pid in pillar_ids}


def by_id(variant_id: str | None) -> dict:
    for variant in VARIANTS:
        if variant["id"] == variant_id:
            return variant
    return VARIANTS[0]


def ensemble_summary(per_variant: dict[str, dict], partial: bool = False) -> dict:
    """Spread of the latest value across variants, per pillar and overall."""
    latest_values = {
        variant_id: (payload.get("summary") or {}).get("value")
        for variant_id, payload in per_variant.items()
    }
    clean = {k: v for k, v in latest_values.items() if isinstance(v, (int, float))}
    if not clean:
        return {"available": False}
    ordered = sorted(clean.values())
    spread = ordered[-1] - ordered[0]
    return {
        "available": True,
        "values": {k: round(v, 2) for k, v in clean.items()},
        "min": round(ordered[0], 2),
        "max": round(ordered[-1], 2),
        "median": round(ordered[len(ordered) // 2], 2),
        "spread": round(spread, 2),
        "spread_relative": round(100 * spread / (sum(ordered) / len(ordered)), 1),
        # A spread of zero while a pillar is still empty means the variants are
        # not being tested at all — that is "not enough data", not "robust".
        "verdict": (
            "insufficient"
            if partial or spread < 1e-9
            else "robust"
            if spread < 10
            else "sensitive"
            if spread < 25
            else "weight_dependent"
        ),
    }
