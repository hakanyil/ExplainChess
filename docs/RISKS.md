# ExplainChess — Risks, Blockers & Alternatives

Each risk lists its impact, why it matters, and concrete alternatives/mitigations.
Risks are ordered roughly by how likely they are to derail the project.

---

## R1 — Feature-extraction accuracy *(highest technical risk)*

**Impact:** High. Translating engine numbers into human chess concepts ("king
safety got worse", "the knight is passive") is genuinely hard. Wrong features →
wrong explanations → users lose trust, which kills the product's entire value
proposition.

**Alternatives / mitigations:**
- Start with a **small set of high-confidence features** (material, hanging pieces,
  king attackers/defenders) and expand only as each is validated.
- **Engine-assisted extraction:** derive threats and tactics from Stockfish's
  multi-PV output and shallow searches instead of fragile hand-written pattern
  matching. Let the engine's real calculation ground the facts.
- Maintain a **curated evaluation set** of positions with expert-verified expected
  facts; every extractor is tested against it (see `tests/features/`).
- Keep the **rule-based renderer as the correctness baseline** — if the plain
  template can't state a fact correctly, the feature isn't ready.
- Ship a **confidence signal**: when features are uncertain, the explanation says
  less rather than risking a wrong claim.

---

## R2 — LLM hallucination despite grounding

**Impact:** High. Even constrained, an LLM can invent a move, misstate an
evaluation, or contradict the engine — exactly the failure mode we're differentiating
against.

**Alternatives / mitigations:**
- **Contract-only prompting:** the LLM receives only the Analysis Contract and is
  told never to introduce facts not present in it.
- **Structured output + low temperature** to constrain form and reduce drift.
- **Post-generation validation** (`llm/validation.py`): every move/eval/threat the
  LLM mentions must exist in the contract, or the output is rejected.
- **Retry-once-then-fall-back:** on failure, retry with a stricter prompt, then fall
  back to the rule-based renderer. The user always gets a correct answer.
- The LLM is **never asked to compute chess** — only to phrase verified facts.

---

## R3 — BYOK friction & UX

**Impact:** High for adoption. Requiring users to obtain their own OpenAI / Google /
Anthropic key is a real barrier: different sign-up flows, billing setup, key formats,
model availability, and rate limits per provider.

**Alternatives / mitigations:**
- **Excellent onboarding**, one guide per provider, with key **validation on entry**.
- **Always-available rule-based mode:** the product is useful with **zero keys**, so
  BYOK is an upgrade, not a gate.
- Graceful **rate-limit/error handling** with clear messaging.
- Optional future **managed/hosted LLM tier** for users who don't want BYOK
  (monetization path, added after v1.0).
- Consider supporting **OpenAI-compatible endpoints** so power users can point at
  local or alternative models.

---

## R4 — API-key security & liability

**Impact:** High if mishandled. Storing third-party credentials is sensitive; a leak
would be serious.

**Alternatives / mitigations (see ARCHITECTURE §8):**
- **Mode A — never store** (per-request passthrough): most secure default option for
  privacy-first users.
- **Mode B — encrypted at rest** (default): symmetric encryption (Fernet) locally,
  envelope encryption via KMS in production; decrypt only in worker memory.
- **Mode C — browser-direct:** backend never sees the key (limited by provider CORS).
- Hard rules: keys **never logged**, never returned by the API after entry, always
  user-deletable. Add clear disclaimers about how keys are used.

---

## R5 — Stockfish compute cost & latency

**Impact:** Medium–High. Deep analysis of every position is CPU-heavy; a full game
can take minutes; many concurrent users get expensive.

**Alternatives / mitigations:**
- **Async jobs** (Celery) so analysis never blocks a request.
- **Evaluation cache** keyed by FEN + depth (Redis) — identical positions are never
  recomputed.
- **Adaptive depth:** shallow pass over the whole game, deep only on critical moments.
- **Engine process pool** to avoid per-position startup cost.
- **Concurrency caps** and per-user quotas.
- Offload some work to **WASM Stockfish in the browser** for interactive exploration.

---

## R6 — Cost model / sustainability

**Impact:** Medium. LLM cost is offloaded to the user via BYOK, but Stockfish compute
is still ours.

**Alternatives / mitigations:**
- BYOK removes the single largest cost (LLM inference).
- **Free tier with limits** (games/day, depth caps) + **paid tier** for heavier
  engine use and/or an optional hosted-LLM tier.
- Aggressive caching (R5) reduces repeat compute, especially for popular openings.

---

## R7 — Explanation-quality evaluation

**Impact:** Medium. It's hard to *know* explanations are good, and quality is the
product.

**Alternatives / mitigations:**
- A **golden evaluation set** of positions with expert-written reference explanations.
- **Automated checks:** does the explanation match the contract? correct side to
  move? does it name the real threat? no fabricated moves?
- In-product **thumbs up/down** feedback to surface weak explanations.
- Periodic **manual review** of a sample, especially after prompt or feature changes.
- This is a **release gate** for every user-facing version (see ROADMAP).

---

## R8 — Legal / Terms of Service

**Impact:** Medium. Importing games from Chess.com/Lichess and BYOK LLM usage must
respect provider terms.

**Alternatives / mitigations:**
- Use **official APIs** (Lichess has a well-documented public API; Chess.com publishes
  a public API) rather than scraping; respect rate limits and terms.
- For BYOK, the user operates under **their own** provider account and ToS; we surface
  clear notices.
- Defer import to v1.0 so it isn't on the critical path early.

---

## R9 — Provider / dependency API drift

**Impact:** Medium. LLM and engine APIs change; a breaking change could stall a
provider integration.

**Alternatives / mitigations:**
- The `LLMProvider` **abstraction isolates** provider-specific code to one file each.
- **Pin versions**; integration tests per provider; feature-flag providers so one
  breaking change doesn't take down the others.

---

## R10 — Crowded market / weak differentiation

**Impact:** Medium (business). Several analysis tools already exist.

**Alternatives / mitigations:**
- Lean hard into the two genuine differentiators: **trustworthy grounded
  explanations** (correctness owned by the engine, not an LLM's guess) and **BYOK**
  (no per-user LLM cost; user controls model, spend, and privacy).
- Add the **personalized mistake profile from your own games** as the retention hook —
  "learn *your* recurring thinking errors", not generic tips.
- Message the core promise clearly: *learn the thinking, not just the move.*

---

## R11 — Scope creep

**Impact:** Medium. The feature wishlist is large and easy to over-invest in.

**Alternatives / mitigations:**
- **Strict MVP:** Phases 1–3 (CLI) prove value before any UI.
- **Milestone gates** with explicit release criteria (ROADMAP).
- All advanced features are **explicitly deferred to v1.x**.

---

## R12 — Solo/small-team bandwidth

**Impact:** Medium. Broad surface area (engine, features, LLM, API, frontend, infra)
for a small team.

**Alternatives / mitigations:**
- **CLI-first sequencing** removes frontend and infra from the early critical path.
- Use **Claude Code** to implement the phased, well-specified tasks in this plan.
- Defer visual/design work behind **checkpoints** so it doesn't compete with core
  engineering (and can be handed to **Claude Design** when the owner chooses).

---

## Quick-reference matrix

| ID | Risk | Impact | First line of defense |
|----|------|--------|-----------------------|
| R1 | Feature accuracy | High | Small validated feature set + engine-assisted facts |
| R2 | LLM hallucination | High | Contract-only prompts + output validation + fallback |
| R3 | BYOK friction | High | No-key rule-based mode + great onboarding |
| R4 | Key security | High | Never store (Mode A) / encrypt at rest (Mode B) |
| R5 | Engine cost/latency | Med-High | Async + cache + adaptive depth + pool |
| R6 | Cost model | Medium | BYOK offload + tiers + caching |
| R7 | Explanation quality | Medium | Golden set + automated checks + release gate |
| R8 | Legal/ToS | Medium | Official APIs, defer import |
| R9 | API drift | Medium | Provider abstraction + version pinning |
| R10 | Market | Medium | Grounding + BYOK + personal profile |
| R11 | Scope creep | Medium | MVP + milestone gates |
| R12 | Bandwidth | Medium | CLI-first + Claude Code + deferred design |
