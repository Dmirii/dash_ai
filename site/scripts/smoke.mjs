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

writeFileSync(join(work, "entry.tsx"), `import App from "${join(root, "src/App.tsx")}";\nexport default App;\n`);

await build({
  input: join(work, "entry.tsx"),
  platform: "node",
  external: (id) =>
    ["react", "react-dom", "react-dom/client", "react/jsx-runtime", "react-dom/server"].includes(id) ||
    id.endsWith(".css"),
  transform: { jsx: "react-jsx", define: { "import.meta.env.BASE_URL": '"/"' } },
  output: { file: join(work, "app.cjs"), format: "cjs" },
});

const dom = new JSDOM("<!doctype html><html><body><div id=\"root\"></div></body></html>", {
  url: "https://example.test/ru/",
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
const App = (await import(join(work, "app.cjs"))).default ?? require(join(work, "app.cjs"));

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
const checks = [
  ["renders the index title", /Сводный индекс|Composite index|综合指数/.test(text)],
  ["renders all three pillars", /Внимание/.test(text) && /Внедрение/.test(text) && /Инновации/.test(text)],
  ["renders the event timeline", /ChatGPT/.test(text) && /DeepSeek/.test(text)],
  ["renders market context", /Биткойн/.test(text)],
  ["renders the method section", /Как это считается/.test(text)],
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
];

let failed = 0;
for (const [name, ok] of checks) {
  console.log(`${ok ? "ok  " : "FAIL"}  ${name}`);
  if (!ok) failed += 1;
}
console.log(`\n${checks.length - failed}/${checks.length} checks passed`);
process.exit(failed ? 1 : 0);
