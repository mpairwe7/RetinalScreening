"use client";

import { Activity, CircleAlert, CircleCheck, CircleDashed } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { useHealth } from "@/lib/hooks/use-health";

export function ApiStatus() {
  const { data, isLoading, isError } = useHealth();

  const variant = isError
    ? ("destructive" as const)
    : !data
      ? ("secondary" as const)
      : !data.ready
        ? ("warning" as const)
        : data.demo_mode
        ? ("warning" as const)
        : ("success" as const);

  const Icon = isError
    ? CircleAlert
    : isLoading || !data
      ? CircleDashed
      : !data.ready || data.demo_mode
        ? Activity
        : CircleCheck;

  const label = isError
    ? "API offline"
    : !data
      ? "Connecting…"
      : !data.ready
        ? `Degraded • ${data.model_status}`
        : data.demo_mode
        ? "Demo mode"
        : `Live • ${data.device}`;

  const tip = isError
    ? "Could not reach the backend. Is the FastAPI server running on port 8080?"
    : data
      ? `v${data.version} • ${data.model_status} • device ${data.device}`
      : "Polling /api/v1/health";

  return (
    <TooltipProvider delayDuration={150}>
      <Tooltip>
        <TooltipTrigger asChild>
          <Badge variant={variant} className="cursor-default font-medium">
            <Icon className={isLoading ? "size-3 animate-spin" : "size-3"} />
            {label}
          </Badge>
        </TooltipTrigger>
        <TooltipContent>{tip}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
