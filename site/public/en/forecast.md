# AIDX — 3-month forecast of the AI adoption index

Trend and interval computed from the same series as the index itself. Updated daily.

- Current value: **73.6 / 100** (2026-10-01)
- trend, points per month: 1.68

## Month by month

| month | value | lower bound | upper bound |
| --- | --- | --- | --- |
| 2026-11 | 75.3 | 62.2 | 88.4 |
| 2026-12 | 76.9 | 58.4 | 95.5 |
| 2027-01 | 78.6 | 55.9 | 100.0 |

## Backtest

- mean error of the trend: 5.3
- mean error of a random walk: 5.2
- the trend does not beat a random walk (`no`)

## How to read it

The interval is widened by the error the model made in the backtest. While the trend does not beat a random walk, the number is a continuation of the current level with honest uncertainty, not a prediction.

## Events that can move the index

- 2026-12-01 [money] Google doubles Gemini 4 Carbon and Argon prices — https://tecadmin.net/november-2026-ai-model-releases/
- 2026-11-17 [model] GPT-6.2 Astra and Sol — https://tecadmin.net/november-2026-ai-model-releases/
- 2026-11-09 [model] Claude Fable 5.2 becomes Anthropic's top model — https://tecadmin.net/november-2026-ai-model-releases/
- 2026-10-13 [model] Gemini 4 Argon opens to all paying users — https://local-ai-zone.github.io/blog/October_2026_AI_Model_Updates.html
- 2026-10-12 [model] Meta ships Muse Wonder — https://tecadmin.net/november-2026-ai-model-releases/
- 2026-09-03 [model] OpenAI releases GPT-6 Astra — https://intelsi.si/timeline
- 2025-11-24 [model] Anthropic ships Claude Opus 4.5 — https://www.anthropic.com/news
- 2025-08-07 [model] GPT-5: one system with routing — https://openai.com/index/introducing-gpt-5/

## Data

- [https://aidx.space/data/forecast.json](https://aidx.space/data/forecast.json) — Month by month + Backtest
- [https://aidx.space/data/index.json](https://aidx.space/data/index.json) — Current value
- [https://aidx.space/llms.txt](https://aidx.space/llms.txt) — machine-readable description

Methodology 0.1.0, data CC BY 4.0, generated 2026-12-09T18:09:44+00:00.
