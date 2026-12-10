import type { AdoptionPayload, AdoptionSphere } from "../types";

/**
 * How much of life AI has actually entered, and when it gets to everywhere.
 *
 * This is the question the index exists for, and the monthly composite cannot
 * answer it: 89/100 says how unusual the month is for the index, not how much
 * of a doctor's day a model has taken over.
 *
 * Three decisions are visible in this file.
 *
 * 1. Each sphere shows its own measured point and its own source. They are not
 *    averaged into one figure, because Eurostat's 20% of EU enterprises and
 *    McKinsey's 88% of large organisations are both true and measure different
 *    populations — merging them would produce a number that describes neither.
 *
 * 2. A sphere with no date says why it has no date. "The definition changed" and
 *    "two points are not enough" are shown in the same place where a date would
 *    have gone, because a missing forecast is information, and hiding it would
 *    make the panel look complete when it is not.
 *
 * 3. The interval is drawn on the chart, not mentioned in a footnote. A point
 *    estimate of 2039 without 2034–2050 beside it invites quoting 2039.
 */

type Translate = (key: string) => string;

const SPHERE_COLOR: Record<string, string> = {
  business: "#6aa9ff",
  business_large: "#8b98ab",
  education: "#3ddc97",
  software: "#c084fc",
  health: "#ff8a3d",
};

interface Props {
  t: Translate;
  lang: string;
  data: AdoptionPayload | null;
}

function yearLabel(value: number): string {
  // 2026.4 must not print as "2026": that reads as already reached.
  return Number.isInteger(value) ? String(value) : String(Math.round(value));
}

/** Pick the reader's language out of a field that may still be a plain string
 *  (older payloads) or may be missing a translation. Falling back to English is
 *  the honest behaviour: a half-translated caption is worse than a foreign one,
 *  because the reader cannot tell which part is borrowed. */
function localised(value: unknown, lang: string): string {
  if (typeof value === "string") return value;
  if (!value || typeof value !== "object") return "";
  const map = value as Record<string, string>;
  return map[lang] ?? map.en ?? Object.values(map)[0] ?? "";
}

function notClaimedList(
  claims: AdoptionPayload["methodology"]["not_claimed"],
  order: string[] | undefined,
  lang: string,
): string[] {
  // Flat string array: an older payload, print as it comes.
  if (Array.isArray(claims)) return claims;
  const keys = order ?? Object.keys(claims);
  return keys.map((k) => localised(claims[k], lang)).filter(Boolean);
}

export function Adoption({ t, lang, data }: Props) {
  if (!data) return null;
  const threshold = data.methodology.everywhere_threshold;
  const fitted = data.spheres.filter((s) => s.everywhere?.year);
  const undated = data.spheres.filter((s) => !s.everywhere?.year);

  return (
    <section id="adoption" className="mx-auto mt-4 max-w-7xl px-4 sm:px-6 lg:px-8">
      <div className="card p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-medium text-fg">{t("adopt.title")}</h2>
            <p className="mt-1 max-w-3xl text-xs leading-relaxed text-muted">{t("adopt.sub")}</p>
          </div>
          <a
            href={`${import.meta.env.BASE_URL}data/adoption.json`}
            className="rounded-full border border-line px-3 py-1 text-[11px] text-muted transition-colors hover:border-fg/40 hover:text-fg"
          >
            adoption.json
          </a>
        </div>

        {/* The headline is a spread, not a date. With education at the threshold
            and business fourteen years out, any single year would be a lie of
            precision. */}
        {data.pooled && (
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-fg/90">
            {t("adopt.spread")
              .replace("{early}", yearLabel(data.pooled.earliest))
              .replace("{late}", yearLabel(data.pooled.latest))}
          </p>
        )}
        <p className="mt-1 max-w-3xl text-xs leading-relaxed text-muted">
          {t("adopt.threshold").replace("{n}", String(threshold))}
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[...fitted, ...undated].map((sphere) => (
            <SphereCard key={sphere.sphere} t={t} lang={lang} sphere={sphere} threshold={threshold} />
          ))}
        </div>

        <div className="mt-4 border-t border-line/60 pt-3">
          <p className="text-[11px] leading-relaxed text-muted">
            <span className="text-fg/80">{t("adopt.not_claimed")}: </span>
            {notClaimedList(data.methodology.not_claimed, data.methodology.not_claimed_order, lang).map((claim) => (
              // A list, not a run-on: three claims joined by spaces read as one
              // sentence and the reader cannot tell where one ends.
              <span key={claim} className="mt-0.5 block before:mr-1 before:content-['·']">
                {claim}
              </span>
            ))}
          </p>
          <p className="mt-1.5 text-[11px] leading-relaxed text-muted/80">
            {t("adopt.model")}: {localised(data.methodology.text?.model, lang) || data.methodology.model}
          </p>
        </div>
      </div>
    </section>
  );
}

