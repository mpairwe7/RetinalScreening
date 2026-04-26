"use client";

import { Activity, Calendar, FileImage, Hash } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { useAnalysisStore } from "@/lib/stores/analysis-store";
import { formatBytes } from "@/lib/utils/format";
import { EmptyState } from "./empty-state";
import { PredictionChart } from "./prediction-chart";
import { PredictionList } from "./prediction-list";
import { QualityWarning } from "./quality-warning";
import { Recommendations } from "./recommendations";
import { SummaryStats } from "./summary-stats";
import { UncertaintyCard } from "./uncertainty-card";

export function AnalysisDashboard() {
  const current = useAnalysisStore((s) => s.current);

  if (!current) return <EmptyState />;

  const { response, previewUrl, filename, receivedAt } = current;

  return (
    <div className="space-y-4 animate-fade-in-up">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold tracking-tight">
            Analysis results
          </h2>
          <p className="text-sm text-muted-foreground">
            Multi-label predictions across {Object.keys(response.probabilities).length} retinal conditions
          </p>
        </div>
        <div className="flex items-center gap-2">
          {response.demo_mode && (
            <Badge variant="warning" className="gap-1">
              <Activity className="size-3" />
              Demo mode
            </Badge>
          )}
          {!response.screening_eligible && (
            <Badge variant="warning">Exploratory only</Badge>
          )}
          <Badge variant="outline" className="gap-1 font-mono text-[10px]">
            <Hash className="size-3" />
            {response.request_id.slice(0, 8)}
          </Badge>
        </div>
      </header>

      <QualityWarning
        quality={response.quality}
        screeningEligible={response.screening_eligible}
        demoMode={response.demo_mode}
      />

      <SummaryStats data={response} />

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <FileImage className="size-4 text-muted-foreground" />
              Source image
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="aspect-square rounded-lg overflow-hidden bg-black/5 dark:bg-black/40 ring-1 ring-border">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={previewUrl}
                alt={filename}
                className="size-full object-contain"
              />
            </div>
            <Separator />
            <dl className="text-xs space-y-1.5">
              <Row label="Filename" value={filename} mono />
              <Row
                label="Dimensions"
                value={`${response.image.width} × ${response.image.height}`}
              />
              <Row label="Size" value={formatBytes(response.image.size_bytes)} />
              <Row label="Type" value={response.image.content_type} />
              <Row
                label="Analyzed"
                value={new Date(receivedAt).toLocaleString()}
                icon={<Calendar className="size-3" />}
              />
            </dl>
          </CardContent>
        </Card>

        <div className="lg:col-span-2 space-y-4">
          <PredictionChart
            predictions={response.predictions}
            threshold={response.threshold}
          />
          <UncertaintyCard metrics={response.uncertainty} />
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Recommendations
          recommendations={response.recommendations}
          screeningEligible={response.screening_eligible}
          demoMode={response.demo_mode}
        />
        <PredictionList
          predictions={response.predictions}
          threshold={response.threshold}
        />
      </div>
    </div>
  );
}

function Row({
  label,
  value,
  mono,
  icon,
}: {
  label: string;
  value: string;
  mono?: boolean;
  icon?: React.ReactNode;
}) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-muted-foreground flex items-center gap-1">
        {icon}
        {label}
      </dt>
      <dd
        className={mono ? "font-mono truncate max-w-[60%]" : "truncate max-w-[60%]"}
        title={value}
      >
        {value}
      </dd>
    </div>
  );
}
