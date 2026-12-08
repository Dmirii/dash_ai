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
        "цены не входят в индекс намеренно. Подробнее: [методика](" + SITE + "/ru/#method).",
        "",
        "## Optional",
        "",
        f"- [llms-full.txt]({SITE}/llms-full.txt) — расширенная версия с рядами и событиями",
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
            detail.append(f"- {point['date'][:7]}: {point['value']} (80%: {point['low']}–{point['high']})")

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
    for name in ["llms.txt", "llms-full.txt"]:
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
    titles = {
        "ru": ("AIDX — индекс развития и внедрения ИИ", "Текущее значение", "Слои", "Последние события", "Данные"),
        "en": ("AIDX — AI development and adoption index", "Current value", "Layers", "Recent events", "Data"),
        "zh": ("AIDX — 人工智能发展与普及指数", "当前数值", "各层", "近期事件", "数据"),
    }
    for lang, (title, label_value, label_layers, label_events, label_data) in titles.items():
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
            block.append(f"- {name}: {_fmt(summary.get('pillars', {}).get(pid))} (вес/weight {pillar.get('weight', 0):.2f})")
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
            f"Методика {config.METHODOLOGY_VERSION}, лицензия CC BY 4.0.",
        ]
        write(f"{lang}/index.md", "\n".join(block) + "\n")

    return written


if __name__ == "__main__":
    for path in build():
        print(f"wrote {path.relative_to(path.parents[2])}")
