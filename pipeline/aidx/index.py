# -*- coding: utf-8 -*-
"""Compute the composite index, its additive pillar contributions, correlations
with the market overlay, an event study and an honest forecast baseline.

No numpy/scipy: the maths is small enough to keep dependency-free, and keeping
it readable matters more than speed here.
"""
from __future__ import annotations

import math
from typing import Iterable

from . import config, methods, store

# --------------------------------------------------------------------------
# small stats helpers
# --------------------------------------------------------------------------
def theil_sen(
    xs: list[float], ys: list[float], season: int = 12, min_dist: int = 6
) -> tuple[float, float]:
    """Robust line fit: median of pairwise slopes, median residual intercept.

    Two adjustments matter for monthly AI series:
      * seasonality — slopes are taken over 12-month pairs when the series is
        long enough, otherwise over pairs at least `min_dist` apart. Adjacent
        months are dominated by season noise and would bias the median down.
      * outliers — a least-squares line through 2020–2026 is pulled by the
        2023–2024 hype spike; the median of slopes is not.
    """
    n = len(xs)
    lag = season if n > season * 2 else min_dist
    slopes: list[float] = []
    for i in range(0, n - lag):
        dx = xs[i + lag] - xs[i]
        if dx:
            slopes.append((ys[i + lag] - ys[i]) / dx)
    slope = quantile(slopes, 0.5) if slopes else 0.0
    # Fit the level on the last `lag` months only, where the trend is current:
    # a median over six years would sit far from the present value.
    tail = list(zip(xs[-lag:], ys[-lag:]))
    intercept = quantile([y - slope * x for x, y in tail], 0.5)
    return slope, intercept


def quantile(values: list[float], p: float) -> float:
    """Linear-interpolation quantile, p in [0, 1]."""
    if not values:
        return 0.0
    ordered = sorted(values)
    pos = (len(ordered) - 1) * p
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return ordered[int(pos)]
    return ordered[lo] * (hi - pos) + ordered[hi] * (pos - lo)


def mean(values: Iterable[float]) -> float:
    vals = list(values)
    return sum(vals) / len(vals) if vals else 0.0


def stdev(values: Iterable[float]) -> float:
    vals = list(values)
    if len(vals) < 2:
        return 0.0
    mu = mean(vals)
    return math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))


def pearson(xs: list[float], ys: list[float]) -> float | None:
    n = min(len(xs), len(ys))
    if n < 8:
        return None
    xs, ys = xs[:n], ys[:n]
    mx, my = mean(xs), mean(ys)
    sx, sy = stdev(xs), stdev(ys)
    if sx == 0 or sy == 0:
        return None
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (n - 1)
    return max(-1.0, min(1.0, cov / (sx * sy)))


def concentration(pillars: dict[str, float | None], weights: dict[str, float]) -> dict:
    """How much of the published number comes from one ecosystem.

    Equal weights inside a layer are a claim that the metrics are independent
    signals. Two npm packages are not: their monthly growth correlates at 0.63
    (n = 44). Counting them as separate voters handed one registry 40% of the
    index, and the effect is visible — in October the headline moved 7.5 points
    on one news component while the usage layer sat at its ceiling.

    The share is computed by grouping metrics into ecosystems and counting each
    group once per layer, so a correlated pair cannot outvote a single series.
    Published as a number rather than a note, because a reader cannot compute it
    from the page and a maintainer should not have to guess.
    """
    groups: dict[str, float] = {}
    for pillar_id, pillar in config.PILLARS.items():
        if pillars.get(pillar_id) is None:
            continue
        layer_weight = weights.get(pillar_id, 0.0)
        by_eco: dict[str, float] = {}
        for mid, inside_weight in (pillar.get("metrics") or {}).items():
            eco = (pillar.get("ecosystem") or {}).get(mid, mid)
            # Within an ecosystem, take the largest weight rather than the sum:
            # the group is one signal, and summing would recreate the problem.
            by_eco[eco] = max(by_eco.get(eco, 0.0), inside_weight)
        total = sum(by_eco.values()) or 1.0
        for eco, w in by_eco.items():
            groups[eco] = groups.get(eco, 0.0) + layer_weight * w / total
    if not groups:
        return {"top": None, "share": None, "limit": config.MAX_SINGLE_ECOSYSTEM_SHARE}
    top, share = max(groups.items(), key=lambda kv: kv[1])
    return {
        "top": top,
        "share": round(share, 3),
        "limit": config.MAX_SINGLE_ECOSYSTEM_SHARE,
        "over_limit": share > config.MAX_SINGLE_ECOSYSTEM_SHARE,
    }

