"""Common response envelopes."""

from __future__ import annotations

from typing import Any
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ErrorDetail(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str = Field(description="Machine-readable error code, e.g. 'invalid_image'")
    message: str = Field(description="Human-readable error message")
    field: str | None = Field(default=None, description="Field path if validation error")
    details: dict[str, Any] | None = Field(
        default=None,
        description="Structured error context for clients that need richer handling.",
    )


class ErrorResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    success: Literal[False] = False
    error: ErrorDetail
