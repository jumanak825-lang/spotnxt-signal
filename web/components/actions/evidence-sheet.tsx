"use client";

import { ExternalLink } from "lucide-react";

import { FatiguePill } from "@/components/pills";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { fatigue, taxonomyLabel } from "@/lib/data";
import {
  aed,
  multiple,
  percent,
  rangeAed,
  shortDate,
  signedPercent,
} from "@/lib/format";
import type { Action } from "@/lib/types";

/** A labelled figure, used throughout the evidence panels. */
function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border px-3 py-2">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="num mt-0.5 text-sm font-medium">{value}</dd>
    </div>
  );
}

function PauseEvidence({ action }: { action: Action }) {
  const ids = new Set(action.affected_ids);
  const ads = fatigue.ads.filter((a) => ids.has(a.ad_id));
  return (
    <div className="space-y-4">
      <div className="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Ad</TableHead>
              <TableHead className="text-right">First 7d CTR</TableHead>
              <TableHead className="text-right">Last 7d CTR</TableHead>
              <TableHead className="text-right">Change</TableHead>
              <TableHead className="text-right">Freq</TableHead>
              <TableHead className="text-right">ROAS 14d</TableHead>
              <TableHead className="text-right">Spend 30d</TableHead>
              <TableHead>Flag</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {ads.map((ad) => (
              <TableRow key={ad.ad_id}>
                <TableCell className="num font-medium">{ad.ad_id}</TableCell>
                <TableCell className="num text-right">
                  {percent(ad.first7_ctr_pct, 2)}
                </TableCell>
                <TableCell className="num text-right">
                  {percent(ad.last7_ctr_pct, 2)}
                </TableCell>
                <TableCell className="num text-right text-danger">
                  {signedPercent(ad.ctr_change_pct, 0)}
                </TableCell>
                <TableCell className="num text-right">
                  {ad.frequency.toFixed(1)}
                </TableCell>
                <TableCell className="num text-right">
                  {multiple(ad.roas_14d)}
                </TableCell>
                <TableCell className="num text-right">{aed(ad.spend_30d)}</TableCell>
                <TableCell>
                  <FatiguePill flag={ad.flag} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <dl className="grid grid-cols-2 gap-2">
        <Fact
          label="On track to spend, next 30 days"
          value={aed(Number(action.evidence.next_30_day_spend_aed ?? 0))}
        />
        <Fact label="Breakeven ROAS" value={multiple(fatigue.breakeven_roas, 1)} />
      </dl>
    </div>
  );
}

function AdsetPairEvidence({ action }: { action: Action }) {
  type Side = {
    adset_id: string;
    roas: number;
    spend_aed: number;
    audience_type: string;
  };
  const source = action.evidence.source as Side;
  const target = action.evidence.target as Side;
  const rows: (Side & { role: string })[] = [
    { ...source, role: "Move budget from" },
    { ...target, role: "Move budget to" },
  ];
  return (
    <div className="space-y-4">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Ad set</TableHead>
            <TableHead>Audience</TableHead>
            <TableHead className="text-right">ROAS, 30 days</TableHead>
            <TableHead className="text-right">Spend, 30 days</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((row) => (
            <TableRow key={String(row.adset_id)}>
              <TableCell>
                <span className="num font-medium">{String(row.adset_id)}</span>
                <span className="ml-2 text-xs text-muted-foreground">
                  {String(row.role)}
                </span>
              </TableCell>
              <TableCell>{taxonomyLabel(String(row.audience_type))}</TableCell>
              <TableCell className="num text-right">
                {multiple(Number(row.roas))}
              </TableCell>
              <TableCell className="num text-right">
                {aed(Number(row.spend_aed))}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <dl className="grid grid-cols-2 gap-2">
        <Fact label="Moved per month" value={aed(Number(action.evidence.moved_aed))} />
        <Fact
          label="ROAS gap"
          value={multiple(Number(target.roas) - Number(source.roas))}
        />
      </dl>
    </div>
  );
}

function DriverEvidence({ action }: { action: Action }) {
  const e = action.evidence as Record<string, number | string>;
  return (
    <dl className="grid grid-cols-2 gap-2">
      <Fact label="Feature" value={taxonomyLabel(String(e.value))} />
      <Fact label="Model SHAP lift" value={`${Number(e.mean_shap).toFixed(2)}x`} />
      <Fact label="Observed ROAS" value={multiple(Number(e.observed_roas))} />
      <Fact label="Account ROAS" value={multiple(Number(e.account_roas))} />
      <Fact label="Lift applied" value={`${Number(e.applied_lift).toFixed(2)}x`} />
      <Fact label="Share of spend" value={percent(Number(e.spend_share_pct), 0)} />
      <Fact label="Ad weeks behind it" value={String(e.ad_weeks)} />
      <Fact label="Test budget" value={aed(Number(e.test_budget_aed))} />
    </dl>
  );
}

function GapEvidence({ action }: { action: Action }) {
  const e = action.evidence as Record<string, unknown>;
  const cell = e.cell as Record<string, number | string | null>;
  return (
    <dl className="grid grid-cols-2 gap-2">
      <Fact label="Offer" value={taxonomyLabel(String(cell.offer_type))} />
      <Fact label="Language" value={taxonomyLabel(String(cell.language))} />
      <Fact
        label="Best performing format"
        value={taxonomyLabel(cell.best_format ? String(cell.best_format) : null)}
      />
      <Fact label="Competitor ads here" value={String(cell.competitor_ads)} />
      <Fact label="Brand ROAS here" value={multiple(Number(cell.brand_roas))} />
      <Fact label="Account ROAS" value={multiple(Number(e.account_roas))} />
      <Fact label="Purchases behind it" value={String(cell.brand_purchases)} />
      <Fact label="Test budget" value={aed(Number(e.test_budget_aed))} />
    </dl>
  );
}

function CalendarEvidence({ action }: { action: Action }) {
  const e = action.evidence as Record<string, string | number | boolean | null>;
  const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(2)}x`;
  return (
    <div className="space-y-4">
      <dl className="grid grid-cols-2 gap-2">
        <Fact label="Event" value={String(e.event)} />
        <Fact label="Days away" value={`${e.days_until} days`} />
        <Fact label="Starts" value={shortDate(String(e.start_date))} />
        <Fact label="Ends" value={shortDate(String(e.end_date))} />
        <Fact label="Window" value={`${e.window_days} days`} />
        <Fact
          label="Spend already tagged for it"
          value={percent(Number(e.ready_share_pct), 0)}
        />
        {action.impact_estimated ? (
          <Fact
            label="ROAS advantage last season"
            value={signed(Number(e.occasion_roas_delta))}
          />
        ) : (
          <Fact
            label={`ROAS advantage across ${e.windows_tested} windows`}
            value={`${signed(Number(e.occasion_advantage_min))} to ${signed(
              Number(e.occasion_advantage_max),
            )}`}
          />
        )}
      </dl>
      {!action.impact_estimated ? (
        <p className="rounded-md border bg-muted px-3 py-2 text-xs leading-relaxed text-muted-foreground">
          No AED figure is attached to this action. The advantage it would be priced
          on changes sign depending on where the peak window is drawn, so it is noise
          in this account. The readiness gap above is measured directly from spend.
        </p>
      ) : null}
      {e.moon_sighting ? (
        <p className="rounded-md border border-warning/30 bg-warning-bg px-3 py-2 text-xs text-warning-fg">
          This date is expected and depends on moon sighting, so it can shift by a day.
        </p>
      ) : null}
      <a
        className="inline-flex items-center gap-1.5 text-xs text-primary underline underline-offset-4"
        href={String(e.source_url)}
        target="_blank"
        rel="noreferrer"
      >
        Calendar source
        <ExternalLink className="size-3" aria-hidden />
      </a>
    </div>
  );
}

function OfferEvidence({ action }: { action: Action }) {
  const e = action.evidence as Record<string, unknown>;
  const deep = e.deep as Record<string, number>;
  const modest = e.modest as Record<string, number>;
  return (
    <div className="space-y-4">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Offer</TableHead>
            <TableHead className="text-right">ROAS</TableHead>
            <TableHead className="text-right">Spend, 90 days</TableHead>
            <TableHead className="text-right">Breakeven</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          <TableRow>
            <TableCell>{deep.avg_discount_pct}% off</TableCell>
            <TableCell className="num text-right">{multiple(deep.roas)}</TableCell>
            <TableCell className="num text-right">{aed(deep.spend_aed)}</TableCell>
            <TableCell className="num text-right text-danger">
              {multiple(deep.breakeven_roas)}
            </TableCell>
          </TableRow>
          <TableRow>
            <TableCell>{modest.avg_discount_pct}% off plus a gift</TableCell>
            <TableCell className="num text-right">{multiple(modest.roas)}</TableCell>
            <TableCell className="num text-right">{aed(modest.spend_aed)}</TableCell>
            <TableCell className="num text-right">
              {multiple(fatigue.breakeven_roas, 1)}
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
      <p className="text-[13px] leading-relaxed text-muted-foreground">
        Cost of goods stays at half the full price whatever the discount, so a deeper
        cut shrinks contribution margin faster than it lifts volume. At{" "}
        {deep.avg_discount_pct}% off, margin falls to {percent(deep.margin_pct, 0)} and
        the ad has to return {multiple(deep.breakeven_roas)} just to break even.
      </p>
    </div>
  );
}

export function EvidenceSheet({
  action,
  open,
  onOpenChange,
}: {
  action: Action | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  if (!action) return null;
  const kind = action.evidence.kind;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-full gap-0 overflow-y-auto sm:max-w-2xl">
        <SheetHeader className="border-b">
          <SheetTitle className="text-base">{action.title}</SheetTitle>
          <SheetDescription className="text-[13px]">{action.reason}</SheetDescription>
        </SheetHeader>

        <div className="space-y-5 px-4 py-4">
          <dl className="grid grid-cols-2 gap-2">
            <Fact
              label="Expected impact, per month"
              value={rangeAed(action.impact_low_aed, action.impact_high_aed)}
            />
            <Fact
              label="Confidence"
              value={`${action.confidence[0].toUpperCase()}${action.confidence.slice(1)}`}
            />
          </dl>

          <section>
            <h3 className="mb-2 text-[13px] font-semibold">The evidence</h3>
            {kind === "fatigue_table" ? <PauseEvidence action={action} /> : null}
            {kind === "adset_pair" ? <AdsetPairEvidence action={action} /> : null}
            {kind === "driver" ? <DriverEvidence action={action} /> : null}
            {kind === "gap_cell" ? <GapEvidence action={action} /> : null}
            {kind === "calendar_event" ? <CalendarEvidence action={action} /> : null}
            {kind === "offer_comparison" ? <OfferEvidence action={action} /> : null}
          </section>

          <section>
            <h3 className="mb-1.5 text-[13px] font-semibold">How the figure is built</h3>
            <p className="rounded-md border bg-muted px-3 py-2 text-[13px] leading-relaxed text-muted-foreground">
              {action.evidence.formula}
            </p>
          </section>

          <section>
            <h3 className="mb-1.5 text-[13px] font-semibold">Why this confidence</h3>
            <p className="text-[13px] leading-relaxed text-muted-foreground">
              {action.confidence_reason}
            </p>
          </section>
        </div>
      </SheetContent>
    </Sheet>
  );
}
