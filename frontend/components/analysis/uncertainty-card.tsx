import { ShieldQuestion } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import type { UncertaintyMetrics } from "@/lib/api/types";
import { formatPercent } from "@/lib/utils/format";

interface Props {
  metrics: UncertaintyMetrics;
}

export function UncertaintyCard({ metrics }: Props) {
  const reliability = metrics.reliability_score * 100;
  const reliabilityIndicator =
    reliability >= 70 ? "bg-success" : reliability >= 40 ? "bg-warning" : "bg-destructive";

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <ShieldQuestion className="size-4 text-muted-foreground" />
          Uncertainty
        </CardTitle>
        <CardDescription>
          Heuristic uncertainty signal only. This is not a calibrated probability of correctness.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <div>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium">Reliability score</span>
            <span className="text-lg font-semibold tabular-nums">
              {formatPercent(metrics.reliability_score)}
            </span>
          </div>
          <Progress value={reliability} indicatorClassName={reliabilityIndicator} />
        </div>

        <dl className="grid grid-cols-3 gap-3 text-center">
          <Stat label="Entropy" value={metrics.entropy.toFixed(3)} />
          <Stat label="Variance" value={metrics.variance.toFixed(4)} />
          <Stat
            label="Top-1 vs top-2"
            value={formatPercent(metrics.confidence_gap, 1)}
          />
        </dl>
      </CardContent>
    </Card>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border bg-background p-3">
      <dt className="text-[11px] uppercase tracking-wider text-muted-foreground mb-1">
        {label}
      </dt>
      <dd className="text-sm font-semibold tabular-nums">{value}</dd>
    </div>
  );
}
