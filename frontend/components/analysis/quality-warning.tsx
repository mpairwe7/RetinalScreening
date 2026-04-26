"use client";

import {
  CheckCircle2,
  ChevronDown,
  CircleAlert,
  CircleX,
  Info,
} from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import type { FundusQualityResult, QualityVerdict } from "@/lib/api/types";
import { cn } from "@/lib/utils/cn";
import { formatPercent } from "@/lib/utils/format";

interface Props {
  quality: FundusQualityResult;
  screeningEligible: boolean;
  demoMode: boolean;
}

const VERDICT_META: Record<
  QualityVerdict,
  {
    title: string;
    description: string;
    icon: React.ComponentType<{ className?: string }>;
    accent: string;
    badgeVariant: "success" | "warning" | "destructive";
    badgeLabel: string;
  }
> = {
  accept: {
    title: "Image looks like a fundus photograph",
    description:
      "All quality checks passed — predictions can be interpreted normally.",
    icon: CheckCircle2,
    accent:
      "border-success/30 bg-success/5 dark:bg-success/10 text-success-foreground",
    badgeVariant: "success",
    badgeLabel: "Looks like a fundus",
  },
  warn: {
    title: "Low fundus image quality",
    description:
      "Some signals were off — interpret predictions with caution and consider retaking the image.",
    icon: CircleAlert,
    accent: "border-warning/40 bg-warning/5",
    badgeVariant: "warning",
    badgeLabel: "Uncertain",
  },
  reject: {
    title: "This may not be a retinal fundus photograph",
    description:
      "The image lacks the expected fundus signature and should not be treated as a clinical screening input.",
    icon: CircleX,
    accent: "border-destructive/40 bg-destructive/5",
    badgeVariant: "destructive",
    badgeLabel: "Not a fundus image",
  },
};

const METRIC_LABELS: Record<string, string> = {
  warmth: "Warm-tone dominance (R+G vs B)",
  redness: "Redness in bright region",
  hue_concentration: "Hue concentration (warm band)",
  circular_bright_cluster: "Circular bright disc",
  vignette: "Fundus vignette",
  dark_corner_ratio: "Dark corner fraction",
  framing_penalty: "Framing penalty",
  texture: "Texture variance",
  saturation: "Colour saturation",
  aspect: "Aspect ratio",
  aspect_penalty: "Aspect penalty",
  centre_brightness: "Centre brightness",
  corner_brightness: "Corner brightness",
};

export function QualityWarning({ quality, screeningEligible, demoMode }: Props) {
  const [open, setOpen] = useState(quality.verdict !== "accept");
  const meta = VERDICT_META[quality.verdict];
  const Icon = meta.icon;

  return (
    <Card className={cn("transition-colors", meta.accent)}>
      <CardContent className="p-4 sm:p-5">
        <div className="flex items-start gap-3">
          <span className="grid size-9 place-items-center rounded-md bg-background/80 ring-1 ring-border shrink-0">
            <Icon className="size-4" />
          </span>

          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <h3 className="font-semibold leading-tight">{meta.title}</h3>
              <Badge variant={meta.badgeVariant}>{meta.badgeLabel}</Badge>
              <Badge variant={screeningEligible ? "success" : "warning"}>
                {screeningEligible ? "Screening eligible" : "Exploratory only"}
              </Badge>
              <Badge variant="outline" className="font-mono tabular-nums">
                score {formatPercent(quality.score, 0)}
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              {demoMode
                ? "The backend is in demo mode. These outputs are placeholders and must not be interpreted clinically."
                : meta.description}
            </p>

            {quality.warnings.length > 0 && (
              <ul className="mt-3 space-y-1.5 text-sm">
                {quality.warnings.map((w) => (
                  <li key={w} className="flex items-start gap-2">
                    <Info className="size-3.5 mt-0.5 shrink-0 text-muted-foreground" />
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            )}

            <Button
              variant="ghost"
              size="sm"
              onClick={() => setOpen((o) => !o)}
              className="mt-3 -ml-2 h-7"
            >
              <ChevronDown
                className={cn("size-3.5 transition-transform", open && "rotate-180")}
              />
              {open ? "Hide" : "Show"} signal breakdown
            </Button>

            {open && (
              <dl className="mt-2 grid sm:grid-cols-2 gap-x-6 gap-y-1.5 text-xs animate-fade-in">
                {Object.entries(quality.metrics).map(([key, value]) => (
                  <div key={key} className="flex justify-between">
                    <dt className="text-muted-foreground">
                      {METRIC_LABELS[key] ?? key}
                    </dt>
                    <dd className="font-mono tabular-nums">
                      {key.endsWith("_brightness")
                        ? value.toFixed(0)
                        : value.toFixed(2)}
                    </dd>
                  </div>
                ))}
              </dl>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
