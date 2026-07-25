"""Smoke tests for the application skeleton (Phase 0)."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings


def test_health_returns_ok(client: TestClient) -> None:
    """`GET /health` reports a healthy service."""
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app"] == "ExplainChess"
    assert body["environment"] == "test"


def test_openapi_schema_is_served(client: TestClient) -> None:
    """The OpenAPI document builds, proving every route is well-typed."""
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/health" in response.json()["paths"]


def test_settings_are_cached() -> None:
    """`get_settings` returns a singleton so config is read once per process."""
    assert get_settings() is get_settings()


def test_settings_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Environment variables override the built-in defaults."""
    monkeypatch.setenv("REDIS_URL", "redis://example:6379/7")

    settings = Settings()

    assert settings.redis_url == "redis://example:6379/7"
    assert settings.api_v1_prefix == "/api/v1"
