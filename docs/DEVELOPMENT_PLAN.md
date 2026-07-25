# ExplainChess — Development Plan

This is the build order Claude Code follows. Work **top to bottom**, one task at a
time. Each phase has a **Definition of Done (DoD)**. Do not start a phase before the
previous one's DoD is met. Tasks behind a ⚠️ marker require asking the human owner
first (see [`DESIGN_CHECKPOINTS.md`](DESIGN_CHECKPOINTS.md)).

**Guiding strategy:** build the engine and the differentiator (grounded
explanations) as a **CLI first**, with no frontend and no accounts. Prove the core
value on the command line, *then* wrap it in an API and a UI. This front-loads the
hard, unique work and de-risks the project.

---

## Target folder structure

```
explainchess/
├── CLAUDE.md
├── README.md
├── LICENSE
├── .gitignore
├── docker-compose.yml
├── .github/workflows/ci.yml
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT_PLAN.md
│   ├── ROADMAP.md
│   ├── RISKS.md
│   └── DESIGN_CHECKPOINTS.md
├── scripts/
│   ├── download_stockfish.sh
│   └── seed_db.py
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py                 # FastAPI entry
│   │   ├── cli.py                  # command-line entry (Phase 1+)
│   │   ├── config.py               # settings (pydantic-settings)
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── endpoints/
│   │   │           ├── games.py
│   │   │           ├── analysis.py
│   │   │           ├── explanations.py
│   │   │           ├── keys.py         # BYOK management
│   │   │           └── profile.py
│   │   ├── core/
│   │   │   ├── security.py             # key encryption
│   │   │   └── auth.py
│   │   ├── engine/
│   │   │   ├── stockfish_client.py     # UCI wrapper
│   │   │   ├── pool.py                 # engine process pool
│   │   │   └── schemas.py
│   │   ├── chess_io/
│   │   │   ├── pgn_parser.py
│   │   │   └── position.py
│   │   ├── analysis/
│   │   │   ├── game_analyzer.py         # orchestration
│   │   │   ├── move_classifier.py
│   │   │   └── features/                # THE DIFFERENTIATOR
│   │   │       ├── base.py
│   │   │       ├── material.py
│   │   │       ├── king_safety.py
│   │   │       ├── center_control.py
│   │   │       ├── piece_activity.py
│   │   │       ├── pawn_structure.py
│   │   │       ├── space.py
│   │   │       ├── threats.py
│   │   │       ├── hanging_pieces.py
│   │   │       ├── tactics.py
│   │   │       └── position_diff.py
│   │   ├── explanation/
│   │   │   ├── contract.py              # Analysis Contract schema
│   │   │   ├── builder.py               # engine+features → contract
│   │   │   └── templates/               # rule-based fallback renderer
│   │   ├── llm/
│   │   │   ├── base.py                  # LLMProvider interface
│   │   │   ├── openai_provider.py
│   │   │   ├── gemini_provider.py
│   │   │   ├── anthropic_provider.py
│   │   │   ├── factory.py
│   │   │   ├── prompts.py
│   │   │   └── validation.py            # validate output vs contract
│   │   ├── models/                      # SQLAlchemy models
│   │   ├── schemas/                     # Pydantic API schemas
│   │   ├── services/                    # business logic
│   │   └── workers/
│   │       ├── celery_app.py
│   │       └── tasks.py
│   └── tests/
│       ├── conftest.py
│       ├── fixtures/                    # curated PGNs + known-answer positions
│       ├── engine/  analysis/  features/  explanation/  llm/  api/
└── frontend/                            # created in Phase 5 (behind ⚠️)
    ├── package.json
    ├── tsconfig.json
    └── src/
        ├── app/
        ├── components/{board,evaluation,moves,ui}/
        ├── features/{analysis,comparison,explanation,profile,settings}/
        ├── lib/  hooks/  stores/  types/
```

---

## Phase 0 — Project foundation

Goal: an empty but healthy repo that runs, tests, and lints.

- [x] Initialize monorepo: git, `.gitignore`, `LICENSE`, top-level `README.md`.
- [x] Backend skeleton: `pyproject.toml`, `app/main.py` with FastAPI + `/health`.
- [x] Settings via `pydantic-settings` in `app/config.py` (env-driven).
- [x] Tooling: `ruff`, `mypy`, `pytest`; a `conftest.py`; one passing smoke test.
- [x] `docker-compose.yml` with Postgres + Redis.
- [x] Database: SQLAlchemy engine/session, Alembic init, an initial empty migration.
- [x] CI: `.github/workflows/ci.yml` running `ruff`, `mypy`, `pytest`.
- [x] Update the "Commands" section of `CLAUDE.md`.

