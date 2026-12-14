"use client";

import {
  CartesianGrid,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

import { ChartFrame } from "@/components/chart-frame";
import { aed, dayMonth, signedPercent } from "@/lib/format";
import type { LedgerRow } from "@/lib/types";

/**
 * Forecast error per measured action, over time.
 *
 * One point per action rather than a line, because these are separate events,
 * not a series. The hit band is drawn behind them, so whether a point counts
 * as a hit is read from its position rather than from its colour.
 */
export function ErrorChart({
  rows,
  band,
}: {
  rows: LedgerRow[];
  /** The hit band, in percent either side of the forecast. */
  band: number;
}) {
  // A forecast that could not be scored has no error to plot, so it is left
  // off the chart. The count sits in the caption instead.
  const data = rows
    .filter((r) => r.error_pct !== null)
    .sort((a, b) => a.measured_at.localeCompare(b.measured_at))
    .map((r) => ({ ...r, error_pct: r.error_pct as number, t: new Date(r.measured_at).getTime() }));

  // Round the axis out to a multiple of 20, so every tick is a whole number.
  const span =
    Math.ceil(Math.max(band + 10, ...data.map((d) => Math.abs(d.error_pct) + 8)) / 20) *
    20;
  const ticks = [-span, -span / 2, 0, span / 2, span];

  return (
    <ChartFrame height={300}>
      <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 8, right: 16, bottom: 24, left: 4 }}>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <ReferenceArea
            y1={-band}
            y2={band}
            fill="var(--chart-accent)"
            fillOpacity={0.07}
            stroke="none"
          />
          <ReferenceLine y={0} stroke="var(--chart-axis)" strokeWidth={1} />
          <XAxis
            type="number"
            dataKey="t"
            domain={["dataMin - 604800000", "dataMax + 604800000"]}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 11, fill: "var(--chart-axis)" }}
            tickFormatter={(v: number) => dayMonth(new Date(v).toISOString().slice(0, 10))}
            minTickGap={40}
          />
          <YAxis
            type="number"
            dataKey="error_pct"
            domain={[-span, span]}
            ticks={ticks}
            tickLine={false}
            axisLine={false}
            width={46}
            tick={{ fontSize: 11, fill: "var(--chart-axis)" }}
            tickFormatter={(v: number) => `${v > 0 ? "+" : ""}${v}%`}
          />
          <ZAxis range={[64, 64]} />
          <Tooltip
            isAnimationActive={false}
            cursor={{ strokeDasharray: "3 3", stroke: "var(--chart-axis)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const r = payload[0].payload as LedgerRow;
              return (
                <div className="max-w-[240px] rounded-md border bg-popover px-2.5 py-2 text-xs shadow-xs">
                  <p className="font-medium">{r.type_label}</p>
                  <p className="num mt-1 text-muted-foreground">
                    Measured {dayMonth(r.measured_at)}
                  </p>
                  <dl className="mt-1.5 space-y-0.5 border-t pt-1.5">
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Forecast</dt>
                      <dd className="num">{aed(r.expected_impact_aed)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Measured</dt>
                      <dd className="num">{aed(r.measured_impact_aed)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Error</dt>
                      <dd className="num">{signedPercent(r.error_pct, 1)}</dd>
                    </div>
                  </dl>
                  <p className="mt-1.5 border-t pt-1.5 text-muted-foreground">
                    {r.within_band ? "Inside the hit band." : "Outside the hit band."}
                  </p>
                </div>
              );
            }}
          />
          <Scatter
            data={data}
            fill="var(--chart-accent)"
            isAnimationActive={false}
            shape="circle"
          />
        </ScatterChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
