# -*- coding: utf-8 -*-
"""The parts of the index that other people need to *use*, not just read.

Two outputs, both plain files in `site/public`:

- `data/aidx.csv` — the published monthly series as CSV, so a chart can be built
  without writing a parser for our JSON;
- `cite.json` (per language) — a ready-to-paste citation with the number, the
  month, the method version and the date it was collected;
- `data/README.md` — the human half of the download.

The third file is not decoration. Our World in Data ships a human-readable
README beside the machine files because a download with no explanation of its
units, licence and collection date is data with no owner. A reader who opens
the CSV in Excel gets a header row full of ids and no idea whether 89 means
"good" or "how many articles were written".

Both are derived from the same payload the site renders, so they cannot drift
away from the page: if the number moves, the citation moves with it.
"""
from __future__ import annotations

import csv
import io
import json
import pathlib

from . import config

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = "https://aidx.space"
PUBLIC = ROOT.parent / "site" / "public"
DATA = PUBLIC / "data"

LANGS = ("ru", "en", "zh")


def _one_decimal(value: float | None) -> str:
    """Always one decimal: the page shows 89.0, so the quote must say 89.0.

    Dropping the trailing zero is fine in a CSV cell and wrong in a sentence
    somebody will paste into an article next to a screenshot.
    """
    return "—" if value is None else f"{value:.1f}"


def _fmt(value: float | int | None, digits: int = 1) -> str:
    """Fixed decimals, without trailing zeros.

    A CSV is diffed in git, so `89.040` is noise. But precision has to stay: the
    published value is an average of rounded layer scores, and rounding it again
    to one decimal breaks `0.4*attention + 0.6*adoption` by up to 0.05.
    """
    if value is None:
        return "—"
    text = f"{value:.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def write_csv(index: dict) -> pathlib.Path:
    """Monthly series, one row per month, one column per layer.

    Headers are metric ids and stay stable: a reader who scripted against
    `attention` in 2026 should not have to rewrite it because a label changed.
    """
    series = index.get("series") or []
    pillar_ids = list((index.get("pillars") or {}).keys())
    component_ids: list[str] = []
    for row in series:
        for mid in (row.get("components") or {}):
            if mid not in component_ids:
                component_ids.append(mid)

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    # Two decimals on the index: rounding to one would make 12.25 print as 12.2
    # and then 0.4*attention + 0.6*adoption would no longer reproduce the value.
    writer.writerow(
        ["date", "aidx"]
        + [f"layer.{pid}" for pid in pillar_ids]
        + [f"metric.{mid}" for mid in component_ids]
    )
    for row in series:
        components = row.get("components") or {}
        writer.writerow(
            [row["date"][:10], _fmt(row.get("value"), 2)]
            + [_fmt((row.get("pillars") or {}).get(pid), 2) for pid in pillar_ids]
            # An excluded series is empty, not zero: zero is a measurement.
            + ["" if components.get(mid) is None else _fmt(components[mid], 2) for mid in component_ids]
        )

    # Trailing zeros are noise in a CSV that people will diff in git, but the
    # value stays at full precision so 0.4*attention + 0.6*adoption reproduces it.
    text = buffer.getvalue()
    path = DATA / "aidx.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _citation_text(lang: str, summary: dict, meta: dict) -> str:
    month = {
        "ru": _ru_month(summary.get("date", "")),
        "en": summary.get("date", "")[:7],
        "zh": summary.get("date", "")[:7],
    }[lang]
    value = _one_decimal(summary.get("value"))
    version = config.METHODOLOGY_VERSION
    collected = str(meta.get("generated_at", ""))[:10]
    if lang == "ru":
        return (
            f"AIDX — индекс развития и внедрения ИИ. {month}: {value} из 100. "
            f"Методика {version}, данные собраны {collected}. https://aidx.space"
        )
    if lang == "en":
        return (
            f"AIDX, the AI development and adoption index. {month}: {value} out of 100. "
            f"Method {version}, data collected {collected}. https://aidx.space"
        )
    return (
        f"AIDX 人工智能发展与应用指数。{month}：{value} / 100。"
        f"方法版本 {version}，数据采集于 {collected}。https://aidx.space"
    )


_RU_MONTHS = (
    "январь", "февраль", "март", "апрель", "май", "июнь",
    "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь",
)


