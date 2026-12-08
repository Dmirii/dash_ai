import { translate, type Lang } from "../i18n";
import type { MatrixPayload } from "../types";

/**
 * Correlation matrix on monthly log growth.
 * Diverging scale, cells above the |2/sqrt(n)| noise floor are outlined so the
 * reader's eye goes to what is actually (weakly) supported by the sample.
 */
export function CorrelationMatrix({ data, lang }: { data: MatrixPayload; lang: Lang }) {
  const ids = data.ids;
  if (ids.length < 2) {
    return <p className="text-xs text-muted">—</p>;
  }

  const short = (id: string) => {
    const label = data.labels[id];
    const text = (label?.[lang] as string) || label?.en || id;
    return text.length > 26 ? `${text.slice(0, 25)}…` : text;
  };

  const color = (value: number | null | undefined) => {
    if (typeof value !== "number") return "transparent";
    const intensity = Math.min(1, Math.abs(value));
    const rgb = value >= 0 ? "61, 220, 151" : "255, 93, 108";
    return `rgba(${rgb}, ${0.08 + intensity * 0.8})`;
  };

  return (
    <div className="overflow-x-auto">
      <table className="border-separate border-spacing-[2px] text-[10px]">
        <thead>
          <tr>
            <th />
            {ids.map((id) => (
              <th key={id} className="h-24 w-6 align-bottom">
                <span className="block origin-bottom-left translate-y-1 whitespace-nowrap pb-1 text-left text-[9px] font-normal text-muted" style={{ writingMode: "vertical-rl", rotate: "180deg", height: 92 }}>
                  {short(id)}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ids.map((row) => (
            <tr key={row}>
              <th className="max-w-[150px] truncate pr-2 text-right text-[9px] font-normal text-muted" title={short(row)}>
                {short(row)}
              </th>
              {ids.map((col) => {
                const value = data.matrix[row]?.[col];
                return (
                  <td
                    key={col}
                    className="h-6 w-6 rounded-[3px] text-center align-middle"
                    style={{ background: color(value), color: Math.abs(value ?? 0) > 0.55 ? "#05080d" : "#7d8da6" }}
                    title={`${short(row)} × ${short(col)}: ${value === null ? "n/a" : value.toFixed(2)}`}
                  >
                    {typeof value === "number" ? value.toFixed(1).replace("0.", ".") : ""}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-[10px] leading-relaxed text-muted/80">{translate(lang, "matrix.note")}</p>
    </div>
  );
}
