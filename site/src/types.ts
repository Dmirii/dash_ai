import type { Lang } from "./i18n";

export type Labels = Partial<Record<Lang, string>> & { ru?: string; en?: string; zh?: string };
export type Point = [string, number];

export interface MetricMeta {
  pillar: "attention" | "adoption" | "innovation" | "market";
  label: Labels;
  unit: string;
  format: "int" | "usd" | "rub" | "float";
  granularity: "month" | "year";
  manual: boolean;
  source: string;
  source_url: string;
  freshness: { last: string | null; points: number };
}

export interface Meta {
  generated_at: string;
  methodology_version: string;
  composite_start: string;
  history_start: string;
  primary_language: Lang;
  languages: Lang[];
  metrics: Record<string, MetricMeta>;
  normalization: { method: string; low_percentile: number; high_percentile: number; note: string };
}

export interface IndexRow {
  date: string;
  value: number | null;
  pillars: Record<string, number | null>;
  components: Record<string, number | null>;
}

export interface Variant {
  id: string;
  label: Labels;
  rationale: Labels;
  weights: Record<string, number>;
}

export interface MethodsPayload {
  default: string;
  variants: (Variant & { latest_value: number | null; series: [string, number][] })[];
  ensemble: {
    available: boolean;
    values: Record<string, number>;
    min: number;
    max: number;
    median: number;
    spread: number;
    spread_relative: number;
    verdict: "robust" | "sensitive" | "weight_dependent" | "insufficient";
  };
  note: string;
}

export interface RegionalPayload {
  start: string;
  regions: Record<string, { label: Labels; metrics: string[]; points: [string, number][] }>;
}

export interface MatrixPayload {
  max_lag_months: number;
  ids: string[];
  labels: Record<string, Labels>;
  matrix: Record<string, Record<string, number | null>>;
  scan: { a: string; b: string; best_lag: number; best_r: number; n: number; significant: boolean }[];
  note: string;
}

export interface ProvisionalMonth {
  date: string;
  value: number;
  missing_components: string[];
  suspicious_components: string[];
}

export interface StalestSource {
  metric: string;
  last: string;
  /** Months between the source's newest month and the current month. */
  lag_months: number;
}

export interface IndexSummary {
  partial: boolean;
  /**
   * The stalest source that is actually in the index, measured against today.
   * When a collection job keeps running but a source has died, `generated_at`
   * is fresh and the number never moves — this is the only visible evidence.
   */
  stalest_source?: StalestSource | null;
  /** The newest month, when it looked under-collected; the headline is the one before it. */
  provisional?: ProvisionalMonth | null;
  /**
   * True when the provisional month ended two or more months ago. The page then
   * stops promising that it "will take over" — that promise has an expiry, and
   * without one a stuck month reads exactly like a month in transit.
   */
  provisional_overdue?: boolean | null;
  empty_pillars: string[];
  date: string;
  value: number;
  mom_change: number | null;
  yoy_change: number | null;
  percentile: number;
  /** Months strictly above the current value, and the length of the series.
   *
   * Needed because the percentile alone cannot be read honestly: on a rising
   * series it saturates, and 98.8 both looked like a record and was not one. */
  months_above: number;
  months_total: number;
  all_time_high: number;
  all_time_high_date: string;
  pillars: Record<string, number | null>;
  components: Record<string, number | null>;
}

export interface CalculationMetric {
  id: string;
  pillar: string;
  label: Labels;
  source: string;
  source_url: string;
  history_points: number;
  points_in_normalization_window: number;
  first_observed: string | null;
  last_observed: string | null;
  current_raw_value: number;
  current_source_value: number | null;
  carried_forward: boolean;
  normalized_value: number;
  configured_weight_in_layer: number;
  effective_weight_in_layer: number;
  contribution: number;
  normalization_bounds: {
    low_percentile: number;
    high_percentile: number;
    low_value: number;
    high_value: number;
    sample_points: number;
    sample_from: string | null;
    sample_to: string | null;
  };
}

export interface ExcludedCalculationMetric {
  id: string;
  pillar: string | null;
  label: Labels;
  source: string;
  source_url: string;
  history_points: number;
  points_in_normalization_window: number;
  first_observed: string | null;
  last_observed: string | null;
  reason_code: string;
  reason: Labels;
  related_metric?: string | null;
  required_points?: number;
}

export interface CalculationLayer {
  label: Labels;
  configured_weight: number;
  effective_weight: number;
  score: number | null;
  published_score: number | null;
  contribution: number;
}

export interface CalculationTrace {
  variant_id: string;
  date: string | null;
  value: number | null;
  unrounded_value: number;
  rounding_digits: number;
  normalization: {
    method: string;
    low_percentile: number;
    high_percentile: number;
    period_start: string;
    period_end: string | null;
    minimum_history_points: number;
    zero_before_first_nonzero_omitted: boolean;
  };
  layers: Record<string, CalculationLayer>;
  included_metrics: CalculationMetric[];
  excluded_metrics: ExcludedCalculationMetric[];
}

