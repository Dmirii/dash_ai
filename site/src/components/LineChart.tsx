import { useId, useMemo, useState, type ReactNode } from "react";
import { formatMonth } from "../lib";

export interface Series {
  key: string;
  label: string;
  color: string;
  points: [string, number][];
  dashed?: boolean;
  area?: boolean;
  width?: number;
  axis?: "left" | "right";
}

interface Props {
  series: Series[];
  lang: string;
  height?: number;
  min?: number;
  max?: number;
  markers?: { month: string; label?: string }[];
  bands?: { from: string; to: string; color: string; label?: string }[];
  formatTooltip?: (values: Record<string, number>, month: string) => ReactNode;
  yFormat?: (value: number) => string;
  ticks?: number;
  /** Show only the last N months: a seven-year index is unreadable at page width. */
  window?: number;
}

const PAD = { top: 16, right: 16, bottom: 26, left: 44 };
const W = 960;

export function LineChart({
  series,
  lang,
  height = 300,
  min,
  max,
  markers = [],
  bands = [],
  formatTooltip,
  yFormat,
  ticks = 5,
  window,
}: Props) {
  const uid = useId().replace(/:/g, "");
  const [hover, setHover] = useState<number | null>(null);

  // A rolling window keeps the month labels apart without hiding the shape of
  // the series; `window` is counted in months, not in points.
  const visible = useMemo(() => {
    if (!window) return series;
    const all = [...new Set(series.flatMap((s) => s.points.map(([d]) => d.slice(0, 7))))].sort();
    const from = all[Math.max(0, all.length - window)];
    return series.map((s) => ({ ...s, points: s.points.filter(([d]) => d.slice(0, 7) >= from) }));
  }, [series, window]);

  const months = useMemo(() => {
    const set = new Set<string>();
    visible.forEach((s) => s.points.forEach(([d]) => set.add(d.slice(0, 7))));
    return [...set].sort();
  }, [visible]);

  const lookup = useMemo(
    () =>
      visible.map((s) => {
        const map = new Map<string, number>();
        s.points.forEach(([d, v]) => map.set(d.slice(0, 7), v));
        return map;
      }),
    [visible],
  );

  const allValues = visible.flatMap((s) => s.points.map(([, v]) => v));
  const rawMin = min ?? Math.min(...allValues);
  const rawMax = max ?? Math.max(...allValues);
  // An explicit 0–100 scale must stay 0–100: padding it printed "108" on the
  // axis of an index that cannot exceed 100.
  const pad = min !== undefined && max !== undefined ? 0 : (rawMax - rawMin) * 0.08 || 1;
  const yMin = rawMin - pad;
  const yMax = rawMax + pad;

  const usableW = W - PAD.left - PAD.right;
  const usableH = height - PAD.top - PAD.bottom;
  const x = (i: number) => PAD.left + (months.length <= 1 ? usableW / 2 : (i / (months.length - 1)) * usableW);
  const y = (v: number) => PAD.top + usableH - ((v - yMin) / (yMax - yMin)) * usableH;

  const linePath = (pts: [string, number][]) => {
    let d = "";
    let open = false;
    for (const [month, value] of pts) {
      const i = months.indexOf(month.slice(0, 7));
      if (i < 0) continue;
      d += `${open ? "L" : "M"}${x(i).toFixed(1)},${y(value).toFixed(1)}`;
      open = true;
    }
    return d;
  };

  const areaPath = (pts: [string, number][]) => {
    const path = linePath(pts);
    if (!path) return "";
    const first = months.indexOf(pts[0][0].slice(0, 7));
    const last = months.indexOf(pts[pts.length - 1][0].slice(0, 7));
    return `${path}L${x(last).toFixed(1)},${(PAD.top + usableH).toFixed(1)}L${x(first).toFixed(1)},${(
      PAD.top + usableH
    ).toFixed(1)}Z`;
  };

  const yTicks = Array.from({ length: ticks }, (_, i) => yMin + ((yMax - yMin) * i) / (ticks - 1));
  const tickFormat = yFormat ?? ((v: number) => (Math.abs(v) >= 1000 ? `${Math.round(v / 1000)}k` : v.toFixed(0)));
  // Four labels over 900px is the most a month name fits without colliding;
  // short spans get fewer so nothing is printed on top of anything else.
  const xTickCount = months.length >= 24 ? 4 : months.length >= 8 ? 3 : 2;
  const xTickIdx =
    months.length > 1
      ? [...new Set(Array.from({ length: xTickCount }, (_, i) => Math.round(((months.length - 1) * i) / (xTickCount - 1))))]
      : [0];

  const hoveredValues =
    hover !== null
      ? Object.fromEntries(
          visible
            .map((s, i) => [s.key, lookup[i].get(months[hover])] as const)
            .filter((entry): entry is [string, number] => typeof entry[1] === "number"),
        )
      : {};

  const tooltipWidth = 190;
  const tooltipX = hover !== null ? Math.min(Math.max(x(hover) - tooltipWidth / 2, PAD.left), W - tooltipWidth - 8) : 0;

  return (
    <div className="relative w-full">
      {/* Crawlers and screen readers get the numbers; the visual reader gets the
          chart. It is the same data, so it cannot disagree with the picture. */}
      <table className="sr-only">
        <caption>{series.map((s) => s.label).join(" · ")}</caption>
        <thead>
          <tr>
            <th scope="col">{lang === "zh" ? "月份" : lang === "en" ? "month" : "месяц"}</th>
            {visible.map((s) => (
              <th key={`th-${s.key}`} scope="col">
                {s.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {months.map((month) => (
            <tr key={`row-${month}`}>
              <th scope="row">{formatMonth(`${month}-01`, lang)}</th>
              {visible.map((s, i) => {
                const value = lookup[i].get(month);
                return (
                  <td key={`cell-${s.key}-${month}`}>
                    {typeof value === "number" ? (Math.abs(value) >= 1000 ? Math.round(value) : value.toFixed(1)) : ""}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <svg
        viewBox={`0 0 ${W} ${height}`}
        className="w-full"
        style={{ height }}
        role="img"
        onMouseLeave={() => setHover(null)}
        onMouseMove={(event) => {
          const rect = event.currentTarget.getBoundingClientRect();
          const ratio = (event.clientX - rect.left) / rect.width;
          const px = ratio * W;
          const idx = Math.round(((px - PAD.left) / usableW) * (months.length - 1));
          setHover(Math.max(0, Math.min(months.length - 1, idx)));
        }}
      >
        <defs>
          {visible.map((s) => (
            <linearGradient key={s.key} id={`grad-${uid}-${s.key}`} x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor={s.color} stopOpacity="0.28" />
              <stop offset="100%" stopColor={s.color} stopOpacity="0" />
            </linearGradient>
          ))}
        </defs>

        {bands.map((band, i) => {
          const start = months.indexOf(band.from.slice(0, 7));
          const end = months.indexOf(band.to.slice(0, 7));
          if (start < 0 || end < 0) return null;
          return (
            <rect
              key={`band-${i}`}
              x={x(start)}
              y={PAD.top}
              width={Math.max(1, x(end) - x(start))}
              height={usableH}
              fill={band.color}
              opacity="0.12"
            />
          );
        })}

        <g className="grid-lines">
          {yTicks.map((v, i) => (
            <g key={`yt-${i}`}>
              <line x1={PAD.left} x2={W - PAD.right} y1={y(v)} y2={y(v)} />
              {/* the lowest tick would collide with the month labels below */}
              {y(v) < PAD.top + usableH - 10 && (
                <text x={PAD.left - 8} y={y(v) + 4} textAnchor="end" fill="#7d8da6" fontSize="10">
                  {tickFormat(v)}
                </text>
              )}
            </g>
          ))}
        </g>

        {xTickIdx.map((i) => (
          <text key={`xt-${i}`} x={x(i)} y={height - 8} textAnchor="middle" fill="#7d8da6" fontSize="10">
            {formatMonth(months[i], lang)}
          </text>
        ))}

        {visible.map((s) =>
          s.area ? <path key={`area-${s.key}`} d={areaPath(s.points)} fill={`url(#grad-${uid}-${s.key})`} /> : null,
        )}

        {visible.map((s) => (
          <path
            key={`line-${s.key}`}
            d={linePath(s.points)}
            fill="none"
            stroke={s.color}
            strokeWidth={s.width ?? 2}
            strokeDasharray={s.dashed ? "5 4" : undefined}
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        ))}

        {markers.map((marker, i) => {
          const idx = months.indexOf(marker.month.slice(0, 7));
          if (idx < 0) return null;
          return (
            <g key={`marker-${i}`}>
              <line x1={x(idx)} x2={x(idx)} y1={PAD.top} y2={PAD.top + usableH} stroke="#ff5d6c" strokeOpacity="0.35" strokeDasharray="3 4" />
              <circle cx={x(idx)} cy={PAD.top + 6} r="3" fill="#ff5d6c" />
            </g>
          );
        })}

        {hover !== null && (
          <g pointerEvents="none">
            <line x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={PAD.top + usableH} stroke="#e7edf6" strokeOpacity="0.35" />
            {visible.map((s, i) => {
              const value = lookup[i].get(months[hover]);
              if (typeof value !== "number") return null;
              return <circle key={`hp-${s.key}`} cx={x(hover)} cy={y(value)} r="3.5" fill={s.color} stroke="#05080d" strokeWidth="1.5" />;
            })}
          </g>
        )}
      </svg>

      {hover !== null && (
        <div
          className="pointer-events-none absolute top-2 rounded-lg border border-line bg-surface/95 px-3 py-2 text-xs shadow-xl backdrop-blur"
          style={{ left: `${(tooltipX / W) * 100}%`, width: `${(tooltipWidth / W) * 100}%`, minWidth: 150 }}
        >
          <div className="mb-1 font-medium text-fg">{formatMonth(months[hover], lang)}</div>
          {visible.map((s) => {
            const value = lookup[visible.indexOf(s)].get(months[hover]);
            if (typeof value !== "number") return null;
            return (
              <div key={`tt-${s.key}`} className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-1.5 text-muted">
                  <span className="inline-block h-2 w-2 rounded-full" style={{ background: s.color }} />
                  {s.label}
                </span>
                <span className="numeric text-fg">{value.toFixed(1)}</span>
              </div>
            );
          })}
          {formatTooltip && <div className="mt-1 border-t border-line pt-1 text-muted">{formatTooltip(hoveredValues, months[hover])}</div>}
        </div>
      )}
    </div>
  );
}

export function Sparkline({ points, color = "#6aa9ff", height = 36 }: { points: [string, number][]; color?: string; height?: number }) {
  const values = points.map(([, v]) => v);
  if (values.length < 2) return <div style={{ height }} />;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const w = 120;
  const d = points
    .map(([, v], i) => `${i ? "L" : "M"}${((i / (points.length - 1)) * w).toFixed(1)},${(height - 3 - ((v - min) / span) * (height - 6)).toFixed(1)}`)
    .join("");
  return (
    <svg viewBox={`0 0 ${w} ${height}`} className="w-full" style={{ height }} aria-hidden>
      <path d={d} fill="none" stroke={color} strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}
