"use client";

import { Area, AreaChart, ResponsiveContainer, Tooltip, YAxis } from "recharts";

import { ChartFrame } from "@/components/chart-frame";
import { aedShort, dayMonth, multiple } from "@/lib/format";

export interface SparkPoint {
  date: string;
  value: number;
}

/**
 * A 40px trend strip for a KPI card. One series, so no legend. It carries a
 * hover tooltip because it is a plot, not a bare number, and the reader should
 * be able to ask any point what it was.
 */
export function Sparkline({
  data,
  unit,
  label,
}: {
  data: SparkPoint[];
  /** Formatting happens in here: a function cannot cross into a client component. */
  unit: "aed" | "x";
  label: string;
}) {
  const format = (value: number) =>
    unit === "x" ? multiple(value) : aedShort(value);

  if (data.length === 0) {
    return (
      <div className="flex h-10 items-center text-xs text-muted-foreground">
        No trend yet
      </div>
    );
  }

  const values = data.map((d) => d.value);
  const min = Math.min(...values);
  const max = Math.max(...values);

  return (
    <ChartFrame height={40}>
      <div className="size-full" role="img" aria-label={label}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 2, right: 0, bottom: 0, left: 0 }}>
          <YAxis hide domain={[min - (max - min) * 0.15, max + (max - min) * 0.15]} />
          <Tooltip
            cursor={{ stroke: "var(--chart-axis)", strokeWidth: 1 }}
            isAnimationActive={false}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const point = payload[0].payload as SparkPoint;
              return (
                <div className="rounded-md border bg-popover px-2 py-1 text-xs shadow-xs">
                  <span className="text-muted-foreground">{dayMonth(point.date)}</span>
                  <span className="num ml-2 font-medium">{format(point.value)}</span>
                </div>
              );
            }}
          />
          <Area
            type="monotone"
            dataKey="value"
            stroke="var(--chart-accent)"
            strokeWidth={1.75}
            fill="var(--chart-accent)"
            fillOpacity={0.14}
            isAnimationActive={false}
            activeDot={{ r: 3.5, strokeWidth: 2, stroke: "var(--card)", fill: "var(--chart-accent)" }}
          />
        </AreaChart>
      </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}
