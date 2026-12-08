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
          .replace("</head>", `<link rel="canonical" href="${base}${lang.code}/" />\n</head>`);
        writeFileSync(join(dir, "index.html"), html);
      }
      // The embed page is not a language route: it is one iframe that is told its
      // language by the query string, and the document language is set at runtime.
      copyFileSync(join(outDir, "index.html"), join(outDir, "404.html"));
    },
  };
}
