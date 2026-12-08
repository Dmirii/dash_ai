/**
 * The embed page. Rendered inside the iframe that widget.js creates, so it may
 * assume nothing about its host beyond the iframe's own width.
 *
 * It draws with plain DOM rather than React: the whole widget is ~10 KB instead
 * of the dashboard's ~290 KB, which matters when a news site puts it on a page.
 */
import { translate, type Lang } from "../src/i18n";

interface Point {
  date: string;
  value: number;
}

interface Payload {
  summary: {
    value: number;
    date: string;
    mom_change: number | null;
    yoy_change: number | null;
    pillars: Record<string, number | null>;
  };
  series: Point[];
}

interface ForecastPayload {
  available: boolean;
  trend_per_month?: number;
  points?: { date: string; value: number; low: number; high: number }[];
  backtest?: { mae_trend: number | null; mae_random_walk: number | null; beats_random_walk: boolean };
}

const COLORS = {
  attention: "#ff8a3d",
  adoption: "#3ddc97",
  innovation: "#6aa9ff",
  ink: "#05080d",
  fg: "#e7edf6",
  muted: "#7d8da6",
  line: "#1b2432",
};

const params = new URLSearchParams(window.location.search);
const lang = (["ru", "en", "zh"] as const).includes((params.get("lang") ?? "") as Lang)
  ? (params.get("lang") as Lang)
  : "ru";
const theme = params.get("theme") === "light" ? "light" : "dark";
const metric = params.get("metric") ?? "index";
// widget.js passes ?base=..., but the page is also opened directly (a link in a
// mail, a crawler following it). Then derive the base from our own URL: the
// embed lives at <base>embed/, so everything before that is the site root.
// Trailing slash matters: everything below joins paths onto it.
const derived = location.pathname.replace(/embed\/(index\.html)?$/, "");
const base = params.get("base") ?? (derived.endsWith("/") ? derived : `${derived}/`);

const palette =
  theme === "light"
    ? { ...COLORS, ink: "#ffffff", fg: "#0b1220", muted: "#5b6b80", line: "#dfe5ee" }
    : COLORS;

// Only the handful of strings the widget actually shows, resolved once.
document.documentElement.lang = lang === "zh" ? "zh-Hans" : lang;

const t = (key: string) => translate(lang, key);

// The page is opened directly (the link in a widget, a search result) and the
// endpoint it lives on has a Russian <title>. Set it from the chosen language.
const TITLES: Record<string, string> = {
  ru: "AIDX — встраиваемый виджет",
  en: "AIDX — embeddable widget",
  zh: "AIDX — 可嵌入小组件",
};
document.title = TITLES[lang] ?? TITLES.en;
const fmt = (value: number | null | undefined, digits = 1) =>
  typeof value === "number" ? value.toFixed(digits) : "—";
