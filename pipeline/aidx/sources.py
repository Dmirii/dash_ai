# -*- coding: utf-8 -*-
"""Collectors. Each function returns {month_key: value} and never raises:
a broken source must never take the whole refresh down.

Design notes
------------
* Monthly is the storage resolution: it keeps git history small and is enough
  for multi-year correlation work. Daily sources are aggregated (sum or mean,
  see config.METRICS[...]['agg']).
* Every collector is idempotent: it re-fetches full history and `store.merge`
  overwrites stored months, so a missed cron run self-heals.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from collections import defaultdict

from . import config, net, store

TODAY = dt.date.today()


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _month_key(date: dt.date) -> str:
    return f"{date.year:04d}-{date.month:02d}-01"


def _year_months(year: int) -> list[str]:
    return [f"{year:04d}-{m:02d}-01" for m in range(1, 13)]


# --------------------------------------------------------------------------
# Attention
# --------------------------------------------------------------------------
# Metric id -> (project, article). Every article becomes its own series; the
# combined "views of AI articles" metric is summed from them, never fetched.
WIKI_ARTICLES = {mid: (project, article) for mid, project, article in config.WIKIPEDIA_ARTICLES}


def wikipedia_views(metric_id: str, start: str = config.HISTORY_START) -> dict[str, float]:
    """Monthly views of one AI article on one Wikipedia.

    Sibling collectors call this once per article; the combined "all languages"
    metric is summed from the results instead of being fetched on its own, so a
    single failing project can never look like a fall in global attention.
    """
    import urllib.parse

    project, article = WIKI_ARTICLES[metric_id]
    end = TODAY.strftime("%Y%m01")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"{project}/all-access/user/"
        f"{urllib.parse.quote(article, safe='')}/monthly/"
        f"{start.replace('-', '')}/{end}"
    )
    payload = net.get_json(url)
    totals: dict[str, float] = defaultdict(float)
    for item in payload.get("items", []):  # type: ignore[union-attr]
        ts = str(item.get("timestamp", ""))[:8]
        if len(ts) != 8:
            continue
        month = f"{ts[:4]}-{ts[4:6]}"
        if month >= TODAY.strftime("%Y-%m"):
            continue  # the current month is still filling up
        totals[f"{month}-01"] += float(item.get("views") or 0)
    if len(totals) < 24:
        # A handful of months is not a history: a source that answered with
        # almost nothing would otherwise replace a good committed series.
        raise net.FetchError(
            f"{metric_id}: only {len(totals)} months of pageviews returned"
        )
    return dict(totals)


GDELT_QUERIES = {
    "attention.ai_news": '("artificial intelligence" OR "generative AI" OR ChatGPT OR OpenAI)',
    "attention.crypto_news": '(bitcoin OR cryptocurrency OR "crypto market")',
}


def gdelt_timeline(query: str, start_year: int) -> dict[str, float]:
    """Monthly mean of GDELT's daily volume series for a keyword query.

    GDELT caps timelines at ~250 points and throttles to one request / 5 s, so
    we ask per year and accept that the window is sampled (weekly or so). The
    result is a *relative* volume series; normalization makes scale irrelevant.
    """
    import time

    out: dict[str, float] = defaultdict(list)  # type: dict[str, list]
    for year in range(start_year, TODAY.year + 1):
        first = dt.date(year, 1, 1)
        last = min(dt.date(year, 12, 31), TODAY)
        url = (
            "https://api.gdeltproject.org/api/v2/doc/doc?"
            + net.q(
                {
                    "query": query,
                    "mode": "timelinevolraw",
                    "format": "json",
                    "startdatetime": first.strftime("%Y%m%d") + "000000",
                    "enddatetime": last.strftime("%Y%m%d") + "235959",
                }
            )
        )
        try:
            payload = net.get_json(url)
        except net.FetchError as exc:
            log(f"  gdelt {year}: {exc}")
            time.sleep(5)
            continue
        series = payload.get("timeline") if isinstance(payload, dict) else None
        points = (series[0].get("data") if series else None) or []
        for point in points:
            raw_date = str(point.get("date", ""))[:8]
            if len(raw_date) != 8 or not raw_date.isdigit():
                continue
            try:
                value = float(point.get("value") or 0)
            except (TypeError, ValueError):
                continue
            key = f"{raw_date[:4]}-{raw_date[4:6]}-01"
            out[key].append(value)
        time.sleep(6)  # GDELT asks for one query per 5 seconds
    # A monthly mean over a handful of sampled days is not that month's volume:
    # 2026-11 landed on ~3 days and read 3x low. Months with fewer than half the
    # usual number of samples are dropped so they can be back-filled next run.
    counts = [len(v) for v in out.values()]
    typical = sorted(counts)[len(counts) // 2] if counts else 0
    min_samples = max(4, typical // 2)
    thin = {k: len(v) for k, v in out.items() if len(v) < min_samples}
    for key in thin:
        out.pop(key, None)
        log(f"  gdelt: dropped {key} ({thin[key]} sampled days, need {min_samples})")
    return {k: sum(v) / len(v) for k, v in out.items() if v}


# --------------------------------------------------------------------------
# Adoption
# --------------------------------------------------------------------------
def npm_downloads(package: str, start: str = "2019-01-01") -> dict[str, float]:
    """Monthly downloads for an npm package (range API is per-request limited)."""
    totals: dict[str, float] = defaultdict(float)
    start_date = dt.date.fromisoformat(start)
    chunk_start = start_date
    while chunk_start < TODAY:
        chunk_end = min(chunk_start + dt.timedelta(days=365), TODAY)
        url = (
            "https://api.npmjs.org/downloads/range/"
            f"{chunk_start.isoformat()}:{chunk_end.isoformat()}/{package}"
        )
        try:
            payload = net.get_json(url)
        except net.FetchError as exc:
            log(f"  npm {package} {chunk_start}: {exc}")
            chunk_start = chunk_end + dt.timedelta(days=1)
            continue
        for row in payload.get("downloads", []):  # type: ignore[union-attr]
            day = dt.date.fromisoformat(row["day"])
            if day.strftime("%Y-%m") >= TODAY.strftime("%Y-%m"):
                continue  # partial month
            totals[_month_key(day)] += float(row.get("downloads") or 0)
        chunk_start = chunk_end + dt.timedelta(days=1)
    return dict(totals)


def pypi_downloads(package: str) -> dict[str, float]:
    """Monthly downloads for a PyPI package (pypistats, mirrors excluded)."""
    url = f"https://pypistats.org/api/packages/{package}/overall?mirrors=false"
    payload = net.get_json(url)
    totals: dict[str, float] = defaultdict(float)
    for row in payload.get("data", []):  # type: ignore[union-attr]
        if row.get("category") != "without_mirrors":
            continue
        day = dt.date.fromisoformat(row["date"])
        if day.strftime("%Y-%m") >= TODAY.strftime("%Y-%m"):
            continue  # partial month
        totals[_month_key(day)] += float(row.get("downloads") or 0)
    return dict(totals)


# --------------------------------------------------------------------------
# Innovation
# --------------------------------------------------------------------------
def hf_new_models_per_day() -> dict[str, float]:
    """Mean daily count of newly created Hugging Face models.

    The Hub has no "created per day" counter, so we sample the newest 1000
    models and count those created in the last 24 h. Stored as a monthly mean
    and flagged `sampled` in the UI, because it can undercount busy days.
    """
    url = (
        "https://huggingface.co/api/models?sort=createdAt&direction=-1"
        "&limit=1000&full=false"
    )
    payload = net.get_json(url)
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
    count = 0
    for model in payload if isinstance(payload, list) else []:
        created = model.get("createdAt")
        if not created:
            continue
        try:
            stamp = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
        except ValueError:
            continue
        if stamp >= cutoff:
            count += 1
    return {_month_key(TODAY): float(count)}


def openalex_ai_works() -> dict[str, float]:
    """Yearly count of OpenAlex works matching an AI query."""
    url = (
        "https://api.openalex.org/works?"
        + net.q(
            {
                "filter": "from_publication_date:2015-01-01,"
                "title_and_abstract.search:artificial intelligence",
                "group_by": "publication_year",
                "per_page": "1",
            }
        )
    )
    payload = net.get_json(url)
    out: dict[str, float] = {}
    for group in payload.get("group_by", []):  # type: ignore[union-attr]
        year = str(group.get("key", ""))
        if len(year) == 4 and year.isdigit():
            out[f"{year}-01-01"] = float(group.get("count") or 0)
    return out


# --------------------------------------------------------------------------
# Market overlay
# --------------------------------------------------------------------------
def btc_usd_monthly() -> dict[str, float]:
    """Month-end BTC price in USD: Binance, then Yahoo as a fallback."""
    try:
        payload = net.get_json(
            "https://api.binance.com/api/v3/klines?symbol=BTCUSDT"
            "&interval=1M&limit=1000"
        )
        out: dict[str, float] = {}
        for row in payload:  # type: ignore[union-attr]
            stamp = dt.datetime.fromtimestamp(int(row[0]) / 1000, dt.timezone.utc)
            out[_month_key(stamp)] = float(row[4])
        if out:
            return out
    except (net.FetchError, ValueError, IndexError) as exc:
        log(f"  binance BTC: {exc}")
    return _yahoo_monthly_close("BTC-USD")


def usd_rub_monthly(start: str = config.HISTORY_START) -> dict[str, float]:
    """Monthly average USD/RUB from the Bank of Russia XML API."""
    out: dict[str, list[float]] = defaultdict(list)
    start_year = int(start[:4])
    for year in range(start_year, TODAY.year + 1):
        url = (
            "https://www.cbr.ru/scripts/XML_dynamic.asp?"
            f"date_req1=01/01/{year}&date_req2=31/12/{year}&VAL_NM_RQ=R01235"
        )
        try:
            body = net.get(url).decode("windows-1251", errors="replace")
        except net.FetchError as exc:
            log(f"  cbr {year}: {exc}")
            continue
        for record in re.finditer(
            r'<Record Date="(\d{2})\.(\d{2})\.(\d{4})">\s*<Nominal>(\d+)</Nominal>'
            r"\s*<Value>([\d,\.]+)</Value>",
            body,
        ):
            day, month, yr, nominal, value = record.groups()
            try:
                rate = float(value.replace(",", ".")) / float(nominal)
            except ValueError:
                continue
            out[f"{yr}-{month}-01"].append(rate)
    return {k: sum(v) / len(v) for k, v in out.items() if v}


def fred_usd_rub_monthly() -> dict[str, float]:
    """Monthly average USD/RUB from FRED (series CCUSMA02RUM618N, Rosstat/CBR).

    FRED answers with one compact CSV for the whole window, which makes it a
    cheap backfill; the schema is `observation_date,<SERIES_ID>`.
    """
    body = net.get(
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CCUSMA02RUM618N"
        f"&cosd={config.HISTORY_START}"
    ).decode("utf-8", errors="replace")
    out: dict[str, float] = {}
    for line in body.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) < 2 or not parts[1] or parts[1] == ".":
            continue
        try:
            out[f"{parts[0][:7]}-01"] = float(parts[1])
        except ValueError:
            continue
    return out


def _yahoo_monthly_close(ticker: str) -> dict[str, float]:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        "?range=10y&interval=1mo"
    )
    payload = net.get_json(url)
    result = (payload.get("chart", {}) or {}).get("result") or []  # type: ignore[union-attr]
    if not result:
        return {}
    block = result[0]
    stamps = block.get("timestamp") or []
    closes = ((block.get("indicators", {}).get("quote") or [{}])[0] or {}).get(
        "close", []
    )
    out: dict[str, float] = {}
    for stamp, close in zip(stamps, closes):
        if close is None:
            continue
        day = dt.datetime.fromtimestamp(int(stamp), dt.timezone.utc)
        out[_month_key(day)] = float(close)
    return out


def manual_series(name: str) -> dict[str, float]:
    """Read a human-curated monthly CSV from pipeline/data/manual/.

    Format: `date,value,source_url`. Rows without a value or a URL are skipped,
    so an empty file simply yields an empty series and the dashboard keeps
    showing the market proxy instead.
    """
    import csv
    import pathlib

    path = pathlib.Path(__file__).resolve().parents[1] / "data" / "manual" / f"{name}.csv"
    if not path.exists():
        return {}
    out: dict[str, float] = {}
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            date, value = (row.get("date") or "").strip(), (row.get("value") or "").strip()
            source = (row.get("source_url") or "").strip()
            if not date or not value or not source.startswith("http"):
                continue
            try:
                out[f"{date[:7]}-01"] = float(value)
            except ValueError:
                continue
    return out


def basket_index(tickers: list[str], base: float = 100.0) -> dict[str, float]:
    """Equal-weight monthly-rebalanced basket, normalized to `base` at start.

    Falls back to whatever tickers answered, so a single delisted symbol does
    not blank the whole overlay.
    """
    per_ticker: dict[str, dict[str, float]] = {}
    for ticker in tickers:
        try:
            series = _yahoo_monthly_close(ticker)
        except net.FetchError as exc:
            log(f"  yahoo {ticker}: {exc}")
            series = {}
        if len(series) > 2:
            per_ticker[ticker] = series
    if not per_ticker:
        return {}
    months = sorted(set().union(*[set(s) for s in per_ticker.values()]))
    level = base
    out: dict[str, float] = {}
    prev_prices: dict[str, float] = {}
    for month in months:
        returns = []
        for ticker, series in per_ticker.items():
            price = series.get(month)
            previous = prev_prices.get(ticker)
            if price and previous:
                returns.append(price / previous - 1.0)
            if price:
                prev_prices[ticker] = price
        if returns:
            level *= 1.0 + sum(returns) / len(returns)
        out[month] = round(level, 3)
    return out
