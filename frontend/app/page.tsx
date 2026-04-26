import { Sparkles } from "lucide-react";
import { AnalysisDashboard } from "@/components/analysis/analysis-dashboard";
import { Badge } from "@/components/ui/badge";
import { ImageUploader } from "@/components/upload/image-uploader";
import { SettingsPanel } from "@/components/upload/settings-panel";

export default function HomePage() {
  return (
    <div className="relative">
      <div className="absolute inset-x-0 top-0 -z-10 h-[480px] gradient-mesh" />
      <div className="container py-10 lg:py-14 space-y-10">
        <section className="max-w-3xl">
          <Badge variant="info" className="mb-4">
            <Sparkles className="size-3" />
            45-class multi-label classifier
          </Badge>
          <h1 className="text-balance text-4xl sm:text-5xl font-semibold tracking-tight leading-[1.05]">
            AI-assisted retinal image triage,{" "}
            <span className="bg-gradient-to-r from-primary via-info to-success bg-clip-text text-transparent">
              with visible safety gates.
            </span>
          </h1>
          <p className="text-balance mt-4 text-lg text-muted-foreground">
            Upload a fundus image and the SceneGraphTransformer model returns ranked
            predictions, heuristic uncertainty cues, and screening guidance for
            qualified clinical review.
          </p>
        </section>

        <section className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
          <div className="space-y-4 min-w-0">
            <ImageUploader />
            <AnalysisDashboard />
          </div>
          <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
            <SettingsPanel />
            <DisclaimerCard />
          </aside>
        </section>
      </div>
    </div>
  );
}

function DisclaimerCard() {
  return (
    <div className="rounded-xl border border-warning/30 bg-warning/5 p-4">
      <p className="text-sm font-semibold text-warning mb-1">Clinical disclaimer</p>
      <p className="text-xs text-muted-foreground leading-relaxed">
        This tool provides AI-assisted screening only and is not a medical device.
        All findings must be verified and acted upon by a qualified
        ophthalmologist. Predictions are probabilistic and may produce false
        positives or negatives.
      </p>
    </div>
  );
}
