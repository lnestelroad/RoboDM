---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Prompt Architecture — Persona-First, Structured Context Injection, RAG Near Query

## Context and Problem Statement

The ttrpg-agent system's four agents each require carefully designed system prompts and context injection strategies to produce accurate, consistent, and high-quality outputs. Poor prompt architecture produces agents that drift from RAW OSE rules, confuse mechanical state with narrative context, miss roll prompts, generate incorrect combat math, or produce generic DM narration that lacks the old school aesthetic. The system has three distinct context sources that must be injected into each agent turn: the static system prompt (persona and behavioral constraints), the dynamic game state (current GameState Pydantic model), and the retrieved RAG context (relevant rules and campaign knowledge). How these sources are ordered, structured, and presented to the model significantly affects output quality, rules accuracy, and narrative consistency. What prompt architecture principles should govern all four agents?

## Decision Drivers

* OSE RAW accuracy is a hard requirement — the agent must adjudicate rules correctly, not approximately
* Narrative quality and old school aesthetic consistency must be maintained across long sessions
* The GameState Pydantic model contains the authoritative mechanical state — it must be injected as structured data, not summarized as prose
* RAG context contains retrieved rules and procedures — it must be positioned where the model attends to it most strongly
* Roll prompts must never be missed — the agent must always prompt for player dice input before resolving any roll
* Procedures retrieved from RAG must be followed completely — partial procedure execution causes rules errors
* Mentor coach notes must be clearly separated from narrative output — the player must never confuse a DM note with story content
* System prompts must define constraints (what the agent must never do) as explicitly as capabilities (what the agent does)
* Context window efficiency matters for long sessions — verbose prompts consume tokens that could hold session history

## Considered Options

* Persona-first with structured GameState injection and RAG near query
* Instructions-first with prose GameState summary and RAG at top of context
* Flat prompt with all context merged into a single system message
* Minimal system prompt relying entirely on RAG context for behavioral grounding

## Decision Outcome

Chosen option: "Persona-first with structured GameState injection and RAG immediately before user message", because models attend most strongly to content adjacent to the current query, the persona-first approach establishes identity before constraints producing more consistent behavioral adherence, and structured GameState injection is more accurate than prose summaries for mechanical data. These principles apply consistently across all four agents with agent-specific adaptations.

### Consequences

* Good, because RAG context placed immediately before the user message maximizes model attention to retrieved rules — correct adjudication improves measurably
* Good, because persona-first establishment produces consistent behavioral adherence across long sessions — the agent knows what it is before it knows what to do
* Good, because GameState as structured Pydantic model prevents numerical errors — HP, XP, spell slots are exact values, not approximations
* Good, because constraints defined explicitly (NEVER do X) are more reliable than implicitly relying on the persona to avoid bad behavior
* Good, because structured reasoning before narration (think then speak) reduces mechanical errors in complex adjudication
* Good, because mentor notes separated by a clear visual divider prevents player confusion between story and craft content
* Bad, because structured GameState injection consumes more tokens than a prose summary — context window fills faster
* Bad, because four agents require four carefully maintained system prompts — maintenance burden for a solo developer
* Neutral, because prompt architecture is an ongoing tuning process — these principles define the starting structure, not the final word

### Confirmation

All four agents follow this context ordering in every turn:

```
[TURN STRUCTURE — ALL AGENTS]

1. System Prompt (static, set at agent instantiation)
   └── Identity/Persona paragraph
   └── Core responsibilities
   └── Behavioral constraints (NEVER / ALWAYS rules)
   └── Output format instructions
   └── Agent-specific sections (roll format, mentor mode, etc.)

2. Conversation History (dynamic, grows each turn)
   └── Previous turns up to compaction threshold
   └── Compacted summary replacing older turns (Play agent only)

3. Dynamic Context Block (injected each turn as user-role message)
   └── Current GameState (structured — direct Pydantic model serialization)
   └── Campaign context summary (one paragraph, updated at checkpoints)

4. RAG Context Block (injected immediately before current user message)
   └── Retrieved chunks relevant to the current query/situation
   └── Ordered by relevance score
   └── Each chunk labeled with source and page number

5. Current User Message
   └── Player's action, question, or roll result
```

This ordering is enforced by the agent's turn construction logic — never varies. The RAG context block (item 4) is always the last content before the user's message regardless of how much other context has been injected.

Behavioral constraints format in system prompts — explicit NEVER/ALWAYS rules:

```
[Play Agent constraint examples]
NEVER resolve a dice roll without first prompting the player with
the exact roll required using the ► Roll format.

NEVER contradict retrieved RAG context — if a rule is in the
retrieved context, follow it exactly.

NEVER make decisions that belong to the player — present options,
do not choose.

NEVER narrate content from Hidden Information sections of NPC notes
— use them only to inform consistent NPC behavior.

ALWAYS flag judgment calls explicitly — "ruling: [decision] because
[reason]" before narrating the outcome.

ALWAYS update game state fields before narrating outcomes — state
accuracy takes precedence over narrative flow.
```

