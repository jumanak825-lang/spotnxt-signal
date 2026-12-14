"use client";

import { ArrowDown, ArrowUp, ChevronsUpDown } from "lucide-react";
import { useMemo, useState } from "react";

import { EmptyState } from "@/components/chart-card";
import { FatiguePill } from "@/components/pills";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  ToggleGroup,
  ToggleGroupItem,
} from "@/components/ui/toggle-group";
import { taxonomyLabel } from "@/lib/data";
import { aed, multiple, percent, signedPercent } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { FatigueAd, FatigueFlag } from "@/lib/types";

type SortKey =
  | "ad_id"
  | "ctr_change_pct"
  | "frequency"
  | "roas_14d"
  | "spend_30d"
  | "days_live";

const COLUMNS: { key: SortKey; label: string; numeric: boolean }[] = [
  { key: "ad_id", label: "Ad", numeric: false },
  { key: "ctr_change_pct", label: "CTR change", numeric: true },
  { key: "frequency", label: "Frequency", numeric: true },
  { key: "roas_14d", label: "ROAS 14d / breakeven", numeric: true },
  { key: "spend_30d", label: "Spend 30d", numeric: true },
  { key: "days_live", label: "Days live", numeric: true },
];

/** A 56px CTR trend drawn as an inline SVG: one polyline, no axes. */
function CtrSpark({ series, down }: { series: number[]; down: boolean }) {
  if (series.length < 2) {
    return <span className="text-xs text-muted-foreground">n/a</span>;
  }
  const w = 56;
  const h = 18;
  const min = Math.min(...series);
  const max = Math.max(...series);
  const span = max - min || 1;
  const points = series
    .map((v, i) => {
      const x = (i / (series.length - 1)) * w;
      const y = h - ((v - min) / span) * (h - 3) - 1.5;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <svg
      width={w}
      height={h}
      viewBox={`0 0 ${w} ${h}`}
      className="overflow-visible"
      role="img"
      aria-label={`Weekly link CTR, ${down ? "falling" : "steady"}`}
    >
      <polyline
        points={points}
        fill="none"
        strokeWidth={1.5}
        strokeLinecap="round"
        strokeLinejoin="round"
        stroke={down ? "var(--danger)" : "var(--chart-accent)"}
      />
    </svg>
  );
}

export function FatigueTable({
  ads,
  thresholds,
}: {
  ads: FatigueAd[];
  thresholds: { ctr_drop_pct: number; frequency: number; learning_days: number };
}) {
  const [sort, setSort] = useState<SortKey>("spend_30d");
  const [dir, setDir] = useState<"asc" | "desc">("desc");
  const [filter, setFilter] = useState<string>("all");

  const rows = useMemo(() => {
    const filtered =
      filter === "all" ? ads : ads.filter((a) => a.flag === (filter as FatigueFlag));
    return [...filtered].sort((a, b) => {
      const av = a[sort];
      const bv = b[sort];
      const cmp =
        typeof av === "number" && typeof bv === "number"
          ? av - bv
          : String(av).localeCompare(String(bv));
      return dir === "asc" ? cmp : -cmp;
    });
  }, [ads, sort, dir, filter]);

  function toggleSort(key: SortKey) {
    if (key === sort) setDir(dir === "asc" ? "desc" : "asc");
    else {
      setSort(key);
      setDir(key === "ad_id" ? "asc" : "desc");
    }
  }

  const counts = {
    all: ads.length,
    fatigued: ads.filter((a) => a.flag === "fatigued").length,
    watch: ads.filter((a) => a.flag === "watch").length,
    healthy: ads.filter((a) => a.flag === "healthy").length,
  };

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <ToggleGroup
          type="single"
          size="sm"
          value={filter}
          onValueChange={(v) => setFilter(v || "all")}
          variant="outline"
        >
          {(["all", "fatigued", "watch", "healthy"] as const).map((key) => (
            <ToggleGroupItem key={key} value={key} className="px-3 text-xs capitalize">
              {key === "all" ? "All" : key[0].toUpperCase() + key.slice(1)} (
              {counts[key]})
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
        <p className="text-xs text-muted-foreground">
          Fatigued means link CTR down {thresholds.ctr_drop_pct}% or more against the
          ad&apos;s own first week and frequency above {thresholds.frequency}. Each ad
          is judged against its own breakeven, which rises with its discount: 2.0x at
          full price, 3.5x at 30% off. Fatigue and economics are separate: an ad can
          be unfatigued and still lose money, so both are shown.
        </p>
      </div>

      {rows.length === 0 ? (
        <EmptyState
          title="No ads in this state"
          description="Every ad running in the last 14 days falls outside this filter."
        />
      ) : (
        <div className="overflow-x-auto rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                {COLUMNS.map((col) => {
                  const active = sort === col.key;
                  const Icon = !active
                    ? ChevronsUpDown
                    : dir === "asc"
                      ? ArrowUp
                      : ArrowDown;
                  return (
                    <TableHead
                      key={col.key}
                      className={cn("h-10", col.numeric && "text-right")}
                    >
                      <button
                        type="button"
                        onClick={() => toggleSort(col.key)}
                        aria-label={`Sort by ${col.label}`}
                        className={cn(
                          "inline-flex items-center gap-1 rounded-xs text-xs font-medium hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
                          active ? "text-foreground" : "text-muted-foreground",
                          col.numeric && "flex-row-reverse",
                        )}
                      >
                        <Icon className="size-3" aria-hidden />
                        {col.label}
                      </button>
                    </TableHead>
                  );
                })}
                <TableHead className="h-10 text-xs">CTR trend</TableHead>
                <TableHead className="h-10 text-xs">Fatigue</TableHead>
                <TableHead className="h-10 text-xs">Economics</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((ad) => (
                <TableRow key={ad.ad_id} className="h-10">
                  <TableCell className="whitespace-nowrap">
                    <span className="mono text-[13px] font-medium">{ad.ad_id}</span>
                    <span className="ml-2 text-xs text-muted-foreground">
                      {taxonomyLabel(ad.language)} {taxonomyLabel(ad.format).toLowerCase()}
                    </span>
                  </TableCell>
                  <TableCell
                    className={cn(
                      "num text-right text-[13px]",
                      ad.ctr_change_pct <= -thresholds.ctr_drop_pct && "text-danger",
                    )}
                  >
                    {signedPercent(ad.ctr_change_pct, 0)}
                  </TableCell>
                  <TableCell
                    className={cn(
                      "num text-right text-[13px]",
                      ad.frequency > thresholds.frequency && "text-danger",
                    )}
                  >
                    {ad.frequency.toFixed(1)}
                  </TableCell>
                  <TableCell
                    className={cn(
                      "num text-right text-[13px]",
                      ad.below_breakeven && "text-danger",
                    )}
                    title={`Breakeven ${multiple(ad.breakeven_roas)} at ${ad.discount_pct}% off, where contribution margin is ${ad.margin_pct}%`}
                  >
                    {multiple(ad.roas_14d)}
                    <span className="ml-1 text-muted-foreground">
                      / {multiple(ad.breakeven_roas)}
                    </span>
                  </TableCell>
                  <TableCell className="num text-right text-[13px]">
                    {aed(ad.spend_30d)}
                  </TableCell>
                  <TableCell className="num text-right text-[13px]">
                    {ad.days_live}
                  </TableCell>
                  <TableCell>
                    <CtrSpark
                      series={ad.ctr_series}
                      down={ad.ctr_change_pct <= -thresholds.ctr_drop_pct}
                    />
                  </TableCell>
                  <TableCell>
                    <FatiguePill flag={ad.flag} />
                  </TableCell>
                  <TableCell>
                    <span
                      className={cn(
                        "inline-flex shrink-0 items-center rounded-full px-2 py-0.5 text-[11px] font-semibold",
                        ad.below_breakeven
                          ? "bg-danger-bg text-danger-fg"
                          : "bg-success-bg text-success-fg",
                      )}
                      title={`${multiple(ad.roas_14d)} against a breakeven of ${multiple(ad.breakeven_roas)} at ${ad.discount_pct}% off`}
                    >
                      {ad.below_breakeven ? "Below breakeven" : "Clears breakeven"}
                    </span>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <p className="mt-2 text-xs text-muted-foreground">
        First 7 day CTR against last 7 day CTR, per ad, for the{" "}
        {ads.length} ads that ran in the last 14 days. Hover a row&apos;s trend for its
        weekly shape.
      </p>
    </div>
  );
}
