import { cn } from "@/lib/utils";
import type { Confidence, FatigueFlag } from "@/lib/types";

const CONFIDENCE_STYLE: Record<Confidence, string> = {
  high: "border-success/30 bg-success-bg text-success-fg",
  medium: "border-border bg-muted text-foreground",
  low: "border-warning/30 bg-warning-bg text-warning-fg",
};

/**
 * Confidence is a reserved status, so it ships with its word, never colour
 * alone, and the reason behind it is available on hover.
 */
export function ConfidencePill({
  confidence,
  reason,
  className,
}: {
  confidence: Confidence;
  reason?: string;
  className?: string;
}) {
  return (
    <span
      title={reason}
      className={cn(
        "inline-flex shrink-0 items-center rounded-md border px-1.5 py-0.5 text-xs font-medium capitalize",
        CONFIDENCE_STYLE[confidence],
        className,
      )}
    >
      {confidence} confidence
    </span>
  );
}

const FLAG_STYLE: Record<FatigueFlag, string> = {
  fatigued: "border-danger/30 bg-danger-bg text-danger-fg",
  watch: "border-warning/30 bg-warning-bg text-warning-fg",
  healthy: "border-border bg-muted text-muted-foreground",
  learning: "border-border bg-muted text-muted-foreground",
};

const FLAG_LABEL: Record<FatigueFlag, string> = {
  fatigued: "Fatigued",
  watch: "Watch",
  healthy: "Healthy",
  learning: "Learning",
};

export function FatiguePill({ flag }: { flag: FatigueFlag }) {
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center rounded-md border px-1.5 py-0.5 text-xs font-medium",
        FLAG_STYLE[flag],
      )}
    >
      {FLAG_LABEL[flag]}
    </span>
  );
}

/** A quiet tag for the action type. */
export function TypeTag({ label }: { label: string }) {
  return (
    <span className="inline-flex shrink-0 items-center rounded-md border bg-muted px-1.5 py-0.5 text-xs font-medium text-muted-foreground">
      {label}
    </span>
  );
}
