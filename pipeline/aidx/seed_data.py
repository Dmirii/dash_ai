# -*- coding: utf-8 -*-
"""One-off seed of series that were imported manually before CI existed.

Values are real observations pulled from the public APIs named in
config.METRICS; they are kept here only so the first commit has a usable
history. Every later refresh overwrites these months via `aidx.collect`.

Sources:
  * Wikimedia Pageviews API — en/ru/zh AI articles, monthly
  * FRED CCUSMA02RUM618N — monthly average USD/RUB (Bank of Russia data)
  * Binance BTCUSDT 1M — UTC month-end close
  * OpenAlex works grouped by publication year (AI in title/abstract)
"""
from __future__ import annotations

from . import store

WIKI_EN = {
    "2020": [276137, 277123, 233114, 242444, 244422, 207483, 206641, 201959, 228918, 240979, 229255, 219651],
    "2021": [219520, 204483, 223346, 184313, 180279, 171709, 302008, 358259, 350333, 328145, 305126, 302930],
    "2022": [354089, 386514, 482516, 443032, 434343, 421482, 395263, 479483, 550500, 511869, 501863, 461950],
    "2023": [347639, 425620, 566455, 553829, 655257, 696242, 715551, 631020, 505577, 533675, 537255, 522816],
    "2024": [626726, 524445, 519588, 455129, 415549, 307168, 283842, 293080, 312003, 340363, 363899, 307977],
    "2025": [402159, 365248, 348376, 294960, 295206, 272443, 288589, 296561, 334185, 349106, 323056, 325445],
    "2026": [344166, 345208, 370062, 306610, 340860, 287566, 272865, 325581, 530559, 506120, 408293, None],
}

WIKI_RU = {
    "2020": [35597, 32162, 31107, 44278, 41239, 27879, 21091, 18591, 37177, 40545, 39074, 47324],
    "2021": [34060, 33197, 36386, 37108, 36104, 27759, 21282, 23169, 38166, 40634, 44805, 42014],
    "2022": [28978, 27572, 28867, 33158, 33175, 25463, 18241, 20431, 35226, 38232, 43963, 43886],
    "2023": [41943, 59773, 71001, 66663, 68741, 49017, 40184, 37540, 59881, 75359, 75417, 80125],
    "2024": [74358, 74646, 63689, 66511, 68688, 42489, 30496, 37662, 56099, 65978, 71622, 72557],
    "2025": [79601, 77590, 67249, 68779, 55347, 45142, 41109, 46574, 54984, 75581, 76307, 73596],
    "2026": [70242, 63218, 63655, 62219, 56820, 44093, 40105, None, 65120, 75589, 58022, None],
}

WIKI_ZH = {
    "2020": [23608, 20192, 30603, 33223, 33286, 33106, 23679, 20302, 32181, 34219, 37198, 33746],
    "2021": [27562, 24110, 41543, 43559, 39078, 45381, 24092, 22981, 32865, 40247, 40984, 36070],
    "2022": [29097, 22287, 30523, 29731, 18613, 17896, 10859, 9885, 16903, 20703, 20322, 20150],
    "2023": [15470, 28181, 33972, 31124, 39224, 32087, 26986, 22198, 21550, 26790, 26839, 30925],
    "2024": [30690, 24146, 40383, 33494, 35740, 53988, 25486, 21639, 24421, 23345, 26409, 27698],
    "2025": [25393, 29765, 28664, 22894, 27551, 17570, 15140, 16249, 18877, 20082, 23858, 27544],
    "2026": [19776, 15216, 21181, 18076, 30079, 21903, 16618, 15897, 18609, 18596, 17258, None],
}

USD_RUB = {
    "2021": [74.35, 74.37, 74.54, 76.07, 73.92, 72.55, 73.99, 73.63, 72.90, 71.33, 72.92, 73.89],
    "2022": [76.63, 78.98, 110.17, 79.81, 64.87, 57.76, 59.94, 60.85, 60.10, 62.09, 61.09, 66.71],
    "2023": [70.04, 73.59, 76.38, 81.31, 79.32, 83.95, 90.68, 95.80, 96.67, 97.11, 90.39, 91.20],
    "2024": [89.45, 91.81, 91.88, 93.08, 90.92, 88.11, 87.48, 89.38, 91.37, 96.50, 101.10, 103.53],
    "2025": [102.70, 92.32, 85.87, 83.42, 80.64, 78.85, 78.93, 80.13, 82.93, 80.83, 80.21, 78.57],
    "2026": [78.00, 76.87, 80.61, 76.68, 72.87, 73.87, 77.93, 83.48, 84.84, 82.96, None, None],
}

BTC = {
    "2023": [None, None, None, None, None, None, None, None, 26962.56, 34639.77, 37723.96, 42283.58],
    "2024": [42580.00, 61130.98, 71280.01, 60672.00, 67540.01, 62772.01, 64628.00, 58973.99, 63327.59, 70292.01, 96407.99, 93576.00],
    "2025": [102429.56, 84349.94, 82550.01, 94172.00, 104591.88, 107146.50, 115764.08, 108246.35, 114048.93, 109608.01, 90360.00, 87648.22],
    "2026": [78741.09, 66973.26, 68284.48, 76346.57, 73674.39, 58624.71, 62887.88, 78581.29, 83623.60, 77582.02, None, None],
}

# OpenAlex, group_by=publication_year, title/abstract contains "artificial intelligence".
RESEARCH = {
    2015: 4895,
    2016: 5892,
    2017: 8626,
    2018: 15895,
    2019: 25285,
    2020: 37579,
    2021: 48943,
    2022: 58999,
    2023: 90027,
    2024: 148566,
    2025: 252231,
    2026: 357265,
}


def _from_year_map(data: dict[str, list[float | None]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for year, values in data.items():
        for index, value in enumerate(values, start=1):
            if value is None:
                continue
            out[f"{year}-{index:02d}-01"] = float(value)
    return out


def main() -> None:
    wikipedia = {
        month: WIKI_EN[y][i] + WIKI_RU[y][i] + WIKI_ZH[y][i]
        for y in WIKI_EN
        for i, month in enumerate([f"{y}-{m:02d}-01" for m in range(1, 13)])
        if WIKI_EN[y][i] is not None and WIKI_RU[y][i] is not None and WIKI_ZH[y][i] is not None
    }
    store.save("attention.wikipedia_ai", wikipedia)
    store.save("attention.wikipedia_en", _from_year_map(WIKI_EN))
    store.save("attention.wikipedia_ru", _from_year_map(WIKI_RU))
    store.save("attention.wikipedia_zh", _from_year_map(WIKI_ZH))
    store.save("market.usd_rub", _from_year_map(USD_RUB))
    store.save("market.btc_usd", _from_year_map(BTC))
    store.save(
        "research.ai_articles_year",
        {f"{year}-01-01": float(count) for year, count in RESEARCH.items()},
    )
    # Seed the attention pillar with the news series once GDELT answers; until
    # then the pillar runs on encyclopedic attention alone.
    print("seeded:", {k: len(store.load(k)) for k in ("attention.wikipedia_ai", "market.usd_rub", "market.btc_usd", "research.ai_articles_year")})


if __name__ == "__main__":
    main()
