import { build } from "rolldown";
import { mkdtempSync, writeFileSync, readFileSync } from "node:fs";
import { mkdirSync } from "node:fs";
const require_mkdir = (d) => mkdirSync(d, { recursive: true });
import { join } from "node:path";
import { createRequire } from "node:module";

const dir = join(process.cwd(), ".smoke");
require_mkdir(dir);
writeFileSync(join(dir, "entry.tsx"), `
import App from "${process.cwd()}/src/App.tsx";
export default App;
`);
await build({
  input: join(dir, "entry.tsx"),
  platform: "node",
  external: (id) => ["react", "react-dom", "react/jsx-runtime", "react-dom/server"].includes(id) || id.endsWith(".css"),
  transform: { jsx: "react-jsx" },
  transform: { jsx: "react-jsx", define: { "import.meta.env.BASE_URL": '"/"' } },
  output: { file: join(dir, "out.cjs"), format: "cjs" },
});

const store = new Map();
globalThis.window = { location: { pathname: "/ru/" }, setTimeout: (f) => { f(); return 0; }, clearTimeout: () => {} };
globalThis.localStorage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) };
Object.defineProperty(globalThis, "navigator", { value: { language: "ru-RU" }, configurable: true });
globalThis.document = { documentElement: { lang: "", dataset: {} } };
globalThis.fetch = async (url) => {
  const name = String(url).split("/").pop();
  const body = readFileSync(join(process.cwd(), "public/data", name), "utf8");
  return { ok: true, status: 200, json: async () => JSON.parse(body) };
};

const require = createRequire(import.meta.url);
const React = require("react");
const { renderToString } = require("react-dom/server");
const mod = require(join(dir, "out.cjs"));
console.log("export keys:", Object.keys(mod));
const App = mod.default ?? mod;

// The component loads data in an effect, so drive two passes: first render is the
// loading state, the second (after the promise resolves) is the real dashboard.
const first = renderToString(React.createElement(App));
console.log("pass1 bytes:", first.length);
await new Promise((r) => setTimeout(r, 50));
const second = renderToString(React.createElement(App));
console.log("pass2 bytes:", second.length);
for (const needle of ["AIDX", "Внимание", "Внедрение", "Инновации", "Прогноз", "События", "DeepSeek", "llms.txt"]) {
  console.log(`  ${needle}: ${second.includes(needle)}`);
}