// timeZone is not optional: payload dates are month starts in UTC, and a viewer
// west of Greenwich would otherwise see the previous month ("сент." for 2026-10).
const month = (iso: string) =>
  new Intl.DateTimeFormat(lang === "zh" ? "zh-CN" : lang, {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${iso.slice(0, 7)}-01T00:00:00Z`));

async function load<T>(name: string): Promise<T> {
  const res = await fetch(`${base}data/${name}.json`, { cache: "no-store" });
  if (!res.ok) throw new Error(`${name}: HTTP ${res.status}`);
  return (await res.json()) as T;
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, style: Partial<CSSStyleDeclaration> = {}, text = "") {
  const node = document.createElement(tag);
  Object.assign(node.style, style);
  if (text) node.textContent = text;
  return node;
}

/** 60 months of the index (or of one pillar) as a sparkline, 320×72 viewbox. */
function sparkline(points: Point[], color: string): SVGSVGElement {
  const W = 320;
  const H = 72;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("width", "100%");
  svg.setAttribute("height", String(H));
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "AIDX");
  const values = points.map((p) => p.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const x = (i: number) => (i / Math.max(1, points.length - 1)) * W;
  const y = (v: number) => H - 6 - ((v - min) / span) * (H - 12);
  const d = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join("");
  const area = `${d}L${W},${H}L0,${H}Z`;

  const gradient = document.createElementNS("http://www.w3.org/2000/svg", "linearGradient");
  gradient.setAttribute("id", "g");
  gradient.setAttribute("x1", "0");
  gradient.setAttribute("x2", "0");
  gradient.setAttribute("y1", "0");
  gradient.setAttribute("y2", "1");
  const stop1 = document.createElementNS("http://www.w3.org/2000/svg", "stop");
  stop1.setAttribute("offset", "0%");
  stop1.setAttribute("stop-color", color);
  stop1.setAttribute("stop-opacity", "0.3");
  const stop2 = document.createElementNS("http://www.w3.org/2000/svg", "stop");
  stop2.setAttribute("offset", "100%");
  stop2.setAttribute("stop-color", color);
  stop2.setAttribute("stop-opacity", "0");
  gradient.append(stop1, stop2);
  const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
  defs.append(gradient);

  const fill = document.createElementNS("http://www.w3.org/2000/svg", "path");
  fill.setAttribute("d", area);
  fill.setAttribute("fill", "url(#g)");
  const line = document.createElementNS("http://www.w3.org/2000/svg", "path");
  line.setAttribute("d", d);
  line.setAttribute("fill", "none");
  line.setAttribute("stroke", color);
  line.setAttribute("stroke-width", "2");
  line.setAttribute("stroke-linejoin", "round");
  line.setAttribute("stroke-linecap", "round");
  svg.append(defs, fill, line);
  return svg;
}

function card(children: HTMLElement[], href: string): HTMLElement {
  const root = el("a", {
    display: "block",
    padding: "12px 14px 10px",
    borderRadius: "12px",
    background: palette.ink,
    border: `1px solid ${palette.line}`,
    color: palette.fg,
    font: "13px/1.45 ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
    textDecoration: "none",
    position: "relative",
    overflow: "hidden",
  });
  root.href = href;
  root.target = "_blank";
  root.rel = "noopener";
  root.append(...children);
  return root;
}

function header(label: string, badge: string, color: string) {
  const row = el("div", { display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px" });
  row.append(
    el("span", {
      fontSize: "10px",
      letterSpacing: "0.12em",
      textTransform: "uppercase",
      color: palette.muted,
    }, label),
    el("span", {
      fontSize: "10px",
      padding: "2px 6px",
      borderRadius: "999px",
      background: `${color}22`,
      color,
      border: `1px solid ${color}44`,
    }, badge),
  );
  return row;
}

function kpi(value: string, change: number | null, color: string) {
  const row = el("div", { display: "flex", alignItems: "flex-end", gap: "8px", marginTop: "4px" });
  row.append(el("span", { fontSize: "30px", fontWeight: "600", letterSpacing: "-0.02em", color: palette.fg }, value));
  if (typeof change === "number") {
    row.append(
      el(
        "span",
        { fontSize: "12px", marginBottom: "5px", color: change >= 0 ? COLORS.adoption : "#ff5d6c" },
        `${change >= 0 ? "+" : ""}${change.toFixed(1)}`,
      ),
    );
  }
  const dot = el("span", { width: "6px", height: "6px", borderRadius: "50%", background: color, display: "inline-block" });
  const caption = el("div", { display: "flex", alignItems: "center", gap: "6px", marginTop: "2px", color: palette.muted, fontSize: "10px" });
  caption.append(dot, el("span", {}, t("kpi.month")));
  row.append(caption);
  return row;
}

async function main() {
  const mount = document.getElementById("root")!;
  const home = new URL(`${base}${lang}/`, location.origin).toString();
  try {
    const [index, forecast] = await Promise.all([load<Payload>("index"), load<ForecastPayload>("forecast")]);

    const isIndex = metric === "index";
    const pillarValue = isIndex ? null : index.summary.pillars[metric] ?? null;
    const points = isIndex
      ? index.series.map((p) => ({ date: p.date, value: p.value }))
      : (await load<Record<string, { points: [string, number][] }>>("components.json"))[metric]?.points
          ?.map(([date, value]) => ({ date, value })) ?? [];

    const color = isIndex ? palette.fg : COLORS[metric as keyof typeof COLORS] ?? palette.fg;
    const value = isIndex ? index.summary.value : pillarValue;

    const body: HTMLElement[] = [
      header(t("kpi.index"), t("embed.badge"), color),
      kpi(fmt(value), isIndex ? index.summary.mom_change : null, color),
      el(
        "div",
        { display: "flex", justifyContent: "space-between", color: palette.muted, fontSize: "10px", marginTop: "1px" },
        month(index.summary.date),
      ),
    ];

    const spark = sparkline(points.slice(-60), color);
    const sparkWrap = el("div", { margin: "6px -2px 4px" });
    sparkWrap.append(spark);
    body.push(sparkWrap);

    if (forecast.available && forecast.points?.length) {
      // The card is a teaser: show the first month that is actually ahead of the
      // headline, not the furthest one. Points can also carry a provisional tail,
      // so relying on the last element named January for an October value.
      const next =
        forecast.points.find((point) => point.date > index.summary.date) ??
        forecast.points[forecast.points.length - 1];
      const beats = forecast.backtest?.beats_random_walk;
      const row = el("div", {
        display: "flex",
        justifyContent: "space-between",
        gap: "8px",
        borderTop: `1px solid ${palette.line}`,
        paddingTop: "6px",
        fontSize: "10px",
        color: palette.muted,
      });
      row.append(
        el("span", {}, `${t("embed.forecast")} ${month(next.date)}: `),
        el("span", { color: palette.fg }, `${fmt(next.value)} (${fmt(next.low)}–${fmt(next.high)})`),
        el("span", { color: beats ? COLORS.adoption : "#ff5d6c" }, beats ? t("embed.beats") : t("embed.loses")),
      );
      body.push(row);
    }

    body.push(
      el(
        "div",
        { marginTop: "6px", fontSize: "9px", color: palette.muted, display: "flex", justifyContent: "space-between" },
        "AIDX · aidx.space",
      ),
    );

    mount.append(card(body, home));
  } catch (error) {
    mount.append(
      card(
        [el("div", { fontSize: "12px", color: palette.muted }, `AIDX: ${String(error)}`)],
        new URL(base, location.origin).toString(),
      ),
    );
  }
}

void main();
