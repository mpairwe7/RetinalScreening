"""Health-check schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["ok", "degraded"] = Field(
        description="`ok` when fully operational, `degraded` when running in demo mode"
    )
    ready: bool = Field(description="Whether the service is ready for live clinical inference.")
    version: str
    model_loaded: bool
    demo_mode: bool
    model_status: str
    device: str
    uptime_seconds: float
