# AIDX — 人工智能关注度与使用度指数

当前数值: **89.0 / 100** (2026-10-01).

各层:

- 关注度: 72.6 (权重 0.40)
- 开发者活动代理指标: 100.0 (权重 0.60)

## 已发布的计算过程

这里列出 index.json 中当前发布月份和权重；显示值为便于阅读而舍入。综合尺度由按 p05–p95 归一化的指标加权组成；100 不一定是综合指数的历史最高值。npm 下载量代理开发者活动，不代表 AI 使用比例；调查另行发布。

- 发布总值 (2026-10-01): **AIDX 89.04 / 100**; 未舍入 89.03987909.

| 层 | 0–100 得分 | 设定 / 实际权重 | 贡献 |
| --- | ---: | ---: | ---: |
| 关注度 | 72.60 | 0.40 / 0.40 | 29.0399 |
| 开发者活动代理指标 | 100.00 | 0.60 / 0.60 | 60.0000 |

| 指标与来源 | 历史点数 / 窗口 / 锚点样本 | p05–p95（来源单位） | 数值 → 得分 | 层内设定 / 实际权重 | 贡献 |
| --- | --- | ---: | --- | ---: | ---: |
| `attention.ai_news` (关注度) — 全球新闻中的人工智能提及量 (GDELT 2.0 Doc API) | 119 / 83 / 83 | 965.63–3628.14 (p5–p95) | 2721.39 → 65.94 | 0.50 / 0.50 | 13.1888 |
| `attention.wikipedia_ai` (关注度) — 人工智能条目浏览量（英+俄+中） (Wikimedia Pageviews API) | 137 / 83 / 83 | 262109.00–688825.00 (p5–p95) | 600305.00 → 79.26 | 0.50 / 0.50 | 15.8511 |
| `adoption.npm_openai` (开发者活动代理指标) — npm 包 openai 下载量 (npm registry downloads API) | 95 / 83 / 77 | 9.00–136794779.00 (p5–p95) | 227205836.00 → 100.00 | 0.50 / 0.50 | 30.0000 |
| `adoption.npm_langchain` (开发者活动代理指标) — npm 包 langchain 下载量 (npm registry downloads API) | 95 / 83 / 45 | 290953.40–13900152.80 (p5–p95) | 16968060.00 → 100.00 | 0.50 / 0.50 | 30.0000 |

### 未纳入本次计算

| 指标 | 点数 | 排除原因 |
| --- | ---: | --- |
| `attention.wikipedia_en` — “Artificial intelligence” 条目浏览量（英） | 137 | 已计入 Wikimedia 汇总指标（英、俄、中）；不再单独计入，以免重复计算浏览量。 |
| `attention.wikipedia_ru` — “人工智能” 条目浏览量（俄） | 137 | 已计入 Wikimedia 汇总指标（英、俄、中）；不再单独计入，以免重复计算浏览量。 |
| `attention.wikipedia_zh` — “人工智能” 条目浏览量（中） | 137 | 已计入 Wikimedia 汇总指标（英、俄、中）；不再单独计入，以免重复计算浏览量。 |
| `attention.crypto_news` — 全球新闻中加密货币提及量 | 119 | 用于与 AI 关注度比较的对照序列，不属于 AIDX 综合指数。 |
| `adoption.pypi_transformers` — PyPI 包 transformers 下载量 | 6 | 仅有 6 个月度数据点；至少需要 24 个才能纳入。 |
| `innovation.hf_models_cum` — Hugging Face 每日新增模型 | 0 | 当前双层综合指数不包含此指标；其序列目前也没有数据点，因此未分配权重。 |
| `research.ai_articles_year` — 人工智能研究论文数（OpenAlex，年度） | 12 | 独立的研究背景序列，不属于 AIDX 当前的任一层。 |
| `market.btc_usd` — 比特币（美元） | 120 | 用于图表和相关性分析的市场背景数据；价格不会纳入 AIDX。 |
| `market.usd_rub` — 美元/卢布（月均，俄罗斯央行） | 70 | 用于图表和相关性分析的市场背景数据；价格不会纳入 AIDX。 |
| `market.ai_chips` — 芯片制造商股票篮子（100 = 起点） | 120 | 用于图表和相关性分析的市场背景数据；价格不会纳入 AIDX。 |
| `market.memory_basket` — 存储芯片厂商股票篮子（100 = 起点） | 121 | 用于图表和相关性分析的市场背景数据；价格不会纳入 AIDX。 |
| `market.dram_contract` — DRAM 合约价（人工整理） | 0 | 用于图表和相关性分析的市场背景数据；价格不会纳入 AIDX。 |

归一化: p5–p95 锚点使用 2020-01-01–2026-11-01 的对齐月度窗口；至少需要 24 个数据点。首次非零观测之前的下载零值不纳入锚点样本。
- 完整的机器可读追踪数据: [https://aidx.space/data/index.json](https://aidx.space/data/index.json).

近期事件:

- 2026-12-01 — 谷歌将 Gemini 4 Carbon 与 Argon 价格翻倍
- 2026-11-17 — GPT-6.2 Astra 与 Sol
- 2026-11-09 — Claude Fable 5.2 成为 Anthropic 最强模型
- 2026-10-13 — Gemini 4 Argon 向所有付费用户开放
- 2026-10-12 — Meta 发布 Muse Wonder
- 2026-09-03 — OpenAI 发布 GPT-6 Astra
- 2025-11-24 — Anthropic 发布 Claude Opus 4.5
- 2025-08-07 — GPT-5：具备路由的统一系统
- 2025-07-09 — 英伟达成为首家 4 万亿美元公司
- 2025-06-13 — 以色列空袭伊朗：升级与油价

数据: [index.json](https://aidx.space/data/index.json), [meta.json](https://aidx.space/data/meta.json), [events.json](https://aidx.space/data/events.json), [llms.txt](https://aidx.space/llms.txt).

方法版本 0.2.0, 许可 CC BY 4.0.
