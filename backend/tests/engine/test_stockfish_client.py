"""Tests for the Stockfish UCI client.

Positions here are chosen so the expected answer is verifiable by a human
without an engine — a forced mate in one, a stalemate, the opening position.
Asserting on exact centipawn values would make the suite a change-detector for
Stockfish releases rather than a check on our wrapper, so the assertions are on
properties that must hold for any correct engine.
"""

from pathlib import Path

import chess
import pytest

from app.engine import EngineNotFoundError, PositionAnalysis, StockfishClient

# White mates with Ra8#; verified with python-chess to be the only mate in one.
MATE_IN_ONE_FEN = "6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1"

# The position after Ra8#: Black is checkmated and has no legal moves.
CHECKMATE_FEN = "R5k1/5ppp/8/8/8/8/5PPP/6K1 b - - 1 1"

# Black is not in check but has no legal move.
STALEMATE_FEN = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"


class TestConfiguration:
    """Argument validation happens before any process is started."""

    @pytest.mark.parametrize(
        ("kwargs", "message"),
        [
            ({"depth": 0}, "depth must be >= 1"),
            ({"threads": 0}, "threads must be >= 1"),
            ({"hash_mb": 0}, "hash_mb must be >= 1"),
        ],
    )
    def test_rejects_invalid_settings(
        self, kwargs: dict[str, int], message: str
    ) -> None:
        with pytest.raises(ValueError, match=message):
            StockfishClient(**kwargs)  # type: ignore[arg-type]

    def test_defaults_to_configured_path(self) -> None:
        """The client and the download script must agree on the location."""
        from app.config import get_settings

        assert StockfishClient().path == get_settings().stockfish_path

    def test_missing_binary_names_the_fix(self, tmp_path: Path) -> None:
        """A missing engine is the most likely first-run failure, so the error
        must say how to fix it rather than surfacing a bare FileNotFoundError."""
        client = StockfishClient(path=tmp_path / "no-such-stockfish")

        with pytest.raises(EngineNotFoundError, match="download_stockfish"):
            client.open()

    def test_is_not_open_before_use(self, tmp_path: Path) -> None:
        assert not StockfishClient(path=tmp_path / "nope").is_open


class TestLifecycle:
    """Process start/stop behaviour.

    These build their own clients rather than using the shared session engine,
    so they take `stockfish_path` both to locate the binary and to inherit its
    skip-when-missing behaviour.
    """

    def test_context_manager_opens_and_closes(
        self, stockfish_path: Path, engine_depth: int
    ) -> None:
        with StockfishClient(path=stockfish_path, depth=engine_depth) as client:
            assert client.is_open
        assert not client.is_open

    def test_close_is_idempotent(self, stockfish_path: Path, engine_depth: int) -> None:
        client = StockfishClient(path=stockfish_path, depth=engine_depth)
        client.open()
        client.close()
        client.close()

        assert not client.is_open

    def test_open_is_idempotent(self, stockfish_path: Path, engine_depth: int) -> None:
        with StockfishClient(path=stockfish_path, depth=engine_depth) as client:
            client.open()

            assert client.is_open

    def test_closes_when_body_raises(
        self, stockfish_path: Path, engine_depth: int
    ) -> None:
        """A failing analysis must not leak an engine process."""
        client = StockfishClient(path=stockfish_path, depth=engine_depth)

        with pytest.raises(RuntimeError, match="boom"), client:
            raise RuntimeError("boom")

        assert not client.is_open

    def test_analyse_opens_lazily(
        self, stockfish_path: Path, engine_depth: int
    ) -> None:
        client = StockfishClient(path=stockfish_path, depth=engine_depth)
        try:
            client.analyse(chess.Board())

            assert client.is_open
        finally:
            client.close()


