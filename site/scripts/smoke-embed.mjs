#!/usr/bin/env node
/**
 * The embed page is shipped to third-party sites, so it is tested separately:
 * it must bundle without React, render its card from the committed payload, and
 * keep the CORS-safe, dependency-free promise that widget.js makes.
 */
import { build } from "rolldown";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { createRequire } from "node:module";
import { JSDOM } from "jsdom";

// The widget is rendered in the *visitor's* timezone, which is not the author's:
// the live card showed "сент." for the October headline exactly because of that.
process.env.TZ = "America/New_York";

const root = process.cwd();
const work = join(root, ".smoke");
mkdirSync(work, { recursive: true });

const result = await build({
  input: join(root, "embed/embed.ts"),
  platform: "browser",
  transform: { define: { "import.meta.env.BASE_URL": '"/"' } },
  output: { file: join(work, "embed.mjs"), format: "esm" },
});
if (typeof result === "object" && result.warnings?.length) {
  for (const warning of result.warnings) console.log("warn:", warning.message ?? warning);
}

// The widget must not need React: a site embedding it should never download it.
const bundleText = readFileSync(join(work, "embed.mjs"), "utf8");
const pullsReact = /["']react(-dom)?(\/client)?["']/.test(bundleText);

const dom = new JSDOM("<!doctype html><html><body><div id=\"root\"></div></body></html>", {
  // no ?base= on purpose: the page must work when opened directly, and it must
  // work under a deployment prefix like /dash_ai/embed/
  url: "https://example.test/dash_ai/embed/?lang=ru&metric=index",
  pretendToBeVisual: true,
});
const { window } = dom;
for (const key of ["window", "document", "navigator", "location", "localStorage", "HTMLElement", "Element", "Node", "SVGElement", "getComputedStyle"]) {
  Object.defineProperty(globalThis, key, { value: window[key], configurable: true, writable: true });
}
globalThis.fetch = async (url) => {
  const file = join(root, "public/data", basename(String(url)));
  const body = readFileSync(file, "utf8");
  return { ok: true, status: 200, json: async () => JSON.parse(body) };
};

await import(join(work, "embed.mjs"));
await new Promise((resolve) => setTimeout(resolve, 400));

const container = window.document.getElementById("root");
const text = container.textContent ?? "";
const index = JSON.parse(readFileSync(join(root, "public/data/index.json"), "utf8")).summary;
const forecast = JSON.parse(readFileSync(join(root, "public/data/forecast.json"), "utf8"));

const checks = [
  ["embed does not bundle React", !pullsReact],
  ["embed is small (no dashboard code)", bundleText.length < 120_000],
  ["renders the current index value", text.includes(index.value.toFixed(1))],
  ["works under a deployment prefix without ?base=", !/HTTP 404/.test(text)],
  ["renders a month label", /[а-я]{3}/i.test(text)],
  // the headline month in the payload and the month printed on the card must be
  // the same one; "73.4 (сент. 2026)" while the value is for October is a lie
  ["prints the headline month", (() => {
    const ru = new Intl.DateTimeFormat("ru", { month: "short", year: "numeric", timeZone: "UTC" });
    return text.includes(ru.format(new Date(index.date)));
  })()],
  ["links to the full dashboard", !!container.querySelector('a[href*="/ru/"]')],
  ["draws an svg sparkline", container.querySelectorAll("svg path").length >= 2],
  // the teaser must be the *next* month after the headline, not the end of the horizon
  ["forecast row shows the next month", (() => {
    const point = forecast.points.find((p) => p.date > index.date) ?? forecast.points.at(-1);
    const ru = new Intl.DateTimeFormat("ru", { month: "short", year: "numeric", timeZone: "UTC" });
    return text.includes(ru.format(new Date(point.date))) && text.includes(point.value.toFixed(1));
  })()],
  ["sets the iframe document language", window.document.documentElement.lang === "ru"],
  ["sets a document title in the widget's language", /AIDX — встраиваемый виджет/.test(window.document.title)],
  // an iframe hosted on someone else's page resolves relative links against that
  // page, so every link out of the widget must be absolute
  ["links out of the iframe are absolute", (() => {
    const href = container.querySelector("a")?.getAttribute("href") ?? "";
    return /^https?:\/\//.test(href);
  })()],
  ["no raw i18n keys in the widget", !/\b(kpi|embed|state|chart)\.[a-z_]+\b/i.test(text)],
];

let failed = 0;
for (const [name, ok] of checks) {
  console.log(`${ok ? "ok  " : "FAIL"}  ${name}`);
  if (!ok) failed += 1;
}
console.log(`\n${checks.length - failed}/${checks.length} embed checks passed`);
process.exit(failed ? 1 : 0);
