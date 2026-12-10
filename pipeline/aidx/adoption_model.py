# -*- coding: utf-8 -*-
"""When will AI be everywhere? A model built from anchors, not from hope.

The published AIDX number answers "how unusual is this month for the index
itself". It cannot answer the question the index exists for: *how much of human
life has AI actually entered, and when will it be everywhere*. That needs a
different measure: the share of people in a sphere who use AI for that sphere's
real work, measured by someone other than us, and a curve through those points.

Three rules hold this module together.

1. **A sphere is a population, not a metaphor.** "Education" is not a feeling
   about schools; it is the share of UK undergraduates who used AI in their
   studies, as HEPI measured it. Every anchor names its population, its question
   and its source, because two numbers about "business adoption" can differ by
   four times when one surveys all EU firms and the other surveys readers of a
   consulting report.

2. **Never merge populations into one series.** Eurostat's 20% of EU enterprises
   and McKinsey's 88% of large organisations are both correct and are not the
   same measurement. They are published as separate series, and the gap between
   them is reported as a finding rather than averaged away.

3. **A curve is an extrapolation, and it says so.** The fit is a logistic in
   log-odds. With three or four points the parameters are weakly identified, so
   the module reports a bootstrap interval and refuses to answer past a horizon
   where the data stops supporting it.

"What counts as everywhere" is a definition, not an observation. The module
never says "AI will cover all of life"; it says "this sphere reaches 90% of this
population around this year, if the curve holds".
"""
from __future__ import annotations

import math
import random

# ---------------------------------------------------------------- anchors
#
# Every row: sphere, year, share in percent, and the three things that make a
# figure quotable — population, question, source.
#
# `comparable` is False when the source itself warns that the definition moved
# between years. Such a series is still published, because hiding it would hide
# the most-cited number in the field, but it is never fitted into a forecast.

ANCHORS: list[dict] = [
    # --- business, official and consistent: the one series used for a forecast
    {"sphere": "business", "population": "EU enterprises, 10+ employees",
     "question": "used at least one AI technology in the reference year",
     "source": "Eurostat, isoc_eb_ai", "url": "https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20251211-2",
     "comparable": True, "forecast": True,
     "points": [(2021, 7.7), (2023, 8.1), (2024, 13.5), (2025, 20.0)]},
    # --- business, self-selected sample: published for contrast, not for a curve
    {"sphere": "business_large", "population": "large organisations, self-selected survey",
     "question": "regularly uses AI in at least one business function",
     "source": "McKinsey State of AI 2017–2025",
     "url": "https://www.mckinsey.com/capabilities/growth-marketing-and-sales/our-insights/the-state-of-ai-2025",
     "comparable": False, "forecast": False,
     "note": "The definition changed three times between 2017 and 2025, so the "
             "eight-year trend is not one series. It is here to show how much the "
             "population matters: 88% here against 20% at Eurostat.",
     "points": [(2017, 20), (2018, 47), (2019, 58), (2020, 50), (2021, 56),
                (2022, 50), (2023, 55), (2024, 78), (2025, 88)]},
    # --- education
    {"sphere": "education", "population": "UK full-time undergraduates",
     "question": "used AI in at least one way this academic year",
     "source": "HEPI/Kortext Student Generative AI Survey 2024–2026",
     "url": "https://www.hepi.ac.uk/wp-content/uploads/2026/03/HEPI-Report-199-Gen-AI-Survey-2026.pdf",
     "comparable": True, "forecast": True,
     "note": "New answer options are added each year, so HEPI itself advises "
             "comparing the trend with caution.",
     "points": [(2024, 66), (2025, 92), (2026, 95)]},
    # --- software
    {"sphere": "software", "population": "professional developers, Stack Overflow respondents",
     "question": "currently use AI tools in their development process",
     "source": "Stack Overflow Developer Survey 2023–2026",
     "url": "https://survey.stackoverflow.co/2024/ai",
     "comparable": True, "forecast": True,
     "note": "Self-selected community of engaged developers, not all developers.",
     "points": [(2023, 44.2), (2024, 63.3), (2025, 80.8), (2026, 85.2)]},
    # --- health
    {"sphere": "health", "population": "US physicians, AMA survey",
     "question": "currently use AI in their practice",
     "source": "American Medical Association, Augmented Intelligence survey",
     "url": "https://www.ama-assn.org/practice-management/digital-health/2-3-physicians-are-using-health-ai-78-2023",
     "comparable": True, "forecast": True,
     "note": "Two points only: the fit is a line through them with a very wide "
             "interval, and it is labelled as such.",
     "points": [(2023, 38), (2024, 66)]},
]

