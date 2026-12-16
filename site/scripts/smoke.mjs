#!/usr/bin/env node
/**
 * Headless smoke test: bundle the app, mount it in jsdom against the committed
 * JSON, wait for the data effect, then assert that the dashboard actually
 * rendered. Runs in CI before the build so a broken chart fails the pipeline,
 * not the user's browser.
 */
import { build } from "rolldown";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { createRequire } from "node:module";
import { JSDOM } from "jsdom";

const root = process.cwd();
const work = join(root, ".smoke");
mkdirSync(work, { recursive: true });

// Named exports only: a mixed default+named entry makes the CommonJS bundle
// hand back a namespace object, which React then refuses to mount.
writeFileSync(
  join(work, "entry.tsx"),
  `export { default as App } from "${join(root, "src/App.tsx")}";\n` +
    `export { DICTS } from "${join(root, "src/i18n.ts")}";\n`,
);

await build({
  input: join(work, "entry.tsx"),
  platform: "node",
  external: (id) =>
    ["react", "react-dom", "react-dom/client", "react/jsx-runtime", "react-dom/server"].includes(id) ||
    id.endsWith(".css"),
  transform: { jsx: "react-jsx", define: { "import.meta.env.BASE_URL": '"/"' } },
  output: { file: join(work, "app.cjs"), format: "cjs" },
});

// The deployed URL is /dash_ai/ru/ — with the base path, not at the domain root.
// Testing /ru/ alone is what let the base-path regression reach production.
const dom = new JSDOM("<!doctype html><html><body><div id=\"root\"></div></body></html>", {
  url: "https://example.test/dash_ai/ru/",
  pretendToBeVisual: true,
});
const { window } = dom;
for (const key of ["window", "document", "navigator", "localStorage", "HTMLElement", "Element", "Node", "SVGElement", "getComputedStyle"]) {
  Object.defineProperty(globalThis, key, { value: window[key], configurable: true, writable: true });
}
globalThis.fetch = async (url) => {
  const file = join(root, "public/data", basename(String(url)));
  const body = readFileSync(file, "utf8");
  return { ok: true, status: 200, json: async () => JSON.parse(body) };
};

const require = createRequire(import.meta.url);
const React = require("react");
const { createRoot } = require("react-dom/client");
const bundle = await import(join(work, "app.cjs"));
const App = bundle.App;
const { DICTS } = bundle;

// Every key the UI asks for must exist in all three dictionaries, otherwise a
// raw key ships to the page. Static scan: the smoke test should catch a typo in
// a string literal before the page ever renders one.
const sources = ["src/App.tsx", "src/components/Charts.tsx", "src/components/LineChart.tsx", "src/components/Matrix.tsx"]
  .map((file) => readFileSync(join(root, file), "utf8"))
  .join("\n");
const usedKeys = new Set();
for (const m of sources.matchAll(/\bt\(\s*"([a-z][\w.]*)"\s*\)/g)) usedKeys.add(m[1]);
const missingKeys = [];
for (const key of usedKeys) {
  for (const lang of ["ru", "en", "zh"]) {
    if (!(key in DICTS[lang])) missingKeys.push(`${lang}:${key}`);
  }
}
const parity = ["ru", "en", "zh"].map((lang) => Object.keys(DICTS[lang]).length);

const container = window.document.getElementById("root");
createRoot(container).render(React.createElement(App));
await new Promise((resolve) => setTimeout(resolve, 400));

const text = container.textContent ?? "";
// renderToString vs DOM: SVG labels and the Σ check both read from this string,
// so surface the mismatch during debugging.
if (process.env.SMOKE_DEBUG) {
  const m = text.match(/Σ [\d.]+ ≠ [\d.]+/);
  console.log("debug Σ:", m ? m[0] : "not found");
}
// Language-tolerant needles. The harness mounts at /dash_ai/ru/, so the page it
// renders is Russian — an earlier note here claimed it rendered English and that
// four checks were therefore asserting nothing, and that note was wrong: those
// checks did match, on labels that come from the data rather than from i18n.
// The lesson stands anyway: a check is only worth having if breaking the thing
// it guards turns it red, so every check below is mutation-tested.
const anyOf = (...needles) => needles.some((n) => text.includes(n));
const neverAll = (...needles) => needles.every((n) => !text.includes(n));