def _normalization_sample(values: dict[str, float]) -> dict[str, float]:
    """Return the exact sample used for percentile anchors."""
    if not values:
        return {}
    if config.ZERO_MEANS_ABSENT:
        first = next((k for k in sorted(values) if values[k] > 0), None)
        if first is not None:
            return {k: v for k, v in values.items() if k >= first}
    return values


def _normalization_anchors(
    values: dict[str, float], low_p: float, high_p: float
) -> tuple[dict[str, float], float | None, float | None]:
    """Return the reference sample and its two percentile bounds."""
    sample = _normalization_sample(values)
    if not sample:
        return sample, None, None
    return sample, quantile(list(sample.values()), low_p), quantile(list(sample.values()), high_p)


def normalized(values: dict[str, float], low_p: float, high_p: float) -> dict[str, float]:
    """Robust min-max to 0..100 using percentiles of the series itself.

    With `ZERO_MEANS_ABSENT`, percentile anchors are taken from the series' first
    non-zero month: a package that did not exist yet scored 0 downloads, and
    counting those months as the bottom of its history made every later month
    look like a record.
    """
    if not values:
        return {}
    _, lo, hi = _normalization_anchors(values, low_p, high_p)
    assert lo is not None and hi is not None
    if hi <= lo:
        return {k: 50.0 for k in values}
    return {k: max(0.0, min(100.0, 100.0 * (v - lo) / (hi - lo))) for k, v in values.items()}


def growth(values: dict[str, float]) -> dict[str, float]:
    """Month-over-month log growth, aligned to the same keys."""
    keys = sorted(values)
    out: dict[str, float] = {}
    for prev, cur in zip(keys, keys[1:]):
        a, b = values[prev], values[cur]
        if a > 0 and b > 0:
            out[cur] = math.log(b / a)
    return out


def align(series: dict[str, float], months: list[str], max_gap: int = 1) -> dict[str, float]:
    """Forward-fill a monthly series onto `months`, one missing month at most.

    A longer gap is left empty on purpose: the index then averages over the
    pillar's available metrics instead of inventing a flat stretch, which used
    to survive into the trend fit and bias the forecast.
    """
    out: dict[str, float] = {}
    keys = sorted(series)
    if not keys:
        return out
    last_value: float | None = None
    last_index = -10_000
    for i, month in enumerate(months):
        if month in series:
            last_value, last_index = series[month], i
        if last_value is not None and i - last_index <= max_gap:
            out[month] = last_value
    return out


# --------------------------------------------------------------------------
# index
# --------------------------------------------------------------------------
def coverage(row: dict) -> int:
    """How many components reported a value for this month."""
    return sum(1 for value in row["components"].values() if isinstance(value, float))


def suspicious(row: dict, series: list[dict]) -> list[str]:
    """Components that look like an under-collected month, not a real fall.

    A source that answers with a few days of the month produces a value far
    below its own recent distribution (GDELT returned ~3x less for 2026-11).
    Only *downward* outliers count: a growing adoption series sets a record
    almost every month, and a record is never an artefact of under-collection.
    The test is a 4-MAD rule over the trailing two years; a real drop still
    passes into the headline once it repeats and joins that window.

    `series` is the list of assembled rows, so this stays a pure function of
    what is published rather than of module state.
    """
    flagged: list[str] = []
    for mid, value in row["components"].items():
        if value is None:
            continue
        history = [r["components"].get(mid) for r in series if r["date"] < row["date"]]
        history = [v for v in history if isinstance(v, float)][-24:]
        if len(history) < 12:
            continue
        median = quantile(history, 0.5)
        mad = quantile([abs(v - median) for v in history], 0.5)
        if mad > 0 and median - value > 4 * mad:
            flagged.append(mid)
    return flagged


def _stalest_source(metrics: dict[str, dict]) -> dict | None:
    """How far behind today the newest month of the stalest contributing source is.

    Measured against the current month, not against the headline month: when a
    source dies the headline eventually falls back to an older month, and any
    comparison with the headline would then report zero lag precisely in the
    case this exists to catch.

    Only series that actually contribute are considered: a metric excluded by
    the history threshold must not make the whole index look dead.
    """
    contributing = {mid for pillar in config.PILLARS.values() for mid in pillar["metrics"]}
    today = _today_month()
    best: dict | None = None
    for mid in sorted(contributing):
        points = metrics.get(mid) or {}
        if len(points) < config.MIN_SERIES_POINTS or not points:
            continue
        last = max(points)
        lag = _months_between(last, today)
        if best is None or lag > best["lag_months"]:
            best = {"metric": mid, "last": last, "lag_months": lag}
    return best


def _months_between(earlier: str, later: str) -> int:
    def index(iso: str) -> int:
        return int(iso[:4]) * 12 + int(iso[5:7])

    return max(0, index(later) - index(earlier))


