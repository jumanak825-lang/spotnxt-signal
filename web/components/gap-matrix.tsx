"use client";

import { useState } from "react";

import { taxonomyLabel } from "@/lib/data";
import { aed, count, multiple, signedMultiple } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { GapGridCell, GapLabel, Gaps } from "@/lib/types";

const LABEL_TEXT: Record<GapLabel, string> = {
  gap: "Gap",
  proven_crowded: "Proven, crowded",
  active: "Active",
  untested: "Untested",
  empty: "Nobody there",
};

const LABEL_HELP: Record<GapLabel, string> = {
  gap: "Few competitor ads and the brand earns above its own median here.",
  proven_crowded: "Many competitor ads, several running 30 days or more.",
  active: "The brand already spends here and competitors are present.",
  untested: "The brand has too little spend here to judge.",
  empty: "No competitor ads and no brand spend.",
};

/** Status colours, so the cell state never rests on a colour ramp. */
const LABEL_STYLE: Record<GapLabel, string> = {
  gap: "border-success/35 bg-success-bg text-success-fg",
  proven_crowded: "border-warning/35 bg-warning-bg text-warning-fg",
  active: "border-border bg-muted text-foreground",
  untested: "border-dashed border-border bg-card text-muted-foreground",
  empty: "border-dashed border-border bg-card text-muted-foreground",
};

export function GapMatrix({ gaps }: { gaps: Gaps }) {
  const [open, setOpen] = useState<string | null>(null);

  const cell = (offer: string, language: string) =>
    gaps.grid.find((g) => g.offer_type === offer && g.language === language);

  const CellButton = ({
    c,
    id,
    label,
  }: {
    c: GapGridCell;
    id: string;
    label?: string;
  }) => {
    const isOpen = open === id;
    return (
      <button
        type="button"
        onClick={() => setOpen(isOpen ? null : id)}
        aria-expanded={isOpen}
        className={cn(
          "w-full rounded-md border px-2 py-1.5 text-left transition-colors focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
          LABEL_STYLE[c.label],
          isOpen && "ring-2 ring-ring",
        )}
      >
        {label ? (
          <span className="mb-0.5 block text-[13px] font-medium">{label}</span>
        ) : null}
        <span className="block text-[11px] font-medium">{LABEL_TEXT[c.label]}</span>
        <span className="num mt-0.5 block text-[13px]">
          {count(c.competitor_ads)} ads
        </span>
        <span className="num block text-[11px] opacity-80">
          {c.brand_has_data && c.brand_roas !== null
            ? `${multiple(c.brand_roas)} brand`
            : "no brand data"}
        </span>
      </button>
    );
  };

  return (
    <div>
      {/* Phones get the grid stacked by language. The matrix needs 560px to
          hold three columns, and the third column carries the headline gap,
          so on a narrow screen it was reachable only by scrolling sideways. */}
      <div className="space-y-4 sm:hidden">
        {gaps.languages.map((lang) => (
          <section key={lang}>
            <h3 className="eyebrow mb-1.5">{taxonomyLabel(lang)}</h3>
            <div className="grid grid-cols-2 gap-1.5">
              {gaps.offer_types.map((offer) => {
                const c = cell(offer, lang);
                if (!c) return null;
                return (
                  <CellButton
                    key={offer}
                    c={c}
                    id={`${offer}:${lang}`}
                    label={taxonomyLabel(offer)}
                  />
                );
              })}
            </div>
          </section>
        ))}
      </div>

      <div className="hidden overflow-x-auto sm:block">
        <table className="w-full min-w-[560px] border-separate border-spacing-1">
          <thead>
            <tr>
              <th className="w-36 px-1 pb-1 text-left text-xs font-medium text-muted-foreground">
                Offer by language
              </th>
              {gaps.languages.map((lang) => (
                <th
                  key={lang}
                  className="px-1 pb-1 text-left text-xs font-medium text-muted-foreground"
                >
                  {taxonomyLabel(lang)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {gaps.offer_types.map((offer) => (
              <tr key={offer}>
                <th className="px-1 text-left text-[13px] font-medium">
                  {taxonomyLabel(offer)}
                </th>
                {gaps.languages.map((lang) => {
                  const c = cell(offer, lang);
                  if (!c) return <td key={lang} />;
                  return (
                    <td key={lang} className="align-top">
                      <CellButton c={c} id={`${offer}:${lang}`} />
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {open
        ? (() => {
            const [offer, lang] = open.split(":");
            const c = cell(offer, lang);
            if (!c) return null;
            return (
              <div className="mt-3 rounded-md border bg-muted/40 px-3 py-2.5 text-[13px]">
                <p className="font-medium">
                  {taxonomyLabel(c.offer_type)} in {taxonomyLabel(c.language)}:{" "}
                  {LABEL_TEXT[c.label]}
                </p>
                <p className="mt-0.5 text-muted-foreground">{LABEL_HELP[c.label]}</p>
                <dl className="mt-2 grid gap-x-6 gap-y-1 sm:grid-cols-2">
                  <Row
                    label="Competitor ads"
                    value={`${count(c.competitor_ads)}, median ${count(c.competitor_median_days_live)} days live`}
                  />
                  <Row
                    label="Running 30 days or more"
                    value={count(c.competitor_long_running)}
                  />
                  <Row
                    label="Brand spend here"
                    value={`${aed(c.brand_spend_aed)} across ${count(c.brand_ads)} ads`}
                  />
                  <Row
                    label="Brand ROAS, prospecting only"
                    value={
                      c.brand_roas === null
                        ? "not enough data"
                        : `${multiple(c.brand_roas)}${
                            c.roas_vs_account === null
                              ? ""
                              : ` (${signedMultiple(c.roas_vs_account)} vs account)`
                          }`
                    }
                  />
                  {c.best_format ? (
                    <Row
                      label="Brand's best format here"
                      value={taxonomyLabel(c.best_format)}
                    />
                  ) : null}
                  <Row label="Brand purchases" value={count(c.brand_purchases)} />
                </dl>
              </div>
            );
          })()
        : null}

      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
        {(["gap", "proven_crowded", "active", "untested"] as GapLabel[]).map((l) => (
          <span key={l} className="flex items-center gap-1.5 text-xs">
            <span
              className={cn("size-3 shrink-0 rounded-xs border", LABEL_STYLE[l])}
              aria-hidden
            />
            <span className="text-muted-foreground">{LABEL_TEXT[l]}</span>
          </span>
        ))}
      </div>

      <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
        A gap is {gaps.thresholds.low_competitor_count} competitor ads or fewer with
        brand ROAS above its own median of {multiple(gaps.brand_median_roas)}. Crowded
        is {gaps.thresholds.crowded_competitor_count} ads or more. Select a cell for
        the numbers behind it.
      </p>
      {/* Not every cell marked Gap turns into an action, and the page has to
          say so rather than leave the reader to notice. The sentence comes
          from analyse.py, so it cannot drift from the rule it describes. */}
      <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
        {gaps.action_rule}
      </p>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="num text-right">{value}</dd>
    </div>
  );
}