class TestAnalysis:
    """Analysis of positions with human-verifiable answers."""

    def test_finds_forced_mate_in_one(self, engine: StockfishClient) -> None:
        """The headline correctness check: engine, score, and SAN all agree."""
        analysis = engine.analyse(chess.Board(MATE_IN_ONE_FEN))

        assert analysis.best.san == "Ra8#"
        assert analysis.best.score.is_mate
        assert analysis.best.score.mate == 1

    def test_best_move_helper_agrees_with_analyse(
        self, engine: StockfishClient
    ) -> None:
        board = chess.Board(MATE_IN_ONE_FEN)

        assert engine.best_move(board) == analysis_best_move(engine, board)

    def test_starting_position_is_roughly_balanced(
        self, engine: StockfishClient
    ) -> None:
        """A wildly non-zero score would mean the score sign or perspective is
        wrong; the opening is known to be close to equal."""
        analysis = engine.analyse(chess.Board())

        assert not analysis.best.score.is_mate
        assert analysis.best.score.cp is not None
        assert abs(analysis.best.score.cp) < 100

    def test_reports_the_position_it_analysed(self, engine: StockfishClient) -> None:
        board = chess.Board(MATE_IN_ONE_FEN)
        analysis = engine.analyse(board)

        assert analysis.fen == MATE_IN_ONE_FEN
        assert analysis.side_to_move == chess.WHITE
        assert analysis.depth >= 1

    def test_does_not_mutate_the_board(self, engine: StockfishClient) -> None:
        """Callers analyse a position mid-game-walk; mutation would corrupt it."""
        board = chess.Board(MATE_IN_ONE_FEN)
        engine.analyse(board, multipv=3)

        assert board.fen() == MATE_IN_ONE_FEN

    def test_black_to_move_scores_from_blacks_perspective(
        self, engine: StockfishClient
    ) -> None:
        """Black is a queen up, so the score is positive for Black to move and
        negative once converted to White's perspective."""
        board = chess.Board("6k1/5ppp/8/8/8/8/5PPP/q5K1 b - - 0 1")
        analysis = engine.analyse(board)
        score = analysis.best.score

        assert score.as_ranking_cp() > 0
        assert score.to_white_pov(chess.BLACK).as_ranking_cp() < 0

    def test_principal_variation_starts_with_the_move(
        self, engine: StockfishClient
    ) -> None:
        analysis = engine.analyse(chess.Board(), multipv=2)

        for candidate in analysis.candidates:
            assert candidate.pv[0] == candidate.move
            assert candidate.pv_san[0] == candidate.san

    def test_principal_variation_is_legal(self, engine: StockfishClient) -> None:
        """Every PV move must be playable in sequence, or downstream feature
        extraction would build positions that cannot occur."""
        analysis = engine.analyse(chess.Board())
        board = chess.Board()

        for move in analysis.best.pv:
            assert board.is_legal(move)
            board.push(move)

    def test_deeper_search_reaches_greater_depth(self, engine: StockfishClient) -> None:
        shallow = engine.analyse(chess.Board(), depth=6)
        deep = engine.analyse(chess.Board(), depth=12)

        assert deep.depth > shallow.depth

    def test_single_threaded_analysis_is_reproducible(
        self, engine: StockfishClient
    ) -> None:
        """Phase 2 fixtures assert on engine output, so identical input must
        give identical output. This is why threads defaults to 1."""
        board = chess.Board(MATE_IN_ONE_FEN)

        first = engine.analyse(board, depth=8)
        second = engine.analyse(board, depth=8)

        assert first.best.move == second.best.move
        assert first.best.score == second.best.score


class TestMultiPv:
    """Top-N candidate move retrieval."""

    def test_returns_requested_number_of_candidates(
        self, engine: StockfishClient
    ) -> None:
        analysis = engine.analyse(chess.Board(), multipv=4)

        assert len(analysis.candidates) == 4

    def test_candidates_are_distinct_moves(self, engine: StockfishClient) -> None:
        analysis = engine.analyse(chess.Board(), multipv=5)
        moves = [candidate.move for candidate in analysis.candidates]

        assert len(set(moves)) == len(moves)

    def test_candidates_are_ranked_best_first(self, engine: StockfishClient) -> None:
        """The move-comparison screen depends on this ordering."""
        analysis = engine.analyse(chess.Board(), multipv=5)
        scores = [candidate.score.as_ranking_cp() for candidate in analysis.candidates]

        assert scores == sorted(scores, reverse=True)

    def test_ranks_are_sequential_from_one(self, engine: StockfishClient) -> None:
        analysis = engine.analyse(chess.Board(), multipv=3)

        assert [c.rank for c in analysis.candidates] == [1, 2, 3]

    def test_multipv_is_capped_at_the_legal_move_count(
        self, engine: StockfishClient
    ) -> None:
        """Asking for more lines than there are moves must not error."""
        board = chess.Board("7k/8/8/8/8/8/6QK/8 b - - 0 1")
        analysis = engine.analyse(board, multipv=20)

        assert 0 < len(analysis.candidates) <= board.legal_moves.count()

    def test_candidate_lookup_finds_a_ranked_move(
        self, engine: StockfishClient
    ) -> None:
        analysis = engine.analyse(chess.Board(), multipv=5)
        target = analysis.candidates[2]

        assert analysis.candidate_for(target.move) is target

    def test_rejects_multipv_below_one(self, engine: StockfishClient) -> None:
        with pytest.raises(ValueError, match="multipv must be >= 1"):
            engine.analyse(chess.Board(), multipv=0)