def pick_headline(series: list[dict]) -> tuple[dict, dict | None]:
    """Choose the month that carries the headline, and the one left provisional.

    The headline must be a month where every contributing series reported. A
    month that is still assembling (or came back thin) is published as
    `provisional` instead of silently replacing the number.
    """
    if not series:
        raise ValueError("no series to pick a headline from")
    recent = series[-6:]
    full_coverage = max(coverage(row) for row in recent)

    def aborted(row: dict) -> bool:
        """A single cliff, as opposed to a confirmed new level.

        One month far below its own history is what a half-collected month looks
        like. A level is different: a *third* low month in a row means the drop
        has repeated since it appeared, and repeated months are data — waiting
        longer would let a real fall hide behind the outlier rule.

        The third, not the second, because the same downward rule fires n+1
        times and +2, and a collection gap usually spans a month boundary; two
        thin months must not become a headline. The trade-off: a real one-off
        drop is delayed about three months, never deleted.
        """
        if not suspicious(row, series):
            return False
        index = series.index(row)
        following = series[index + 1:index + 3]
        confirmed = [r for r in following if suspicious(r, series)]
        return len(confirmed) < 2

    headline = series[-1]
    for row in reversed(recent):
        if coverage(row) < full_coverage:
            continue
        if aborted(row):
            continue
        headline = row
        break
    provisional = series[-1] if series[-1]["date"] > headline["date"] else None
    return headline, provisional


