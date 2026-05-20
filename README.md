# TTRPG Agent — Master Architecture Document

*Version 1.0 - Living Design Reference*

> This document is the authoritative design reference for the ttrpg-agent system.
> Update it as architectural decisions evolve. Commit it to the repository root.

---

## Table of Contents

1. [Vision & Goals](#1-vision--goals)
2. [Game System](#2-game-system)
3. [System Context — C4 Level 1](#3-system-context--c4-level-1)
4. [Container Diagram — C4 Level 2](#4-container-diagram--c4-level-2)
5. [Agent Definitions — C4 Level 3](#5-agent-definitions--c4-level-3)
6. [RAG Architecture](#6-rag-architecture)
7. [State Architecture](#7-state-architecture)
8. [Obsidian Integration](#8-obsidian-integration)
9. [Obsidian Templates](#9-obsidian-templates)
10. [Character & Company Management](#10-character--company-management)
11. [CLI Structure](#11-cli-structure)
12. [LLM & Prompt Strategy](#12-llm--prompt-strategy)
13. [Infrastructure Stack](#13-infrastructure-stack)
14. [Phase Roadmap](#14-phase-roadmap)
15. [Architectural Decision Records](#15-architectural-decision-records)
16. [Open Questions & Future Enhancements](#16-open-questions--future-enhancements)

---

## 1. Vision & Goals

A personal AI-powered TTRPG companion for one user, serving four distinct modes:

| Mode | Purpose | Priority |
|------|---------|----------|
| **Table Oracle** | Real-time at-table reference across entire PDF library | 1 -- MVP |
| **Session Recorder** | Expanded oracle with taking real-time raw user input and outputting summarized session log | 1 -- MVP |
| **Solo Play** | AI DM running OSE campaigns for a roster-based party | 2 |
| **DM Mentor** | Teaches DMing craft through Q&A, debrief, and in-session coaching | 3 |
| **DM Prep** | Campaign building and content generation tools |  — Phase 3 |

### Guiding Philosophy

**Learn by doing.** Solo play is the vehicle for both enjoyment and skill development simultaneously. Every architectural decision should serve getting to the table faster.

### Design Principles

- **Tactile feel preserved** — player always rolls physical dice, agent adjudicates
- **Agent always writes** — player never manually syncs digital records
- **RAW accuracy over creativity** — rules retrieved from source, never hallucinated
- **Campaign isolation** — multiple campaigns never bleed into each other
- **Local first** — minimize external dependencies, work offline when possible

---

## 2. Game System

| Decision | Choice | Rationale |
|----------|--------|-----------|
| System | OSE Advanced Fantasy | Tight mechanical rules, permissive SRD, excellent solo play fit |
| Rules | RAW only at launch | Clear source of truth, simpler RAG retrieval |
| Time System | One-to-One | One real day = one in-game day |
| Party Model | Roster-based company | Multiple active PCs, retainers tracked from hire date |
| Solo Framework | None — agent acts as oracle | Physical Mythic GME as backup |
| Lethality | Configurable per session | `deadly` / `heroic` / `narrative` dial |
| Dice | Player rolls physical dice always | Agent prompts explicitly, player enters result |

### Resource Library

| Resource | RAG Tier | Notes |
|----------|----------|-------|
| OSE Advanced Player's Tome | Tier 1 — Core | Primary ruleset |
| OSE Advanced Referee's Tome | Tier 1 — Core | Primary ruleset |
| OSE SRDs | Tier 1 — Core | Structured reference |
| On Downtime and Demesnes | Tier 2 — Core Supplement | Company management |
| Old School Armory | Tier 2 — Core Supplement | Equipment reference |
| Tome of Adventure Design | Tier 3 — Procedural Tool | Narrative generation |
| Knave 2e | Tier 3 — Context Generator | Narrative generation |
| Sandbox Generator | Tier 3 — Procedural Tool | World generation |
| Carcass Crawler Issues | Tier 4 — Periodicals | Tagged as optional/supplemental |
| Obsidian Vault | Campaign Knowledge | Per-campaign context, grows during play |
| OSE-compatible Adventures | Adventure Index | Per-campaign, swapped in/out |

---

## 3. System Context — C4 Level 1

```
╔══════════════════════════════════════════════════════════╗
║                    ttrpg-agent                           ║
║                                                          ║
║  Personal TTRPG companion serving one user across        ║
║  four modes: Solo Play, Mentor, Oracle, Prep             ║
║                                                          ║
║  Phase 1: CLI (Cyclopts + Rich)                          ║
║  Phase 2: CLI + FastAPI + Web Frontend                   ║
╚══════════════════════════════════════════════════════════╝
              │                        │
    ┌─────────┴──────────┐   ┌─────────┴───────────────────┐
    │    LLM Providers   │   │   Local Data Systems        │
    │                    │   │                             │
    │  Anthropic API     │   │  Qdrant   (vector store)    │
    │  Ollama (local)    │   │  SQLite   (game state)      │
    │                    │   │  Obsidian (narrative vault) │
    │  Swappable via     │   │  PDF Library (source docs)  │
    │  Pydantic AI       │   │                             │
    └────────────────────┘   └─────────────────────────────┘
```

### External System Responsibilities

| System | Role | Notes |
|--------|------|-------|
| Anthropic API | LLM for narrative/reasoning turns | Claude Sonnet 4.6, Haiku 4.5 |
| Ollama | LLM for offline/mechanical turns | Gemma4, GPT-4o-oss |
| Qdrant | Vector + keyword search | Local binary or Docker |
| SQLite | Mechanical game state persistence | One DB per campaign |
| Obsidian | Human-readable narrative record | Bidirectional R/W |
| PDF Library | Source documents | Ingested into Qdrant at setup |

---

## 4. Container Diagram — C4 Level 2

```
╔═════════════════════════════════════════════════════════════╗
║                        ttrpg-agent                          ║
║                                                             ║
║  ┌──────────────────────────────────────────────────────┐   ║
║  │                CLI (Cyclopts + Rich)                 │   ║
║  │   play │ oracle │ mentor │ prep │ ingest │ campaign  │   ║
║  └────┬──────────┬──────────┬──────────┬────────────────┘   ║
║       │          │          │          │                    ║
║  ┌────┴───┐ ┌────┴───┐ ┌───┴────┐ ┌───┴────┐                ║
║  │  Play  │ │ Oracle │ │ Mentor │ │  Prep  │                ║
║  │ Agent  │ │ Agent  │ │ Agent  │ │ Agent  │                ║
║  └────┬───┘ └────┬───┘ └───┬────┘ └───┬────┘                ║
║       └──────────┴──────────┴──────────┘                    ║
║                        │                                    ║
║  ┌─────────────────────┴────────────────────────────────┐   ║
║  │               Shared Infrastructure                  │   ║
║  │                                                      │   ║
║  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌────────┐   │   ║
║  │  │ Qdrant  │  │ SQLite  │  │Obsidian │  │ Ollama │   │   ║
║  │  │(vector +│  │ (game   │  │ (vault  │  │(embed +│   │   ║
║  │  │ keyword)│  │  state) │  │  R/W)   │  │ LLM)   │   │   ║
║  │  └─────────┘  └─────────┘  └─────────┘  └────────┘   │   ║
║  │                                                      │   ║
║  │  ┌────────────────────────────────────────────────┐  │   ║
║  │  │           Ingestion Pipeline                   │  │   ║
║  │  │   PDF/Vault → Chunk → Embed → Qdrant           │  │   ║
║  │  └────────────────────────────────────────────────┘  │   ║
║  └──────────────────────────────────────────────────────┘   ║
╚═════════════════════════════════════════════════════════════╝
```

### Shared Tools (imported by multiple agents)

| Tool | Used By | Purpose |
|------|---------|---------|
| `rag_retrieve` | Play, Mentor, Prep | Semantic + keyword retrieval |
| `tiered_rag_retrieve` | Oracle, Session Recorder | Priority-ordered retrieval |
| `obsidian_reader` | Play, Mentor, Prep, Session Recorder | Read vault notes |
| `obsidian_writer` | Play, Prep, Session Recorder | Write/update vault notes |
| `state_save` | Play | SQLite checkpoint writes |
| `state_load` | Play | SQLite state reads |
| `roll_prompt` | Play | Prompt player for dice results |
| `compaction` | Play | Context window management |
| `session_note_accumulator` | Session Recorder | Track events, NPCs, locations during session |

---

## 5. Agent Definitions — C4 Level 3

### 5.1 Play Agent

| Attribute | Detail |
|-----------|--------|
| **Persona** | Experienced OSE referee — atmospheric, dangerous, old school |
| **State** | Fully stateful — GameState Pydantic model injected as deps |
| **LLM (narrative)** | Claude Sonnet 4.6 — temperature 0.8 |
| **LLM (mechanical)** | Claude Haiku 4.5 — temperature 0.2 |
| **Tools** | RAG retrieval, Obsidian R/W, state save/load, roll prompting, compaction |
| **Input** | Player actions in natural language, roll results as prompted numbers |
| **Output** | Narrative prose + structured game state updates |
| **Phase 2 transport** | SSE streaming |

#### Session Loop

```
Session Start
  → Load campaign config (YAML)
  → Load character notes from Obsidian
  → Load game state from SQLite
  → Inject into GameState Pydantic model
  ↓
Turn Loop
  → Classify turn: mechanical | narrative | hybrid
  → Route to Haiku (mechanical) or Sonnet (narrative/hybrid)
  → Player input received
  → RAG retrieval for relevant rules/context
  → Agent narrates + adjudicates
  → Roll prompt if needed → player enters result
  → Agent resolves outcome
  → GameState updated in memory
  → Every N turns → checkpoint save triggered
  ↓
Checkpoint
  → SQLite write (mechanical state)
  → Obsidian write (narrative state)
  ↓
Session End
  → Full session log written to Obsidian
  → XP summary generated per character
  → Downtime activities updated
  → Company ledger updated
  → Context compacted for next session
```

#### Context Management (OpenCode-style compaction)

```
Recent turns (last N)     → Full fidelity in context window
Older turns               → Compacted into rolling summary
GameState Pydantic model  → Always injected fresh, never compacted
Compacted summary         → Becomes session log input for Obsidian
```

#### Save Checkpoint Triggers

| Trigger | Frequency |
|---------|-----------|
| Rest events (short/long rest, camp) | Per occurrence |
| Explicit player save command | Per occurrence |
| Automatic safety net | Every 5 turns (configurable) |

#### Turn Classifier

```
mechanical → Haiku
  Combat math, resource tracking, roll adjudication,
  inventory changes, XP calculation

narrative → Sonnet
  Scene description, NPC dialogue, exploration,
  world building, atmosphere

hybrid → Sonnet
  Combat with significant narrative weight,
  boss fights, character death, dramatic reversals
```

#### Mentor Mode (when ON)

- Coach notes delivered below `---` divider in response
- Format: `📖 DM NOTE: [brief craft observation]`
- Sparse and meaningful — only on genuinely teachable moments
- Toggleable at session start or mid-session via command
- Verbosity configurable: `sparse` / `moderate` / `verbose`

#### Roll Prompting Format

```
► Roll [die type] + [modifier]: [reason]
```

Agent waits for numerical player response before continuing.

---

### 5.2 Session Recorder Agent

| Attribute | Detail |
|-----------|--------|
| **Persona** | Attentive scribe — captures raw observations, retrieves references, synthesizes into structured session memory |
| **State** | Campaign-aware — GameState Pydantic model injected, session note accumulator maintained in memory |
| **LLM (lookups)** | Claude Haiku 4.5 — temperature 0.1 | Fast rule references like Oracle |
| **LLM (synthesis)** | Claude Sonnet 4.6 — temperature 0.5 | Rich session log creation at end |
| **Tools** | Tiered RAG retrieval, Obsidian R/W, light state tracking, session note accumulation |
| **Input** | Raw user narration + notes (what happened, NPCs met, locations found, decisions made) |
| **Output** | Real-time reference answers + accumulated session notes → structured Session Log at end |
| **Phase 2 transport** | SSE streaming |

#### Use Case

Lightweight alternative to Play Agent for at-table use where:

- **Human DM provides narration** (not the agent)
- **Agent provides rule lookups** (Oracle-style, with campaign context)
- **Agent captures discoveries** (NPCs, locations, events, decisions)
- **Agent synthesizes into session log** (at end of session)

#### Session Loop

```
Session Start
  → Load campaign config (YAML)
  → Load active character notes from Obsidian
  → Initialize empty session note accumulator
  → Set in-game start date
  ↓
Turn Loop
  User input: "What's the save DC for poison?" → Haiku retrieves reference
  User input: "We met a grizzled dwarf named Thorin" → Accumulate NPC note
  User input: "Found secret door in tower" → Accumulate location note
  Agent narrates: "[TIER] OSE Ref Tome — p.XX, 'Poisons & Antidotes'"
  Agent ACKs: "Thorin (dwarf) — noted. Attitude: ?"
  ↓
Every N turns (default 5)
  Light checkpoint: session notes only (not full GameState save)
  ↓
Session End
  → Synthesize accumulated notes + session events
  → Generate structured Session Log (via Sonnet)
  → Write to Obsidian
  → XP summary generated per character
  → Company ledger updated (if applicable)
```

#### Session Note Accumulator Format

Kept in memory during session:

```yaml
session_events:
  - turn: 3
    type: rulequestion | npcdiscovery | locationdiscovery | event | decision
    content: user text
    agent_response: reference or ack

npcs_encountered:
  - name: Thorin
    description: "grizzled dwarf"
    attitude: unknown
    notes: ""

locations_visited:
  - name: Tower
    description: "secret door found"
    notes: ""

combat_events: []
treasure: []
decisions: []
```

#### Differences from Other Agents

| Aspect | Oracle | Session Recorder | Play Agent |
|--------|--------|------------------|------------|
| **Persona** | Reference librarian | Scribe + lookup hybrid | Narrator + adjudicator |
| **Statefulness** | Stateless | Campaign-aware | Fully stateful |
| **Who narrates?** | Agent doesn't narrate | User narrates | Agent narrates |
| **Input** | Rule questions | Raw notes + questions | Player actions |
| **Output** | References only | References + session log | Narrative + state |
| **Session tracking** | None | Accumulates in memory | Full GameState |
| **Best for** | Quick lookups | At-table human DM | Solo play/Play-at-table hybrid |

#### CLI Usage Example

```bash
ttrpg record --campaign "black-wyrm"
> What's the AC of plate armor?
[TIER 1] OSE Advanced Ref Tome — p.XX, "Armor"
> Saw a cloaked merchant in town square
Noted: Cloaked merchant (unknown attitude)
> ... [continue session] ...
> :save-npc merchant "Kess the Silent"
Created NPC note: /campaigns/black-wyrm/npcs/kess-the-silent.md
> :end-session
[Synthesizing session log...]
Session 5 — The Merchant's Offer written to Obsidian
XP Summary: [calculated from treasure/events]
```

#### Checkpoint Triggers

| Trigger | Action |
|---------|--------|
| Every 5 turns (configurable) | Accumulate notes only |
| Session end command (`:end-session`) | Synthesize + write full Session Log |
| Explicit save (`:save-npc`, `:save-location`) | Create individual Obsidian notes immediately |

#### Output: Final Session Log

Uses standard **Session Log template** (from section 9) with:

- Opening situation + key events from note accumulator
- NPCs/locations synthesized from discoveries
- Decisions logged as structured notes
- XP summary calculated from treasure/combat notes
- Mentor mode (optional) adds coaching asides

---

### 5.3 Oracle Agent

| Attribute | Detail |
|-----------|--------|
| **Persona** | Expert librarian — precise, terse, complete |
| **State** | Fully stateless — no session context required |
| **LLM** | Claude Haiku 4.5 — temperature 0.1 |
| **Tools** | Tiered hybrid RAG retrieval only |
| **Input** | Natural language query |
| **Output** | Prioritized list of source references with page/section |
| **Phase 2 transport** | REST |
| **Latency target** | Under 3 seconds |

#### Source Priority Tiers

```
Tier 1 — CORE (always first)
  OSE Advanced Player's Tome
  OSE Advanced Referee's Tome
  OSE SRDs

Tier 2 — CORE SUPPLEMENTS
  On Downtime and Demesnes
  Old School Armory

Tier 3 — PROCEDURAL TOOLS
  Tome of Adventure Design
  Sandbox Generator

Tier 4 — PERIODICALS
  Carcass Crawler (tagged by issue number)
```

#### Output Format

```
[TIER] Source Title — p.XX, "Section Name"
One sentence describing relevance to query.

[TIER] Source Title — p.XX, "Section Name"
One sentence describing relevance to query.
```

- All matching sources returned — never truncated
- Core results always before supplements
- Page number and section name always included
- One sentence description maximum per result
- Optimized for scanning at a live table in seconds

---

### 5.4 Mentor Agent

| Attribute | Detail |
|-----------|--------|
| **Persona** | Experienced DM coach — encouraging, craft-focused, OSE-knowledgeable |
| **State** | Reads session history from Obsidian — stateless between calls |
| **LLM** | Claude Sonnet 4.6 — temperature 0.5 |
| **Tools** | Obsidian reader, RAG retrieval |
| **Input** | Session number, specific question, or open debrief request |
| **Output** | Structured craft feedback referencing actual session events |
| **Phase 2 transport** | SSE streaming |

#### Three Sub-Modes

| Sub-Mode | Trigger | Input | Output |
|----------|---------|-------|--------|
| Reactive Q&A | Direct question | Rules/craft question | Direct answer with RAG source |
| Post-Session Debrief | `ttrpg mentor --session N` | Session log from Obsidian | Structured debrief report |
| In-Session Coach Notes | Delivered by Play Agent | Significant ruling/decision | Aside below `---` divider |

#### Post-Session Debrief Structure

```
1. What went well (specific session moments)
2. Interesting decisions made (neutral observation)
3. One or two craft focus points for next session
4. A reflection question for before next session
```

Maximum two actionable points per debrief — never overwhelming.

---

### 5.5 Prep Agent (Phase 3)

| Attribute | Detail |
|-----------|--------|
| **Persona** | Creative collaborator — generative, OSE-aesthetic aware |
| **State** | Reads campaign context from Obsidian |
| **LLM** | Claude Sonnet 4.6 — temperature 0.9 |
| **Tools** | RAG retrieval, Obsidian R/W |
| **Input** | Prep requests — encounters, NPCs, locations, factions, hooks |
| **Output** | Structured content written to Obsidian in correct templates |
| **Phase 2 transport** | REST |

---

## 6. RAG Architecture

### Two-Tier Index Design

```
┌──────────────────────────────────────────────────┐
│             Global Rules Index                   │
│  Always loaded — shared across all campaigns     │
│  and all agents                                  │
│                                                  │
│  OSE Tomes, SRDs, Supplements,                   │
│  Procedural Tools, Carcass Crawler               │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│         Adventure Index (per campaign)           │
│  Swapped in when campaign is active              │
│  Completely isolated per campaign slug           │
│                                                  │
│  OSE-compatible adventure modules                │
│  Prevents spoilers and context bleed             │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│       Campaign Knowledge (per campaign)          │
│  Obsidian vault campaign folder                  │
│  Grows organically during play                   │
│                                                  │
│  Session logs, NPC notes, locations,             │
│  faction notes — feeds back into retrieval       │
└──────────────────────────────────────────────────┘
```

### Hybrid Search (Vector + BM25)

```
Query
  │
  ├→ Vector Search (semantic similarity)
  │   Good for: concept queries, procedural questions,
  │   "how does X work" style queries
  │
  └→ BM25 Keyword Search
      Good for: exact names, spell names, monster names,
      table titles, section headers

Results merged and re-ranked → Tiered by source priority
```

Qdrant supports both natively. BM25 significantly improves Oracle
performance for exact name lookups at a live table.

### Chunk Metadata Schema

Every chunk stored in Qdrant carries:

```yaml
source_title: "Tome of Adventure Design"
author: "Matt Finch"
chapter: "Part 2: Dungeons"
section: "Dungeon Room Contents"
page_number: 82
content_type: random_table | stat_block | rule | procedure | spell
tags: ["dungeon", "stocking", "random", "rooms"]
tier: 1 | 2 | 3 | 4
supplement_tag: optional | core
campaign_id: null | "campaign-slug"  # null = global index
chunk_hash: "abc123..."             # for incremental ingestion
```

### Chunking Strategy

- **Document-structure-aware** — OSE formatting used as chunking signals
  - Bold headers, stat blocks, spell entries, procedure tables
- **Hierarchical** — single rule chunks AND parent section chunks stored
- **Atomic procedures** — procedure sections never split across chunks
- **Incremental** — file hash tracked, only changed files reprocessed

### Ingestion Pipeline

```
PDF/Markdown Source
  → Text extraction (PyMuPDF — preserves page numbers)
  → Structure detection (headers, stat blocks, tables)
  → Content type classification
  → Hierarchical chunking
  → Metadata enrichment (page, section, tier, type)
  → File hash recorded
  → Embedding via nomic-embed-text (Ollama)
  → Upsert to Qdrant with full metadata
```

### Embedding Model

| Attribute | Choice |
|-----------|--------|
| Model | `nomic-embed-text` |
| Runtime | Ollama (local) |
| Cost | Free |
| Offline | Yes — fully local |
| Consistency | Same model for ingestion and query |
| Query latency | ~100-200ms (acceptable) |

---

## 7. State Architecture

### Three-Layer Model

```
┌──────────────────────────────────────────────────┐
│              In-Context State                    │
│  GameState Pydantic model                        │
│  Injected fresh every turn as agent deps         │
│  Never compacted away                            │
│                                                  │
│  Characters, HP, inventory, spells,              │
│  initiative order, current scene,                │
│  in-game date, company treasury                  │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│            SQLite (per campaign)                 │
│  Mechanical game state                           │
│  Written at every checkpoint                     │
│  Source of truth for session resume              │
│  One .db file per campaign slug                  │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│              Obsidian Vault                      │
│  Narrative game state                            │
│  Human and machine readable                      │
│  Written at checkpoints + on demand              │
│  Also feeds back into RAG as campaign knowledge  │
└──────────────────────────────────────────────────┘
```

### Campaign Isolation

Every campaign is fully self-contained:

```
/campaigns/[campaign-slug]/     → Obsidian notes
/indexes/[campaign-slug]/       → Adventure RAG index
/db/[campaign-slug].db          → SQLite state
campaign.yaml                   → Source of truth config
```

Deleting a campaign = deleting a folder and a database file.

### Campaign ID

Auto-generated human-readable slug derived from campaign name at creation.
Example: `the-black-wyrm-company`, `iron-covenant-of-ashenvale`
Overridable at creation. Used as folder name, DB name, and config filename.

---

## 8. Obsidian Integration

### Bidirectional Sync Model

```
Agent READS:
  → Campaign config (session bootstrap)
  → Character sheet notes (character import)
  → Session logs (mentor debrief input)
  → Campaign knowledge (RAG context)

Agent WRITES:
  → Session logs (every session end)
  → Character notes (checkpoints + leveling)
  → NPC notes (new encounters)
  → Location notes (new discoveries)
  → Company ledger (treasury, roster, downtime)
  → Spell book notes (new spells, damage events)
  → Faction notes (new relationships)
  → Home base note (service updates, NPC changes)
```

### Write Triggers

| Trigger | What Gets Written |
|---------|------------------|
| Rest event | Full checkpoint — all active notes updated |
| Explicit save command | Full checkpoint |
| Every N turns (default 5) | GameState critical fields only |
| Session end | Session log, XP summary, company ledger |
| Level up detected | Character note updated with new stats |
| New NPC encountered | New NPC note created from template |
| New location discovered | New location note created from template |
| On demand ("save this NPC") | Specific note written immediately |

### Vault Folder Structure (per campaign)

```
/[campaign-slug]/
  campaign.yaml
  company_ledger.md
  home_base.md
  /characters/
    [character-name].md
    [character-name]-spellbook.md  # MU/Illusionist only
  /sessions/
    session-001-[title].md
    session-002-[title].md
  /locations/
    [location-name].md
  /npcs/
    [npc-name].md
  /factions/
    [faction-name].md
```

---

## 9. Obsidian Templates

All templates use:

- **YAML frontmatter** — machine-readable fields for agent parsing
- **Markdown sections** — human-readable narrative content
- **HTML comments** — agent instructions for conditional sections
- **Wikilinks** — cross-reference between notes

### Template Index

| Template | Written By | Frequency |
|----------|-----------|-----------|
| Character Sheet | Player (import) + Agent (updates) | Per character |
| Spell Book | Agent | Per MU/Illusionist |
| Campaign Config | Agent (creation) + Player (edits) | Per campaign |
| Company Ledger | Agent | Updated every checkpoint |
| Session Log | Agent | Every session |
| NPC Note | Agent | Per new NPC |
| Location Note | Agent | Per new location |
| Faction Note | Agent | Per new faction |
| Home Base Note | Agent | Per campaign, updated during play |

---

### Template: Character Sheet

Mirrors the OSE Underground sheet by James V. West. One note per character
from the moment they are hired — not just when promoted to PC.

```markdown
---
character_name:
player:
status: active | inactive | dead | retired
class:
title:
alignment: Lawful | Neutral | Chaotic
level:
xp:
xp_next_level:
hd:
age:
pronouns:
availability_date:
role: pc | retainer | hireling
---

# [Character Name]

## Description
- **Portrait/Symbol:**
- **Physical Description:**

## Ability Scores
| STR | INT | WIS | DEX | CON | CHA |
|-----|-----|-----|-----|-----|-----|
|     |     |     |     |     |     |

### Modifiers
| STR Mod | INT Mod | WIS Mod | DEX Mod | CON Mod | CHA Mod |
|---------|---------|---------|---------|---------|---------|
|         |         |         |         |         |         |

## Hit Points
- **HD:**
- **Max HP:**
- **Current HP:**

## Armor Class
- **AC:** (descending)

## Movement
- **Move:**

## Saving Throws
| Death & Poison | Wands | Paralysis & Petrify | Breath Attacks | Spells, Rods, Staves |
|----------------|-------|---------------------|----------------|----------------------|
|                |       |                     |                |                      |

## To-Hit Matrix (THAC0)
| Target AC   | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
|-------------|---|---|---|---|---|---|---|---|---|---|
| Roll Needed |   |   |   |   |   |   |   |   |   |   |

## Skills & Abilities

## Weapons, Armor & Magic Items
| Item | Damage | Properties |
|------|--------|------------|
|      |        |            |

## Ranged Ammo
- **Primary Type:**
- **Total:**
- **Remaining:**

## Wealth
| GP | SP | CP | EP | PP |
|----|----|----|----|----|
|    |    |    |    |    |

### Personal Ledger
| In-Game Date | Amount | Currency | Type | Description |
|--------------|--------|----------|------|-------------|
|              |        |          |      |             |

*Types: INCOME | EXPENSE | TITHE | LOAN_GIVEN | LOAN_RECEIVED*

## Equipment
*(Packs, tools, torches, rations, misc gear)*

<!-- SPELLCASTER SECTION -->
<!-- Agent populates for Cleric, Druid, Magic-User, Illusionist only -->
## Spells

### Spell Slots
| Level     | 1st | 2nd | 3rd | 4th | 5th | 6th |
|-----------|-----|-----|-----|-----|-----|-----|
| Total     |     |     |     |     |     |     |
| Used      |     |     |     |     |     |     |
| Remaining |     |     |     |     |     |     |

<!-- Cleric / Druid -->
### Memorized Spells
*(Tick reversed version if applicable)*
- **1st Level:**
- **2nd Level:**
- **3rd Level:**
- **4th Level:**
- **5th Level:**

<!-- Magic-User / Illusionist -->
### Spell Book
- **Link:** [[]]
- **Location:** On person
- **Memorized Today:**
  - 1st Level:
  - 2nd Level:
  - 3rd Level:
  - 4th Level:
  - 5th Level:
  - 6th Level:

### Spell Notes
*(Scrolls, reversed versions memorized, situational notes)*
<!-- END SPELLCASTER SECTION -->

<!-- RETAINER SECTION -->
<!-- Agent populates if role: retainer or hireling -->
## Retainer Info
- **Loyalty:**
- **Morale:**
- **Wage:**
- **Hired:**
- **Contract Notes:**
<!-- END RETAINER SECTION -->

## Notes & Backstory

## Session History
- **Sessions participated in:**
- **Notable moments:**
- **Advancement notes:**
```

---

### Template: Spell Book

A narrative object — named, described, with its own history.
One note per Magic-User or Illusionist character.

```markdown
---
owner:
class: Magic-User | Illusionist
status: intact | damaged | lost | destroyed
location: on person | stored at [location]
created:
last_updated:
---

# [Spell Book Name]
*(e.g. "The Grimoire of Ashen Pages")*

## Description
- **Physical Appearance:**
- **Notable Features:**
- **Value:**

## Contents

### 1st Level
| Spell | Source | Condition |
|-------|--------|-----------|
|       |        |           |

### 2nd Level
| Spell | Source | Condition |
|-------|--------|-----------|
|       |        |           |

### 3rd Level
| Spell | Source | Condition |
|-------|--------|-----------|
|       |        |           |

### 4th Level
| Spell | Source | Condition |
|-------|--------|-----------|
|       |        |           |

### 5th Level
| Spell | Source | Condition |
|-------|--------|-----------|
|       |        |           |

### 6th Level
| Spell | Source | Condition |
|-------|--------|-----------|
|       |        |           |

## History
*(How spells were acquired, notable events)*

## Notes
*(Copying costs, research in progress, missing pages)*
```

*Source column: starting spells / copied from scroll / found in dungeon / purchased*
*Condition column: intact / water damaged / partially legible / destroyed*

---

### Template: Campaign Config

YAML source of truth for everything. Agent reads at session bootstrap.

```yaml
# Campaign Configuration
# ======================
campaign_id:          # auto-generated slug
campaign_name:
created_date:
last_played:
status: active | paused | completed | archived

# Narrative Setup
# ---------------
setting:
premise:
tone:                 # e.g. gritty, heroic, horror, sandbox
home_base:
  name:
  location:
  description:

# System Configuration
# --------------------
game_system: OSE-Advanced
active_supplements:
  - # e.g. "Carcass Crawler Issue 1"
  - # e.g. "On Downtime and Demesnes"
  - # e.g. "Old School Armory"
house_rules:
  - # list any deviations from RAW
lethality: deadly | heroic | narrative

# RAG Configuration
# -----------------
rules_index: global
adventure_index_path:
campaign_knowledge_path:

# One-to-One Time Tracking
# ------------------------
campaign_start_date:  # real world date campaign began
current_ingame_date:
  year:
  month:
  day:
current_realworld_date:
time_scale: one_to_one

# Company
# -------
company_name:
company_ledger:       # path to Company Ledger note
home_base_note:       # path to Home Base note
shared_treasury:
  gp: 0
  sp: 0
  cp: 0
  ep: 0
  pp: 0
company_reputation:
  - faction:
    reputation:
    notes:

# Active Roster
# -------------
active_characters:
  - name:
    note:             # path to character note
    status: active | inactive | downtime
    availability_date:
    role: pc | retainer | hireling
    current_location:

# Adventure
# ---------
current_adventure:
adventure_location:
last_session_note:    # path to most recent session log

# Session Defaults
# ----------------
mentor_mode: on | off
mentor_verbosity: sparse | moderate | verbose
lethality: deadly | heroic | narrative
auto_save_interval: 5

# Obsidian Vault Paths
# --------------------
vault_root:
campaign_folder:
characters_folder:
sessions_folder:
locations_folder:
npcs_folder:
spell_books_folder:
factions_folder:
company_ledger_path:
```

---

### Template: Company Ledger

Master dashboard. Updated every checkpoint. The living record of the company.

```markdown
---
campaign_id:
company_name:
founded:              # in-game date
home_base:
status: active | disbanded | legendary
last_updated:
---

# [Company Name]
*[Motto or tagline]*

## Home Base
- **Settlement:**
- **Headquarters:**
- **Description:**
- **Monthly Costs:**

## Campaign Calendar
| Real World Date | In-Game Date | Event |
|----------------|--------------|-------|
|                |              |       |

## Shared Treasury
| GP | SP | CP | EP | PP |
|----|----|----|----|----|
|    |    |    |    |    |

### Treasury Log
| In-Game Date | Real Date | Amount | Currency | Type | Character | Description |
|--------------|-----------|--------|----------|------|-----------|-------------|
|              |           |        |          |      |           |             |

*Types: INCOME | EXPENSE | SHARE_DISTRIBUTION | TITHE | LOAN*

## Individual Shares Log
| In-Game Date | Character | Raw Share | Tithe/Tax | Net Share | XP Awarded | Expedition |
|--------------|-----------|-----------|-----------|-----------|------------|------------|
|              |           |           |           |           |            |            |

## Company Roster

### Active PCs
| Name | Class | Level | Status | Available | Location |
|------|-------|-------|--------|-----------|----------|
|      |       |       |        |           |          |

### Retainers & Hirelings
| Name | Role | Loyalty | Morale | Wage | Status |
|------|------|---------|--------|------|--------|
|      |      |         |        |      |        |

### Fallen
| Name | Class | Level | Fate | Session |
|------|-------|-------|------|---------|
|      |       |       |      |         |

## Company Assets
### Property & Vehicles
| Item | Location | Value | Notes |
|------|----------|-------|-------|
|      |          |       |       |

### Stored Equipment
| Item | Quantity | Location | Notes |
|------|----------|----------|-------|
|      |          |          |       |

## Faction Reputations
| Faction | Reputation | Notes |
|---------|------------|-------|
|         |            |       |

## Active Downtime Activities
| Character | Activity | Started | Completes | Notes |
|-----------|----------|---------|-----------|-------|
|           |          |         |           |       |

## Ongoing Quests & Hooks
| Quest | Source | Status | Notes |
|-------|--------|--------|-------|
|       |        |        |       |

## Company History
*(Major milestones, achievements, turning points)*

## Notes
```

---

### Template: Session Log

Written every session by the agent at session end.

```markdown
---
session_number:
campaign_id:
real_date:
ingame_date_start:
ingame_date_end:
duration_hours:
characters_present: []
mentor_mode: on | off
---

# Session [Number] — [Evocative Title]
*[One sentence summary]*

## The Story So Far
*(Compacted summary of all previous sessions)*

## This Session

### Opening Situation
*(Where the party was and what was happening at session start)*

### Key Events
| # | Event | Outcome | Notes |
|---|-------|---------|-------|
|   |       |         |       |

### Combat Encounters
| Enemy | Result | Notable Moments | XP Awarded |
|-------|--------|-----------------|------------|
|       |        |                 |            |

### Exploration
*(Rooms cleared, areas explored, traps found, secrets discovered)*

### Roleplaying Moments
*(Significant NPC interactions, player decisions, character moments)*

## Loot & Treasure
| Item | Value | Claimed By | XP Value |
|------|-------|------------|----------|
|      |       |            |          |

## XP Summary
| Character | Combat XP | Treasure XP | Bonus XP | Total | New Total | Leveled? |
|-----------|-----------|-------------|----------|-------|-----------|----------|
|           |           |             |          |       |           |          |

## NPCs Encountered
| Name | First Impression | Outcome | Note Link |
|------|-----------------|---------|-----------|
|      |                 |         |           |

## Locations Visited
| Location | Status | Note Link |
|----------|--------|-----------|
|          |        |           |

## Cliffhanger / Session End
*(Where the party is, what's immediately ahead)*

## Downtime Triggered
*(Any downtime activities started this session)*

---

## 📖 DM Mentor Notes
*(Agent craft observations — only present when mentor mode ON)*

## Loose Threads
*(Unresolved questions, planted hooks, things to follow up)*
```

---

### Template: NPC Note

```markdown
---
npc_id:
campaign_id:
name:
alias: []
status: alive | dead | missing | unknown
first_encountered:    # session number
last_seen:            # session number and location
location:
faction:
attitude: friendly | neutral | unfriendly | hostile
last_updated:
---

# [NPC Name]
*[One line — role, appearance, defining trait]*

## Description
- **Appearance:**
- **Personality:**
- **Mannerisms:**
- **Voice/Speech Patterns:**

## Stats (if combatant)
- **HD:** | **HP:** | **AC:** | **THAC0:**
- **Attacks:** | **Morale:** | **Special:**

## Relationships
| Character/Faction | Relationship | Notes |
|-------------------|--------------|-------|
|                   |              |       |

## Known Information
*(What the company knows about this NPC)*

<!-- AGENT ONLY — NOT FOR PLAYER READING -->
## Hidden Information
*(What this NPC knows that the company doesn't)*
<!-- END AGENT ONLY -->

## Interaction Log
| Session | Summary | Attitude Change |
|---------|---------|-----------------|
|         |         |                 |

## Hooks & Motivations
- **Wants:**
- **Fears:**
- **Secret:**

## Notes
```

---

### Template: Location Note

```markdown
---
location_id:
campaign_id:
name:
type: settlement | dungeon | wilderness | building | region
status: unknown | explored | cleared | active | ruined
first_visited:        # session number
last_visited:         # session number
parent_location:      # link to containing region
last_updated:
---

# [Location Name]
*[One line evocative description]*

## Description
- **Appearance:** | **Atmosphere:** | **Size:**
- **Notable Features:**

## History
*(What is known about this place)*

## Points of Interest
| Area | Status | Description | Notes |
|------|--------|-------------|-------|
|      |        |             |       |

## Inhabitants
| Name/Group | Type | Status | Note Link |
|------------|------|--------|-----------|
|            |      |        |           |

## Connections
| Location | Direction/Route | Travel Time | Notes |
|----------|-----------------|-------------|-------|
|          |                 |             |       |

## Resources & Services
*(Available in settlements)*

<!-- AGENT ONLY -->
## Hidden Secrets
*(Undiscovered information)*
<!-- END AGENT ONLY -->

## Visit Log
| Session | Events | Changes |
|---------|--------|---------|
|         |        |         |

## Notes
```

---

### Template: Faction Note

```markdown
---
faction_id:
campaign_id:
name:
type: guild | religion | government | monster | merchant | other
status: active | defunct | hostile | allied
company_reputation: friendly | neutral | unfriendly | hostile
first_encountered:    # session number
last_updated:
---

# [Faction Name]
*[One line — what they are and what they want]*

## Overview
- **Goals:** | **Methods:** | **Resources:** | **Territory:**

## Leadership
| Name | Role | Note Link |
|------|------|-----------|
|      |      |           |

## Known Members
| Name | Role | Note Link |
|------|------|-----------|
|      |      |           |

## Relationship with Company
- **Current Standing:** | **History:** | **Obligations:** | **Opportunities:**

## Reputation Log
| Session | Event | Reputation Change |
|---------|-------|-------------------|
|         |       |                   |

<!-- AGENT ONLY -->
## Hidden Agenda
*(What the faction really wants)*
<!-- END AGENT ONLY -->

## Notes
```

---

### Template: Home Base Note

```markdown
---
location_id:
campaign_id:
name:
settlement_type: village | town | city | outpost
population:
region:
established:          # in-game date company arrived
last_updated:
---

# [Home Base Name]
*[One line evocative description]*

## Description
- **Appearance:** | **Atmosphere:** | **Notable Landmarks:**

## Company Headquarters
- **Name:** | **Type:** | **Monthly Cost:**
- **Description:** | **Storage:** | **Capacity:**

## Key Services
| Service | Provider | Cost | Notes |
|---------|----------|------|-------|
| Inn/Lodging | | | |
| Blacksmith | | | |
| Temple/Healer | | | |
| Market | | | |
| Tavern | | | |
| Sage/Library | | | |
| Thieves Guild | | | |
| Magic Shop | | | |

## Key NPCs
| Name | Role | Attitude | Note Link |
|------|------|----------|-----------|
|      |      |          |           |

## Local Factions
| Faction | Influence | Note Link |
|---------|-----------|-----------|
|         |           |           |

## Rumors & Hooks
| Rumor | Source | Verified | Session |
|-------|--------|----------|---------|
|       |        |          |         |

## Local Events
| In-Game Date | Event | Impact on Company |
|--------------|-------|-------------------|
|              |       |                   |

## Notes
```

---

## 10. Character & Company Management

### Character Lifecycle

```
Hired as hireling/retainer
  → Individual Obsidian note created immediately
  → Added to Company Ledger roster
  ↓
Gains XP threshold → eligible for promotion to PC
  → Note updated, role changed
  → Full character sheet populated
  ↓
Active play
  → Agent updates note at every checkpoint
  → Player updates physical sheet after session
  → Physical sheet: tactile source during play
  → Obsidian note: digital source of truth
  ↓
Level Up Detected
  → Agent retrieves leveling rules from RAG
  → Agent prompts player for HP roll and choices
  → Agent writes final result to Obsidian note
  → Player updates physical sheet
  ↓
Death
  → Narrative death scene written to session log
  → Character note archived (status: dead)
  → Moved to Fallen roster in Company Ledger
  → Next retainer promoted or new hireling recruited
```

### Wealth Model

```
Company Treasury (shared pool)
  Expenses: lodging, supplies, hirelings, bribes
  Full treasury log — every transaction recorded
  Types: INCOME | EXPENSE | SHARE_DISTRIBUTION | TITHE | LOAN

Individual Character Wealth (per character)
  Personal funds, personal ledger
  XP-eligible gold tracked separately per character
  Tithe/tax column reduces XP-eligible amount per RAW
  Higher level characters earn larger shares naturally

Individual Shares Log (in Company Ledger)
  Per-expedition breakdown
  Per-character take with tithe/tax deducted
  XP awarded per character per expedition
```

### One-to-One Time System

```
Real World Date ←→ In-Game Date (1:1 mapping)
  Tracked in campaign config (authoritative)
  Campaign calendar note in Obsidian (human readable)

Character Availability
  Each character has availability_date in config
  Downtime activities have start + completion dates
  Agent flags unavailable characters at session start
  Soft enforcement — agent flags, never hard blocks

Downtime Activities (On Downtime and Demesnes)
  Agent tracks active activities in Company Ledger
  Agent resolves completed activities at session start
  Agent proactively suggests activities at session end
  Based on character stats, class, and available days
```

### Spellcaster Management

Four spell list types supported:

| Class | Spell Book | Reversed Spells | Per-Day Table |
|-------|-----------|-----------------|---------------|
| Cleric | No | Yes | ✅ |
| Druid | No | Yes | ✅ |
| Magic-User | Yes (own note) | No | ✅ |
| Illusionist | Yes (own note) | No | ✅ |

Spell books are narrative objects with their own Obsidian note.
They can be lost, stolen, damaged, or destroyed as campaign events.

---

## 11. CLI Structure

```
ttrpg [command] [options]
│
├── play
│     --campaign [slug]        # load specific campaign
│     --mentor-mode [on/off]   # override config default
│     --lethality [mode]       # override config default
│
├── oracle
│     [query]                  # natural language query
│     --campaign [slug]        # optional campaign context
│
├── record
│     --campaign [slug]        # load specific campaign
│     --mentor-mode [on/off]   # override config default
│
├── mentor
│     --campaign [slug]
│     --session [number]       # specific session debrief
│     --mode [qa/debrief]      # sub-mode override
│
├── prep                       # Phase 3
│     --campaign [slug]
│
├── ingest
│     all                      # first time full setup
│     rules                    # global rules index
│       --file [path]          # single file addition
│       --rebuild              # force full rebuild
│     adventure                # campaign adventure index
│       --campaign [slug]
│     vault                    # obsidian vault sync
│       --campaign [slug]
│
└── campaign
      new                      # create new campaign
      list                     # show all campaigns
      load [slug]              # switch active campaign
      archive [slug]           # archive completed campaign
```

### tmux Recommended Layouts

**Solo Play Mode:**

```
┌─────────────────────┬─────────────────────┐
│                     │                     │
│  ttrpg play         │  ttrpg oracle       │
│  --campaign [slug]  │  [query]            │
│                     │                     │
│  (AI narration)     │  (at-table lookup)  │
│                     │                     │
└─────────────────────┴─────────────────────┘
```

**Human DM + Session Recorder Mode:**

```
┌─────────────────────┬─────────────────────┐
│                     │                     │
│  ttrpg record       │  ttrpg oracle       │
│  --campaign [slug]  │  [query]            │
│                     │                     │
│  (logging session)  │  (at-table lookup)  │
│                     │                     │
└─────────────────────┴─────────────────────┘
```

---

## 12. LLM & Prompt Strategy

### Model Assignment

| Agent | Model | Temperature | Rationale |
|-------|-------|-------------|-----------|
| Play (narrative) | Claude Sonnet 4.6 | 0.8 | Narrative quality, instruction following |
| Play (mechanical) | Claude Haiku 4.5 | 0.2 | Speed, cost, sufficient for math/tracking |
| Oracle | Claude Haiku 4.5 | 0.1 | Speed, precision, terse output |
| Mentor | Claude Sonnet 4.6 | 0.5 | Reasoning, warmth, nuanced feedback |
| Prep | Claude Sonnet 4.6 | 0.9 | Creative generation |
| Offline fallback | Ollama/Gemma4 or GPT-4o-oss | varies | Fully offline play |

### Turn Classification (Play Agent)

```
Rules-based classifier runs before model selection:

mechanical → Haiku (0.2)
  Signals: combat math, HP tracking, resource changes,
           roll adjudication, XP calculation,
           inventory management

narrative → Sonnet (0.8)
  Signals: scene description, NPC dialogue,
           exploration narration, world building,
           atmosphere, dramatic moments

hybrid → Sonnet (0.8)
  Signals: combat with narrative weight,
           boss fights, character death,
           major story moments, dramatic reversals
```

### Prompt Architecture Principles

1. **Persona before instructions** — identity first, then behaviors
2. **Constraints over permissions** — define what NOT to do
3. **GameState injected as structured context** — not summarized as text
4. **RAG context placed immediately before user message** — better attention
5. **Structured reasoning before narration** — reduces mechanical errors
6. **Procedures retrieved via RAG+BM25** — not baked into prompts

### System Prompt Structures (abbreviated)

**Play Agent:**

```
IDENTITY: Experienced OSE Advanced Fantasy referee...
CORE RESPONSIBILITIES: [narrative, rules, roll prompting, state tracking]
GAME STATE: [injected GameState Pydantic model]
CAMPAIGN CONTEXT: [injected RAG chunks]
BEHAVIORAL CONSTRAINTS: [never resolve without roll, never contradict rules...]
ROLL FORMAT: ► Roll [die] + [modifier]: [reason]
MENTOR MODE: [ON/OFF + format instructions]
TONE: Appendix N — atmospheric, terse, dangerous
```

**Oracle Agent:**

```
IDENTITY: Precise reference librarian...
ONLY JOB: Return prioritized source references
SOURCE PRIORITY: [Tier 1-4 hierarchy]
RETRIEVED SOURCES: [injected hybrid search results]
OUTPUT FORMAT: [TIER] Title — p.XX, "Section" / One sentence
CONSTRAINTS: All sources returned, never paraphrase content
```

**Mentor Agent:**

```
IDENTITY: Experienced DM coach and teacher...
APPROACH: [specific moments, OSE philosophy, celebrate good instincts]
SESSION CONTEXT: [injected session log + RAG]
THREE MODES: [Q&A | Debrief | Coach Note]
DEBRIEF STRUCTURE: [went well | decisions | two focus points | reflection]
CONSTRAINTS: [cite specific events, max two actionable points]
```

---

## 13. Infrastructure Stack

### Complete Local Stack

| Component | Technology | Cost | Notes |
|-----------|-----------|------|-------|
| CLI framework | Cyclopts | Free | Pydantic-native argument parsing |
| Terminal UI | Rich | Free | Tables, panels, styled output |
| Agent framework | Pydantic AI | Free | Multi-provider, typed deps |
| LLM (primary) | Anthropic API | Per token | Sonnet 4.6, Haiku 4.5 |
| LLM (offline) | Ollama | Free | Gemma4, GPT-4o-oss |
| Embeddings | nomic-embed-text via Ollama | Free | Local, consistent |
| Vector store | Qdrant | Free | Apache 2.0, local binary/Docker |
| Game state DB | SQLite | Free | One per campaign |
| Narrative record | Obsidian | Free (personal) | Already in use |
| Configuration | Pydantic Settings | Free | Layered, env-aware |
| Phase 2 backend | FastAPI | Free | SSE + REST |

### Offline Capability

```
Fully offline mode:
  LLM → Ollama (Gemma4 or GPT-4o-oss)
  Embeddings → nomic-embed-text (already local)
  Vector store → Qdrant (already local)
  State → SQLite (already local)
  Vault → Obsidian (already local)

Only requires internet: Anthropic API calls
Everything else runs on local hardware
```

---

## 14. Phase Roadmap

| Phase | Milestone | Key Deliverable |
|-------|-----------|----------------|
| **1a** | Ingestion pipeline working | First PDF chunked and queryable in Qdrant |
| **1b** | Oracle agent CLI | First at-table rule/table lookup working |
| **1c** | Play agent CLI | First solo OSE session completable end to end |
| **1d** | Mentor agent CLI | First post-session debrief from actual session log |
| **2a** | FastAPI backend | REST + SSE endpoints for all agents |
| **2b** | Web frontend | Browser-based session interface |
| **3** | Prep agent | Campaign building and content generation tools |

### Why This Order

- **1a before 1b** — Oracle depends on Qdrant being populated
- **1b before 1c** — Oracle validates RAG pipeline before Play agent depends on it
- **1c before 1d** — Mentor needs real session logs to debrief
- **Phase 1 complete before Phase 2** — validate all agents via CLI before adding transport layer
- **Prep last** — least critical, most dependent on stable Play/Mentor foundation

---

## 15. Architectural Decision Records

| ADR | Title | Decision |
|-----|-------|----------|
| ADR-001 | Agent architecture | Four separate specialized agents over single agent with mode switching |
| ADR-002 | Agent framework | Pydantic AI — multi-provider, typed dependency injection |
| ADR-003 | State management | Hybrid — in-context GameState + SQLite + Obsidian (three layers) |
| ADR-004 | RAG architecture | Two-tier — global rules index + per-campaign adventure index |
| ADR-005 | Chunking strategy | Document-structure-aware with hierarchical storage, atomic procedures |
| ADR-006 | Vector store | Qdrant — Apache 2.0, local, native hybrid search, rich metadata filtering |
| ADR-007 | Narrative record | Obsidian — bidirectional R/W, human + machine readable, feeds RAG |
| ADR-008 | Configuration | Pydantic Settings — layered global + per-agent overrides, env-aware |
| ADR-009 | Ingestion pipeline | Incremental targeted — file hashing, per-index subcommands |
| ADR-010 | Oracle retrieval | All sources returned, tiered priority Core→Supplement→Procedural→Periodical |
| ADR-011 | Time tracking | One-to-One with soft enforcement, campaign calendar in Obsidian |
| ADR-012 | Wealth model | Individual character wealth separate from company treasury |
| ADR-013 | CLI framework | Cyclopts + Rich — Pydantic-native, beautiful terminal output |
| ADR-014 | CLI structure | Four agent subcommands + ingest + campaign management |
| ADR-015 | Spell books | Narrative objects — own Obsidian note per MU/Illusionist, losable |
| ADR-016 | Character import | Via Obsidian character sheet note — agent writes, player updates physical |
| ADR-017 | Display layer | Isolated from agent layer — swappable for FastAPI Phase 2 |
| ADR-018 | LLM selection | Sonnet 4.6 (Play/Mentor/Prep), Haiku 4.5 (Oracle/mechanical), Ollama fallback |
| ADR-019 | Prompt architecture | Persona-first, GameState as structured context, RAG near query |
| ADR-020 | Temperature strategy | Play: 0.8, Oracle: 0.1, Mentor: 0.5, Prep: 0.9 |
| ADR-021 | Turn complexity routing | Rules-based classifier → Haiku (mechanical) vs Sonnet (narrative/hybrid) |
| ADR-022 | Procedure retrieval | RAG + BM25 hybrid search — no procedure checklists baked into prompts |
| ADR-023 | Phase 2 transport | SSE for Play/Mentor (streaming), REST for Oracle/Prep (terse/structured) |
| ADR-024 | Embedding model | nomic-embed-text via Ollama — fully local, free, offline capable |
| ADR-025 | Provider abstraction | Pydantic AI built-in only — Anthropic API + Ollama exclusively |

---

## 16. Open Questions & Future Enhancements

### Future Enhancements (not in scope for MVP)

| Enhancement | Description | Depends On |
|-------------|-------------|------------|
| Computer vision dice reading | Camera reads physical dice rolls | Phase 2 web frontend |
| Fine-tuning on session logs | Train DM style on own play data | Sufficient session history |
| GraphRAG for Obsidian | Knowledge graph over wikilinks | Stable RAG pipeline |
| Additional TTRPG systems | CoC, D&D 5e, etc. | Stable OSE foundation |
| Fully offline mode | All LLM via Ollama | Gemma4/GPT-4o-oss quality validation |
| Mythic GME integration | Formal oracle framework in RAG | Play agent stable |
| Obsidian plugin | Native vault integration | Phase 2 complete |
| Additional solo frameworks | Scarlet Heroes, CRGE | Play agent stable |

### Parked Decisions

| Decision | Status | Notes |
|----------|--------|-------|
| Carcass Crawler issue-level tagging | Deferred | Tag by issue number in metadata |
| Mentor coach note exact trigger logic | Deferred | Define during Play agent prompt tuning |
| Compaction trigger token threshold | Deferred | Tune during Phase 1c testing |
| Turn classifier ambiguity handling | Deferred | Rules-based first, LLM-assisted if needed |
