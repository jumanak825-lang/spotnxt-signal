import type { Metadata } from "next";

import { ShapChart } from "@/components/charts/shap-chart";
import { ChartCard } from "@/components/chart-card";
import { SimulatedBadge } from "@/components/data-badges";
import { FatigueTable } from "@/components/fatigue-table";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { drivers, fatigue } from "@/lib/data";
import { count, multiple, shortDate } from "@/lib/format";

export const metadata: Metadata = {
  title: "Creative Intelligence",
};

/** Model quality, stated plainly rather than framed as a selling point. */
function ModelCard() {
  const m = drivers.model;
  const improvement = ((m.baseline_mae - m.mae) / m.baseline_mae) * 100;

  const stats: { label: string; value: string; note: string }[] = [
    {
      label: "Holdout R squared",
      value: m.r2.toFixed(2),
      note: `Tested on ${count(m.rows_test)} ad weeks from ${shortDate(m.test_start)} onwards, never used in training.`,
    },
    {
      label: "Holdout MAE",
      value: `${m.mae.toFixed(2)} ROAS`,
      note: `Against ${m.baseline_mae.toFixed(2)} for predicting the account average every time, so ${improvement.toFixed(0)}% better than that baseline.`,
    },
    {
      label: "Training rows",
      value: count(m.rows_train),
      note: `One row per ad per week to ${shortDate(m.train_end)}, ${m.features_encoded} encoded features.`,
    },
    {
      label: "Mean ROAS in the data",
      value: multiple(m.mean_roas),
      note: "The level each effect below is measured against.",
    },
  ];

  return (
    <Card className="py-0">
      <CardContent className="grid gap-x-6 gap-y-4 px-4 py-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label}>
            <p className="text-xs text-muted-foreground">{s.label}</p>
            <p className="figure mt-1 text-xl">{s.value}</p>
            <p className="mt-1 text-xs leading-snug text-muted-foreground">{s.note}</p>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export default function CreativePage() {
  const m = drivers.model;
  const top = drivers.features.filter((f) => f.direction === "positive").slice(0, 3);

  return (
    <>
      <PageHeader
        title="Creative Intelligence"
        description="What the brand's own results say about which creative choices earn their spend, and which ads have stopped earning theirs."
        actions={<SimulatedBadge />}
      />

      <div className="space-y-4">
        <Card className="border-l-2 border-l-primary py-0">
          <CardContent className="px-4 py-4">
            <p className="text-[15px] leading-relaxed">{drivers.conclusion}</p>
            <p className="mt-2 text-[13px] text-muted-foreground">
              The driver model ({m.algorithm}) predicts each ad&apos;s next 7 day
              ROAS from its creative and media attributes alone. SHAP then splits each prediction
              into the contribution of every attribute, so the chart below reads as
              &quot;this attribute moved predicted ROAS by this much&quot;, after the
              others are accounted for. It is association in one account&apos;s data,
              not a controlled test.
            </p>
          </CardContent>
        </Card>

        <ModelCard />

        <ChartCard
          title="What moves predicted ROAS"
          conclusion={
            top.length > 0
              ? `${top[0].label} is the strongest lift in the model, at ${top[0].mean_shap >= 0 ? "+" : ""}${top[0].mean_shap.toFixed(2)} ROAS on average.`
              : "No attribute separates from the account average."
          }
          simulated
          caveat={`Mean SHAP value per attribute, top ${drivers.features.length} of ${drivers.all_features.length} by absolute effect. Hover a bar for its observed ROAS, share of spend and sample size. Positive effects are teal, negative grey, and the figure is printed on each bar, so the direction never depends on colour alone.`}
        >
          <ShapChart features={drivers.features} />
        </ChartCard>

        <ChartCard
          title="Ad fatigue"
          conclusion={`${fatigue.counts.fatigued} ${fatigue.counts.fatigued === 1 ? "ad is" : "ads are"} fatigued and ${fatigue.counts.watch} ${fatigue.counts.watch === 1 ? "is" : "are"} worth watching, out of ${fatigue.ads.length} that ran in the last 14 days.`}
          simulated
        >
          <FatigueTable ads={fatigue.ads} thresholds={fatigue.thresholds} />
        </ChartCard>
      </div>
    </>
  );
}