def _calculation_trace(
    metrics: dict[str, dict[str, float]],
    aligned: dict[str, dict[str, float]],
    scores: dict[str, dict[str, float]],
    months: list[str],
    summary: dict,
    variant: dict,
    weights: dict[str, float],
) -> dict:
    """Explain the published number without changing how it is calculated.

    The trace repeats the existing weighted averages at the headline month and
    publishes their inputs, percentile anchors and omissions. It is deliberately
    derived from the same aligned series and normalised scores used by `build`.
    """
    date = summary.get("date")
    low_p = config.NORMALIZATION["low_percentile"] / 100
    high_p = config.NORMALIZATION["high_percentile"] / 100
    metric_pillar: dict[str, tuple[str, float]] = {
        mid: (pillar_id, float(metric_weight))
        for pillar_id, pillar in config.PILLARS.items()
        for mid, metric_weight in pillar["metrics"].items()
    }

    active_by_pillar: dict[str, list[tuple[str, float, float]]] = {}
    for pillar_id, pillar in config.PILLARS.items():
        active = []
        for mid, configured_weight in pillar["metrics"].items():
            score = scores.get(mid, {}).get(date) if date else None
            if score is not None and len(metrics.get(mid, {})) >= config.MIN_SERIES_POINTS:
                active.append((mid, float(configured_weight), score))
        active_by_pillar[pillar_id] = active

    active_pillars = [pid for pid, active in active_by_pillar.items() if active]
    total_layer_weight = sum(weights.get(pid, 0.0) for pid in active_pillars)
    period_end = months[-1] if months else None

    def base_metric(mid: str, meta: dict) -> dict:
        observations = metrics.get(mid) or {}
        return {
            "id": mid,
            "pillar": meta.get("pillar"),
            "label": meta.get("label", {}),
            "source": meta.get("source", ""),
            "source_url": meta.get("source_url", ""),
            "history_points": len(observations),
            "points_in_normalization_window": sum(
                config.COMPOSITE_START <= month <= period_end
                for month in observations
            ) if period_end else 0,
            "first_observed": min(observations) if observations else None,
            "last_observed": max(observations) if observations else None,
        }

    included: list[dict] = []
    excluded: list[dict] = []
    for mid, meta in config.METRICS.items():
        record = base_metric(mid, meta)
        candidate = metric_pillar.get(mid)
        if candidate is not None:
            pillar_id, configured_metric_weight = candidate
            history_points = record["history_points"]
            score = scores.get(mid, {}).get(date) if date else None
            if history_points < config.MIN_SERIES_POINTS:
                count = history_points
                minimum = config.MIN_SERIES_POINTS
                record.update({
                    "reason_code": "insufficient_history",
                    "required_points": minimum,
                    "reason": {
                        "ru": f"Только {count} месячных точек; для включения нужно не меньше {minimum}.",
                        "en": f"Only {count} monthly points; at least {minimum} are required for inclusion.",
                        "zh": f"仅有 {count} 个月度数据点；至少需要 {minimum} 个才能纳入。",
                    },
                })
                excluded.append(record)
                continue
            if score is None:
                record.update({
                    "reason_code": "missing_current_value",
                    "reason": {
                        "ru": "Нет нормированного значения за опубликованный месяц; эта метрика не вошла в его расчёт.",
                        "en": "No normalised value for the published month; this metric did not enter that month's calculation.",
                        "zh": "发布月份没有归一化数值；此指标未参与该月计算。",
                    },
                })
                excluded.append(record)
                continue

            active = active_by_pillar[pillar_id]
            within_layer_total = sum(metric_weight for _, metric_weight, _ in active)
            effective_metric_weight = configured_metric_weight / within_layer_total
            effective_layer_weight = weights[pillar_id] / total_layer_weight if total_layer_weight else 0.0
            raw_value = aligned.get(mid, {}).get(date)
            source_value = metrics.get(mid, {}).get(date)
            sample, anchor_low, anchor_high = _normalization_anchors(
                aligned.get(mid, {}), low_p, high_p
            )
            record.update({
                "current_raw_value": raw_value,
                "current_source_value": source_value,
                "carried_forward": raw_value is not None and source_value is None,
                "normalized_value": score,
                "configured_weight_in_layer": configured_metric_weight,
                "effective_weight_in_layer": effective_metric_weight,
                "contribution": score * effective_metric_weight * effective_layer_weight,
                "normalization_bounds": {
                    "low_percentile": config.NORMALIZATION["low_percentile"],
                    "high_percentile": config.NORMALIZATION["high_percentile"],
                    "low_value": anchor_low,
                    "high_value": anchor_high,
                    "sample_points": len(sample),
                    "sample_from": min(sample) if sample else None,
                    "sample_to": max(sample) if sample else None,
                },
            })
            included.append(record)
            continue

        reason_spec = config.EXCLUSION_REASONS.get(mid)
        if reason_spec:
            record.update({
                "reason_code": reason_spec["code"],
                "related_metric": reason_spec.get("related_metric"),
                "reason": reason_spec["reason"],
            })
        elif meta.get("pillar") == "market":
            record.update({
                "reason_code": "market_context",
                "reason": {
                    "ru": "Рыночный контекст для графиков и корреляций; цены намеренно не входят в AIDX.",
                    "en": "Market context for charts and correlations; prices are deliberately outside AIDX.",
                    "zh": "用于图表和相关性分析的市场背景数据；价格不会纳入 AIDX。",
                },
            })
        else:
            record.update({
                "reason_code": "outside_current_composite",
                "reason": {
                    "ru": "Не входит в два слоя текущего композита и не имеет веса в AIDX.",
                    "en": "Outside the current composite's two layers and assigned no AIDX weight.",
                    "zh": "不属于当前综合指数的两层，也未分配 AIDX 权重。",
                },
            })
        excluded.append(record)

    layers: dict[str, dict] = {}
    for pillar_id, pillar in config.PILLARS.items():
        active = active_by_pillar[pillar_id]
        if active:
            within_layer_total = sum(metric_weight for _, metric_weight, _ in active)
            layer_score = sum(score * metric_weight for _, metric_weight, score in active) / within_layer_total
            effective_layer_weight = weights[pillar_id] / total_layer_weight if total_layer_weight else 0.0
            layer_contribution = layer_score * effective_layer_weight
        else:
            layer_score = None
            effective_layer_weight = 0.0
            layer_contribution = 0.0
        layers[pillar_id] = {
            "label": pillar["label"],
            "configured_weight": weights[pillar_id],
            "effective_weight": effective_layer_weight,
            "score": layer_score,
            "published_score": summary.get("pillars", {}).get(pillar_id),
            "contribution": layer_contribution,
        }

    unrounded_value = sum(layer["contribution"] for layer in layers.values())
    return {
        "variant_id": variant["id"],
        "date": date,
        "value": summary.get("value"),
        "unrounded_value": unrounded_value,
        "rounding_digits": 2,
        "normalization": {
            "method": config.NORMALIZATION["method"],
            "low_percentile": config.NORMALIZATION["low_percentile"],
            "high_percentile": config.NORMALIZATION["high_percentile"],
            "period_start": config.COMPOSITE_START,
            "period_end": period_end,
            "minimum_history_points": config.MIN_SERIES_POINTS,
            "zero_before_first_nonzero_omitted": config.ZERO_MEANS_ABSENT,
        },
        "layers": layers,
        "included_metrics": included,
        "excluded_metrics": excluded,
    }


