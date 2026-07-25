# ExplainChess — Architecture

This document describes the system design, the tools required, the **Analysis
Contract** (the heart of the product), the BYOK LLM layer, and security.

---

## 1. Design principles

1. **One-directional data flow.** `PGN → engine → features → contract → LLM`. The
   LLM is a leaf node; nothing chess-related depends on it.
2. **The LLM only phrases verified facts.** Chess correctness is owned by Stockfish
   and deterministic feature code. The LLM turns the Analysis Contract into prose
   and nothing more.
3. **Every explanation is validated.** LLM output is checked against the contract
   before it reaches the user; fabricated moves/evals are rejected.
4. **Always usable without an LLM.** A rule-based template renderer produces
   explanations directly from the contract, so the product works before the user
   connects a key.
5. **Expensive work is async and cached.** Full-game analysis runs as a background
   job; engine evaluations are cached by FEN.

---

## 2. High-level system diagram

```
                         ┌─────────────────────────────────────────┐
                         │                Frontend                  │
                         │  Next.js · board · eval bar · move tree  │
                         │  analysis view · comparison · settings   │
                         └───────────────────┬─────────────────────┘
                                             │ REST (JSON)
                         ┌───────────────────▼─────────────────────┐
                         │              FastAPI backend             │
                         │  /games /analysis /explanations /keys    │
                         │  /profile                                │
                         └───┬──────────────┬───────────────┬──────┘
                             │              │               │
                 enqueue job │        read/write            │ per-request
                             │              │               │
                    ┌────────▼──────┐  ┌────▼─────┐   ┌──────▼───────────┐
                    │  Celery       │  │ Postgres │   │  LLM layer (BYOK)│
                    │  workers      │  │ (games,  │   │  OpenAI/Gemini/  │
                    │               │  │ analysis,│   │  Anthropic       │
                    │  ┌─────────┐  │  │ profiles,│   │  + validation    │
                    │  │ Engine  │  │  │ enc keys)│   └────────┬─────────┘
                    │  │ Feature │  │  └──────────┘            │ user's own key
                    │  │ Contract│  │        ▲                 ▼
                    │  └────┬────┘  │        │            (user's provider)
                    └───────┼───────┘   ┌────┴────┐
                            │           │  Redis  │  eval cache + broker
                    ┌───────▼───────┐   └─────────┘
                    │  Stockfish    │
                    │  (UCI, pooled)│
                    └───────────────┘
```

---

## 3. The analysis pipeline

```
PGN upload
    ↓  parse moves + reconstruct positions (python-chess)
For each position:
    ↓  Stockfish: best move, top-N candidate moves, cp eval, mate, PV, depth
    ↓  compare played move vs best move → evaluation loss
    ↓  extract position features (before & after the move)
    ↓  diff features → what changed and why
    ↓  classify the move (context-aware, not just centipawns)
    ↓  assemble the Analysis Contract (verified structured facts)
Whole game:
    ↓  detect critical moments
    ↓  update the user's mistake profile
On demand ("Why?"):
    ↓  render explanation — rule-based template OR BYOK LLM (validated)
```

---

## 4. The Analysis Contract (the heart of the system)

The **Analysis Contract** is the strict, verified data object that both the
rule-based renderer and the LLM consume. It is the *only* thing the LLM is allowed
to reference. It is produced by the engine + feature layers and is fully
deterministic given a position and engine settings.

Conceptual shape (final schema lives in `app/explanation/contract.py` as Pydantic):

