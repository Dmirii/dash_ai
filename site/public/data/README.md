# AIDX — what is in this folder

Published index for **октябрь 2026**: **89.0 / 100**, methodology version **0.2.0**, data collected on **2026-12-10**. Live page: https://aidx.space

## Files

| file | what it is |
| --- | --- |
| `aidx.csv` | Monthly series, one row per month, one column per layer and metric. |
| `cite.json` | Ready-to-paste citation in ru/en/zh plus the numbers a chart needs labelled. |
| `index.json`, `components.json`, … | The same payloads the page renders, unconverted. |

## Columns in `aidx.csv`

- `date` — first day of the month; the index is monthly.
- `aidx` — the published composite, 0–100, 100 = historical high.
- `layer.*` — the two layers the composite is built from. The published value is `0.4 * attention + 0.6 * adoption`, rounded to two decimals.
- `metric.*` — the individual series, already normalised to 0–100 where the source is a share.
An empty cell means the metric did not exist that month, which is not the same as zero.

## How to read the number

AIDX is an *index*, not a percentage of anything. 89 means the phenomenon is at 89 out of
its own historical maximum; the page's percentile line says how unusual that is for the
series itself. It does not say what share of companies adopted AI.

## Licence and attribution

Data: CC BY 4.0. Attribute as: “AIDX — AI development and adoption index, октябрь 2026, method 0.2.0, https://aidx.space”. A citation is also in `cite.json`.

## Sources

- Bank of Russia XML API
- Binance public API
- GDELT 2.0 Doc API
- OpenAlex API
- Wikimedia Pageviews API
- Yahoo Finance chart API
- npm registry downloads API
- pypistats.org API

Each source keeps its own licence and terms; AIDX redistributes derived monthly values,
not the raw upstream tables.
