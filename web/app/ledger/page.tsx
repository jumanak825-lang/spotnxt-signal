import type { Metadata } from "next";

import { ChartCard } from "@/components/chart-card";
import { ErrorChart } from "@/components/charts/error-chart";
import { SimulatedBadge } from "@/components/data-badges";
import { PageHeader } from "@/components/page-header";
import { ConfidencePill, TypeTag } from "@/components/pills";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { actions, ledger } from "@/lib/data";
import { aed, count, percent, shortDate, signedPercent } from "@/lib/format";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Learning Loop",
};

const HIT_BAND_PCT = 25;

export default function LedgerPage() {
  const s = ledger.summary;
  const weights = actions.confidence_weights;

  return (
    <>
      <PageHeader
        title="Learning Loop"
        description="Every action that was accepted, what it was forecast to do, and what it actually did 14 days later."
        actions={<SimulatedBadge />}
      />

      <div className="space-y-4">
        <Card className="border-l-2 border-l-primary py-0">
          <CardContent className="px-4 py-4">
            <p className="text-[15px] leading-relaxed">
              {count(s.measured_count)} of {count(s.logged_count)} logged actions could
              be measured. Together they were forecast to add{" "}
              {aed(s.total_expected_aed)} and delivered {aed(s.total_measured_aed)}, so
              the forecasts captured {percent(s.capture_rate_pct, 0)} of what they
              promised, with a median error of {percent(s.median_abs_error_pct, 0)}.
              {s.unmeasured_count > 0 && (
                <>
                  {" "}
                  {s.unmeasured_count === 1 ? "The remaining one is" : `The remaining ${count(s.unmeasured_count)} are`}{" "}
                  logged and left unscored, because a season&apos;s revenue arrives
                  whether or not the creative is tagged for it, so there is nothing to
                  measure the forecast against.
                </>
              )}
            </p>
            <p className="mt-2 text-[13px] text-muted-foreground">{s.hit_definition}</p>
          </CardContent>
        </Card>

        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,420px)]">
          <ChartCard
            title="Forecast error over time"
            conclusion={`Each point is one measured action, placed by how far the measured impact came in above or below its forecast. The shaded band is the ${HIT_BAND_PCT}% either side that counts as a hit. ${
              s.unmeasured_count === 1
                ? "One logged action is not plotted, because it could not be scored."
                : s.unmeasured_count > 1
                  ? `${s.unmeasured_count} logged actions are not plotted, because they could not be scored.`
                  : ""
            }`}
            simulated
            caveat="The ledger is simulated history for September to November 2026, so this shows how the loop reports itself, not a track record."
          >
            <ErrorChart rows={ledger.actions} band={HIT_BAND_PCT} />
          </ChartCard>

          <ChartCard
            title="Hit rate by action type"
            conclusion="Forecasts hold up well where the mechanism is simple, and least well where the evidence is thinnest."
            simulated
          >
            <ul className="space-y-2.5">
              {ledger.hit_rate_by_type.map((t) => (
                <li key={t.type}>
                  <div className="flex items-baseline justify-between gap-3 text-[13px]">
                    <span className="truncate">{t.label}</span>
                    <span className="num shrink-0 text-muted-foreground">
                      {t.measured === 0
                        ? "not measurable"
                        : `${count(t.hits)} of ${count(t.measured)}`}
                    </span>
                  </div>
                  <div className="mt-1 flex items-center gap-2">
                    <div className="h-1.5 flex-1 rounded-full bg-muted">
                      <div
                        className="h-1.5 rounded-full"
                        style={{
                          width: t.measured === 0 ? "100%" : `${Math.max(2, t.hit_rate_pct)}%`,
                          background:
                            t.measured === 0
                              ? "repeating-linear-gradient(135deg, var(--chart-grid) 0 4px, transparent 4px 8px)"
                              : t.hit_rate_pct >= 50
                                ? "var(--chart-accent)"
                                : "var(--chart-neutral)",
                        }}
                      />
                    </div>
                    <span className="num w-20 shrink-0 text-right text-xs text-muted-foreground">
                      {t.median_error_pct === null
                        ? "no error"
                        : `median ${percent(t.median_error_pct, 0)}`}
                    </span>
                  </div>
                </li>
              ))}
            </ul>
            <p className="mt-3 border-t pt-3 text-xs text-muted-foreground">
              The right hand figure is the median absolute error of that type&apos;s
              forecasts, which is what the hit rate hides: a type can miss the band
              and still be close.
            </p>
          </ChartCard>
        </div>

        <ChartCard
          title="How confidence updates"
          conclusion="Confidence is set by the evidence behind an action, then corrected by how that action type has actually performed."
        >
          <p className="max-w-3xl text-[13px] leading-relaxed text-muted-foreground">
            An action starts at high, medium or low confidence based on how much
            spend, how many purchases and how many ads sit behind its evidence, and
            anything below the minimum threshold is marked low. Once an action type
            has been measured enough times, its hit rate pulls that starting
            confidence up or down, so a type that keeps landing inside the band is
            trusted more and one that keeps missing is trusted less.
          </p>
          <p className="mt-3 max-w-3xl text-[13px] leading-relaxed text-muted-foreground">
            Confidence is not decoration: it weights the priority score, at{" "}
            {Object.entries(weights)
              .map(([k, v]) => `${v.toFixed(2)} for ${k}`)
              .join(", ")}
            . A low confidence action has to promise more money to outrank a high
            confidence one.
          </p>
        </ChartCard>

        <ChartCard
          title="Logged actions"
          conclusion="The full ledger, oldest first. A row marked not scored was forecast and then could not be measured, which is recorded rather than filled in."
          simulated
        >
          <div className="overflow-x-auto rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="h-10 text-xs">Accepted</TableHead>
                  <TableHead className="h-10 text-xs">Type</TableHead>
                  <TableHead className="h-10 text-xs">Confidence at the time</TableHead>
                  <TableHead className="h-10 text-right text-xs">Forecast</TableHead>
                  <TableHead className="h-10 text-right text-xs">Measured</TableHead>
                  <TableHead className="h-10 text-right text-xs">Error</TableHead>
                  <TableHead className="h-10 text-xs">Result</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {ledger.actions.map((row) => (
                  <TableRow key={row.action_id} className="h-10">
                    <TableCell className="num whitespace-nowrap text-[13px]">
                      {shortDate(row.created_at)}
                    </TableCell>
                    <TableCell className="whitespace-nowrap">
                      <TypeTag label={row.type_label} />
                    </TableCell>
                    <TableCell>
                      <ConfidencePill confidence={row.confidence} />
                    </TableCell>
                    <TableCell className="num text-right text-[13px]">
                      {aed(row.expected_impact_aed)}
                    </TableCell>
                    <TableCell className="num text-right text-[13px] text-muted-foreground">
                      {row.measured_impact_aed === null
                        ? "not measured"
                        : aed(row.measured_impact_aed)}
                    </TableCell>
                    <TableCell
                      className={cn(
                        "num text-right text-[13px]",
                        row.within_band === false && "text-danger",
                        row.error_pct === null && "text-muted-foreground",
                      )}
                    >
                      {row.error_pct === null ? "n/a" : signedPercent(row.error_pct, 1)}
                    </TableCell>
                    <TableCell className="text-[13px]">
                      <span
                        title={row.note || undefined}
                        className={cn(
                          "inline-flex items-center rounded-md border px-1.5 py-0.5 text-xs font-medium",
                          row.within_band === true
                            ? "border-success/30 bg-success-bg text-success-fg"
                            : "border-border bg-muted text-muted-foreground",
                        )}
                      >
                        {row.within_band === null
                          ? "Not scored"
                          : row.within_band
                            ? "Hit"
                            : "Missed the band"}
                      </span>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </ChartCard>
      </div>
    </>
  );
}