**DoD:** `docker compose up` starts Postgres + Redis; `uvicorn app.main:app` serves
`/health` → 200; `pytest`, `ruff`, and `mypy` all pass locally and in CI.

**Status: COMPLETE.** Verified locally: `/health` → 200, `pytest`, `ruff`, and
`mypy --strict` all green. `docker compose up` is **unverified** — Docker is not
installed on the current development machine; the compose file is written but has
not been run. Verify it before relying on the Phase 4 datastore work.

> **Notes on structure.** Docs live in `docs/` (matching the links in `README.md`
> and `CLAUDE.md`). SQLAlchemy's engine/session/base live in `backend/app/db/`,
> a package not shown in the tree above; `app/models/` remains reserved for ORM
> models in Phase 4. The backend `Dockerfile` in the tree above is deferred to
> Phase 4, when there is a service worth containerizing.

---

## Phase 1 — Engine & PGN core (CLI) → **v0.1**

Goal: analyze a real game from the command line.

- [x] `scripts/download_stockfish.sh` fetches a pinned Stockfish binary.
      *(Pinned to Stockfish 18 / `sf_18`.)*
- [x] `engine/stockfish_client.py`: UCI wrapper over `python-chess` (set depth/threads,
      get best move, cp eval, mate score, PV, top-N candidate moves).
      *(Result types live in `engine/schemas.py`. **All scores are relative to the
      side to move**; use `Score.to_white_pov()` for a fixed perspective.
      `threads` defaults to 1 because multi-threaded search is non-deterministic
      and Phase 2 fixtures assert on engine output.)*
- [ ] `engine/pool.py`: reuse engine processes across positions.
- [ ] `chess_io/pgn_parser.py`: PGN → ordered list of `(san_move, board_before,
      board_after)`.
- [ ] `analysis/game_analyzer.py`: evaluate every position; compute per-move
      evaluation loss (played vs best).
- [ ] `analysis/move_classifier.py` v1: context-aware labels + `severity` +
      `reason_codes`.
- [ ] `cli.py`: `python -m app.cli analyze game.pgn --depth 18 --json out.json`.
- [ ] Tests in `tests/engine/` and `tests/analysis/` using fixtures in
      `tests/fixtures/` (games with known blunders).

**DoD:** The CLI ingests a PGN and outputs correct per-move evaluations and
classifications for known test games.

---

## Phase 2 — Feature extraction & Analysis Contract → **contributes to v0.2**

Goal: produce the grounded, structured facts the explanations rely on.

- [ ] `features/base.py`: `FeatureExtractor` interface.
- [ ] Implement extractors: `material`, `king_safety`, `center_control`,
      `piece_activity`, `pawn_structure`, `space`, `hanging_pieces`.
- [ ] `features/threats.py`: derive threats from engine candidate lines / shallow
      searches (engine-assisted, not hand-guessed).
- [ ] `features/tactics.py`: detect forks, pins, skewers, discovered attacks,
      back-rank motifs (engine-assisted where possible).
- [ ] `features/position_diff.py`: before/after → `feature_deltas`.
- [ ] `explanation/contract.py`: the Analysis Contract as a Pydantic model.
- [ ] `explanation/builder.py`: assemble a contract from engine output + features.
- [ ] `explanation/templates/`: rule-based renderer (contract → readable text, no LLM).
- [ ] Extend CLI: `python -m app.cli explain game.pgn --move 17` → prints the
      contract + the rule-based explanation.
- [ ] Tests in `tests/features/` and `tests/explanation/` on **curated positions
      with human-verified expected facts** (this is the most important test suite).

**DoD:** For the curated position set, every contract field matches the expected
human-verifiable answer, and the rule-based renderer produces a correct explanation
with no LLM involved.

---

## Phase 3 — BYOK LLM explanation layer → **v0.2 (differentiator complete)**

Goal: turn the contract into fluent prose using the user's own LLM, safely.

- [ ] `llm/base.py`: `LLMProvider` interface.
- [ ] `llm/openai_provider.py`, `gemini_provider.py`, `anthropic_provider.py`.
- [ ] `llm/factory.py`: select provider from settings.
- [ ] `llm/prompts.py`: grounded, level-aware prompt templates (beginner /
      intermediate / advanced from Elo).
