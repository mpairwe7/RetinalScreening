"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api/client";
import { queryKeys } from "@/lib/api/query-keys";

export function useDiseases() {
  return useQuery({
    queryKey: queryKeys.diseases,
    queryFn: ({ signal }) => api.diseases(signal),
    staleTime: 1000 * 60 * 60,
  });
}