def build(variant_id: str | None = None) -> dict:
    """Return the computed payload for one methodology variant (default: balanced)."""
    metrics = {mid: store.load(mid) for mid in config.METRICS}
    months = store.month_keys(config.COMPOSITE_START, _latest_month(metrics))

    scores: dict[str, dict[str, float]] = {}
    aligned_series: dict[str, dict[str, float]] = {}
    for mid in config.METRICS:
        if config.METRICS[mid]["pillar"] == "market":
            continue
        # Too little history is not a weak measurement, it is no measurement:
        # percentiles over a handful of months are noise wearing a 0–100 label.
        if len(metrics[mid]) < config.MIN_SERIES_POINTS:
            scores[mid] = {}
            aligned_series[mid] = {}
            continue
        series = align(metrics[mid], months)
        aligned_series[mid] = series
        scores[mid] = normalized(
            series,
            config.NORMALIZATION["low_percentile"] / 100,
            config.NORMALIZATION["high_percentile"] / 100,
        )

    variant = methods.by_id(variant_id)
    weights = methods.resolved_weights(variant, list(config.PILLARS))

    rows: list[dict] = []
    for month in months:
        pillars: dict[str, float | None] = {}
        components: dict[str, float | None] = {}
        total_weight = 0.0
        total = 0.0
        for pillar_id, pillar in config.PILLARS.items():
            parts, weights_list = [], []
            for mid, weight in pillar["metrics"].items():
                value = scores.get(mid, {}).get(month)
                components[mid] = value
                if value is not None:
                    parts.append(value * weight)
                    weights_list.append(weight)
            if weights_inside := weights_list:
                score = sum(parts) / sum(weights_inside)
                pillars[pillar_id] = round(score, 2)
                total += score * weights[pillar_id]
                total_weight += weights[pillar_id]
            else:
                pillars[pillar_id] = None
        rows.append(
            {
                "date": month,
                "value": round(total / total_weight, 2) if total_weight else None,
                "pillars": pillars,
                "components": {k: (round(v, 2) if v is not None else None) for k, v in components.items()},
            }
        )

    # A month is partial only while the calendar month is still running; the
    # collectors already skip it, but seeded data may contain it.
    current = _today_month()
    series = [r for r in rows if r["value"] is not None and r["date"] < current]
    if not series:
        series = [r for r in rows if r["value"] is not None][:-1]

    # The headline month must be one where every contributing series reported.
    # On 2026-11 a missing Wikipedia month and a thin GDELT sample each removed a
    # component, so the index "fell" 20 points purely from coverage. Collection
    # runs daily and the newest month is often still assembling: the headline
    # stays on the last month with the full set, and the newer point is published
    # as `provisional` instead of silently replacing it.
    headline, provisional = pick_headline(series)
    series = [row for row in series if row["date"] <= headline["date"]]
    latest = series[-1] if series else None

    summary: dict = {}
    if latest:
        values = [r["value"] for r in series]
        prev = series[-2]["value"] if len(series) > 1 else None
        year_ago = next(
            (r["value"] for r in reversed(series) if r["date"] == _shift_year(latest["date"])),
            None,
        )
        empty_pillars = [pid for pid, value in latest["pillars"].items() if value is None]
        # A component missing because its series is too short is not a hole in
        # the month: it was never part of the index. Only a component that has
        # history but no value for this month makes the month partial.
        missing_components = [
            mid
            for mid, value in latest["components"].items()
            if value is None and len(metrics.get(mid, {})) >= config.MIN_SERIES_POINTS
        ]
        # ...and say separately which series are excluded, so a reader can see
        # what is not in the number without reading the code.
        excluded_components = [
            mid
            for mid, value in latest["components"].items()
            if value is None and len(metrics.get(mid, {})) < config.MIN_SERIES_POINTS
        ]
        summary = {
            "partial": bool(empty_pillars) or bool(missing_components),
            "excluded_components": excluded_components,
            "provisional": (
                {
                    "date": provisional["date"],
                    "value": provisional["value"],
                    "missing_components": [mid for mid, v in provisional["components"].items() if v is None],
                    "suspicious_components": suspicious(provisional, series),
                }
                if provisional
                else None
            ),
            "missing_components": missing_components,
            "empty_pillars": empty_pillars,
            "date": latest["date"],
            "value": latest["value"],
            "mom_change": round(latest["value"] - prev, 2) if prev is not None else None,
            "yoy_change": round(latest["value"] - year_ago, 2) if year_ago is not None else None,
            "percentile": round(100 * sum(1 for v in values if v <= latest["value"]) / len(values), 1),
            # The percentile alone cannot be read honestly. On a trending series it
            # saturates: the value was at or above the 95th percentile in 18 of the
            # last 24 months, so "99th percentile" described the trend, not this
            # month. What is rare is being *the closest to the record*, so both
            # counts are published and the page states the one that is true.
            "months_above": sum(1 for v in values if v > latest["value"]),
            "months_total": len(values),
            # The share of the number that comes from the largest single
            # ecosystem, so concentration is a published fact and not a worry.
            "concentration": concentration(latest["pillars"], weights),
            "all_time_high": round(max(values), 2),
            "all_time_high_date": series[values.index(max(values))]["date"],
            "pillars": latest["pillars"],
            "components": latest["components"],
            # A collection job that still runs while a source has quietly died
            # looks completely healthy: `generated_at` is today, the number does
            # not move. This is the age of the stalest source that is actually
            # in the index, so that silence is measurable rather than inferred.
            "stalest_source": _stalest_source(metrics),
            # A provisional month with no deadline is indistinguishable from one
            # that is stuck. Say when it is reasonable to expect the sources to
            # have caught up: today's month is still assembling, so a month that
            # ended two whole months ago has had its chance.
            "provisional_overdue": (
                _months_between(provisional["date"], _today_month()) >= 2
                if provisional
                else None
            ),
        }

    calculation = _calculation_trace(
        metrics,
        aligned_series,
        scores,
        months,
        summary,
        variant,
        weights,
    )

    return {
        "methodology_version": config.METHODOLOGY_VERSION,
        "variant": {
            "id": variant["id"],
            "label": variant["label"],
            "rationale": variant["rationale"],
            "weights": weights,
        },
        "series": series,
        "summary": summary,
        "pillars": {
            pid: {
                "label": p["label"],
                "weight": weights[pid],
                "metrics": p["metrics"],
            }
            for pid, p in config.PILLARS.items()
        },
        "normalization": config.NORMALIZATION,
        "calculation": calculation,
    }