def _ru_month(iso: str) -> str:
    """'2026-10-01' -> 'октябрь 2026'. A citation reads as prose, not as ISO."""
    try:
        year, month = int(iso[:4]), int(iso[5:7])
        return f"{_RU_MONTHS[month - 1]} {year}"
    except (ValueError, IndexError):
        return iso[:7]


def write_cite(index: dict, meta: dict) -> pathlib.Path:
    """Per-language citation plus the numbers a chart needs labelled."""
    summary = index.get("summary") or {}
    payload = {
        "methodology_version": config.METHODOLOGY_VERSION,
        "date": summary.get("date"),
        "value": summary.get("value"),
        "unit": "0-100, 100 = historical high for that metric",
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "source_url": f"{SITE}/data/index.json",
        "csv_url": f"{SITE}/data/aidx.csv",
        "collected": str(meta.get("generated_at", ""))[:10],
        "credit": {
            "ru": "Дмитрий Антонов, AIDX",
            "en": "Dmitry Antonov, AIDX",
            "zh": "Dmitry Antonov，AIDX",
        },
        "text": {lang: _citation_text(lang, summary, meta) for lang in LANGS},
    }
    path = DATA / "cite.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_readme(index: dict, meta: dict) -> pathlib.Path:
    """A one-page README next to the CSV, in the language of the data.

    Written in English on purpose: the CSV headers are English ids, so the
    document that explains them should match. The Russian and Chinese readers
    get their prose on the page; this file exists for the person who downloaded
    the file, which is a machine-first audience.
    """
    summary = index.get("summary") or {}
    date = _ru_month(summary.get("date") or "")
    value = _one_decimal(summary.get("value"))
    method = config.METHODOLOGY_VERSION
    collected = meta.get("generated_at") or "—"
    # Only sources that returned points. A file that lists a source with no data
    # inside claims an input it did not have — the same defect the page's
    # silence alarm exists to catch.
    source_rows = meta.get("metrics") or {}
    sources = sorted(
        {
            m.get("source")
            for m in source_rows.values()
            if m.get("source") and (m.get("freshness") or {}).get("points", 0) > 0
        }
    )

    lines = [
        "# AIDX — what is in this folder",
        "",
        f"Published index for **{date}**: **{value} / 100**, methodology version **{method}**, "
        f"data collected on **{collected[:10]}**. Live page: {SITE}",
        "",
        "## Files",
        "",
        "| file | what it is |",
        "| --- | --- |",
        "| `aidx.csv` | Monthly series, one row per month, one column per layer and metric. |",
        "| `cite.json` | Ready-to-paste citation in ru/en/zh plus the numbers a chart needs labelled. |",
        "| `index.json`, `components.json`, … | The same payloads the page renders, unconverted. |",
        "",
        "## Columns in `aidx.csv`",
        "",
        "- `date` — first day of the month; the index is monthly.",
        "- `aidx` — the published composite, 0–100, 100 = historical high.",
        "- `layer.*` — the two layers the composite is built from. "
        "The published value is `0.4 * attention + 0.6 * adoption`, rounded to two decimals.",
        "- `metric.*` — the individual series, already normalised to 0–100 where the source is a share.",
        "An empty cell means the metric did not exist that month, which is not the same as zero.",
        "",
        "## How to read the number",
        "",
        "AIDX is an *index*, not a percentage of anything. 89 means the phenomenon is at 89 out of",
        "its own historical maximum; the page's percentile line says how unusual that is for the",
        "series itself. It does not say what share of companies adopted AI.",
        "",
        "## Licence and attribution",
        "",
        f"Data: CC BY 4.0. Attribute as: “AIDX — AI development and adoption index, {date}, "
        f"method {method}, {SITE}”. A citation is also in `cite.json`.",
        "",
        "## Sources",
        "",
    ]
    lines += [f"- {name}" for name in sources] or ["- see `meta.json`"]
    lines += [
        "",
        "Each source keeps its own licence and terms; AIDX redistributes derived monthly values,",
        "not the raw upstream tables.",
        "",
    ]
    path = DATA / "README.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def build() -> list[pathlib.Path]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    return [write_csv(index), write_cite(index, meta), write_readme(index, meta)]


if __name__ == "__main__":
    for path in build():
        print(f"wrote {path.relative_to(path.parents[2])}")
