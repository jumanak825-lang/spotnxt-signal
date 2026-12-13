import { Database, FlaskConical } from "lucide-react";

import { cn } from "@/lib/utils";
import { competitorSourceLabel, meta } from "@/lib/data";

/**
 * "Simulated data" marker. Every brand performance figure in this app is
 * simulated, so this sits in the header and again on every chart built on it.
 */
export function SimulatedBadge({
  className,
  compact = false,
}: {
  className?: string;
  compact?: boolean;
}) {
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center gap-1.5 rounded-md border border-warning/30 bg-warning-bg px-2 py-0.5 text-xs font-medium text-warning-fg",
        className,
      )}
      title="All brand performance figures in this prototype are simulated, not real results."
    >
      <FlaskConical className="size-3" aria-hidden />
      {compact ? "Simulated" : "Simulated data"}
    </span>
  );
}

/** Says whether the competitor ads in use are the collected set or the fallback. */
export function CompetitorSourceBadge({ className }: { className?: string }) {
  const isReal = meta.competitor_source === "real";
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-medium",
        isReal
          ? "border-success/30 bg-success-bg text-success-fg"
          : "border-border bg-muted text-muted-foreground",
        className,
      )}
    >
      <Database className="size-3" aria-hidden />
      {competitorSourceLabel()}
    </span>
  );
}
