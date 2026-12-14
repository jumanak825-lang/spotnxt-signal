"use client";

import { Check, RotateCcw, Search, X } from "lucide-react";
import { useMemo, useState } from "react";

import { EvidenceSheet } from "@/components/actions/evidence-sheet";
import { EmptyState } from "@/components/chart-card";
import { ConfidencePill, TypeTag } from "@/components/pills";
import { useActionStatus, type ActionStatus } from "@/components/actions/use-action-status";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";
import { aed, rangeAed } from "@/lib/format";
import type { Action, Actions, Confidence } from "@/lib/types";

const STATUS_STYLE: Record<Exclude<ActionStatus, "open">, string> = {
  accepted: "border-success/40 bg-success-bg/40",
  dismissed: "opacity-55",
};

export function ActionList({ data }: { data: Actions }) {
  const { status, setStatus, reset, ready } = useActionStatus();
  const [typeFilter, setTypeFilter] = useState<string>("all");
  const [confidenceFilter, setConfidenceFilter] = useState<string>("all");
  const [evidenceFor, setEvidenceFor] = useState<Action | null>(null);

  const visible = useMemo(
    () =>
      data.actions.filter(
        (a) =>
          (typeFilter === "all" || a.type === typeFilter) &&
          (confidenceFilter === "all" || a.confidence === confidenceFilter),
      ),
    [data.actions, typeFilter, confidenceFilter],
  );

  // "At stake" counts the actions still on the table: anything dismissed is
  // off it, and anything accepted is already committed to.
  const openActions = visible.filter((a) => (status[a.id] ?? "open") === "open");
  // An action the data cannot price is still on the table, but it adds nothing
  // to the range, so it is counted separately rather than summed as a zero.
  const pricedOpen = openActions.filter((a) => a.impact_estimated);
  const unpricedOpen = openActions.length - pricedOpen.length;
  const atStakeLow = pricedOpen.reduce((s, a) => s + a.impact_low_aed, 0);
  const atStakeHigh = pricedOpen.reduce((s, a) => s + a.impact_high_aed, 0);
  const acceptedCount = data.actions.filter((a) => status[a.id] === "accepted").length;
  const dismissedCount = data.actions.filter((a) => status[a.id] === "dismissed").length;

  const typesInData = Array.from(new Set(data.actions.map((a) => a.type)));

  return (
    <>
      <Card className="mb-4 gap-0 py-0">
        <CardContent className="flex flex-wrap items-center justify-between gap-4 px-4 py-3.5">
          <div>
            <p className="text-[13px] text-muted-foreground">
              Contribution margin at stake
            </p>
            <p className="figure mt-1 text-[26px] leading-none">
              {rangeAed(atStakeLow, atStakeHigh)}
            </p>
            <p className="mt-0.5 text-xs text-muted-foreground">
              a month across {pricedOpen.length} open{" "}
              {pricedOpen.length === 1 ? "action" : "actions"}
              {unpricedOpen === 1
                ? ", plus one the data cannot price"
                : unpricedOpen > 1
                  ? `, plus ${unpricedOpen} the data cannot price`
                  : ""}
              {acceptedCount > 0 ? `, ${acceptedCount} accepted` : ""}
              {dismissedCount > 0 ? `, ${dismissedCount} dismissed` : ""}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Select value={typeFilter} onValueChange={setTypeFilter}>
              <SelectTrigger size="sm" className="w-[180px]" aria-label="Filter by type">
                <SelectValue placeholder="All types" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All types</SelectItem>
                {typesInData.map((t) => (
                  <SelectItem key={t} value={t}>
                    {data.actions.find((a) => a.type === t)?.type_label ?? t}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select value={confidenceFilter} onValueChange={setConfidenceFilter}>
              <SelectTrigger
                size="sm"
                className="w-[170px]"
                aria-label="Filter by confidence"
              >
                <SelectValue placeholder="All confidence" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All confidence</SelectItem>
                {(["high", "medium", "low"] as Confidence[]).map((c) => (
                  <SelectItem key={c} value={c}>
                    {c[0].toUpperCase() + c.slice(1)} confidence
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {acceptedCount + dismissedCount > 0 ? (
              <Button variant="ghost" size="sm" onClick={reset}>
                <RotateCcw className="size-4" aria-hidden />
                Reset
              </Button>
            ) : null}
          </div>
        </CardContent>
      </Card>

      {visible.length === 0 ? (
        <EmptyState
          icon={Search}
          title="No actions match these filters"
          description="Widen the type or confidence filter to see the rest of the queue."
        />
      ) : (
        <ol className="grid gap-3">
          {visible.map((action) => {
            const state = status[action.id] ?? "open";
            return (
              <li key={action.id}>
                <Card
                  className={cn(
                    "gap-0 py-0 transition-colors",
                    state !== "open" ? STATUS_STYLE[state] : "",
                  )}
                >
                  <CardContent className="px-4 py-3.5">
                    <div className="flex flex-wrap items-start gap-x-4 gap-y-3">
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
                          {state === "accepted" ? (
                            <span className="inline-flex items-center gap-1 rounded-md border border-success/30 bg-success-bg px-1.5 py-0.5 text-xs font-medium text-success-fg">
                              <Check className="size-3" aria-hidden />
                              Accepted
                            </span>
                          ) : null}
                          {state === "dismissed" ? (
                            <span className="inline-flex items-center gap-1 rounded-md border bg-muted px-1.5 py-0.5 text-xs font-medium text-muted-foreground">
                              <X className="size-3" aria-hidden />
                              Dismissed
                            </span>
                          ) : null}
                        </div>

                        <h3 className="mt-1.5 text-sm font-medium">{action.title}</h3>
                        <p className="mt-1 text-[13px] leading-relaxed text-muted-foreground">
                          {action.reason}
                        </p>

                        <div className="mt-2.5 flex flex-wrap items-center gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setEvidenceFor(action)}
                          >
                            View evidence
                          </Button>
                          <Button
                            variant={state === "accepted" ? "secondary" : "default"}
                            size="sm"
                            disabled={!ready}
                            onClick={() =>
                              setStatus(
                                action.id,
                                state === "accepted" ? "open" : "accepted",
                              )
                            }
                          >
                            <Check className="size-4" aria-hidden />
                            {state === "accepted" ? "Undo accept" : "Accept"}
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={!ready}
                            onClick={() =>
                              setStatus(
                                action.id,
                                state === "dismissed" ? "open" : "dismissed",
                              )
                            }
                          >
                            <X className="size-4" aria-hidden />
                            {state === "dismissed" ? "Undo dismiss" : "Dismiss"}
                          </Button>
                        </div>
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
                            <p className="num mt-1 text-xs text-muted-foreground">
                              point {aed(action.impact_point_aed)}
                            </p>
                          </>
                        ) : (
                          <>
                            <p className="text-[15px] font-semibold text-muted-foreground">
                              No AED estimate
                            </p>
                            <p className="max-w-[30ch] text-xs text-muted-foreground sm:ml-auto">
                              The gap is measured, the payoff is not
                            </p>
                          </>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </li>
            );
          })}
        </ol>
      )}

      <EvidenceSheet
        action={evidenceFor}
        open={evidenceFor !== null}
        onOpenChange={(open) => {
          if (!open) setEvidenceFor(null);
        }}
      />
    </>
  );
}