```json
{
  "position": {
    "fen_before": "...",
    "fen_after": "...",
    "move_number": 17,
    "side_to_move": "white",
    "played_move": "Qd2",
    "best_move": "Nf3"
  },
  "engine": {
    "played_score_cp": -180,
    "best_score_cp": 40,
    "eval_loss_cp": 220,
    "played_pv": ["Qd2", "Ng4", "Bf4", "e5"],
    "best_pv":   ["Nf3", "d5", "exd5", "Qxd5"],
    "candidate_moves": [
      { "move": "Nf3", "score_cp": 40 },
      { "move": "O-O", "score_cp": 25 }
    ],
    "mate_in": null,
    "depth": 22
  },
  "classification": {
    "label": "Mistake",
    "severity": 0.7,
    "reason_codes": ["allows_opponent_threat", "weakens_king_safety"]
  },
  "feature_deltas": {
    "king_safety":    { "trend": "worse", "detail": "f2 defenders reduced 2 → 1" },
    "center_control": { "trend": "same" },
    "piece_activity": { "trend": "worse", "detail": "queen becomes passive on d2" },
    "pawn_structure": { "trend": "same" },
    "space":          { "trend": "same" }
  },
  "threats_created":  [
    { "by": "black", "motif": "kingside_pressure", "line": ["Ng4"], "target": "f2" }
  ],
  "threats_missed":   [],
  "hanging_pieces":   [],
  "tactical_motifs":  [
    { "type": "fork", "available_to": "black", "in_plies": 3 }
  ],
  "render_hints": {
    "level": "intermediate",
    "focus": ["king_safety", "opponent_threat"],
    "language": "en"
  }
}
```

**Key idea:** `reason_codes`, `feature_deltas`, `threats_*`, and `tactical_motifs`
are all machine-generated and human-verifiable. The LLM turns them into a sentence;
it does not decide them.

---

## 5. Feature extraction (the differentiator, in detail)

Feature extraction is where most of the product's real value — and most of the
technical risk — lives. Each extractor is a small, testable unit implementing a
common interface (`app/analysis/features/base.py`) and validated against curated
positions with known answers.

Planned extractors:

| Feature | What it computes |
|---|---|
| `material` | Material balance and imbalances (e.g., bishop pair). |
| `king_safety` | Attackers/defenders around each king, open lines to the king, pawn-shield integrity. |
| `center_control` | Control of central squares (d4/e4/d5/e5) by piece and pawn. |
| `piece_activity` | Mobility per piece; passive vs. active pieces; bad bishops. |
| `pawn_structure` | Isolated / doubled / backward / passed pawns; pawn islands. |
| `space` | Space advantage by counting controlled squares in the opponent's half. |
| `threats` | Concrete threats created/removed by the move (via engine candidate lines). |
| `hanging_pieces` | Undefended or under-defended pieces for each side. |
| `tactics` | Motif detection: forks, pins, skewers, discovered attacks, back-rank issues. |

**Engine-assisted, not hand-guessed.** Where possible, threats and tactics are
inferred from Stockfish's multi-PV output and shallow searches on candidate moves,
rather than fragile hand-written pattern matching. This keeps facts grounded in the
engine's actual calculation. `position_diff.py` compares the "before" and "after"
feature sets to produce the `feature_deltas`.

---

## 6. Move classification

Classification is **not** a pure centipawn cutoff. Inputs:

- Evaluation loss (centipawns).
- Position character: is there only one correct move? Was a forced mate missed? Was
  a winning tactic missed? Did a winning position become a draw, or a draw a loss?
- Phase of game (opening deviation vs. middlegame blunder vs. endgame technique).

Output: a label (`Best … Blunder`, plus `Missed Opportunity`), a `severity` score,
and structured `reason_codes` that feed the contract and the mistake profile.

---

## 7. BYOK LLM layer

### 7.1 Provider abstraction

A single interface (`app/llm/base.py: LLMProvider`) with concrete implementations:

- `openai_provider.py` (ChatGPT / OpenAI API)
- `gemini_provider.py` (Google Gemini API)
- `anthropic_provider.py` (Claude API)

A factory (`factory.py`) selects the provider from user settings. Adding a provider
means adding one file; nothing else changes.

### 7.2 Grounded prompting

The prompt (`app/llm/prompts.py`) does three things:

1. Provides the Analysis Contract as the only source of truth.
2. Instructs the model to explain **only** facts present in the contract, and to
   never introduce moves, evaluations, or threats not listed.
3. Sets the explanation level (beginner / intermediate / advanced) from
   `render_hints.level`, which is derived from the user's Elo.

