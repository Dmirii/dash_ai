export type Lang = "ru" | "en" | "zh";

export const LANGS: { id: Lang; label: string; htmlLang: string }[] = [
  { id: "ru", label: "Русский", htmlLang: "ru" },
  { id: "en", label: "English", htmlLang: "en" },
  { id: "zh", label: "中文", htmlLang: "zh-Hans" },
];

type Dict = Record<string, string>;

const ru: Dict = {
  "brand.tagline": "индекс развития и внедрения ИИ",
  "brand.method": "методика",
  "brand.data": "данные",
  "brand.github": "GitHub",
  "hero.kicker": "Открытый индекс · обновляется из открытых источников",
  "hero.title": "Насколько ИИ уже вошёл в жизнь",
  "hero.subtitle":
    "Один сводный показатель из трёх слоёв — внимания, внедрения и инноваций — плюс рыночный контекст и таймлайн событий. Всё считается из открытых данных, веса видны, методика проверяема.",
  "hero.cta.explore": "Смотреть динамику",
  "hero.cta.method": "Как считается",

  "kpi.index": "AIDX",
  "kpi.index.hint": "0–100, 100 = исторический максимум",
  "kpi.month": "к прошлому месяцу",
  "kpi.year": "к прошлому году",
  "kpi.percentile": "процентиль истории",
  "kpi.ath": "исторический максимум",

  "ens.method": "Методика",
  "ens.weights_short": "веса",
  "ens.ensemble_title": "Ансамбль методик",
  "ens.ensemble_sub": "одни и те же данные при пяти защитимых взвешиваниях. Значение, которое держится только при одном наборе весов, — не вывод.",
  "ens.spread": "разброс между методиками",
  "ens.median": "медиана",
  "ens.range": "диапазон",
  "ens.robust": "вывод устойчив",
  "ens.insufficient": "недостаточно слоёв для проверки",
  "ens.sensitive": "умеренно чувствителен",
  "ens.weight_dependent": "зависит от весов",
  "ens.method_note": "Базовая методика остаётся главным числом; остальные — проверка на чувствительность. Переключение меняет весь дашборд.",
  "ens.current": "действует",
  "reg.title": "Регионы и контроль",
  "reg.sub": "слой внимания по географии: один и тот же метод, разные аудитории. Крипта — контрольный ряд: если ИИ просто «ещё один хайп», кривые будут двигаться похоже.",
  "reg.note": "Региональные индексы — только внимание (просмотры статей), без внедрения и инноваций: по странам открытых рядов для них пока нет.",
  "reg.no_data": "мало данных",
  "matrix.title": "Что с чем движется",
  "matrix.sub": "корреляции по месячным приростам — поиск связей, а не доказательство причин. Уровни не используются: они нестационарны.",
  "matrix.note":
    "Пирсон по месячным логарифмическим приростам. |r| выше примерно 2/√n стоит внимания, но не доказывает связь: перекрывающиеся окна и общие тренды дают ложные находки.",
  "matrix.scan": "Лидеры и лаги",
  "matrix.scan_sub": "лучший лаг и корреляция для каждой пары. Положительный лаг — первая колонка идёт раньше второй.",
  "matrix.pair": "пара",
  "matrix.lag": "лаг",
  "matrix.r": "r",
  "matrix.n": "n",
  "matrix.noise": "в пределах шума",
  "events.filter.corporate": "корпоративное",
  "events.filter.war": "войны",
  "events.reaction.title": "Реакция индекса",
  "events.reaction.sub": "средняя реакция внимания в окне ±3 месяца после события — по категориям.",
  "events.reaction.window": "реакция",
  "events.reaction.count": "событий",
  "events.reaction.none": "недостаточно событий с историей индекса",
  "events.detail.value": "индекс в месяц события",
  "events.detail.z": "насколько выше локальной нормы",
  "events.detail.after": "прирост за {n} мес",
  "events.detail.window_mean": "среднее в окне",
  "table.col.components": "компонент",
  "table.col.source": "источник",
  "table.col.fresh": "последние данные",
  "table.col.points": "точек",
  "table.col.spark": "динамика",
  "state.partial.title": "Индекс пока неполный.",
  "state.partial.body":
    "Часть слоёв ещё не собрана: пустые слои ({layers}) не участвуют, а веса доступных перенормируются на 1 — это видно в разбивке ниже. Источники уже в пайплайне, значения появятся после полного сбора.",
  "state.partial.empty": "нет данных",
  "chart.index.note_partial": "Пока часть слоёв пуста, их веса перенормируются на доступные — поэтому значение не равно сумме 0.3/0.4/0.3.",
  "pillar.attention": "Внимание",
  "pillar.adoption": "Внедрение",
  "pillar.innovation": "Инновации",
  "pillar.attention.desc": "о чём говорят: упоминания в новостях и просмотры энциклопедий",
  "pillar.adoption.desc": "чем пользуются: скачивания ИИ-библиотек разработчиками",
  "pillar.innovation.desc": "что создают: новые модели и научные работы",
  "pillar.variant_note": "Обоснование весов в выбранной методике",

  "chart.index.title": "Сводный индекс",
  "chart.index.subtitle": "AIDX и его вклад по слоям, помесячно",
  "chart.index.toggle.contrib": "Вклад слоёв",
  "chart.index.toggle.level": "Только индекс",
  "chart.index.note":
    "Шкала 0–100: робастная min-max нормализация по 5–95 процентилям истории каждой метрики.",

  "chart.waterfall.title": "Из чего сложился последний месяц",
  "chart.waterfall.subtitle": "аддитивное разложение: вклад каждого слоя и метрики в итоговое значение",

  "chart.attention.title": "Внимание: ИИ против крипты",
  "chart.attention.subtitle": "если хайп про ИИ — это просто ещё один хайп-цикл, кривая крипты это покажет",

  "chart.market.title": "Рыночный контекст",
  "chart.market.subtitle": "биткойн, доллар к рублю, чипмейкеры, память — вне индекса, только для сравнения",

  "chart.corr.title": "Корреляция с рынком",
  "chart.corr.subtitle":
    "Пирсон по месячным приростам, лаг в месяцах: положительный лаг — рынок движется раньше индекса",
  "chart.corr.levels": "уровни",
  "chart.corr.growth": "приросты",
  "chart.corr.best": "лучший лаг",
  "chart.corr.none": "мало данных",

  "chart.forecast.title": "Прогноз на 3 месяца",
  "chart.forecast.subtitle": "линейный тренд с полосой 80% и честной проверкой против random walk",
  "chart.forecast.beats": "бьёт random walk",
  "chart.forecast.loses": "не бьёт random walk",
  "chart.forecast.mae": "MAE против random walk",
  "chart.forecast.caveat":
    "Помесячное разрешение, горизонт 3 месяца, события не моделируются. Если тренд не бьёт random walk, читайте проекцию как продолжение текущего уровня, а не как прогноз.",

  "events.title": "События и динамика",
  "events.subtitle":
    "Месяцы, в которых индекс отклонялся от локальной нормы. Отметки — проверяемые даты релизов, регуляторики и рыночных шоков.",
  "events.filter.all": "все",
  "events.filter.model": "модели",
  "events.filter.policy": "регуляция",
  "events.filter.chips": "чипы",
  "events.filter.money": "деньги",
  "events.z": "z-оценка",
  "events.source": "источник",

  "components.title": "Компоненты",
  "components.subtitle": "сырые ряды, на которых стоит индекс — каждый можно проверить",
  "components.freshness": "свежесть",
  "components.points": "точек",
  "components.manual": "курируемый ряд",
  "components.sampled": "выборочная оценка",

  "method.title": "Как это считается",
  "method.intro":
    "Индекс собран так, чтобы его можно было оспорить: все веса и пороги лежат в одном файле конфигурации, каждая метрика нормализуется по собственной истории, а рыночные цены в индекс не входят.",
  "method.step1.title": "1. Сбор",
  "method.step1.body":
    "GitHub Actions ежедневно тянет открытые источники: Wikimedia Pageviews, npm, PyPI, Hugging Face, OpenAlex, GDELT, Банк России, Binance, Yahoo Finance. Сырые месячные ряды лежат в репозитории в CSV.",
  "method.step2.title": "2. Нормализация",
  "method.step2.body":
    "Каждая метрика переводится в 0–100 по 5-му и 95-му процентилю своей истории. 100 значит «на историческом максимуме», а не «идеально».",
  "method.step3.title": "3. Взвешивание",
  "method.step3.body":
    "Внутри слоя метрики взвешиваются (например, npm openai 0.4, langchain 0.3, PyPI transformers 0.3), слои — между собой. Итог аддитивен: сумма вкладов равна значению индекса.",
  "method.step4.title": "4. Проверка",
  "method.step4.body":
    "Корреляции считаются по приростам с лагами, прогноз сравнивается с random walk. Если модель не лучше случайного блуждания — интерфейс говорит об этом прямо.",
  "method.limits.title": "Ограничения",
  "method.limits.body":
    "Корреляция не равна причинности. Ряды нестационарны, событие часто совпадает с трендом. Месячное разрешение скрывает внутримесячные шоки, а часть источников (GDELT, Hugging Face) — выборочные оценки, а не полный учёт. Цены в индекс не входят намеренно.",
  "method.weights": "Веса",
  "method.versions": "версия методики",

  "data.title": "Открытые данные",
  "data.subtitle":
    "Всё, что на этом экране, доступно машиночитаемо. Забирайте, цитируйте, пересчитывайте — лицензия CC BY 4.0.",
  "data.files": "Файлы",
  "data.license": "Лицензия данных",
  "data.api": "Это и есть API: статические JSON по стабильным путям.",

  "footer.built": "Данные обновляются автоматически из открытых источников",
  "footer.disclaimer":
    "Не инвестиционная рекомендация. Индекс — исследовательский инструмент, а не прогноз рынка.",
  "footer.llms": "llms.txt",
  "footer.sitemap": "sitemap",

  "lang.switch": "Язык",
  "state.loading": "Загружаем данные…",
  "state.error": "Не удалось загрузить данные. Проверьте соединение или откройте /data/index.json.",
  "state.no_data": "Данных пока нет — первый сбор ещё не прошёл.",
  "state.pillar_pending": "Слой наполнится после первого запуска ежедневного сбора — источники уже подключены.",
  "chart.waterfall.rounding": "шаг округления",
  "unit.views": "просмотры",
  "unit.downloads": "скачивания",
  "unit.usd": "USD",
  "unit.rub": "₽",
  "unit.index": "пункты",
  "unit.articles_world": "статьи",
  "unit.models": "модели",
  "unit.works": "работы",
};