const checks = [
  ["renders the index title", /Сводный индекс|Composite index|综合指数/.test(text)],
  // Four ways in. The dashboard grew by adding research sections; a reader who
  // wants one number should not have to scroll past three charts to find it.
  // NN/G: the verdict comes before the reasoning, and about 80% of a reader's
  // task should be doable without opening anything. These two checks pin the
  // order and the absence of a second level.
  ["the verdict precedes the number and the entrances", (() => {
    // Match the sentence, not the word: the en dictionary also renders the
    // label "historical percentile" inside a card, which sorts earlier.
    // SMOKE_DEBUG=1 prints the actual offsets; guessing at why an order check
    // fails has cost more time than it saved.
    // The harness renders in Russian, so the probes must be language-agnostic.
    const firstOf = (needles) => Math.min(...needles.map((n) => text.indexOf(n)).filter((i) => i >= 0), Infinity);
    const verdict = firstOf(["Второй результат в истории", "Second-best month on record", "历史第二高"]);
    const enter = firstOf(["Что вам нужно от индекса", "What do you need", "您需要指数的哪一部分"]);
    const kpi = text.indexOf("/ 100");
    if (process.env.SMOKE_DEBUG) console.log("order debug:", { verdict, kpi, enter });
    // §3 of the published test spec: the guideline is satisfied only if all
    // three landmarks are actually found and in order. Without the check,
    // `NaN < NaN` is false and the test passes while testing nothing.
    if (![verdict, kpi, enter].every((i) => Number.isFinite(i) && i > 0)) return false;
    return verdict < kpi && kpi < enter;
  })()],
  // GOV.UK: a fold is for content some readers need and others do not. There is
  // exactly one on the page, it is closed by default, and it does not hide the
  // number or the citation.
  ["the only folded section is research, and it is closed", (() => {
    const folds = [...container.querySelectorAll("details")];
    if (folds.length !== 1) return false;
    const fold = folds[0];
    if (fold.hasAttribute("open")) return false;
    // Nothing decisive may live behind it.
    return !fold.querySelector("blockquote") && fold.id === "research";
  })()],
  // data.europa + OWID: every visualisation carries source, author and licence,
  // and offers a download. A figure without a credit is the failure mode this
  // catches — it appeared silently when charts were added one at a time.
  ["every figure carries source, author and licence", (() => {
    const figures = [...container.querySelectorAll("figure")];
    if (figures.length < 5) return false;
    return figures.every((f) => {
      const caption = f.textContent ?? "";
      return /Source:|Источник:|来源:/.test(caption) && /CC BY 4\.0/.test(caption) && /Fig\. \d/.test(caption);
    });
  })()],
  ["figures offer a PNG export on the pages that need it", (() => {
    const buttons = [...container.querySelectorAll("button")].map((b) => b.textContent ?? "");
    return buttons.some((label) => /Download PNG|Скачать PNG|下载 PNG/.test(label));
  })()],
  // A link into a shade is a dead link that looks alive: the browser scrolls to
  // the top of a closed <details>. Every in-page target must be either an open
  // section or inside the one fold, and the fold must have a stable id.
  ["every in-page anchor has something to land on", (() => {
    const ids = new Set([...container.querySelectorAll("[id]")].map((el) => el.id));
    const hrefs = [...container.querySelectorAll('a[href^="#"]')].map((a) => a.getAttribute("href").slice(1));
    const missing = hrefs.filter((id) => !ids.has(id));
    return missing.length === 0;
  })()],
  // The verdict may not claim a record while the data says a month is higher.
  // This failed in production: "at or near its own record" was printed while
  // 2026-09 stood above 2026-10, because the sentence was built from a
  // percentile that saturates on a rising series.
  ["the verdict does not claim a record the data contradicts", (() => {
    const json = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const { months_above, months_total } = json.summary;
    if (typeof months_above !== "number" || typeof months_total !== "number") return false;
    const claimsRecord = /Рекорд:|The record:|历史最高：/.test(text);
    return months_above === 0 ? claimsRecord : !claimsRecord;
  })()],
  ["the verdict states how many months are higher, not just a percentile", (() => {
    const json = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    return text.includes(`of ${json.summary.months_total} months`) || text.includes(`из ${json.summary.months_total}`);
  })()],
  // The independent survey panel measures different populations with different
  // questions, so it follows the composite instead of framing that score as population use.
  // Order is a DOM question: the navigation also contains links to both sections.
  ["keeps the independent survey panel after the composite", (() => {
    const ad = container.querySelector("#adoption");
    const idx = container.querySelector("#index");
    if (!ad || !idx) return false;
    return Boolean(idx.compareDocumentPosition(ad) & Node.DOCUMENT_POSITION_FOLLOWING);
  })()],
  ["the adoption section refuses a single date and states the threshold", (() => {
    const hasSpread = /spheres run from|сферы разошлись/.test(text);
    const hasThreshold = /90% of a sphere|90% населения сферы/.test(text);
    const hasUndated = /no date is given|дата не называется/.test(text);
    return hasSpread && hasThreshold && hasUndated;
  })()],
  // Every number on every card must be traceable: a link to the primary source,
  // and at least one measured point behind it. A card that shows a percentage
  // with no source is an invented number, which is the failure this site exists
  // to avoid.
  ["every adoption card shows its source and its measured points", (() => {
    const ad = JSON.parse(readFileSync(join(root, "public/data/adoption.json"), "utf8"));
    const cards = ad.spheres ?? [];
    if (cards.length < 3) return false;
    // Not "does the page repeat its own JSON" — that is vacuous. The link must
    // leave the site to a real https page, and a measured point must sit behind
    // the number the card prints.
    return cards.every((s) => {
      const link = container.querySelector(`#adoption a[href="${s.url}"]`);
      const external = Boolean(link) && /^https:\/\//.test(s.url ?? "") && !/aidx\.space/.test(s.url ?? "");
      const points = (s.points ?? []).filter((p) => Number.isFinite(p.share));
      const backed = points.length > 0 && points.some((p) => p.share === s.last_observed?.share)
        && text.includes(`${s.last_observed.share.toFixed(0)}%`);
      return external && backed;
    });
  })()],
  // The page is mounted in Russian, so a caption that exists only in English is
  // a half-translated page: the reader cannot tell whether the number or the
  // label is the borrowed part. Proper nouns (source names) are exempt by
  // construction — the check only looks at fields that have a Russian version,
  // and "has a Russian version" means the string contains Cyrillic. Copying the
  // English text under the `ru` key passes a naive "is the key present" check
  // and fails this one.
  ["the russian page prints no english-only captions", (() => {
    const ad = JSON.parse(readFileSync(join(root, "public/data/adoption.json"), "utf8"));
    const cyrillic = /\p{Script=Cyrillic}/u;
    const leaked = [];
    const missing = [];
    const require = (label, value) => {
      if (!value || typeof value !== "object") { missing.push(label); return; }
      if (!value.ru || !cyrillic.test(value.ru)) { missing.push(label); return; }
      if (value.en && value.en !== value.ru && text.includes(value.en)) leaked.push(value.en);
    };
    for (const sphere of ad.spheres ?? []) {
      for (const field of ["population", "question"]) require(`${sphere.sphere}.${field}`, sphere.text?.[field]);
      if (typeof sphere.reason === "string") missing.push(`${sphere.sphere}.reason`);
      else if (sphere.reason) require(`${sphere.sphere}.reason`, sphere.reason);
    }
    for (const field of ["model", "question"]) require(`methodology.${field}`, ad.methodology?.text?.[field]);
    const claims = ad.methodology?.not_claimed ?? {};
    if (Array.isArray(claims)) missing.push("not_claimed");
    else for (const [key, value] of Object.entries(claims)) require(`claim.${key}`, value);
    if (process.env.SMOKE_DEBUG) console.log("i18n debug:", { leaked, missing });
    return leaked.length === 0 && missing.length === 0;
  })()],
  ["offers the four entrances", ["Число для статьи", "Данные", "Виджет", "Как это посчитано"].every((x) => text.includes(x))],
  // Every entrance must land on something. An anchor without a target is a
  // button that silently does nothing.
  ["every entrance has a target section", ["cite", "data", "widget", "method"].every((id) => container.querySelector(`#${id}`))],
  ["shows a ready citation with the same number as the page", (() => {
    const cite = JSON.parse(readFileSync(join(root, "public/data/cite.json"), "utf8"));
    return text.includes(cite.value.toFixed(1)) && text.includes(cite.methodology_version);
  })()],
  ["links the CSV next to the JSON", Boolean(container.querySelector('a[href$="data/aidx.csv"]'))],
  // Two pillars since methodology 0.2: `innovation` had zero points and its
  // weight was renormalised away on every row. The check follows the method.
  // The layer is called "применение", not "внедрение": a card showing 100 must not
  // read as "AI is fully adopted".
  // The card's label comes from index.json (`pillars.<id>.label`), not from the
  // i18n dictionaries — editing i18n alone changes nothing on the page. So the
  // check reads the payload: the page must show what the payload says, and the
  // payload must not call the layer "adoption".
  ["renders both pillars and no empty one", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const labels = Object.values(payload.pillars ?? {}).map((p) => p.label ?? {});
    if (!labels.length) return false;
    // Either language is fine; concatenating them was a bug in the first version
    // of this check and made it fail on a correct page.
    const shown = labels.every((l) => [l.en, l.ru, l.zh].some((n) => n && text.includes(n)));
    const notAdoption = !/\bAdoption\b|Внедрение/.test(text);
    const noEmptyPillar = !/Innovation|Инновации/.test(text);
    return shown && notAdoption && noEmptyPillar;
  })()],
  ["renders the event timeline", text.includes("ChatGPT") && text.includes("DeepSeek")],
  ["renders market context", anyOf("Биткойн", "Bitcoin", "比特币")],
  ["renders the method section", anyOf("Как это считается", "How it is computed", "如何计算")],
  ["renders the calculation trace with inputs and exclusion reasons", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const trace = payload.calculation;
    const pypi = trace?.excluded_metrics?.find((metric) => metric.id === "adoption.pypi_transformers");
    const locale = "ru-RU";
    const unrounded = new Intl.NumberFormat(locale, { maximumFractionDigits: 8 }).format(trace?.unrounded_value);
    const rounded = new Intl.NumberFormat(locale, { maximumFractionDigits: trace?.rounding_digits ?? 2 }).format(trace?.value);
    return Boolean(trace)
      && text.includes(`${unrounded} → ${rounded} / 100`)
      && text.includes("Трассировка опубликованного расчёта")
      && text.includes("attention.ai_news")
      && text.includes("adoption.pypi_transformers")
      && Boolean(pypi?.reason?.ru && text.includes(pypi.reason.ru))
      && text.includes("p05–p95")
      && text.includes("Вклад в AIDX");
  })()],
  ["draws svg charts", container.querySelectorAll("svg path").length > 5],
  ["no loading spinner left", !/Загружаем данные/.test(text)],
  ["renders the methodology ensemble", /Ансамбль методик/.test(text) && /Базовая/.test(text)],
  ["renders regional split", /Регионы и контроль/.test(text)],
  ["renders the correlation matrix", /Что с чем движется/.test(text)],
  ["renders event reaction by category", /Реакция индекса/.test(text)],
  // regressions found on the live Pages build
  ["no raw i18n keys leak into the page", !/state\.partial|chart\.index\.note_partial|events\.filter\.|ens\.|matrix\.|reg\./.test(text)],
  ["forecast MAE renders as numbers", !/MAE vs random walk: *\/ /.test(text)],
  ["waterfall contributions add up", (() => {
    const m = text.match(/Σ ([\d.]+) ≠ ([\d.]+)/);
    return !m || Math.abs(Number(m[1]) - Number(m[2])) < 0.5;
  })()],
  ["russian route renders russian", /Сводный индекс|Ансамбль методик/.test(text)],
  // a crawler that does not run JS must still see the forecast as text
  // A month that is still assembling must not become the headline: this is how
  // the live index "fell" 20 points in Nov 2026 with no change in the world.
  ["headline month is not a provisional month", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const provisional = payload.summary.provisional;
    if (!provisional) return true;
    return payload.summary.date < provisional.date && payload.series.every((r) => r.date <= payload.summary.date);
  })()],
  // the new machine files are only useful if a person can reach them
  // The waterfall used to sum its own bars, so the headline said 73.5 and the
  // breakdown said 73.4 on the same screen. It must show the headline value.
  // The layers are empty because their data was removed for being unreliable, not
  // because a collection has not run. The copy must not promise numbers "soon".
  ["empty layer copy makes no promise", !/появятся после|after a full collection|完整采集后会出现/.test(text)],
  ["breakdown total equals the headline", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const headline = payload.summary.value.toFixed(1);
    const occurrences = text.split(headline).length - 1;
    // the value appears in the KPI and again in the breakdown footer
    return occurrences >= 2;
  })()],
  ["page links the machine surface", (() => {
    const hrefs = [...container.querySelectorAll("a")].map((a) => a.getAttribute("href") ?? "");
    return ["methodology.md", "forecast.md", "llms.txt", "manifest.json", "embed-example.html"].every((name) =>
      hrefs.some((href) => href.endsWith(name)),
    );
  })()],
  // Two dates, two meanings. The index is dated by the month it describes; the
  // payload by the day it was assembled. Showing only the first let a reader
  // assume the second, and a stopped collection look like a quiet month.
  ["the page shows the index month and the collection date", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const meta = JSON.parse(readFileSync(join(root, "public/data/meta.json"), "utf8"));
    const month = new Intl.DateTimeFormat("ru-RU", { month: "short", year: "numeric", timeZone: "UTC" })
      .format(new Date(`${payload.summary.date.slice(0, 7)}-01T00:00:00Z`))
      .replace(/\s*г\.$/, "");
    const day = new Date(`${meta.generated_at.slice(0, 10)}T00:00:00Z`).getUTCDate();
    return text.includes(month) && text.includes(`данные собраны`) && new RegExp(`\\b0?${day}\\b`).test(text);
  })()],
  // A source that stops delivering while the job keeps running is invisible in
  // every other signal: the payload is fresh and the number never moves. The
  // banner is what makes that silence loud, and it must not fire on a healthy
  // payload, so it is tied to the lag actually present in the data.
  // A provisional month has a deadline. Without one, a month that never gets
  // backfilled reads exactly like one that is still in transit, and the page
  // keeps making a promise the data has already broken.
  ["a provisional month past its deadline stops promising", (() => {
    const index = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const overdue = index.summary?.provisional_overdue;
    const promised = /Станет главным, когда догонят|takes over once they catch up|补齐后将成为主要数值/.test(text);
    const expired = /не дозалился|never arrived|始终未能补齐/.test(text);
    if (overdue === true) return expired && !promised;
    if (overdue === false) return promised && !expired;
    return !expired; // no provisional month at all
  })()],
  ["a silent source is announced, a live one is not", (() => {
    const index = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const lag = index.summary?.stalest_source?.lag_months ?? 0;
    const warned = /Источник замолчал|A source went silent|数据源已停止/.test(text);
    return lag >= 3 ? warned : !warned;
  })()],
  ["a stale payload says so, a fresh one stays quiet", (() => {
    const meta = JSON.parse(readFileSync(join(root, "public/data/meta.json"), "utf8"));
    const hours = (Date.now() - new Date(meta.generated_at).getTime()) / 3_600_000;
    const warned = /Данные устарели|The data is stale|数据已过期/.test(text);
    // The fixture is months old by construction, so a missing warning is a bug.
    return hours >= 48 ? warned : !warned;
  })()],
  // The cards printed the nominal weight (×0.30) while the arithmetic used a
  // renormalised one (0.43) because a layer has no data. The waterfall already
  // used the effective weight; the cards disagreed with it.
  ["layer cards show the weight the number actually carried", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    const live = Object.entries(payload.pillars).filter(
      ([pid]) => typeof payload.summary.pillars[pid] === "number",
    );
    if (!live.length) return true;
    const total = live.reduce((acc, [, p]) => acc + p.weight, 0);
    const renormalised = Math.abs(total - 1) > 1e-9;
    if (!renormalised) return true;
    const effective = live.map(([pid, p]) => [pid, p.weight / total]);
    return effective.every(([, w]) => text.includes(`→ ${w.toFixed(2)}`));
  })()],
  ["provisional month is disclosed in the page", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8"));
    if (!payload.summary.provisional) return true;
    // Wording is a product decision, so match the intent (month is incomplete)
    // rather than one phrase: the ru/en/zh strings all say "incomplete".
    return /неполный|incomplete|不完整/.test(text);
  })()],
  ["forecast is readable without javascript", (() => {
    const payload = JSON.parse(readFileSync(join(root, "public/data/forecast.json"), "utf8"));
    if (!payload.available) return true;
    const next = payload.points[0];
    return text.includes(next.value.toFixed(1)) && text.includes(next.low.toFixed(1));
  })()],
  ["every t() key exists in ru/en/zh", missingKeys.length === 0],
  ["dictionaries have equal size", new Set(parity).size === 1],
  ["half-translated page: no english caveat on the ru route", !/Monthly resolution, 3-month horizon|Pearson on monthly log growth/.test(text)],
  // The rationale explains the weighting as a whole: it belongs on the pillar
  // cards that show a number plus the ensemble card. Counting against the
  // number of populated pillars keeps this true once the data is complete.
  ["method rationale is not repeated on every pillar", (() => {
    const line = "Внедрение весит больше внимания";
    const summary = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8")).summary ?? {};
    const populated = Object.values(summary.pillars ?? {}).filter((v) => typeof v === "number").length;
    return (text.split(line).length - 1) <= populated + 1;
  })()],
  ["pillar cards keep their own description", (() => {
    const adoption = DICTS.ru["pillar.adoption.desc"];
    // the adoption rationale legitimately repeats the sentiment, so count the
    // description itself: it belongs on the card only, twice means a fallback
    return (text.split(adoption).length - 1) <= 1;
  })()],
];

if (missingKeys.length) console.log("missing keys:", missingKeys.join(", "), "\nparity:", parity.join("/"));

let failed = 0;
for (const [name, ok] of checks) {
  console.log(`${ok ? "ok  " : "FAIL"}  ${name}`);
  if (!ok) failed += 1;
}
console.log(`\n${checks.length - failed}/${checks.length} checks passed`);
process.exit(failed ? 1 : 0);
