"""FastAPI application entry point."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from app.config import Settings, get_settings


class HealthResponse(BaseModel):
    """Liveness payload returned by `GET /health`."""

    status: Literal["ok"]
    app: str
    version: str
    environment: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Builds the FastAPI application.

    Args:
        settings: Optional settings override, primarily for tests. Defaults to
            the cached environment-derived settings.

    Returns:
        A configured `FastAPI` instance.
    """
    config = settings or get_settings()
    application = FastAPI(
        title=config.app_name,
        version=config.version,
        debug=config.debug,
    )

    @application.get("/health", tags=["meta"])
    def health() -> HealthResponse:
        """Reports that the service is up.

        Returns:
            A `HealthResponse` with the running application's identity.
        """
        return HealthResponse(
            status="ok",
            app=config.app_name,
            version=config.version,
            environment=config.environment,
        )

    return application


app = create_app()
