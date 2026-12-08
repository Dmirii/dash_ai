# -*- coding: utf-8 -*-
"""Minimal HTTP client: retries, timeouts, gzip, polite User-Agent, JSON helper."""
from __future__ import annotations

import gzip
import io
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request

UA = (
    "AIDX-bot/0.1 (+https://github.com/Dmirii/dash_ai; open AI index; "
    "contact: repo issues)"
)


class FetchError(RuntimeError):
    pass


def get(
    url: str,
    *,
    timeout: int = 40,
    retries: int = 3,
    headers: dict | None = None,
    accept: str = "*/*",
) -> bytes:
    hdrs = {
        "User-Agent": UA,
        "Accept": accept,
        "Accept-Encoding": "gzip",
    }
    if headers:
        hdrs.update(headers)

    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
                return raw
        except urllib.error.HTTPError as exc:  # 4xx/5xx
            last = exc
            if exc.code in (400, 401, 403, 404, 422):
                break
        except Exception as exc:  # noqa: BLE001 - network flakiness
            last = exc
        time.sleep(min(2 ** attempt, 8) + random.random())
    raise FetchError(f"GET failed: {url} ({last})") from last


def get_json(url: str, **kw) -> object:
    body = get(url, accept="application/json", **kw)
    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise FetchError(f"invalid JSON from {url}: {exc}") from exc


def q(params: dict) -> str:
    """Query-string helper that keeps commas/colons readable for source APIs."""
    return urllib.parse.urlencode(params, safe=":,.()[]<>|")
