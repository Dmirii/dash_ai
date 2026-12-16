# AIDX — what is in this folder

Published index for **2026-10**: **89.0 / 100**, methodology version **0.2.0**, data collected on **—**. Live page: https://aidx.space

## Files

| file | what it is |
| --- | --- |
| `aidx.csv` | Monthly series, one row per month, one column per layer and metric. |
| `cite.json` | Ready-to-paste citation in ru/en/zh plus the numbers a chart needs labelled. |
| `index.json`, `components.json`, … | The same payloads the page renders, unconverted. |

## Columns in `aidx.csv`

- `date` — first day of the month; the index is monthly.
- `aidx` — the published composite on a bounded 0–100 scale; 100 is not necessarily an observed historical maximum.
- `layer.*` — the attention layer and the developer-activity proxy layer. The published value is `0.4 * attention + 0.6 * adoption` (the stable CSV id for the proxy), rounded to two decimals.
- `metric.*` — monthly component scores already normalised to 0–100, not raw download counts.
An empty cell means the metric did not contribute that month, which is not the same as zero.

## Current calculation

The published value for 2026-10 is 89.0 / 100 (89.04 to two decimals); the unrounded sum is 89.03987909.
The `adoption` layer uses npm package downloads as a proxy for developer activity; downloads can include CI, mirrors and automation and are not counts or shares of people or organisations using AI.

| layer | score (0–100) | configured / effective weight | contribution |
| --- | ---: | ---: | ---: |
| Attention | 72.6 | 0.4 / 0.4 | 29.0399 |
| Developer activity proxy | 100 | 0.6 / 0.6 | 60 |
| **Total** |  | 1.00 / 1.00 | **89.04** |

Included metrics and their normalisation bounds (source units):

| layer | metric | history / window / anchor sample | p05–p95 | current value → score | configured / effective layer weight | composite contribution |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Attention | `attention.ai_news` — AI mentions in world news (GDELT 2.0 Doc API) | 119 / 83 / 83 | 965.63–3628.14 (p5–p95) | 2721.39 → 65.94 | 0.5 / 0.5 | 13.1888 |
| Attention | `attention.wikipedia_ai` — AI article views (en+ru+zh) (Wikimedia Pageviews API) | 137 / 83 / 83 | 262109–688825 (p5–p95) | 600305 → 79.26 | 0.5 / 0.5 | 15.8511 |
| Developer activity proxy | `adoption.npm_openai` — npm downloads: openai (npm registry downloads API) | 95 / 83 / 77 | 9–136794779 (p5–p95) | 227205836 → 100 | 0.5 / 0.5 | 30 |
| Developer activity proxy | `adoption.npm_langchain` — npm downloads: langchain (npm registry downloads API) | 95 / 83 / 45 | 290953.4–13900152.8 (p5–p95) | 16968060 → 100 | 0.5 / 0.5 | 30 |

Excluded series and reasons:

| metric | points | reason |
| --- | ---: | --- |
| `attention.wikipedia_en` — Views of “Artificial intelligence” (en) | 137 | Already included in the combined Wikimedia metric (en+ru+zh); not counted separately to avoid double-counting views. |
| `attention.wikipedia_ru` — Views of “Artificial intelligence” (ru) | 137 | Already included in the combined Wikimedia metric (en+ru+zh); not counted separately to avoid double-counting views. |
| `attention.wikipedia_zh` — Views of “人工智能” (zh) | 137 | Already included in the combined Wikimedia metric (en+ru+zh); not counted separately to avoid double-counting views. |
| `attention.crypto_news` — Crypto mentions in world news | 119 | A control series for comparison with AI attention; not an input to the AIDX composite. |
| `adoption.pypi_transformers` — PyPI downloads: transformers | 6 | Only 6 monthly points; at least 24 are required for inclusion. |
| `innovation.hf_models_cum` — New Hugging Face models per day | 0 | There is no layer for this metric in the current two-layer composite; its series also has no points, so no weight is allocated. |
| `research.ai_articles_year` — AI research works (OpenAlex, yearly) | 12 | A separate research-context series; it is not part of either current AIDX layer. |
| `market.btc_usd` — Bitcoin, USD | 120 | Market context for charts and correlations; prices are deliberately outside AIDX. |
| `market.usd_rub` — USD/RUB (monthly average, Bank of Russia) | 70 | Market context for charts and correlations; prices are deliberately outside AIDX. |
| `market.ai_chips` — AI chipmakers basket (100 = start) | 120 | Market context for charts and correlations; prices are deliberately outside AIDX. |
| `market.memory_basket` — Memory makers basket (100 = start) | 121 | Market context for charts and correlations; prices are deliberately outside AIDX. |
| `market.dram_contract` — DRAM contract price (curated series) | 0 | Market context for charts and correlations; prices are deliberately outside AIDX. |

Normalisation uses the aligned monthly reference window 2020-01-01–2026-11-01, with p5–p95 anchors and a minimum of 24 history points. Zero download months before a series first becomes non-zero are excluded from its anchor sample.

## How to read the number

AIDX is an *index*, not a percentage. Its 0–100 scale combines component scores normalised
to their own p05–p95 reference ranges; 100 is a clipped upper anchor, not necessarily the
composite's historical maximum. It does not report the share of people or organisations using AI.

## Licence and attribution

Data: CC BY 4.0. Attribute as: “AIDX — AI attention and developer-activity proxy composite, 2026-10, method 0.2.0, https://aidx.space”. A citation is also in `cite.json`.

## Sources

- GDELT 2.0 Doc API
- Wikimedia Pageviews API
- npm registry downloads API

Each source keeps its own licence and terms; AIDX redistributes derived monthly values,
not the raw upstream tables.
