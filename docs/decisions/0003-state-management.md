---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Hybrid State Management — In-Context GameState + SQLite + Obsidian

## Context and Problem Statement

The Play agent requires persistent, accurate game state across turns within a session and across multiple sessions over weeks or months of real-world time. The One-to-One time system means characters have availability dates, downtime activities have completion dates, and the campaign world advances even between sessions. State must survive session crashes, context window limits, and long gaps between play. It must also be human-readable so the player can review and understand their campaign between sessions without running the agent. How should game state be stored, managed, and persisted?

## Decision Drivers

* Game state must survive context window compaction — mechanical accuracy cannot degrade as sessions grow long
* State must persist across sessions — a crashed session should lose no more than a few turns
* State must be human-readable — player should be able to review character sheets, session logs, and company status in Obsidian without running the agent
* State must feed back into RAG — session logs and NPC notes become future retrieval context
* The One-to-One time system requires precise date tracking across real-world gaps between sessions
* Multiple campaigns must be fully isolated — state from one campaign must never affect another

## Considered Options

* Full context — entire session history in context window, no external persistence
* SQLite only — all state in database, agent reads/writes every turn
* Obsidian only — all state in markdown notes, agent reads/writes at checkpoints
* Hybrid — in-context GameState model + SQLite for mechanical persistence + Obsidian for narrative persistence

## Decision Outcome

Chosen option: "Hybrid — in-context GameState model + SQLite for mechanical persistence + Obsidian for narrative persistence", because each layer serves a distinct purpose that the others cannot. The in-context model provides zero-latency access to current state during a turn. SQLite provides durable mechanical checkpointing that survives crashes. Obsidian provides human-readable narrative records that grow into future RAG context.

### Consequences

* Good, because GameState Pydantic model is always injected fresh — mechanical accuracy never degrades with context compaction
* Good, because SQLite checkpoints mean a crashed session loses at most N turns (configurable, default 5)
* Good, because Obsidian notes are human-readable between sessions without running the agent
* Good, because Obsidian notes feed back into the RAG pipeline as campaign knowledge
* Good, because each campaign gets its own SQLite database — complete isolation
* Bad, because three persistence layers means three write operations at each checkpoint
* Bad, because state consistency across all three layers must be maintained — a partial write failure needs handling
* Neutral, because Obsidian writes are the slowest layer but checkpoints happen at natural pause points (rest events, explicit saves)

### Confirmation

The `GameState` Pydantic model is injected via Pydantic AI's `deps` parameter on every agent turn — never reconstructed from context window history. SQLite contains the canonical mechanical state and is the source of truth for session resume. Obsidian contains the narrative state and is the source of truth for mentor debrief and RAG context. No mechanical state (HP, XP, inventory) exists only in the context window.

Checkpoint writes follow this order: SQLite first (mechanical), Obsidian second (narrative). If Obsidian write fails, SQLite state is still safe. A monitoring check should verify both layers are consistent at session start.

## Pros and Cons of the Options

### Full context

* Good, because simplest possible implementation — no external storage
* Bad, because state is lost when context window fills or session ends
* Bad, because expensive — entire session history sent to LLM every turn
* Bad, because not human-readable between sessions without running the agent
* Bad, because context compaction degrades mechanical accuracy over long sessions

### SQLite only

* Good, because durable and crash-resistant
* Good, because fast reads and writes
* Bad, because not human-readable — player cannot review state in a friendly format
* Bad, because does not feed back into RAG pipeline
* Bad, because mechanical and narrative state are conflated in a single store

### Obsidian only

* Good, because human-readable
* Good, because feeds directly into RAG pipeline
* Bad, because markdown is not ideal for frequent mechanical state updates (HP changes every combat round)
* Bad, because file I/O on every turn is slow and risky for mid-combat state
* Bad, because no structured query capability for mechanical lookups

### Hybrid — in-context + SQLite + Obsidian

* Good, because each layer is optimized for its specific role
* Good, because mechanical and narrative concerns are cleanly separated
* Good, because Obsidian notes become richer RAG context over time
* Neutral, because three layers to maintain and keep consistent
* Bad, because most complex implementation of the four options

## More Information

Save checkpoint triggers are defined as: rest events (short rest, long rest, camp), explicit player save command, and every N turns as a safety net (default 5, configurable in campaign config). The OpenCode-style compaction strategy (ADR-003 companion decision) ensures the context window summary feeds into Obsidian session logs at session end. Campaign isolation (one SQLite DB per campaign slug) is defined in ADR-004. The Obsidian write strategy is detailed in ADR-007.
