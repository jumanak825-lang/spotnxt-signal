import type { Metadata } from "next";

import { ChartCard } from "@/components/chart-card";
import { LoopDiagram } from "@/components/loop-diagram";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { meta } from "@/lib/data";
import { count, shortDate } from "@/lib/format";
import type { DataStatus } from "@/lib/types";

export const metadata: Metadata = {
  title: "Architecture",
};

const STATUS_LABEL: Record<DataStatus, string> = {
  real: "Real",
  simulated: "Simulated",
  roadmap: "Roadmap",
};

const STATUS_STYLE: Record<DataStatus, string> = {
  real: "border-success/30 bg-success-bg text-success-fg",
  simulated: "border-warning/30 bg-warning-bg text-warning-fg",
  roadmap: "border-border bg-muted text-muted-foreground",
};

export default function ArchitecturePage() {
  return (
    <>
      <PageHeader
        title="Architecture"
        description="How the data gets from four sources to a ranked action, what is real in this prototype, what is simulated, and what it would take to run it for a live account."
      />

      <div className="space-y-4">
        <ChartCard
          title="The loop"
          conclusion="Collect, structure, detect, recommend, learn. The last step is what separates this from a dashboard."
        >
          <LoopDiagram />
        </ChartCard>

        <ChartCard
          title="Data sources"
          conclusion="Two layers are real: the UAE retail and religious calendar, and the competitor ads when a collected CSV is present. Everything from the brand's own account is simulated, because that needs an ad account, and it is labelled wherever it appears."
        >
          <div className="overflow-x-auto rounded-md border">
            <Table className="min-w-[1000px]">
              <TableHeader>
                <TableRow>
                  <TableHead className="h-10 text-xs">Layer</TableHead>
                  <TableHead className="h-10 text-xs">Source</TableHead>
                  <TableHead className="h-10 text-xs">In this prototype</TableHead>
                  <TableHead className="h-10 text-xs">What it gives</TableHead>
                  <TableHead className="h-10 text-xs">What it will not give</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {meta.data_sources.map((s) => (
                  <TableRow key={s.layer} className="align-top">
                    <TableCell className="py-2.5 text-[13px] font-medium">
                      {s.layer}
                    </TableCell>
                    <TableCell className="py-2.5 text-[13px]">{s.source}</TableCell>
                    <TableCell className="py-2.5">
                      <Badge
                        variant="outline"
                        className={`${STATUS_STYLE[s.status]} text-xs font-medium`}
                      >
                        {STATUS_LABEL[s.status]}
                      </Badge>
                    </TableCell>
                    <TableCell className="w-[220px] py-2.5 text-[13px] whitespace-normal text-muted-foreground">
                      {s.gives}
                    </TableCell>
                    <TableCell className="w-[340px] py-2.5 text-[13px] whitespace-normal text-muted-foreground">
                      {s.limit}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </ChartCard>

        <div className="grid gap-4 lg:grid-cols-2">
          <ChartCard
            title="Assumptions"
            conclusion="Every number in the app rests on these. They are starting points, set in one place in the pipeline, not industry facts."
          >
            <dl className="divide-y">
              {meta.assumptions.map((a) => (
                <div key={a.key} className="py-2 first:pt-0 last:pb-0">
                  <div className="flex items-baseline justify-between gap-3">
                    <dt className="text-[13px] font-medium">{a.label}</dt>
                    <dd className="num shrink-0 text-[13px]">{a.value}</dd>
                  </div>
                  <p className="mt-0.5 text-xs text-muted-foreground">{a.note}</p>
                </div>
              ))}
            </dl>
          </ChartCard>

          <div className="space-y-4">
            <ChartCard
              title="Limits"
              conclusion="What this prototype cannot tell you, stated before anyone has to find out."
            >
              <ul className="space-y-2">
                {meta.limits.map((limit) => (
                  <li key={limit} className="flex gap-2 text-[13px]">
                    <span
                      className="mt-1.5 size-1 shrink-0 rounded-full bg-muted-foreground"
                      aria-hidden
                    />
                    <span className="text-muted-foreground">{limit}</span>
                  </li>
                ))}
              </ul>
            </ChartCard>

            <ChartCard
              title="Path to production"
              conclusion="What changes when this runs against a live account rather than a generated one."
            >
              <ol className="space-y-2">
                {meta.production_path.map((step, i) => (
                  <li key={step} className="flex gap-2.5 text-[13px]">
                    <span className="num mt-0.5 flex size-4 shrink-0 items-center justify-center rounded-xs border text-[10px] text-muted-foreground">
                      {i + 1}
                    </span>
                    <span className="text-muted-foreground">{step}</span>
                  </li>
                ))}
              </ol>
            </ChartCard>
          </div>
        </div>

        <Card className="py-0">
          <CardContent className="px-4 py-3">
            <p className="num text-xs text-muted-foreground">
              Generated {shortDate(meta.generated_at.slice(0, 10))} with seed{" "}
              {meta.seed}. {count(meta.counts.ads)} ads across{" "}
              {count(meta.counts.adsets)} ad sets and {count(meta.counts.campaigns)}{" "}
              campaigns, {count(meta.counts.ad_days)} ad days from{" "}
              {shortDate(meta.period.start)} to {shortDate(meta.period.end)}.{" "}
              {count(meta.competitor_ads)} competitor ads from{" "}
              {count(meta.competitor_brands)} brands, {meta.competitor_source}.
            </p>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
