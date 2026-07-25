# ExplainChess — Git Workflow

This defines how we branch, commit, merge, and release. The model is intentionally
mapped onto the phases in [`DEVELOPMENT_PLAN.md`](DEVELOPMENT_PLAN.md) and the
versions in [`ROADMAP.md`](ROADMAP.md), so the git history mirrors the plan.

---

## 1. Branching model — GitHub Flow + milestone tags

We use **GitHub Flow** (not Git Flow):

- **`main` is always green and releasable.** CI must pass on `main` at all times.
- All work happens on **short-lived branches** created off `main`.
- Work returns to `main` through a **Pull Request** with a passing CI gate.
- **Releases are git tags** on `main` (`v0.1`, `v0.2`, …), taken when a milestone's
  release criteria are met.

**Why this and not Git Flow?** This is a small team building CLI-first with a single
active line of development. A long-lived `develop` branch and heavy release/hotfix
branches would add ceremony with no payoff. GitHub Flow keeps `main` shippable and
history simple. We add a `release/*` branch **only later**, if/when we need to
maintain an old public version while `main` moves ahead (see §13).

---

## 2. `main` branch rules

- **Protected.** No direct pushes. Every change lands via PR.
- **CI required.** A branch cannot merge unless `ruff`, `mypy`, and `pytest` pass.
- **Always green.** If `main` ever goes red, fixing it is the top priority.
- The initial repository scaffold (Phase 0) may be committed directly as the very
  first commit; after that, PRs only.

---

## 3. Branch naming

Format: `type/pN-short-description` (lowercase, hyphens, no spaces).
`pN` ties the branch to a development phase; `cpN` ties a design branch to a checkpoint.

| Type prefix | Use for | Example |
|---|---|---|
| `feature/` | New functionality from the dev plan | `feature/p1-stockfish-client` |
| `fix/` | Bug fixes | `fix/p2-king-safety-off-by-one` |
| `refactor/` | Restructuring without behavior change | `refactor/p3-provider-factory` |
| `test/` | Adding/expanding tests only | `test/p2-tactics-fixtures` |
| `chore/` | Tooling, deps, build, config | `chore/p0-ruff-mypy-setup` |
| `ci/` | CI/CD pipeline changes | `ci/p0-github-actions` |
| `docs/` | Documentation only | `docs/update-architecture` |
| `perf/` | Performance work | `perf/p5-eval-cache` |
| `design/` | **Gated** visual/UI work (see §11) | `design/cp1-analysis-ui` |
| `release/` | Release stabilization (only if needed, §13) | `release/v0.3` |
| `hotfix/` | Urgent fix to a released version | `hotfix/v1.0-key-leak` |

Rules: keep names short and specific; one clear subject per branch; use the phase
prefix so the branch maps to the roadmap.

---

## 4. When to create a new branch

- **One branch per task** (or a tight cluster of tightly-coupled tasks) from
  [`DEVELOPMENT_PLAN.md`](DEVELOPMENT_PLAN.md). Not one giant branch per phase.
- Branch **off the latest `main`** every time. Pull `main` first.
- Keep branches **short-lived** (ideally merged within a day or two). Long branches
  drift and cause painful merges.
- **Do not** create a `design/*` branch until the owner has approved that design
  checkpoint (§11).

Rule of thumb: if a branch is getting large or touching many unrelated areas, split
it. A branch should map to a single reviewable unit of work with its own DoD.

---

## 5. Commit messages — Conventional Commits

Format: `type(scope): summary` — imperative mood, English, ≤ ~72 chars for the
summary. Body optional for context.

Types: `feat`, `fix`, `refactor`, `test`, `chore`, `ci`, `docs`, `perf`.

Examples:
```
feat(engine): add pooled Stockfish UCI client
fix(features): correct pawn-shield count for castled king
test(explanation): add curated positions for contract builder
chore(deps): pin python-chess and add ruff config
docs(git): document branching and release model
```

This convention pairs cleanly with squash-merging and makes a future changelog
trivial to generate.

---

## 6. Pull Requests & merging to `main`

Open a PR when the task's **Definition of Done** is met (tests pass, `ruff`/`mypy`
clean, phase checklist updated).

Merge procedure:
1. **Rebase the branch on the latest `main`** (`git pull --rebase origin main`) to
   keep history linear and resolve conflicts on the branch, not on `main`.
2. Ensure **CI is green** on the PR.
3. **Squash-merge** so each feature/task becomes **one commit on `main`** with a
   Conventional-Commits title.
4. **Delete the branch** after merge.

Even when working solo, use a PR: it gives the CI gate and a self-review checkpoint.
Small `chore/`/`docs/` changes may fast-track, but still go through a branch + PR.

---

## 7. Releases & tags

- A **release is an annotated tag** on `main`, created when a milestone's release
  criteria in [`ROADMAP.md`](ROADMAP.md) are satisfied and CI is green.
- Use semantic-ish version tags: `v0.1`, `v0.2`, `v0.3`, `v0.4`, `v1.0`, then
  `v1.1`, `v1.2`, …