export interface IndexPayload {
  methodology_version: string;
  variant: Variant;
  series: IndexRow[];
  summary: IndexSummary;
  pillars: Record<string, { label: Labels; weight: number; metrics: Record<string, number> }>;
  normalization: Meta["normalization"];
  calculation: CalculationTrace;
}

export interface SeriesBlock {
  label: Labels;
  unit: string;
  format: MetricMeta["format"];
  granularity: "month" | "year";
  manual: boolean;
  source: string;
  source_url: string;
  points: Point[];
}

export type SeriesMap = Record<string, SeriesBlock>;

export interface CorrelationEntry {
  label: Labels;
  levels: { n: number; pearson: number | null };
  growth: { n: number; pearson: number | null };
  lags: Record<string, number | null>;
  best_lag: string | null;
}

export interface Correlations {
  max_lag_months: number;
  market: Record<string, CorrelationEntry>;
}

export interface ForecastPoint {
  date: string;
  value: number;
  low: number;
  high: number;
}

export interface Forecast {
  available: boolean;
  reason?: string;
  method?: string;
  backtest?: {
    points: number;
    mae_trend: number | null;
    mae_random_walk: number | null;
    beats_random_walk: boolean;
  };
  points?: ForecastPoint[];
  caveat?: string;
}

export type EventCategory = "model" | "policy" | "chips" | "money" | "corporate" | "war";

export interface TimelineEvent {
  date: string;
  category: EventCategory;
  importance: 1 | 2 | 3;
  title: Labels;
  note?: Labels;
  source: string;
  index_value?: number | null;
  window_mean?: number;
  z_in_window?: number | null;
  change_after?: number;
  /** how many months the figure above actually covers (1–3) */
  change_after_months?: number;
}

export interface Dataset {
  meta: Meta;
  index: IndexPayload;
  methods: MethodsPayload;
  regional: RegionalPayload;
  matrix: MatrixPayload;
  market: SeriesMap;
  components: SeriesMap;
  correlations: Correlations;
  forecast: Forecast;
  events: { events: TimelineEvent[] };
}

/**
 * Ready-to-paste citation, generated by the pipeline next to the numbers it
 * quotes. It exists so a journalist does not have to reassemble "89.0, October
 * 2026, method 0.2.0" from three places and get one of them wrong.
 */
export interface CitationPayload {
  methodology_version: string;
  date: string;
  value: number;
  unit: string;
  license: string;
  license_url: string;
  source_url: string;
  csv_url: string;
  collected: string;
  credit: Record<Lang, string>;
  text: Record<Lang, string>;
}

/**
 * Independent, survey-based estimates for named populations and questions.
 * They are published separately and are not inputs to the monthly AIDX
 * composite. A sphere without `everywhere` is not a failure: the model refuses
 * to date a series whose definition changed or which has too few points.
 */
export interface AdoptionPoint {
  year: number;
  share: number;
}

/** A figure's caption in each language. English is the source text and the
 *  fallback; `ru`/`zh` exist so a Russian page is not half English. */
export type Localised = Record<string, string>;

export interface AdoptionSphere {
  sphere: string;
  label: Record<string, string>;
  population: string;
  question: string;
  text?: { population?: Localised; question?: Localised };
  source: string;
  url: string;
  note: string | null;
  comparable: boolean;
  points: AdoptionPoint[];
  last_observed: AdoptionPoint;
  forecast: boolean;
  reason?: Localised | string;
  fit?: { method: string; slope_per_year_logit: number; max_residual_pp: number; points_used: number };
  crossings?: Record<string, { year: number; ci90: [number | null, number | null]; beyond_measurement: boolean }>;
  everywhere?: {
    threshold: number;
    year: number | null;
    ci90: [number | null, number | null] | null;
    beyond_horizon: boolean;
    already: boolean;
  };
  model_now?: { year: number; share: number; is_estimate: boolean };
}

export interface AdoptionPayload {
  methodology: {
    version: string;
    question: string;
    model: string;
    everywhere_threshold: number;
    horizon_years: number;
    /** Question and model description in three languages. */
    text?: { question?: Localised; model?: Localised };
    /** Keyed claims, e.g. `structural_non_users`, so a test can name the one it
     *  asserts. Older payloads may still carry the flat string array. */
    not_claimed: Record<string, Localised> | string[];
    not_claimed_order?: string[];
  };
  spheres: AdoptionSphere[];
  pooled: {
    earliest: number;
    latest: number;
    spheres_fitted: number;
    already_above_threshold: string[];
    no_single_date: boolean;
    why: string;
  } | null;
  as_of_year: number;
}
