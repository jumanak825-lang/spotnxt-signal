import type { Metadata } from "next";

import { ChartCard } from "@/components/chart-card";
import { CompetitorExplorer } from "@/components/competitors/competitor-explorer";
import { CompetitorSourceBadge } from "@/components/data-badges";
import { GapMatrix } from "@/components/gap-matrix";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { competitors, gaps, taxonomyLabel } from "@/lib/data";
import { count, multiple } from "@/lib/format";

export const metadata: Metadata = {
  title: "Competitor Radar",
};

export default function CompetitorsPage() {
  const topGap = gaps.top_gaps[0];
  const topCrowded = gaps.top_crowded[0];

  return (
    <>
      <PageHeader
        title="Competitor Radar"
        description="What other UAE brands are running right now, and where the brand's own results point to a corner of the market that nobody has filled."
        actions={<CompetitorSourceBadge />}
      />

      <div className="space-y-4">
        <Card className="border-l-2 border-l-primary py-0">
          <CardContent className="px-4 py-4">
            <p className="text-[15px] leading-relaxed">
              {topGap ? (
                <>
                  {taxonomyLabel(topGap.offer_type)} offers in{" "}
                  {taxonomyLabel(topGap.language)} are the clearest gap:{" "}
                  {count(topGap.competitor_ads)} competitor ads from{" "}
                  {count(topGap.competitor_brands)}{" "}
                  {topGap.competitor_brands === 1 ? "brand" : "brands"} occupy it,
                  out of {count(competitors.total_ads)} ads across{" "}
                  {count(competitors.brand_count)} brands in the set. The brand earns{" "}
                  {topGap.brand_roas === null
                    ? "above its median"
                    : `${multiple(topGap.brand_roas)}`}{" "}
                  there.
                </>
              ) : (
                <>No corner of the offer by language grid is clearly open right now.</>
              )}{" "}
              {topCrowded ? (
                <>
                  {taxonomyLabel(topCrowded.offer_type)} in{" "}
                  {taxonomyLabel(topCrowded.language)} is the most crowded, at{" "}
                  {count(topCrowded.competitor_ads)} ads,{" "}
                  {count(topCrowded.competitor_long_running)} of them running 30 days
                  or more.
                </>
              ) : null}
            </p>
            <p className="mt-2 text-[13px] text-muted-foreground">
              Competitor ads carry no spend or revenue, so nothing here is a
              performance figure for another brand. The only signals used are how
              long an ad has run, what it says, and how many of them there are.
            </p>
          </CardContent>
        </Card>

        <CompetitorExplorer proxyNote={competitors.proxy_note} />

        <ChartCard
          title="Where the market is open"
          conclusion="Competitor presence against the brand's own prospecting ROAS, by offer and language."
          simulated
          caveat={gaps.note}
        >
          <GapMatrix gaps={gaps} />
        </ChartCard>
      </div>
    </>
  );
}
