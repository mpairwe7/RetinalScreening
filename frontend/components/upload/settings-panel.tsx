"use client";

import { Settings2 } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useSettingsStore } from "@/lib/stores/settings-store";

export function SettingsPanel() {
  const threshold = useSettingsStore((s) => s.threshold);
  const topK = useSettingsStore((s) => s.topK);
  const setThreshold = useSettingsStore((s) => s.setThreshold);
  const setTopK = useSettingsStore((s) => s.setTopK);

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <Settings2 className="size-4 text-muted-foreground" />
          Inference settings
        </CardTitle>
        <CardDescription>Tune the prediction filter and ranking.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label
              htmlFor="threshold"
              className="text-sm font-medium leading-none"
            >
              Detection threshold
            </label>
            <span className="text-sm font-mono tabular-nums text-muted-foreground">
              {(threshold * 100).toFixed(0)}%
            </span>
          </div>
          <input
            id="threshold"
            type="range"
            min="0.1"
            max="0.95"
            step="0.05"
            value={threshold}
            onChange={(e) => setThreshold(Number(e.target.value))}
            className="w-full h-2 rounded-full appearance-none cursor-pointer bg-secondary accent-primary"
          />
          <p className="text-xs text-muted-foreground">
            Probabilities at or above this value are flagged as detected conditions.
          </p>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <label htmlFor="topk" className="text-sm font-medium leading-none">
              Top K predictions
            </label>
            <span className="text-sm font-mono tabular-nums text-muted-foreground">
              {topK}
            </span>
          </div>
          <input
            id="topk"
            type="range"
            min="3"
            max="15"
            step="1"
            value={topK}
            onChange={(e) => setTopK(Number(e.target.value))}
            className="w-full h-2 rounded-full appearance-none cursor-pointer bg-secondary accent-primary"
          />
          <p className="text-xs text-muted-foreground">
            How many ranked predictions to display in the results dashboard.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
