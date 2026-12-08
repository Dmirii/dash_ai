# AIDX — индекс развития и внедрения ИИ

Дашборд одного числа: насколько искусственный интеллект вошёл в жизнь.
Три слоя (внимание, внедрение, инновации), рыночный контекст (биткойн,
доллар/рубль, чипы, память) и таймлайн событий — на русском, английском и китайском.

```
pipeline/   сбор и расчёт индекса (Python, без зависимостей)
  aidx/     net, sources, index, site, publish, seed_data
  data/     series/*.csv — сырые месячные ряды, events.json — таймлайн
site/       Vite + React + TypeScript, статика для GitHub Pages
  src/      App, LineChart, Charts, i18n, lib
  public/   data/*.json, llms.txt, robots.txt, sitemap.xml, <lang>/index.md
docs/       CONCEPT.md — решения и открытые вопросы
```

## Как это работает

1. **GitHub Actions (`.github/workflows/data.yml`)** каждый день тянет открытые
   источники: Wikimedia Pageviews, GDELT, npm, PyPI, Hugging Face, OpenAlex,
   Банк России / FRED, Binance, Yahoo Finance.
2. Python-пайплайн складывает месячные ряды в `pipeline/data/series/*.csv`,
   считает индекс, корреляции, прогноз и события, публикует `site/public/data/*.json`,
   `llms.txt`, `sitemap.xml` и markdown-версии страниц, затем коммитит результат.
3. **`deploy.yml`** проверяет дашборд headless-тестом (`npm run smoke`) и выкладывает
   статику на GitHub Pages: `/ru/`, `/en/`, `/zh/`.

## Индекс

```
AIDX = 0.30 · Внимание + 0.40 · Внедрение + 0.30 · Инновации      (0…100)
```

* **Внимание** — упоминания ИИ в мировых новостях (GDELT) + просмотры статей об ИИ
  в en/ru/zh Википедии.
* **Внедрение** — скачивания ИИ-библиотек: npm `openai`, npm `langchain`, PyPI `transformers`.
* **Инновации** — новые модели на Hugging Face + научные работы по ИИ (OpenAlex).

Каждая метрика нормализуется по собственным 5–95 процентилям истории.
Веса и пороги — в одном файле: `pipeline/aidx/config.py`. Разложение аддитивно:
вклад слоёв складывается в значение, это видно в блоке «Из чего сложился последний месяц».

Цены **не входят** в индекс: биткойн, USD/RUB, корзина чипмейкеров и памяти — отдельный
рыночный контекст для корреляций, иначе индекс стал бы прокси рынка.

## Локальный запуск

```bash
cd site
npm install
npm run dev        # http://0.0.0.0:5173
npm run smoke      # headless-проверка рендера на реальных JSON
npm run build

cd ../pipeline
python3 -m aidx.collect        # обновить источники (нужен интернет)
python3 -m aidx.site           # пересчитать JSON для дашборда
python3 -m aidx.publish        # llms.txt, sitemap, markdown
python3 -m aidx.backfill wikipedia   # длинная история Википедии
```

## Открытость для краулеров

`robots.txt` разрешает всех, включая GPTBot, ClaudeBot, PerplexityBot, Google-Extended,
CCBot, Bytespider и Яндекс; `robots` meta — `index, follow, max-image-preview:large`.
Для машин добавлены `llms.txt`, `llms-full.txt`, `sitemap.xml`, JSON-LD `Dataset`
и markdown-версии страниц. Данные — обычные JSON по стабильным путям: это и есть API.

## Лицензия

Данные — CC BY 4.0. Код — MIT. Индекс — исследовательский инструмент, не инвестиционная
рекомендация. Подробности и ограничения: `docs/CONCEPT.md`.
