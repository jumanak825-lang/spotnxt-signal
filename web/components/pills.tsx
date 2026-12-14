import { cn } from "@/lib/utils";
import type { Confidence, FatigueFlag } from "@/lib/types";

const CONFIDENCE_STYLE: Record<Confidence, string> = {
  high: "bg-success-bg text-success-fg",
  medium: "bg-muted text-muted-foreground",
  low: "bg-warning-bg text-warning-fg",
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
        "inline-flex shrink-0 items-center rounded-full px-2 py-0.5 text-[11px] font-semibold capitalize",
        CONFIDENCE_STYLE[confidence],
        className,
      )}
    >
      {confidence} confidence
    </span>
  );
}

const FLAG_STYLE: Record<FatigueFlag, string> = {
  fatigued: "bg-danger-bg text-danger-fg",
  watch: "bg-warning-bg text-warning-fg",
  healthy: "bg-muted text-muted-foreground",
  learning: "bg-muted text-muted-foreground",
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
        "inline-flex shrink-0 items-center rounded-full px-2 py-0.5 text-[11px] font-semibold",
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
    <span className="inline-flex shrink-0 items-center rounded-full bg-secondary px-2 py-0.5 text-[11px] font-semibold text-secondary-foreground">
      {label}
    </span>
  );
}
