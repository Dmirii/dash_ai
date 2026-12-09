import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Plugin } from "vite";

/**
 * GitHub Pages has no server, so /ru/, /en/, /zh/ must exist as real files.
 * We emit one HTML entry per language plus a 404.html fallback that boots the
 * SPA on deep links.
 *
 * The head matters more than the body here: the body is an empty div that a
 * script fills, so the head is all a crawler, a social preview or a search
 * snippet ever sees. Copying the Russian head into /ru/ and /en/ (which is what
 * this plugin used to do) meant the English page described itself in Russian and
 * `og:url` pointed at the wrong address.
 */

const SITE = "https://aidx.space/";

type Page = {
  code: string;
  htmlLang: string;
  title: string;
  description: string;
  ogTitle: string;
  ogDescription: string;
  ogAlt: string;
  locale: string;
  noscript: string;
};

const PAGES: Page[] = [
  {
    code: "ru",
    htmlLang: "ru",
    title: "AIDX — индекс развития и внедрения ИИ",
    description:
      "Открытый месячный индекс того, насколько ИИ вошёл в жизнь: внимание, внедрение, инновации. Считается из открытых источников, данные — CC BY 4.0.",
    ogTitle: "AIDX — индекс развития и внедрения ИИ",
    ogDescription:
      "Открытый индекс ИИ из открытых источников: внимание, внедрение, корреляции с рынком, таймлайн событий.",
    ogAlt: "AIDX — открытый индекс внедрения ИИ",
    locale: "ru_RU",
    noscript: `<h1 style="color: #e7edf5">AIDX — открытый индекс развития и внедрения ИИ</h1>
        <p>
          Месячный индекс из трёх слоёв: внимание (новости и просмотры статей об ИИ),
          внедрение (скачивания ИИ-библиотек) и инновации. Считается из открытых
          источников, код и данные — в репозитории, число можно пересчитать.
        </p>
        <p>
          Текстовая версия без JavaScript:
          <a href="${SITE}ru/index.txt" style="color: #6aa9ff">по-русски</a> ·
          <a href="${SITE}en/index.txt" style="color: #6aa9ff">in English</a> ·
          <a href="${SITE}zh/index.txt" style="color: #6aa9ff">中文</a>.
        </p>
        <p>
          Данные: <a href="${SITE}data/index.json" style="color: #6aa9ff">/data/index.json</a>,
          <a href="${SITE}methodology.md" style="color: #6aa9ff">методика</a>,
          <a href="${SITE}llms.txt" style="color: #6aa9ff">llms.txt</a>.
        </p>
        <p>Автор — Дмитрий Антонов, <a href="mailto:dimaa@dimaa.ru" style="color: #6aa9ff">dimaa@dimaa.ru</a>.</p>`,
  },
  {
    code: "en",
    htmlLang: "en",
    title: "AIDX — AI development & adoption index",
    description:
      "An open monthly index of how deeply AI has entered real life: attention, adoption, innovation. Computed from open sources, data under CC BY 4.0.",
    ogTitle: "AIDX — AI development & adoption index",
    ogDescription:
      "An open AI index from open sources: attention, adoption, correlation with markets, an event timeline.",
    ogAlt: "AIDX — an open AI adoption index",
    locale: "en_US",
    noscript: `<h1 style="color: #e7edf5">AIDX — an open index of AI development and adoption</h1>
        <p>
          A monthly index from three layers: attention (news mentions and views of AI
          articles), adoption (downloads of AI libraries) and innovation. Computed from
          open sources; the code and the data are in the repository, and anyone can
          recompute the number.
        </p>
        <p>
          Text version without JavaScript:
          <a href="${SITE}ru/index.txt" style="color: #6aa9ff">по-русски</a> ·
          <a href="${SITE}en/index.txt" style="color: #6aa9ff">in English</a> ·
          <a href="${SITE}zh/index.txt" style="color: #6aa9ff">中文</a>.
        </p>
        <p>
          Data: <a href="${SITE}data/index.json" style="color: #6aa9ff">/data/index.json</a>,
          <a href="${SITE}methodology.md" style="color: #6aa9ff">methodology</a>,
          <a href="${SITE}llms.txt" style="color: #6aa9ff">llms.txt</a>.
        </p>
        <p>Author — Дмитрий Антонов, <a href="mailto:dimaa@dimaa.ru" style="color: #6aa9ff">dimaa@dimaa.ru</a>.</p>`,
  },
  {
    code: "zh",
    htmlLang: "zh-Hans",
    title: "AIDX — 人工智能发展与普及指数",
    description:
      "衡量人工智能融入生活程度的开放月度指数：关注度、普及度、创新。由公开数据源计算，数据采用 CC BY 4.0 许可。",
    ogTitle: "AIDX — 人工智能发展与普及指数",
    ogDescription: "来自公开数据源的开放人工智能指数：关注度、普及度、与市场的相关性、事件时间线。",
    ogAlt: "AIDX — 开放式人工智能普及指数",
    locale: "zh_CN",
    noscript: `<h1 style="color: #e7edf5">AIDX — 人工智能发展与普及开放指数</h1>
        <p>
          由三层构成的月度指数：关注度（新闻提及与相关条目浏览量）、普及度（人工智能库的下载量）
          与创新。全部由公开数据源计算，代码与数据在仓库中，任何人都可以自行重算。
        </p>
        <p>
          无 JavaScript 的文本版本：
          <a href="${SITE}ru/index.txt" style="color: #6aa9ff">по-русски</a> ·
          <a href="${SITE}en/index.txt" style="color: #6aa9ff">in English</a> ·
          <a href="${SITE}zh/index.txt" style="color: #6aa9ff">中文</a>。
        </p>
        <p>
          数据：<a href="${SITE}data/index.json" style="color: #6aa9ff">/data/index.json</a>、
          <a href="${SITE}methodology.md" style="color: #6aa9ff">方法论</a>、
          <a href="${SITE}llms.txt" style="color: #6aa9ff">llms.txt</a>。
        </p>
        <p>作者 — Дмитрий Антонов，<a href="mailto:dimaa@dimaa.ru" style="color: #6aa9ff">dimaa@dimaa.ru</a>。</p>`,
  },
];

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

