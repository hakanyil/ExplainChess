"""Fixtures for engine tests.

These tests drive a real Stockfish process — mocking a UCI engine would only
assert that our mock behaves like our mock.

Tests that need the engine request the `engine` or `stockfish_path` fixture,
which skips when the binary is absent so a fresh checkout can still run the
rest of the suite. CI installs it via `scripts/download_stockfish.sh`, so there
these tests always run. Tests needing no engine request neither fixture and
always run.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest

from app.config import get_settings
from app.engine import StockfishClient

#: Shallow, but deep enough to find the short forced mates used in fixtures.
#: Every extra ply multiplies search time across the whole engine suite.
TEST_DEPTH = 10


@pytest.fixture(scope="session")
def engine_depth() -> int:
    """Returns the search depth engine tests use."""
    return TEST_DEPTH


@pytest.fixture(scope="session")
def stockfish_path() -> Path:
    """Returns the Stockfish binary path, skipping the test if it is missing.

    Returns:
        Path to an existing Stockfish binary.
    """
    path = get_settings().stockfish_path
    if not path.exists():
        pytest.skip(f"Stockfish not found at {path}; run scripts/download_stockfish.sh")
    return path


@pytest.fixture(scope="session")
def engine(stockfish_path: Path, engine_depth: int) -> Iterator[StockfishClient]:
    """Yields one shared engine process for the whole test session.

    Starting Stockfish costs far more than any single analysis, so the process
    is shared. `threads=1` keeps scores reproducible across runs.

    Args:
        stockfish_path: Verified path to the engine binary.
        engine_depth: Search depth for this session.

    Yields:
        An open `StockfishClient`.
    """
    with StockfishClient(
        path=stockfish_path, depth=engine_depth, threads=1, hash_mb=16
    ) as client:
        yield client
