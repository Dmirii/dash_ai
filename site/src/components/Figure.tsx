import { useId, useRef, useState } from "react";

/**
 * A chart cannot travel without its credit.
 *
 * data.europa.eu's guide to data in publications asks every visualisation for
 * a standard frame: figure number, title, source, author, licence, plus a
 * footnote for caveats. Its neighbour rules are one purpose per chart and a
 * download. OWID puts the download at the chart's bottom right and offers PNG
 * for most uses and SVG for design.
 *
 * So this wraps a chart in <figure>/<figcaption>: the credit is part of the
 * picture, not a paragraph three screens below. The PNG export paints the
 * caption into the raster, because a downloaded chart without a source is a
 * rumour, and it paints the background first — an SVG exported on transparency
 * is unreadable in a printed document.
 */

type Translate = (key: string) => string;

type Props = {
  t: Translate;
  /** Figure number, so prose can point at it. */
  n: number;
  title: string;
  subtitle?: string;
  /** Caveat, rendered in the footnote slot. */
  note?: string;
  /** What the figure is built from, e.g. "Google Trends · GitHub · 12 sources". */
  sources: string;
  /** File-name stem for the export: aidx-index-1.png. */
  id: string;
  /** Turn off for figures with no single <svg> to rasterise. */
  download?: boolean;
  className?: string;
  children: React.ReactNode;
};

const LICENCE = "CC BY 4.0";

export function Figure({ t, n, title, subtitle, note, sources, id, download = true, className = "", children }: Props) {
  const captionId = useId();
  const body = useRef<HTMLDivElement>(null);
  const [state, setState] = useState<"idle" | "working" | "failed">("idle");

  async function saveAsPng() {
    const svg = body.current?.querySelector("svg");
    if (!svg) {
      setState("failed");
      return;
    }
    setState("working");
    try {
      const clone = svg.cloneNode(true) as SVGSVGElement;
      clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
      const viewBox = (svg.getAttribute("viewBox") ?? "0 0 1000 500").split(/\s+/).map(Number);
      const [, , vw, vh] = viewBox;
      const scale = 2;
      const pad = 28;
      const lineHeight = 26;
      const caption = [title, subtitle, note, `${t("fig.source")}: ${sources}`, `AIDX · aidx.space · ${LICENCE}`].filter(
        Boolean,
      ) as string[];
      const width = vw * scale;
      const height = vh * scale + caption.length * lineHeight + pad;

      clone.setAttribute("width", String(vw * scale));
      clone.setAttribute("height", String(vh * scale));
      const source = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(
        new XMLSerializer().serializeToString(clone),
      )}`;

      const image = new Image();
      await new Promise<void>((resolve, reject) => {
        image.onload = () => resolve();
        image.onerror = () => reject(new Error("svg did not load"));
        image.src = source;
      });

      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("no 2d context");
      ctx.fillStyle = "#05080d";
      ctx.fillRect(0, 0, width, height);
      ctx.drawImage(image, 0, 0);

      // Drawn as canvas text rather than <foreignObject>: foreignObject does not
      // survive every rasteriser, and half of these end up in a slide deck.
      const top = vh * scale + pad;
      ctx.font = "600 22px Inter, system-ui, sans-serif";
      ctx.fillStyle = "#e7edf6";
      ctx.fillText(caption[0], pad, top + 8);
      ctx.font = "17px Inter, system-ui, sans-serif";
      ctx.fillStyle = "#8b98ab";
      caption.slice(1).forEach((line, i) => ctx.fillText(line, pad, top + (i + 1) * lineHeight + 8));

      const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
      if (!blob) throw new Error("no blob");
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `aidx-${id}-${n}.png`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setState("idle");
    } catch {
      setState("failed");
    }
  }

  return (
    <figure className={className} aria-labelledby={captionId}>
      <figcaption id={captionId}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-medium text-fg">
              <span className="mr-2 text-[11px] font-normal uppercase tracking-wider text-muted tabular-nums">
                Fig. {n}
              </span>
              {title}
            </h2>
            {subtitle && <p className="mt-1 text-xs text-muted">{subtitle}</p>}
          </div>
          {download && (
            <button
              type="button"
              onClick={saveAsPng}
              disabled={state === "working"}
              className="rounded-full border border-line px-3 py-1 text-[11px] text-muted transition-colors hover:border-fg/40 hover:text-fg disabled:opacity-50"
            >
              {state === "failed" ? t("fig.download.failed") : t("fig.download")}
            </button>
          )}
        </div>
      </figcaption>
      <div ref={body} className="mt-4">
        {children}
      </div>
      <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 text-[11px] text-muted">
        {note && <p>{note}</p>}
        <p>
          {t("fig.source")}: {sources} · {t("fig.author")}: AIDX · {LICENCE}
        </p>
      </div>
    </figure>
  );
}