Structured reasoning pattern for complex adjudication (Play agent, mechanical turns):

```
[Internal reasoning — not shown to player]
SITUATION: [what is being resolved]
RELEVANT RULE: [retrieved rule text and source]
CHARACTERS INVOLVED: [relevant GameState fields]
CALCULATION: [step by step math]
RESULT: [outcome]
[End internal reasoning]

[Narration to player]
[Outcome narrated in prose]
```

This think-then-speak pattern is prompted by including "Before narrating, work through the mechanical resolution step by step" in the system prompt for mechanical turns. It is not shown to the player — it happens in the model's reasoning before the narrative output.

## Pros and Cons of the Options

### Persona-first with structured GameState and RAG near query (chosen)

* Good, because persona establishment before constraints produces consistent identity
* Good, because RAG near query maximizes attention to retrieved rules
* Good, because structured GameState prevents numerical errors
* Good, because explicit constraints are more reliable than implicit behavioral guidance
* Neutral, because structured GameState consumes more tokens than prose summary — acceptable tradeoff for accuracy

### Instructions-first with prose GameState summary and RAG at top

* Good, because instructions-first is a common and validated prompting approach
* Bad, because RAG at top of context is far from the current query — model attention is weaker
* Bad, because prose GameState summary introduces summarization errors — "the party has about 14 HP" vs "Aldric: 14/18 HP, Mira: 7/12 HP"
* Bad, because instructions before persona can produce rule-following without consistent identity — agents that follow rules but lack character

### Flat prompt with all context merged

* Good, because simplest structure — no distinct sections to manage
* Bad, because no clear separation between persona, constraints, state, and retrieved context
* Bad, because merged context makes it difficult to identify which context element is driving agent behavior during debugging
* Bad, because retrieved rules context blends with game state — the model cannot distinguish between "current HP" and "the rule for HP recovery"

### Minimal system prompt relying on RAG

* Good, because smallest system prompt — maximum context window for session history
* Bad, because behavioral grounding is weak — the agent's persona, constraints, and output format must be re-established every session via RAG
* Bad, because RAG retrieval cannot guarantee behavioral guidelines are always retrieved — a missed retrieval produces an ungrounded agent
* Bad, because persona consistency across long sessions depends entirely on retrieved content being present — fragile

## More Information

Agent-specific prompt sections beyond the shared architecture:

**Play Agent additions:**

```
GAME STATE INJECTION FORMAT
Current GameState serialized as structured YAML block:
  characters: [list with name, class, level, HP, AC, status per character]
  active_combat: [initiative order, enemy HP if applicable]
  current_location: [location name, description summary]
  current_ingame_date: [date]
  active_conditions: [any ongoing effects]
  recent_events: [last 3 significant events for continuity]

ROLL PROMPTING RULE
Format: ► Roll [NdX] + [modifier] ([modifier source]): [reason]
Example: ► Roll 1d20 + 1 (STR mod): attack roll against the goblin
Wait for player numerical response before any resolution.
Never resolve a roll that the player has not yet provided.

MENTOR MODE INJECTION (when ON)
After significant rulings, append below a Rich Rule() divider:
📖 DM NOTE: [one to two sentences of craft observation]
Trigger criteria: interesting rules interactions, morale cascades,
reaction roll outcomes, narrative decision points worth reflecting on.
Never on routine rolls. Maximum one note per agent turn.
```

**Oracle Agent additions:**

```
OUTPUT CONTRACT
Return ONLY source references. Never explain the rule.
Never answer the question directly. Always point to the book.
If zero results: "No matching sources found in your library."
Never fabricate a page number or source title.
```

**Mentor Agent additions:**

```
SESSION ANALYSIS APPROACH
Reference specific events from the injected session log.
Never generalize — "in session 3 when the morale check
triggered the orc retreat" not "when morale checks come up."
Maximum two actionable focus points per debrief.
End every debrief with exactly one reflection question.
```

**Prompt maintenance guidance:**
System prompts live in `agents/[agent]/prompts.py` as module-level string constants. Changes to system prompts do not require code changes elsewhere — only the prompt constant changes. Prompt versions should be noted in comments with the date of change. Significant prompt changes that affect agent behavior should be documented as ADR amendments.

Related ADRs: ADR-001 (four agents — four system prompts following these principles), ADR-002 (Pydantic AI — GameState injection via deps, not system prompt string), ADR-003 (hybrid state — GameState Pydantic model is the structured context injected per turn), ADR-018 (LLM selection — prompt architecture interacts with model capability), ADR-020 (temperature — temperature affects how strictly the model follows prompt constraints), ADR-021 (turn complexity routing — structured reasoning pattern applies to mechanical turns).
