"use client";

import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";

interface SettingsState {
  threshold: number;
  topK: number;
  showAllProbabilities: boolean;
  setThreshold: (value: number) => void;
  setTopK: (value: number) => void;
  toggleShowAllProbabilities: () => void;
}

export const useSettingsStore = create<SettingsState>()(
  devtools(
    persist(
      (set) => ({
        threshold: 0.5,
        topK: 5,
        showAllProbabilities: false,
        setThreshold: (threshold) => set({ threshold }),
        setTopK: (topK) => set({ topK }),
        toggleShowAllProbabilities: () =>
          set((state) => ({ showAllProbabilities: !state.showAllProbabilities })),
      }),
      { name: "retinal-screening:settings" },
    ),
    { name: "settings-store" },
  ),
);
