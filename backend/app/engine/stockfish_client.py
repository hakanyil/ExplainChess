"""A thin, typed wrapper around a Stockfish process speaking UCI.

This module owns *one* engine process. Reusing processes across many positions
is the job of `app.engine.pool`.

Everything this layer returns is engine ground truth. Nothing here interprets
or explains — that belongs to the feature and explanation layers.
"""

import logging
from pathlib import Path
from types import TracebackType

import chess
import chess.engine

from app.config import get_settings
from app.engine.schemas import CandidateMove, PositionAnalysis, Score

logger = logging.getLogger(__name__)

#: Default search depth. Matches the CLI default in `docs/DEVELOPMENT_PLAN.md`.
DEFAULT_DEPTH = 18

#: Default transposition-table size in MiB.
DEFAULT_HASH_MB = 128

#: Default worker threads. **One on purpose:** a multi-threaded Stockfish search
#: is non-deterministic, so identical input can yield different scores between
#: runs. Reproducibility matters more than speed here, because the curated
#: fixtures in Phase 2 assert on exact engine output.
DEFAULT_THREADS = 1


class EngineNotFoundError(RuntimeError):
    """Raised when the Stockfish binary is missing or not executable."""


class StockfishClient:
    """Runs UCI analysis against a single Stockfish process.

    The process starts lazily on first use and is reused for every subsequent
    call. Prefer the context-manager form so it is always shut down:

        with StockfishClient() as engine:
            analysis = engine.analyse(board, multipv=3)

    Attributes:
        path: Path to the Stockfish binary.
        depth: Default search depth, overridable per call.
        threads: Worker threads given to the engine.
        hash_mb: Transposition-table size in MiB.
    """

    def __init__(
        self,
        path: Path | None = None,
        *,
        depth: int = DEFAULT_DEPTH,
        threads: int = DEFAULT_THREADS,
        hash_mb: int = DEFAULT_HASH_MB,
    ) -> None:
        """Configures a client without starting the engine.

        Args:
            path: Stockfish binary location. Defaults to
                `settings.stockfish_path`, where `scripts/download_stockfish.sh`
                installs it.
            depth: Default search depth.
            threads: Worker threads. Leave at 1 for reproducible scores.
            hash_mb: Transposition-table size in MiB.

        Raises:
            ValueError: If `depth`, `threads`, or `hash_mb` is not positive.
        """
        if depth < 1:
            raise ValueError(f"depth must be >= 1, got {depth}")
        if threads < 1:
            raise ValueError(f"threads must be >= 1, got {threads}")
        if hash_mb < 1:
            raise ValueError(f"hash_mb must be >= 1, got {hash_mb}")

        self.path = path if path is not None else get_settings().stockfish_path
        self.depth = depth
        self.threads = threads
        self.hash_mb = hash_mb
        self._engine: chess.engine.SimpleEngine | None = None

    # ─── Lifecycle ────────────────────────────────────────────────────────
    @property
    def is_open(self) -> bool:
        """Whether the engine process is currently running."""
        return self._engine is not None

    def open(self) -> None:
        """Starts and configures the engine process.

        Calling this on an already-open client does nothing.

        Raises:
            EngineNotFoundError: If the binary is missing or cannot be started.
        """
        if self._engine is not None:
            return

        try:
            engine = chess.engine.SimpleEngine.popen_uci(str(self.path))
        except (FileNotFoundError, PermissionError, OSError) as exc:
            raise EngineNotFoundError(
                f"could not start Stockfish at {self.path}: {exc}. "
                "Run scripts/download_stockfish.sh to install it, or set "
                "STOCKFISH_PATH to an existing binary."
            ) from exc

        engine.configure({"Threads": self.threads, "Hash": self.hash_mb})
        self._engine = engine
        logger.debug("started Stockfish: %s", self.path)

    def close(self) -> None:
        """Shuts the engine process down. Safe to call more than once."""
        if self._engine is None:
            return
        self._engine.quit()
        self._engine = None
        logger.debug("stopped Stockfish: %s", self.path)

    def __enter__(self) -> "StockfishClient":
        """Starts the engine and returns this client."""
        self.open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Shuts the engine down, including when the body raised."""
        self.close()

    # ─── Analysis ─────────────────────────────────────────────────────────
    def analyse(
        self,
        board: chess.Board,
        *,
        depth: int | None = None,
        multipv: int = 1,
    ) -> PositionAnalysis:
        """Analyses a position and returns the engine's ranked candidate moves.

        Args:
            board: The position to analyse. It is not modified.
            depth: Search depth for this call. Defaults to `self.depth`.
            multipv: How many candidate moves to return. The engine caps this
                at the number of legal moves.

        Returns:
            A `PositionAnalysis` whose candidates are ordered best first. For a
            position with no legal moves the candidate list is empty and
            `is_terminal` is `True`.

        Raises:
            ValueError: If `multipv` is less than 1.
            EngineNotFoundError: If the engine cannot be started.
        """
        if multipv < 1:
            raise ValueError(f"multipv must be >= 1, got {multipv}")

        search_depth = depth if depth is not None else self.depth

        # Checkmate and stalemate have nothing to search. Returning early keeps
        # the engine out of a state where it reports "bestmove (none)".
        if not board.legal_moves:
            return PositionAnalysis(
                fen=board.fen(),
                side_to_move=board.turn,
                depth=0,
                candidates=(),
            )

        self.open()
        assert self._engine is not None  # open() guarantees this or raises

        infos = self._engine.analyse(
            board,
            chess.engine.Limit(depth=search_depth),
            multipv=multipv,
        )

        candidates = tuple(
            candidate
            for rank, info in enumerate(infos, start=1)
            if (candidate := self._to_candidate(board, rank, info)) is not None
        )
        first = infos[0] if infos else {}

        return PositionAnalysis(
            fen=board.fen(),
            side_to_move=board.turn,
            depth=int(first.get("depth", search_depth) or search_depth),
            candidates=candidates,
            nodes=self._as_int(first.get("nodes")),
            time_s=self._as_float(first.get("time")),
        )

    def best_move(
        self, board: chess.Board, *, depth: int | None = None
    ) -> chess.Move | None:
        """Returns the engine's preferred move for a position.

        Args:
            board: The position to analyse.
            depth: Search depth for this call. Defaults to `self.depth`.

        Returns:
            The best move, or `None` if the position has no legal moves.
        """
        analysis = self.analyse(board, depth=depth)
        return None if analysis.is_terminal else analysis.best.move

    # ─── Internals ────────────────────────────────────────────────────────
    def _to_candidate(
        self, board: chess.Board, rank: int, info: chess.engine.InfoDict
    ) -> CandidateMove | None:
        """Converts one raw MultiPV entry into a `CandidateMove`.

        Args:
            board: The analysed position, used to render SAN.
            rank: 1-based MultiPV rank.
            info: The engine's info dictionary for this line.

        Returns:
            The candidate, or `None` if the entry carries no move or no score —
            engines emit such partial lines while a search is still settling.
        """
        pov_score = info.get("score")
        pv = tuple(info.get("pv") or ())
        if pov_score is None or not pv:
            logger.debug("skipping MultiPV entry %d without score or pv", rank)
            return None

        relative = pov_score.relative
        score = Score(cp=relative.score(), mate=relative.mate())
        pv_san = self._variation_san(board, pv)

        return CandidateMove(
            rank=rank,
            move=pv[0],
            san=board.san(pv[0]),
            score=score,
            pv=pv,
            pv_san=pv_san,
        )

    @staticmethod
    def _variation_san(
        board: chess.Board, pv: tuple[chess.Move, ...]
    ) -> tuple[str, ...]:
        """Renders a principal variation in standard algebraic notation.

        Args:
            board: Position the variation starts from. It is not modified.
            pv: The variation's moves.

        Returns:
            One SAN string per move. The result is truncated at the first move
            that is not legal in the resulting position; engines occasionally
            report a stale or truncated line, and a partial variation is more
            useful than an exception.
        """
        rendered: list[str] = []
        replay = board.copy(stack=False)
        for move in pv:
            if not replay.is_legal(move):
                logger.debug("truncating pv at illegal move %s", move)
                break
            rendered.append(replay.san(move))
            replay.push(move)
        return tuple(rendered)

    @staticmethod
    def _as_int(value: object) -> int | None:
        """Returns `value` as an int, or `None` if it is absent."""
        return int(value) if isinstance(value, int | float) else None

    @staticmethod
    def _as_float(value: object) -> float | None:
        """Returns `value` as a float, or `None` if it is absent."""
        return float(value) if isinstance(value, int | float) else None