SPHERE_LABELS = {
    "business": {"ru": "Бизнес", "en": "Business", "zh": "企业"},
    "business_large": {"ru": "Крупные организации", "en": "Large organisations", "zh": "大型组织"},
    "education": {"ru": "Образование", "en": "Education", "zh": "教育"},
    "software": {"ru": "Разработка ПО", "en": "Software", "zh": "软件开发"},
    "health": {"ru": "Медицина", "en": "Healthcare", "zh": "医疗"},
}

# The figures travel with the page into three languages. Population and question
# are the two fields that make a number quotable, so they are translated where
# the anchor is defined rather than left to the renderer: a Russian page that
# prints "EU enterprises, 10+ employees" reads as a half-translated page, and
# the reader cannot tell whether the number or the label is the borrowed part.
# English stays the source text and is the fallback.
SPHERE_TEXT = {
    "business": {
        "population": {"en": "EU enterprises, 10+ employees",
                       "ru": "предприятия ЕС, 10 и более работников",
                       "zh": "欧盟企业，10人及以上"},
        "question": {"en": "used at least one AI technology in the reference year",
                     "ru": "использовали хотя бы одну технологию ИИ за отчётный год",
                     "zh": "在统计年度至少使用过一项人工智能技术"},
    },
    "business_large": {
        "population": {"en": "large organisations, self-selected survey",
                       "ru": "крупные организации, самовыбранная выборка",
                       "zh": "大型组织，自愿参与调查"},
        "question": {"en": "regularly uses AI in at least one business function",
                     "ru": "регулярно применяют ИИ хотя бы в одной функции бизнеса",
                     "zh": "在至少一项业务职能中定期使用人工智能"},
    },
    "education": {
        "population": {"en": "UK full-time undergraduates",
                       "ru": "студенты-очники вузов Великобритании",
                       "zh": "英国全日制本科生"},
        "question": {"en": "used AI in at least one way this academic year",
                     "ru": "использовали ИИ хотя бы одним способом в этом учебном году",
                     "zh": "本学年至少以一种方式使用过人工智能"},
    },
    "software": {
        "population": {"en": "professional developers, Stack Overflow respondents",
                       "ru": "профессиональные разработчики, респонденты Stack Overflow",
                       "zh": "专业开发者，Stack Overflow 受访者"},
        "question": {"en": "currently use AI tools in their development process",
                     "ru": "используют ИИ-инструменты в процессе разработки сейчас",
                     "zh": "目前在其开发流程中使用人工智能工具"},
    },
    "health": {
        "population": {"en": "US physicians, AMA survey",
                       "ru": "врачи США, опрос AMA",
                       "zh": "美国医生，AMA 调查"},
        "question": {"en": "currently use AI in their practice",
                     "ru": "используют ИИ в своей практике сейчас",
                     "zh": "目前在其诊疗实践中使用人工智能"},
    },
}

# Why a sphere has no date. The reason is shown where a date would be, so it has
# to be readable in the reader's language, not in the language of the model.
REASONS = {
    "definition_changed": {
        "en": "definition changed between years; shown for contrast only",
        "ru": "определение менялось между годами; показано только для сравнения",
        "zh": "各年定义不同；仅用于对照"},
    "too_few_points": {
        "en": "needs {n} points to fit, has {k}",
        "ru": "для прогноза нужно {n} точки, есть {k}",
        "zh": "拟合需要 {n} 个点，现有 {k} 个"},
    "no_trend": {
        "en": "no measurable upward trend in the anchors",
        "ru": "в реперных точках нет измеримого роста",
        "zh": "基准点中没有可测量的上升趋势"},
}

# The method line, in the reader's language. It is prose, not a formula: "logistic
# in log-odds" is jargon even in English, so each language says the same thing in
# its own words rather than transliterating the jargon.
METHOD_TEXT = {
    "question": {
        "en": "share of a population that uses AI for that population's real work",
        "ru": "какая доля людей в этой сфере использует ИИ для настоящей работы в ней",
        "zh": "该人群中将人工智能用于其真实工作的比例"},
    "model": {
        "en": "logistic in log-odds; ceiling fixed at 100%; bootstrap interval on residual resampling",
        "ru": "логистика в лог-шансах; потолок зафиксирован на 100%; бутстрэп-интервал по остаткам",
        "zh": "在对数几率上做逻辑拟合；上限固定为 100%；按残差重采样取自助区间"},
}

