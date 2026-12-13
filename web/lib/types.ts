/**
 * The JSON contract between pipeline/analyse.py and the app.
 *
 * Mirror of the dicts analyse.py writes into public/data. If you change a shape
 * here, change it there too: the test in pipeline/test_outputs.py checks the
 * keys the app reads.
 */

export type Confidence = "high" | "medium" | "low";
export type DataStatus = "real" | "simulated" | "roadmap";
export type FatigueFlag = "fatigued" | "watch" | "healthy" | "learning";
export type GapLabel = "gap" | "proven_crowded" | "untested" | "active" | "empty";
export type ActionType =
  | "pause_fatigued"
  | "shift_budget"
  | "new_creative_from_driver"
  | "close_market_gap"
  | "seasonal_prep"
  | "offer_correction";

/* ---------------------------------------------------------------- kpis.json */

export interface KpiCard {
  key: "spend" | "roas" | "cpa" | "wasted_spend";
  label: string;
  value: number;
  prior_value: number;
  delta_pct: number | null;
  unit: "aed" | "x";
  good_when: "up" | "down" | "neutral";
  sparkline: number[];
}

export interface DailyPoint {
  date: string;
  spend_aed: number;
  revenue_aed: number;
  purchases: number;
  new_customers: number;
  wasted_aed: number;
}

export interface CalendarEvent {
  event: string;
  start_date: string;
  end_date: string;
  type: "festival" | "religious" | "sale";
  source_url: string;
  moon_sighting: boolean;
}

export interface Kpis {
  headline: string;
  period: { start: string; end: string; days: number };
  prior_period: { start: string; end: string };
  data_period: { start: string; end: string };
  cards: KpiCard[];
  secondary: {
    revenue_aed: number;
    purchases: number;
    new_customers: number;
    prior_new_customers: number;
    breakeven_roas: number;
    wasted_share_pct: number;
  };
  daily: DailyPoint[];
  events: CalendarEvent[];
}

/* ------------------------------------------------------------- drivers.json */

export interface DriverFeature {
  feature: string;
  value: string;
  key: string;
  label: string;
  mean_abs_shap: number;
  mean_shap: number;
  direction: "positive" | "negative";
  spend_share_pct: number;
  observed_roas: number;
  ad_weeks: number;
  sentence: string;
}

export interface Drivers {
  model: {
    target: string;
    algorithm: string;
    rows_total: number;
    rows_train: number;
    rows_test: number;
    features_encoded: number;
    r2: number;
    mae: number;
    baseline_mae: number;
    train_end: string;
    test_start: string;
    mean_roas: number;
  };
  features: DriverFeature[];
  all_features: DriverFeature[];
  conclusion: string;
}

/* ------------------------------------------------------------- fatigue.json */

export interface FatigueAd {
  ad_id: string;
  format: string;
  language: string;
  hook_type: string;
  offer_type: string;
  occasion: string;
  headline: string;
  placement: string;
  audience_type: string;
  first7_ctr_pct: number;
  last7_ctr_pct: number;
  ctr_change_pct: number;
  frequency: number;
  roas_14d: number;
  spend_14d: number;
  spend_30d: number;
  purchases_14d: number;
  days_live: number;
  below_breakeven: boolean;
  flag: FatigueFlag;
  ctr_series: number[];
}

export interface Fatigue {
  breakeven_roas: number;
  thresholds: { ctr_drop_pct: number; frequency: number; learning_days: number };
  ads: FatigueAd[];
  counts: Record<FatigueFlag, number>;
}

/* --------------------------------------------------------- competitors.json */

export interface CompetitorShare {
  key: string;
  label: string;
  ads: number;
  pct: number;
}

export interface CompetitorAd {
  brand: string;
  format: string;
  language: string;
  offer_type: string;
  occasion: string;
  days_live: number;
  headline: string;
  ad_library_id: string;
  is_active: boolean;
}

export interface Competitors {
  source: "real" | "simulated";
  snapshot_date: string | null;
  total_ads: number;
  brand_count: number;
  long_running_count: number;
  median_days_live: number;
  brands: {
    brand: string;
    ads: number;
    median_days_live: number;
    long_running: number;
    top_offer: string;
  }[];
  days_live_distribution: { bucket: string; ads: number }[];
  long_running: CompetitorAd[];
  shares: {
    language: CompetitorShare[];
    offer_type: CompetitorShare[];
    format: CompetitorShare[];
    occasion: CompetitorShare[];
  };
  import_report: string[];
  proxy_note: string;
}

