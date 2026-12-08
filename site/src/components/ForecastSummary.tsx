import type { Lang } from "../i18n";
import type { Forecast, IndexSummary } from "../types";

/**
 * Server-rendered forecast text.
 *
 * The chart above it is an SVG drawn by React, so a crawler that does not run
 * JavaScript sees nothing. These are the same numbers as a table: plain HTML,
 * readable in the page source, and stable enough to be quoted once a month.
 */
export function ForecastSummary({
  forecast,
  summary,
  lang,
  labels,
}: {
  forecast: Forecast;
  summary: IndexSummary;
  lang: Lang;
  labels: { title: string; month: string; value: string; range: string; honesty: string; beats: string; loses: string };
}) {
  if (!forecast.available || !forecast.points?.length) return null;
  const backtest = forecast.backtest;
  return (
    <div className="mt-4 rounded-xl border border-line/70 bg-white/2 p-3">
      <div className="text-[11px] font-medium uppercase tracking-wider text-muted">{labels.title}</div>
      <table className="mt-2 w-full text-[11px]">
        <caption className="sr-only">{labels.title}</caption>
        <thead className="text-[10px] uppercase tracking-wider text-muted/70">
          <tr>
            <th scope="col" className="py-1 text-left font-medium">{labels.month}</th>
            <th scope="col" className="py-1 text-right font-medium">{labels.value}</th>
            <th scope="col" className="py-1 text-right font-medium">{labels.range}</th>
          </tr>
        </thead>
        <tbody>
          {forecast.points.map((point) => (
            <tr key={point.date} className="border-t border-line/50">
              <th scope="row" className="py-1 text-left font-normal text-fg/85">
                {new Intl.DateTimeFormat(lang === "zh" ? "zh-CN" : lang, { month: "short", year: "numeric" }).format(
                  new Date(`${point.date.slice(0, 7)}-01T00:00:00Z`),
                )}
              </th>
              <td className="numeric py-1 text-right text-fg">{point.value.toFixed(1)}</td>
              <td className="numeric py-1 text-right text-muted">
                {point.low.toFixed(1)}–{point.high.toFixed(1)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-[10px] leading-relaxed text-muted/80">
        {labels.honesty}
        {backtest ? (
          <>
            {" "}
            MAE {backtest.mae_trend ?? "—"} / {backtest.mae_random_walk ?? "—"} —{" "}
            <span className={backtest.beats_random_walk ? "text-adoption" : "text-risk"}>
              {backtest.beats_random_walk ? labels.beats : labels.loses}
            </span>
          </>
        ) : null}
        <span className="sr-only">AIDX {summary.value.toFixed(1)}</span>
      </p>
    </div>
  );
}
