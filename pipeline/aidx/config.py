# -*- coding: utf-8 -*-
"""Metric registry, pillars, weights and methodology constants.

Everything that shapes the index lives here, so the UI can show exactly what
it is made of and a reviewer can diff one file to see a methodology change.
"""
from __future__ import annotations

METHODOLOGY_VERSION = "0.2.0"

# Full history start for attention-like sources.
HISTORY_START = "2015-01-01"
# The composite's monthly reference window starts here; package-download data
# begins in this period, while earlier attention history remains contextual.
COMPOSITE_START = "2020-01-01"

# A series cannot describe its own history from six points. Percentiles taken
# over a few months turn that series into a 0–100 spread of noise, and it then
# moves the index as if it were as well-measured as one with ten years behind it.
# `pypi_transformers` had 6 points and shifted October 2026 by 14 index points.
MIN_SERIES_POINTS = 24

# Count percentile anchors from a series' first non-zero month. Before a package
# exists its downloads are 0, so 2019 is not a low point of npm openai — it is a
# period in which npm openai did not exist. Including those months pulled the
# 5th-percentile anchor to zero and made every later month look like a record.
ZERO_MEANS_ABSENT = True

# `attention.wikipedia_ai` is a *derived* series: the sum of these three. Keeping
# it derived means it can never drift from its parts again — a failed project used
# to be skipped, so the "total" silently dropped a whole language.
WIKIPEDIA_ARTICLES = [
    ("attention.wikipedia_en", "en.wikipedia", "Artificial_intelligence"),
    ("attention.wikipedia_ru", "ru.wikipedia", "Искусственный_интеллект"),
    ("attention.wikipedia_zh", "zh.wikipedia", "人工智能"),
]
WIKIPEDIA_COMBINED = "attention.wikipedia_ai"

