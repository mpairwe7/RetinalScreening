"""Production-focused API tests."""

from __future__ import annotations

import asyncio
import io
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager

import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image
from pydantic import ValidationError

from app.core.config import get_settings
from app.main import create_app


@pytest.fixture(autouse=True)
def clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _set_env(monkeypatch: pytest.MonkeyPatch, **overrides: str) -> None:
    base = {
        "APP_ENV": "development",
        "MODEL_PATH": "/tmp/missing-model.pth",
        "ALLOW_DEMO_MODE": "true",
        "REQUIRE_PREDICT_API_KEY": "false",
        "PREDICTION_RATE_LIMIT_PER_MINUTE": "60",
        "ALLOW_NON_FUNDUS_OVERRIDE": "false",
        "MINIMUM_FUNDUS_VERDICT": "warn",
        "STRICT_FUNDUS_DEFAULT": "true",
    }
    base.update(overrides)
    for key, value in base.items():
        monkeypatch.setenv(key, value)


def _fundus_like_image() -> bytes:
    rng = np.random.default_rng(seed=42)
    h = w = 256
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = h / 2.0, w / 2.0
    radius = min(h, w) * 0.42
    dist = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    mask = np.clip(1.0 - dist / radius, 0, 1)

    r = (mask * 190 + rng.normal(0, 6, (h, w))).clip(0, 255)
    g = (mask * 90 + rng.normal(0, 4, (h, w))).clip(0, 255)
    b = (mask * 55 + rng.normal(0, 3, (h, w))).clip(0, 255)
    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return buf.getvalue()


def _solid_grey_image() -> bytes:
    img = Image.new("RGB", (224, 224), color=(128, 128, 128))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


@asynccontextmanager
async def _client_for_env(
    monkeypatch: pytest.MonkeyPatch,
    **env: str,
) -> AsyncIterator[AsyncClient]:
    _set_env(monkeypatch, **env)
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        async with app.router.lifespan_context(app):
            yield client


def test_health_reports_demo_mode_as_degraded(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        async with _client_for_env(monkeypatch) as client:
            response = await client.get("/api/v1/health")
            assert response.status_code == 200
            payload = response.json()
            assert payload["status"] == "degraded"
            assert payload["ready"] is False
            assert payload["demo_mode"] is True
            assert payload["model_status"] == "demo"

    asyncio.run(scenario())


def test_readyz_fails_when_only_demo_mode_is_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        async with _client_for_env(monkeypatch) as client:
            response = await client.get("/api/v1/readyz")
            assert response.status_code == 503
            assert response.json()["status"] == "not_ready"

    asyncio.run(scenario())


def test_predict_requires_api_key_when_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        async with _client_for_env(
            monkeypatch,
            REQUIRE_PREDICT_API_KEY="true",
            API_KEY="test-secret",
        ) as client:
            response = await client.post(
                "/api/v1/predict",
                files={"file": ("eye.jpg", _fundus_like_image(), "image/jpeg")},
            )
            assert response.status_code == 401
            assert response.json()["error"]["code"] == "unauthorized"

    asyncio.run(scenario())


def test_predict_enforces_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        async with _client_for_env(
            monkeypatch,
            REQUIRE_PREDICT_API_KEY="true",
            API_KEY="test-secret",
            PREDICTION_RATE_LIMIT_PER_MINUTE="1",
        ) as client:
            headers = {"x-api-key": "test-secret"}
            first = await client.post(
                "/api/v1/predict",
                files={"file": ("eye.jpg", _fundus_like_image(), "image/jpeg")},
                headers=headers,
            )
            second = await client.post(
                "/api/v1/predict",
                files={"file": ("eye.jpg", _fundus_like_image(), "image/jpeg")},
                headers=headers,
            )
            assert first.status_code == 200
            assert second.status_code == 429
            assert second.json()["error"]["code"] == "rate_limit_exceeded"

    asyncio.run(scenario())


def test_predict_returns_demo_outputs_but_marks_them_not_screening_eligible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        async with _client_for_env(monkeypatch) as client:
            response = await client.post(
                "/api/v1/predict",
                files={"file": ("eye.jpg", _fundus_like_image(), "image/jpeg")},
            )
            assert response.status_code == 200, response.text
            body = response.json()
            assert body["success"] is True
            assert body["demo_mode"] is True
            assert body["screening_eligible"] is False
            assert len(body["predictions"]) == 5
            assert body["recommendations"] == []

    asyncio.run(scenario())


def test_predict_rejects_non_fundus_in_strict_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        async with _client_for_env(monkeypatch) as client:
            response = await client.post(
                "/api/v1/predict",
                files={"file": ("solid.png", _solid_grey_image(), "image/png")},
            )
            assert response.status_code == 422, response.text
            body = response.json()
            assert body["error"]["code"] == "not_a_fundus_image"
            assert body["quality"]["verdict"] == "reject"

    asyncio.run(scenario())


def test_predict_blocks_non_fundus_override_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        async with _client_for_env(monkeypatch) as client:
            response = await client.post(
                "/api/v1/predict",
                data={"strict": "false"},
                files={"file": ("solid.png", _solid_grey_image(), "image/png")},
            )
            assert response.status_code == 403, response.text
            assert response.json()["error"]["code"] == "non_fundus_override_disabled"

    asyncio.run(scenario())


def test_predict_non_fundus_can_run_only_when_override_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        async with _client_for_env(
            monkeypatch,
            ALLOW_NON_FUNDUS_OVERRIDE="true",
        ) as client:
            response = await client.post(
                "/api/v1/predict",
                data={"strict": "false"},
                files={"file": ("solid.png", _solid_grey_image(), "image/png")},
            )
            assert response.status_code == 200, response.text
            body = response.json()
            assert body["quality"]["verdict"] == "reject"
            assert body["screening_eligible"] is False
            assert body["recommendations"] == []

    asyncio.run(scenario())


def test_predict_rejects_text_file(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        async with _client_for_env(monkeypatch) as client:
            response = await client.post(
                "/api/v1/predict",
                files={"file": ("readme.txt", io.BytesIO(b"hello"), "text/plain")},
            )
            assert response.status_code == 415

    asyncio.run(scenario())


def test_production_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(
        monkeypatch,
        APP_ENV="production",
        ALLOW_DEMO_MODE="false",
        REQUIRE_PREDICT_API_KEY="true",
    )
    with pytest.raises(ValidationError, match="API_KEY must be configured"):
        create_app()


def test_production_startup_fails_without_weights(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario() -> None:
        _set_env(
            monkeypatch,
            APP_ENV="production",
            ALLOW_DEMO_MODE="false",
            REQUIRE_PREDICT_API_KEY="true",
            API_KEY="test-secret",
        )
        app = create_app()
        with pytest.raises(RuntimeError, match="Model checkpoint not found"):
            async with app.router.lifespan_context(app):
                pass

    asyncio.run(scenario())
