"""Tests for the engine result types.

Pure logic — no engine process required.
"""

import chess
import pytest

from app.engine.schemas import MATE_SCORE_CP, PositionAnalysis, Score


class TestScoreConstruction:
    """A score is either centipawns or a mate, never both and never neither."""

    def test_centipawn_score(self) -> None:
        score = Score(cp=42)

        assert score.cp == 42
        assert score.mate is None
        assert not score.is_mate

    def test_mate_score(self) -> None:
        score = Score(mate=3)

        assert score.mate == 3
        assert score.cp is None
        assert score.is_mate

    def test_rejects_both(self) -> None:
        with pytest.raises(ValueError, match="exactly one"):
            Score(cp=10, mate=3)

    def test_rejects_neither(self) -> None:
        with pytest.raises(ValueError, match="exactly one"):
            Score()

    def test_zero_centipawns_is_valid(self) -> None:
        """A dead-equal position is 0 cp, which must not be read as unset."""
        assert Score(cp=0).cp == 0


class TestRankingValue:
    """`as_ranking_cp` collapses scores onto one comparable axis."""

    def test_centipawns_pass_through(self) -> None:
        assert Score(cp=-250).as_ranking_cp() == -250

    def test_mate_outranks_any_material_advantage(self) -> None:
        """Mate in 10 must beat being a queen up without mate."""
        assert Score(mate=10).as_ranking_cp() > Score(cp=900).as_ranking_cp()

    def test_faster_mate_ranks_higher(self) -> None:
        assert Score(mate=1).as_ranking_cp() > Score(mate=5).as_ranking_cp()

    def test_being_mated_ranks_below_any_loss(self) -> None:
        assert Score(mate=-3).as_ranking_cp() < Score(cp=-5000).as_ranking_cp()

    def test_slower_loss_ranks_higher_than_faster_loss(self) -> None:
        """Surviving longer is better when the game is lost either way."""
        assert Score(mate=-8).as_ranking_cp() > Score(mate=-1).as_ranking_cp()

    def test_already_mated_is_the_worst_value(self) -> None:
        assert Score(mate=0).as_ranking_cp() == -MATE_SCORE_CP

    def test_mate_in_one_hand_calculated(self) -> None:
        assert Score(mate=1).as_ranking_cp() == MATE_SCORE_CP - 1


class TestWhitePov:
    """Conversion from side-to-move perspective to White's perspective."""

    def test_white_to_move_is_unchanged(self) -> None:
        score = Score(cp=120)

        assert score.to_white_pov(chess.WHITE) == score

    def test_black_to_move_is_negated(self) -> None:
        """+1.20 for Black to move is -1.20 from White's perspective."""
        assert Score(cp=120).to_white_pov(chess.BLACK) == Score(cp=-120)

    def test_mate_is_negated_for_black(self) -> None:
        assert Score(mate=3).to_white_pov(chess.BLACK) == Score(mate=-3)

    def test_conversion_is_an_involution(self) -> None:
        """Converting twice returns the original score."""
        score = Score(cp=77)

        assert score.to_white_pov(chess.BLACK).to_white_pov(chess.BLACK) == score


class TestScoreFormatting:
    """`str(score)` is what reaches a human, so its shape is asserted."""

    def test_advantage_has_explicit_sign(self) -> None:
        assert str(Score(cp=125)) == "+1.25"

    def test_disadvantage(self) -> None:
        assert str(Score(cp=-80)) == "-0.80"

    def test_equal(self) -> None:
        assert str(Score(cp=0)) == "+0.00"

    def test_mate(self) -> None:
        assert str(Score(mate=3)) == "#3"

    def test_being_mated(self) -> None:
        assert str(Score(mate=-2)) == "#-2"


class TestPositionAnalysis:
    """Terminal-position handling and candidate lookup."""

    @staticmethod
    def _empty() -> PositionAnalysis:
        return PositionAnalysis(
            fen=chess.STARTING_FEN,
            side_to_move=chess.WHITE,
            depth=0,
            candidates=(),
        )

    def test_no_candidates_is_terminal(self) -> None:
        assert self._empty().is_terminal

    def test_best_on_terminal_position_raises(self) -> None:
        """Callers must check `is_terminal`; silently returning None would let
        a missing check surface much later as a confusing bug."""
        with pytest.raises(ValueError, match="no legal moves"):
            _ = self._empty().best

    def test_candidate_for_unranked_move_returns_none(self) -> None:
        assert self._empty().candidate_for(chess.Move.from_uci("e2e4")) is None
