# AIDX — AI attention and usage index

Current value: **89.0 / 100** (2026-10-01).

Layers:

- Attention: 72.6 (weight 0.40)
- Developer activity proxy: 100.0 (weight 0.60)

## Published calculation

This shows the published month and weights from index.json; display values are rounded for readability. The scale combines p05–p95-normalised metrics; 100 is not necessarily the composite's historical high. npm downloads proxy developer activity, not AI-use shares; surveys are separate.

- Published total (2026-10-01): **AIDX 89.04 / 100**; unrounded 89.03987909.

| layer | score 0–100 | configured / effective weight | contribution |
| --- | ---: | ---: | ---: |
| Attention | 72.60 | 0.40 / 0.40 | 29.0399 |
| Developer activity proxy | 100.00 | 0.60 / 0.60 | 60.0000 |

| metric and source | history / window / anchor sample | p05–p95 (source units) | value → score | configured / effective layer weight | contribution |
| --- | --- | ---: | --- | ---: | ---: |
| `attention.ai_news` (Attention) — AI mentions in world news (GDELT 2.0 Doc API) | 119 / 83 / 83 | 965.63–3628.14 (p5–p95) | 2721.39 → 65.94 | 0.50 / 0.50 | 13.1888 |
| `attention.wikipedia_ai` (Attention) — AI article views (en+ru+zh) (Wikimedia Pageviews API) | 137 / 83 / 83 | 262109.00–688825.00 (p5–p95) | 600305.00 → 79.26 | 0.50 / 0.50 | 15.8511 |
| `adoption.npm_openai` (Developer activity proxy) — npm downloads: openai (npm registry downloads API) | 95 / 83 / 77 | 9.00–136794779.00 (p5–p95) | 227205836.00 → 100.00 | 0.50 / 0.50 | 30.0000 |
| `adoption.npm_langchain` (Developer activity proxy) — npm downloads: langchain (npm registry downloads API) | 95 / 83 / 45 | 290953.40–13900152.80 (p5–p95) | 16968060.00 → 100.00 | 0.50 / 0.50 | 30.0000 |

### Not in this calculation

| metric | points | reason for exclusion |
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

Normalisation: p5–p95 anchors use the aligned monthly window 2020-01-01–2026-11-01; at least 24 points are required. Download zeros before the first non-zero observation are omitted from the anchor sample.
- Full machine-readable trace: [https://aidx.space/data/index.json](https://aidx.space/data/index.json).

Recent events:

- 2026-12-01 — Google doubles Gemini 4 Carbon and Argon prices
- 2026-11-17 — GPT-6.2 Astra and Sol
- 2026-11-09 — Claude Fable 5.2 becomes Anthropic's top model
- 2026-10-13 — Gemini 4 Argon opens to all paying users
- 2026-10-12 — Meta ships Muse Wonder
- 2026-09-03 — OpenAI releases GPT-6 Astra
- 2025-11-24 — Anthropic ships Claude Opus 4.5
- 2025-08-07 — GPT-5: one system with routing
- 2025-07-09 — NVIDIA is the first $4T company
- 2025-06-13 — Israel strikes Iran: escalation and oil

Data: [index.json](https://aidx.space/data/index.json), [meta.json](https://aidx.space/data/meta.json), [events.json](https://aidx.space/data/events.json), [llms.txt](https://aidx.space/llms.txt).

Methodology 0.2.0, licence CC BY 4.0.
