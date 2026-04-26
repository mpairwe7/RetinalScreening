"use client";

import { useMemo } from "react";
import {
  Bar,
  BarChart,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { Prediction } from "@/lib/api/types";

interface Props {
  predictions: Prediction[];
  threshold: number;
}

const COLOR_ABOVE = "hsl(199 89% 48%)";
const COLOR_BELOW = "hsl(215 16% 65%)";

export function PredictionChart({ predictions, threshold }: Props) {
  const data = useMemo(
    () =>
      predictions.map((p) => ({
        code: p.code,
        name: p.name,
        probability: Number((p.probability * 100).toFixed(2)),
        above: p.above_threshold,
      })),
    [predictions],
  );

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-base">Top predictions</CardTitle>
        <CardDescription>
          Bars above the {(threshold * 100).toFixed(0)}% threshold are highlighted.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="h-[280px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} layout="vertical" margin={{ left: 8, right: 24, top: 8, bottom: 8 }}>
              <XAxis
                type="number"
                domain={[0, 100]}
                tickFormatter={(v) => `${v}%`}
                stroke="hsl(var(--muted-foreground))"
                fontSize={11}
              />
              <YAxis
                type="category"
                dataKey="code"
                stroke="hsl(var(--muted-foreground))"
                fontSize={11}
                width={50}
              />
              <Tooltip
                cursor={{ fill: "hsl(var(--accent))" }}
                contentStyle={{
                  background: "hsl(var(--popover))",
                  border: "1px solid hsl(var(--border))",
                  borderRadius: 8,
                  fontSize: 12,
                }}
                formatter={(value, _, item) => [
                  `${value}%`,
                  (item as { payload: { name: string } }).payload.name,
                ]}
                labelFormatter={() => ""}
              />
              <Bar dataKey="probability" radius={[4, 4, 4, 4]}>
                {data.map((d) => (
                  <Cell key={d.code} fill={d.above ? COLOR_ABOVE : COLOR_BELOW} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}
