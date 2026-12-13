import type { ReactNode } from "react";

import { SimulatedBadge } from "@/components/data-badges";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { cn } from "@/lib/utils";

/**
 * A chart in a card. Every chart gets a one line conclusion written as a
 * sentence above it, and a "Simulated data" marker whenever it is built on the
 * brand's simulated performance.
 */
export function ChartCard({
  title,
  conclusion,
  simulated = false,
  caveat,
  actions,
  className,
  children,
}: {
  title: string;
  conclusion?: string;
  simulated?: boolean;
  caveat?: string;
  actions?: ReactNode;
  className?: string;
  children: ReactNode;
}) {
  return (
    <Card className={cn("gap-0 py-0", className)}>
      <CardHeader className="gap-0 border-b px-4 py-3 [.border-b]:pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <h2 className="text-[15px] font-semibold">{title}</h2>
            {conclusion ? (
              <p className="mt-0.5 text-[13px] text-muted-foreground">{conclusion}</p>
            ) : null}
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {actions}
            {simulated ? <SimulatedBadge compact /> : null}
          </div>
        </div>
      </CardHeader>
      <CardContent className="px-4 py-4">{children}</CardContent>
      {caveat ? (
        <div className="border-t px-4 py-2 text-xs text-muted-foreground">{caveat}</div>
      ) : null}
    </Card>
  );
}

/** Shown wherever a list or chart has nothing to draw. */
export function EmptyState({
  title,
  description,
  icon: Icon,
}: {
  title: string;
  description: string;
  icon?: React.ComponentType<{ className?: string }>;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-md border border-dashed px-6 py-10 text-center">
      {Icon ? <Icon className="mb-2 size-5 text-muted-foreground" /> : null}
      <p className="text-sm font-medium">{title}</p>
      <p className="mt-1 max-w-sm text-[13px] text-muted-foreground">{description}</p>
    </div>
  );
}
