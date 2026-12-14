"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartFrame } from "@/components/chart-frame";
import { compact, dayMonth, aed } from "@/lib/format";
import type { CalendarEvent, DailyPoint } from "@/lib/types";

/**
 * Daily spend against daily revenue, with the UAE retail calendar shaded
 * behind it.
 *
 * Both series are AED, so they share one axis. A second y-scale would let the
 * two lines cross wherever the scales were chosen to make them cross, which
 * says nothing. Spend is the neutral baseline; revenue carries the accent,
 * because revenue is the series the reader is here for.
 */
export function SpendRevenueChart({
  daily,
  events,
}: {
  daily: DailyPoint[];
  events: CalendarEvent[];
}) {
  const first = daily[0]?.date;
  const last = daily[daily.length - 1]?.date;

  // Only the events that overlap the period on screen.
  const visible = events
    .filter((e) => e.start_date <= last && e.end_date >= first)
    .map((e) => ({
      ...e,
      from: e.start_date < first ? first : e.start_date,
      to: e.end_date > last ? last : e.end_date,
    }));

  return (
    <>
    <p className="mb-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
      {[
        { name: "Revenue", colour: "var(--chart-accent)" },
        { name: "Spend", colour: "var(--chart-neutral)" },
      ].map((series) => (
        <span key={series.name} className="inline-flex items-center gap-1.5">
          <span
            aria-hidden
            className="inline-block size-2 rounded-xs"
            style={{ background: series.colour }}
          />
          {series.name}
        </span>
      ))}
    </p>
    <ChartFrame height={300}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={daily} margin={{ top: 4, right: 8, bottom: 0, left: 4 }}>
          <defs>
            <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--chart-accent)" stopOpacity={0.18} />
              <stop offset="100%" stopColor="var(--chart-accent)" stopOpacity={0.02} />
            </linearGradient>
          </defs>

          <CartesianGrid
            stroke="var(--chart-grid)"
            strokeWidth={1}
            vertical={false}
          />

          {visible.map((e) => (
            <ReferenceArea
              key={e.event}
              x1={e.from}
              x2={e.to}
              fill="var(--chart-axis)"
              fillOpacity={0.07}
              strokeOpacity={0}
            />
          ))}

          <XAxis
            dataKey="date"
            tickLine={false}
            axisLine={false}
            minTickGap={56}
            tickMargin={8}
            tick={{ fontSize: 11, fill: "var(--chart-axis)" }}
            tickFormatter={(value: string) =>
              new Date(value).toLocaleDateString("en-GB", {
                day: "numeric",
                month: "short",
              })
            }
          />
          <YAxis
            tickLine={false}
            axisLine={false}
            width={48}
            tick={{ fontSize: 11, fill: "var(--chart-axis)" }}
            tickFormatter={(value: number) => compact(value)}
            label={{
              value: "AED per day",
              angle: -90,
              position: "insideLeft",
              style: { fontSize: 11, fill: "var(--chart-axis)", textAnchor: "middle" },
            }}
          />

          <Tooltip
            cursor={{ stroke: "var(--chart-axis)", strokeWidth: 1 }}
            isAnimationActive={false}
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              const point = payload[0].payload as DailyPoint;
              const roas =
                point.spend_aed > 0 ? point.revenue_aed / point.spend_aed : 0;
              const onDate = visible.filter(
                (e) => e.from <= String(label) && e.to >= String(label),
              );
              return (
                <div className="min-w-[180px] rounded-md border bg-popover px-2.5 py-2 text-xs shadow-xs">
                  <p className="font-medium">{dayMonth(String(label))}</p>
                  <dl className="mt-1.5 space-y-1">
                    <div className="flex items-center justify-between gap-4">
                      <dt className="flex items-center gap-1.5 text-muted-foreground">
                        <span
                          aria-hidden
                          className="size-2 rounded-xs"
                          style={{ background: "var(--chart-neutral)" }}
                        />
                        Spend
                      </dt>
                      <dd className="num">{aed(point.spend_aed)}</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4">
                      <dt className="flex items-center gap-1.5 text-muted-foreground">
                        <span
                          aria-hidden
                          className="size-2 rounded-xs"
                          style={{ background: "var(--chart-accent)" }}
                        />
                        Revenue
                      </dt>
                      <dd className="num">{aed(point.revenue_aed)}</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4 border-t pt-1">
                      <dt className="text-muted-foreground">ROAS</dt>
                      <dd className="num">{roas.toFixed(2)}x</dd>
                    </div>
                  </dl>
                  {onDate.length > 0 ? (
                    <p className="mt-1.5 border-t pt-1.5 text-muted-foreground">
                      {onDate.map((e) => e.event).join(", ")}
                    </p>
                  ) : null}
                </div>
              );
            }}
          />

          <Area
            name="Spend"
            type="monotone"
            dataKey="spend_aed"
            stroke="var(--chart-neutral)"
            strokeWidth={1.5}
            fill="var(--chart-neutral)"
            fillOpacity={0.08}
            isAnimationActive={false}
            activeDot={{ r: 4, strokeWidth: 2, stroke: "var(--card)" }}
          />
          <Area
            name="Revenue"
            type="monotone"
            dataKey="revenue_aed"
            stroke="var(--chart-accent)"
            strokeWidth={2}
            fill="url(#revenueFill)"
            isAnimationActive={false}
            activeDot={{ r: 4, strokeWidth: 2, stroke: "var(--card)" }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </ChartFrame>

    {visible.length > 0 ? (
      <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
        <span
          aria-hidden
          className="inline-block h-3 w-4 rounded-xs"
          style={{ background: "var(--chart-axis)", opacity: 0.12 }}
        />
        <span>Shaded:</span>
        {visible.map((e, i) => (
          <span key={e.event}>
            {i > 0 ? <span className="mr-3 text-border">/</span> : null}
            {e.event}
            {/* Never present an estimate or an expected date as a confirmed one. */}
            {e.date_basis === "moon_sighting"
              ? " (expected, depends on moon sighting)"
              : e.date_basis === "estimated"
                ? " (estimated, no official date)"
                : ""}
          </span>
        ))}
      </p>
    ) : null}
    </>
  );
}
