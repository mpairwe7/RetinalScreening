"use client";

import { create } from "zustand";
import { devtools } from "zustand/middleware";
import type { PredictionResponse } from "@/lib/api/types";

export interface AnalysisRecord {
  response: PredictionResponse;
  previewUrl: string;
  filename: string;
  receivedAt: number;
}

interface AnalysisState {
  current: AnalysisRecord | null;
  history: AnalysisRecord[];
  pending: boolean;
  error: string | null;
  setAnalysis: (record: Omit<AnalysisRecord, "receivedAt">) => void;
  setPending: (pending: boolean) => void;
  setError: (error: string | null) => void;
  clear: () => void;
}

const HISTORY_LIMIT = 8;

export const useAnalysisStore = create<AnalysisState>()(
  devtools(
    (set, get) => ({
      current: null,
      history: [],
      pending: false,
      error: null,
      setAnalysis: ({ response, previewUrl, filename }) => {
        const record: AnalysisRecord = {
          response,
          previewUrl,
          filename,
          receivedAt: Date.now(),
        };
        const previous = get().current;
        if (previous && previous.previewUrl !== previewUrl) {
          URL.revokeObjectURL(previous.previewUrl);
        }
        set({
          current: record,
          history: [record, ...get().history].slice(0, HISTORY_LIMIT),
          error: null,
        });
      },
      setPending: (pending) => set({ pending }),
      setError: (error) => set({ error }),
      clear: () => {
        const previous = get().current;
        if (previous) URL.revokeObjectURL(previous.previewUrl);
        set({ current: null, error: null });
      },
    }),
    { name: "analysis-store" },
  ),
);
