# ExplainChess

**A personal chess coach that turns Stockfish's raw numbers into human explanations — powered by your own LLM account.**

ExplainChess analyzes your games with Stockfish, then explains *why* a move was
weak, *what idea* the better move was based on, and *how* to recognize the same
pattern next time. Instead of showing you `+0.8 → -2.1` and calling `Nf3` the best
move, it tells you the reasoning in plain language, tuned to your rating.

## What makes it different

Two design decisions set ExplainChess apart from existing analysis tools:

1. **Grounded explanations.** The natural-language explanation never comes from an
   LLM guessing about chess. Our engine + feature-extraction layer produces a
   verified, structured description of the position (the *Analysis Contract*). The
   LLM only rewrites those verified facts into readable prose. It cannot invent
   moves, evaluations, or threats. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

2. **Bring Your Own Key (BYOK).** Users connect their own ChatGPT (OpenAI),
   Gemini (Google), or Claude (Anthropic) account. We provide the analysis
   infrastructure; the user's LLM provides the wording. This removes our per-user
   LLM cost, gives the user control over model/cost/privacy, and lets the product
   scale cheaply.

## Documentation map

| Document | Purpose |
|---|---|
| [`docs/PROJECT_OVERVIEW.md`](docs/PROJECT_OVERVIEW.md) | What the product is, who it's for, feature scope |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System design, the Analysis Contract, BYOK, tech stack |
| [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) | Folder structure + phase-by-phase build order (Claude Code tasks) |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Versions, milestones, and release plan |
| [`docs/RISKS.md`](docs/RISKS.md) | Blockers, open problems, and alternatives |
| [`docs/DESIGN_CHECKPOINTS.md`](docs/DESIGN_CHECKPOINTS.md) | Where visual/UI design is needed — Claude Code must stop and ask first |
| [`docs/GIT_WORKFLOW.md`](docs/GIT_WORKFLOW.md) | Branching model, naming, commit/merge/release rules |
| [`CLAUDE.md`](CLAUDE.md) | Working agreement + golden rules for Claude Code |

## Quick start

Requires Python 3.12+ and Docker.

```bash
cp .env.example .env            # local config (never commit .env)
docker compose up -d            # postgres + redis
scripts/download_stockfish.sh   # pinned Stockfish → backend/bin/

cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head            # apply migrations
uvicorn app.main:app --reload   # http://127.0.0.1:8000/health
```

Checks: `ruff check . && ruff format --check . && mypy app && pytest`.

## Status

**Phase 0 complete** — repository foundation: FastAPI skeleton with `/health`,
env-driven settings, Postgres + Redis via Docker, SQLAlchemy + Alembic, and CI
running `ruff`, `mypy`, and `pytest`. No chess logic yet.

Next: **Phase 1 — Engine & PGN core (CLI)**, targeting **v0.1**. See
[`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md).
