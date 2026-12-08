interface Bar {
  label: string;
  value: number;
  color: string;
  suffix?: string;
  note?: string;
}

interface Props {
  bars: Bar[];
  max?: number;
  min?: number;
  height?: number;
  /** Draw a zero line in the middle (for signed values). */
  signed?: boolean;
}

/** Horizontal bar list with an inline label/value, used for contributions. */
export function BarList({ bars, max, min = 0, signed = false }: Props) {
  const values = bars.map((b) => b.value);
  const hi = max ?? Math.max(...values, ...(signed ? [min] : []));
  const lo = signed ? Math.min(...values, min) : 0;
  const span = hi - lo || 1;
  return (
    <div className="flex flex-col gap-2.5">
      {bars.map((bar) => {
        const width = Math.max(1, ((bar.value - lo) / span) * 100);
        const negative = bar.value < 0;
        return (
          <div key={bar.label} className="group">
            <div className="flex items-baseline justify-between gap-3 text-xs">
              <span className="text-fg/90">{bar.label}</span>
              <span className="numeric text-muted">
                {bar.value.toFixed(1)}
                {bar.suffix ? <span className="ml-1 text-[10px] opacity-70">{bar.suffix}</span> : null}
              </span>
            </div>
            <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-white/6">
              <div
                className="h-full rounded-full transition-all"
                style={{
                  width: `${width}%`,
                  background: negative ? "var(--color-risk)" : bar.color,
                  opacity: 0.9,
                }}
                title={bar.note}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

interface WaterfallItem {
  label: string;
  value: number;
  color: string;
}

/**
 * Additive decomposition: the pillars stack into the total.
 * Deliberately a stacked bar, because the index is defined as a weighted sum.
 */
export function Waterfall({
  items,
  total,
  totalLabel,
  roundingNote,
}: {
  items: WaterfallItem[];
  total: number;
  totalLabel: string;
  roundingNote?: string;
}) {
  const sum = items.reduce((acc, item) => acc + item.value, 0);
  return (
    <div>
      <div className="flex h-9 w-full overflow-hidden rounded-lg border border-line">
        {items.map((item) => (
          <div
            key={item.label}
            className="group relative h-full"
            style={{ width: `${Math.max(0.5, (item.value / (total || 1)) * 100)}%`, background: item.color }}
            title={`${item.label}: +${item.value.toFixed(2)}`}
          >
            <span className="absolute inset-0 flex items-center justify-center text-[10px] font-medium text-ink/85 opacity-0 transition-opacity group-hover:opacity-100">
              +{item.value.toFixed(1)}
            </span>
          </div>
        ))}
        <div className="h-full flex-1 bg-white/4" />
      </div>
      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1.5 text-xs">
        {items.map((item) => (
          <span key={item.label} className="flex items-center gap-1.5 text-muted">
            <span className="h-2 w-2 rounded-sm" style={{ background: item.color }} />
            {item.label}
            <span className="numeric text-fg/80">+{item.value.toFixed(1)}</span>
          </span>
        ))}
      </div>
      <div className="mt-3 flex items-baseline justify-between border-t border-line pt-2 text-sm">
        <span className="text-muted">{totalLabel}</span>
        <span className="numeric text-lg text-fg">{total.toFixed(1)}</span>
      </div>
      {Math.abs(sum - total) > 0.5 && (
        <p className="mt-1 text-[11px] text-risk/80">
          Σ {sum.toFixed(1)} ≠ {total.toFixed(1)}
          {roundingNote ? ` — ${roundingNote}` : ""}
        </p>
      )}
    </div>
  );
}

interface HeatCell {
  label: string;
  value: number | null;
}

/** Correlation matrix row strip: −1..1 mapped to a diverging scale. */
export function HeatStrip({ cells, maxLag }: { cells: HeatCell[]; maxLag: number }) {
  const color = (value: number | null) => {
    if (value === null) return "rgba(255,255,255,0.05)";
    const intensity = Math.min(1, Math.abs(value));
    const base = value >= 0 ? "61, 220, 151" : "255, 93, 108";
    return `rgba(${base}, ${0.12 + intensity * 0.75})`;
  };
  return (
    <div>
      <div className="flex items-center gap-1">
        {cells.map((cell) => (
          <div
            key={cell.label}
            className="group relative h-7 flex-1 rounded-sm"
            style={{ background: color(cell.value) }}
            title={`${cell.label}: ${cell.value === null ? "n/a" : cell.value.toFixed(2)}`}
          >
            {cell.value !== null && Math.abs(cell.value) > 0.55 && (
              <span className="absolute inset-0 flex items-center justify-center text-[10px] font-medium text-ink/90">
                {cell.value.toFixed(1)}
              </span>
            )}
          </div>
        ))}
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-muted">
        <span>−{maxLag}</span>
        <span>0</span>
        <span>+{maxLag}</span>
      </div>
    </div>
  );
}
