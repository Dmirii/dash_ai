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

# Who answers for the number. An index with no author is not citable, and a
# crawler that finds a name, a profile and a contact treats the page as a source.
# The index has two dates and they answer different questions: the month the
# number describes, and the day the sources were last read.
COLLECTED = {"ru": "Данные собраны", "en": "Data collected", "zh": "数据采集于"}

AUTHOR = {
    "name": "Дмитрий Антонов",
    "role": "инженер-программист, автор методики",
    "email": "dimaa@dimaa.ru",
    "site": "https://dimaa.ru/contact.html",
    "telegram": "https://t.me/Dimaa_ru",
    "github": "https://github.com/Dmirii",
    "vk": "https://vk.com/dimaa_ru",
    "linkedin": "https://www.linkedin.com/in/dimaa-ru/",
}
LANGS = {"ru": "Русский", "en": "English", "zh": "中文"}


def _load(name: str) -> dict:
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _rfc822(month: str) -> str:
    """RSS wants RFC 822 dates; a monthly value is dated to its first day."""
    import email.utils
    import datetime as _dt

    try:
        stamp = _dt.datetime(int(month[:4]), int(month[5:7]), 1, tzinfo=_dt.timezone.utc)
    except (ValueError, IndexError):
        stamp = _dt.datetime.now(_dt.timezone.utc)
    return email.utils.format_datetime(stamp)


def _first_month(metric_id: str) -> str | None:
    """First month a series actually has data for; None when the series is empty."""
    from . import store

    values = store.load(metric_id)
    return min(values) if values else None


def _fmt(value: float | None, digits: int = 1) -> str:
    return "—" if value is None else f"{value:.{digits}f}"


def _position_sentence(summary: dict, lang: str) -> str:
    """Say what the number's position actually is, instead of a bare percentile.

    The page used to print "percentile 98.8 of its own history", which is true
    and useless: on a trending series the percentile saturates, and it was at or
    above the 95th in 18 of the last 24 months. It also encouraged the reading
    "99th percentile = at its maximum", which is false — one month was higher.

    The rare thing is proximity to the record, so that is what the sentence
    says, with the count behind it. Both halves come from index.json so a
    crawler and a reader get the same claim.
    """
    above = summary.get("months_above")
    total = summary.get("months_total")
    if above == 0:
        return {
            "ru": f"Это рекорд: выше текущего значения не было ни одного из {total} месяцев ряда.",
            "en": f"This is the record: no month in the {total}-month series is higher.",
            "zh": f"这是最高值：{total} 个月的序列中没有任何月份更高。",
        }[lang]
    if above == 1:
        return {
            "ru": f"Второй результат в истории: выше только один месяц из {total}, текущее значение "
                  "не рекорд.",
            "en": f"Second-best month on record: exactly one of {total} months is higher, so this "
                  "is not the high.",
            "zh": f"历史第二高：{total} 个月中只有一个月更高，因此这并非最高值。",
        }[lang]
    return {
        "ru": f"Выше текущего значения было {above} мес. из {total}; процентиль "
              f"{summary.get('percentile', '—')}.",
        "en": f"{above} of {total} months are higher; percentile "
              f"{summary.get('percentile', '—')}. The percentile reads high on any rising series, "
              "which is why the count is given next to it.",
        "zh": f"{total} 个月中有 {above} 个月更高；百分位 "
              f"{summary.get('percentile', '—')}。百分位在上升序列上总是很高，因此与计数并列给出。",
    }[lang]


