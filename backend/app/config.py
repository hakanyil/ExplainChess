"""Application settings.

All configuration is environment-driven. Values fall back to local-development
defaults so the app boots without a `.env` file, but nothing secret ever has a
usable default.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "test", "production"]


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


@lru_cache
def get_settings() -> Settings:
    """Returns the cached application settings.

    Returns:
        A singleton `Settings` instance built from the environment.
    """
    return Settings()
