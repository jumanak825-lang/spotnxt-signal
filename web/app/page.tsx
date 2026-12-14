import Link from "next/link";

import { PREFETCH } from "@/components/nav";
import { ArrowRight } from "lucide-react";

import { ChartCard } from "@/components/chart-card";
import { SpendRevenueChart } from "@/components/charts/spend-revenue-chart";
import { KpiCard } from "@/components/kpi-card";
import { UpcomingCard } from "@/components/upcoming-card";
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
    wasted_spend: `${percent(kpis.secondary.wasted_share_pct, 0)} of spend, on ads past the learning phase returning under their own breakeven. A discounted ad needs more than 2.0x: at 30% off it needs 3.5x. The pause and offer actions reach ${aed(kpis.waste_coverage.addressed_aed)} of it, ${percent(kpis.waste_coverage.addressed_pct, 0)}. The rest sits in ads not yet flagged.`,
  };

  return (
    <>
      {/* The "so what", before anyone has to ask for it. Held to a readable
          measure: a headline that runs the full width of a 1280px page reads
          as a landing page, not as the top of a report. */}
      <section className="mb-6">
        <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
          <p className="eyebrow">{meta.brand_name}</p>
          <p className="flex items-center gap-2 text-[13px] text-muted-foreground">
            <span className="num">
              {shortDate(kpis.period.start)} to {shortDate(kpis.period.end)}
            </span>
            <span aria-hidden className="hidden text-border sm:inline">|</span>
            <span className="hidden sm:inline">
              vs{" "}
              <span className="num">
                {shortDate(kpis.prior_period.start)} to{" "}
                {shortDate(kpis.prior_period.end)}
              </span>
            </span>
          </p>
        </div>
        <h1 className="mt-2.5 max-w-[64ch] text-[21px] font-semibold leading-[1.35] sm:text-[23px]">
          {kpis.headline}
        </h1>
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
        <UpcomingCard upcoming={kpis.upcoming} />
      </section>

      <section className="mb-6">
        <ChartCard
          title="Spend and revenue, daily"
          conclusion={`Revenue and spend both grew steadily from the quiet summer through to December, and the account returned ${multiple(kpis.secondary.revenue_aed / kpis.cards[0].value)} on the last 30 days of spend. The shaded calendar windows raised daily revenue but not return: ROAS inside them sat close to the surrounding weeks.`}
          simulated
          caveat="Brand performance is simulated. The shaded windows are real UAE calendar dates, except White Friday, which has no official date and is estimated from Black Friday, 27 Nov 2026."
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
              {actions.totals.priced_count} of {actions.totals.count} carry an AED
              figure, worth{" "}
              {rangeAed(
                actions.totals.impact_low_aed,
                actions.totals.impact_high_aed,
              )}{" "}
              a month in contribution margin.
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
            <Card key={action.id} className="gap-0 py-0 transition-colors hover:border-foreground/15">
              <CardContent className="flex flex-wrap items-start gap-x-4 gap-y-3 px-4 py-3.5">
                <span
                  aria-hidden
                  className="figure mt-0.5 w-5 shrink-0 text-[15px] text-muted-foreground/70"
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
                <div className="order-first w-full text-left sm:order-none sm:w-auto sm:shrink-0 sm:text-right">
                  {action.impact_estimated ? (
                    <>
                      <p className="figure text-[15px]">
                        {rangeAed(action.impact_low_aed, action.impact_high_aed)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        a month in margin
                      </p>
                    </>
                  ) : (
                    <p className="text-[15px] font-semibold text-muted-foreground">
                      No AED estimate
                    </p>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {wasted ? (
          <p className="mt-4 text-xs text-muted-foreground">
            Wasted spend of {aed(wasted.value)} and the action impacts above are two
            different measures. Waste is spend already made on ads that did not clear
            their own discount adjusted breakeven. The actions estimate what changes
            next month, and every one of them is stated in contribution margin, so
            they can be added together. Pausing an ad recovers its contribution
            margin, not its whole spend.
          </p>
        ) : null}
      </section>
    </>
  );
}