# --- metrics -------------------------------------------------------------
# id -> human metadata. `format` tells the UI how to render the value.
METRICS: dict[str, dict] = {
    "attention.ai_news": {
        "pillar": "attention",
        "unit": "articles_world",
        "format": "int",
        "label": {
            "ru": "Упоминания ИИ в мировых новостях",
            "en": "AI mentions in world news",
            "zh": "全球新闻中的人工智能提及量",
        },
        "source": "GDELT 2.0 Doc API",
        "source_url": "https://api.gdeltproject.org/api/v2/doc/doc",
    },
    "attention.wikipedia_ai": {
        "pillar": "attention",
        "unit": "views",
        "format": "int",
        "label": {
            "ru": "Просмотры статей об ИИ (en+ru+zh)",
            "en": "AI article views (en+ru+zh)",
            "zh": "人工智能条目浏览量（英+俄+中）",
        },
        "source": "Wikimedia Pageviews API",
        "source_url": "https://wikimedia.org/api/rest_v1/#/",
    },
    "attention.wikipedia_en": {
        "pillar": "attention",
        "unit": "views",
        "format": "int",
        "label": {
            "ru": "Просмотры статьи «Artificial intelligence» (en)",
            "en": "Views of “Artificial intelligence” (en)",
            "zh": "“Artificial intelligence” 条目浏览量（英）",
        },
        "source": "Wikimedia Pageviews API",
        "source_url": "https://wikimedia.org/api/rest_v1/#/",
    },
    "attention.wikipedia_ru": {
        "pillar": "attention",
        "unit": "views",
        "format": "int",
        "label": {
            "ru": "Просмотры статьи «Искусственный интеллект» (ru)",
            "en": "Views of “Artificial intelligence” (ru)",
            "zh": "“人工智能” 条目浏览量（俄）",
        },
        "source": "Wikimedia Pageviews API",
        "source_url": "https://wikimedia.org/api/rest_v1/#/",
    },
    "attention.wikipedia_zh": {
        "pillar": "attention",
        "unit": "views",
        "format": "int",
        "label": {
            "ru": "Просмотры статьи «人工智能» (zh)",
            "en": "Views of “人工智能” (zh)",
            "zh": "“人工智能” 条目浏览量（中）",
        },
        "source": "Wikimedia Pageviews API",
        "source_url": "https://wikimedia.org/api/rest_v1/#/",
    },
    "attention.crypto_news": {
        "pillar": "attention",
        "unit": "articles_world",
        "format": "int",
        "label": {
            "ru": "Упоминания криптовалют в новостях",
            "en": "Crypto mentions in world news",
            "zh": "全球新闻中加密货币提及量",
        },
        "source": "GDELT 2.0 Doc API",
        "source_url": "https://api.gdeltproject.org/api/v2/doc/doc",
    },
    "adoption.npm_openai": {
        "pillar": "adoption",
        "unit": "downloads",
        "format": "int",
        "label": {
            "ru": "Скачивания npm-пакета openai",
            "en": "npm downloads: openai",
            "zh": "npm 包 openai 下载量",
        },
        "source": "npm registry downloads API",
        "source_url": "https://api.npmjs.org/downloads/range/",
    },
    "adoption.npm_langchain": {
        "pillar": "adoption",
        "unit": "downloads",
        "format": "int",
        "label": {
            "ru": "Скачивания npm-пакета langchain",
            "en": "npm downloads: langchain",
            "zh": "npm 包 langchain 下载量",
        },
        "source": "npm registry downloads API",
        "source_url": "https://api.npmjs.org/downloads/range/",
    },
    "adoption.pypi_transformers": {
        "pillar": "adoption",
        "unit": "downloads",
        "format": "int",
        "label": {
            "ru": "Скачивания PyPI-пакета transformers",
            "en": "PyPI downloads: transformers",
            "zh": "PyPI 包 transformers 下载量",
        },
        "source": "pypistats.org API",
        "source_url": "https://pypistats.org/api/",
    },
    # The collector counts models created in the last 24 h — a one-day sample, not
    # a cumulative stock. The id keeps its historical name; the label must not.
    "innovation.hf_models_cum": {
        "pillar": "innovation",
        "unit": "models/day",
        "format": "int",
        "label": {
            "ru": "Новые модели на Hugging Face в сутки",
            "en": "New Hugging Face models per day",
            "zh": "Hugging Face 每日新增模型",
        },
        "source": "Hugging Face Hub API",
        "source_url": "https://huggingface.co/api/models",
    },
    "research.ai_articles_year": {
        "pillar": "research",
        "unit": "works",
        "format": "int",
        "granularity": "year",
        "label": {
            "ru": "Научные работы по ИИ (OpenAlex, год)",
            "en": "AI research works (OpenAlex, yearly)",
            "zh": "人工智能研究论文数（OpenAlex，年度）",
        },
        "source": "OpenAlex API",
        "source_url": "https://api.openalex.org/works",
    },
    # --- market overlay: never inside the composite index ---
    "market.btc_usd": {
        "pillar": "market",
        "unit": "usd",
        "format": "usd",
        "label": {"ru": "Биткойн, USD", "en": "Bitcoin, USD", "zh": "比特币（美元）"},
        "source": "Binance public API",
        "source_url": "https://api.binance.com/api/v3/klines",
    },
    "market.usd_rub": {
        "pillar": "market",
        "unit": "rub",
        "format": "rub",
        "label": {
            "ru": "Доллар США / рубль (среднее за месяц, ЦБ РФ)",
            "en": "USD/RUB (monthly average, Bank of Russia)",
            "zh": "美元/卢布（月均，俄罗斯央行）",
        },
        "source": "Bank of Russia XML API",
        "source_url": "https://www.cbr.ru/scripts/XML_dynamic.asp",
    },
    "market.ai_chips": {
        "pillar": "market",
        "unit": "index",
        "format": "float",
        "label": {
            "ru": "Корзина акций чипмейкеров (100 = старт)",
            "en": "AI chipmakers basket (100 = start)",
            "zh": "芯片制造商股票篮子（100 = 起点）",
        },
        "source": "Yahoo Finance chart API",
        "source_url": "https://query1.finance.yahoo.com/v8/finance/chart/",
    },
    "market.memory_basket": {
        "pillar": "market",
        "unit": "index",
        "format": "float",
        "label": {
            "ru": "Акции производителей памяти (100 = старт)",
            "en": "Memory makers basket (100 = start)",
            "zh": "存储芯片厂商股票篮子（100 = 起点）",
        },
        "source": "Yahoo Finance chart API",
        "source_url": "https://query1.finance.yahoo.com/v8/finance/chart/",
    },
    "market.dram_contract": {
        "pillar": "market",
        "unit": "usd",
        "format": "usd",
        "granularity": "month",
        "manual": True,
        "label": {
            "ru": "Контрактная цена DRAM (курируемый ряд)",
            "en": "DRAM contract price (curated series)",
            "zh": "DRAM 合约价（人工整理）",
        },
        "source": "TrendForce / CFM public reports (manual)",
        "source_url": "https://www.trendforce.com/price",
    },
}

