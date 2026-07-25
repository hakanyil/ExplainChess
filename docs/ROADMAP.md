# ExplainChess — Roadmap, Versions & Releases

Milestones map directly onto the phases in
[`DEVELOPMENT_PLAN.md`](DEVELOPMENT_PLAN.md). The strategy is to prove the unique,
hard part (grounded explanations) on a CLI before investing in API and UI.

---

## Version overview

| Version | Name | Phases | Audience | Ships when |
|---|---|---|---|---|
| **v0.1** | Internal Alpha | 0–1 | Team only | Engine + classification work on the CLI |
| **v0.2** | Alpha | 2–3 | Team + trusted testers | Grounded explanations (BYOK) work on the CLI |
| **v0.3** | Private Beta | 4–5 | Invite-only users | Usable web app end-to-end |
| **v0.4** | Public Beta | 5 (polished) + profiling | Open sign-up | Accounts, persistence, mistake profiling |
| **v1.0** | Public Release | 6 + design polish + import | Everyone | Study features, polished UI, Lichess/Chess.com import |
| **v1.x+** | Growth | advanced features | Everyone | Voice, live, mobile, coach panels, etc. |

**Earliest release:** **v0.3 (Private Beta)** — the first build a real user can use
end-to-end in a browser. **Public launch:** **v1.0**.

---

## Milestone detail

### M1 — v0.1 Internal Alpha (Phases 0–1)
**Theme:** Prove we can analyze real games.
- Repo runs, tested, linted, CI green.
- CLI analyzes a PGN → per-move evaluations + context-aware classification.
- **Release criteria:** correct evaluations and labels on a set of known test games;
  CI green.
- **Not a public release** — internal validation only.

### M2 — v0.2 Alpha (Phases 2–3)
**Theme:** The differentiator is real.
- Feature extraction + Analysis Contract produce verified, human-checkable facts.
- Rule-based explanations work with no LLM.
- BYOK LLM layer turns the contract into fluent prose for OpenAI / Gemini / Anthropic.
- Output validation provably blocks fabricated moves/evals; template fallback works.
- **Release criteria:** on the curated position set, contracts match expected facts;
  LLM explanations pass validation; fallback triggers correctly. Share with a handful
  of trusted testers (still CLI).
- **This is the go/no-go milestone** — if grounded explanations don't feel
  trustworthy here, fix them before building any UI.

### M3 — v0.3 Private Beta (Phases 4–5)
**Theme:** First usable product.
- HTTP API with accounts, async analysis jobs, stored results.
- Web app: board, eval bar, move tree, evaluation graph, move-comparison screen,
  "Why?" button, BYOK settings.
- **Release criteria:** a new invited user can, in the browser, upload a PGN, navigate
  the game, see the eval graph, open the comparison screen, and get grounded
  explanations — without touching notation by hand.
- **First real release.** Invite-only to gather feedback and validate BYOK UX.
- ⚠️ Contains design checkpoints CP-1…CP-4 — the owner decides on Claude Design.

### M4 — v0.4 Public Beta (Phase 5 polished + profiling)
**Theme:** Learning from your own games.
- Robust accounts and persistence.
- Personal mistake profile with measurable, per-user feedback.
- Polished analysis UX based on private-beta feedback.
- **Release criteria:** open sign-up; a returning user sees their real recurring
  mistakes reflected accurately.

### M5 — v1.0 Public Release (Phase 6 + polish + import)
**Theme:** A complete coach.
- Study recommendations + puzzles generated from the user's own mistakes.
- Lichess & Chess.com import via official APIs.
- Design-polished across the app; onboarding and docs complete.
- **Release criteria:** the full core loop — import/upload → grounded analysis →
  personal profile → targeted practice — works reliably; explanation quality passes
  the evaluation set; onboarding is smooth for a first-time user with no chess-tool
  experience.
- ⚠️ Contains design checkpoints CP-5…CP-7.

### v1.x+ — Growth
Prioritized after v1.0 based on usage: instant post-game analysis, "guess the move"
mode, evaluating the user's own written explanation, voice coach, mobile app,
multiplayer study rooms, coach/student panels, opening-repertoire analysis, weekly
progress reports.

---

## Release gates (apply to every user-facing release)

Before shipping v0.3 and every version after it:

1. All tests, `ruff`, and `mypy` pass in CI.
2. Explanation-quality check passes on the evaluation position set (no contradictions
   with the engine; no fabricated moves/threats).
3. BYOK: adding, validating, and deleting a key works; keys never appear in logs or
   API responses; the no-key rule-based mode still works.
4. A cold first-time user can complete the core loop without help.
5. Any UI changed since the last release passed its design checkpoint (owner sign-off).

---

## Sequencing rationale

- **CLI before UI** keeps early effort on the risky, valuable core and lets us
  validate explanation quality without frontend work.
- **v0.2 is the pivotal gate.** The whole product thesis (trustworthy grounded
  explanations + BYOK) must be proven here before UI investment.
- **Design is deliberately deferred** to Phases 5–6 so the owner can decide, per
  checkpoint, whether to use Claude Design — without blocking core engineering.
