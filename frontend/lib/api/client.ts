import {
  ApiError,
  type ApiErrorBody,
  type DiseaseListResponse,
  type HealthResponse,
  type PredictionResponse,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE?.replace(/\/$/, "") ?? "/api/backend";

async function request<T>(
  path: string,
  init: RequestInit = {},
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    signal,
    headers: {
      Accept: "application/json",
      ...(init.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let body: ApiErrorBody | undefined;
    try {
      body = (await response.json()) as ApiErrorBody;
    } catch {
      // ignore — fall through to generic error
    }
    throw new ApiError(
      body?.error?.message ?? `Request failed (${response.status})`,
      response.status,
      body?.error?.code ?? `http_${response.status}`,
      body?.error?.field ?? null,
      body?.error?.details ?? null,
      body?.quality,
    );
  }
  return (await response.json()) as T;
}

export interface PredictArgs {
  file: File;
  threshold?: number;
  topK?: number;
  /** When true (default), the backend 422s clearly non-fundus images. */
  strict?: boolean;
  signal?: AbortSignal;
}

export const api = {
  health(signal?: AbortSignal): Promise<HealthResponse> {
    return request<HealthResponse>("/health", {}, signal);
  },

  diseases(signal?: AbortSignal): Promise<DiseaseListResponse> {
    return request<DiseaseListResponse>("/diseases", {}, signal);
  },

  async predict({
    file,
    threshold,
    topK,
    strict = true,
    signal,
  }: PredictArgs): Promise<PredictionResponse> {
    const form = new FormData();
    form.append("file", file);
    if (threshold !== undefined) form.append("threshold", threshold.toString());
    if (topK !== undefined) form.append("top_k", topK.toString());
    form.append("strict", strict ? "true" : "false");
    return request<PredictionResponse>(
      "/predict",
      { method: "POST", body: form },
      signal,
    );
  },
};
