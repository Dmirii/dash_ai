# -*- coding: utf-8 -*-
"""Machine-readable surface: llms.txt, sitemap.xml and per-language Markdown.

GitHub Pages cannot run a server, so these files are generated from the same
payload the UI reads and committed next to it. Their purpose is to make the
index citable and ingestible by search and AI crawlers without JavaScript.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

from . import config, index as index_mod

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "site" / "public"
DATA = PUBLIC / "data"

# The canonical home. GitHub Pages answers on both the custom domain and
# /dash_ai/, and every machine-readable file must point at the first one.
SITE = "https://aidx.space"
SITE_MIRROR = "https://dmirii.github.io/dash_ai"
LANGS = {"ru": "Русский", "en": "English", "zh": "中文"}


def _load(name: str) -> dict:
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _first_month(metric_id: str) -> str | None:
    """First month a series actually has data for; None when the series is empty."""
    from . import store

    values = store.load(metric_id)
    return min(values) if values else None


def _fmt(value: float | None, digits: int = 1) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def build() -> list[pathlib.Path]:
    index = _load("index.json")
    meta = _load("meta.json")
    events = _load("events.json").get("events", [])
    forecast = _load("forecast.json")
    summary = index.get("summary") or {}
    pillars = index.get("pillars") or {}
    written: list[pathlib.Path] = []

    def write(name: str, text: str) -> None:
        path = PUBLIC / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)

    # ---------------------------------------------------------------- llms.txt
    lines = [
        "# AIDX — индекс развития и внедрения ИИ",
        "",
        "> Открытый месячный индекс того, насколько искусственный интеллект вошёл в жизнь:",
        "> три слоя (внимание, внедрение, инновации), рыночный контекст (биткойн,",
        "> доллар/рубль, чипы, память) и таймлайн событий. Данные собираются из открытых",
        "> источников и пересчитываются ежедневно в GitHub Actions.",
        "",
        f"Текущее значение: AIDX = {_fmt(summary.get('value'))} / 100 на {summary.get('date', '—')}.",
        f"Методика: версия {config.METHODOLOGY_VERSION}. Лицензия данных: CC BY 4.0.",
        "",
        "## Языки",
        "",
        f"- [Русский]({SITE}/ru/)",
        f"- [English]({SITE}/en/)",
        f"- [中文]({SITE}/zh/)",
        "",
        "## Данные (машиночитаемые, стабильные пути)",
        "",
    ]
    for name, desc in [
        ("index.json", "сводный индекс, вклады слоёв и компонентов по месяцам"),
        ("meta.json", "реестр метрик, источники, свежесть, параметры нормализации"),
        ("components.json", "сырые месячные ряды компонентов индекса"),
        ("market.json", "рыночный контекст: BTC, USD/RUB, чипы, память"),
        ("methods.json", "ансамбль методик: пять взвешиваний и разброс между ними"),
        ("regional.json", "региональный срез слоя внимания (мир/США/Россия/Китай) и контроль"),
        ("matrix.json", "матрица корреляций по приростам и скан лагов"),
        ("correlations.json", "корреляции с рынком и лаги"),
        ("forecast.json", "тренд и бэктест против random walk"),
        ("events.json", "события с датами, категориями, z-оценкой и ссылками"),
    ]:
        lines.append(f"- [{name}]({SITE}/data/{name}) — {desc}")
    lines += [
        "",
        "## Слои индекса",
        "",
    ]
    for pid, pillar in pillars.items():
        weight = pillar.get("weight", 0)
        value = summary.get("pillars", {}).get(pid)
        lines.append(f"- {pillar.get('label', {}).get('ru', pid)} — вес {weight:.2f}, значение {_fmt(value)}")
    if forecast.get("available"):
        band = forecast.get("points") or []
        bt = forecast.get("backtest") or {}
        lines += [
            "",
            "## Прогноз на 3 месяца",
            "",
            f"Тренд {_fmt(forecast.get('trend_per_month'), 2)} пункта в месяц от значения "
            f"{_fmt(summary.get('value'))}; интервал расширен на ошибку бэктеста, потому что "
            f"тренд {'обходит' if bt.get('beats_random_walk') else 'не обходит'} случайное блуждание.",
            "",
        ]
        for point in band:
            lines.append(
                f"- {point['date'][:7]}: {_fmt(point.get('value'), 1)} "
                f"(интервал {_fmt(point.get('low'), 1)}–{_fmt(point.get('high'), 1)})"
            )
        lines += [
            "",
            f"Бэктест: MAE тренда {_fmt(bt.get('mae_trend'))} против случайного блуждания "
            f"{_fmt(bt.get('mae_random_walk'))} на {bt.get('points', 0)} шагах. "
            "Это не предсказание будущего: при таком бэктесте значение — продолжение уровня, а не обещание.",
        ]

    lines += [
        "",
        "## Как считать",
        "",
        config.NORMALIZATION["note"],
        "",
        "## Ограничения",
        "",
        "Корреляция не равна причинности; ряды нестационарны; месячное разрешение",
        "скрывает внутримесячные шоки; GDELT и Hugging Face дают выборочные оценки;",
        "цены не входят в индекс намеренно. Подробнее: [методика](" + SITE + "/methodology.md).",
        "",
        "## Optional",
        "",
        f"- [llms-full.txt]({SITE}/llms-full.txt) — расширенная версия с рядами и событиями",
        f"- [data/manifest.json]({SITE}/data/manifest.json) — манифест: все файлы, их "
        f"назначение и дата обновления",
        f"- [methodology.md]({SITE}/methodology.md) — как считается индекс",
        f"- [widget.js]({SITE}/widget.js) — виджет для сторонних сайтов, "
        f"пример: [embed-example.html]({SITE}/embed-example.html)",
        f"- [Репозиторий](https://github.com/Dmirii/dash_ai)",
    ]
    write("llms.txt", "\n".join(lines) + "\n")

    # ----------------------------------------------------------- llms-full.txt
    detail = [
        "# AIDX — полное описание для машинного чтения",
        "",
        f"Сгенерировано: {meta.get('generated_at', '—')}. Версия методики: {config.METHODOLOGY_VERSION}.",
        "",
        "## Значение и слои",
        "",
        f"- AIDX: {_fmt(summary.get('value'))} / 100 ({summary.get('date', '—')})",
        f"- процентиль истории: {summary.get('percentile', '—')}%",
        f"- изменение к прошлому месяцу: {_fmt(summary.get('mom_change'))}",
        f"- изменение к прошлому году: {_fmt(summary.get('yoy_change'))}",
        "",
    ]
    for pid, pillar in pillars.items():
        detail.append(f"### {pillar.get('label', {}).get('ru', pid)} (вес {pillar.get('weight', 0):.2f})")
        detail.append(f"значение: {_fmt(summary.get('pillars', {}).get(pid))}")
        for mid, weight in pillar.get("metrics", {}).items():
            label = meta.get("metrics", {}).get(mid, {}).get("label", {}).get("ru", mid)
            source = meta.get("metrics", {}).get(mid, {}).get("source", "")
            detail.append(f"- {label} — вес {weight:.2f}, источник: {source}")
        detail.append("")

    detail += ["## Ряд индекса (последние 24 месяца)", "", "месяц, значение"]
    for row in index.get("series", [])[-24:]:
        detail.append(f"- {row['date'][:7]}, {_fmt(row.get('value'), 2)}")

    if forecast.get("available"):
        detail += [
            "",
            "## Прогноз",
            "",
            f"метод: {forecast.get('method')}",
            f"бэктест: MAE тренда {forecast.get('backtest', {}).get('mae_trend')} против "
            f"random walk {forecast.get('backtest', {}).get('mae_random_walk')} "
            f"(лучше random walk: {'да' if forecast.get('backtest', {}).get('beats_random_walk') else 'нет'})",
        ]
        for point in forecast.get("points", []):
            detail.append(
                f"- {point['date'][:7]}: {point['value']} "
                f"(интервал с учётом бэктеста: {point['low']}–{point['high']})"
            )
        detail += [
            "",
            "Интервал намеренно шире, чем разброс остатков тренда: он включает ошибку, "
            "которую модель допустила в бэктесте. Сужение интервала до тренда давало бы "
            "ложную уверенность ровно в тех случаях, когда тренд проигрывает.",
        ]

    detail += ["", "## События", ""]
    for event in events:
        title = (event.get("title") or {}).get("ru", "")
        detail.append(f"- {event['date']} [{event.get('category')}] {title} — {event.get('source')}")

    detail += [
        "",
        "## Лицензия и цитирование",
        "",
        "Данные: CC BY 4.0, ссылка на https://github.com/Dmirii/dash_ai. ",
        "При использовании укажите версию методики и дату генерации.",
    ]
    write("llms-full.txt", "\n".join(detail) + "\n")

    # ---------------------------------------------------------- data/manifest.json
    # A crawler that finds one file should not have to guess the rest. This is the
    # entry point llms.txt points at: what exists, what it means, when it changed.
    datasets = [
        ("index.json", "index", "Сводный индекс, ряд по месяцам и последнее значение", "Composite index, monthly series and the latest value", "综合指数、月度序列与最新值"),
        ("forecast.json", "forecast", "Прогноз на три месяца с интервалами и бэктестом", "Three-month forecast with intervals and backtest", "三个月预测、区间与回测"),
        ("components.json", "components", "Сырые ряды по каждой метрике", "Raw series for every metric", "各项指标的原始序列"),
        ("market.json", "market", "Рыночный контекст: биткойн, курс, акции", "Market context: bitcoin, FX, equities", "市场背景：比特币、汇率、股票"),
        ("events.json", "events", "Таймлайн событий с источниками", "Event timeline with sources", "带来源的事件时间线"),
        ("meta.json", "meta", "Источники, веса и описание методики", "Sources, weights and methodology", "来源、权重与方法说明"),
    ]
    manifest = {
        "name": "AIDX — open AI development and adoption index",
        "description": {
            "ru": "Открытый индекс того, насколько ИИ вошёл в жизнь: внимание, внедрение, инновации. Считается из открытых источников, обновляется ежедневно.",
            "en": "An open index of how far AI has entered daily life: attention, adoption, innovation. Computed from open sources, updated daily.",
            "zh": "衡量人工智能融入生活程度的开放指数：关注度、普及度、创新。由公开数据源计算，每日更新。",
        },
        "homepage": f"{SITE}/",
        "languages": list(LANGS),
        "methodology_version": config.METHODOLOGY_VERSION,
        "license": "CC BY 4.0",
        "attribution": "AIDX — aidx.space, CC BY 4.0",
        "generated_at": meta.get("generated_at"),
        "headline": {
            "date": summary.get("date"),
            "value": summary.get("value"),
            "provisional": (summary.get("provisional") or {}).get("value"),
        },
        "datasets": [
            {
                "path": f"data/{name}",
                "url": f"{SITE}/data/{name}",
                "id": key,
                "description": {"ru": ru, "en": en, "zh": zh},
            }
            for name, key, ru, en, zh in datasets
        ],
        "text": [
            {"path": "llms.txt", "url": f"{SITE}/llms.txt", "description": "short machine brief"},
            {"path": "llms-full.txt", "url": f"{SITE}/llms-full.txt", "description": "full machine brief with series and events"},
            {"path": "forecast.jsonld", "url": f"{SITE}/forecast.jsonld", "description": "schema.org Dataset"},
            {"path": "methodology.md", "url": f"{SITE}/methodology.md", "description": "how the index is computed"},
        ],
        "widget": {"script": f"{SITE}/widget.js", "example": f"{SITE}/embed-example.html"},
        # A short series is not a small series: say how far back each one goes,
        # so a reader can see that "innovation" rests on a single month.
        "coverage": [
            {
                "id": mid,
                "points": info.get("freshness", {}).get("points"),
                "from": _first_month(mid),
                "to": info.get("freshness", {}).get("last"),
                "pillar": info.get("pillar"),
                "source": info.get("source"),
                "sampled": bool(info.get("sampled")),
            }
            for mid, info in (meta.get("metrics") or {}).items()
        ],
        "sitemap": f"{SITE}/sitemap.xml",
    }
    write("data/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

    # ---------------------------------------------------------- methodology.md
    # A single page that explains the number, so that "verified" means something
    # to a reader who never opens the repository.
    pillar_rows = []
    for pid, pillar in pillars.items():
        for mid, weight in pillar.get("metrics", {}).items():
            info = meta.get("metrics", {}).get(mid, {})
            label = (info.get("label") or {}).get("ru", mid)
            source = info.get("source") or "—"
            pillar_rows.append(
                f"| {pillar.get('label', {}).get('ru', pid)} | {label} | {weight:.2f} "
                f"| {pillar.get('weight', 0):.2f} | {source} |"
            )
    note = (index.get("normalization") or {}).get("note", "")
    method = [
        f"# Методика AIDX {config.METHODOLOGY_VERSION}",
        "",
        "Индекс отвечает на один вопрос: насколько ИИ уже вошёл в жизнь, по сравнению "
        "с собственной историей каждого источника. Он не измеряет пользу или вред ИИ "
        "и не сравнивает страны.",
        "",
        "## Что складывается",
        "",
        "| слой | метрика | вес метрики | вес слоя | источник |",
        "| --- | --- | --- | --- | --- |",
        *pillar_rows,
        "",
        "Вес метрики действует внутри слоя, вес слоя — между слоями. Пустой слой не "
        "участвует, а веса доступных слоёв перенормируются: поэтому значение не равно "
        "жёсткой сумме 0.3/0.4/0.3, пока слой не собран.",
        "",
        "## Как считается",
        "",
        "1. Каждый ряд приводится к 0–100 робастной min-max нормализацией по 5-му и "
        "95-му процентилям его собственной истории: 100 означает «на историческом "
        "максимуме», а не «лучше всех».",
        "2. Метрики складываются в слой по своим весам, слои — в итог.",
        "3. Итог — средневзвешенное значение по доступным слоям, округлённое до 0.1.",
        "",
        f"Формула нормализации: {note}",
        "",
        "## Что индекс не делает",
        "",
        "- не ранжирует страны и компании;",
        "- не предсказывает будущее: прогноз публикуется отдельно и честно "
        "сообщает, что не лучше случайного блуждания, пока это так;",
        "- не скрывает пробелы: месяц, где не все источники отдали данные, "
        "помечается как предварительный, а не становится главным значением;",
        "- не сглаживает: ряд месячный, вклад каждого слоя показан в разбивке.",
        "",
        "## Проверяемость",
        "",
        "- исходные ряды: [/data/components.json](/data/components.json);",
        "- итог и последнее значение: [/data/index.json](/data/index.json);",
        "- прогноз, интервалы и бэктест: [/data/forecast.json](/data/forecast.json) "
        "и [/ru/forecast.md](/ru/forecast.md);",
        "- описание для машин: [/llms-full.txt](/llms-full.txt) и "
        "[/data/manifest.json](/data/manifest.json);",
        "- код и история: https://github.com/Dmirii/dash_ai.",
        "",
        "## Лицензия",
        "",
        f"Данные — CC BY 4.0, ссылка на {SITE}. При использовании укажите версию "
        f"методики ({config.METHODOLOGY_VERSION}) и дату генерации.",
        "",
    ]
    write("methodology.md", "\n".join(method))

    # ------------------------------------------------------------- sitemap.xml
    today = dt.date.today().isoformat()
    urls = []
    for lang in ["", "ru", "en", "zh"]:
        loc = f"{SITE}/{lang + '/' if lang else ''}"
        alternates = "".join(
            f'    <xhtml:link rel="alternate" hreflang="{code}" href="{SITE}/{code}/"/>\n'
            for code in LANGS
        )
        alternates += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/"/>\n'
        urls.append(
            f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>daily</changefreq>\n    <priority>1.0</priority>\n{alternates}  </url>"
        )
    for lang in LANGS:
        urls.append(
            f"  <url>\n    <loc>{SITE}/{lang}/forecast.md</loc>\n    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>daily</changefreq>\n    <priority>0.8</priority>\n  </url>"
        )
    for name in [
        "llms.txt",
        "llms-full.txt",
        "forecast.jsonld",
        "embed-example.html",
        "methodology.md",
        "data/manifest.json",
    ]:
        urls.append(f"  <url>\n    <loc>{SITE}/{name}</loc>\n    <lastmod>{today}</lastmod>\n  </url>")
    write(
        "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(urls)
        + "\n</urlset>\n",
    )

    # -------------------------------------------------------- markdown mirrors
    # Every visible string per language: the same Russian footer on a Chinese page
    # is a half-translated document, which is worse than no page at all.
    titles = {
        "ru": (
            "AIDX — индекс развития и внедрения ИИ",
            "Текущее значение",
            "Слои",
            "Последние события",
            "Данные",
            "вес",
            "Методика",
            "лицензия",
        ),
        "en": (
            "AIDX — AI development and adoption index",
            "Current value",
            "Layers",
            "Recent events",
            "Data",
            "weight",
            "Methodology",
            "licence",
        ),
        "zh": (
            "AIDX — 人工智能发展与普及指数",
            "当前数值",
            "各层",
            "近期事件",
            "数据",
            "权重",
            "方法版本",
            "许可",
        ),
    }
    for lang, (
        title,
        label_value,
        label_layers,
        label_events,
        label_data,
        label_weight,
        label_footer,
        label_license,
    ) in titles.items():
        block = [
            f"# {title}",
            "",
            f"{label_value}: **{_fmt(summary.get('value'))} / 100** ({summary.get('date', '—')}).",
            "",
            f"{label_layers}:",
            "",
        ]
        for pid, pillar in pillars.items():
            name = (pillar.get("label") or {}).get(lang) or (pillar.get("label") or {}).get("en", pid)
            block.append(f"- {name}: {_fmt(summary.get('pillars', {}).get(pid))} ({label_weight} {pillar.get('weight', 0):.2f})")
        block += ["", f"{label_events}:", ""]
        for event in list(reversed(events))[:10]:
            name = (event.get("title") or {}).get(lang) or (event.get("title") or {}).get("en", "")
            block.append(f"- {event['date']} — {name}")
        block += [
            "",
            f"{label_data}: [index.json]({SITE}/data/index.json), "
            f"[meta.json]({SITE}/data/meta.json), [events.json]({SITE}/data/events.json), "
            f"[llms.txt]({SITE}/llms.txt).",
            "",
            f"{label_footer} {config.METHODOLOGY_VERSION}, {label_license} CC BY 4.0.",
        ]
        write(f"{lang}/index.md", "\n".join(block) + "\n")

    # ------------------------------------------------------ forecast.md (JSON twin)
    # One stable, crawlable page per language is what a search engine indexes;
    # /data/forecast.json is what an agent reads. The two must not drift, so both
    # come from this function and the JSON carries the same date as the page.
    if forecast.get("available"):
        for lang in LANGS:
            write(f"{lang}/forecast.md", _forecast_markdown(lang, index, forecast, events, meta))

    write("forecast.jsonld", json.dumps(_forecast_jsonld(index, forecast, events), ensure_ascii=False, indent=2) + "\n")

    return written


FORECAST_TITLES = {
    "ru": {
        "title": "AIDX — прогноз индекса внедрения ИИ на 3 месяца",
        "intro": "Тренд и интервал, посчитанные из того же ряда, что и сам индекс. Цифры обновляются ежедневно.",
        "current": "Текущее значение",
        "trend": "тренд, пунктов в месяц",
        "table": "Прогноз по месяцам",
        "month": "месяц",
        "value": "значение",
        "low": "нижняя граница",
        "high": "верхняя граница",
        "backtest": "Проверка на прошлом",
        "mae": "средняя ошибка тренда",
        "mae_rw": "средняя ошибка случайного блуждания",
        "beats": "тренд лучше случайного блуждания",
        "loses": "тренд не лучше случайного блуждания",
        "how": "Как это читать",
        "how_body": (
            "Интервал расширен на ошибку, которую модель допустила в бэктесте. "
            "Пока тренд не обходит случайное блуждание, число — это продолжение текущего "
            "уровня с честной неопределённостью, а не предсказание."
        ),
        "events": "События, которые могут сдвинуть индекс",
        "machine": "описание для машин",
        "footer": "Методика",
        "license": "данные CC BY 4.0",
        "generated": "сгенерировано",
        "data": "Данные",
        "yes": "да",
        "no": "нет",
    },
    "en": {
        "title": "AIDX — 3-month forecast of the AI adoption index",
        "intro": "Trend and interval computed from the same series as the index itself. Updated daily.",
        "current": "Current value",
        "trend": "trend, points per month",
        "table": "Month by month",
        "month": "month",
        "value": "value",
        "low": "lower bound",
        "high": "upper bound",
        "backtest": "Backtest",
        "mae": "mean error of the trend",
        "mae_rw": "mean error of a random walk",
        "beats": "the trend beats a random walk",
        "loses": "the trend does not beat a random walk",
        "how": "How to read it",
        "how_body": (
            "The interval is widened by the error the model made in the backtest. "
            "While the trend does not beat a random walk, the number is a continuation "
            "of the current level with honest uncertainty, not a prediction."
        ),
        "events": "Events that can move the index",
        "machine": "machine-readable description",
        "footer": "Methodology",
        "license": "data CC BY 4.0",
        "generated": "generated",
        "data": "Data",
        "yes": "yes",
        "no": "no",
    },
    "zh": {
        "title": "AIDX — 人工智能普及指数三个月预测",
        "intro": "趋势与区间来自与指数本身相同的数据列，每日更新。",
        "current": "当前数值",
        "trend": "趋势，每月点数",
        "table": "逐月预测",
        "month": "月份",
        "value": "数值",
        "low": "下界",
        "high": "上界",
        "backtest": "历史检验",
        "mae": "趋势的平均误差",
        "mae_rw": "随机漫步的平均误差",
        "beats": "趋势优于随机漫步",
        "loses": "趋势未能优于随机漫步",
        "how": "如何解读",
        "how_body": (
            "区间已按历史检验中的误差放宽。在趋势未能优于随机漫步之前，"
            "该数值是对当前水平的延续与诚实的不确定性，而不是预言。"
        ),
        "events": "可能推动指数的事件",
        "machine": "面向机器的说明",
        "footer": "方法版本",
        "license": "数据 CC BY 4.0",
        "generated": "生成时间",
        "data": "数据",
        "yes": "是",
        "no": "否",
    },
}


def _forecast_markdown(lang: str, index: dict, forecast: dict, events: list[dict], meta: dict) -> str:
    t = FORECAST_TITLES[lang]
    summary = index.get("summary") or {}
    bt = forecast.get("backtest") or {}
    lines = [
        f"# {t['title']}",
        "",
        t["intro"],
        "",
        f"- {t['current']}: **{_fmt(summary.get('value'))} / 100** ({summary.get('date', '—')})",
        f"- {t['trend']}: {_fmt(forecast.get('trend_per_month'), 2)}",
        "",
        f"## {t['table']}",
        "",
        f"| {t['month']} | {t['value']} | {t['low']} | {t['high']} |",
        "| --- | --- | --- | --- |",
    ]
    for point in forecast.get("points", []):
        lines.append(
            f"| {point['date'][:7]} | {_fmt(point.get('value'))} | "
            f"{_fmt(point.get('low'))} | {_fmt(point.get('high'))} |"
        )
    lines += [
        "",
        f"## {t['backtest']}",
        "",
        f"- {t['mae']}: {_fmt(bt.get('mae_trend'))}",
        f"- {t['mae_rw']}: {_fmt(bt.get('mae_random_walk'))}",
        f"- {t['beats'] if bt.get('beats_random_walk') else t['loses']} (`{t['yes'] if bt.get('beats_random_walk') else t['no']}`)",
        "",
        f"## {t['how']}",
        "",
        t["how_body"],
        "",
        f"## {t['events']}",
        "",
    ]
    for event in list(reversed(events))[:8]:
        title = (event.get("title") or {}).get(lang) or (event.get("title") or {}).get("en", "")
        lines.append(f"- {event['date']} [{event.get('category')}] {title} — {event.get('source')}")
    lines += [
        "",
        f"## {t['data']}",
        "",
        f"- [{SITE}/data/forecast.json]({SITE}/data/forecast.json) — {t['table']} + {t['backtest']}",
        f"- [{SITE}/data/index.json]({SITE}/data/index.json) — {t['current']}",
        f"- [{SITE}/llms.txt]({SITE}/llms.txt) — {t['machine']}",
        "",
        f"{t['footer']} {config.METHODOLOGY_VERSION}, {t['license']}, "
        f"{t['generated']} {meta.get('generated_at', '—')}.",
    ]
    return "\n".join(lines) + "\n"


def _forecast_jsonld(index: dict, forecast: dict, events: list[dict]) -> dict:
    summary = index.get("summary") or {}
    bt = forecast.get("backtest") or {}
    return {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "AIDX 3-month forecast",
        "description": (
            "Monthly 3-month projection of the AIDX index with an interval widened by "
            "the backtest error, plus the backtest against a random walk."
        ),
        "url": f"{SITE}/forecast.jsonld",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@type": "Organization", "name": "AIDX", "url": SITE},
        "isAccessibleForFree": True,
        "temporalCoverage": f"{summary.get('date', '')[:7]}/{forecast['points'][-1]['date'][:7]}" if forecast.get("points") else None,
        "variableMeasured": [
            {"@type": "PropertyValue", "name": "AIDX index", "value": summary.get("value")},
            {"@type": "PropertyValue", "name": "trend per month", "value": forecast.get("trend_per_month")},
            {"@type": "PropertyValue", "name": "MAE trend", "value": bt.get("mae_trend")},
            {"@type": "PropertyValue", "name": "MAE random walk", "value": bt.get("mae_random_walk")},
        ],
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": "application/json",
                "contentUrl": f"{SITE}/data/forecast.json",
            }
        ],
        "citation": [{"@type": "CreativeWork", "name": (e.get("title") or {}).get("en", ""), "url": e.get("source")} for e in list(reversed(events))[:5]],
    }


if __name__ == "__main__":
    for path in build():
        print(f"wrote {path.relative_to(path.parents[2])}")
