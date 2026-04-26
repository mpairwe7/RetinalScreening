"""Application settings loaded from environment via Pydantic v2."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Retinal Screening API"
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    host: str = "0.0.0.0"
    port: int = 8080

    model_path: Path = Path("../models/best_model_mobile.pth")
    model_sha256: str | None = None
    model_device: Literal["auto", "cpu", "cuda"] = "auto"
    allow_unsafe_model_deserialization: bool = False
    allow_demo_mode: bool | None = None
    expose_api_docs: bool = False

    prediction_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    top_k_default: int = Field(default=5, ge=1, le=45)
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)
    max_upload_pixels: int = Field(default=16_000_000, ge=224 * 224)
    prediction_rate_limit_per_minute: int = Field(default=60, ge=0, le=10_000)
    api_key: SecretStr | None = None
    require_predict_api_key: bool | None = None
    strict_fundus_default: bool = True
    allow_non_fundus_override: bool = False
    minimum_fundus_verdict: Literal["warn", "accept"] = "warn"

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def _validate_runtime_requirements(self) -> Settings:
        if self.model_sha256 and not re.fullmatch(r"[0-9a-fA-F]{64}", self.model_sha256):
            raise ValueError("MODEL_SHA256 must be a 64-character hexadecimal SHA-256 digest.")
        if self.predict_api_key_required and self.api_key is None:
            raise ValueError(
                "API_KEY must be configured when predict authentication is required."
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def docs_enabled(self) -> bool:
        return self.expose_api_docs or not self.is_production

    @property
    def demo_mode_enabled(self) -> bool:
        if self.allow_demo_mode is not None:
            return self.allow_demo_mode
        return not self.is_production

    @property
    def predict_api_key_required(self) -> bool:
        if self.require_predict_api_key is not None:
            return self.require_predict_api_key
        return self.is_production


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
