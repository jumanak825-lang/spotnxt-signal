"use client";

import { count, percent } from "@/lib/format";
import type { CompetitorShare } from "@/lib/types";

/**
 * Share of competitor ads on one dimension, as a bar list.
 *
 * Parts of one whole, read by rank, so this is a plain bar list rather than a
 * pie: the bar lengths are the comparison and every row keeps its own label
 * and number. One accent, because the categories are not separate series.
 */
export function ShareBars({
  shares,
  emphasis,
  max = 6,
}: {
  shares: CompetitorShare[];
  /** Keys worth the accent, for example the format the brand is short of. */
  emphasis?: string[];
  max?: number;
}) {
  const rows = shares.slice(0, max);
  const top = Math.max(...rows.map((r) => r.pct), 1);

  return (
    <ul className="space-y-1.5">
      {rows.map((row) => {
        const lit = emphasis ? emphasis.includes(row.key) : false;
        return (
          <li key={row.key}>
            <div className="flex items-baseline justify-between gap-3 text-[13px]">
              <span className="truncate">{row.label}</span>
              <span className="num shrink-0 text-muted-foreground">
                {percent(row.pct, 0)}
                <span className="ml-1.5 text-xs">({count(row.ads)})</span>
              </span>
            </div>
            <div className="mt-1 h-1.5 w-full rounded-full bg-muted">
              <div
                className="h-1.5 rounded-full"
                style={{
                  width: `${Math.max(2, (row.pct / top) * 100)}%`,
                  background: lit ? "var(--chart-accent)" : "var(--chart-neutral)",
                }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
