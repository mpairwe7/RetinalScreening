"""v1 router — aggregate all endpoints under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import diseases, health, predict

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(diseases.router)
api_router.include_router(predict.router)
