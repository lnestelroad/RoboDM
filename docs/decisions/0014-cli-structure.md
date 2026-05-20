---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Four Agent Subcommands Plus Ingest and Campaign Management as CLI Entry Points

## Context and Problem Statement

The ttrpg-agent system exposes four distinct agents, an ingestion pipeline with multiple targeted operations, and campaign lifecycle management to the user via a command-line interface. These operations have fundamentally different invocation patterns — `play` starts a long-running interactive session, `oracle` is a single stateless query returning in seconds, `ingest` is a batch operation running for minutes, and `campaign` manages persistent configuration files. The CLI must organize these operations in a way that is discoverable, memorable, and optimized for a terminal-native developer who will invoke these commands many times per week across multiple campaigns. How should the CLI command surface be organized to serve all four agents plus infrastructure operations cleanly?

## Decision Drivers

* Four agents have distinct invocation patterns — interactive session vs single query vs batch operation vs configuration management
* Oracle must be invokable as a persistent process in a separate terminal pane alongside an active Play session — zero friction separate invocation is required
* Ingestion has multiple targeted subcommands that must be independently invokable without affecting other indexes
* Campaign management operations (new, list, load, archive) must be first-class CLI citizens — not hidden utility scripts
* Commands must be memorable and self-documenting — the developer will use these daily without consulting documentation
* The tmux workflow (Play in one pane, Oracle in another) requires that both commands start cleanly without shared state or process dependencies
* Each subcommand must map cleanly to its corresponding agent — one subcommand, one agent, no ambiguity
* Help text must be automatically generated and accurate — Cyclopts generates this from type annotations and docstrings

## Considered Options

* Flat command structure — all operations as top-level commands with no nesting
* Two-level nested subcommands — top-level noun (agent/ingest/campaign) with verb subcommands
* Mode flag on a single command — `ttrpg --mode play`, `ttrpg --mode oracle`
* Separate executables per agent — `ttrpg-play`, `ttrpg-oracle`, `ttrpg-ingest`

## Decision Outcome

Chosen option: "Two-level nested subcommands — top-level verb for agents, top-level noun with verb subcommands for ingest and campaign", because it maps naturally to the mental model of the system (four agents are verbs — things you do; ingest and campaign are nouns — things you manage), generates clean help text, and supports the tmux workflow with zero friction. Each top-level command is a memorable single word.

### Consequences

* Good, because `ttrpg play`, `ttrpg oracle`, `ttrpg mentor`, `ttrpg prep` are memorable single-word verbs that map to their agents
* Good, because `ttrpg oracle [query]` as a single command with an argument supports rapid fire queries from a persistent Oracle pane
* Good, because `ttrpg ingest rules`, `ttrpg ingest adventure`, `ttrpg ingest vault` map cleanly to the two-tier RAG architecture
* Good, because `ttrpg campaign new`, `ttrpg campaign list`, `ttrpg campaign load`, `ttrpg campaign archive` are self-documenting lifecycle operations
* Good, because `ttrpg --help` generates a clean top-level command list; `ttrpg ingest --help` generates targeted subcommand help
* Good, because Play and Oracle can run simultaneously in separate tmux panes with no shared process state — each invocation is independent
* Bad, because two-level nesting for ingest and campaign adds a level of indirection compared to flat commands — mitigated by the natural noun/verb grouping
* Neutral, because `ttrpg prep` is defined now but points to a Phase 3 placeholder — it should display a "coming soon" message rather than an error if invoked before Phase 3

### Confirmation

The complete CLI command surface is defined as follows:

```
ttrpg
├── play
│     --campaign [slug]         required: campaign to load
│     --mentor-mode [on/off]    optional: override campaign config default
│     --lethality [mode]        optional: override campaign config default
│     --offline                 optional: force Ollama model regardless of settings
│
├── oracle
│     [query]                   required: natural language query string
│     --campaign [slug]         optional: include campaign adventure index
│     --threshold [float]       optional: override relevance threshold (default 0.6)
│
├── mentor
│     --campaign [slug]         required: campaign context
│     --session [int]           optional: specific session number to debrief
│     --mode [qa/debrief]       optional: force sub-mode (default: inferred)
│
├── prep                        Phase 3 placeholder
│     --campaign [slug]
│
├── ingest
│     all                       first-time full setup — runs all ingest operations
│     rules                     sync global rules index
│       --file [path]           optional: single file addition
│       --rebuild               optional: force full rules index rebuild
│     adventure                 sync campaign adventure index
│       --campaign [slug]       required
│       --rebuild               optional: force rebuild
│     vault                     sync obsidian vault notes for a campaign
│       --campaign [slug]       required
│       --rebuild               optional: force rebuild
│
└── campaign
      new                       create new campaign interactively
      list                      display all campaigns with status
      load [slug]               set active campaign (updates last_played)
      archive [slug]            mark campaign as archived
      delete [slug]             permanently delete campaign (requires confirmation)
```

