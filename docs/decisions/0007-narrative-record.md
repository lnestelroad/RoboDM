---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Obsidian as Bidirectional Narrative Record

## Context and Problem Statement

The ttrpg-agent system requires a human-readable record of campaign narrative state that the player can browse, reflect on, and enjoy between sessions without running the agent. This includes session logs, character sheets, NPC notes, location notes, faction notes, and company ledger updates. This narrative record must also be machine-readable so the agent can retrieve it at session start, use it as RAG context for the Mentor agent's post-session debrief, and update it automatically at checkpoints. The player already uses Obsidian as their primary TTRPG note-taking tool and maintains a dedicated TTRPG vault isolated from personal life notes. How should narrative state be stored and managed to serve both human and machine reading needs simultaneously?

## Decision Drivers

* Player already uses Obsidian — zero additional tooling adoption cost
* Narrative state must be human-readable between sessions without running the agent
* Narrative state must feed back into RAG as campaign knowledge — session logs, NPC notes, and location notes become future retrieval context
* Agent must be the sole writer to Obsidian — player should never need to manually sync digital records
* Nine distinct note types required (character sheet, spell book, campaign config, company ledger, session log, NPC note, location note, faction note, home base note) — each needs a consistent template
* Wikilinks between notes create a natural knowledge graph — relevant for future GraphRAG enhancement
* The TTRPG vault is isolated from personal life notes — clean ingestion scope with no noise filtering needed
* Obsidian's markdown format is plain text — no proprietary format lock-in, portable, git-friendly

## Considered Options

* Obsidian vault — bidirectional R/W, markdown, player's existing tool
* Plain markdown files in project directory — similar to Obsidian but without the app
* Notion — rich structured database, API accessible
* A dedicated custom web UI — purpose-built for this project
* JSON/YAML files only — machine-readable but not human-friendly

## Decision Outcome

Chosen option: "Obsidian vault — bidirectional R/W, markdown, player's existing tool", because the player already uses it, it is human-readable without any tooling, its markdown format is plain text that feeds naturally into the RAG pipeline, and its wikilink structure creates a knowledge graph as a free byproduct of normal note organization. The agent reads from and writes to the vault using standard file I/O — no plugin or API required.

### Consequences

* Good, because player can browse session logs, character sheets, and company ledger in a beautiful app between sessions with zero additional tooling
* Good, because markdown files feed directly into the RAG ingestion pipeline — narrative state becomes campaign knowledge automatically
* Good, because wikilinks between notes create a linked knowledge graph that benefits Oracle and Mentor retrieval over time
* Good, because plain text markdown is portable, git-trackable, and has no proprietary lock-in
* Good, because the player's existing vault organization and habits are respected — the agent writes into an established workflow
* Good, because HTML comment syntax provides agent-only sections (Hidden Information, Hidden Agenda, Hidden Secrets) that are invisible when rendered in Obsidian
* Bad, because agent writes via file I/O — no transactional guarantee if a write is interrupted mid-session
* Bad, because Obsidian's wikilink graph is not directly queryable by the agent — links must be parsed manually during ingestion
* Neutral, because nine template types must be designed and maintained — templates are the contract between agent output and vault structure

### Confirmation

The agent writes to Obsidian exclusively via file I/O using the paths defined in the campaign config YAML (`vault_root`, `campaign_folder`, `characters_folder`, etc.). No Obsidian plugin or API is used — the agent treats the vault as a directory of markdown files. Write operations follow this safety pattern: write to a temporary file first, verify the write succeeded, then atomically rename to the final path. This prevents partial writes from corrupting notes.

All nine template types are implemented as Jinja2 templates in the project codebase. The agent populates these templates with typed Pydantic model data before writing — the template is the contract between the agent's output model and the vault's note structure. Template changes require a corresponding change to the relevant Pydantic output model.

