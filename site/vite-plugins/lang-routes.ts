import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Plugin } from "vite";

/**
 * GitHub Pages has no server, so /ru/, /en/, /zh/ must exist as real files.
 * We emit one HTML entry per language (with the right `lang`, title and
 * canonical) plus a 404.html fallback that boots the SPA on deep links.
 */
const LANGS = [
  { code: "ru", htmlLang: "ru", title: "AIDX — индекс развития и внедрения ИИ" },
  { code: "en", htmlLang: "en", title: "AIDX — AI development & adoption index" },
  { code: "zh", htmlLang: "zh-Hans", title: "AIDX — 人工智能发展与普及指数" },
];

const CANONICAL = "https://aidx.space/";

/**
 * Vite writes asset URLs relative to the entry's own directory, so index.html at
 * the root gets `/base/assets/...` while ru/index.html gets `/base/ru/assets/...`
 * — which does not exist and turns every language route into a blank page.
 * Point every emitted page at the same hashed bundle.
 */
function rewriteAssetUrls(html: string, base: string): string {
  return html
    .replace(/(src|href)="\/?ru\/assets\//g, `$1="${base}assets/`)
    .replace(/(src|href)="\/?embed\/assets\//g, `$1="${base}assets/`);
}

export function langRoutes(): Plugin {
  let base = "/";
  let outDir = "dist";

  return {
    name: "aidx-lang-routes",
    apply: "build",
    configResolved(config) {
      base = config.base;
      outDir = config.build.outDir;
    },
    closeBundle() {
      const source = readFileSync(join(outDir, "index.html"), "utf8");
      for (const lang of LANGS) {
        const dir = join(outDir, lang.code);
        mkdirSync(dir, { recursive: true });
        let html = source
          .replace(/<html lang="[^"]*"/, `<html lang="${lang.htmlLang}"`)
          .replace(/<title>.*?<\/title>/, `<title>${lang.title}</title>`)
          .replace("</head>", `<link rel="canonical" href="${CANONICAL}${lang.code}/" />\n</head>`);
        // The build base follows the deployment path (/dash_ai/ on the GitHub
        // Pages mirror, / on the domain), while the canonical link is always the
        // domain: two addresses must never compete in an index.
        html = rewriteAssetUrls(html, base);
        writeFileSync(join(dir, "index.html"), html);
      }
      // The embed page is not a language route: it is one iframe that is told its
      // language by the query string, and the document language is set at runtime.
      copyFileSync(join(outDir, "index.html"), join(outDir, "404.html"));
    },
  };
}
