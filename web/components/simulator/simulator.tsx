"use client";

import { ArrowRight, ChevronDown, RotateCcw } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { useActionStatus } from "@/components/actions/use-action-status";
import { ConfidencePill, TypeTag } from "@/components/pills";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { actions as actionsData } from "@/lib/data";
import { aed, count, multiple, rangeAed } from "@/lib/format";
import {
  baseline,
  simulate,
  PIPELINE_MOVE_CAP_PCT,
  type SimResult,
} from "@/lib/simulate";
import { cn } from "@/lib/utils";

const BASE = baseline();
// Only actions with an AED estimate can be simulated. The one the data cannot
// price is named under the list instead of sitting there as a toggle that
// changes nothing.
const SIMULATABLE = actionsData.actions.filter((a) => a.impact_estimated);
const UNPRICED = actionsData.actions.filter((a) => !a.impact_estimated);

type MetricRow = {
  label: string;
  before: string;
  after: string;
  changed: boolean;
  better: boolean | null;
  note: string;
};

function metricRows(sim: SimResult): MetricRow[] {
  const a = sim.after;
  const moved = sim.selected.length > 0;

  return [
    {
      label: "Monthly revenue",
      before: aed(BASE.revenue),
      after: aed(a.revenue),
      changed: Math.round(a.revenue) !== Math.round(BASE.revenue),
      better: a.revenue > BASE.revenue,
      note: "Only the actions that add revenue move this. Margin savings protect profit instead.",
    },
    {
      label: "ROAS",
      before: multiple(BASE.roas),
      after: multiple(a.roas),
      changed: a.roas.toFixed(2) !== BASE.roas.toFixed(2),
      better: a.roas > BASE.roas,
      note: "Revenue over spend, with spend held flat.",
    },
    {
      label: "Cost per purchase",
      before: aed(BASE.cpa),
      after: aed(a.cpa),
      changed: Math.round(a.cpa) !== Math.round(BASE.cpa),
      better: a.cpa < BASE.cpa,
      note: `Same spend over more purchases, at the current average order value of ${aed(BASE.aov)}.`,
    },
    {
      label: "New customers",
      before: count(Math.round(BASE.newCustomers)),
      after: count(Math.round(a.newCustomers)),
      changed: Math.round(a.newCustomers) !== Math.round(BASE.newCustomers),
      better: a.newCustomers > BASE.newCustomers,
      note: `Added purchases at the current new customer share of ${Math.round(BASE.newCustomerRate * 100)}%.`,
    },
    {
      label: "Wasted spend",
      before: aed(BASE.wastedSpend),
      after: aed(a.wastedSpend),
      changed: Math.round(a.wastedSpend) !== Math.round(BASE.wastedSpend),
      better: a.wastedSpend < BASE.wastedSpend,
      note: "Falls only when a pause action takes those ads out of the account.",
    },
    {
      label: "Monthly spend",
      before: aed(BASE.spend),
      after: aed(a.spend),
      changed: false,
      better: null,
      note: moved
        ? "Flat on purpose. Every action moves budget rather than asking for more."
        : "Flat on purpose. Every action moves budget rather than asking for more.",
    },
  ];
}