function SphereCard({
  t,
  lang,
  sphere,
  threshold,
}: {
  t: Translate;
  lang: string;
  sphere: AdoptionSphere;
  threshold: number;
}) {
  const last = sphere.last_observed;
  const date = sphere.everywhere;
  const color = SPHERE_COLOR[sphere.sphere] ?? "#8b98ab";
  const label = sphere.label[lang] ?? sphere.label.en ?? sphere.sphere;

  return (
    <div className="rounded-lg border border-line/70 p-4">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-xs uppercase tracking-wider" style={{ color }}>
          {label}
        </span>
        <span className="numeric text-[11px] text-muted">{last.year}</span>
      </div>

      {/* The measured value, and the question it answers. Two numbers about
          "adoption" can differ fourfold when the populations differ, so the
          population is on the card, not in a tooltip. */}
      <div className="mt-2 flex items-baseline gap-1.5">
        <span className="kpi text-2xl font-semibold text-fg">{last.share.toFixed(0)}%</span>
        <span className="text-[10px] text-muted/80">{localised(sphere.text?.population, lang) || sphere.population}</span>
      </div>

      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/6">
        <div className="h-full rounded-full" style={{ width: `${Math.min(100, last.share)}%`, background: color }} />
      </div>

      <div className="mt-3 text-[11px] leading-relaxed">
        {date?.year ? (
          date.already ? (
            <span className="text-adoption">{t("adopt.already").replace("{n}", String(threshold))}</span>
          ) : date.beyond_horizon ? (
            <span className="text-muted">
              {t("adopt.beyond").replace("{n}", String(threshold)).replace("{h}", String(2026 + 20))}
            </span>
          ) : (
            <span className="text-fg/90">
              {t("adopt.reach")
                .replace("{n}", String(threshold))
                .replace("{year}", yearLabel(date.year))}
              {date.ci90 && date.ci90[0] !== null && (
                <span className="text-muted">
                  {" "}
                  ({yearLabel(date.ci90[0] as number)}–{yearLabel(date.ci90[1] as number)})
                </span>
              )}
            </span>
          )
        ) : (
          <span className="text-muted">
            {t("adopt.nodate")}
            {sphere.reason ? `: ${localised(sphere.reason, lang)}` : ""}
          </span>
        )}
      </div>

      {sphere.model_now && (
        <p className="mt-1 text-[10px] text-muted/70">
          {t("adopt.estimate")
            .replace("{year}", String(sphere.model_now.year))
            .replace("{share}", sphere.model_now.share.toFixed(0))}
        </p>
      )}

      <p className="mt-2 text-[10px] leading-relaxed text-muted/70">
        {localised(sphere.text?.question, lang) || sphere.question}
      </p>
      <a
        href={sphere.url}
        target="_blank"
        rel="noreferrer noopener"
        className="mt-1 inline-block text-[10px] text-muted/70 underline decoration-line hover:text-fg"
      >
        {sphere.source}
      </a>
    </div>
  );
}
