# -*- coding: utf-8 -*-
"""Series storage: committed monthly CSV files, one per metric.

Layout:  pipeline/data/series/<metric_id>.csv with header `date,value`
         (date = first day of the month, ISO), value = monthly total / mean.

Keeping the raw monthly series in git makes the dashboard reproducible and
auditable: anyone can recompute the index from these CSVs.
"""
from __future__ import annotations

import csv
import pathlib
from typing import Iterable

ROOT = pathlib.Path(__file__).resolve().parents[1]
SERIES_DIR = ROOT / "data" / "series"
RAW_DIR = ROOT / "data" / "raw"

Series = dict[str, float]  # {"2024-01-01": 123.0}


def series_path(metric_id: str) -> pathlib.Path:
    return SERIES_DIR / f"{metric_id}.csv"


def load(metric_id: str) -> Series:
    path = series_path(metric_id)
    if not path.exists():
        return {}
    out: Series = {}
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                out[row["date"]] = float(row["value"])
            except (KeyError, TypeError, ValueError):
                continue
    return out


def save(metric_id: str, data: Series) -> pathlib.Path:
    SERIES_DIR.mkdir(parents=True, exist_ok=True)
    path = series_path(metric_id)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "value"])
        for date in sorted(data):
            w.writerow([date, _fmt(data[date])])
    return path


def merge(metric_id: str, fresh: Series) -> Series:
    """Merge fetched values into the stored series (fresh wins), drop zeros."""
    stored = load(metric_id)
    for date, value in fresh.items():
        if value is None:
            continue
        stored[date] = float(value)
    return {k: v for k, v in stored.items() if v is not None}


def _fmt(value: float) -> str:
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.6g}"


def month_keys(start: str, end: str) -> list[str]:
    """Inclusive list of first-of-month ISO dates between two YYYY-MM-DD dates."""
    y, m = int(start[:4]), int(start[5:7])
    ey, em = int(end[:4]), int(end[5:7])
    out: list[str] = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}-{m:02d}-01")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def last_months(n: int, end: str | None = None) -> list[str]:
    end = end or _today()
    y, m = int(end[:4]), int(end[5:7])
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}-01")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(out))


def _today() -> str:
    import datetime as dt

    return dt.date.today().isoformat()


def write_raw(name: str, payload: Iterable[str]) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / name).write_text("\n".join(payload), encoding="utf-8")
