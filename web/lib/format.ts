/**
 * Number formatting. Every figure in the UI carries its unit, and every figure
 * in a table or a KPI uses the .num class so digits are tabular.
 */

const AED = new Intl.NumberFormat("en-AE", {
  maximumFractionDigits: 0,
});

const AED_PRECISE = new Intl.NumberFormat("en-AE", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

/** AED 6,200 */
export function aed(value: number | null | undefined): string {
  if (value === null || value === undefined) return "n/a";
  return `AED ${AED.format(Math.round(value))}`;
}

/** AED 6.2k, for tight spaces such as chart axes and card subtitles. */
export function aedShort(value: number | null | undefined): string {
  if (value === null || value === undefined) return "n/a";
  const abs = Math.abs(value);
  if (abs >= 1_000_000) return `AED ${(value / 1_000_000).toFixed(1)}m`;
  if (abs >= 1_000) return `AED ${(value / 1_000).toFixed(1)}k`;
  return `AED ${Math.round(value)}`;
}

/** 6.2k, no unit prefix, for axis ticks where the axis is already labelled. */
export function compact(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}m`;
  if (abs >= 1_000) return `${(value / 1_000).toFixed(abs >= 10_000 ? 0 : 1)}k`;
  return `${Math.round(value)}`;
}

export function aedPrecise(value: number): string {
  return `AED ${AED_PRECISE.format(value)}`;
}

/** 2.4x ROAS */
export function multiple(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined) return "n/a";
  return `${value.toFixed(digits)}x`;
}

/** 1.3% */
export function percent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined) return "n/a";
  return `${value.toFixed(digits)}%`;
}

/** +12.4% or -3.1%, always signed, for deltas. */
export function signedPercent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined) return "n/a";
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(digits)}%`;
}

export function signedMultiple(value: number, digits = 2): string {
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(digits)}x`;
}

export function count(value: number): string {
  return AED.format(Math.round(value));
}

/** AED 4.3k to 5.8k, the standard way an impact range is written. */
export function rangeAed(low: number, high: number): string {
  return `${aedShort(low)} to ${aedShort(high).replace("AED ", "")}`;
}

/** 14 Dec 2026 */
export function shortDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

/** 14 Dec */
export function dayMonth(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

/** Formats a KPI card value according to its unit. */
export function kpiValue(value: number, unit: "aed" | "x"): string {
  return unit === "x" ? multiple(value) : aed(value);
}

/**
 * Whether a delta should read as good, bad or neutral.
 * Spend going up is neither good nor bad on its own, so it stays neutral.
 */
export function deltaTone(
  delta: number | null,
  goodWhen: "up" | "down" | "neutral",
): "good" | "bad" | "neutral" {
  if (delta === null || goodWhen === "neutral" || Math.abs(delta) < 0.05) return "neutral";
  const rising = delta > 0;
  if (goodWhen === "up") return rising ? "good" : "bad";
  return rising ? "bad" : "good";
}