def _today_month() -> str:
    import datetime as dt

    today = dt.date.today()
    return f"{today.year:04d}-{today.month:02d}-01"


def _latest_month(metrics: dict[str, dict[str, float]]) -> str:
    dates: list[str] = []
    for mid, meta in config.METRICS.items():
        if meta["pillar"] == "market":
            continue
        dates.extend(metrics.get(mid, {}).keys())
    return max(dates) if dates else config.COMPOSITE_START


def _shift_year(month: str) -> str:
    return f"{int(month[:4]) - 1:04d}-{month[5:7]}-01"


# --------------------------------------------------------------------------
# regional pillars
# --------------------------------------------------------------------------
# Regions with at least this much history get their own attention index. They
# are not "the index for a country" — they are the public-attention layer only,
# which is the part with clean open data per geography.
REGIONS = {
    "global": {
        "label": {"ru": "Мир", "en": "World", "zh": "全球"},
        "metrics": {"attention.ai_news": 0.5, "attention.wikipedia_ai": 0.5},
    },
    "us": {
        "label": {"ru": "США", "en": "United States", "zh": "美国"},
        "metrics": {"attention.wikipedia_en": 1.0},
    },
    "ru": {
        "label": {"ru": "Россия", "en": "Russia", "zh": "俄罗斯"},
        "metrics": {"attention.wikipedia_ru": 1.0},
    },
    "cn": {
        "label": {"ru": "Китай", "en": "China", "zh": "中国"},
        "metrics": {"attention.wikipedia_zh": 1.0},
    },
    "crypto": {
        "label": {"ru": "Крипта (сравнение)", "en": "Crypto (control)", "zh": "加密（对照）"},
        "metrics": {"attention.crypto_news": 1.0},
    },
}


def regional() -> dict:
    """Per-region attention series, normalized like the main index."""
    stored = {mid: store.load(mid) for mid in config.METRICS}
    months = store.month_keys(config.COMPOSITE_START, _latest_month(stored))
    out: dict = {"start": config.COMPOSITE_START, "regions": {}}
    for region_id, region in REGIONS.items():
        per_metric: dict[str, dict[str, float]] = {}
        for mid in region["metrics"]:
            series = align(stored.get(mid, {}), months)
            per_metric[mid] = normalized(
                series,
                config.NORMALIZATION["low_percentile"] / 100,
                config.NORMALIZATION["high_percentile"] / 100,
            )
        rows = []
        for month in months:
            values = [scores[month] for scores in per_metric.values() if month in scores]
            if values:
                rows.append([month, round(sum(values) / len(values), 2)])
        current = _today_month()
        out["regions"][region_id] = {
            "label": region["label"],
            "metrics": list(region["metrics"]),
            "points": [row for row in rows if row[0] < current],
        }
    return out


# --------------------------------------------------------------------------
# correlations with the market overlay
# --------------------------------------------------------------------------
MARKET_IDS = [mid for mid, meta in config.METRICS.items() if meta["pillar"] == "market"]