def _adoption_line(sphere: dict) -> str:
    """One line per sphere for the crawler mirror: measured, then modelled."""
    last = sphere["last_observed"]
    e = sphere.get("everywhere") or {}
    if not e.get("year"):
        # The model now hands back the reason in three languages; take the one
        # the crawler mirror is written in instead of keeping a second copy of
        # the same translation here, where it drifts.
        reason = sphere.get("reason")
        why = reason.get("ru", "") if isinstance(reason, dict) else (reason or "")
        return f"{last['share']:.0f}% ({last['year']}); прогноз не строится — {why}"
    ci = e.get("ci90") or []
    ci_text = f", 90% интервал {ci[0]:.0f}–{ci[1]:.0f}" if len(ci) == 2 and ci[0] else ""
    if e.get("already"):
        return f"{last['share']:.0f}% ({last['year']}) — порог {e['threshold']:.0f}% уже пройден"
    if e.get("beyond_horizon"):
        return f"{last['share']:.0f}% ({last['year']}); {e['threshold']:.0f}% — за пределами горизонта {ci_text}"
    # 2026.4 rounds to 2026 and reads as "already reached". If the crossing is
    # within a year of the last measurement, say so in words instead of digits.
    if e["year"] - last["year"] < 0.5:
        return f"{last['share']:.0f}% ({last['year']}) — порог {e['threshold']:.0f}% в пределах года{ci_text}"
    return f"{last['share']:.0f}% ({last['year']}) → {e['threshold']:.0f}% около {e['year']:.0f}{ci_text}"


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

    # ------------------------------------------------- data/adoption.json
    # The question the index exists for — when does AI reach everywhere — needs
    # its own file, because it is not derived from the monthly series: it is
    # built from external surveys with their own populations and questions.
    # Written first so every mirror below can quote the same numbers.
    from . import adoption_model

    adoption = adoption_model.build(as_of_year=dt.date.today().year)
    # Compact rather than indented: the payload is read by the page and by
    # crawlers, and pretty-printing one record per line made the adoption data
    # the largest file on a data endpoint where nobody reads the raw bytes.
    write("data/adoption.json", json.dumps(adoption, ensure_ascii=False, separators=(",", ":")) + "\n")


    # ---------------------------------------------------------------- llms.txt
    lines = [
        "# AIDX — индекс внимания и применения ИИ",
        "",
        "> Открытый месячный индекс того, насколько искусственный интеллект вошёл в жизнь:",
        "> два слоя (внимание, применение), рыночный контекст (биткойн,",
        "> доллар/рубль, чипы, память) и таймлайн событий. Данные собираются из открытых",
        "> источников и пересчитываются ежедневно в GitHub Actions.",
        "",
        f"Текущее значение: AIDX = {_fmt(summary.get('value'))} / 100 на {summary.get('date', '—')}.",
        "",
        "## Когда ИИ будет везде",
        "",
        *[
            f"- {adoption['spheres'][i]['label']['ru']}: "
            f"{_adoption_line(adoption['spheres'][i])}"
            for i in range(len(adoption["spheres"]))
        ],
        "",
        f"- «Везде» здесь = {adoption['methodology']['everywhere_threshold']:.0f}% населения сферы, "
        "а не 100% человеческой деятельности.",
        "- единой даты нет: сферы отстают друг от друга больше чем на десять лет.",
        f"- данные: [{SITE}/data/adoption.json]({SITE}/data/adoption.json)",
        "",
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
        ("methods.json", "ансамбль методик: четыре взвешивания и разброс между ними"),
        ("regional.json", "региональный срез слоя внимания (мир/США/Россия/Китай) и контроль"),
        ("matrix.json", "матрица корреляций по приростам и скан лагов"),
        ("correlations.json", "корреляции с рынком и лаги"),
        ("forecast.json", "тренд и бэктест против random walk"),
        ("events.json", "события с датами, категориями, z-оценкой и ссылками"),
        ("aidx.csv", "тот же ряд месячными строками: date, aidx, слои и метрики"),
        ("cite.json", "готовая цитата на трёх языках + версия методики и лицензия"),
        ("adoption.json", "проникновение ИИ по сферам: реперные точки, источники и дата, когда порог 90% достигается"),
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

    # The provisional month is mentioned in every machine-readable surface, and
    # until now without an expiry: "it takes over once sources catch up" read the
    # same whether the month was two days or two months late.
    provisional = summary.get("provisional") or {}
    if provisional:
        month = str(provisional.get("date", ""))[:7]
        if summary.get("provisional_overdue"):
            lines += [
                "",
                f"**{month} так и не дозалился.** Месяц остаётся неполным больше двух месяцев; "
                "это пробел в данных, а не задержка сбора. Заголовок держится на предыдущем полном месяце.",
            ]
        else:
            lines += [
                "",
                f"{month} — предварительный месяц: источники отдали не весь период. "
                "В заголовок он не входит, пока не догонят.",
            ]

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
        "## Что изменилось в 0.2",
        "",
        "- ряд короче 24 месяцев не участвует: PyPI `transformers` (6 точек) исключён;",
        "- процентили считаются с первого ненулевого месяца, а не с первого месяца файла;",
        "- слоёв два: внимание 0.4 и применение 0.6; внутри слоя метрики весят поровну;",
        f"- ряд 0.1.0 сохранён: [{SITE}/data/archive/index-0.1.0.json]({SITE}/data/archive/index-0.1.0.json)",
        "",
        "## Как считать",
        "",
        config.NORMALIZATION["note"],
        "",
        "## Ограничения",
        "",
        "Корреляция не равна причинности; ряды нестационарны; месячное разрешение",
        "скрывает внутримесячные шоки; GDELT отдаёт выборочные (не ежедневные) оценки объёма;",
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
        f"- [О проекте и автор]({SITE}/ru/about.html) · [contact]({SITE}/en/about.html)",
        f"- [Автор]({AUTHOR['site']}) — {AUTHOR['name']}, {AUTHOR['email']}",
        f"- [RSS]({SITE}/feed.xml) · [humans.txt]({SITE}/humans.txt)",
        f"- [Ряд методики 0.1.0 (архив, не актуален)]({SITE}/data/archive/index-0.1.0.json)",
        f"- Текстовая версия дашборда без JS: [ru]({SITE}/ru/index.txt), "
        f"[en]({SITE}/en/index.txt), [zh]({SITE}/zh/index.txt)",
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
        "name": "AIDX — open AI attention and usage index",
        "description": {
            "ru": "Открытый индекс того, насколько ИИ вошёл в жизнь: внимание и внедрение. Считается из открытых источников, обновляется ежедневно.",
            "en": "An open index of how far AI has entered daily life: attention and adoption. Computed from open sources, updated daily.",
            "zh": "衡量人工智能融入生活程度的开放指数：关注度与普及度。由公开数据源计算，每日更新。",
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
        "pages": [
            {
                "path": f"{lang}/about.html",
                "url": f"{SITE}/{lang}/about.html",
                "id": f"about_{lang}",
                "description": {
                    "ru": "О проекте и авторе, с контактами",
                    "en": "About the project and the author, with contacts",
                    "zh": "关于项目与作者，含联系方式",
                },
            }
            for lang in LANGS
        ]
        + [
            {
                "path": f"{lang}/index.txt",
                "url": f"{SITE}/{lang}/index.txt",
                "id": f"text_{lang}",
                "description": {
                    "ru": "Дашборд текстом, без JavaScript",
                    "en": "The dashboard as text, without JavaScript",
                    "zh": "文本版仪表盘，无需 JavaScript",
                },
            }
            for lang in LANGS
        ],
        "feeds": [
            {
                "path": "feed.xml",
                "url": f"{SITE}/feed.xml",
                "id": "rss",
                "description": {
                    "ru": "RSS: по элементу на месяц",
                    "en": "RSS, one item per month",
                    "zh": "RSS，每月一条",
                },
            }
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
        "Вес метрики действует внутри слоя, вес слоя — между слоями: внимание 0.4, "
        "применение 0.6. Внутри слоя метрики весят поровну. Слой «применение» — это "
        "скачивания трёх библиотек, нормированные по их собственной истории: 100 здесь "
        "означает исторический максимум слоя, а не долю внедрённого ИИ.",
        "",
        "## Как считается",
        "",
        "1. Ряд короче 24 месяцев в расчёт не входит: процентили по шести точкам — "
        "это шум с подписью 0–100. Поэтому PyPI transformers исключён, пока не "
        "накопит историю.",
        "2. Каждый оставшийся ряд приводится к 0–100 робастной min-max нормализацией по "
        "5-му и 95-му процентилям его собственной истории: 100 означает «на историческом "
        "максимуме», а не «лучше всех». Процентили считаются с первого ненулевого "
        "месяца: до появления пакета его скачивания — нули, и это не «низкая точка "
        "истории», а отсутствие истории.",
        "3. Метрики складываются в слой поровну, слои — в итог по весам 0.4 и 0.6.",
        "4. Итог — средневзвешенное значение, округлённое до 0.1.",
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

    # ----------------------------------------------------------- about / contact
    # Crawlers and readers need a real page with a name, a face and a way to get
    # in touch: a dashboard alone has no author, and an index with no author is
    # not citable. These are plain HTML — no JavaScript, no React.
    about = {
        "ru": (
            "AIDX — открытый индекс того, насколько ИИ вошёл в жизнь",
            "Что это",
            "AIDX — один месячный показатель из двух слоёв: внимание (упоминания в "
            "новостях и просмотры статей об ИИ) и применение (скачивания ИИ-библиотек). "
            "100 в слое применения — исторический максимум самого слоя, а не доля "
            "внедрённого ИИ. Всё считается из открытых источников, код и данные лежат в "
            "репозитории, число можно пересчитать самому.",
            "Зачем",
            "Чтобы был воспроизводимый ответ на вопрос «ИИ растёт или это разговор?». "
            "Большинство подобных индексов нельзя пересчитать: они построены на закрытых "
            "данных. Этот — можно.",
            "Чего здесь нет",
            "Рейтингов стран, абсолютного процента «ИИ в жизни» и обещаний будущего. "
            "Прогноз публикуется отдельно и честно сообщает, когда он не лучше случайного блуждания.",
            "Как проверить",
        ),
        "en": (
            "AIDX — an open index of how deeply AI has entered real life",
            "What it is",
            "AIDX is one monthly number built from two layers: attention (news mentions and "
            "views of AI articles) and adoption (downloads of AI libraries). A third layer, "
            "innovation, was announced and never worked: the source accumulated no history "
            "and its 0.30 weight was silently renormalised away. It is out of the index now, "
            "rather than left as an empty cell. Everything is computed from open sources; the "
            "code and the data are in the repository and anyone can recompute the number.",
            "Why",
            "To give a reproducible answer to «is AI growing, or is it just talk?». Most "
            "indexes like this cannot be recomputed because they rest on closed data. This "
            "one can.",
            "What is not here",
            "Country rankings, an absolute percentage of «AI in life», and promises about "
            "the future. The forecast is published separately and says plainly when it is "
            "no better than a random walk.",
            "How to verify",
        ),
        "zh": (
            "AIDX — 衡量人工智能融入生活程度的开放指数",
            "这是什么",
            "AIDX 是一个月度指标，由两层构成：关注度（新闻提及与相关条目浏览量）与"
            "普及度（人工智能库的下载量）。第三层「创新」曾列入方法，却从未真正工作："
            "数据源没有积累历史，0.30 的权重被静默重新归一化。现已从指数中移除，"
            "而不是留一个空格。全部由公开数据源计算，代码与数据在仓库中，任何人都可以自行重算。",
            "为什么",
            "为「人工智能是在增长，还是只是讨论？」提供一个可复现的答案。多数同类指数依赖"
            "封闭数据，无法重算；这个可以。",
            "这里没有什么",
            "没有国家排名，没有「人工智能占生活多少」的绝对百分比，也不承诺未来。"
            "预测单独发布，并如实说明它在何时并不优于随机漫步。",
            "如何验证",
        ),
    }
    # The body text was translated, the chrome was not: English and Chinese pages
    # shipped a Russian footer and Russian link labels. Every visible string
    # belongs to a language, including the small ones.
    chrome = {
        "ru": ("Дашборд", "Прогноз текстом", "Методика", "Исходный код", "пересчитайте сами",
               AUTHOR["role"], "Все контакты", "Данные — CC BY 4.0. Методика", "обновлено"),
        "en": ("Dashboard", "Forecast as text", "Methodology", "Source code", "recompute it yourself",
               "software engineer, author of the methodology", "All contacts",
               "Data under CC BY 4.0. Methodology", "updated"),
        "zh": ("仪表盘", "文本版预测", "方法论", "源代码", "请自行重算",
               "软件工程师、方法论作者", "全部联系方式", "数据采用 CC BY 4.0 许可。方法论", "更新于"),
    }
    for lang, (title, h_what, p_what, h_why, p_why, h_no, p_no, h_check) in about.items():
        c = chrome[lang]
        t = dict(zip(("dashboard", "forecast", "method", "code", "recompute", "role",
                      "all_contacts", "licence", "updated"), c))
        html = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{p_what[:180]}">
<link rel="canonical" href="{SITE}/{lang}/about.html">
<link rel="alternate" hreflang="ru" href="{SITE}/ru/about.html">
<link rel="alternate" hreflang="en" href="{SITE}/en/about.html">
<link rel="alternate" hreflang="zh" href="{SITE}/zh/about.html">
<link rel="author" href="https://dimaa.ru/contact.html">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:url" content="{SITE}/{lang}/about.html">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"AboutPage","name":"{title}","url":"{SITE}/{lang}/about.html","author":{{"@type":"Person","name":"{AUTHOR['name']}","url":"{AUTHOR['site']}","sameAs":["{AUTHOR['telegram']}","{AUTHOR['github']}","{AUTHOR['linkedin']}"]}},"isPartOf":{{"@type":"WebSite","name":"AIDX","url":"{SITE}/"}}}}</script>
<style>body{{margin:0;background:#05080d;color:#e7edf5;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}}main{{max-width:44rem;margin:0 auto;padding:3rem 1.25rem 5rem}}h1{{font-size:1.9rem;line-height:1.25;margin:0 0 1.5rem}}h2{{font-size:1.05rem;margin:2rem 0 .5rem;color:#9fb0c6}}p,li{{color:#c3cfdd}}a{{color:#6aa9ff}}code{{background:#0a0f17;padding:.1em .35em;border-radius:4px}}footer{{margin-top:3rem;padding-top:1.25rem;border-top:1px solid #1a2432;font-size:.86rem;color:#7f8ea3}}</style>
</head>
<body><main>
<h1>{title}</h1>
<h2>{h_what}</h2><p>{p_what}</p>
<h2>{h_why}</h2><p>{p_why}</p>
<h2>{h_no}</h2><p>{p_no}</p>
<h2>{h_check}</h2>
<ul>
<li><a href="{SITE}/{lang}/">{t['dashboard']}</a> · <a href="{SITE}/{lang}/forecast.md">{t['forecast']}</a> · <a href="{SITE}/methodology.md">{t['method']}</a></li>
<li><a href="{SITE}/data/index.json">data/index.json</a> · <a href="{SITE}/data/manifest.json">data/manifest.json</a> · <a href="{SITE}/llms.txt">llms.txt</a></li>
<li><a href="https://github.com/Dmirii/dash_ai">{t['code']}</a> — {t['recompute']}</li>
</ul>
<footer>
<p>{AUTHOR['name']} — {t['role']}<br>
<a href="mailto:{AUTHOR['email']}">{AUTHOR['email']}</a> · <a href="{AUTHOR['telegram']}">Telegram</a> · <a href="{AUTHOR['github']}">GitHub</a> · <a href="{AUTHOR['site']}">{t['all_contacts']}</a></p>
<p>{t['licence']} {config.METHODOLOGY_VERSION}, {t['updated']} {meta.get('generated_at', '—')}.</p>
</footer>
</main></body></html>
"""
        write(f"{lang}/about.html", html)

    # -------------------------------------------------------- humans / security
    write(
        "humans.txt",
        "\n".join(
            [
                "/* TEAM */",
                f"  Author: {AUTHOR['name']}",
                f"  Role:   {AUTHOR['role']}",
                f"  Contact: {AUTHOR['email']}",
                f"  Site:   {AUTHOR['site']}",
                f"  GitHub: {AUTHOR['github']}",
                "/* PROJECT */",
                "  Name:   AIDX — open AI attention and usage index",
                f"  Site:   {SITE}/",
                "  Code:   https://github.com/Dmirii/dash_ai",
                f"  Method: {config.METHODOLOGY_VERSION}",
                "  Data:   CC BY 4.0",
                f"  Updated: {meta.get('generated_at', '—')}",
                "/* SOURCES */",
                "  Wikimedia Pageviews API, GDELT 2.0 Doc API, npm registry, PyPI (pypistats),",
                "  Binance, Bank of Russia, Yahoo Finance",
                "  Registered but not in the index: Hugging Face Hub, OpenAlex",
                "",
            ]
        ),
    )

    # A security contact is what a person looks for before they report a problem
    # instead of posting it publicly.
    write(
        "security.txt",
        "\n".join(
            [
                "Contact: mailto:" + AUTHOR["email"],
                "Expires: 2027-12-31T00:00:00Z",
                f"Canonical: {SITE}/security.txt",
                f"Preferred-Languages: ru, en",
                "Policy: https://github.com/Dmirii/dash_ai/blob/main/SECURITY.md",
                "",
            ]
        ),
    )

    # ---------------------------------------------------------------- feed.xml
    # A monthly index that only lives on a page is invisible to feed readers and
    # to anyone who wants to follow it without an account.
    items = []
    for import_row in index.get("series", [])[-12:][::-1]:
        month = import_row["date"][:7]
        items.append(
            "  <item>\n"
            f"    <title>AIDX {month}: {_fmt(import_row['value'], 2)} / 100</title>\n"
            f"    <link>{SITE}/ru/#{month}</link>\n"
            f"    <guid isPermaLink=\"false\">aidx-{month}</guid>\n"
            f"    <pubDate>{_rfc822(month)}</pubDate>\n"
            f"    <description>Индекс за {month}: {_fmt(import_row['value'], 1)} из 100 "
            f"(внимание {_fmt((import_row.get('pillars') or {{}}).get('attention'), 1)}, "
            f"внедрение {_fmt((import_row.get('pillars') or {{}}).get('adoption'), 1)}).</description>\n"
            "  </item>"
        )
    write(
        "feed.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
        "  <title>AIDX — индекс внимания и применения ИИ</title>\n"
        f"  <link>{SITE}/</link>\n"
        "  <description>Открытый месячный индекс: внимание и применение ИИ.</description>\n"
        "  <language>ru</language>\n"
        f"  <atom:link href=\"{SITE}/feed.xml\" rel=\"self\" type=\"application/rss+xml\"/>\n"
        + "\n".join(items)
        + "\n</channel>\n</rss>\n",
    )

    # --------------------------------------------------- crawler heading file
    # The dashboard is a React SPA: its HTML body is an empty div and every word
    # arrives later, by script. A crawler that does not run JavaScript sees
    # nothing. These three files are the readable spine — static, per language,
    # no JS — and the pages link to them so they are not orphans.
    for lang in LANGS:
        summary_line = _fmt(summary.get("value"))
        pillars_line = ", ".join(
            f"{name}: {_fmt((summary.get('pillars') or {}).get(pid))}"
            for pid, name in (
                (pid, (pillar.get("label") or {}).get(lang, pid))
                for pid, pillar in pillars.items()
            )
            if isinstance((summary.get("pillars") or {}).get(pid), (int, float))
        )
        ns = {
            "ru": ("Что такое AIDX", "Как читать число", "Слои", "Прогноз", "Проверить",
                   ("Дашборд", "О проекте и авторе", "Методика", "Данные", "Описание для машин", "Код")),
            "en": ("What AIDX is", "How to read the number", "Layers", "Forecast", "Verify",
                   ("Dashboard", "About the project and the author", "Methodology", "Data",
                    "Description for machines", "Source code")),
            "zh": ("AIDX 是什么", "如何解读该数值", "各层", "预测", "验证",
                   ("仪表盘", "关于项目与作者", "方法论", "数据", "面向机器的说明", "源代码")),
        }[lang]
        head = {
            "ru": f"# AIDX — индекс внимания и применения ИИ\n\n"
                  f"**Сейчас: {summary_line} / 100 за {str(summary.get('date', '—'))[:7]}.** "
                  f"{COLLECTED['ru']} {str(meta.get('generated_at', ''))[:10]}.\n\n"
                  f"## {ns[0]}\n\n"
                  "Открытый месячный индекс того, насколько ИИ вошёл в жизнь. Считается из открытых "
                  "источников (Wikimedia, GDELT, npm, PyPI), код и данные — в репозитории, число можно "
                  "пересчитать. Hugging Face и OpenAlex остаются в реестре источников, но в число не "
                  "входят: у них нет истории нужной длины. Лицензия данных CC BY 4.0.\n\n"
                  f"## {ns[1]}\n\n"
                  "100 — исторический максимум метрики, 0 — её исторический минимум. Это позиция в "
                  "собственной истории, а не доля жизни, занятая ИИ. "
                  f"{_position_sentence(summary, 'ru')}\n\n"
                  f"## {ns[2]}\n\n{pillars_line}\n\n"
                  f"## {ns[3]}\n\n",
            "en": f"# AIDX — open AI attention and usage index\n\n"
                  f"**Now: {summary_line} / 100 for {str(summary.get('date', '—'))[:7]}.** "
                  f"{COLLECTED['en']} {str(meta.get('generated_at', ''))[:10]}.\n\n"
                  f"## {ns[0]}\n\n"
                  "An open monthly index of how deeply AI has entered real life. Computed from open "
                  "sources (Wikimedia, GDELT, npm, PyPI); the code and data are in the repository and the "
                  "number can be recomputed. Hugging Face and OpenAlex stay in the source registry but are "
                  "not in the number: they have no history of the required length. Data licence CC BY 4.0.\n\n"
                  f"## {ns[1]}\n\n"
                  "100 is the metric's historical maximum, 0 its historical minimum. This is a position "
                  "in its own history, not the share of life AI occupies. "
                  f"{_position_sentence(summary, 'en')}\n\n"
                  f"## {ns[2]}\n\n{pillars_line}\n\n"
                  f"## {ns[3]}\n\n",
            "zh": f"# AIDX — 人工智能关注度与使用度开放指数\n\n"
                  f"**当前：{summary_line} / 100，对应 {str(summary.get('date', '—'))[:7]}。**"
                  f" {COLLECTED['zh']} {str(meta.get('generated_at', ''))[:10]}。\n\n"
                  f"## {ns[0]}\n\n"
                  "衡量人工智能融入生活程度的开放月度指数。由公开数据源计算（Wikimedia、GDELT、"
                  "npm、PyPI、Hugging Face、OpenAlex），代码与数据在仓库中，任何人可自行重算。"
                  "数据许可 CC BY 4.0。\n\n"
                  f"## {ns[1]}\n\n"
                  "100 表示该指标的历史最高值，0 表示历史最低值。这是在其自身历史中的位置，"
                  f"而不是人工智能占生活的比例。{_position_sentence(summary, 'zh')}\n\n"
                  f"## {ns[2]}\n\n{pillars_line}\n\n"
                  f"## {ns[3]}\n\n",
        }[lang]
        body = [head.rstrip()]
        for point in forecast.get("points", []):
            body.append(
                f"- {point['date'][:7]}: {point['value']} "
                f"({point['low']}–{point['high']})"
            )
        lab, author_line = ns[5], {
            "ru": f"{AUTHOR['name']} — {AUTHOR['role']} · {AUTHOR['email']}",
            "en": f"{AUTHOR['name']} — software engineer, author of the methodology · {AUTHOR['email']}",
            "zh": f"{AUTHOR['name']} — 软件工程师、方法论作者 · {AUTHOR['email']}",
        }[lang]
        body += [
            "",
            f"## {ns[4]}",
            "",
            f"- [{lab[0]}]({SITE}/{lang}/)",
            f"- [{lab[1]}]({SITE}/{lang}/about.html)",
            f"- [{lab[2]}]({SITE}/methodology.md)",
            f"- [{lab[3]}]({SITE}/data/index.json)",
            f"- [{lab[4]}]({SITE}/llms.txt)",
            f"- [{lab[5]}](https://github.com/Dmirii/dash_ai)",
            "",
            author_line,
            "",
        ]
        write(f"{lang}/index.txt", "\n".join(body))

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
    for lang in LANGS:
        urls.append(
            f"  <url>\n    <loc>{SITE}/{lang}/about.html</loc>\n    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>"
        )
        # The same content with no JavaScript: this is what a crawler can read.
        urls.append(
            f"  <url>\n    <loc>{SITE}/{lang}/index.txt</loc>\n    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>"
        )
    for name in [
        "llms.txt",
        "llms-full.txt",
        "forecast.jsonld",
        "embed-example.html",
        "methodology.md",
        "data/manifest.json",
        "humans.txt",
        "security.txt",
        "feed.xml",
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
            "AIDX — индекс внимания и применения ИИ",
            "Текущее значение",
            "Слои",
            "Последние события",
            "Данные",
            "вес",
            "Методика",
            "лицензия",
        ),
        "en": (
            "AIDX — AI attention and usage index",
            "Current value",
            "Layers",
            "Recent events",
            "Data",
            "weight",
            "Methodology",
            "licence",
        ),
        "zh": (
            "AIDX — 人工智能关注度与使用度指数",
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
        "title": "AIDX — прогноз индекса внимания и применения ИИ на 3 месяца",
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
        "creator": {
            "@type": "Person",
            "name": AUTHOR["name"],
            "url": AUTHOR["site"],
            "sameAs": [AUTHOR["github"], AUTHOR["telegram"], AUTHOR["linkedin"]],
        },
        "publisher": {"@type": "Organization", "name": "AIDX", "url": SITE},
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
    written = build()
    # The CSV and the citation are derived from `index.json` and `meta.json`, so
    # they are built after them — one command, no way to publish a stale quote.
    from . import exports

    written += exports.build()
    for path in written:
        print(f"wrote {path.relative_to(path.parents[2])}")
