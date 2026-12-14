import { ArrowDownRight, ArrowRight, ArrowUpRight } from "lucide-react";

import { Sparkline, type SparkPoint } from "@/components/sparkline";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { deltaTone, kpiValue, signedPercent } from "@/lib/format";
import type { KpiCard as KpiCardData } from "@/lib/types";

/* The delta is a status, so it carries its sign and its arrow, never colour
   alone. It sits in a tinted chip so the eye finds it without the figure and
   the change competing at the same weight. */
const TONE_CHIP = {
  good: "bg-success-bg text-success-fg",
  bad: "bg-danger-bg text-danger-fg",
  neutral: "bg-muted text-muted-foreground",
} as const;

export function KpiCard({
  card,
  dates,
  note,
}: {
  card: KpiCardData;
  dates: string[];
  note?: string;
}) {
  const tone = deltaTone(card.delta_pct, card.good_when);
  const flat = card.delta_pct === null || Math.abs(card.delta_pct) < 0.05;
  const Arrow = flat ? ArrowRight : card.delta_pct! > 0 ? ArrowUpRight : ArrowDownRight;

  const points: SparkPoint[] = card.sparkline.map((value, i) => ({
    date: dates[i] ?? "",
    value,
  }));

  return (
    <Card className="group/kpi gap-0 py-0 transition-colors hover:border-foreground/15">
      <CardContent className="flex h-full flex-col px-4 py-4">
        <p className="text-[13px] font-medium text-muted-foreground">{card.label}</p>

        <div className="mt-2 flex items-baseline gap-2.5">
          <p className="figure text-[28px] leading-none">
            {kpiValue(card.value, card.unit)}
          </p>
          <span
            className={cn(
              "inline-flex shrink-0 items-center gap-0.5 rounded-full px-1.5 py-0.5 text-[11px] font-semibold",
              TONE_CHIP[tone],
            )}
          >
            <Arrow className="size-3 shrink-0" aria-hidden />
            <span className="num">{signedPercent(card.delta_pct)}</span>
          </span>
        </div>

        <p className="mt-1.5 text-xs text-muted-foreground">
          vs <span className="num">{kpiValue(card.prior_value, card.unit)}</span> prior
          30 days
        </p>

        <div className="mt-3">
          <Sparkline
            data={points}
            unit={card.unit}
            label={`${card.label} over the last 30 days`}
          />
        </div>

        {note ? (
          <p className="mt-3 border-t pt-2.5 text-xs leading-relaxed text-muted-foreground">
            {note}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
