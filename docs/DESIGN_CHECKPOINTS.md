# ExplainChess — Design Checkpoints

## The rule (for Claude Code)

> **⚠️ Before doing ANY visual, UI, layout, styling, or design work at a checkpoint
> below, STOP and ask the human owner.** The owner decides, per checkpoint, whether
> to hand that work to **Claude Design**. Do not generate component styling, color
> systems, layouts, dashboards, marketing pages, or visual assets until you have
> explicit sign-off for that specific checkpoint.

**What is NOT gated:** non-visual frontend engineering — the API client, typed
models, state management, data fetching, routing wiring, and component *logic* — may
proceed without asking. Only the *visual/design* layer is gated.

**How to ask (template):**
> "We've reached **[CP-x: name]**, which needs visual design. Do you want to design
> this with Claude Design, or should I proceed with a plain functional version /
> your own design? I'll wait for your decision before doing any visual work here."

Then wait for the answer. Log the decision (Claude Design / functional / owner
provides design) next to the checkbox.

---

## Checkpoint list

Ordered by when they occur in [`DEVELOPMENT_PLAN.md`](DEVELOPMENT_PLAN.md).

### CP-1 — Core analysis UI *(Phase 5, v0.3)*
The primary screen: chessboard, evaluation bar, and move-tree layout, plus the
overall visual language (spacing, typography, color, light/dark). This is the most
important design decision in the app — it sets the tone for everything else.
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-2 — Move-comparison screen *(Phase 5, v0.3)*
Side-by-side "your move vs. engine move": two mini-boards and the criteria table
(king safety, activity, threats, plan, etc.), including how the "Why?" explanation is
presented.
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-3 — Evaluation graph & charts *(Phase 5, v0.3)*
The per-game evaluation curve and any supporting charts (Recharts): styling, colors,
markers for critical moments, and interaction.
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-4 — BYOK settings & onboarding flow *(Phase 5, v0.3)*
The screens for connecting a ChatGPT / Gemini / Claude account: provider selection,
key entry/validation, the per-provider help, and messaging about how keys are used.
Good design here directly reduces BYOK friction (see RISKS R3).
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-5 — Personal mistake-profile dashboard *(Phase 6, v0.4/v1.0)*
The dashboard visualizing recurring mistakes, trends over time, and measurable
feedback ("7 missed one-move threats in your last 20 games").
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-6 — Puzzle / training UI *(Phase 6, v1.0)*
The interface for solving puzzles generated from the user's own mistakes: board
interaction, hints, success/failure states, and progress.
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-7 — Landing / marketing page *(v1.0)*
The public-facing page communicating the two differentiators (grounded explanations +
BYOK) and the "learn the thinking, not just the move" promise.
- **Needs design?** Yes. **Status:** ⬜ awaiting owner decision.

### CP-8 — Mobile app design *(v1.x)*
Only if/when a mobile app is on the roadmap. Full mobile visual design.
- **Needs design?** Yes. **Status:** ⬜ deferred (post-v1.0).

---

## Decision log

Fill this in as checkpoints are reached.

| Checkpoint | Decision (Claude Design / Functional / Owner) | Date | Notes |
|------------|-----------------------------------------------|------|-------|
| CP-1 | | | |
| CP-2 | | | |
| CP-3 | | | |
| CP-4 | | | |
| CP-5 | | | |
| CP-6 | | | |
| CP-7 | | | |
| CP-8 | | | |