# What the section does not claim. Same rule as the reasons: these sentences sit
# next to the figures, so they travel with the page.
NOT_CLAIMED = {
    "surveyed_not_activity": {
        "en": "that 90% of a surveyed population means 90% of human activity",
        "ru": "что 90% опрошенного населения означает 90% человеческой деятельности",
        "zh": "被调查人群的 90% 等同于人类活动的 90%"},
    "structural_non_users": {
        "en": "that the last few per cent ever arrive: every series has structural non-users",
        "ru": "что последние проценты когда-нибудь придут: у каждой серии есть структурные не-пользователи",
        "zh": "最后几个百分点终将到来：每条序列都有结构性非使用者"},
    "no_pooling": {
        "en": "that different populations can be averaged into one number about the world",
        "ru": "что разные популяции можно усреднить в одно число о мире",
        "zh": "不同人群可以平均成关于世界的一个数字"},
}

# Below this many points a logistic fit is a drawing, not a model.
MIN_POINTS_TO_FIT = 3
# The horizon past which we do not answer: extrapolating 20 years from four
# yearly points is arithmetic, not a forecast.
HORIZON_YEARS = 20
# "Everywhere" as a stated definition. Not "all of life": 90% of a population,
# because every one of these surveys has structural non-users by construction.
EVERYWHERE_THRESHOLD = 90.0


def _logit(p: float) -> float:
    """Percent -> log-odds. Values at 0 and 100 are not representable and the
    anchors never sit there; if one ever does, it is a data error, not a case."""
    share = p / 100.0
    if not 0 < share < 1:
        raise ValueError(f"share must be strictly between 0 and 100, got {p}")
    return math.log(share / (1 - share))


