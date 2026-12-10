import { useEffect, useRef, useState } from "react";
import type { CitationPayload } from "../types";
import type { Lang } from "../i18n";

type Translate = (key: string) => string;

interface Props {
  t: Translate;
  lang: Lang;
  base: string;
  citation: CitationPayload | null;
}

/**
 * Four ways in, one page.
 *
 * The dashboard grew by adding research sections, and a reader who wanted one
 * number now scrolls past three charts to reach it. This block is the entry
 * layer: it names what a visitor might actually want and jumps them there.
 *
 * Deliberately not tabs or modes. A tab hides the rest of the page from search
 * engines and from anyone who lands mid-document; anchors keep every section in
 * the HTML and cost one scroll.
 */
export function Entrances({ t, lang, base, citation }: Props) {
  const entries = [
    { id: "cite", label: t("enter.quote"), hint: t("enter.quote.hint") },
    { id: "data", label: t("enter.data"), hint: t("enter.data.hint") },
    { id: "widget", label: t("enter.widget"), hint: t("enter.widget.hint") },
    { id: "method", label: t("enter.method"), hint: t("enter.method.hint") },
  ];

  const jump = (id: string) => {
    const target = document.getElementById(id);
    if (!target) return;
    target.scrollIntoView({ behavior: "smooth", block: "start" });
    // Move focus without the yellow flash: keyboard users land where they aimed.
    target.setAttribute("tabindex", "-1");
    target.focus({ preventScroll: true });
  };

  return (
    <section id="enter" className="mx-auto mt-6 max-w-7xl px-4 sm:px-6 lg:px-8">
      <p className="mb-2 text-xs uppercase tracking-[0.18em] text-muted">{t("enter.title")}</p>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {entries.map((entry) => (
          <button
            key={entry.id}
            type="button"
            onClick={() => jump(entry.id)}
            className="card group px-4 py-3 text-left transition-colors hover:border-fg/30"
          >
            <span className="block text-sm font-medium text-fg group-hover:text-fg">{entry.label}</span>
            <span className="mt-0.5 block text-[11px] leading-relaxed text-muted">{entry.hint}</span>
          </button>
        ))}
      </div>
      {citation && <Citation t={t} lang={lang} base={base} citation={citation} />}
    </section>
  );
}

function Citation({ t, lang, base, citation }: { t: Translate; lang: Lang; base: string; citation: CitationPayload }) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  const timer = useRef<number | null>(null);
  const text = citation.text[lang] ?? citation.text.en;

  useEffect(() => () => { if (timer.current) window.clearTimeout(timer.current); }, []);

  const copy = async () => {
    const ok = await writeClipboard(text);
    setState(ok ? "copied" : "failed");
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setState("idle"), 2500);
  };

  return (
    <div id="cite" className="card mt-4 p-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg font-medium text-fg">{t("cite.title")}</h2>
        <span className="text-[11px] text-muted">{t("cite.license")}</span>
      </div>
      <p className="mt-1 text-xs text-muted">{t("cite.hint")}</p>
      <blockquote className="mt-3 border-l-2 border-line pl-3 text-[13px] leading-relaxed text-fg/90">
        {text}
      </blockquote>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={copy}
          className="rounded border border-line px-3 py-1.5 text-[12px] text-fg transition-colors hover:border-fg/40"
          aria-live="polite"
        >
          {state === "copied" ? t("cite.copied") : state === "failed" ? t("cite.failed") : t("cite.copy")}
        </button>
        <a
          href={`${base}data/aidx.csv`}
          className="rounded border border-line px-3 py-1.5 text-[12px] text-muted transition-colors hover:border-fg/40 hover:text-fg"
        >
          {t("cite.csv")}
        </a>
        {/* The machine-readable twin of the quote: a reader who wants to verify
            the sentence should not have to hunt through the footer. */}
        <a
          href={`${base}data/cite.json`}
          className="text-[11px] text-muted underline decoration-line hover:text-fg"
        >
          cite.json
        </a>
      </div>
    </div>
  );
}

/**
 * Clipboard with a fallback: `navigator.clipboard` needs a secure context, and
 * the index is also served over plain http on some mirrors.
 */
async function writeClipboard(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    /* fall through to the textarea trick */
  }
  try {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(area);
    return ok;
  } catch {
    return false;
  }
}