# --- pillars -------------------------------------------------------------
# Pillars of the composite index, with the metrics inside them and their weights.
# Two pillars, and the weights follow from the data rather than from taste.
#
# `innovation` is not here. Its only metric, `innovation.hf_models_cum`, has zero
# points and will have zero points for years: the collector stores a single
# running-month value, and `collect.run` drops the running month as partial. A
# 0.30 weight on an always-empty layer is not a small inaccuracy — it was
# silently renormalised away on every row, so the published weights never matched
# the arithmetic. The metric stays in METRICS so the source can be rebuilt; the
# layer returns when it has MIN_SERIES_POINTS of real history.
#
# Inside a pillar the metrics are weighted equally: nothing in the data says one
# npm package matters more than another, and the old 0.4/0.3/0.3 split was a
# preference dressed as a measurement.
PILLARS: dict[str, dict] = {
    "attention": {
        "label": {"ru": "Внимание", "en": "Attention", "zh": "关注度"},
        "weight": 0.4,
        "metrics": {"attention.ai_news": 0.5, "attention.wikipedia_ai": 0.5},
    },
    "adoption": {
        # The id stays stable for existing series/CSV consumers. The public label
        # names what the current data actually measures: package downloads as a
        # proxy for developer activity, not population or organisational use.
        "label": {
            "ru": "Прокси активности разработчиков",
            "en": "Developer activity proxy",
            "zh": "开发者活动代理指标",
        },
        # The score is a normalised signal, never a percentage of people or firms.
        "scale_note": {
            "ru": "100 = верхний p95-якорь нормированного ряда, не доля людей или организаций, использующих ИИ",
            "en": "100 = the upper p95 normalisation anchor, not a share of people or organisations using AI",
            "zh": "100 = 归一化序列的 p95 上界，不是使用 AI 的个人或组织比例",
        },
        "weight": 0.6,
        # `ecosystem` groups metrics that move together. Inside this layer the npm
        # pair is one signal, not two: weighting them as independent exaggerated
        # their share to 40% of the index.
        "metrics": {
            "adoption.npm_openai": 0.5,
            "adoption.npm_langchain": 0.5,
            "adoption.pypi_transformers": 0.5,
        },
        "ecosystem": {
            "adoption.npm_openai": "npm",
            "adoption.npm_langchain": "npm",
            "adoption.pypi_transformers": "pypi",
        },
    },
}

