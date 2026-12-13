"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartFrame } from "@/components/chart-frame";
import { percent } from "@/lib/format";
import type { DriverFeature } from "@/lib/types";

/**
 * Mean SHAP per feature value: how much each creative or media attribute moves
 * the model's predicted 7 day ROAS.
 *
 * Diverging around zero, so it takes two poles and a neutral midpoint: the
 * accent for features that lift ROAS, grey for those that drag it. The zero
 * line is the midpoint and is drawn, because "which side of zero" is the whole
 * question.
 */
/**
 * Direct label for one bar. Recharts cannot place a label by sign, so each
 * label is drawn just past its own bar end: to the right for a positive bar,
 * to the left for a negative one, never bunched against the zero line.
 */
function SignedLabel(props: {
  x?: number | string;
  y?: number | string;
  width?: number | string;
  height?: number | string;
  value?: number | string;
}) {
  const x = Number(props.x ?? 0);
  const y = Number(props.y ?? 0);
  const width = Number(props.width ?? 0);
  const height = Number(props.height ?? 0);
  const value = Number(props.value ?? 0);
  const positive = value >= 0;
  // Recharts anchors the rect at the zero line and signs the width, so the
  // far end of a negative bar is x + width, not x.
  const end = x + width;

  return (
    <text
      x={positive ? end + 6 : end - 6}
      y={y + height / 2}
      textAnchor={positive ? "start" : "end"}
      dominantBaseline="central"
      className="num"
      style={{ fontSize: 11, fill: "var(--chart-axis)" }}
    >
      {`${value > 0 ? "+" : ""}${value.toFixed(2)}`}
    </text>
  );
}

export function ShapChart({ features }: { features: DriverFeature[] }) {
  // Largest effect at the top.
  const data = [...features]
    .sort((a, b) => b.mean_shap - a.mean_shap)
    .map((f) => ({ ...f, name: f.label }));

  const max = Math.max(...data.map((d) => Math.abs(d.mean_shap)), 0.1);

  return (
    <ChartFrame height={Math.max(260, data.length * 30 + 48)}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 4, right: 52, bottom: 20, left: 44 }}
          barCategoryGap={6}
        >
          <CartesianGrid stroke="var(--chart-grid)" horizontal={false} />
          <XAxis
            type="number"
            domain={[-max * 1.15, max * 1.15]}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 11, fill: "var(--chart-axis)" }}
            tickFormatter={(v: number) => `${v > 0 ? "+" : ""}${v.toFixed(1)}`}
            label={{
              value: "Effect on predicted ROAS",
              position: "insideBottom",
              offset: -8,
              style: { fontSize: 11, fill: "var(--chart-axis)" },
            }}
          />
          <YAxis
            type="category"
            dataKey="name"
            width={168}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 12, fill: "var(--foreground)" }}
          />
          <ReferenceLine x={0} stroke="var(--chart-axis)" strokeWidth={1} />

          <Tooltip
            cursor={{ fill: "var(--muted)" }}
            isAnimationActive={false}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const f = payload[0].payload as DriverFeature;
              return (
                <div className="max-w-[260px] rounded-md border bg-popover px-2.5 py-2 text-xs shadow-xs">
                  <p className="font-medium">{f.label}</p>
                  <p className="mt-1 text-muted-foreground">{f.sentence}</p>
                  <dl className="mt-1.5 space-y-0.5 border-t pt-1.5">
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Observed ROAS</dt>
                      <dd className="num">{f.observed_roas.toFixed(2)}x</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Share of spend</dt>
                      <dd className="num">{percent(f.spend_share_pct, 0)}</dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-muted-foreground">Ad weeks</dt>
                      <dd className="num">{f.ad_weeks}</dd>
                    </div>
                  </dl>
                </div>
              );
            }}
          />

          <Bar dataKey="mean_shap" radius={4} isAnimationActive={false}>
            {data.map((d) => (
              <Cell
                key={d.key}
                fill={
                  d.mean_shap >= 0 ? "var(--chart-accent)" : "var(--chart-neutral)"
                }
              />
            ))}
            <LabelList dataKey="mean_shap" content={<SignedLabel />} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  );
}
