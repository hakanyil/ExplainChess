"""Application settings.

All configuration is environment-driven. Values fall back to local-development
defaults so the app boots without a `.env` file, but nothing secret ever has a
usable default.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "test", "production"]

#: The `backend/` directory, resolved from this file's location so the default
#: engine path works regardless of the current working directory.
BACKEND_DIR = Path(__file__).resolve().parent.parent


def default_stockfish_path() -> Path:
    """Returns the path `scripts/download_stockfish.sh` installs the engine to.

    Returns:
        `backend/bin/stockfish`, with a `.exe` suffix on Windows.
    """
    return BACKEND_DIR / "bin" / ("stockfish.exe" if os.name == "nt" else "stockfish")


class Settings(BaseSettings):
    """Runtime configuration for the ExplainChess backend.

    Settings are read from the process environment, falling back to a `.env`
    file in the backend directory or at the repository root. Unknown
    environment variables are ignored so the same `.env` can serve several
    services.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "ExplainChess"
    version: str = "0.0.0"
    environment: Environment = "local"
    debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    # Datastores
    database_url: str = (
        "postgresql+psycopg://explainchess:explainchess@localhost:5432/explainchess"
    )
    redis_url: str = "redis://localhost:6379/0"

    # Engine
    stockfish_path: Path = Field(default_factory=default_stockfish_path)


@lru_cache
def get_settings() -> Settings:
    """Returns the cached application settings.

    Returns:
        A singleton `Settings` instance built from the environment.
    """
    return Settings()