def correlations(index_payload: dict, max_lag: int = 6) -> dict:
    """Level and log-growth correlations between the index and market series."""
    index_series = {r["date"]: r["value"] for r in index_payload["series"]}
    index_growth = growth(index_series)
    out: dict = {"max_lag_months": max_lag, "market": {}, "index_growth": {}}

    for mid in MARKET_IDS:
        series = store.load(mid)
        if len(series) < 12:
            continue
        aligned = align(series, sorted(index_series))
        common = sorted(set(aligned) & set(index_series))
        levels = {
            "n": len(common),
            "pearson": _round(pearson([index_series[m] for m in common], [aligned[m] for m in common])),
        }
        market_growth = growth(aligned)
        lags = {}
        for lag in range(-max_lag, max_lag + 1):
            xs, ys = [], []
            for month in sorted(set(index_growth) & set(market_growth)):
                target = _shift(month, -lag)
                if target in market_growth:
                    xs.append(index_growth[month])
                    ys.append(market_growth[target])
            lags[f"{lag:+d}"] = _round(pearson(xs, ys))
        best_lag = max(lags, key=lambda k: abs(lags[k] or 0)) if any(lags.values()) else None
        out["market"][mid] = {
            "label": config.METRICS[mid]["label"],
            "levels": levels,
            "growth": {
                "n": len(set(index_growth) & set(market_growth)),
                "pearson": _round(
                    pearson(
                        [index_growth[m] for m in sorted(set(index_growth) & set(market_growth))],
                        [market_growth[m] for m in sorted(set(index_growth) & set(market_growth))],
                    )
                ),
            },
            "lags": lags,
            "best_lag": best_lag,
        }
    return out


INDEX_COMPONENTS = [
    "attention.ai_news",
    "attention.wikipedia_ai",
    "attention.crypto_news",
    "adoption.npm_openai",
    "adoption.npm_langchain",
    "adoption.pypi_transformers",
    "innovation.hf_models_cum",
    "market.btc_usd",
    "market.usd_rub",
    "market.memory_basket",
    "market.ai_chips",
]


def matrix(max_lag: int = 6) -> dict:
    """Growth-rate correlation matrix across every series, plus a scan of lags.

    Levels are non-stationary, so everything here is month-over-month log
    growth. The matrix answers "what moves with what"; the lead/lag scan answers
    "what moves first" — and the honest answer is often "nothing, at n≈70".
    """
    growths: dict[str, dict[str, float]] = {}
    for mid in INDEX_COMPONENTS:
        series = store.load(mid)
        if len(series) >= 12:
            growths[mid] = growth(series)

    labels = {
        mid: config.METRICS.get(mid, {}).get("label", {"ru": mid})
        for mid in growths
    }
    ids = list(growths)
    cells: dict[str, dict[str, float | None]] = {}
    for a in ids:
        cells[a] = {}
        for b in ids:
            common = sorted(set(growths[a]) & set(growths[b]))
            cells[a][b] = _round(
                pearson([growths[a][m] for m in common], [growths[b][m] for m in common])
            )

    scan = []
    for a in ids:
        for b in ids:
            if a >= b:
                continue
            best_lag, best_r, n_at_best = None, None, 0
            for lag in range(-max_lag, max_lag + 1):
                xs, ys = [], []
                for month in sorted(growths[a]):
                    target = _shift(month, -lag)
                    if target in growths[b]:
                        xs.append(growths[a][month])
                        ys.append(growths[b][target])
                r = pearson(xs, ys)
                if r is not None and (best_r is None or abs(r) > abs(best_r)):
                    best_lag, best_r, n_at_best = lag, r, len(xs)
            if best_r is not None:
                scan.append(
                    {
                        "a": a,
                        "b": b,
                        "best_lag": best_lag,
                        "best_r": _round(best_r),
                        "n": n_at_best,
                        # ~2/sqrt(n) is the usual "bigger than noise" threshold
                        "significant": abs(best_r) > 2 / math.sqrt(max(n_at_best, 1)),
                    }
                )
    scan.sort(key=lambda row: -abs(row["best_r"]))
    return {
        "max_lag_months": max_lag,
        "ids": ids,
        "labels": labels,
        "matrix": cells,
        "scan": scan[:24],
        "note": (
            "Pearson on monthly log growth. A |r| above ~2/sqrt(n) is worth a look, "
            "not a proof: overlapping windows and shared trends generate false leads."
        ),
    }


def _shift(month: str, months: int) -> str:
    y, m = int(month[:4]), int(month[5:7])
    total = y * 12 + (m - 1) + months
    return f"{total // 12:04d}-{total % 12 + 1:02d}-01"


def _round(value: float | None, digits: int = 3) -> float | None:
    return None if value is None else round(value, digits)