const en: Dict = {
  "brand.tagline": "index of AI development & adoption",
  "brand.method": "methodology",
  "brand.data": "data",
  "brand.github": "GitHub",
  "hero.kicker": "Open index · refreshed from open sources",
  "hero.title": "How deeply has AI entered real life",
  "hero.subtitle":
    "One composite number built from three layers — attention, adoption and innovation — plus market context and an event timeline. Everything is computed from open data: weights are visible, the method is auditable.",
  "hero.cta.explore": "Explore the trend",
  "hero.cta.method": "How it is built",

  "kpi.index": "AIDX",
  "kpi.index.hint": "0–100, 100 = historical high",
  "kpi.month": "vs last month",
  "kpi.year": "vs last year",
  "kpi.percentile": "historical percentile",
  "kpi.ath": "all-time high",

  "ens.method": "Method",
  "ens.weights_short": "weights",
  "ens.ensemble_title": "Ensemble of methods",
  "ens.ensemble_sub": "the same data under five defensible weightings. A value that survives only one weight set is not a finding.",
  "ens.spread": "spread across methods",
  "ens.median": "median",
  "ens.range": "range",
  "ens.robust": "conclusion is robust",
  "ens.insufficient": "not enough layers to test",
  "ens.sensitive": "moderately sensitive",
  "ens.weight_dependent": "weight-dependent",
  "ens.method_note": "The balanced method stays the headline number; the rest are sensitivity checks. Switching re-renders the whole dashboard.",
  "ens.current": "active",
  "reg.title": "Regions and control",
  "reg.sub": "the attention layer by geography: same method, different audiences. Crypto is the control — if AI is just another hype cycle, the curves will move alike.",
  "reg.note": "Regional indices are attention-only (article views): open adoption and innovation series do not exist per country yet.",
  "reg.no_data": "not enough data",
  "matrix.title": "What moves with what",
  "matrix.sub": "correlations on monthly growth — a search for links, not proof of cause. Levels are avoided: they are non-stationary.",
  "matrix.note":
    "Pearson on monthly log growth. A |r| above ~2/sqrt(n) is worth a look, not a proof: overlapping windows and shared trends generate false leads.",
  "matrix.scan": "Leads and lags",
  "matrix.scan_sub": "best lag and correlation per pair. A positive lag means the first column moves earlier.",
  "matrix.pair": "pair",
  "matrix.lag": "lag",
  "matrix.r": "r",
  "matrix.n": "n",
  "matrix.noise": "within noise",
  "events.filter.corporate": "corporate",
  "events.filter.war": "wars",
  "events.reaction.title": "Index reaction",
  "events.reaction.sub": "average attention reaction in a ±3 month window after an event, by category.",
  "events.reaction.window": "reaction",
  "events.reaction.count": "events",
  "events.reaction.none": "not enough events with index history",
  "events.detail.value": "index in event month",
  "events.detail.z": "above local norm",
  "events.detail.after": "change over {n} mo",
  "events.detail.window_mean": "window mean",
  "table.col.components": "component",
  "table.col.source": "source",
  "table.col.fresh": "latest",
  "table.col.points": "points",
  "table.col.spark": "trend",
  "pillar.attention": "Attention",
  "pillar.adoption": "Adoption",
  "pillar.innovation": "Innovation",
  "pillar.attention.desc": "what people talk about: news mentions and encyclopedia views",
  "pillar.adoption.desc": "what people use: developers downloading AI libraries",
  "pillar.innovation.desc": "what gets built: new models and research papers",
  "pillar.variant_note": "Why these weights (selected method)",

  "chart.index.title": "Composite index",
  "chart.index.subtitle": "AIDX and its layer contributions, monthly",
  "chart.index.toggle.contrib": "Layer contributions",
  "chart.index.toggle.level": "Index only",
  "chart.index.note":
    "0–100 scale: robust min-max against 5–95th percentiles of each metric's own history.",
  "state.partial.title": "The index is not complete yet.",
  "state.partial.body":
    "Some layers are not collected yet: empty layers ({layers}) are left out and the weights of the others are renormalised to 1 — the breakdown below shows it. The sources are already in the pipeline and will report after a full collection.",
  "state.partial.empty": "no data yet",
  "chart.index.note_partial":
    "While some layers are empty, their weights are renormalised onto the available ones, so the value is not the plain 0.3/0.4/0.3 combination.",

  "chart.waterfall.title": "What made up the latest month",
  "chart.waterfall.subtitle": "additive decomposition: each layer's and metric's contribution to the total",

  "chart.attention.title": "Attention: AI vs crypto",
  "chart.attention.subtitle": "if AI hype is just another hype cycle, the crypto line will say so",

  "chart.market.title": "Market context",
  "chart.market.subtitle": "bitcoin, USD/RUB, chipmakers, memory — outside the index, for comparison only",

  "chart.corr.title": "Correlation with markets",
  "chart.corr.subtitle":
    "Pearson on monthly growth, lag in months: a positive lag means the market moves first",
  "chart.corr.levels": "levels",
  "chart.corr.growth": "growth",
  "chart.corr.best": "best lag",
  "chart.corr.none": "not enough data",

  "chart.forecast.title": "3-month forecast",
  "chart.forecast.subtitle": "linear trend with an 80% band, honestly backtested against a random walk",
  "chart.forecast.beats": "beats random walk",
  "chart.forecast.loses": "does not beat random walk",
  "chart.forecast.mae": "MAE vs random walk",
  "chart.forecast.caveat":
    "Monthly resolution, 3-month horizon, events not modelled. When the trend does not beat a random walk, read the projection as a continuation of the level, not a forecast.",

  "events.title": "Events and momentum",
  "events.subtitle":
    "Months where the index moved away from its local norm. Marks are verifiable dates of releases, regulation and market shocks.",
  "events.filter.all": "all",
  "events.filter.model": "models",
  "events.filter.policy": "policy",
  "events.filter.chips": "chips",
  "events.filter.money": "money",
  "events.z": "z-score",
  "events.source": "source",

  "components.title": "Components",
  "components.subtitle": "the raw series behind the index — each one is checkable",
  "components.freshness": "freshness",
  "components.points": "points",
  "components.manual": "curated series",
  "components.sampled": "sampled estimate",

  "method.title": "How it is computed",
  "method.intro":
    "The index is built to be argued with: every weight and threshold lives in one config file, each metric is normalised against its own history, and market prices stay out of the index.",
  "method.step1.title": "1. Collect",
  "method.step1.body":
    "GitHub Actions pulls open sources daily: Wikimedia Pageviews, npm, PyPI, Hugging Face, OpenAlex, GDELT, Bank of Russia, Binance, Yahoo Finance. Raw monthly series are committed as CSV.",
  "method.step2.title": "2. Normalise",
  "method.step2.body":
    "Each metric maps to 0–100 using the 5th and 95th percentiles of its own history. 100 means 'at the historical high', not 'perfect'.",
  "method.step3.title": "3. Weight",
  "method.step3.body":
    "Metrics are weighted inside a layer (e.g. npm openai 0.4, langchain 0.3, PyPI transformers 0.3), layers are weighted against each other. The result is additive: contributions sum to the index.",
  "method.step4.title": "4. Validate",
  "method.step4.body":
    "Correlations use growth rates with lags; the forecast is compared with a random walk. When the model fails to beat it, the UI says so.",
  "method.limits.title": "Limits",
  "method.limits.body":
    "Correlation is not causation. Series are non-stationary and events often coincide with trends. Monthly resolution hides intra-month shocks, and some sources (GDELT, Hugging Face) are sampled estimates rather than full counts. Prices are excluded from the index on purpose.",
  "method.weights": "Weights",
  "method.versions": "methodology version",

  "data.title": "Open data",
  "data.subtitle":
    "Everything on this screen is machine-readable. Take it, cite it, recompute it — CC BY 4.0.",
  "data.files": "Files",
  "data.license": "Data licence",
  "data.api": "This is the API: static JSON on stable paths.",

  "footer.built": "Data refreshes automatically from open sources",
  "footer.disclaimer":
    "Not investment advice. The index is a research instrument, not a market forecast.",
  "footer.llms": "llms.txt",
  "footer.sitemap": "sitemap",

  "lang.switch": "Language",
  "state.loading": "Loading data…",
  "state.error": "Could not load data. Check the connection or open /data/index.json.",
  "state.no_data": "No data yet — the first collection has not run.",
  "state.pillar_pending": "This layer fills in after the first scheduled collection — the sources are already wired.",
  "chart.waterfall.rounding": "rounding step",
  "unit.views": "views",
  "unit.downloads": "downloads",
  "unit.usd": "USD",
  "unit.rub": "₽",
  "unit.index": "pts",
  "unit.articles_world": "articles",
  "unit.models": "models",
  "unit.works": "works",
};