Requests use **structured output / function calling** and low temperature to keep
responses constrained and consistent.

### 7.3 Validation (non-negotiable)

`app/llm/validation.py` checks every LLM response:

- Any move mentioned must appear in `engine.played_pv`, `engine.best_pv`,
  `engine.candidate_moves`, or the played/best move.
- Any numeric evaluation mentioned must match the contract.
- The side to move and the identified threat must match the contract.

If validation fails, the system retries once with a stricter prompt, then falls
back to the **rule-based template** renderer. The user always gets a correct
explanation, even if less fluent.

### 7.4 Rule-based fallback

`app/explanation/templates/` renders the contract into readable text without any
LLM. This guarantees the product works with zero configured keys and provides a
correctness baseline to compare LLM output against.

---

## 8. API key handling & security

Handling third-party API keys is sensitive. The architecture supports three modes;
**Mode B is the default**, with Mode A recommended for privacy-first users.

- **Mode A — Never store (per-request passthrough).** The key is sent with each
  request and never persisted. Most secure, least convenient (user re-enters or the
  client holds it in memory).
- **Mode B — Encrypted at rest (default).** Keys are encrypted with a symmetric
  scheme (e.g., Fernet, or envelope encryption via a KMS in production) and stored
  in Postgres. Keys are decrypted only in worker memory at call time, **never
  logged**, and deletable by the user at any time.
- **Mode C — Browser-direct.** The frontend calls the provider directly with the
  user's key so the backend never sees it. Best privacy, but limited by provider
  CORS support and exposes the key in the browser.

Hard rules (enforced in `CLAUDE.md`): keys are never written to logs, never returned
by the API after entry, validated on entry, and always user-deletable.

---

## 9. Persistence model (Postgres)

| Table | Purpose |
|---|---|
| `users` | Account, rating, preferences. |
| `games` | Uploaded PGNs and metadata. |
| `analyses` | Per-game analysis results and per-move contracts. |
| `api_keys` | Encrypted BYOK credentials (or empty in Mode A/C). |
| `mistake_profiles` | Aggregated recurring-error statistics per user. |

Redis is used for the engine-evaluation cache (keyed by FEN + depth) and as the
Celery broker/result backend.

---

## 10. Tools & technology stack

### Backend
- **Python 3.12+** — core language.
- **FastAPI** — REST API.
- **python-chess** — PGN parsing, board/position handling, legal-move generation,
  UCI engine communication.
- **Stockfish** — analysis engine (via UCI, run in a process pool).
- **SQLAlchemy 2.x + Alembic** — ORM and migrations.
- **Pydantic v2** — schemas and the Analysis Contract.
- **PostgreSQL** — primary datastore.
- **Redis** — evaluation cache + Celery broker.
- **Celery** — background analysis jobs.
- **pytest / ruff / mypy** — testing, linting, type-checking.

### LLM integration (BYOK)
- Official SDKs (or HTTP) for **OpenAI**, **Google Gemini**, and **Anthropic**,
  behind the `LLMProvider` abstraction.
- Structured-output / function-calling features of each provider.

### Frontend
- **Next.js (App Router) + TypeScript**.
- **react-chessboard** or **Chessground** — board rendering.
- Custom **evaluation bar** and **move-tree** components.
- **Recharts** — evaluation graph and profile charts.
- *(All visual styling is gated behind design checkpoints — see*
  [`DESIGN_CHECKPOINTS.md`](DESIGN_CHECKPOINTS.md)*.)*

### Infrastructure & tooling
- **Docker + docker-compose** — local Postgres/Redis and service orchestration.
- **GitHub Actions** — CI (lint, type-check, tests).
- A pinned **Stockfish binary** fetched by a setup script.

---

## 11. Deployment shape (later phases)

- Backend + workers as containers; a managed Postgres and Redis.
- Stockfish runs inside the worker containers.
- Frontend deployed as a static/SSR Next.js app.
- Concrete provider/hosting choices are deferred until after v0.3; nothing in the
  architecture is hosting-specific.