# --------------------------------------------------------------------------
# forecast: honest baseline, no black boxes
# --------------------------------------------------------------------------
def forecast(index_payload: dict, horizon: int = 3) -> dict:
    """Seasonal-difference trend + honest backtest against a random walk.

    The projection is anchored to the last observed value and moves by the
    median 12-month-pair slope, so it can never jump away from the data. The
    backtest applies the same rule one step ahead and compares its MAE with
    "next month equals this month". When the trend loses, we say so.

    Because the worse model can still be right, both models produce their own
    band: the published interval is the union widened by the backtest error. A
    trend band alone would look confident exactly when the trend is wrong.
    """
    series = index_payload["series"]
    if len(series) < 24:
        return {"available": False, "reason": "not enough history"}

    window = series[-36:]
    values = [r["value"] for r in window]
    dates = [r["date"] for r in window]
    xs = list(range(len(values)))

    slope, _ = theil_sen(xs, values, season=12)

    # one-step-ahead backtest over the second half of the window
    errors_trend, errors_rw = [], []
    for cut in range(len(values) // 2, len(values) - 1):
        local_slope, _ = theil_sen(xs[: cut + 1], values[: cut + 1], season=12)
        predicted = min(100.0, max(0.0, values[cut] + local_slope))
        errors_trend.append(abs(predicted - values[cut + 1]))
        errors_rw.append(abs(values[cut] - values[cut + 1]))

    # residuals around the fitted trend, used for the uncertainty band
    intercept = quantile([y - slope * x for x, y in zip(xs, values)], 0.5)
    residuals = [values[i] - (intercept + slope * i) for i in range(len(values))]
    sigma = stdev(residuals)

    mae_trend = mean(errors_trend) if errors_trend else None
    mae_rw = mean(errors_rw) if errors_rw else None
    beats = bool(mae_trend is not None and mae_rw is not None and mae_trend < mae_rw)
    # The honest spread is the error the worse model made in the same backtest.
    backtest_error = max(filter(None, [mae_trend, mae_rw]), default=0.0)

    points = []
    for step in range(1, horizon + 1):
        center = min(100.0, max(0.0, values[-1] + slope * step))
        trend_spread = sigma * math.sqrt(step) * 1.28  # ~80% band of the trend
        spread = math.sqrt(trend_spread**2 + (backtest_error * math.sqrt(step)) ** 2)
        points.append(
            {
                "date": _shift(dates[-1], step),
                "value": round(center, 2),
                "low": round(max(0.0, center - spread), 2),
                "high": round(min(100.0, center + spread), 2),
                "low_trend_only": round(max(0.0, center - trend_spread), 2),
            }
        )

    return {
        "available": True,
        "method": (
            "median 12-month slope applied to the last value; the band widens with the "
            "backtest error, so it is honest when the trend loses to a random walk"
        ),
        "trend_per_month": round(slope, 3),
        "backtest": {
            "points": len(errors_trend),
            "mae_trend": _round(mae_trend, 2),
            "mae_random_walk": _round(mae_rw, 2),
            "beats_random_walk": beats,
        },
        "points": points,
        "caveat": (
            "Monthly resolution, 3-month horizon, events not modelled. "
            "When the trend does not beat a random walk, read the projection as a continuation of the level, not a forecast."
        ),
    }


# --------------------------------------------------------------------------
# event study
# --------------------------------------------------------------------------
def event_study(index_payload: dict, events: list[dict], window: int = 3) -> list[dict]:
    """Attach index level and the surprise (z-score) around each event month."""
    series = index_payload["series"]
    if not series:
        return events
    by_date = {r["date"]: r["value"] for r in series}
    changes = growth(by_date)
    gaps = sorted(changes.items())
    for event in events:
        month = event["date"][:7] + "-01"
        base = by_date.get(month)
        event["index_value"] = base
        if base is None:
            continue
        window_values = [
            v for m, v in by_date.items() if _month_distance(month, m) <= window
        ]
        mu = mean(window_values)
        sd = stdev(window_values)
        event["window_mean"] = round(mu, 2)
        event["z_in_window"] = round((base - mu) / sd, 2) if sd else None
        following = []
        for step in (1, 2, 3):
            value = changes.get(_shift(month, step))
            if value is not None:
                following.append(value)
        if following:
            # Change accumulated over the months that actually follow the event.
            # Early events have a full 3-month window; the latest ones have one
            # or two months and must not be compared as if they had three.
            event["change_after"] = round(100 * (math.exp(sum(following)) - 1), 1)
            event["change_after_months"] = len(following)
    return events


def _month_distance(a: str, b: str) -> int:
    ay, am = int(a[:4]), int(a[5:7])
    by, bm = int(b[:4]), int(b[5:7])
    return abs((ay * 12 + am) - (by * 12 + bm))
