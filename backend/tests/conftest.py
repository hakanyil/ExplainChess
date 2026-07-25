"""Shared pytest fixtures.

Tests must be deterministic and must never depend on a developer's local
environment, so settings are pinned here rather than read from a `.env` file.
"""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    """Returns settings pinned to the test environment.

    Returns:
        A `Settings` instance with `environment="test"` and datastore URLs that
        point at nothing real — Phase 0 tests do no I/O.
    """
    return Settings(
        environment="test",
        debug=False,
        database_url="postgresql+psycopg://test:test@localhost:5432/test",
        redis_url="redis://localhost:6379/1",
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """Builds a FastAPI application wired to the test settings.

    Args:
        settings: The pinned test settings.

    Returns:
        A fresh `FastAPI` instance.
    """
    return create_app(settings=settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """Yields an HTTP test client for the application.

    Args:
        app: The application under test.

    Yields:
        A `TestClient` bound to `app`.
    """
    with TestClient(app) as test_client:
        yield test_client