Each subcommand module (`cli/play.py`, `cli/oracle.py`, etc.) is a thin adapter — it parses arguments, instantiates the appropriate agent settings, calls the agent, and passes the result to the display layer. No business logic lives in CLI modules.

`ttrpg` without a subcommand displays the top-level help and a status summary: active campaigns, Qdrant health, Ollama status, and rules index chunk count.

## Pros and Cons of the Options

### Two-level nested subcommands (chosen)

* Good, because agents are memorable single-word top-level verbs
* Good, because ingest and campaign group naturally as managed nouns with verb subcommands
* Good, because self-documenting at every level via `--help`
* Good, because tmux workflow is natural — `ttrpg play` and `ttrpg oracle` are independent processes
* Neutral, because two levels of nesting for ingest/campaign adds minor indirection — well worth the organizational clarity

### Flat command structure

* Good, because no nesting — every command is a single word
* Bad, because `ttrpg ingest-rules`, `ttrpg ingest-adventure`, `ttrpg ingest-vault` as flat commands is less readable than `ttrpg ingest rules/adventure/vault`
* Bad, because campaign lifecycle commands (`new`, `list`, `load`, `archive`) have no natural grouping — they appear as unrelated top-level commands
* Bad, because `--help` produces an overwhelming flat list rather than organized groups

### Mode flag on a single command

* Good, because single entry point — one command to remember
* Bad, because `ttrpg --mode oracle "reaction roll procedure"` is significantly more verbose than `ttrpg oracle "reaction roll procedure"`
* Bad, because mode flag approach discourages the tmux workflow — feels like a single-mode tool
* Bad, because all agent options collapse into one argument namespace — conflicts and confusion between agent-specific options
* Bad, because does not communicate that modes are distinct agents with different behaviors

### Separate executables per agent

* Good, because maximum isolation — each agent is a completely independent command
* Bad, because no shared entry point — `ttrpg --help` does not exist, discovery is harder
* Bad, because installation produces four executables in PATH — clutters the user's command namespace
* Bad, because shared infrastructure (settings loading, Qdrant health check) must be duplicated or extracted to a shared library
* Neutral, because tmux workflow is equivalent — `ttrpg-play` and `ttrpg-oracle` are independent processes just like `ttrpg play` and `ttrpg oracle`

## More Information

Recommended tmux layout for active play sessions:

```
┌─────────────────────────────┬─────────────────────────────┐
│                             │                             │
│  ttrpg play                 │  ttrpg oracle               │
│  --campaign [slug]          │  "query here"               │
│                             │                             │
│  Active session             │  At-table reference         │
│  Narrative output           │  Terse tabular output       │
│  Roll prompts               │  Page references            │
│                             │                             │
└─────────────────────────────┴─────────────────────────────┘
```

The Oracle pane accepts one query per invocation — the player types `ttrpg oracle "wandering monster table dungeon level 2"`, gets the reference list, and the command exits. The pane remains available for the next query. This is intentional — a persistent Oracle REPL would accumulate context that could interfere with rapid successive queries on different topics.

Status display when `ttrpg` is invoked without subcommands:

```
TTRPG Agent — System Status

Infrastructure
  Qdrant        ● Running (localhost:6333)
  Ollama        ● Running (localhost:11434)
  Rules Index   ● 4,832 chunks across 8 documents

Active Campaigns
  the-black-wyrm-company    Last played: 2026-05-15  Session 3
  iron-covenant             Last played: 2026-04-28  Session 1

Run 'ttrpg --help' for available commands.
```

This status display uses Rich rendering and serves as a quick health check before starting a session — the player can confirm Qdrant and Ollama are running before invoking `ttrpg play`.

The `campaign delete` command requires explicit confirmation — it permanently removes the Obsidian campaign folder, SQLite database, and adventure index. The confirmation prompt should display exactly what will be deleted before proceeding. This is the one destructive operation in the entire CLI and must be treated accordingly.

Related ADRs: ADR-001 (four agents — four corresponding top-level subcommands), ADR-002 (Pydantic AI — agent instantiation happens in CLI subcommand modules), ADR-008 (configuration — settings loaded at CLI startup before subcommand execution), ADR-009 (ingestion pipeline — ingest subcommands are its CLI surface), ADR-013 (Cyclopts + Rich — the framework implementing this structure).