- [ ] `llm/validation.py`: reject any output referencing moves/evals/threats not in
      the contract; retry-once-then-fall-back-to-template logic.
- [ ] `core/security.py`: key encryption helpers (Mode B default; support Mode A).
- [ ] `services/explanation_service.py`: contract → LLM → validated prose (or template).
- [ ] Extend CLI: `python -m app.cli explain game.pgn --move 17 --llm openai`
      (key via env var / flag; never printed).
- [ ] Tests in `tests/llm/`: mock providers; assert validation catches injected
      fabrications and that fallback triggers correctly.

**DoD:** Given a contract, the layer produces a natural-language explanation that
references only contract facts; validation provably rejects fabricated content; the
rule-based fallback triggers on failure. **This is the first version where the unique
product value is real end-to-end (still CLI).**

---

## Phase 4 — API & persistence → **contributes to v0.3**

Goal: expose the pipeline over HTTP with accounts and stored results.

- [ ] SQLAlchemy models: `users`, `games`, `analyses`, `api_keys`,
      `mistake_profiles` (+ Alembic migrations).
- [ ] `core/auth.py`: minimal auth (email/session or token).
- [ ] `workers/celery_app.py` + `tasks.py`: `analyze_game` async task; wire
      evaluation cache in Redis.
- [ ] Endpoints: `games` (upload/list), `analysis` (trigger/poll/get),
      `explanations` (get grounded explanation), `keys` (add/validate/delete BYOK),
      `profile` (get mistake profile).
- [ ] `services/`: `game_service`, `analysis_service`, `profile_service`.
- [ ] Mistake profiling: aggregate `reason_codes`/labels across a user's games into
      recurring patterns with counts.
- [ ] Tests in `tests/api/`: full flow — upload PGN → poll job → fetch analysis +
      explanation; key add/validate/delete never leaks the key.

**DoD:** End-to-end over the API: upload a PGN, run analysis as a job, retrieve
analysis and grounded explanations, and see the mistake profile update. No UI yet.

---

## Phase 5 — Web frontend → **v0.3 (Private Beta)** ⚠️ DESIGN CHECKPOINT

Goal: a usable browser experience. **Non-visual logic is fine to build now; any
visual styling/layout requires asking the owner first (see checkpoints CP-1…CP-4).**

- [ ] Next.js app scaffold + `lib/api-client.ts` (typed client for the API).
- [ ] State + data fetching for games/analysis/explanations (no skinning yet).
- [ ] ⚠️ **CP-1** Core analysis UI: board + eval bar + move tree layout. **ASK FIRST.**
- [ ] ⚠️ **CP-2** Move-comparison screen (side-by-side boards + criteria table).
- [ ] ⚠️ **CP-3** Evaluation graph + charts styling (Recharts).
- [ ] ⚠️ **CP-4** BYOK settings/onboarding flow.
- [ ] "Why?" button wired to the explanations endpoint.
- [ ] Tests: component/logic tests; an e2e happy path (upload → view → "Why?").

**DoD:** A user uploads a PGN in the browser, navigates the game on a board, sees
the evaluation graph, opens the move-comparison screen, and clicks "Why?" to get a
grounded explanation. First **releasable** build (invite-only).

---

## Phase 6 — Study & growth features → **v0.4 / v1.0** ⚠️ DESIGN CHECKPOINT

Goal: turn analysis into learning.

- [ ] ⚠️ **CP-5** Personal mistake-profile dashboard. **ASK FIRST.**
- [ ] Puzzle generation from the user's own mistakes (reuse critical-moment logic).
- [ ] ⚠️ **CP-6** Puzzle/training UI.
- [ ] Personalized study recommendations grouped by theme.
- [ ] *(Later)* Lichess & Chess.com import via their official APIs.
- [ ] Tests for puzzle generation and profile aggregation.

**DoD:** A returning user sees a dashboard of their recurring mistakes and can train
on puzzles generated from their own games.

---

## Working notes for Claude Code

- Keep the **Analysis Contract** stable and versioned; many modules depend on it.
- Prefer engine-derived facts over hand-written heuristics for threats/tactics.
- When a task is behind ⚠️, **stop and ask** before doing any visual work.
- After each phase, re-read this file and tick the boxes you completed.
