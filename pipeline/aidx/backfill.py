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

def wikipedia_windows() -> None:
    """Import 2015..2024 of every AI article in two-year windows.

    Each window is merged into its own series — never saved over it — and the
    combined series is rebuilt from the parts at the end, because the windows
    stop at 2024 while the daily collector keeps 2025–2026.
    """
    import urllib.parse

    windows = [
        ("20150101", "20161231"),
        ("20170101", "20181231"),
        ("20190101", "20201231"),
        ("20210101", "20221231"),
        ("20230101", "20241231"),
    ]
    for metric_id, project, article in config.WIKIPEDIA_ARTICLES:
        totals: dict[str, float] = {}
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
        if not totals:
            print(f"  {metric_id}: nothing fetched, keeping the stored series", file=sys.stderr)
            continue
        merged = store.merge(metric_id, totals)
        store.save(metric_id, merged)
        print(f"{metric_id}: {len(totals)} fetched, {len(merged)} stored")

    from . import collect  # local import: collect imports config, not backfill

    collect.rebuild_derived()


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
