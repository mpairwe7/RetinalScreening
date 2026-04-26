"""Health and metadata endpoints."""

from __future__ import annotations

import time

from fastapi import APIRouter, Response, status

from app import __version__
from app.api.deps import InferenceDep
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])

_STARTED_AT = time.monotonic()


@router.get("/health", response_model=HealthResponse, summary="Liveness & readiness")
async def health(inference: InferenceDep) -> HealthResponse:
    return HealthResponse(
        status="ok" if inference.is_ready else "degraded",
        ready=inference.is_ready,
        version=__version__,
        model_loaded=inference.is_loaded,
        demo_mode=inference.demo_mode,
        model_status=inference.model_status,
        device=inference.device,
        uptime_seconds=time.monotonic() - _STARTED_AT,
    )


@router.get("/livez", include_in_schema=False)
async def livez() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz", include_in_schema=False)
async def readyz(inference: InferenceDep, response: Response) -> dict[str, str]:
    if not inference.is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready"}
    return {"status": "ready"}