const zh: Dict = {
  "brand.tagline": "人工智能发展与普及指数",
  "brand.method": "方法论",
  "brand.data": "数据",
  "brand.github": "GitHub",
  "hero.kicker": "开放指数 · 数据来自公开来源，自动更新",
  "hero.title": "人工智能究竟多深地进入了现实",
  "hero.subtitle":
    "一个综合指标，由三层构成——关注度、普及度、创新力——外加市场背景与事件时间线。全部来自公开数据：权重可见，方法可复核。",
  "hero.cta.explore": "查看趋势",
  "hero.cta.method": "计算方法",

  "kpi.index": "AIDX",
  "kpi.index.hint": "0–100，100 = 历史最高",
  "kpi.month": "较上月",
  "kpi.year": "较去年",
  "kpi.percentile": "历史分位",
  "kpi.ath": "历史最高",

  "ens.method": "方法",
  "ens.weights_short": "权重",
  "ens.ensemble_title": "方法集成",
  "ens.ensemble_sub": "同一组数据在五种可辩护的权重下的结果。只在某一组权重下成立的数值，不算结论。",
  "ens.spread": "各方法之间的差距",
  "ens.median": "中位数",
  "ens.range": "区间",
  "ens.robust": "结论稳健",
  "ens.insufficient": "层数不足，无法检验",
  "ens.sensitive": "中度敏感",
  "ens.weight_dependent": "依赖权重",
  "ens.method_note": "均衡方法仍是头条数值；其余为敏感性检验。切换会重绘整个仪表盘。",
  "ens.current": "当前",
  "reg.title": "地区与对照",
  "reg.sub": "按地区拆分的关注度层：同一方法，不同受众。加密货币是对照组——若 AI 只是又一轮炒作，两条曲线会同步。",
  "reg.note": "地区指数只含关注度（条目浏览量）：目前没有分国家的开放普及与创新数据。",
  "reg.no_data": "数据不足",
  "matrix.title": "什么与什么同向",
  "matrix.sub": "基于月度增长率的相关系数——寻找关联，而非证明因果。不使用水平值：它们非平稳。",
  "matrix.note":
    "基于月度对数增长率的皮尔逊相关。|r| 超过约 2/√n 值得关注，但不构成证明：重叠窗口与共同趋势会产生假线索。",
  "matrix.scan": "领先与滞后",
  "matrix.scan_sub": "每对序列的最佳滞后与相关系数。正滞后表示第一列更早发生。",
  "matrix.pair": "组合",
  "matrix.lag": "滞后",
  "matrix.r": "r",
  "matrix.n": "n",
  "matrix.noise": "在噪声范围内",
  "events.filter.corporate": "公司治理",
  "events.filter.war": "战争",
  "events.reaction.title": "指数反应",
  "events.reaction.sub": "事件后 ±3 个月窗口内关注度的平均反应，按类别汇总。",
  "events.reaction.window": "反应",
  "events.reaction.count": "事件数",
  "events.reaction.none": "有指数历史的事件不足",
  "events.detail.value": "事件当月指数",
  "events.detail.z": "高于局部常态",
  "events.detail.after": "之后 {n} 个月累计",
  "events.detail.window_mean": "窗口均值",
  "table.col.components": "构成指标",
  "table.col.source": "来源",
  "table.col.fresh": "最新数据",
  "table.col.points": "数据点",
  "table.col.spark": "走势",
  "state.partial.title": "指数尚未完整。",
  "state.partial.body":
    "部分层尚未采集：空层（{layers}）不参与计算，可用层的权重重新归一化到 1——下方分解可见。数据源已接入管道，完整采集后会出现数值。",
  "state.partial.empty": "暂无数据",
  "chart.index.note_partial": "部分层为空时，其权重会按可用层重新归一化，因此数值目前不是 0.3/0.4/0.3 的组合。",
  "pillar.attention": "关注度",
  "pillar.adoption": "普及度",
  "pillar.innovation": "创新力",
  "pillar.attention.desc": "人们在谈论什么：新闻提及与百科浏览量",
  "pillar.adoption.desc": "人们在使用什么：开发者下载 AI 库",
  "pillar.innovation.desc": "人们在创造什么：新模型与论文",
  "pillar.variant_note": "所选方法的权重依据",

  "chart.index.title": "综合指数",
  "chart.index.subtitle": "AIDX 及其各层贡献（月度）",
  "chart.index.toggle.contrib": "各层贡献",
  "chart.index.toggle.level": "仅指数",
  "chart.index.note": "0–100：按每条指标自身历史的 5–95 分位做稳健 min-max 归一化。",

  "chart.waterfall.title": "最近一个月由什么构成",
  "chart.waterfall.subtitle": "加性分解：各层与各指标对总量的贡献",

  "chart.attention.title": "关注度：人工智能 vs 加密货币",
  "chart.attention.subtitle": "如果 AI 热潮只是又一个炒作周期，加密货币曲线会告诉你",

  "chart.market.title": "市场背景",
  "chart.market.subtitle": "比特币、美元/卢布、芯片股、存储——不进入指数，仅作对照",

  "chart.corr.title": "与市场的相关性",
  "chart.corr.subtitle": "按月度增长率计算的皮尔逊相关，滞后以月计：正滞后表示市场先行",
  "chart.corr.levels": "水平值",
  "chart.corr.growth": "增长率",
  "chart.corr.best": "最佳滞后",
  "chart.corr.none": "数据不足",

  "chart.forecast.title": "未来三个月预测",
  "chart.forecast.subtitle": "线性趋势 + 80% 区间，并与随机漫步做诚实比较",
  "chart.forecast.beats": "优于随机漫步",
  "chart.forecast.loses": "未能优于随机漫步",
  "chart.forecast.mae": "MAE 对比随机漫步",
  "chart.forecast.caveat":
    "月度分辨率、3 个月跨度，事件未纳入模型。当趋势未能优于随机漫步时，请把预测理解为当前水平的延续，而不是预报。",

  "events.title": "事件与动能",
  "events.subtitle": "指数偏离局部常态的月份。标注为可核实的发布、监管与市场冲击日期。",
  "events.filter.all": "全部",
  "events.filter.model": "模型",
  "events.filter.policy": "监管",
  "events.filter.chips": "芯片",
  "events.filter.money": "资本",
  "events.z": "z 值",
  "events.source": "来源",

  "components.title": "构成指标",
  "components.subtitle": "指数背后的原始序列——每条都可核查",
  "components.freshness": "最新数据",
  "components.points": "数据点",
  "components.manual": "人工整理序列",
  "components.sampled": "抽样估计",

  "method.title": "计算方法",
  "method.intro":
    "指数被设计成可以被质疑的：所有权重与阈值都在一个配置文件中，每条指标按自身历史归一化，市场价格不进入指数。",
  "method.step1.title": "1. 采集",
  "method.step1.body":
    "GitHub Actions 每日抓取公开来源：Wikimedia Pageviews、npm、PyPI、Hugging Face、OpenAlex、GDELT、俄罗斯央行、Binance、Yahoo Finance。月度原始序列以 CSV 提交。",
  "method.step2.title": "2. 归一化",
  "method.step2.body": "按每条指标自身历史的第 5 与第 95 分位映射到 0–100。100 表示“处于历史高位”，而非“完美”。",
  "method.step3.title": "3. 加权",
  "method.step3.body":
    "层内指标加权（如 npm openai 0.4、langchain 0.3、PyPI transformers 0.3），层间再加权。结果可加：各贡献之和等于指数值。",
  "method.step4.title": "4. 验证",
  "method.step4.body": "相关性用增长率并考虑滞后；预测与随机漫步对比。若模型无法胜出，界面会直接说明。",
  "method.limits.title": "局限",
  "method.limits.body":
    "相关不等于因果。序列非平稳，事件常与趋势重合。月度分辨率会掩盖月内冲击，部分来源（GDELT、Hugging Face）是抽样估计而非全量统计。价格被有意排除在指数之外。",
  "method.weights": "权重",
  "method.versions": "方法版本",

  "data.title": "开放数据",
  "data.subtitle": "屏幕上的一切都可机器读取。取用、引用、复算——CC BY 4.0。",
  "data.files": "文件",
  "data.license": "数据许可",
  "data.api": "这就是 API：稳定路径上的静态 JSON。",

  "footer.built": "数据从公开来源自动更新",
  "footer.disclaimer": "非投资建议。该指数是研究工具，不是市场预测。",
  "footer.llms": "llms.txt",
  "footer.sitemap": "sitemap",

  "lang.switch": "语言",
  "state.loading": "正在加载数据…",
  "state.error": "数据加载失败。请检查网络，或直接打开 /data/index.json。",
  "state.no_data": "暂无数据——首次采集尚未运行。",
  "state.pillar_pending": "该层将在首次定时采集后填充——数据源已接入。",
  "chart.waterfall.rounding": "四舍五入",
  "unit.views": "浏览量",
  "unit.downloads": "下载量",
  "unit.usd": "美元",
  "unit.rub": "₽",
  "unit.index": "点",
  "unit.articles_world": "篇",
  "unit.models": "个模型",
  "unit.works": "篇论文",
};

export const DICTS: Record<Lang, Dict> = { ru, en, zh };

export function translate(lang: Lang, key: string): string {
  return DICTS[lang][key] ?? DICTS.en[key] ?? key;
}

/** Localised label for a metric from meta.json; falls back to the Russian one. */
export function metricLabel(
  lang: Lang,
  labels: Record<Lang, string> | undefined,
  fallback: string,
): string {
  if (!labels) return fallback;
  return labels[lang] || labels.en || fallback;
}
