import {
  AlarmClock,
  AlertTriangle,
  CalendarCheck,
  ClipboardCheck,
  Stethoscope,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { ClinicalRecommendation, ReferralPriority } from "@/lib/api/types";
import { cn } from "@/lib/utils/cn";

const PRIORITY_META: Record<
  ReferralPriority,
  {
    label: string;
    icon: React.ComponentType<{ className?: string }>;
    badge: "destructive" | "warning" | "info" | "secondary";
    accent: string;
  }
> = {
  urgent: {
    label: "Urgent",
    icon: AlertTriangle,
    badge: "destructive",
    accent: "border-destructive/40 bg-destructive/5",
  },
  soon: {
    label: "Soon",
    icon: AlarmClock,
    badge: "warning",
    accent: "border-warning/40 bg-warning/5",
  },
  routine: {
    label: "Routine",
    icon: CalendarCheck,
    badge: "info",
    accent: "border-info/30 bg-info/5",
  },
  follow_up: {
    label: "Follow-up",
    icon: ClipboardCheck,
    badge: "secondary",
    accent: "border-border/60",
  },
};

interface Props {
  recommendations: ClinicalRecommendation[];
  screeningEligible: boolean;
  demoMode: boolean;
}

export function Recommendations({
  recommendations,
  screeningEligible,
  demoMode,
}: Props) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <Stethoscope className="size-4 text-muted-foreground" />
          Clinical recommendations
        </CardTitle>
        <CardDescription>
          Suggested next steps based on detected conditions and referral priority.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {!screeningEligible ? (
          <p className="text-sm text-muted-foreground py-2">
            Clinical recommendations are hidden because this upload is not screening eligible
            {demoMode ? " while the backend is in demo mode." : "."}
          </p>
        ) : recommendations.length === 0 ? (
          <p className="text-sm text-muted-foreground py-2">
            No specific recommendations. Continue routine screening.
          </p>
        ) : (
          recommendations.map((rec) => {
            const meta = PRIORITY_META[rec.priority];
            const Icon = meta.icon;
            return (
              <div
                key={rec.disease_code}
                className={cn(
                  "rounded-lg border p-4 transition-colors",
                  meta.accent,
                )}
              >
                <div className="flex items-start gap-3">
                  <span className="grid size-9 place-items-center rounded-md bg-background/80 ring-1 ring-border shrink-0">
                    <Icon className="size-4" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <span className="font-semibold">{rec.disease_name}</span>
                      <Badge variant={meta.badge}>{meta.label}</Badge>
                      <Badge variant="outline" className="font-mono text-[10px]">
                        {rec.disease_code}
                      </Badge>
                    </div>
                    <p className="text-sm">{rec.action}</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      {rec.rationale}
                    </p>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
