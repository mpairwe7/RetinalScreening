"""FastAPI application factory."""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import __version__
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.lifespan import lifespan
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import SlidingWindowRateLimiter
from app.schemas.common import ErrorDetail, ErrorResponse


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp, *, is_production: bool) -> None:
        self.app = app
        self.is_production = is_production

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        request_id = headers.get("x-request-id") or uuid.uuid4().hex
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=scope["method"],
            path=scope["path"],
        )

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                response_headers = MutableHeaders(scope=message)
                response_headers["X-Request-ID"] = request_id
                response_headers["X-Content-Type-Options"] = "nosniff"
                response_headers["X-Frame-Options"] = "DENY"
                response_headers["Referrer-Policy"] = "no-referrer"
                response_headers["Permissions-Policy"] = (
                    "camera=(), microphone=(), geolocation=()"
                )
                if self.is_production:
                    response_headers["Strict-Transport-Security"] = (
                        "max-age=63072000; includeSubDomains; preload"
                    )
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            structlog.contextvars.clear_contextvars()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings)
    log = get_logger(__name__)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Production REST API for retinal disease classification. "
            "Multi-label classification across 45 conditions using a "
            "SceneGraphTransformer model."
        ),
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    app.state.predict_limiter = SlidingWindowRateLimiter(
        limit=settings.prediction_rate_limit_per_minute,
        window_seconds=60,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestContextMiddleware, is_production=settings.is_production)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        log.warning("http_error", path=request.url.path, status=exc.status_code, detail=exc.detail)
        code = f"http_{exc.status_code}"
        message = str(exc.detail)
        field: str | None = None
        details: dict[str, Any] | None = None
        if isinstance(exc.detail, dict):
            code = str(exc.detail.get("code") or code)
            message = str(exc.detail.get("message") or message)
            field_value = exc.detail.get("field")
            field = str(field_value) if field_value is not None else None
            details = {
                key: value
                for key, value in exc.detail.items()
                if key not in {"code", "message", "field"}
            } or None
        body = ErrorResponse(
            error=ErrorDetail(code=code, message=message, field=field, details=details)
        )
        return JSONResponse(content=body.model_dump(), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else None
        body = ErrorResponse(
            error=ErrorDetail(
                code="validation_error",
                message=first["msg"] if first else "Invalid request",
                field=".".join(str(p) for p in first["loc"]) if first else None,
                details={"errors": exc.errors()},
            )
        )
        return JSONResponse(
            content=body.model_dump(), status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
        )

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception) -> JSONResponse:
        log.error("unhandled_exception", path=request.url.path, error=str(exc), exc_info=True)
        body = ErrorResponse(
            error=ErrorDetail(code="internal_error", message="An unexpected error occurred.")
        )
        return JSONResponse(
            content=body.model_dump(), status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "api": "/api/v1",
        }

    app.include_router(api_router)
    return app


app = create_app()
