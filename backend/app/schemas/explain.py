"""Explainability schemas — heatmap responses for visual model interpretability."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.prediction import PredictionResponse

ExplanationMethod = Literal["gradcam", "integrated_gradients"]


class HeatmapOverlay(BaseModel):
    model_config = ConfigDict(frozen=True)

    method: ExplanationMethod
    target_code: str = Field(description="Disease the heatmap was computed against")
    width: int
    height: int
    image_base64: str = Field(
        description="Base64-encoded PNG of the heatmap overlaid on the input image"
    )


class ExplanationResponse(PredictionResponse):
    model_config = ConfigDict(frozen=True)

    overlays: list[HeatmapOverlay]
