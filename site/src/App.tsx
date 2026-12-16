import { useEffect, useMemo, useState } from "react";
import { LANGS, translate, type Lang } from "./i18n";
import { loadDataset, loadCitation, loadAdoption, latest, normalize, toMap, formatDate, formatMonth, hoursSince, PILLAR_COLORS, CATEGORY_COLORS } from "./lib";
import { CorrelationMatrix } from "./components/Matrix";
import type { AdoptionPayload, CitationPayload, Dataset, TimelineEvent } from "./types";
import { LineChart, Sparkline } from "./components/LineChart";
import { BarList, HeatStrip, Waterfall } from "./components/Charts";
import { ForecastSummary } from "./components/ForecastSummary";
import { Entrances } from "./components/Entrances";
import { Figure } from "./components/Figure";
import { Adoption } from "./components/Adoption";

// The app is served from a base path (/dash_ai/ on Pages), so the language is
// the last meaningful segment, not the first character of the path.
const LANG_RE = /\/(ru|en|zh)(\/|$)/;

/** Month-over-month deltas always carry a sign: a bare 14.1 reads as a level. */
function signed(value: number | null | undefined): string {
  if (typeof value !== "number") return "—";
  return `${value >= 0 ? "+" : ""}${value.toFixed(1)}`;
}

function detectLang(): Lang {
  const fromPath = window.location.pathname.match(LANG_RE)?.[1] as Lang | undefined;
  if (fromPath) return fromPath;
  const stored = localStorage.getItem("aidx.lang") as Lang | null;
  if (stored && LANGS.some((l) => l.id === stored)) return stored;
  const nav = navigator.language.slice(0, 2);
  return nav === "en" || nav === "zh" ? (nav as Lang) : "ru";
}

function formatTraceNumber(
  value: number | null | undefined,
  lang: Lang,
  maximumFractionDigits = 2,
): string {
  if (typeof value !== "number") return "—";
  const locale = lang === "zh" ? "zh-CN" : lang === "en" ? "en-US" : "ru-RU";
  return new Intl.NumberFormat(locale, { maximumFractionDigits }).format(value);
}