class TestTerminalPositions:
    """Checkmate and stalemate must be reported, not crash the engine."""

    @pytest.mark.parametrize("fen", [CHECKMATE_FEN, STALEMATE_FEN])
    def test_terminal_position_has_no_candidates(
        self, engine: StockfishClient, fen: str
    ) -> None:
        analysis = engine.analyse(chess.Board(fen))

        assert analysis.is_terminal
        assert analysis.candidates == ()

    @pytest.mark.parametrize("fen", [CHECKMATE_FEN, STALEMATE_FEN])
    def test_best_move_is_none_for_terminal_position(
        self, engine: StockfishClient, fen: str
    ) -> None:
        assert engine.best_move(chess.Board(fen)) is None

    def test_terminal_analysis_still_reports_the_position(
        self, engine: StockfishClient
    ) -> None:
        analysis = engine.analyse(chess.Board(CHECKMATE_FEN))

        assert analysis.fen == CHECKMATE_FEN
        assert analysis.side_to_move == chess.BLACK


class TestMalformedEngineOutput:
    """Robustness against info lines a healthy engine should never send.

    These exercise the private conversion helpers directly: a real Stockfish
    will not produce this output, so there is no way to reach these paths
    through `analyse`. They still matter — a partial line arriving mid-search
    must not crash a whole game analysis.
    """

    @staticmethod
    def _client() -> StockfishClient:
        """Returns a client that is never opened; only pure helpers are used."""
        return StockfishClient(path=Path("unused"))

    @pytest.mark.parametrize(
        ("info", "reason"),
        [
            ({}, "no score and no pv"),
            ({"pv": [chess.Move.from_uci("e2e4")]}, "pv without a score"),
            (
                {"score": chess.engine.PovScore(chess.engine.Cp(20), chess.WHITE)},
                "score without a pv",
            ),
            (
                {
                    "score": chess.engine.PovScore(chess.engine.Cp(20), chess.WHITE),
                    "pv": [],
                },
                "score with an empty pv",
            ),
        ],
    )
    def test_incomplete_entry_is_skipped(
        self, info: chess.engine.InfoDict, reason: str
    ) -> None:
        candidate = self._client()._to_candidate(chess.Board(), 1, info)

        assert candidate is None, f"expected {reason} to be skipped"

    def test_variation_san_truncates_at_an_illegal_move(self) -> None:
        """A stale line must yield the legal prefix, not raise."""
        board = chess.Board()
        pv = (
            chess.Move.from_uci("e2e4"),
            chess.Move.from_uci("e7e5"),
            chess.Move.from_uci("a1a8"),  # illegal: rook is blocked
            chess.Move.from_uci("g1f3"),
        )

        assert StockfishClient._variation_san(board, pv) == ("e4", "e5")

    def test_variation_san_does_not_mutate_the_board(self) -> None:
        board = chess.Board()
        StockfishClient._variation_san(board, (chess.Move.from_uci("e2e4"),))

        assert board.fen() == chess.STARTING_FEN


def analysis_best_move(
    engine: StockfishClient, board: chess.Board
) -> chess.Move | None:
    """Returns the best move via `analyse`, for cross-checking `best_move`.

    Args:
        engine: The client under test.
        board: Position to analyse.

    Returns:
        The rank-1 move, or `None` for a terminal position.
    """
    analysis: PositionAnalysis = engine.analyse(board)
    return None if analysis.is_terminal else analysis.best.move
