"""FastAPI lifespan: load the ML model once at startup, free it on shutdown."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, AsyncIterator

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.inference import InferenceService

if TYPE_CHECKING:
    from fastapi import FastAPI

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: "FastAPI") -> AsyncIterator[None]:
    settings = get_settings()
    log.info("startup.begin", env=settings.app_env, model_path=str(settings.model_path))

    service = InferenceService(settings=settings)
    await service.load()
    app.state.inference = service

    log.info(
        "startup.ready",
        device=service.device,
        model_loaded=service.is_loaded,
        demo_mode=service.demo_mode,
    )
    try:
        yield
    finally:
        log.info("shutdown.begin")
        await service.unload()
        log.info("shutdown.complete")