- Create the tag on the exact merge commit that completes the milestone:
  ```bash
  git checkout main && git pull
  git tag -a v0.1 -m "v0.1 Internal Alpha: engine + PGN CLI, move classification"
  git push origin v0.1
  ```
- Publish a **GitHub Release** from the tag with short notes (what shipped, what to
  test). Notes can be assembled from the squash-merge commit titles.

---

## 8. Phase → branch → milestone-tag mapping

| Phase | Typical branch prefixes | Merges to | Tag on completion |
|---|---|---|---|
| **Phase 0** Foundation | `chore/p0-*`, `ci/p0-*` | `main` | — (no release) |
| **Phase 1** Engine & CLI | `feature/p1-*`, `test/p1-*` | `main` | **`v0.1`** |
| **Phase 2** Features & Contract | `feature/p2-*`, `test/p2-*` | `main` | (part of `v0.2`) |
| **Phase 3** BYOK LLM layer | `feature/p3-*`, `test/p3-*` | `main` | **`v0.2`** |
| **Phase 4** API & persistence | `feature/p4-*`, `test/p4-*` | `main` | (part of `v0.3`) |
| **Phase 5** Web frontend | `feature/p5-*`, `design/cp1-4-*` ⚠️ | `main` | **`v0.3`**, then **`v0.4`** after polish |
| **Phase 6** Study features | `feature/p6-*`, `design/cp5-6-*` ⚠️ | `main` | **`v1.0`** |

⚠️ `design/*` branches only after the owner approves the checkpoint (§11).

---

## 9. `.gitignore`

A ready [`.gitignore`](../.gitignore) is included at the repo root. It covers Python
caches/venvs, Node/Next build output, IDE/OS files, and local DB files.

**Do keep in git:** Alembic migrations (`backend/alembic/versions/`), small test
PGNs in `backend/tests/fixtures/`, `.env.example` (a placeholder, no real secrets).

---

## 10. Secrets & large files (critical)

- **Never commit secrets.** No `.env`, no BYOK API keys, no encryption key. These are
  gitignored — do not force-add them. Commit only a `.env.example` with placeholder
  values. If a secret is ever committed by accident, rotate it immediately and purge
  it from history.
- **Do not commit the Stockfish binary.** It is fetched by
  `scripts/download_stockfish.sh` into a gitignored path. The `.nnue` network file is
  also gitignored (large).
- **Large data via Git LFS.** Small fixture PGNs are fine in git; if we ever need
  large datasets or binaries, add **Git LFS** rather than committing them directly.

---

## 11. Design-checkpoint git gate

Creating a `design/*` branch is itself gated by the STOP-AND-ASK rule in
[`DESIGN_CHECKPOINTS.md`](DESIGN_CHECKPOINTS.md):

1. Reach a design checkpoint (CP-1 … CP-8).
2. **Ask the owner** whether to use Claude Design / a functional version / their own
   design. **Wait for the answer.**
3. Only then create the `design/cpN-*` branch and start visual work.

Non-visual frontend logic (API client, state, data fetching) does **not** need a
`design/*` branch and can proceed on normal `feature/p5-*` branches.

---

## 12. Example: a full Phase 1 flow

```bash
# start a task from the dev plan
git checkout main && git pull
git checkout -b feature/p1-stockfish-client

# ... implement UCI wrapper + tests ...
git add backend/app/engine/ backend/tests/engine/
git commit -m "feat(engine): add pooled Stockfish UCI client"

# sync + open PR
git pull --rebase origin main
git push -u origin feature/p1-stockfish-client
# open PR, wait for green CI, squash-merge, delete branch

# next task
git checkout main && git pull
git checkout -b feature/p1-pgn-parser
# ... repeat ...

# after all Phase 1 tasks are merged and v0.1 criteria are met:
git checkout main && git pull
git tag -a v0.1 -m "v0.1 Internal Alpha"
git push origin v0.1
```

---

## 13. Alternative model — when to switch later

Adopt a heavier model **only if** a real need appears:

- **`release/*` branches:** once there's a live public version (v1.0+) that needs
  patching while `main` develops the next version, cut `release/v1.0`, fix there,
  tag `v1.0.x`, and merge the fix back into `main`.
- **`hotfix/*` branches:** for urgent production fixes to a released tag.
- **Git Flow (long-lived `develop`):** only worth it if multiple features must be
  staged together across a longer release train. Not needed pre-v1.0.

Until then, GitHub Flow + tags is the standard.

---

## 14. Claude Code quick rules

- Branch off the latest `main` for every task; name it `type/pN-desc`.
- One reviewable unit per branch; keep it short-lived.
- Conventional Commits, in English.
- Open a PR when the task DoD is met; require green CI.
- Rebase on `main`, then **squash-merge**, then delete the branch.
- Never push to `main` directly; never commit secrets or the Stockfish binary.
- Tag `main` at milestones per the table in §8.
- **Do not create a `design/*` branch without owner sign-off** for that checkpoint.
