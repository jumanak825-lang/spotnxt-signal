import { ArrowDownRight, ArrowRight, ArrowUpRight } from "lucide-react";

import { Sparkline, type SparkPoint } from "@/components/sparkline";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { deltaTone, kpiValue, multiple, signedPercent } from "@/lib/format";
import type { KpiCard as KpiCardData } from "@/lib/types";

const TONE_CLASS = {
  good: "text-success",
  bad: "text-danger",
  neutral: "text-muted-foreground",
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
  const Arrow =
    card.delta_pct === null || Math.abs(card.delta_pct) < 0.05
      ? ArrowRight
      : card.delta_pct > 0
        ? ArrowUpRight
        : ArrowDownRight;

  const points: SparkPoint[] = card.sparkline.map((value, i) => ({
    date: dates[i] ?? "",
    value,
  }));

  return (
    <Card className="gap-0 py-0">
      <CardContent className="px-4 py-3.5">
        <p className="text-[13px] text-muted-foreground">{card.label}</p>
        <p className="num mt-1 text-2xl font-semibold tracking-[-0.01em]">
          {kpiValue(card.value, card.unit)}
        </p>

        <div className="mt-1 flex items-center gap-1.5 text-xs">
          <Arrow className={cn("size-3.5 shrink-0", TONE_CLASS[tone])} aria-hidden />
          <span className={cn("num font-medium", TONE_CLASS[tone])}>
            {signedPercent(card.delta_pct)}
          </span>
          <span className="truncate text-muted-foreground">
            vs {kpiValue(card.prior_value, card.unit)} prior 30 days
          </span>
        </div>

        <div className="mt-2.5">
          <Sparkline
            data={points}
            unit={card.unit}
            label={`${card.label} over the last 30 days`}
          />
        </div>

        {note ? (
          <p className="mt-2 border-t pt-2 text-xs text-muted-foreground">{note}</p>
        ) : null}
      </CardContent>
    </Card>
  );
}
