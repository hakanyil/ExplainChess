# ExplainChess — Project Overview

## 1. The problem

Every serious chess engine can tell you the best move and a numeric evaluation.
Almost none of them can tell you **why**. A typical analysis tool outputs:

```
Evaluation: +0.8 → -2.1
Best move:  Nf3
Line:       Nf3 d5 exd5
```

For a beginner or intermediate player, this is close to useless on its own. The
questions they actually have are:

- Why was *my* move bad?
- Why is the engine's move better?
- What threat did my opponent create after my move?
- My material is fine — so why did my position get worse?
- What was the underlying tactical or strategic idea?
- What should I look for in *similar* positions next time?

ExplainChess answers those questions.

## 2. The product

ExplainChess is a personal chess coach that combines Stockfish's calculation with
an **explanation-and-personalization layer**. Given a game, it:

1. Analyzes every position with Stockfish.
2. Extracts a verified, structured description of what changed (king safety,
   threats, activity, structure, tactics, plans).
3. Explains each critical moment in plain language, at the user's rating level.
4. Compares the user's move with the engine's suggestion across concrete criteria.
5. Learns the user's recurring mistakes over time and builds a personalized study
   plan and puzzles from their own games.

Example of the output for a single move — the user played `17. Qd2?`, the engine
prefers `17. Nf3!`:

> Qd2 develops the queen, but it weakens the defense of f2 and lets Black create
> kingside pressure with ...Ng4. Nf3 both keeps the king safer and controls e5,
> slowing Black's attack.

Followed by a side-by-side comparison:

| Criterion         | Your move (Qd2)     | Engine (Nf3)          |
|-------------------|---------------------|-----------------------|
| Evaluation        | -1.8                | +0.4                  |
| King safety       | Weakening           | Held                  |
| Center control    | Unchanged           | Improved              |
| Opponent threat   | ...Ng4 available    | ...Ng4 prevented      |
| Piece activity    | Queen passive       | Knight activated      |
| Long-term plan    | Unclear             | Castle + central push |

The user learns not just the right move, but the *thinking* behind it.

## 3. What makes ExplainChess different

The market already has strong analysis tools (Chess.com Game Review, Lichess
analysis, DecodeChess, and others). ExplainChess differentiates on two axes.

### 3.1 Grounded explanations (trust)

The explanation is **not** an LLM's opinion about a position. Our own engine +
feature-extraction layer produces a strict, verified data object — the **Analysis
Contract** — describing exactly what is true about the position. The LLM's only job
is to turn those verified facts into readable prose. It is explicitly forbidden from
inventing moves, evaluations, or threats, and every output is validated against the
contract before the user sees it.

This directly addresses the biggest weakness of "AI chess coach" products: LLMs
that hallucinate plausible-sounding but wrong chess analysis. In ExplainChess, the
chess correctness comes from Stockfish and deterministic feature code; the LLM only
supplies language.

### 3.2 Bring Your Own Key (BYOK)

The user connects **their own** LLM account — ChatGPT (OpenAI), Gemini (Google), or
Claude (Anthropic). ExplainChess supplies the analysis infrastructure; the user's
LLM supplies the wording.

Why this matters:

- **Cost:** The expensive part (LLM inference) is paid by the user's own account,
  so ExplainChess can scale without per-user LLM cost.
- **Control:** The user picks the model, controls spend, and keeps their data on
  their own provider account.
- **Privacy:** For privacy-conscious users, their game data goes to their own
  chosen provider, not through a shared black box.
- **Flexibility:** As models improve, users benefit immediately without us
  re-integrating.

A **no-LLM rule-based mode** always exists as a fallback, so the product is useful
even before a user connects a key.

## 4. Target users

- **Primary:** Beginner-to-intermediate players (roughly 800–1800) who want to
  *understand* their games, not just see numbers.
- **Secondary:** Coaches who want to generate explanations and drills for students.
- **Tertiary:** Stronger players who want fast, readable post-game summaries.

## 5. Feature scope

### Core features (v1.0 target)

1. **Automatic game analysis** — every move evaluated and classified (Best,
   Excellent, Good, Inaccuracy, Mistake, Blunder, Missed Opportunity). Classification
   considers position character, not just centipawn loss.
2. **Move comparison screen** — user's move vs. engine's move across material, king
   safety, activity, center, space, pawn structure, threats, hanging pieces, tactics,
   long-term plan, and the opponent's strongest reply. Users can also compare two
   candidate moves of their own choosing.
3. **"Why?" button** — on any result, generates a grounded natural-language
   explanation from the Analysis Contract, at the user's level.
4. **Critical-moment detection** — the system highlights the few positions that
   actually decided the game rather than narrating every move equally.
5. **Personal mistake profile** — recurring error patterns across many games, with
   measurable feedback ("In your last 20 games, you missed a one-move threat 7 times").
6. **Personalized study plan & puzzles** — drills generated from the user's own
   mistakes, grouped by theme.

### Deferred / advanced features (v1.x+)

Chess.com & Lichess auto-import, instant post-game analysis, voice coach, "guess the
move" interactive mode, evaluating the user's own written explanation, mobile app,
multiplayer study rooms, coach/student panels, opening-repertoire analysis, weekly
progress reports.

## 6. Non-goals (explicit scope boundaries)

- ExplainChess is **not** a playing engine or a place to play live games.
- It does **not** try to out-calculate Stockfish; it explains Stockfish.
- The LLM layer does **not** perform chess reasoning; it only phrases verified facts.
- v1.0 does not need every feature above — see [`ROADMAP.md`](ROADMAP.md).

## 7. Success criteria

- A tester who does not know the position can read an explanation and correctly
  identify the key idea of the move.
- Explanations never contradict the engine or reference moves/threats that do not
  exist (enforced by contract validation).
- A returning user's mistake profile visibly reflects their real recurring errors.
- The product is usable end-to-end without the user writing any chess notation by
  hand — just upload a PGN and read.