# Metrics present in the source registry but not used as independent inputs to
# the current composite. Keep the reason next to the method so the published
# calculation trace can explain exclusions without inferring them from ids.
EXCLUSION_REASONS: dict[str, dict] = {
    "attention.wikipedia_en": {
        "code": "aggregated_component",
        "related_metric": "attention.wikipedia_ai",
        "reason": {
            "ru": "Уже включена в сводную метрику Wikimedia (en+ru+zh); отдельно не считается, чтобы не удваивать просмотры.",
            "en": "Already included in the combined Wikimedia metric (en+ru+zh); not counted separately to avoid double-counting views.",
            "zh": "已计入 Wikimedia 汇总指标（英、俄、中）；不再单独计入，以免重复计算浏览量。",
        },
    },
    "attention.wikipedia_ru": {
        "code": "aggregated_component",
        "related_metric": "attention.wikipedia_ai",
        "reason": {
            "ru": "Уже включена в сводную метрику Wikimedia (en+ru+zh); отдельно не считается, чтобы не удваивать просмотры.",
            "en": "Already included in the combined Wikimedia metric (en+ru+zh); not counted separately to avoid double-counting views.",
            "zh": "已计入 Wikimedia 汇总指标（英、俄、中）；不再单独计入，以免重复计算浏览量。",
        },
    },
    "attention.wikipedia_zh": {
        "code": "aggregated_component",
        "related_metric": "attention.wikipedia_ai",
        "reason": {
            "ru": "Уже включена в сводную метрику Wikimedia (en+ru+zh); отдельно не считается, чтобы не удваивать просмотры.",
            "en": "Already included in the combined Wikimedia metric (en+ru+zh); not counted separately to avoid double-counting views.",
            "zh": "已计入 Wikimedia 汇总指标（英、俄、中）；不再单独计入，以免重复计算浏览量。",
        },
    },
    "attention.crypto_news": {
        "code": "control_series",
        "reason": {
            "ru": "Контрольный ряд для сравнения с динамикой ИИ; в композит AIDX не входит.",
            "en": "A control series for comparison with AI attention; not an input to the AIDX composite.",
            "zh": "用于与 AI 关注度比较的对照序列，不属于 AIDX 综合指数。",
        },
    },
    "innovation.hf_models_cum": {
        "code": "outside_current_composite",
        "reason": {
            "ru": "В текущем двухслойном композите нет слоя для этой метрики; сейчас ряд также не содержит точек, вес не назначен.",
            "en": "There is no layer for this metric in the current two-layer composite; its series also has no points, so no weight is allocated.",
            "zh": "当前双层综合指数不包含此指标；其序列目前也没有数据点，因此未分配权重。",
        },
    },
    "research.ai_articles_year": {
        "code": "research_context",
        "reason": {
            "ru": "Отдельный исследовательский ряд для контекста; в двух слоях AIDX он не участвует.",
            "en": "A separate research-context series; it is not part of either current AIDX layer.",
            "zh": "独立的研究背景序列，不属于 AIDX 当前的任一层。",
        },
    },
}

# How much of the number may come from one ecosystem.
#
# The usage-layer registry contains two npm packages and PyPI transformers.
# Downloads are a developer-activity proxy; the per-metric history threshold
# determines which candidates actually contribute in a given publication.
# Two npm packages' monthly growth moves together (r = 0.63, n = 44), and
# because metrics inside a layer weigh equally, they can dominate that layer.
#
# The cap is applied at the layer level by counting effective contributors, not
# metrics: correlated metrics in the same ecosystem count once. It is diagnostic
# before it is restrictive — the build reports the concentration, and only a
# figure above the cap is a defect worth changing weights for.
MAX_SINGLE_ECOSYSTEM_SHARE = 0.5

NORMALIZATION = {
    "method": "robust_minmax",
    "low_percentile": 5,
    "high_percentile": 95,
    "note": (
        "score = 100 * (x - p05) / (p95 - p05), clipped to [0, 100]; "
        "anchors are computed over each metric's aligned monthly history from "
        "the composite start to the latest available month. For download series, "
        "zero months before the first non-zero observation are omitted. A score "
        "of 100 is the top of that reference sample, not a percentage or a goal."
    ),
}
