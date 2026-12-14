import { CalendarClock } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { shortDate } from "@/lib/format";
import type { DateBasis, Upcoming } from "@/lib/types";

const BASIS_LABEL: Record<DateBasis, string> = {
  fixed: "Fixed date",
  announced: "Announced",
  moon_sighting: "Expected, moon sighting",
  estimated: "Estimated",
};

const BASIS_STYLE: Record<DateBasis, string> = {
  fixed: "bg-success-bg text-success-fg",
  announced: "bg-muted text-muted-foreground",
  moon_sighting: "bg-warning-bg text-warning-fg",
  estimated: "bg-warning-bg text-warning-fg",
};

/**
 * What is coming, how much lead time is left, and how ready the account is.
 *
 * It carries no AED figure. The account's own history does not show a stable
 * advantage for occasion tagged creative, so attaching money to a season here
 * would be inventing a number. The readiness gap is measured, and that is what
 * this reports.
 */
export function UpcomingCard({ upcoming }: { upcoming: Upcoming }) {
  const next = upcoming.events[0];
  if (!next) return null;

  return (
    <Card className="gap-0 py-0">
      <CardContent className="px-4 py-4">
        <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
          <div className="min-w-0">
            <p className="eyebrow flex items-center gap-1.5">
              <CalendarClock className="size-3.5" aria-hidden />
              Next calendar window
            </p>
            <h2 className="mt-2 text-[17px] font-semibold">
              {next.event} starts in{" "}
              <span className="num">{next.days_until}</span> days
            </h2>
            <p className="mt-1 text-[13px] text-muted-foreground">
              <span className="num">{shortDate(next.start_date)}</span> to{" "}
              <span className="num">{shortDate(next.end_date)}</span>.{" "}
              {next.ready_spend_share_pct < 0.05 ? (
                <>
                  None of the last 30 days of spend sits behind creative tagged for
                  it.
                </>
              ) : (
                <>
                  <span className="num">{next.ready_spend_share_pct}%</span> of the
                  last 30 days of spend sits behind creative tagged for it.
                </>
              )}
            </p>
          </div>
          <span
            className={cn(
              "shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold",
              BASIS_STYLE[next.date_basis],
            )}
            title={next.basis_note}
          >
            {BASIS_LABEL[next.date_basis]}
          </span>
        </div>

        {upcoming.events.length > 1 ? (
          <dl className="mt-3 grid gap-x-6 gap-y-1 border-t pt-3 sm:grid-cols-3">
            {upcoming.events.slice(1).map((e) => (
              <div key={e.event} className="flex items-baseline justify-between gap-2">
                <dt className="truncate text-xs text-muted-foreground">{e.event}</dt>
                <dd className="num shrink-0 text-xs">{e.days_until} days</dd>
              </div>
            ))}
          </dl>
        ) : null}

        {!upcoming.impact_claimable ? (
          <p className="mt-3 border-t pt-3 text-xs leading-relaxed text-muted-foreground">
            No AED figure is attached to this window. {upcoming.no_claim_reason} The
            readiness gap above is measured, not estimated, and it is raised as an
            action on the Action Plan, ranked by lead time rather than by money.
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
