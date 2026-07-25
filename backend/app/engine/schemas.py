"""Result types returned by the engine layer.

These are frozen dataclasses rather than Pydantic models on purpose: they carry
`chess.Move` objects, which are not natively serialisable, and they are internal
to the backend. The Analysis Contract (Phase 2) is the Pydantic boundary where
this data becomes a stable, serialisable schema.

**Score perspective.** Every `Score` here is *relative to the side to move* in
the analysed position — positive means the side to move is better. This is what
UCI engines report, and it makes evaluation loss a simple subtraction. Convert
with `Score.to_white_pov()` when a fixed perspective is needed, such as for an
evaluation graph.
"""

from dataclasses import dataclass

import chess

#: Centipawn value a forced mate is worth when scores must be compared as plain
#: numbers. Far above any achievable material advantage, so a mate always sorts
#: above a non-mate, while `MATE_SCORE_CP - moves` keeps faster mates better.
MATE_SCORE_CP = 100_000


@dataclass(frozen=True, slots=True)
class Score:
    """An engine evaluation, relative to the side to move.

    Exactly one of `cp` and `mate` is set.

    Attributes:
        cp: Evaluation in centipawns, or `None` when a mate is found.
        mate: Moves until mate — positive if the side to move delivers it,
            negative if the side to move is being mated. `None` when the
            evaluation is a centipawn score.
    """

    cp: int | None = None
    mate: int | None = None

    def __post_init__(self) -> None:
        """Rejects ambiguous scores.

        Raises:
            ValueError: If neither or both of `cp` and `mate` are set.
        """
        if (self.cp is None) == (self.mate is None):
            raise ValueError("exactly one of cp and mate must be set")

    @property
    def is_mate(self) -> bool:
        """Whether this evaluation is a forced mate."""
        return self.mate is not None

    def as_ranking_cp(self) -> int:
        """Returns a single comparable number for sorting and eval loss.

        Mates map to values beyond any centipawn score, with faster mates
        ranking higher. `mate=0` means the side to move is already mated and
        maps to the worst possible value.

        Returns:
            A centipawn-scaled integer, higher being better for the side to
            move.
        """
        if self.mate is None:
            assert self.cp is not None  # guaranteed by __post_init__
            return self.cp
        if self.mate > 0:
            return MATE_SCORE_CP - self.mate
        return -(MATE_SCORE_CP + self.mate)

    def to_white_pov(self, side_to_move: chess.Color) -> "Score":
        """Converts this score to White's perspective.

        Args:
            side_to_move: The side to move in the position this score describes.

        Returns:
            The same score if White is to move, otherwise its negation.
        """
        if side_to_move == chess.WHITE:
            return self
        return Score(
            cp=None if self.cp is None else -self.cp,
            mate=None if self.mate is None else -self.mate,
        )

    def __str__(self) -> str:
        """Returns a human-readable score such as `+1.25` or `#-3`."""
        if self.mate is not None:
            return f"#{self.mate}"
        assert self.cp is not None  # guaranteed by __post_init__
        return f"{self.cp / 100:+.2f}"


@dataclass(frozen=True, slots=True)
class CandidateMove:
    """One move the engine considered, with its evaluation and principal line.

    Attributes:
        rank: 1-based MultiPV rank; rank 1 is the engine's preferred move.
        move: The move itself.
        san: The move in standard algebraic notation, for display and for the
            Analysis Contract.
        score: Evaluation after this move, relative to the side to move in the
            analysed position.
        pv: The principal variation, starting with `move`.
        pv_san: The principal variation in standard algebraic notation.
    """

    rank: int
    move: chess.Move
    san: str
    score: Score
    pv: tuple[chess.Move, ...] = ()
    pv_san: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PositionAnalysis:
    """The engine's assessment of a single position.

    Attributes:
        fen: The analysed position.
        side_to_move: Side to move, and therefore the perspective of every
            score in `candidates`.
        depth: Depth actually reached.
        candidates: Candidate moves ordered best first. Empty when the position
            has no legal moves.
        nodes: Nodes searched, if the engine reported it.
        time_s: Seconds spent searching, if the engine reported it.
    """

    fen: str
    side_to_move: chess.Color
    depth: int
    candidates: tuple[CandidateMove, ...]
    nodes: int | None = None
    time_s: float | None = None

    @property
    def is_terminal(self) -> bool:
        """Whether the position has no legal moves (checkmate or stalemate)."""
        return not self.candidates

    @property
    def best(self) -> CandidateMove:
        """Returns the engine's preferred move.

        Returns:
            The rank-1 candidate.

        Raises:
            ValueError: If the position is terminal. Check `is_terminal` first.
        """
        if not self.candidates:
            raise ValueError(f"position has no legal moves: {self.fen}")
        return self.candidates[0]

    def candidate_for(self, move: chess.Move) -> CandidateMove | None:
        """Finds the candidate entry for a specific move.

        Args:
            move: The move to look up.

        Returns:
            The matching candidate, or `None` if the engine did not rank this
            move — which happens whenever MultiPV is smaller than the number of
            legal moves.
        """
        for candidate in self.candidates:
            if candidate.move == move:
                return candidate
        return None
