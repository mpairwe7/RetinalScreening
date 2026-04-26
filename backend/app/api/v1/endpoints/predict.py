"""Prediction endpoint — multipart upload → typed PredictionResponse."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from app.api.deps import (
    InferenceDep,
    PredictAccessDep,
    PredictRateLimitDep,
    SettingsDep,
)
from app.core.logging import get_logger
from app.schemas.prediction import FundusQualityResult, ImageMeta, PredictionResponse
from app.services.image_quality import FundusQuality, assess_fundus
from app.services.preprocessing import decode_image

router = APIRouter(tags=["prediction"])
log = get_logger(__name__)

_ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
_VERDICT_RANK = {"reject": 0, "warn": 1, "accept": 2}


@router.post(
    "/predict",
    response_model=PredictionResponse,
    summary="Run multi-label retinal disease classification on a fundus image",
    status_code=status.HTTP_200_OK,
    responses={
        401: {"description": "Prediction access requires a valid API key."},
        422: {
            "description": "Image rejected by the fundus quality gate (in strict mode)."
        },
        429: {"description": "Prediction rate limit exceeded."},
    },
)
async def predict(
    inference: InferenceDep,
    settings: SettingsDep,
    _: PredictAccessDep,
    __: PredictRateLimitDep,
    file: Annotated[UploadFile, File(description="Retinal fundus image (JPEG/PNG/WebP)")],
    threshold: Annotated[float | None, Form(ge=0.0, le=1.0)] = None,
    top_k: Annotated[int | None, Form(ge=1, le=45)] = None,
    strict: Annotated[
        bool | None,
        Form(
            description=(
                "When true (default), reject images that clearly aren't fundus photographs "
                "with a 422. When false, run prediction anyway and return the warning."
            )
        ),
    ] = None,
) -> PredictionResponse:
    if file.content_type not in _ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported content type: {file.content_type}. Use JPEG/PNG/WebP.",
        )

    contents = await file.read()
    if len(contents) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.max_upload_bytes} bytes.",
        )
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file."
        )

    try:
        image = decode_image(contents, max_pixels=settings.max_upload_pixels)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    image_meta = ImageMeta(
        filename=file.filename,
        content_type=file.content_type,
        size_bytes=len(contents),
        width=image.width,
        height=image.height,
    )

    quality = assess_fundus(image)
    log.info(
        "predict.quality",
        filename=file.filename,
        verdict=quality.verdict,
        score=round(quality.score, 3),
        warnings=quality.warnings,
    )

    strict_mode = settings.strict_fundus_default if strict is None else strict
    below_quality_gate = (
        _VERDICT_RANK[quality.verdict] < _VERDICT_RANK[settings.minimum_fundus_verdict]
    )
    if below_quality_gate and not strict_mode and not settings.allow_non_fundus_override:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "non_fundus_override_disabled",
                "message": "Non-fundus override is disabled for this deployment.",
            },
        )

    if below_quality_gate and strict_mode:
        return _rejection_response(quality)

    return await inference.predict(
        image=image,
        image_meta=image_meta,
        threshold=threshold if threshold is not None else settings.prediction_threshold,
        top_k=top_k if top_k is not None else settings.top_k_default,
        quality=quality,
    )


def _rejection_response(quality: FundusQuality) -> JSONResponse:
    """Return a structured 422 explaining why the image was rejected.

    Carries the full FundusQualityResult so the frontend can show signal-level
    detail without losing structure to string serialization.
    """
    quality_payload = FundusQualityResult(
        score=quality.score,
        verdict=quality.verdict,
        is_likely_fundus=quality.is_likely_fundus,
        warnings=quality.warnings,
        metrics=quality.metrics,
    ).model_dump()

    body: dict[str, Any] = {
        "success": False,
        "error": {
            "code": "not_a_fundus_image",
            "message": (
                "The uploaded image does not appear to be a retinal fundus photograph. "
                "Submit a fundus image, or use a deployment that explicitly enables "
                "non-fundus override for debugging."
            ),
            "field": "file",
        },
        "quality": quality_payload,
    }
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content=body)