Agent-only sections use HTML comment markers (`<!-- AGENT ONLY -->` / `<!-- END AGENT ONLY -->`) that are invisible when rendered in Obsidian but parseable by the agent during vault reads. The player should be made aware these sections exist and what they contain.

## Pros and Cons of the Options

### Obsidian vault — bidirectional R/W

* Good, because player's existing tool — zero adoption cost
* Good, because human-readable without running the agent
* Good, because markdown feeds naturally into RAG pipeline
* Good, because wikilinks create a knowledge graph as a byproduct
* Good, because plain text — portable, git-friendly, no lock-in
* Good, because HTML comments provide agent-only sections invisible in rendered view
* Neutral, because nine template types to design and maintain
* Bad, because file I/O writes lack transactional guarantees — mitigated by atomic rename pattern

### Plain markdown files in project directory

* Good, because similar markdown benefits — RAG-friendly, human-readable
* Bad, because not integrated with Obsidian — player loses the app experience (graph view, search, backlinks)
* Bad, because duplicates the player's existing vault rather than extending it
* Neutral, because technically equivalent to Obsidian from the agent's perspective

### Notion

* Good, because rich structured database — tables and relational fields are more structured than markdown
* Bad, because requires API integration — more complex than file I/O
* Bad, because proprietary format — lock-in risk
* Bad, because not plain text — does not feed into RAG pipeline without additional extraction
* Bad, because player does not currently use Notion — adoption cost
* Bad, because offline operation requires API connectivity

### Custom web UI

* Good, because purpose-built for this project's specific note types
* Bad, because significant development effort — a full web application to build and maintain
* Bad, because not the player's existing tool — adoption cost and context switching
* Bad, because not plain text — additional export pipeline needed for RAG ingestion
* Bad, because overkill for a personal single-user project

### JSON/YAML files only

* Good, because perfectly machine-readable — no parsing ambiguity
* Bad, because not human-readable in a pleasant way — defeats the purpose of a narrative record
* Bad, because not integrated with any note-taking app — player loses the between-session browsing experience
* Neutral, because JSON/YAML is already used for campaign config (YAML) and SQLite (mechanical state) — narrative state in a third format adds consistency

## More Information

The nine Obsidian templates designed for this system and their purposes:

| Template | Written By | Primary Consumer |
|----------|-----------|-----------------|
| Character Sheet | Player (import) + Agent (updates) | Player + Play agent |
| Spell Book | Agent | Player + Play agent |
| Campaign Config | Agent (creation) + Player (edits) | All agents (bootstrap) |
| Company Ledger | Agent | Player + Play agent |
| Session Log | Agent | Player + Mentor agent |
| NPC Note | Agent | Player + Play agent + Oracle agent |
| Location Note | Agent | Player + Play agent |
| Faction Note | Agent | Player + Play agent |
| Home Base Note | Agent | Player + Play agent |

The feedback loop between Obsidian and the RAG pipeline is the key architectural benefit of this decision. Session logs written by the Play agent at session end are ingested by `ttrpg ingest vault --campaign [slug]` and become retrievable context for future sessions. This means the agent's knowledge of the campaign grows organically with play — a character mentioned in session 3 is retrievable context in session 10 without any manual curation by the player.

The `<!-- AGENT ONLY -->` section pattern is used in NPC notes (Hidden Information), location notes (Hidden Secrets), and faction notes (Hidden Agenda). These sections contain information the agent knows but the player's characters do not — maintaining this separation is critical for the integrity of the solo play experience. The agent must never narrate content from these sections directly; it uses them only to inform consistent NPC and world behavior.

Related ADRs: ADR-003 (hybrid state management — Obsidian is the narrative layer), ADR-004 (two-tier RAG — Obsidian vault ingested as campaign knowledge), ADR-005 (chunking — Obsidian note boundaries as chunk boundaries), ADR-008 (campaign config lives in Obsidian as YAML), ADR-009 (incremental ingestion — vault sync command).
