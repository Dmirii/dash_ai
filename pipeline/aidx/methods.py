# -*- coding: utf-8 -*-
"""Sensitivity variants for the composite's layer weights.

One weighting scheme is a choice, not a fact. The index is published with a
family of alternative weightings and the spread between them. These are
sensitivity checks for the composite; they are not the separate time-series
forecast.

Adding a variant must never change the default: `balanced` stays the headline
number, everything else is a sensitivity check.
"""
from __future__ import annotations

# Three weightings, not five. Two of the old five needed the `innovation` pillar
# to mean anything, and that pillar has no data; keeping them produced variants
# that were numerically identical to each other and a spread that measured
# nothing. A sensitivity check is only worth its code when the variants differ.
VARIANTS: list[dict] = [
    {
        "id": "balanced",
        "label": {"ru": "Базовая", "en": "Balanced", "zh": "均衡"},
        "weights": {"attention": 0.4, "adoption": 0.6},
        "rationale": {
            "ru": "Базовая комбинация: 0.4 внимание и 0.6 прокси активности разработчиков по скачиваниям пакетов; это выбор методики, а не доля пользователей ИИ.",
            "en": "Default weighting: 0.4 attention and 0.6 developer-activity proxy from package downloads; this is a methodological choice, not a population-use share.",
            "zh": "默认权重：关注度 0.4，软件包下载所代理的开发者活动 0.6；这是方法选择，不是人群使用比例。",
        },
    },
    {
        "id": "adoption_led",
        "label": {"ru": "Прокси активности разработчиков в приоритете", "en": "Developer-proxy-led", "zh": "开发者活动代理指标主导"},
        "weights": {"attention": 0.2, "adoption": 0.8},
        "rationale": {
            "ru": "Проверка чувствительности: вес прокси скачиваний 0.8, внимания 0.2; это не доля людей или организаций, применяющих ИИ.",
            "en": "Sensitivity check: 0.8 weight on the download proxy and 0.2 on attention; this is not a share of people or organisations using AI.",
            "zh": "敏感性检验：下载代理指标权重 0.8，关注度 0.2；这不是使用 AI 的个人或组织比例。",
        },
    },
    {
        "id": "attention_led",
        "label": {"ru": "Вниманием", "en": "Attention-led", "zh": "关注主导"},
        "weights": {"attention": 0.8, "adoption": 0.2},
        "rationale": {
            "ru": "Версия с акцентом на внимание: показывает динамику общественного интереса при меньшем весе прокси активности разработчиков.",
            "en": "Attention-led sensitivity check: it gives public interest more weight and the developer-activity proxy less.",
            "zh": "关注度主导的敏感性检验：提高公众关注度权重，降低开发者活动代理指标权重。",
        },
    },
    {
        "id": "equal",
        "label": {"ru": "Равные веса", "en": "Equal weights", "zh": "等权"},
        "weights": {},  # filled at runtime: 1/2 each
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
