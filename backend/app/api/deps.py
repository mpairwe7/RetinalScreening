"""FastAPI dependencies — keeps endpoints thin and testable."""

from __future__ import annotations

import hashlib
import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.services.inference import InferenceService


async def inference_service(request: Request) -> InferenceService:
    return request.app.state.inference  # type: ignore[no-any-return]


async def settings_dependency() -> Settings:
    return get_settings()


def _extract_api_key(request: Request) -> str | None:
    header_value = request.headers.get("x-api-key")
    if header_value:
        return header_value.strip()

    auth = request.headers.get("authorization")
    if auth and auth.lower().startswith("bearer "):
        return auth[7:].strip()

    return None


def _client_identifier(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    client_ip = (
        forwarded_for.split(",")[0].strip()
        if forwarded_for
        else request.client.host if request.client else "unknown"
    )
    provided_key = _extract_api_key(request)
    if not provided_key:
        return client_ip

    fingerprint = hashlib.sha256(provided_key.encode("utf-8")).hexdigest()[:12]
    return f"{client_ip}:{fingerprint}"


async def verify_predict_access(
    request: Request,
    settings: Settings = Depends(settings_dependency),
) -> None:
    if not settings.predict_api_key_required:
        return

    provided = _extract_api_key(request)
    expected = settings.api_key.get_secret_value() if settings.api_key else None
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": "unauthorized",
                "message": "A valid API key is required for prediction requests.",
            },
        )


async def enforce_predict_rate_limit(
    request: Request,
    settings: Settings = Depends(settings_dependency),
) -> None:
    if settings.prediction_rate_limit_per_minute <= 0:
        return

    limiter = request.app.state.predict_limiter
    if not isinstance(limiter, SlidingWindowRateLimiter):
        return

    decision = limiter.check(_client_identifier(request))
    if decision.allowed:
        return

    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail={
            "code": "rate_limit_exceeded",
            "message": "Too many prediction requests. Please retry later.",
            "retry_after_seconds": decision.retry_after_seconds,
        },
        headers={"Retry-After": str(decision.retry_after_seconds)},
    )


SettingsDep = Annotated[Settings, Depends(settings_dependency)]
InferenceDep = Annotated[InferenceService, Depends(inference_service)]
PredictAccessDep = Annotated[None, Depends(verify_predict_access)]
PredictRateLimitDep = Annotated[None, Depends(enforce_predict_rate_limit)]
