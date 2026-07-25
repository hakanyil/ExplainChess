"""Tests for application settings."""

from pathlib import Path

import pytest

from app.config import BACKEND_DIR, Settings, default_stockfish_path


def test_default_stockfish_path_points_into_backend_bin() -> None:
    """The default matches where `scripts/download_stockfish.sh` installs."""
    path = default_stockfish_path()

    assert path.parent == BACKEND_DIR / "bin"
    assert path.stem == "stockfish"


def test_default_stockfish_path_is_absolute() -> None:
    """The path must not depend on the current working directory.

    The CLI, the API, and Celery workers each run from a different directory;
    a relative engine path would resolve differently in each.
    """
    assert default_stockfish_path().is_absolute()


def test_stockfish_path_is_overridable(monkeypatch: pytest.MonkeyPatch) -> None:
    """A system-wide Stockfish can be used instead of the downloaded one."""
    monkeypatch.setenv("STOCKFISH_PATH", "/usr/local/bin/stockfish")

    assert Settings().stockfish_path == Path("/usr/local/bin/stockfish")


def test_stockfish_path_is_coerced_to_path() -> None:
    """The setting is a `Path`, not a string, so callers can use path methods."""
    assert isinstance(Settings().stockfish_path, Path)
