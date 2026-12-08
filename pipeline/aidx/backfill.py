# -*- coding: utf-8 -*-
"""One-off history import for series that cannot be walked month by month.

* Wikipedia — the pageviews API caps each request; we import in 2-year windows.
* Bank of Russia — XML_dynamic returns at most 366 daily records; one year per
  call, monthly averages are computed here.

Run:  python -m aidx.backfill wikipedia
      python -m aidx.backfill cbr
"""
from __future__ import annotations

import sys

from . import config, sources, store

WIKI_ARTICLES = [
    ("en.wikipedia", "Artificial_intelligence"),
    ("ru.wikipedia", "Искусственный_интеллект"),
    ("zh.wikipedia", "人工智能"),
]


def wikipedia_windows() -> None:
    import urllib.parse

    totals: dict[str, float] = {}
    windows = [
        ("20150101", "20161231"),
        ("20170101", "20181231"),
        ("20190101", "20201231"),
        ("20210101", "20221231"),
        ("20230101", "20241231"),
    ]
    for project, article in WIKI_ARTICLES:
        for start, end in windows:
            url = (
                "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
                f"{project}/all-access/user/{urllib.parse.quote(article, safe='')}"
                f"/monthly/{start}/{end}"
            )
            try:
                payload = sources.net.get_json(url)
            except sources.net.FetchError as exc:
                print(f"  {project}/{article} {start}: {exc}", file=sys.stderr)
                continue
            for item in payload.get("items", []):
                ts = str(item.get("timestamp", ""))[:8]
                if len(ts) == 8:
                    key = f"{ts[:4]}-{ts[4:6]}-01"
                    totals[key] = totals.get(key, 0.0) + float(item.get("views") or 0)
            print(f"  {project}/{article} {start}-{end}: ok", flush=True)
    # Merge, never replace: the windows stop at 2024 and this step runs before
    # the daily collection, so overwriting would delete the newer months.
    merged = store.merge("attention.wikipedia_ai", totals)
    store.save("attention.wikipedia_ai", merged)
    print(f"wikipedia: {len(totals)} months fetched, {len(merged)} stored")


def cbr_history() -> None:
    print("cbr: fetching 2014..today, one year per request")
    series = sources.usd_rub_monthly(start="2014-01-01")
    store.save("market.usd_rub", store.merge("market.usd_rub", series))
    print(f"cbr: {len(series)} months fetched")


if __name__ == "__main__":
    what = sys.argv[1:] or ["wikipedia", "cbr"]
    if "wikipedia" in what:
        wikipedia_windows()
    if "cbr" in what:
        cbr_history()
