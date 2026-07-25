"""Stockfish integration: the source of all chess truth in ExplainChess."""

from app.engine.schemas import (
    MATE_SCORE_CP,
    CandidateMove,
    PositionAnalysis,
    Score,
)
from app.engine.stockfish_client import (
    DEFAULT_DEPTH,
    EngineNotFoundError,
    StockfishClient,
)

__all__ = [
    "DEFAULT_DEPTH",
    "MATE_SCORE_CP",
    "CandidateMove",
    "EngineNotFoundError",
    "PositionAnalysis",
    "Score",
    "StockfishClient",
]
