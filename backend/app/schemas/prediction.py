"""Prediction request/response schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.disease import ReferralPriority

ConfidenceLevel = Literal["very_high", "high", "moderate", "low", "very_low"]
QualityVerdict = Literal["accept", "warn", "reject"]


class FundusQualityResult(BaseModel):
    """Pre-prediction sanity check on whether the upload looks like a fundus image."""

    model_config = ConfigDict(frozen=True)

    score: float = Field(ge=0.0, le=1.0, description="Composite fundus-likelihood score in [0,1]")
    verdict: QualityVerdict = Field(
        description=(
            "`accept` — clearly fundus, run silently. "
            "`warn` — uncertain, run with a UI warning. "
            "`reject` — clearly not fundus; the prediction was skipped (or only ran in non-strict mode)."
        )
    )
    is_likely_fundus: bool
    warnings: list[str] = Field(
        default_factory=list,
        description="Human-readable reasons the image looked off; empty when accept",
    )
    metrics: dict[str, float] = Field(
        default_factory=dict,
        description="Per-signal scores and supporting measurements",
    )


class Prediction(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str = Field(description="Disease code, e.g. 'DR'")
    name: str = Field(description="Full disease name")
    probability: float = Field(ge=0.0, le=1.0)
    rank: int = Field(ge=1, description="1-indexed rank by descending probability")
    confidence_level: ConfidenceLevel
    above_threshold: bool


class UncertaintyMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)

    entropy: float = Field(ge=0.0, description="Shannon entropy of the probability distribution")
    variance: float = Field(ge=0.0)
    confidence_gap: float = Field(
        ge=0.0,
        description="Difference between top-1 and top-2 probability — larger means more confident",
    )
    reliability_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Composite 0-1 score; higher means the prediction is more trustworthy",
    )


class ClinicalRecommendation(BaseModel):
    model_config = ConfigDict(frozen=True)

    disease_code: str
    disease_name: str
    priority: ReferralPriority
    action: str = Field(description="Suggested clinical action")
    rationale: str


class ImageMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    filename: str | None
    content_type: str
    size_bytes: int
    width: int
    height: int


class PredictionResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    success: Literal[True] = True
    request_id: str
    image: ImageMeta
    quality: FundusQualityResult
    screening_eligible: bool = Field(
        description=(
            "Whether this result should be treated as clinically reviewable. "
            "False for demo mode or non-fundus uploads."
        )
    )
    device: str
    demo_mode: bool
    inference_ms: float = Field(ge=0.0)
    threshold: float = Field(ge=0.0, le=1.0)
    top_k: int = Field(ge=1, le=45)
    predictions: list[Prediction] = Field(description="Top-K predictions, descending probability")
    detected: list[Prediction] = Field(description="Predictions above threshold")
    uncertainty: UncertaintyMetrics
    recommendations: list[ClinicalRecommendation]
    probabilities: dict[str, float] = Field(
        description="All 45 class probabilities keyed by disease code"
    )
