"""Tests for the database wiring (Phase 0).

These tests run against in-memory SQLite so they need no running Postgres and
stay deterministic in CI.
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.base import Base
from app.db.session import get_engine, get_session, session_factory

SQLITE_MEMORY_URL = "sqlite+pysqlite:///:memory:"


def _clear_caches() -> None:
    """Disposes any cached engine, then drops all cached singletons.

    Disposing first matters: dropping the reference alone leaves pooled
    connections open until garbage collection, which surfaces as a
    `ResourceWarning` at an unpredictable point in a later test.
    """
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()
    session_factory.cache_clear()


@pytest.fixture
def sqlite_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Points the cached engine at in-memory SQLite for one test.

    Yields:
        None. Caches are cleared before and after so no test leaks an engine
        into another.
    """
    monkeypatch.setenv("DATABASE_URL", SQLITE_MEMORY_URL)
    _clear_caches()
    yield
    _clear_caches()


def test_engine_uses_configured_url(sqlite_env: None) -> None:
    """The engine is built from `settings.database_url`, not a hard-coded URL."""
    assert get_engine().url.render_as_string() == SQLITE_MEMORY_URL


def test_engine_is_cached(sqlite_env: None) -> None:
    """The engine is created once per process."""
    assert get_engine() is get_engine()


def test_get_session_yields_a_usable_session(sqlite_env: None) -> None:
    """The dependency yields a live session and closes it on exit."""
    sessions = get_session()
    session = next(sessions)

    assert isinstance(session, Session)
    assert session.execute(text("SELECT 1")).scalar_one() == 1

    with pytest.raises(StopIteration):
        next(sessions)


def test_metadata_uses_naming_convention() -> None:
    """Constraint names are deterministic, keeping migrations stable."""
    assert Base.metadata.naming_convention["pk"] == "pk_%(table_name)s"


def test_metadata_is_empty_in_phase_zero() -> None:
    """No ORM models exist yet; Phase 4 introduces the first tables."""
    assert Base.metadata.tables == {}