export default function App() {
  const [lang, setLang] = useState<Lang>(detectLang);
  const [data, setData] = useState<Dataset | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showContrib, setShowContrib] = useState(true);
  // An anchor that lands inside a collapsed fold is a dead link that looks
  // alive: the browser scrolls to the top of <details>, which is shut. So the
  // fold opens itself when the URL points into it.
  const [researchOpen, setResearchOpen] = useState(
    () => typeof window !== "undefined" && ["#matrix", "#regions", "#research"].includes(window.location.hash),
  );
  useEffect(() => {
    const open = () => {
      if (["#matrix", "#regions", "#research"].includes(window.location.hash)) setResearchOpen(true);
    };
    open();
    window.addEventListener("hashchange", open);
    return () => window.removeEventListener("hashchange", open);
  }, []);
  const [eventFilter, setEventFilter] = useState<string>("all");
  const [variantId, setVariantId] = useState<string>("balanced");
  // Loaded separately: a missing citation costs one button, not the dashboard.
  const [citation, setCitation] = useState<CitationPayload | null>(null);
  // Survey-based estimates are independent of the AIDX composite and are
  // fetched separately: if that payload is missing, only the survey panel is.
  const [adoption, setAdoption] = useState<AdoptionPayload | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadDataset()
        .then(({ data: payload }) => setData(payload))
        .catch((err: Error) => setError(err.message));
      loadCitation().then(setCitation).catch(() => setCitation(null));
      loadAdoption().then(setAdoption).catch(() => setAdoption(null));
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => {
    localStorage.setItem("aidx.lang", lang);
    document.documentElement.lang = lang === "zh" ? "zh-Hans" : lang;
    document.documentElement.dataset.lang = lang;
  }, [lang]);

  const t = useCallbackT(lang);
  const base = import.meta.env.BASE_URL;

  // Switching the methodology swaps the whole index payload: the KPI, the
  // breakdown and the "partial" note all come from the chosen variant.
  const activeVariant = useMemo(
    () => data?.methods.variants.find((v) => v.id === variantId) ?? data?.methods.variants[0],
    [data, variantId],
  );

  const indexPayload = useMemo(() => {
    if (!data) return null;
    if (!activeVariant || activeVariant.id === data.index.variant.id) return data.index;
    const rows = new Map(activeVariant.series.map(([date, value]) => [date, value]));
    return {
      ...data.index,
      variant: {
        id: activeVariant.id,
        label: activeVariant.label,
        rationale: activeVariant.rationale,
        weights: activeVariant.weights,
      },
      series: data.index.series.map((row) => ({
        ...row,
        value: rows.has(row.date) ? (rows.get(row.date) as number) : null,
      })),
      pillars: Object.fromEntries(
        Object.entries(data.index.pillars).map(([pid, pillar]) => [
          pid,
          { ...pillar, weight: activeVariant.weights[pid] ?? pillar.weight },
        ]),
      ),
    };
  }, [data, activeVariant]);

  const indexSeries = useMemo(() => (indexPayload?.series ?? []).filter((row) => row.value !== null), [indexPayload]);

  const indexLine = useMemo(
    () => indexSeries.map((row) => [row.date, row.value as number] as [string, number]),
    [indexSeries],
  );

  const pillarLines = useMemo(() => {
    if (!indexPayload) return [];
    return Object.keys(indexPayload.pillars).map((pid) => ({
      key: pid,
      label: indexPayload.pillars[pid].label[lang] ?? pid,
      color: PILLAR_COLORS[pid] ?? "#94a3b8",
      points: indexSeries
        .filter((row) => row.pillars[pid] !== null)
        .map((row) => [row.date, row.pillars[pid] as number] as [string, number]),
      dashed: true,
      width: 1.4,
    }));
  }, [data, indexSeries, lang]);

  const summary = indexPayload?.summary;

  // The index renormalises the weights onto the pillars that have data, so the
  // number on a card (`×0.30`) is not the weight the value actually carried
  // (`0.43`). Both are shown: the nominal weight is the method, the effective one
  // is what the arithmetic did.
  const effectiveWeights = useMemo(() => {
    if (!summary) return {} as Record<string, number>;
    const nominal = Object.entries(indexPayload?.pillars ?? {});
    const live = nominal.filter(([pid]) => typeof summary.pillars[pid] === "number");
    const total = live.reduce((acc, [, pillar]) => acc + pillar.weight, 0) || 1;
    return Object.fromEntries(live.map(([pid, pillar]) => [pid, pillar.weight / total]));
  }, [indexPayload, summary]);


  const waterfallItems = useMemo(() => {
    if (!indexPayload || !summary) return [];
    const entries = Object.entries(indexPayload.pillars).filter(
      ([pid]) => typeof summary.pillars[pid] === "number",
    );
    // The index renormalises weights over the pillars that actually have data,
    // so contributions must use the same normalisation or they will not add up.
    const weightSum = entries.reduce((acc, [, pillar]) => acc + pillar.weight, 0) || 1;
    return entries.map(([pid, pillar]) => ({
      label: pillar.label[lang] ?? pid,
      value: ((summary.pillars[pid] as number) * pillar.weight) / weightSum,
      color: PILLAR_COLORS[pid] ?? "#94a3b8",
    }));
  }, [data, summary, lang]);

  const attentionSeries = useMemo(() => {
    if (!data) return [];
    const ai = data.components["attention.ai_news"];
    const crypto = data.components["attention.crypto_news"];
    const wiki = data.components["attention.wikipedia_ai"];
    const out = [];
    if (ai) {
      out.push({
        key: "ai_news",
        label: ai.label[lang] ?? "AI",
        color: PILLAR_COLORS.attention,
        points: normalize(ai.points),
        area: true,
        width: 2.2,
      });
    }
    if (wiki) {
      out.push({
        key: "wiki",
        label: wiki.label[lang] ?? "wiki",
        color: "#f7b955",
        points: normalize(wiki.points),
        width: 1.4,
      });
    }
    if (crypto) {
      out.push({
        key: "crypto",
        label: crypto.label[lang] ?? "crypto",
        color: "#c084fc",
        points: normalize(crypto.points),
        dashed: true,
        width: 1.6,
      });
    }
    return out;
  }, [data, lang]);

  const marketSeries = useMemo(() => {
    if (!data) return [];
    return Object.entries(data.market).map(([mid, block], i) => {
      const colors: Record<string, string> = {
        "market.btc_usd": "#f7b955",
        "market.usd_rub": "#c084fc",
        "market.ai_chips": "#6aa9ff",
        "market.memory_basket": "#3ddc97",
      };
      const points = block.points.map(([d, v]) => [d, v] as [string, number]);
      const first = points[0]?.[1] ?? 1;
      return {
        key: mid,
        label: block.label[lang] ?? mid,
        color: colors[mid] ?? ["#94a3b8", "#ff5d6c"][i % 2],
        points: ["market.btc_usd", "market.usd_rub"].includes(mid)
          ? points
          : points.map(([d, v]) => [d, (v / first) * 100] as [string, number]),
        width: 1.7,
      };
    });
  }, [data, lang]);

  const forecastSeries = useMemo(() => {
    if (!data?.forecast.available || !data.forecast.points) return [];
    const history = indexLine.slice(-18);
    const lastMonth = history[history.length - 1];
    const projected: [string, number][] = lastMonth ? [lastMonth, ...data.forecast.points.map((p) => [p.date, p.value] as [string, number])] : [];
    const upper: [string, number][] = lastMonth ? [lastMonth, ...data.forecast.points.map((p) => [p.date, p.high] as [string, number])] : [];
    const lower: [string, number][] = lastMonth ? [lastMonth, ...data.forecast.points.map((p) => [p.date, p.low] as [string, number])] : [];
    return [
      { key: "history", label: t("kpi.index"), color: "#e7edf6", points: history, width: 2 },
      { key: "projection", label: "+3", color: "#6aa9ff", points: projected, dashed: true, width: 1.8 },
      { key: "upper", label: "80%", color: "#6aa9ff", points: upper, width: 0.8, dashed: true },
      { key: "lower", label: "80%", color: "#6aa9ff", points: lower, width: 0.8, dashed: true },
    ];
  }, [data, indexLine, t]);

  const events = useMemo(() => {
    const list = data?.events.events ?? [];
    const filtered = eventFilter === "all" ? list : list.filter((e) => e.category === eventFilter);
    return [...filtered].sort((a, b) => (a.date < b.date ? 1 : -1));
  }, [data, eventFilter]);

  // Reaction per category: mean z-score around events that have index history.
  const byCategory = useMemo(() => {
    const acc: Record<string, { sum: number; count: number }> = {};
    for (const event of data?.events.events ?? []) {
      const bucket = (acc[event.category] ??= { sum: 0, count: 0 });
      bucket.count += 1;
      if (typeof event.z_in_window === "number") bucket.sum += event.z_in_window;
    }
    return Object.fromEntries(
      Object.entries(acc).map(([category, bucket]) => {
        const withHistory = (data?.events.events ?? []).filter(
          (e) => e.category === category && typeof e.z_in_window === "number",
        ).length;
        return [category, { count: bucket.count, mean: withHistory ? bucket.sum / withHistory : null }];
      }),
    );
  }, [data]);

  const markers = useMemo(
    () => (data?.events.events ?? []).filter((e) => e.importance === 3).map((e) => ({ month: e.date.slice(0, 7) + "-01" })),
    [data],
  );

  if (error) {
    return (
      <Shell lang={lang} setLang={setLang} base={base}>
        <div className="card mx-auto mt-24 max-w-xl p-8 text-center">
          <p className="text-risk">{t("state.error")}</p>
          <p className="mt-2 numeric text-xs text-muted">{error}</p>
        </div>
      </Shell>
    );
  }

  if (!data || !summary) {
    return (
      <Shell lang={lang} setLang={setLang} base={base}>
        <div className="mx-auto mt-24 max-w-xl text-center text-muted">
          <div className="mx-auto mb-4 h-8 w-8 animate-spin rounded-full border-2 border-line border-t-adoption" />
          {t("state.loading")}
        </div>
      </Shell>
    );
  }

  // The verdict before the reasoning: a reader should get one sentence out of
  // this page even if they read nothing else.
  //
  // It used to be built from the percentile alone, and the percentile was the
  // wrong instrument. On a series that mostly rises, it saturates: this value
  // was at or above the 95th percentile in 18 of the last 24 months. Worse, the
  // first sentence read "at or near its own record" while one month stood
  // higher — the word "record" was doing work the number did not support.
  //
  // What is actually rare is being the closest month to the high, so the
  // sentence is built from the count, and the percentile is shown next to it
  // with a note on why it reads high.
  const above = summary.months_above ?? null;
  const totalMonths = summary.months_total ?? null;
  const verdictKey =
    above === 0 ? "verdict.record" : above === 1 ? "verdict.second" : "verdict.above";
  const verdict = t(verdictKey)
    .replace("{a}", String(above ?? "—"))
    .replace("{n}", String(totalMonths ?? "—"));
  const percentileNote = t("verdict.percentile_note").replace(
    "{p}",
    String(Math.round(summary.percentile)),
  );

  const momPositive = (summary.mom_change ?? 0) >= 0;
  const yoyPositive = (summary.yoy_change ?? 0) >= 0;

  // Two different dates matter here and they are not the same date. The index
  // is dated by the month it describes (2026-10); the payload is dated by the
  // day it was assembled. Readers took the first for the second, so both are
  // now shown, and a collection that stopped is said out loud instead of
  // looking like a quiet month.
  const generatedAt = data.meta.generated_at;
  const ageHours = hoursSince(generatedAt);
  const stale = ageHours !== null && ageHours >= 48;

  // A job that keeps running while a source has died looks perfectly healthy:
  // the payload is fresh, the number simply never moves. Three months of silence
  // from a source that is in the index is past any normal publication lag.
  const stalest = summary.stalest_source ?? null;
  const silentSource = stalest && stalest.lag_months >= 3 ? stalest : null;
  const ageLabel =
    ageHours === null
      ? ""
      : ageHours < 2
        ? t("age.hours").replace("{n}", "1")
        : ageHours < 48
          ? t("age.hours").replace("{n}", String(ageHours))
          : t("age.days").replace("{n}", String(Math.floor(ageHours / 24)));

  return (
    <Shell lang={lang} setLang={setLang} base={base} generatedAt={data.meta.generated_at}>
      {/* ---------------------------------------------------------------- hero */}
      <section className="mx-auto max-w-7xl px-4 pt-10 sm:px-6 lg:px-8">
        <p className="mb-3 text-xs uppercase tracking-[0.18em] text-muted">{t("hero.kicker")}</p>
        <h1 className="max-w-3xl text-3xl font-semibold leading-tight text-fg sm:text-4xl">{t("hero.title")}</h1>
        <p className="mt-4 max-w-3xl text-sm leading-relaxed text-muted sm:text-base">{t("hero.subtitle")}</p>
        {/* Verdict first, caveat second. Hiding the caveat would be dishonest;
            leading with it would bury the answer under methodology. */}
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-fg/90">{verdict}</p>
        <p className="mt-1 max-w-3xl text-xs leading-relaxed text-muted">
          {percentileNote} {t("verdict.caveat")}
        </p>
        {summary.partial && (
          <div className="mt-5 rounded-xl border border-attention/30 bg-attention/8 px-4 py-3 text-[12px] leading-relaxed text-attention/90">
            <strong className="font-medium">{t("state.partial.title")}</strong>{" "}
            {t("state.partial.body").replace(
              "{layers}",
              (summary.empty_pillars ?? []).map((pid) => t(`pillar.${pid}`)).join(", "),
            )}
          </div>
        )}
        {stale && (
          <div className="mt-2 rounded-xl border border-risk/40 bg-risk/10 px-4 py-3 text-[12px] leading-relaxed text-risk">
            <strong className="font-medium">{t("fresh.title")}</strong>{" "}
            {t("fresh.body").replace("{age}", ageLabel)}
          </div>
        )}
        {silentSource && (
          <div className="mt-2 rounded-xl border border-risk/40 bg-risk/10 px-4 py-3 text-[12px] leading-relaxed text-risk">
            <strong className="font-medium">{t("source.silent.title")}</strong>{" "}
            {t("source.silent.body")
              .replace("{metric}", data.meta.metrics[silentSource.metric]?.label[lang] ?? silentSource.metric)
              .replace("{n}", String(silentSource.lag_months))}
          </div>
        )}
        {summary.provisional && (
          <div className="mt-2 rounded-xl border border-risk/25 bg-risk/6 px-4 py-3 text-[12px] leading-relaxed text-risk/90">
            {/* A provisional month has an expiry. Past it, promising that the
                month "will take over" is a claim the data has already refuted. */}
            <strong className="font-medium">
              {t(summary.provisional_overdue ? "state.provisional.overdue.title" : "state.provisional.title")}
            </strong>{" "}
            {t(summary.provisional_overdue ? "state.provisional.overdue.body" : "state.provisional.body")
              .replace("{headline}", formatMonth(summary.date, lang))
              .replace("{month}", formatMonth(summary.provisional.date, lang))
              .replace("{value}", summary.provisional.value.toFixed(1))}
          </div>
        )}
      </section>

      {/* ----------------------------------------------------------------- kpis */}
      <section className="mx-auto mt-8 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid gap-4 md:grid-cols-[1.25fr_repeat(2,1fr)]">
          <div className="card tile relative overflow-hidden p-5">
            <div className="flex items-start justify-between">
              <div>
                <div className="text-xs uppercase tracking-wider text-muted">{t("kpi.index")}</div>
                <div className="mt-1 flex items-end gap-1">
                  <span className="kpi text-5xl font-semibold text-fg">{summary.value.toFixed(1)}</span>
                  <span className="mb-1.5 text-sm text-muted">/ 100</span>
                </div>
              </div>
              <span
                className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                  momPositive ? "bg-adoption/15 text-adoption" : "bg-risk/15 text-risk"
                }`}
              >
                {(summary.mom_change ?? 0) >= 0 ? `+${(summary.mom_change ?? 0).toFixed(1)}` : (summary.mom_change ?? 0).toFixed(1)}
              </span>
            </div>
            <div className="mt-3">
              <Sparkline points={indexLine.slice(-30)} color="#e7edf6" height={44} />
            </div>
            <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-[12px] text-muted">
              <span className="text-fg">{formatMonth(summary.date, lang)}</span>
              <span className="text-muted/80">{t("kpi.data")}: {generatedAt ? formatDate(generatedAt.slice(0, 10), lang) : "—"}</span>
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-muted">
              <span>{t("kpi.month")}: <span className={momPositive ? "text-adoption" : "text-risk"}>{signed(summary.mom_change)}</span></span>
              <span>{t("kpi.year")}: <span className={yoyPositive ? "text-adoption" : "text-risk"}>{signed(summary.yoy_change)}</span></span>
            </div>
            <div className="mt-3 text-[11px] text-muted">
              {t("kpi.percentile")}: <span className="text-fg">{summary.percentile}%</span> · {t("kpi.ath")}:{" "}
              <span className="text-fg">{summary.all_time_high.toFixed(1)}</span>
            </div>
            <p className="mt-1 text-[10px] text-muted/70">{t("kpi.index.hint")}</p>
          </div>

          {Object.entries(data.index.pillars).map(([pid, pillar]) => {
            const value = summary.pillars[pid];
            const hasValue = typeof value === "number";
            // The rationale belongs to the weighting as a whole, not to each
            // layer card: printing it on all three cards is noise.
            const firstWithValue = Object.keys(data.index.pillars).find(
              (id) => typeof summary.pillars[id] === "number",
            );
            const showRationale = indexPayload?.variant && (hasValue || pid === firstWithValue);
            return (
              <div key={pid} className="card tile p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs uppercase tracking-wider" style={{ color: PILLAR_COLORS[pid] }}>
                    {pillar.label[lang] ?? pid}
                  </span>
                  <span
                    className="numeric text-[11px] text-muted"
                    title={
                      effectiveWeights[pid] !== undefined
                        ? t("kpi.weight.effective").replace("{effective}", effectiveWeights[pid].toFixed(2))
                        : undefined
                    }
                  >
                    ×{pillar.weight.toFixed(2)}
                    {effectiveWeights[pid] !== undefined && (
                      <span className="text-muted/60"> → {effectiveWeights[pid].toFixed(2)}</span>
                    )}
                  </span>
                </div>
                <div className="mt-2 kpi text-3xl font-semibold text-fg">{hasValue ? value.toFixed(0) : "—"}</div>
                <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/6">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{ width: `${hasValue ? value : 0}%`, background: PILLAR_COLORS[pid] }}
                  />
                </div>
                <p className="mt-3 text-[11px] leading-relaxed text-muted">{t(`pillar.${pid}.desc`)}</p>
                {/* The card shows 100.00 for a layer at its ceiling, and that number
                    was read as "AI is fully adopted" — the opposite of the point.
                    The scale is stated on the card, not left to the methodology. */}
                <p className="mt-1 text-[10px] leading-relaxed text-muted/70">{t("kpi.pillar.scale")}</p>
                {!hasValue && (
                  <p className="mt-1.5 text-[11px] leading-relaxed text-muted/70">{t("state.pillar_pending")}</p>
                )}
                {showRationale && (
                  <p className="mt-2 border-t border-line/60 pt-2 text-[10px] leading-relaxed text-muted/70">
                    <span className="sr-only">{t("pillar.variant_note")}: </span>
                    {indexPayload.variant.rationale?.[lang] ?? indexPayload.variant.rationale?.en}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </section>

      <Entrances t={t} lang={lang} base={base} citation={citation} />

      {/* ------------------------------------------------------------- methods */}
      <section id="methods" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-medium text-fg">{t("ens.ensemble_title")}</h2>
              <p className="mt-1 max-w-2xl text-xs text-muted">{t("ens.ensemble_sub")}</p>
            </div>
            <div className="flex items-center gap-2 text-[11px]">
              <span className="numeric text-muted">
                {t("ens.spread")}: <span className="text-fg">{data.methods.ensemble.spread.toFixed(1)}</span>
              </span>
              <span
                className={`rounded-full px-2 py-0.5 ${
                  data.methods.ensemble.verdict === "robust"
                    ? "bg-adoption/15 text-adoption"
                    : data.methods.ensemble.verdict === "sensitive"
                      ? "bg-attention/15 text-attention"
                      : data.methods.ensemble.verdict === "insufficient"
                        ? "bg-white/8 text-muted"
                        : "bg-risk/15 text-risk"
                }`}
              >
                {t(`ens.${data.methods.ensemble.verdict}`)}
              </span>
            </div>
          </div>

          <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
            {data.methods.variants.map((variant) => {
              const active = variant.id === variantId;
              return (
                <button
                  key={variant.id}
                  type="button"
                  onClick={() => setVariantId(variant.id)}
                  className={`rounded-xl border p-3 text-left transition-colors ${
                    active ? "border-fg/45 bg-white/6" : "border-line hover:border-fg/25"
                  }`}
                  aria-pressed={active}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[12px] font-medium text-fg">{variant.label[lang] ?? variant.id}</span>
                    {active && <span className="rounded bg-white/10 px-1.5 py-0.5 text-[9px] text-muted">{t("ens.current")}</span>}
                  </div>
                  <div className="numeric mt-1 text-lg text-fg">
                    {variant.latest_value === null ? "—" : variant.latest_value.toFixed(1)}
                  </div>
                  <div className="mt-1 flex gap-1">
                    {Object.entries(variant.weights).map(([pid, weight]) => (
                      <span key={pid} className="h-1 flex-1 rounded-full" style={{ background: PILLAR_COLORS[pid], opacity: 0.35 + weight }} title={`${pid}: ${weight.toFixed(2)}`} />
                    ))}
                  </div>
                  <p className="mt-2 text-[10px] leading-relaxed text-muted/80">{variant.rationale[lang] ?? variant.rationale.en}</p>
                </button>
              );
            })}
          </div>
          <p className="mt-3 text-[10px] text-muted/70">{t("ens.method_note")}</p>
        </div>
      </section>

      {/* ---------------------------------------------------------------- index */}
      <section id="index" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <Figure
            t={t}
            n={1}
            id="index"
            title={t("chart.index.title")}
            subtitle={t("chart.index.subtitle")}
            sources={t("fig.src.index")}
            note={`${t("chart.index.note")}${summary.partial ? ` ${t("chart.index.note_partial")}` : ""}`}
            >
            <div className="mb-3 flex flex-wrap items-start justify-end gap-3">
            <button
            type="button"
            onClick={() => setShowContrib((v) => !v)}
            className="rounded-full border border-line px-3 py-1 text-[11px] text-muted transition-colors hover:border-fg/40 hover:text-fg"
            >
            {showContrib ? t("chart.index.toggle.level") : t("chart.index.toggle.contrib")}
            </button>
            </div>
            <div className="mt-4">
            <LineChart
            lang={lang}
            height={320}
            min={0}
            max={100}
            window={60}
            markers={markers}
            series={[
            { key: "aidx", label: "AIDX", color: "#e7edf6", points: indexLine, area: true, width: 2.4 },
            ...(showContrib ? pillarLines : []),
            ]}
            />
            </div>
          </Figure>
        </div>
      </section>

      {/* ------------------------------------------------------------ waterfall */}
      <section className="mx-auto mt-4 grid max-w-7xl gap-4 px-4 sm:px-6 lg:grid-cols-[1fr_1fr] lg:px-8">
        <div className="card p-5">
          <Figure t={t} n={2} id="waterfall" title={t("chart.waterfall.title")} subtitle={t("chart.waterfall.subtitle")} sources={t("fig.src.waterfall")} download={false}>
            <Waterfall
            items={waterfallItems}
            total={summary.value}
            totalLabel={`AIDX · ${formatMonth(summary.date, lang)}`}
            roundingNote={t("chart.waterfall.rounding")}
            />
          </Figure>
        </div>

        <div className="card p-5">
          <Figure t={t} n={3} id="corr" title={t("chart.corr.title")} subtitle={t("chart.corr.subtitle")} sources={t("fig.src.corr")} download={false}>
            <div className="flex flex-col gap-4">
            {Object.entries(data.correlations.market).map(([mid, entry]) => {
            const lags = Object.entries(entry.lags).map(([lag, value]) => ({ label: lag, value }));
            return (
            <div key={mid}>
            <div className="mb-1.5 flex items-baseline justify-between gap-2 text-xs">
            <span className="text-fg/90">{entry.label[lang] ?? mid}</span>
            <span className="numeric text-muted">
            r = {entry.growth.pearson === null ? "—" : entry.growth.pearson.toFixed(2)}
            <span className="ml-1 text-[10px] opacity-60">(n={entry.growth.n})</span>
            {entry.best_lag && <span className="ml-2 text-fg/70">{t("chart.corr.best")} {entry.best_lag}</span>}
            </span>
            </div>
            <HeatStrip cells={lags} maxLag={data.correlations.max_lag_months} />
            </div>
            );
            })}
            </div>
          </Figure>
        </div>
      </section>

      {/* Independent survey evidence: each estimate carries its own population,
          question and source, and none of these percentages enters the AIDX. */}
      <Adoption t={t} lang={lang} data={adoption} />

      {/* Research sections sit one level down. NN/G: two disclosure levels are
          usable, three lose people — so this is the only fold on the page, and
          everything else stays open. GOV.UK: a fold is right when some readers
          need the content and others do not, which is exactly the case for a
          correlation matrix on a page that also answers "what is the number". */}
      <details
        id="research"
        open={researchOpen}
        onToggle={(event) => setResearchOpen((event.currentTarget as HTMLDetailsElement).open)}
        className="group mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8"
      >
        <summary className="card cursor-pointer list-none p-5 transition-colors hover:border-fg/25">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-lg font-medium text-fg">{t("fold.research")}</h2>
            <span className="text-[11px] text-muted group-open:hidden">{t("fold.more")} ↓</span>
            <span className="hidden text-[11px] text-muted group-open:inline">{t("fold.less")} ↑</span>
          </div>
          <p className="mt-1 max-w-3xl text-xs leading-relaxed text-muted">{t("fold.research.hint")}</p>
        </summary>
        <div className="mt-4">

      {/* --------------------------------------------------------------- matrix */}
      <section id="matrix" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <h2 className="text-lg font-medium text-fg">{t("matrix.title")}</h2>
          <p className="mt-1 max-w-3xl text-xs text-muted">{t("matrix.sub")}</p>
          <div className="mt-4 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <CorrelationMatrix data={data.matrix} lang={lang} />
            <div>
              <h3 className="text-sm font-medium text-fg">{t("matrix.scan")}</h3>
              <p className="mt-1 text-[11px] text-muted">{t("matrix.scan_sub")}</p>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-[11px]">
                  <thead className="text-[10px] uppercase tracking-wider text-muted">
                    <tr className="border-b border-line">
                      <th className="py-1.5 text-left font-medium">{t("matrix.pair")}</th>
                      <th className="py-1.5 text-right font-medium">{t("matrix.lag")}</th>
                      <th className="py-1.5 text-right font-medium">{t("matrix.r")}</th>
                      <th className="py-1.5 text-right font-medium">{t("matrix.n")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.matrix.scan.slice(0, 10).map((row) => {
                      const name = (id: string) => {
                        const label = data.matrix.labels[id];
                        return (label?.[lang] as string) || label?.en || id;
                      };
                      return (
                        <tr key={`${row.a}-${row.b}`} className="border-b border-line/50 last:border-0">
                          <td className="py-1.5 pr-2 text-fg/85">
                            {name(row.a)} <span className="text-muted">×</span> {name(row.b)}
                          </td>
                          <td className="py-1.5 text-right numeric text-muted">{row.best_lag > 0 ? `+${row.best_lag}` : row.best_lag}</td>
                          <td className={`py-1.5 text-right numeric ${row.significant ? "text-fg" : "text-muted/60"}`}>
                            {row.best_r.toFixed(2)}
                          </td>
                          <td className="py-1.5 text-right numeric text-muted/70">{row.n}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <p className="mt-2 text-[10px] text-muted/60">{t("matrix.noise")}</p>
            </div>
          </div>
        </div>
      </section>

      {/* -------------------------------------------------------------- regions */}
      <section id="regions" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <Figure t={t} n={4} id="regions" title={t("reg.title")} subtitle={t("reg.sub")} sources={t("fig.src.regions")} note={t("reg.note")}>
            <LineChart
            lang={lang}
            height={300}
            min={0}
            max={100}
            window={60}
            series={Object.entries(data.regional.regions)
            .filter(([, region]) => region.points.length > 6)
            .map(([id, region], index) => ({
            key: id,
            label: region.label[lang] ?? id,
            color: ["#e7edf6", "#6aa9ff", "#ff8a3d", "#3ddc97", "#c084fc"][index % 5],
            points: region.points,
            width: id === "global" ? 2.4 : 1.5,
            dashed: id === "crypto",
            }))}
            />
          </Figure>
        </div>
      </section>

        </div>
      </details>

      {/* ------------------------------------------------------------- attention */}
      <section className="mx-auto mt-4 grid max-w-7xl gap-4 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
        <div className="card p-5">
          <Figure t={t} n={5} id="attention" title={t("chart.attention.title")} subtitle={t("chart.attention.subtitle")} sources={t("fig.src.attention")}>
            <LineChart lang={lang} height={280} min={0} max={100} window={60} series={attentionSeries} />
          </Figure>
        </div>
        <div className="card p-5">
          <Figure t={t} n={6} id="forecast" title={t("chart.forecast.title")} subtitle={t("chart.forecast.subtitle")} sources={t("fig.src.forecast")} download={data.forecast.available} note={t("chart.forecast.caveat")}>
            {data.forecast.available ? (
            <>
            <div className="mt-4">
            <LineChart lang={lang} height={210} min={0} max={100} series={forecastSeries} />
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-3 text-[11px]">
            {data.forecast.backtest && (
            <span
            className={`rounded-full px-2 py-0.5 ${
            data.forecast.backtest.beats_random_walk ? "bg-adoption/15 text-adoption" : "bg-risk/15 text-risk"
            }`}
            >
            {data.forecast.backtest.beats_random_walk ? t("chart.forecast.beats") : t("chart.forecast.loses")}
            </span>
            )}
            {data.forecast.backtest && (
            <span className="numeric text-muted">
            {t("chart.forecast.mae")}: {data.forecast.backtest.mae_trend} / {data.forecast.backtest.mae_random_walk}
            </span>
            )}
            </div>
            <ForecastSummary
            forecast={data.forecast}
            summary={summary}
            lang={lang}
            labels={{
            title: t("chart.forecast.table"),
            month: t("chart.forecast.month"),
            value: t("chart.forecast.value"),
            range: t("chart.forecast.range"),
            honesty: t("chart.forecast.honesty"),
            beats: t("chart.forecast.beats"),
            loses: t("chart.forecast.loses"),
            }}
            />
            </>
            ) : (
            <p className="mt-6 text-sm text-muted">{data.forecast.reason}</p>
            )}
          </Figure>
        </div>
      </section>

      {/* ---------------------------------------------------------------- market */}
      <section className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <Figure t={t} n={7} id="market" title={t("chart.market.title")} subtitle={t("chart.market.subtitle")} sources={t("fig.src.market")}>
            <LineChart lang={lang} height={280} window={48} series={marketSeries} />
          </Figure>
        </div>
      </section>

      {/* ---------------------------------------------------------------- events */}
      <section id="events" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-medium text-fg">{t("events.title")}</h2>
              <p className="mt-1 max-w-2xl text-xs text-muted">{t("events.subtitle")}</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {["all", "model", "policy", "chips", "money", "corporate", "war"].map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setEventFilter(cat)}
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] transition-colors ${
                    eventFilter === cat ? "border-fg/50 bg-white/8 text-fg" : "border-line text-muted hover:text-fg"
                  }`}
                >
                  {t(`events.filter.${cat}`)}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-5 rounded-xl border border-line/70 bg-white/2 p-4">
            <h3 className="text-sm font-medium text-fg">{t("events.reaction.title")}</h3>
            <p className="mt-1 text-[11px] text-muted">{t("events.reaction.sub")}</p>
            <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {Object.entries(byCategory)
                .filter(([, stat]) => stat.count > 0)
                .map(([category, stat]) => (
                  <div key={category} className="rounded-lg border border-line/60 p-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 text-[11px] text-fg/90">
                        <span className="h-2 w-2 rounded-full" style={{ background: CATEGORY_COLORS[category] }} />
                        {t(`events.filter.${category}`)}
                      </span>
                      <span className="numeric text-[10px] text-muted">{stat.count} {t("events.reaction.count")}</span>
                    </div>
                    <div className="numeric mt-1 text-base">
                      {stat.mean === null ? (
                        <span className="text-[11px] text-muted">{t("events.reaction.none")}</span>
                      ) : (
                        <span className={stat.mean >= 0 ? "text-adoption" : "text-risk"}>
                          {stat.mean > 0 ? "+" : ""}
                          {stat.mean.toFixed(1)}
                          <span className="ml-1 text-[10px] text-muted">σ</span>
                        </span>
                      )}
                    </div>
                  </div>
                ))}
            </div>
          </div>

          <ol className="mt-5 space-y-0">
            {events.map((event, i) => (
              <EventRow key={`${event.date}-${i}`} event={event} lang={lang} t={t} />
            ))}
          </ol>
        </div>
      </section>

      {/* ------------------------------------------------------------ components */}
      <section id="data" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <h2 className="text-lg font-medium text-fg">{t("components.title")}</h2>
          <p className="mt-1 text-xs text-muted">{t("components.subtitle")}</p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-xs">
              <thead className="text-[10px] uppercase tracking-wider text-muted">
                <tr className="border-b border-line">
                  <th className="py-2 font-medium">{t("components.title")}</th>
                  <th className="py-2 font-medium">{t("components.freshness")}</th>
                  <th className="py-2 font-medium">{t("components.points")}</th>
                  <th className="py-2 font-medium">{t("brand.data")}</th>
                  <th className="w-24 py-2 font-medium" />
                </tr>
              </thead>
              <tbody>
                {Object.entries(data.meta.metrics).map(([mid, m]) => {
                  const block = data.components[mid] ?? data.market[mid];
                  return (
                    <tr key={mid} className="border-b border-line/60 last:border-0">
                      <td className="py-2 pr-3">
                        <span className="text-fg/90">{m.label[lang] ?? m.label.en ?? mid}</span>
                        {m.manual && <span className="ml-2 rounded bg-white/8 px-1.5 py-0.5 text-[9px] text-muted">{t("components.manual")}</span>}
                      </td>
                      <td className="py-2 pr-3 numeric text-muted">
                        {m.freshness.last ?? "—"}
                        {(() => {
                          // Say how far behind the newest source is, instead of
                          // leaving the reader to compare dates by eye.
                          const newest = Object.values(data.meta.metrics)
                            .map((x) => x.freshness.last)
                            .filter((x): x is string => Boolean(x))
                            .sort()
                            .at(-1);
                          if (!m.freshness.last || !newest) return null;
                          const lag =
                            (Number(newest.slice(0, 4)) * 12 + Number(newest.slice(5, 7))) -
                            (Number(m.freshness.last.slice(0, 4)) * 12 + Number(m.freshness.last.slice(5, 7)));
                          if (lag < 2) return null;
                          return (
                            <span className="ml-1.5 rounded bg-risk/12 px-1 py-0.5 text-[9px] text-risk/90">
                              {t("source.lag").replace("{n}", String(lag))}
                            </span>
                          );
                        })()}
                      </td>
                      <td className="py-2 pr-3 numeric text-muted">{m.freshness.points}</td>
                      <td className="py-2 pr-3">
                        <a href={m.source_url} target="_blank" rel="noreferrer" className="text-muted underline decoration-line hover:text-fg">
                          {m.source}
                        </a>
                      </td>
                      <td className="py-2">{block && <Sparkline points={block.points.slice(-48)} color={PILLAR_COLORS[m.pillar] ?? "#94a3b8"} height={24} />}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- method */}
      <section id="method" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="card p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-lg font-medium text-fg">{t("method.title")}</h2>
            <span className="numeric text-[11px] text-muted">
              {t("brand.methodology")} {data.meta.methodology_version}
            </span>
          </div>
          <p className="mt-2 max-w-3xl text-xs leading-relaxed text-muted">{t("method.intro")}</p>
          <div className="mt-5 grid gap-4 md:grid-cols-4">
            {[1, 2, 3, 4].map((step) => (
              <div key={step} className="rounded-xl border border-line/70 bg-white/2 p-4">
                <h3 className="text-sm font-medium text-fg">{t(`method.step${step}.title`)}</h3>
                <p className="mt-2 text-[11px] leading-relaxed text-muted">{t(`method.step${step}.body`)}</p>
              </div>
            ))}
          </div>

          <div className="mt-5 grid gap-4 md:grid-cols-[1fr_1fr]">
            <div className="rounded-xl border border-line/70 p-4">
              <h3 className="text-sm font-medium text-fg">{t("method.weights")}</h3>
              <div className="mt-3">
                <BarList
                  bars={Object.entries(data.index.pillars).map(([pid, pillar]) => ({
                    label: pillar.label[lang] ?? pid,
                    value: pillar.weight * 100,
                    color: PILLAR_COLORS[pid] ?? "#94a3b8",
                    suffix: "%",
                  }))}
                  max={100}
                />
              </div>
              <ul className="mt-3 space-y-1 text-[11px] text-muted">
                {Object.values(data.index.pillars).flatMap((pillar) =>
                  Object.entries(pillar.metrics).map(([mid, weight]) => (
                    <li key={mid} className="flex justify-between gap-2">
                      <span>{data.meta.metrics[mid]?.label[lang] ?? mid}</span>
                      <span className="numeric">{weight.toFixed(2)}</span>
                    </li>
                  )),
                )}
              </ul>
            </div>
            <div className="rounded-xl border border-line/70 p-4">
              <h3 className="text-sm font-medium text-fg">{t("method.limits.title")}</h3>
              <p className="mt-2 text-[11px] leading-relaxed text-muted">{t("method.limits.body")}</p>
              <h3 className="mt-4 text-sm font-medium text-fg">{t("data.title")}</h3>
              <p className="mt-1 text-[11px] text-muted">{t("data.subtitle")}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {/* CSV first: the most common question is "can I have this as a
                    table", and the answer should not require reading JSON. */}
                <a
                  href={`${base}data/aidx.csv`}
                  className="rounded border border-adoption/40 bg-adoption/8 px-2 py-0.5 text-[10px] text-adoption transition-colors hover:border-adoption/70"
                >
                  aidx.csv
                </a>
                {["index", "market", "components", "correlations", "forecast", "events", "meta"].map((file) => (
                  <a
                    key={file}
                    href={`${base}data/${file}.json`}
                    className="rounded border border-line px-2 py-0.5 text-[10px] text-muted transition-colors hover:border-fg/40 hover:text-fg"
                  >
                    {file}.json
                  </a>
                ))}
              </div>
              {/* The machine surface is for people too: the methodology, the
                  forecast as text, and the widget are one click away. */}
              <div
                id="widget"
                className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[10px] text-muted"
              >
                {(
                  [
                    ["methodology.md", t("data.methodology")],
                    [`${lang}/forecast.md`, t("data.forecastPage")],
                    ["llms.txt", t("data.machine")],
                    ["data/manifest.json", "manifest.json"],
                    ["embed-example.html", t("data.widget")],
                  ] as const
                ).map(([href, label]) => (
                  <a key={href} href={`${base}${href}`} className="transition-colors hover:text-fg">
                    {label} ↗
                  </a>
                ))}
              </div>
            </div>
          </div>

          {/* The calculation is served in index.json as well as rendered here:
              readers can check every metric, exclusion, anchor and contribution. */}
          <div className="mt-5 rounded-xl border border-line/70 p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="text-sm font-medium text-fg">
                  {t("calc.title")}{data.index.calculation.date ? ` · ${formatMonth(data.index.calculation.date, lang)}` : ""}
                </h3>
                <p className="mt-1 max-w-3xl text-[11px] leading-relaxed text-muted">{t("calc.subtitle")}</p>
              </div>
              <a href={`${base}data/index.json`} className="text-[10px] text-muted underline decoration-line hover:text-fg">index.json ↗</a>
            </div>

            <p className="mt-3 text-[10px] leading-relaxed text-muted/80">
              {t("calc.normalization")
                .replace("{start}", data.index.calculation.normalization.period_start.slice(0, 7))
                .replace("{end}", data.index.calculation.normalization.period_end?.slice(0, 7) ?? "—")
                .replace("{low}", String(data.index.calculation.normalization.low_percentile))
                .replace("{high}", String(data.index.calculation.normalization.high_percentile))
                .replace("{minimum}", String(data.index.calculation.normalization.minimum_history_points))}
            </p>

            <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {Object.entries(data.index.calculation.layers).map(([pid, layer]) => (
                <div key={pid} className="rounded-lg border border-line/60 bg-white/2 p-3">
                  <div className="text-[10px] uppercase tracking-wider" style={{ color: PILLAR_COLORS[pid] ?? "#94a3b8" }}>
                    {layer.label[lang] ?? layer.label.en ?? pid}
                  </div>
                  <div className="numeric mt-1 text-sm text-fg">
                    {formatTraceNumber(layer.score, lang, 4)} × {formatTraceNumber(layer.effective_weight, lang)} = {formatTraceNumber(layer.contribution, lang, 4)}
                  </div>
                  <div className="mt-1 text-[10px] text-muted">
                    {t("calc.layer.weight")}: {formatTraceNumber(layer.configured_weight, lang)}
                  </div>
                </div>
              ))}
              <div className="rounded-lg border border-fg/20 bg-white/4 p-3">
                <div className="text-[10px] uppercase tracking-wider text-muted">{t("calc.final")}</div>
                <div className="numeric mt-1 text-sm font-medium text-fg">
                  {formatTraceNumber(data.index.calculation.unrounded_value, lang, 8)} → {formatTraceNumber(data.index.calculation.value, lang, data.index.calculation.rounding_digits)} / 100
                </div>
                <div className="mt-1 text-[10px] text-muted">{t("calc.final_note").replace("{digits}", String(data.index.calculation.rounding_digits))}</div>
              </div>
            </div>

            <div className="mt-5">
              <h4 className="text-xs font-medium text-fg">{t("calc.included")}</h4>
              <div className="mt-2 overflow-x-auto">
                <table className="w-full min-w-[850px] text-left text-[10px]">
                  <thead className="text-[9px] uppercase tracking-wider text-muted">
                    <tr className="border-b border-line">
                      <th className="py-2 pr-3 font-medium">{t("calc.metric")}</th>
                      <th className="py-2 pr-3 font-medium">{t("calc.points")}</th>
                      <th className="py-2 pr-3 font-medium">{t("calc.bounds")}</th>
                      <th className="py-2 pr-3 font-medium">{t("calc.raw_score")}</th>
                      <th className="py-2 pr-3 text-right font-medium">{t("calc.metric_weight")}</th>
                      <th className="py-2 text-right font-medium">{t("calc.metric_contribution")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.index.calculation.included_metrics.map((metric) => {
                      const bounds = metric.normalization_bounds;
                      return (
                        <tr key={metric.id} className="border-b border-line/50 last:border-0">
                          <td className="py-2 pr-3">
                            <a href={metric.source_url} target="_blank" rel="noreferrer" className="text-fg/90 underline decoration-line hover:text-fg">
                              {metric.label[lang] ?? metric.label.en ?? metric.id}
                            </a>
                            <span className="mt-0.5 block text-[9px] text-muted/70">{metric.id} · {metric.source}</span>
                          </td>
                          <td className="py-2 pr-3 numeric text-muted">
                            {metric.history_points} / {metric.points_in_normalization_window} / {bounds.sample_points}
                            <span className="mt-0.5 block text-[9px]">{bounds.sample_from?.slice(0, 7)}–{bounds.sample_to?.slice(0, 7)}</span>
                          </td>
                          <td className="py-2 pr-3 numeric text-muted">
                            {formatTraceNumber(bounds.low_value, lang)}–{formatTraceNumber(bounds.high_value, lang)}
                            <span className="mt-0.5 block text-[9px]">p{bounds.low_percentile}–p{bounds.high_percentile}</span>
                          </td>
                          <td className="py-2 pr-3 numeric text-muted">
                            {formatTraceNumber(metric.current_raw_value, lang)} → {formatTraceNumber(metric.normalized_value, lang, 4)}
                          </td>
                          <td className="py-2 pr-3 text-right numeric text-muted">
                            {(metric.configured_weight_in_layer * 100).toFixed(0)}% / {(metric.effective_weight_in_layer * 100).toFixed(0)}%
                          </td>
                          <td className="py-2 text-right numeric text-fg">{formatTraceNumber(metric.contribution, lang, 4)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="mt-5">
              <h4 className="text-xs font-medium text-fg">{t("calc.excluded")}</h4>
              <div className="mt-2 overflow-x-auto">
                <table className="w-full min-w-[600px] text-left text-[10px]">
                  <thead className="text-[9px] uppercase tracking-wider text-muted">
                    <tr className="border-b border-line">
                      <th className="py-2 pr-3 font-medium">{t("calc.metric")}</th>
                      <th className="py-2 pr-3 font-medium">{t("calc.points_short")}</th>
                      <th className="py-2 font-medium">{t("calc.reason")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.index.calculation.excluded_metrics.map((metric) => (
                      <tr key={metric.id} className="border-b border-line/50 last:border-0">
                        <td className="py-2 pr-3">
                          <a href={metric.source_url} target="_blank" rel="noreferrer" className="text-fg/90 underline decoration-line hover:text-fg">
                            {metric.label[lang] ?? metric.label.en ?? metric.id}
                          </a>
                          <span className="mt-0.5 block text-[9px] text-muted/70">{metric.id} · {metric.source}</span>
                        </td>
                        <td className="py-2 pr-3 numeric text-muted">{metric.history_points}</td>
                        <td className="py-2 leading-relaxed text-muted">{metric.reason[lang] ?? metric.reason.en ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="h-10" />
    </Shell>
  );
}

// ---------------------------------------------------------------- sub-views
function EventRow({ event, lang, t }: { event: TimelineEvent; lang: Lang; t: (key: string) => string }) {
  const color = CATEGORY_COLORS;
  const title = event.title[lang] ?? event.title.en ?? event.title.ru ?? "";
  const note = event.note?.[lang] ?? event.note?.en;
  return (
    <li className="relative border-l border-line py-3 pl-5 last:pb-0">
      <span className="absolute -left-[5px] top-4 h-2.5 w-2.5 rounded-full ring-4 ring-surface" style={{ background: color[event.category] }} />
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="numeric text-[11px] text-muted">{formatDate(event.date, lang)}</span>
        <span className="rounded-full px-2 py-0.5 text-[10px]" style={{ background: `${color[event.category]}20`, color: color[event.category] }}>
          {t(`events.filter.${event.category}`)}
        </span>
        <span className="text-sm text-fg">{title}</span>
        {typeof event.z_in_window === "number" && (
          <span className="numeric text-[10px] text-muted">
            {t("events.z")}: <span className={Math.abs(event.z_in_window) > 1 ? "text-fg" : ""}>{event.z_in_window.toFixed(1)}</span>
          </span>
        )}
      </div>
      {note && <p className="mt-1 max-w-3xl text-[11px] leading-relaxed text-muted">{note}</p>}
      {(typeof event.index_value === "number" || typeof event.change_after === "number") && (
        <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-muted/80">
          {typeof event.index_value === "number" && (
            <span>
              {t("events.detail.value")}: <span className="numeric text-fg/80">{event.index_value.toFixed(1)}</span>
            </span>
          )}
          {typeof event.z_in_window === "number" && (
            <span>
              {t("events.detail.z")}: <span className="numeric text-fg/80">{event.z_in_window > 0 ? "+" : ""}{event.z_in_window.toFixed(1)}σ</span>
            </span>
          )}
          {typeof event.change_after === "number" && (
            <span>
              {t("events.detail.after").replace("{n}", String(event.change_after_months ?? 3))}:{" "}
              <span className={`numeric ${event.change_after >= 0 ? "text-adoption" : "text-risk"}`}>{event.change_after > 0 ? "+" : ""}{event.change_after.toFixed(1)}%</span>
            </span>
          )}
        </div>
      )}
      <a href={event.source} target="_blank" rel="noreferrer" className="mt-1 inline-block text-[10px] text-muted/70 underline decoration-line hover:text-fg">
        {t("events.source")}
      </a>
    </li>
  );
}

function Shell({
  lang,
  setLang,
  base,
  children,
  generatedAt,
}: {
  lang: Lang;
  setLang: (lang: Lang) => void;
  base: string;
  children: React.ReactNode;
  generatedAt?: string;
}) {
  const t = useCallbackT(lang);
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-line/70 bg-ink/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-3 px-4 py-2.5 sm:px-6 lg:px-8">
          <a href={`${base}${lang}/`} className="flex items-center gap-2">
            <span className="grid h-7 w-7 place-items-center rounded-md bg-gradient-to-br from-attention to-innovation text-[13px] font-bold text-ink">
              A
            </span>
            <span className="leading-tight">
              <span className="block text-sm font-semibold tracking-tight text-fg">AIDX</span>
              <span className="block text-[10px] text-muted">{t("brand.tagline")}</span>
            </span>
          </a>
          <nav className="ml-auto flex items-center gap-1 text-[11px]">
            <a href="#index" className="rounded px-2 py-1 text-muted hover:bg-white/6 hover:text-fg">{t("chart.index.title")}</a>
            <a href="#events" className="rounded px-2 py-1 text-muted hover:bg-white/6 hover:text-fg">{t("events.title")}</a>
            <a href="#methods" className="rounded px-2 py-1 text-muted hover:bg-white/6 hover:text-fg">{t("ens.method")}</a>
            <a href="#data" className="rounded px-2 py-1 text-muted hover:bg-white/6 hover:text-fg">{t("data.title")}</a>
            <a href="#method" className="rounded px-2 py-1 text-muted hover:bg-white/6 hover:text-fg">{t("brand.method")}</a>
            <a
              href="https://github.com/Dmirii/dash_ai"
              target="_blank"
              rel="noreferrer"
              className="ml-1 rounded border border-line px-2 py-1 text-muted hover:border-fg/40 hover:text-fg"
            >
              {t("brand.github")}
            </a>
          </nav>
          <div className="flex items-center gap-0.5 rounded-full border border-line p-0.5">
            {LANGS.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setLang(item.id)}
                className={`rounded-full px-2 py-0.5 text-[11px] transition-colors ${
                  lang === item.id ? "bg-white/12 text-fg" : "text-muted hover:text-fg"
                }`}
                aria-pressed={lang === item.id}
                title={item.label}
              >
                {item.id.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl pb-12">{children}</main>

      <footer className="border-t border-line/70 py-6">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 text-[11px] text-muted sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>{t("footer.built")}</span>
            {generatedAt && (
              <span className="numeric">
                · {t("kpi.asof")} {formatDate(generatedAt.slice(0, 10), lang)}
              </span>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>{t("footer.disclaimer")}</span>
            <a className="underline decoration-line hover:text-fg" href={`${base}llms.txt`}>{t("footer.llms")}</a>
            <a className="underline decoration-line hover:text-fg" href={`${base}sitemap.xml`}>{t("footer.sitemap")}</a>
            <a className="underline decoration-line hover:text-fg" href={`${base}feed.xml`}>{t("footer.feed")}</a>
            {/* Not everyone can run the bundle: a reader with scripts off, or a
                crawler, needs one page of plain text that says what this is. */}
            <a className="underline decoration-line hover:text-fg" href={`${base}${lang}/index.txt`}>
              {t("footer.text")}
            </a>
            <span>CC BY 4.0</span>
          </div>
          {/* A person, not an organisation: the index is a research instrument and
              someone has to answer for it. rel="me" ties the profile to the site. */}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>
              {t("footer.author")}:{" "}
              <a
                className="text-fg/80 underline decoration-line hover:text-fg"
                href="https://dimaa.ru/contact.html"
                rel="me noopener"
                target="_blank"
              >
                Дмитрий Антонов
              </a>
            </span>
            <a className="underline decoration-line hover:text-fg" href="mailto:dimaa@dimaa.ru" rel="me">
              dimaa@dimaa.ru
            </a>
            <a
              className="underline decoration-line hover:text-fg"
              href="https://t.me/Dimaa_ru"
              rel="me noopener"
              target="_blank"
            >
              Telegram
            </a>
            <a
              className="underline decoration-line hover:text-fg"
              href="https://github.com/Dmirii"
              rel="me noopener"
              target="_blank"
            >
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}

/** Stable translator bound to a language (avoids re-creating closures per render). */
function useCallbackT(lang: Lang) {
  return (key: string) => translate(lang, key);
}

export { latest, toMap };
