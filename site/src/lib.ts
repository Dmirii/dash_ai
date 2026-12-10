import type { AdoptionPayload, CitationPayload, Dataset, Point, SeriesBlock } from "./types";

const CACHE_KEY = "aidx.dataset.v1";
const CACHE_TTL_MS = 30 * 60 * 1000;

const FILES = [
  "meta",
  "index",
  "methods",
  "regional",
  "matrix",
  "market",
  "components",
  "correlations",
  "forecast",
  "events",
] as const;

type FileName = (typeof FILES)[number];

async function fetchJson<T>(name: FileName): Promise<T> {
  const url = `${import.meta.env.BASE_URL}data/${name}.json`;
  const res = await fetch(url, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${name}.json: HTTP ${res.status}`);
  return (await res.json()) as T;
}

/**
 * The citation is fetched on its own and is allowed to fail: a missing
 * `cite.json` costs the "copy quote" button, not the dashboard.
 */
export async function loadCitation(): Promise<CitationPayload | null> {
  try {
    const url = `${import.meta.env.BASE_URL}data/cite.json`;
    const res = await fetch(url, { cache: "no-cache" });
    if (!res.ok) return null;
    return (await res.json()) as CitationPayload;
  } catch {
    return null;
  }
}

/** Loads the whole payload once; falls back to the last good copy in localStorage. */
export async function loadDataset(): Promise<{ data: Dataset; cached: boolean }> {
  try {
    const entries = await Promise.all(FILES.map((name) => fetchJson(name)));
    const data = Object.fromEntries(FILES.map((f, i) => [f, entries[i]])) as unknown as Dataset;
    try {
      localStorage.setItem(CACHE_KEY, JSON.stringify({ at: Date.now(), data }));
    } catch {
      /* quota is not worth failing over */
    }
    return { data, cached: false };
  } catch (error) {
    const raw = localStorage.getItem(CACHE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as { at: number; data: Dataset };
      if (Date.now() - parsed.at < CACHE_TTL_MS * 24) return { data: parsed.data, cached: true };
    }
    throw error;
  }
}

// ---------------------------------------------------------------- formatting
export function formatValue(
  value: number | null | undefined,
  format: "int" | "usd" | "rub" | "float",
  lang: string,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const locale = lang === "zh" ? "zh-CN" : lang === "en" ? "en-US" : "ru-RU";
  switch (format) {
    case "int":
      return new Intl.NumberFormat(locale, { notation: "compact", maximumFractionDigits: 1 }).format(value);
    case "usd":
      return new Intl.NumberFormat(locale, {
        style: "currency",
        currency: "USD",
        maximumFractionDigits: value >= 100 ? 0 : 2,
      }).format(value);
    case "rub":
      return `${new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value)} ₽`;
    default:
      return new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value);
  }
}

export function formatMonth(month: string, lang: string, withYear = true): string {
  const locale = lang === "zh" ? "zh-CN" : lang === "en" ? "en-US" : "ru-RU";
  // Accepts "YYYY-MM" (chart axis keys) and "YYYY-MM-DD" (payload dates).
  const date = new Date(`${month.slice(0, 7)}-01T00:00:00Z`);
  if (Number.isNaN(date.getTime())) return month;
  return new Intl.DateTimeFormat(locale, {
    month: "short",
    year: withYear ? "numeric" : undefined,
    timeZone: "UTC",
  }).format(date);
}

export function formatDate(iso: string, lang: string): string {
  const locale = lang === "zh" ? "zh-CN" : lang === "en" ? "en-US" : "ru-RU";
  const date = new Date(`${iso.slice(0, 10)}T00:00:00Z`);
  return new Intl.DateTimeFormat(locale, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(date);
}

/**
 * How old the payload is, in whole hours. The index is a monthly number, so a
 * fresh one changes nothing: this is here to catch a collection that stopped,
 * which otherwise looks exactly like a quiet month.
 */
export function hoursSince(iso: string | undefined, now = Date.now()): number | null {
  if (!iso) return null;
  const then = new Date(`${iso.slice(0, 19)}Z`).getTime();
  if (Number.isNaN(then)) return null;
  return Math.floor((now - then) / 3_600_000);
}

export function signed(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const rounded = value.toFixed(digits).replace(/\.0+$/, "");
  return value > 0 ? `+${rounded}` : rounded;
}

// ------------------------------------------------------------------- series
export function toMap(points: Point[]): Map<string, number> {
  return new Map(points.map(([d, v]) => [d.slice(0, 7), v]));
}

/** Robust 0..100 scaling against the series' own 5th/95th percentile. */
export function normalize(points: Point[], low = 0.05, high = 0.95): Point[] {
  const values = points.map(([, v]) => v).sort((a, b) => a - b);
  if (values.length < 2) return points.map(([d]) => [d, 50]);
  const at = (p: number) => {
    const pos = (values.length - 1) * p;
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    return lo === hi ? values[lo] : values[lo] * (hi - pos) + values[hi] * (pos - lo);
  };
  const lo = at(low);
  const hi = at(high);
  if (hi <= lo) return points.map(([d]) => [d, 50]);
  return points.map(([d, v]) => [d, Math.max(0, Math.min(100, (100 * (v - lo)) / (hi - lo)))]);
}

/** Convert a monthly series to an equal-weight index (first value = 100). */
export function rebase(points: Point[], base = 100): Point[] {
  if (!points.length) return [];
  const first = points[0][1] || 1;
  return points.map(([d, v]) => [d, (v / first) * base]);
}

export function mergeByMonth(blocks: SeriesBlock[]): Map<string, number[]> {
  const out = new Map<string, number[]>();
  blocks.forEach((block) => {
    rebase(block.points).forEach(([d, v]) => {
      const key = d.slice(0, 7);
      const row = out.get(key) ?? [];
      row.push(v);
      out.set(key, row);
    });
  });
  return out;
}

export function latest<T>(items: T[]): T | undefined {
  return items.length ? items[items.length - 1] : undefined;
}

export const PILLAR_COLORS: Record<string, string> = {
  attention: "#ff8a3d",
  adoption: "#3ddc97",
  innovation: "#6aa9ff",
};

export const MARKET_COLORS = ["#f7b955", "#c084fc", "#6aa9ff", "#3ddc97", "#ff5d6c", "#94a3b8"];

export const CATEGORY_COLORS: Record<string, string> = {
  model: "#6aa9ff",
  policy: "#ff8a3d",
  chips: "#3ddc97",
  money: "#f7b955",
  corporate: "#c084fc",
  war: "#ff5d6c",
};

/**
 * The adoption forecast is a separate payload on purpose: it is built from
 * external surveys with their own populations, not from our monthly series, and
 * a reader must not mistake one for the other. A missing file costs one
 * section, not the dashboard.
 */
export async function loadAdoption(): Promise<AdoptionPayload | null> {
  try {
    const url = `${import.meta.env.BASE_URL}data/adoption.json`;
    const res = await fetch(url, { cache: "no-cache" });
    if (!res.ok) return null;
    return (await res.json()) as AdoptionPayload;
  } catch {
    return null;
  }
}