def _expit(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def _fit_line(points: list[tuple[int, float]]) -> tuple[float, float]:
    """Least squares on log-odds against year: logit(p) = a + b * year.

    Straight OLS in log-odds rather than a three-parameter logistic: with three
    or four points, fitting a ceiling as well would let the model claim any
    asymptote it liked. The ceiling is therefore fixed at 100%, which makes the
    forecast conservative — a sphere that saturates at 92% will be reported as
    later than it is, never earlier.

    Returns (intercept, slope). A non-positive slope means "no measurable trend",
    and the caller reports that instead of a date.
    """
    n = len(points)
    xs = [float(year) for year, _ in points]
    ys = [_logit(share) for _, share in points]
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        return (mean_y, 0.0)
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    slope = sxy / sxx
    return (mean_y - slope * mean_x, slope)


def _year_for_threshold(intercept: float, slope: float, threshold: float) -> float | None:
    if slope <= 1e-9:
        return None
    return (math.log(threshold / (100 - threshold)) - intercept) / slope


def _share_at(intercept: float, slope: float, year: float) -> float:
    return round(100 * _expit(intercept + slope * year), 1)


def _percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return float("nan")
    idx = min(len(ordered) - 1, max(0, int(round(q * (len(ordered) - 1)))))
    return ordered[idx]


def _bootstrap_ci(points: list[tuple[int, float]], threshold: float,
                  draws: int = 400, seed: int = 7) -> tuple[float | None, float | None]:
    """Interval for the crossing year, from resampling the anchors' residuals.

    Resampling *points* with three of them would collapse the fit; resampling
    residuals keeps the shape of the series and asks how much the answer moves
    when the measurements land a little differently. It is an honest lower bound
    on uncertainty: it does not cover the risk that the trend itself bends.
    """
    intercept, slope = _fit_line(points)
    if slope <= 1e-9:
        return (None, None)
    fitted = [(intercept + slope * year) for year, _ in points]
    observed = [_logit(share) for _, share in points]
    residuals = [o - f for o, f in zip(observed, fitted)]
    rng = random.Random(seed)
    years: list[float] = []
    for _ in range(draws):
        perturbed = [
            (year, 100 * _expit(f + rng.choice(residuals)))
            for (year, _), f in zip(points, fitted)
        ]
        a, b = _fit_line(perturbed)
        crossed = _year_for_threshold(a, b, threshold)
        if crossed is not None:
            years.append(crossed)
    if len(years) < draws * 0.5:
        return (None, None)
    return (round(_percentile(years, 0.05), 1), round(_percentile(years, 0.95), 1))


def fit_sphere(entry: dict, as_of_year: int) -> dict:
    """One sphere: where it stands, when it crosses, and how sure we are."""
    points = sorted(entry["points"])
    last_year, last_share = points[-1]
    out = {
        "sphere": entry["sphere"],
        "label": SPHERE_LABELS.get(entry["sphere"], {}),
        # A plain string stays for anything that reads the payload without a
        # language; the dictionary is what the page prints.
        "population": entry["population"],
        "question": entry["question"],
        "text": SPHERE_TEXT.get(entry["sphere"], {
            "population": {"en": entry["population"]},
            "question": {"en": entry["question"]},
        }),
        "source": entry["source"],
        "url": entry["url"],
        "note": entry.get("note"),
        "comparable": entry["comparable"],
        "points": [{"year": y, "share": s} for y, s in points],
        "last_observed": {"year": last_year, "share": last_share},
        "forecast": entry["forecast"],
    }
    if not entry["forecast"]:
        out["reason"] = REASONS["definition_changed"]
        return out
    if len(points) < MIN_POINTS_TO_FIT:
        out["reason"] = {
            lang: text.format(n=MIN_POINTS_TO_FIT, k=len(points))
            for lang, text in REASONS["too_few_points"].items()
        }
        return out

    intercept, slope = _fit_line(points)
    if slope <= 1e-9:
        out["reason"] = REASONS["no_trend"]
        return out

    # How well the line describes the points it was fitted to.
    residuals = [
        abs(100 * _expit(intercept + slope * y) - s) for y, s in points
    ]
    out["fit"] = {
        "method": "OLS on log-odds, ceiling fixed at 100%",
        "slope_per_year_logit": round(slope, 4),
        "max_residual_pp": round(max(residuals), 2),
        "points_used": len(points),
    }

    crossings: dict[str, dict] = {}
    for threshold in (50, 75, 90, 95):
        year = _year_for_threshold(intercept, slope, threshold)
        if year is None:
            continue
        if threshold >= EVERYWHERE_THRESHOLD and year - last_year > HORIZON_YEARS:
            crossings[f"{threshold}"] = {
                "year": round(year, 1),
                "beyond_horizon": True,
                "note": f"past {HORIZON_YEARS} years beyond the last measurement",
            }
            continue
        low, high = _bootstrap_ci(points, threshold)
        crossings[f"{threshold}"] = {
            "year": round(year, 1),
            "ci90": [low, high],
            "beyond_measurement": year > as_of_year,
            # The interval comes from perturbing the anchors, so it does not
            # cover the risk that the trend bends — the main risk there is.
            "ci_caveat": "residual bootstrap: covers measurement noise, not a change of trend",
        }
    out["crossings"] = crossings

    everywhere = crossings.get(str(int(EVERYWHERE_THRESHOLD)))
    out["everywhere"] = {
        "threshold": EVERYWHERE_THRESHOLD,
        "year": everywhere.get("year") if everywhere else None,
        "ci90": everywhere.get("ci90") if everywhere else None,
        "beyond_horizon": bool(everywhere and everywhere.get("beyond_horizon")),
        "already": last_share >= EVERYWHERE_THRESHOLD,
    }
    # Model value for the current year, labelled as an estimate, never as a
    # measurement: the last anchor is a year old by construction.
    out["model_now"] = {
        "year": as_of_year,
        "share": _share_at(intercept, slope, as_of_year),
        "is_estimate": True,
    }
    return out


def build(as_of_year: int = 2026) -> dict:
    """Every sphere, plus the summary a reader actually asks for."""
    spheres = [fit_sphere(entry, as_of_year) for entry in ANCHORS]
    fitted = [s for s in spheres if s.get("everywhere", {}).get("year")]

    dated = [
        (s["sphere"], s["everywhere"]["year"]) for s in fitted
        if not s["everywhere"]["beyond_horizon"]
    ]
    dates = sorted(year for _, year in dated)

    # No pooled date. The first version of this function returned the median of
    # the per-sphere dates, and with education at 2025 and business at 2039 the
    # median was 2026 — a number that describes nothing and would have been the
    # one figure everybody quoted. Spheres are at different stages by a factor of
    # fourteen in years, so the honest summary is the spread and the count.
    pooled = None
    if dates:
        already = [name for name, _ in dated if _ <= as_of_year]
        pooled = {
            "earliest": min(dates),
            "latest": max(dates),
            "spheres_fitted": len(dated),
            "already_above_threshold": already,
            "no_single_date": True,
            "why": (
                "the spheres are at different stages by more than a decade; "
                "any single year would describe none of them"
            ),
        }

    return {
        "methodology": {
            "version": "0.1.0",
            "question": METHOD_TEXT["question"]["en"],
            "model": METHOD_TEXT["model"]["en"],
            "text": METHOD_TEXT,
            "everywhere_threshold": EVERYWHERE_THRESHOLD,
            "horizon_years": HORIZON_YEARS,
            # Keyed, so a test can name the claim it is checking instead of
            # matching a substring of prose that may be reworded.
            "not_claimed": NOT_CLAIMED,
            "not_claimed_order": ["surveyed_not_activity", "structural_non_users", "no_pooling"],
        },
        "spheres": spheres,
        "pooled": pooled,
        "as_of_year": as_of_year,
    }