/* ---------------------------------------------------------------- gaps.json */

export interface GapGridCell {
  offer_type: string;
  language: string;
  competitor_ads: number;
  competitor_median_days_live: number;
  competitor_long_running: number;
  brand_roas: number | null;
  brand_spend_aed: number;
  brand_purchases: number;
  brand_ads: number;
  brand_has_data: boolean;
  best_format: string | null;
  label: GapLabel;
  roas_vs_account: number | null;
}

export interface GapCell extends Omit<GapGridCell, "best_format" | "roas_vs_account"> {
  format: string;
}

export interface Gaps {
  grid: GapGridCell[];
  cells: GapCell[];
  account_roas: number;
  brand_median_roas: number;
  languages: string[];
  offer_types: string[];
  formats: string[];
  thresholds: Record<string, number>;
  top_gaps: GapGridCell[];
  top_crowded: GapGridCell[];
  counts: Record<GapLabel, number>;
  note: string;
}

/* ------------------------------------------------------------- actions.json */

export interface Action {
  id: string;
  rank: number;
  type: ActionType;
  type_label: string;
  title: string;
  reason: string;
  evidence_ref: string;
  evidence: Record<string, unknown> & { formula?: string; kind?: string };
  impact_point_aed: number;
  impact_low_aed: number;
  impact_high_aed: number;
  metric: "revenue" | "saving";
  confidence: Confidence;
  confidence_reason: string;
  urgency: number;
  priority: number;
  affected_ids: string[];
}

export interface Actions {
  actions: Action[];
  totals: {
    count: number;
    impact_low_aed: number;
    impact_high_aed: number;
    impact_point_aed: number;
    revenue_aed: number;
    saving_aed: number;
  };
  by_type: {
    type: ActionType;
    label: string;
    count: number;
    impact_point_aed: number;
  }[];
  score_formula: string;
  confidence_weights: Record<Confidence, number>;
  guardrails: string[];
}

/* -------------------------------------------------------------- ledger.json */

export interface LedgerRow {
  action_id: string;
  created_at: string;
  measured_at: string;
  type: ActionType;
  type_label: string;
  target_ids: string[];
  expected_impact_aed: number;
  measured_impact_aed: number;
  error_pct: number;
  within_band: boolean;
  confidence: Confidence;
  status: string;
}

export interface Ledger {
  actions: LedgerRow[];
  hit_rate_by_type: {
    type: ActionType;
    label: string;
    measured: number;
    hits: number;
    hit_rate_pct: number;
    median_error_pct: number;
  }[];
  summary: {
    measured_count: number;
    total_expected_aed: number;
    total_measured_aed: number;
    capture_rate_pct: number;
    median_abs_error_pct: number;
    hit_definition: string;
  };
}

/* ---------------------------------------------------------------- meta.json */

export interface DataSource {
  layer: string;
  source: string;
  status: DataStatus;
  gives: string;
  limit: string;
  note: string;
}

export interface Assumption {
  key: string;
  label: string;
  value: string;
  note: string;
}

export interface Meta {
  generated_at: string;
  seed: number;
  brand_name: string;
  brand_is_simulated: boolean;
  competitor_source: "real" | "simulated";
  competitor_snapshot_date: string | null;
  competitor_ads: number;
  competitor_brands: number;
  period: { start: string; end: string; days: number };
  counts: { campaigns: number; adsets: number; ads: number; ad_days: number };
  data_sources: DataSource[];
  assumptions: Assumption[];
  limits: string[];
  production_path: string[];
}

/* ------------------------------------------- competitor CSV uploaded in app */

export const COMPETITOR_CSV_COLUMNS = [
  "snapshot_date",
  "brand",
  "page_name",
  "ad_library_id",
  "start_date",
  "platforms",
  "format",
  "language",
  "hook_type",
  "offer_type",
  "discount_pct",
  "occasion",
  "headline",
  "primary_text",
  "landing_domain",
  "is_active",
] as const;

export type CompetitorCsvColumn = (typeof COMPETITOR_CSV_COLUMNS)[number];

export interface UploadedCompetitorAd {
  brand: string;
  format: string;
  language: string;
  offer_type: string;
  occasion: string;
  headline: string;
  days_live: number;
  ad_library_id: string;
  is_active: boolean;
}
