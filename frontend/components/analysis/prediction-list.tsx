"use client";

import { ChevronDown, ChevronUp } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import type { ConfidenceLevel, Prediction } from "@/lib/api/types";
import { cn } from "@/lib/utils/cn";
import { formatPercent } from "@/lib/utils/format";

interface Props {
  predictions: Prediction[];
  threshold: number;
}

const LEVEL_VARIANT: Record<
  ConfidenceLevel,
  "success" | "info" | "warning" | "secondary" | "outline"
> = {
  very_high: "success",
  high: "info",
  moderate: "warning",
  low: "secondary",
  very_low: "outline",
};

const LEVEL_LABEL: Record<ConfidenceLevel, string> = {
  very_high: "Very high",
  high: "High",
  moderate: "Moderate",
  low: "Low",
  very_low: "Very low",
};

export function PredictionList({ predictions, threshold }: Props) {
  const [expanded, setExpanded] = useState(false);
  const visible = expanded ? predictions : predictions.slice(0, 6);

  return (
    <Card>
      <CardHeader className="pb-3 flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">Detailed predictions</CardTitle>
        {predictions.length > 6 && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setExpanded((e) => !e)}
          >
            {expanded ? (
              <>
                <ChevronUp className="size-3.5" />
                Show top 6
              </>
            ) : (
              <>
                <ChevronDown className="size-3.5" />
                Show all {predictions.length}
              </>
            )}
          </Button>
        )}
      </CardHeader>
      <CardContent className="space-y-3">
        {visible.map((p) => {
          const above = p.above_threshold;
          const pct = p.probability * 100;
          return (
            <div
              key={p.code}
              className={cn(
                "rounded-lg border p-3 transition-colors",
                above ? "border-primary/30 bg-primary/5" : "border-border/60",
              )}
            >
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-muted-foreground tabular-nums w-6 shrink-0">
                      #{p.rank}
                    </span>
                    <span className="font-semibold truncate">{p.name}</span>
                    <Badge variant="outline" className="font-mono text-[10px]">
                      {p.code}
                    </Badge>
                  </div>
                </div>
                <div className="flex flex-col items-end gap-1 shrink-0">
                  <span className="font-mono tabular-nums font-semibold">
                    {formatPercent(p.probability)}
                  </span>
                  <Badge variant={LEVEL_VARIANT[p.confidence_level]}>
                    {LEVEL_LABEL[p.confidence_level]}
                  </Badge>
                </div>
              </div>
              <Progress
                value={pct}
                indicatorClassName={cn(
                  "transition-colors",
                  above ? "bg-primary" : "bg-muted-foreground/40",
                )}
                aria-label={`${p.name} probability ${formatPercent(p.probability)}`}
              />
              <p className="text-[11px] text-muted-foreground mt-1.5 tabular-nums">
                {above
                  ? `Above ${formatPercent(threshold, 0)} threshold`
                  : `Below threshold by ${formatPercent(threshold - p.probability, 1)}`}
              </p>
            </div>
          );
        })}
      </CardContent>
    </Card>
  );
}
