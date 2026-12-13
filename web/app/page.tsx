import Link from "next/link";

import { PREFETCH } from "@/components/nav";
import { ArrowRight } from "lucide-react";

import { ChartCard } from "@/components/chart-card";
import { SpendRevenueChart } from "@/components/charts/spend-revenue-chart";
import { KpiCard } from "@/components/kpi-card";
import { ConfidencePill, TypeTag } from "@/components/pills";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { actions, kpis, meta } from "@/lib/data";
import { aed, multiple, percent, rangeAed, shortDate } from "@/lib/format";

export default function OverviewPage() {
  const dates = kpis.daily.slice(-30).map((d) => d.date);
  const top3 = actions.actions.slice(0, 3);
  const wasted = kpis.cards.find((c) => c.key === "wasted_spend");

  const notes: Record<string, string> = {
    spend: `${meta.counts.ads} ads across ${meta.counts.adsets} ad sets and ${meta.counts.campaigns} campaigns.`,
    roas: `Breakeven is ${multiple(kpis.secondary.breakeven_roas, 1)} at a ${meta.assumptions.find((a) => a.key === "gross_margin")?.value} gross margin.`,
    cpa: `${kpis.secondary.purchases} purchases, ${kpis.secondary.new_customers} of them new customers.`,
    wasted_spend: `${percent(kpis.secondary.wasted_share_pct, 0)} of spend, on ads past the learning phase returning under breakeven.`,
  };

  return (
    <>
      {/* The "so what", before anyone has to ask for it. */}
      <section className="mb-6">
        <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          {meta.brand_name}
        </p>
        <h1 className="mt-1.5 max-w-4xl text-2xl font-semibold leading-snug tracking-[-0.01em] sm:text-[30px] sm:leading-[1.25]">
          {kpis.headline}
        </h1>
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-muted-foreground">
          <span>
            {shortDate(kpis.period.start)} to {shortDate(kpis.period.end)}
          </span>
          <span className="hidden sm:inline">
            Compared with {shortDate(kpis.prior_period.start)} to{" "}
            {shortDate(kpis.prior_period.end)}
          </span>
        </div>
      </section>

      <section className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.cards.map((card) => (
          <KpiCard
            key={card.key}
            card={card}
            dates={dates}
            note={notes[card.key]}
          />
        ))}
      </section>

      <section className="mb-6">
        <ChartCard
          title="Spend and revenue, daily"
          conclusion={`Revenue tracked spend closely through the quiet summer, then pulled away during White Friday and Eid Al Etihad, when the account returned ${multiple(kpis.secondary.revenue_aed / kpis.cards[0].value)} on the last 30 days of spend.`}
          simulated
          caveat="Brand performance is simulated. The shaded windows are real UAE retail calendar dates."
        >
          <SpendRevenueChart daily={kpis.daily} events={kpis.events} />
        </ChartCard>
      </section>

      <section>
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-[15px] font-semibold">Top 3 actions</h2>
            <p className="mt-0.5 text-[13px] text-muted-foreground">
              Ranked by expected impact, weighted by confidence and urgency.{" "}
              {actions.totals.count} in total, worth{" "}
              {rangeAed(
                actions.totals.impact_low_aed,
                actions.totals.impact_high_aed,
              )}{" "}
              a month.
            </p>
          </div>
          <Button asChild variant="outline" size="sm">
            <Link href="/actions" prefetch={PREFETCH}>
              See the full plan
              <ArrowRight className="size-4" aria-hidden />
            </Link>
          </Button>
        </div>

        <div className="grid gap-3">
          {top3.map((action) => (
            <Card key={action.id} className="gap-0 py-0">
              <CardContent className="flex flex-wrap items-start gap-x-4 gap-y-3 px-4 py-3.5">
                <span
                  aria-hidden
                  className="num mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-md border bg-muted text-xs font-semibold text-muted-foreground"
                >
                  {action.rank}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <TypeTag label={action.type_label} />
                    <ConfidencePill
                      confidence={action.confidence}
                      reason={action.confidence_reason}
                    />
                  </div>
                  <h3 className="mt-1.5 text-sm font-medium">{action.title}</h3>
                  <p className="mt-1 text-[13px] leading-relaxed text-muted-foreground">
                    {action.reason}
                  </p>
                </div>
                <div className="shrink-0 text-right">
                  <p className="num text-base font-semibold">
                    {rangeAed(action.impact_low_aed, action.impact_high_aed)}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    a month, {action.metric === "saving" ? "saved" : "added"}
                  </p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {wasted ? (
          <p className="mt-4 text-xs text-muted-foreground">
            Wasted spend of {aed(wasted.value)} and the action impacts above are two
            different measures. Waste is spend already made on ads returning under
            breakeven. The actions estimate what changes next month, and pausing an ad
            recovers its contribution margin rather than its whole spend.
          </p>
        ) : null}
      </section>
    </>
  );
}
