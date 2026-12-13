import { competitors, taxonomyLabel } from "@/lib/data";
import { shortDate } from "@/lib/format";
import {
  COMPETITOR_CSV_COLUMNS,
  type CompetitorAd,
  type CompetitorShare,
} from "@/lib/types";

/**
 * One competitor dataset, ready to render. The page shows either the set the
 * pipeline shipped (real or simulated) or one the user dropped in the browser,
 * and both arrive here in the same shape so the charts below never care which.
 */
export interface CompetitorView {
  origin: "pipeline" | "upload";
  sourceLabel: string;
  fileName?: string;
  totalAds: number;
  brandCount: number;
  medianDaysLive: number;
  longRunningCount: number;
  longRunning: CompetitorAd[];
  shares: {
    language: CompetitorShare[];
    offer_type: CompetitorShare[];
    format: CompetitorShare[];
  };
  untaggedCount: number;
}

export const LONG_RUNNING_DAYS = 30;

export function pipelineView(): CompetitorView {
  return {
    origin: "pipeline",
    sourceLabel:
      competitors.source === "real"
        ? `Real ads, collected ${competitors.snapshot_date ? shortDate(competitors.snapshot_date) : "recently"}`
        : "Simulated competitor ads",
    totalAds: competitors.total_ads,
    brandCount: competitors.brand_count,
    medianDaysLive: competitors.median_days_live,
    longRunningCount: competitors.long_running_count,
    longRunning: competitors.long_running,
    shares: {
      language: competitors.shares.language,
      offer_type: competitors.shares.offer_type,
      format: competitors.shares.format,
    },
    untaggedCount: 0,
  };
}

/* ------------------------------------------------------------ CSV handling */

export class CsvError extends Error {}

/** Accepts DD/MM/YYYY and YYYY-MM-DD, the two shapes the Ad Library exports. */
export function parseCsvDate(raw: string): Date | null {
  const value = raw.trim();
  if (!value) return null;

  const iso = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(value);
  if (iso) {
    return toDate(+iso[1], +iso[2], +iso[3]);
  }
  const dmy = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(value);
  if (dmy) {
    return toDate(+dmy[3], +dmy[2], +dmy[1]);
  }
  return null;
}

function toDate(y: number, m: number, d: number): Date | null {
  if (m < 1 || m > 12 || d < 1 || d > 31) return null;
  const dt = new Date(Date.UTC(y, m - 1, d));
  return Number.isNaN(dt.getTime()) ? null : dt;
}

export interface UploadResult {
  view: CompetitorView;
  rowsRead: number;
  rowsKept: number;
  dropped: { reason: string; rows: number }[];
}

/**
 * Turns parsed CSV rows into a view, mirroring the checks in
 * pipeline/import_competitors.py: required columns, trimmed whitespace, both
 * date formats, days live from the snapshot date, exact duplicates removed.
 * Tags that are blank stay blank and are counted, never guessed here: the
 * pipeline tagger fills them on the next run.
 */
export function viewFromCsv(
  rows: Record<string, string>[],
  headers: string[],
  fileName: string,
): UploadResult {
  const present = new Set(headers.map((h) => h.trim().toLowerCase()));
  const missing = COMPETITOR_CSV_COLUMNS.filter((c) => !present.has(c));
  if (missing.length > 0) {
    throw new CsvError(
      `${fileName} is missing required column${missing.length === 1 ? "" : "s"}: ${missing.join(", ")}. Copy the header row from data/real/competitor_ads_TEMPLATE.csv.`,
    );
  }

  const dropped = new Map<string, number>();
  const drop = (reason: string) => dropped.set(reason, (dropped.get(reason) ?? 0) + 1);
  const seen = new Set<string>();
  const ads: CompetitorAd[] = [];
  let untagged = 0;

  for (const row of rows) {
    const get = (key: string) => (row[key] ?? "").toString().trim();

    const brand = get("brand") || get("page_name");
    if (!brand) {
      drop("no brand or page name");
      continue;
    }
    const start = parseCsvDate(get("start_date"));
    if (!start) {
      drop("start_date not a readable date");
      continue;
    }
    const snapshot = parseCsvDate(get("snapshot_date")) ?? new Date();
    const daysLive = Math.max(
      0,
      Math.round((snapshot.getTime() - start.getTime()) / 86_400_000),
    );

    const key = `${brand}|${get("ad_library_id")}|${get("headline")}|${get("start_date")}`;
    if (seen.has(key)) {
      drop("exact duplicate");
      continue;
    }
    seen.add(key);

    const format = get("format").toLowerCase();
    const language = get("language").toLowerCase();
    const offer = get("offer_type").toLowerCase();
    if (!format || !language || !offer) untagged += 1;

    ads.push({
      brand,
      format: format || "untagged",
      language: language || "untagged",
      offer_type: offer || "untagged",
      occasion: get("occasion").toLowerCase() || "none",
      days_live: daysLive,
      headline: get("headline"),
      ad_library_id: get("ad_library_id"),
      is_active: !/^(false|0|no)$/i.test(get("is_active")),
    });
  }

  if (ads.length === 0) {
    throw new CsvError(
      `${fileName} has the right columns but no usable rows. Every row needs a brand and a start date.`,
    );
  }

  const daysLive = ads.map((a) => a.days_live).sort((a, b) => a - b);
  const longRunning = ads
    .filter((a) => a.days_live >= LONG_RUNNING_DAYS)
    .sort((a, b) => b.days_live - a.days_live);

  return {
    view: {
      origin: "upload",
      sourceLabel: "Uploaded file, this session only",
      fileName,
      totalAds: ads.length,
      brandCount: new Set(ads.map((a) => a.brand)).size,
      medianDaysLive: median(daysLive),
      longRunningCount: longRunning.length,
      longRunning: longRunning.slice(0, 25),
      shares: {
        language: shareOf(ads, "language"),
        offer_type: shareOf(ads, "offer_type"),
        format: shareOf(ads, "format"),
      },
      untaggedCount: untagged,
    },
    rowsRead: rows.length,
    rowsKept: ads.length,
    dropped: [...dropped].map(([reason, n]) => ({ reason, rows: n })),
  };
}

function median(sorted: number[]): number {
  if (sorted.length === 0) return 0;
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? (sorted[mid - 1] + sorted[mid]) / 2
    : sorted[mid];
}

function shareOf(
  ads: CompetitorAd[],
  field: "language" | "offer_type" | "format",
): CompetitorShare[] {
  const counts = new Map<string, number>();
  for (const ad of ads) {
    const key = ad[field];
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return [...counts]
    .map(([key, n]) => ({
      key,
      label: taxonomyLabel(key),
      ads: n,
      pct: (n / ads.length) * 100,
    }))
    .sort((a, b) => b.ads - a.ads);
}
