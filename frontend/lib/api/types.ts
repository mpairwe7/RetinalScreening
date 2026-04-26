// Mirrors backend Pydantic schemas in app/schemas/

export type DiseaseCategory =
  | "vascular"
  | "structural"
  | "inflammatory"
  | "infectious"
  | "glaucoma"
  | "myopia"
  | "neoplastic"
  | "other";

export type ReferralPriority = "urgent" | "soon" | "routine" | "follow_up";

export type ConfidenceLevel =
  | "very_high"
  | "high"
  | "moderate"
  | "low"
  | "very_low";

export type QualityVerdict = "accept" | "warn" | "reject";

export interface FundusQualityResult {
  score: number;
  verdict: QualityVerdict;
  is_likely_fundus: boolean;
  warnings: string[];
  metrics: Record<string, number>;
}

export interface Disease {
  code: string;
  name: string;
  category: DiseaseCategory;
  referral_priority: ReferralPriority;
}

export interface DiseaseListResponse {
  total: number;
  diseases: Disease[];
}

export interface Prediction {
  code: string;
  name: string;
  probability: number;
  rank: number;
  confidence_level: ConfidenceLevel;
  above_threshold: boolean;
}

export interface UncertaintyMetrics {
  entropy: number;
  variance: number;
  confidence_gap: number;
  reliability_score: number;
}

export interface ClinicalRecommendation {
  disease_code: string;
  disease_name: string;
  priority: ReferralPriority;
  action: string;
  rationale: string;
}

export interface ImageMeta {
  filename: string | null;
  content_type: string;
  size_bytes: number;
  width: number;
  height: number;
}

export interface PredictionResponse {
  success: true;
  request_id: string;
  image: ImageMeta;
  quality: FundusQualityResult;
  screening_eligible: boolean;
  device: string;
  demo_mode: boolean;
  inference_ms: number;
  threshold: number;
  top_k: number;
  predictions: Prediction[];
  detected: Prediction[];
  uncertainty: UncertaintyMetrics;
  recommendations: ClinicalRecommendation[];
  probabilities: Record<string, number>;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  ready: boolean;
  version: string;
  model_loaded: boolean;
  demo_mode: boolean;
  model_status: string;
  device: string;
  uptime_seconds: number;
}

export interface ApiErrorBody {
  success: false;
  error: {
    code: string;
    message: string;
    field?: string | null;
    details?: Record<string, unknown> | null;
  };
  quality?: FundusQualityResult;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code: string,
    public readonly field?: string | null,
    public readonly details?: Record<string, unknown> | null,
    /** Quality breakdown sent with `not_a_fundus_image` rejections (HTTP 422). */
    public readonly quality?: FundusQualityResult,
  ) {
    super(message);
    this.name = "ApiError";
  }
}
