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
  public/   data/*.json, llms.txt, robots.txt, sitemap.xml, feed.xml, humans.txt,
            security.txt, <lang>/index.md, <lang>/index.txt, <lang>/about.html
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
AIDX = 0.4 · Внимание + 0.6 · Внедрение                                (0…100)
```

* **Внимание** — упоминания ИИ в мировых новостях (GDELT) + просмотры статей об ИИ
  в en/ru/zh Википедии, веса поровну.
* **Внедрение** — скачивания ИИ-библиотек: npm `openai`, npm `langchain`, веса поровну.

Три правила, которые важнее самих весов:

1. **Ряд короче 24 месяцев не участвует.** Процентили по шести точкам — это шум с
   подписью 0–100. Из-за этого правила из расчёта вышел PyPI `transformers`.
2. **Процентили считаются с первого ненулевого месяца.** До появления пакета его
   скачивания — нули, и это не «низшая точка истории», а её отсутствие.
3. **Слой без истории убран, а не оставлен пустым.** «Инновации» (Hugging Face) не
   накапливали историю, а вес 0.30 молча перенормировался: на каждой строке
   опубликованные веса не совпадали с арифметикой. Слой вернётся, когда наберёт
   24 месяца.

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

## Кому отвечать за число

Индекс подписан человеком, а не проектом: у него есть автор, страница о проекте в трёх
языках (`/<lang>/about.html`), `humans.txt`, `feed.xml` и `security.txt`.

**Дмитрий Антонов** — инженер-программист, автор методики.

| | |
|---|---|
| Почта | dimaa@dimaa.ru |
| Страница контактов | https://dimaa.ru/contact.html |
| Telegram | https://t.me/Dimaa_ru |
| GitHub | https://github.com/Dmirii |
| VK | https://vk.com/dimaa_ru |
| LinkedIn | https://www.linkedin.com/in/dimaa-ru/ |
| Телефон | +7 (911) 733-55-15 — только для издателей, СМИ и мероприятий |

## Чего на сайте нет (и почему)

Дашборд — React-приложение: в HTML приходит пустой `<div>`, всё остальное рисует скрипт.
Краулер, который не выполняет JavaScript, увидел бы заглушку. Поэтому рядом лежат
**одностраничные текстовые версии**: `/<lang>/index.txt` — весь смысл страницы словами,
`/<lang>/about.html` — кто это сделал, `llms.txt` — вход для машин. Они статические,
их отдаёт тот же деплой, и они не могут разойтись с числами: генерирует их тот же
`publish.py`, а `npm run smoke` падает, если они перестанут сходиться.

## Лицензия

Данные — CC BY 4.0. Код — MIT. Индекс — исследовательский инструмент, не инвестиционная
рекомендация. Подробности и ограничения: `docs/CONCEPT.md`.
