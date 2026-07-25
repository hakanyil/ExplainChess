"""Engine and session lifecycle.

The engine is created lazily and cached, so importing this module never opens a
connection. That keeps tests and CLI commands fast and lets tooling (Alembic,
`ruff`, `mypy`) import the app without a running database.
"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Returns the process-wide SQLAlchemy engine.

    Returns:
        A cached `Engine` bound to `settings.database_url`. Connections are
        checked with a ping before use so stale pooled sockets do not surface
        as request errors.
    """
    settings = get_settings()
    return create_engine(settings.database_url, pool_pre_ping=True)


@lru_cache
def session_factory() -> sessionmaker[Session]:
    """Returns the cached session factory bound to the engine.

    Returns:
        A `sessionmaker` producing sessions that keep attribute access valid
        after commit.
    """
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """Yields a database session, closing it afterwards.

    Intended for use as a FastAPI dependency.

    Yields:
        An open `Session` that is closed when the caller finishes.
    """
    with session_factory()() as session:
        yield session
