"use client";

import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, type PredictArgs } from "@/lib/api/client";
import { ApiError, type PredictionResponse } from "@/lib/api/types";
import { useAnalysisStore } from "@/lib/stores/analysis-store";

export function usePredict() {
  const setAnalysis = useAnalysisStore((s) => s.setAnalysis);
  const setError = useAnalysisStore((s) => s.setError);
  const setPending = useAnalysisStore((s) => s.setPending);

  return useMutation<PredictionResponse, ApiError, PredictArgs>({
    mutationFn: (args) => api.predict(args),
    onMutate: () => {
      setPending(true);
      setError(null);
    },
    onSuccess: (data, variables) => {
      setAnalysis({
        response: data,
        previewUrl: URL.createObjectURL(variables.file),
        filename: variables.file.name,
      });
      if (data.demo_mode) {
        toast.warning("Running in demo mode", {
          description:
            "No live production weights are loaded. Outputs are placeholders for workflow testing only.",
        });
      } else if (!data.screening_eligible) {
        toast.error("Image blocked by safety gate", {
          description:
            "This upload is not clinically reviewable. Inspect the fundus quality warnings before retrying.",
          duration: 7000,
        });
      } else if (data.quality.verdict === "warn") {
        toast.warning("Low fundus image quality", {
          description: data.quality.warnings[0] ?? "See the warnings panel below.",
          duration: 6000,
        });
      } else {
        toast.success("Analysis complete", {
          description: `${data.detected.length} condition${data.detected.length === 1 ? "" : "s"} detected in ${Math.round(data.inference_ms)}ms`,
        });
      }
    },
    onError: (error) => {
      let message = error.message;
      if (error.code === "not_a_fundus_image") {
        message =
          "This image does not appear to be a retinal fundus photograph. Upload a real fundus image and try again.";
      } else if (error.code === "non_fundus_override_disabled") {
        message = "This deployment does not allow bypassing the non-fundus safety gate.";
      } else if (error.code === "rate_limit_exceeded") {
        message = "Too many prediction requests. Wait briefly before retrying.";
      } else if (error.code === "unauthorized") {
        message = "Prediction access is not authorized for this deployment.";
      }
      setError(message);
      toast.error("Analysis blocked", { description: message, duration: 7000 });
    },
    onSettled: () => setPending(false),
  });
}