export function Simulator() {
  const { status, ready } = useActionStatus();
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [cap, setCap] = useState(PIPELINE_MOVE_CAP_PCT);
  const [touched, setTouched] = useState(false);

  // Start from whatever was accepted on the Action Plan, until the user picks
  // here. After that this page keeps its own selection.
  useEffect(() => {
    if (!ready || touched) return;
    const accepted = actionsData.actions
      .filter((a) => status[a.id] === "accepted")
      .map((a) => a.id);
    setSelected(new Set(accepted));
  }, [ready, status, touched]);

  const sim = useMemo(() => simulate(selected, cap), [selected, cap]);
  const rows = useMemo(() => metricRows(sim), [sim]);

  function toggle(id: string) {
    setTouched(true);
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  const hasBudgetMove = sim.selected.some((a) => a.type === "shift_budget");

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_380px]">
      {/* Left: what to apply. */}
      <div className="space-y-4">
        <Card className="py-0">
          <CardContent className="px-4 py-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-[15px] font-semibold">Actions to apply</h2>
                <p className="num mt-0.5 text-[13px] text-muted-foreground">
                  {count(sim.selected.length)} of {count(SIMULATABLE.length)} selected
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setTouched(true);
                    setSelected(new Set(SIMULATABLE.map((a) => a.id)));
                  }}
                >
                  Select all
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setTouched(true);
                    setSelected(new Set());
                  }}
                >
                  <RotateCcw className="size-4" />
                  Clear
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <ul className="space-y-2">
          {SIMULATABLE.map((action) => {
            const on = selected.has(action.id);
            const row = sim.scaled.find((s) => s.action.id === action.id);
            const shown = row ? row.point : action.impact_point_aed;
            return (
              <li key={action.id}>
                <Card className={cn("py-0 transition-colors", on && "border-primary/50")}>
                  <CardContent className="flex items-start gap-3 px-4 py-3">
                    <Switch
                      id={`sim-${action.id}`}
                      checked={on}
                      onCheckedChange={() => toggle(action.id)}
                      className="mt-0.5"
                      aria-label={`Apply: ${action.title}`}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <TypeTag label={action.type_label} />
                        <ConfidencePill
                          confidence={action.confidence}
                          reason={action.confidence_reason}
                        />
                      </div>
                      <label
                        htmlFor={`sim-${action.id}`}
                        className="mt-1.5 block cursor-pointer text-sm font-medium"
                      >
                        {action.title}
                      </label>
                      <p className="mt-0.5 text-[13px] text-muted-foreground">
                        {action.reason}
                      </p>
                    </div>
                    <div className="shrink-0 text-right">
                      <p
                        className={cn(
                          "figure text-sm",
                          on ? "text-foreground" : "text-muted-foreground",
                        )}
                      >
                        {aed(shown)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {action.metric === "saving" ? "margin saved" : "margin on new revenue"}
                      </p>
                    </div>
                  </CardContent>
                </Card>
              </li>
            );
          })}
        </ul>
        {UNPRICED.length > 0 && (
          <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
            {UNPRICED.length === 1
              ? "One action is not shown here: "
              : `${UNPRICED.length} actions are not shown here: `}
            {UNPRICED.map((a) => a.title).join(", ")}. The gap behind it is measured,
            but this account&apos;s data cannot price the payoff, so it would move
            nothing in the projection.
          </p>
        )}
      </div>

      {/* Right: what it adds up to. */}
      <div className="space-y-4 lg:sticky lg:top-4 lg:self-start">
        <Card className="py-0">
          <CardContent className="px-4 py-4">
            <p className="text-xs text-muted-foreground">Monthly impact</p>
            <p className="figure mt-1 text-[30px] leading-none">
              {aed(sim.impactPoint)}
            </p>
            <p className="num mt-1.5 text-[13px] text-muted-foreground">
              {sim.selected.length === 0
                ? "Select an action to see its effect."
                : `Range ${rangeAed(sim.impactLow, sim.impactHigh)}`}
            </p>
            {sim.selected.length > 0 ? (
              <dl className="mt-3 space-y-1 border-t pt-3 text-[13px]">
                <div className="flex justify-between gap-3">
                  <dt className="text-muted-foreground">Margin from growth</dt>
                  <dd className="num">{aed(sim.marginFromGrowth)}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-muted-foreground">Margin saved</dt>
                  <dd className="num">{aed(sim.marginFromSaving)}</dd>
                </div>
                <div className="flex justify-between gap-3 border-t pt-1 text-muted-foreground">
                  <dt>Gross revenue moved</dt>
                  <dd className="num">{aed(sim.grossRevenueImpact)}</dd>
                </div>
              </dl>
            ) : null}
          </CardContent>
        </Card>

        <Card className="py-0">
          <CardContent className="px-4 py-4">
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-[13px] font-medium">Budget move cap</span>
              <span className="num text-[13px]">{cap}% of the source ad set</span>
            </div>
            <Slider
              thumbLabel="Budget move cap, percent of the source ad set"
              className="mt-3"
              value={[cap]}
              min={0}
              max={20}
              step={1}
              onValueChange={([v]) => setCap(v)}
            />
            <p className="mt-2 text-xs text-muted-foreground">
              Capped at 20%, because a larger move in one step pushes an ad set back
              into learning and the measured ROAS stops holding.{" "}
              {hasBudgetMove
                ? "This scales the budget shift actions only."
                : "Select a budget shift action to see this take effect."}
            </p>
          </CardContent>
        </Card>

        <Card className="py-0">
          <CardContent className="px-4 py-4">
            <h2 className="text-[15px] font-semibold">Next month, before and after</h2>
            <p className="mt-0.5 text-[13px] text-muted-foreground">
              Against the last {BASE.days} days.
            </p>
            <dl className="mt-3 divide-y">
              {rows.map((r) => (
                <div key={r.label} className="py-2 first:pt-0 last:pb-0">
                  <div className="flex items-baseline justify-between gap-3">
                    <dt className="text-[13px] text-muted-foreground">{r.label}</dt>
                    <dd className="num flex shrink-0 items-center gap-1.5 text-[13px]">
                      <span className={cn(r.changed && "text-muted-foreground")}>
                        {r.before}
                      </span>
                      {r.changed ? (
                        <>
                          <ArrowRight
                            className="size-3 text-muted-foreground"
                            aria-label="becomes"
                          />
                          <span
                            className={cn(
                              "font-medium",
                              r.better === true && "text-success-fg",
                              r.better === false && "text-danger-fg",
                            )}
                          >
                            {r.after}
                          </span>
                        </>
                      ) : null}
                    </dd>
                  </div>
                </div>
              ))}
            </dl>
          </CardContent>
        </Card>

        <Collapsible>
          <Card className="py-0">
            <CollapsibleTrigger className="group flex w-full items-center justify-between gap-3 px-4 py-3 text-left focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
              <span className="text-[13px] font-medium">How this is calculated</span>
              <ChevronDown className="size-4 shrink-0 text-muted-foreground transition-transform group-data-[state=open]:rotate-180" />
            </CollapsibleTrigger>
            <CollapsibleContent>
              <CardContent className="space-y-2 border-t px-4 py-3 text-[13px] text-muted-foreground">
                <p>
                  The headline figure is the sum of the selected actions&apos; own
                  estimates, so it always matches the Action Plan. Nothing is
                  recalculated here.
                </p>
                <p>
                  Every action is stated in contribution margin a month, which is why
                  they can be added. An action that grows revenue is converted at the
                  margin that revenue earns after its discount, so AED 1,000 of new
                  revenue on ads running 15% off counts as about AED 410, not AED
                  1,000. Revenue and margin saved are different units and are never
                  summed.
                </p>
                <p>
                  Spend is held flat: every action moves budget or frees it by pausing,
                  so none of them asks for more money. That is why ROAS and cost per
                  purchase improve without spend changing.
                </p>
                <p>
                  Added purchases are added gross revenue divided by the current average
                  order value of {aed(BASE.aov)}, and new customers follow at the
                  current share of {Math.round(BASE.newCustomerRate * 100)}%. Both are
                  assumptions, not measurements.
                </p>
                <p>
                  Budget moves are linear in the amount moved, so the cap slider scales
                  those actions in proportion. The pipeline sized them at{" "}
                  {PIPELINE_MOVE_CAP_PCT}%.
                </p>
                {rows.map((r) => (
                  <p key={r.label}>
                    <span className="font-medium text-foreground">{r.label}:</span>{" "}
                    {r.note}
                  </p>
                ))}
              </CardContent>
            </CollapsibleContent>
          </Card>
        </Collapsible>
      </div>
    </div>
  );
}
