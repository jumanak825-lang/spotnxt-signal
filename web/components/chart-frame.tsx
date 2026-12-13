"use client";

import { useEffect, useState, type ReactNode } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

/**
 * Holds a chart's height and renders a skeleton until the client has mounted.
 *
 * Recharts measures its container, and during prerender there is nothing to
 * measure, so it warns about a width and height of -1. Mounting the chart on
 * the client keeps the server output quiet and gives every chart the loading
 * state it should have had anyway.
 */
export function ChartFrame({
  height,
  className,
  children,
}: {
  height: number;
  className?: string;
  children: ReactNode;
}) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  return (
    <div className={cn("w-full", className)} style={{ height }}>
      {mounted ? children : <Skeleton className="size-full rounded-md" />}
    </div>
  );
}
