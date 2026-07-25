# CLAUDE.md — Working agreement for Claude Code

This file is the operating manual for Claude Code on the ExplainChess project.
Read it at the start of every session before touching code.

## 1. What we are building (one paragraph)

ExplainChess analyzes chess games with Stockfish and produces **grounded,
human-readable explanations** of each move. The core pipeline extracts verified
structural facts about a position into a strict data object called the **Analysis
Contract**. A **Bring-Your-Own-Key (BYOK)** LLM layer then rewrites that contract
into natural-language prose at the user's rating level. The LLM never computes
chess and never invents facts — it only rephrases the contract. Full design is in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 2. Golden rules (do not violate)

1. **The Analysis Contract is the single source of truth.** The LLM layer may only
   reference moves, evaluations, threats, and features that exist in the contract.
   If a fact is not in the contract, the explanation must not state it. Every LLM
   output is validated against the contract before it reaches the user
   (`app/llm/validation.py`).

2. **The engine and feature layers must never depend on the LLM layer.** Data flows
   one direction: `engine → features → contract → LLM`. The LLM layer is a leaf.

3. **All code, comments, identifiers, commit messages, and docstrings are in
   English.** (Conversation with the human owner may be in Turkish.)

4. **⚠️ STOP-AND-ASK before any visual/UI/design work.** Do not generate UI
   layouts, component styling, color systems, landing pages, dashboards, or any
   visual asset without first asking the human owner. They decide per-checkpoint
   whether to use **Claude Design**. The checkpoints are listed in
   [`docs/DESIGN_CHECKPOINTS.md`](docs/DESIGN_CHECKPOINTS.md). Building non-visual
   frontend logic (API client, state, data fetching) is fine; skinning it is not,
   until asked.

5. **Every new module ships with tests.** No feature is "done" until its tests pass
   and the phase's Definition of Done is met.

6. **Work one task at a time, in the order given** in
   [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md). Keep changes small and
   reviewable. Update the phase checklist as you complete tasks.

## 3. How to pick up work

1. Open [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md).
2. Find the first unchecked task in the current phase.
3. Read the task's Definition of Done.
4. Implement, test, and mark it complete.
5. If the next task is behind a ⚠️ design checkpoint, **stop and ask the owner.**

## 4. Repository conventions

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic,
  `python-chess`, Celery, pytest. Lint/format with `ruff`; type-check with `mypy`.
- **Frontend:** Next.js (App Router) + TypeScript, a chessboard library
  (`react-chessboard` or Chessground), Recharts. (Styling decisions gated behind
  design checkpoints.)
- **Style:** Small, pure functions where possible. Type hints everywhere.
  Public functions get docstrings. Prefer explicit over clever.
- **Testing:** Deterministic tests. Chess features are validated against curated
  positions with known, human-verifiable answers (`backend/tests/fixtures/`).
- **Secrets:** Never log API keys or write them to disk in plaintext. See the
  security section of [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
- **Git:** Branch per task, Conventional Commits, PR + green CI to merge, never push to `main` directly — full rules in [`docs/GIT_WORKFLOW.md`](docs/GIT_WORKFLOW.md).

## 5. Commands

All backend commands run from `backend/` with the virtualenv active
(`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` elsewhere).

```bash
# setup (once)
cp .env.example .env                   # repo root; never commit .env
scripts/download_stockfish.sh          # pinned engine → backend/bin/ (gitignored)
cd backend && python -m venv .venv
pip install -e ".[dev]"

# run
uvicorn app.main:app --reload          # API → http://127.0.0.1:8000/health

# checks — all four must pass before a PR
ruff check .                           # lint
ruff format --check .                  # format
mypy app                               # types (strict)
pytest                                 # tests
pytest --cov=app --cov-report=term-missing

# database
alembic upgrade head                   # apply migrations
alembic downgrade -1                   # roll back one
alembic revision --autogenerate -m "add games table"

# infra (repo root)
docker compose up -d                   # postgres + redis
docker compose down                    # stop (add -v to wipe volumes)

# cli (Phase 1+)
python -m app.cli analyze path/to/game.pgn
```

## 6. Definition of Done (global)

A task is done when: code is written in English, tests pass, `ruff`/`mypy` are
clean, the phase checklist is updated, and — if the task touched anything the LLM
consumes — the Analysis Contract validation still passes.
