import { Activity, Cpu, Gauge, Timer } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import type { PredictionResponse } from "@/lib/api/types";
import { cn } from "@/lib/utils/cn";
import { formatMs, formatPercent } from "@/lib/utils/format";

interface Props {
  data: PredictionResponse;
}

export function SummaryStats({ data }: Props) {
  const top = data.predictions[0];
  const stats: Array<{
    label: string;
    value: string;
    sub?: string;
    icon: React.ReactNode;
    accent: string;
  }> = [
    {
      label: "Top prediction",
      value: top?.code ?? "—",
      sub: top?.name,
      icon: <Activity className="size-4" />,
      accent: "text-primary bg-primary/10 ring-primary/20",
    },
    {
      label: "Confidence",
      value: top ? formatPercent(top.probability) : "—",
      sub: top
        ? `${top.confidence_level.replace("_", " ")} confidence`
        : undefined,
      icon: <Gauge className="size-4" />,
      accent: "text-info bg-info/10 ring-info/20",
    },
    {
      label: "Inference time",
      value: formatMs(data.inference_ms),
      sub: `device · ${data.device}`,
      icon: <Timer className="size-4" />,
      accent: "text-success bg-success/10 ring-success/20",
    },
    {
      label: "Reliability",
      value: formatPercent(data.uncertainty.reliability_score),
      sub: `heuristic • gap ${formatPercent(data.uncertainty.confidence_gap, 1)}`,
      icon: <Cpu className="size-4" />,
      accent: "text-warning bg-warning/10 ring-warning/20",
    },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {stats.map((s) => (
        <Card key={s.label} className="overflow-hidden">
          <CardContent className="p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs uppercase tracking-wider text-muted-foreground">
                {s.label}
              </span>
              <span
                className={cn(
                  "grid size-7 place-items-center rounded-md ring-1",
                  s.accent,
                )}
              >
                {s.icon}
              </span>
            </div>
            <p className="text-2xl font-semibold tabular-nums leading-tight">
              {s.value}
            </p>
            {s.sub && (
              <p className="text-xs text-muted-foreground mt-1 truncate" title={s.sub}>
                {s.sub}
              </p>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