/** Replace the content of a `<meta>` tag identified by one of its attributes. */
function setMeta(html: string, attr: "name" | "property", key: string, value: string): string {
  const re = new RegExp(`(<meta[^>]*${attr}="${key}"[^>]*content=")[^"]*(")`, "s");
  if (!re.test(html)) throw new Error(`meta ${attr}="${key}" not found in index.html`);
  return html.replace(re, `$1${value}$2`);
}

/** The hreflang block: absolute, self-referential, with an x-default. */
function hreflangBlock(code: string): string {
  return PAGES.map(
    (page) =>
      `<link rel="alternate" hreflang="${page.code}" href="${SITE}${page.code}/" />` +
      (page.code === code ? "\n    " : ""),
  )
    .concat(`<link rel="alternate" hreflang="x-default" href="${SITE}" />`)
    .join("\n    ");
}

function localiseHead(html: string, page: Page): string {
  let out = html
    .replace(/<html lang="[^"]*"/, `<html lang="${page.htmlLang}"`)
    .replace(/<title>[\s\S]*?<\/title>/, `<title>${page.title}</title>`)
    .replace(/<noscript>[\s\S]*?<\/noscript>/, `<noscript>\n      <div style="max-width: 44rem; margin: 3rem auto; padding: 0 1.25rem; font: 16px/1.6 system-ui, sans-serif; color: #c3cfdd">\n        ${page.noscript}\n      </div>\n    </noscript>`);

  out = setMeta(out, "name", "description", page.description);
  out = setMeta(out, "property", "og:title", page.ogTitle);
  out = setMeta(out, "property", "og:description", page.ogDescription);
  out = setMeta(out, "property", "og:image:alt", page.ogAlt);
  out = setMeta(out, "name", "twitter:title", page.ogTitle);
  out = setMeta(out, "name", "twitter:description", page.ogDescription);
  out = setMeta(out, "property", "og:url", `${SITE}${page.code}/`);

  // og:locale / alternates: the primary one is this page, the rest are the others.
  out = out.replace(
    /(<meta property="og:locale" content=")[^"]*(")/,
    `$1${page.locale}$2`,
  );
  const alternates = PAGES.filter((other) => other.code !== page.code)
    .map((other) => `<meta property="og:locale:alternate" content="${other.locale}" />`)
    .join("\n    ");
  out = out.replace(/(<meta property="og:locale"[^>]*\/>)\n(\s*<meta property="og:locale:alternate"[^>]*\/>\n?)+/, `$1\n    ${alternates}`);

  // hreflang: relative hrefs resolved to /ru/ru/ on every language route.
  out = out.replace(/(\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*" \/>)+/, `\n    ${hreflangBlock(page.code)}`);
  out = out.replace(
    /<link rel="alternate" type="text\/markdown" href="[^"]*" \/>/,
    `<link rel="alternate" type="text/markdown" href="${SITE}${page.code}/index.md" />\n    ` +
      `<link rel="alternate" type="text/plain" href="${SITE}${page.code}/index.txt" />`,
  );

  // self-referential canonical
  if (/rel="canonical"/.test(out)) {
    out = out.replace(/<link rel="canonical" href="[^"]*" \/>/, `<link rel="canonical" href="${SITE}${page.code}/" />`);
  } else {
    out = out.replace("</head>", `  <link rel="canonical" href="${SITE}${page.code}/" />\n  </head>`);
  }
  return out;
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
      for (const page of PAGES) {
        const dir = join(outDir, page.code);
        mkdirSync(dir, { recursive: true });
        // The build base follows the deployment path (/dash_ai/ on the GitHub
        // Pages mirror, / on the domain), while the canonical link is always the
        // domain: two addresses must never compete in an index.
        writeFileSync(join(dir, "index.html"), rewriteAssetUrls(localiseHead(source, page), base));
      }
      // 404 boots the SPA on deep links, but it is not a page to index: without
      // noindex, a crawler that finds it may treat the whole site as a soft 404.
      const notFound = rewriteAssetUrls(source, base)
        .replace(/<meta name="robots" content="[^"]*"/, '<meta name="robots" content="noindex, follow" />')
        .replace(/\s*<link rel="canonical" href="[^"]*" \/>/, "");
      writeFileSync(join(outDir, "404.html"), notFound);
    },
  };
}
