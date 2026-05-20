---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Cyclopts and Rich as CLI Framework

## Context and Problem Statement

The ttrpg-agent system's primary Phase 1 interface is a command-line application serving a terminal-native developer who lives and works in the terminal. The CLI must support four agent subcommands, an ingestion pipeline with multiple targeted subcommands, and campaign management operations — a non-trivial command surface area. It must parse arguments reliably, generate helpful documentation automatically, and present output in a way that is both readable during an active solo play session and scannable at a live game table for Oracle queries. The visual quality of terminal output directly affects the usability of the system during play — poorly formatted output in a tense combat encounter is a real problem. Which CLI framework and terminal rendering library best serve a Pydantic-native project built by a terminal-native developer?

## Decision Drivers

* Developer is terminal-native — CLI is the primary and preferred interface, not a stopgap
* Pydantic is used throughout the project — CLI argument parsing should integrate naturally with the same type annotation philosophy
* Four agent subcommands plus ingestion and campaign management require clean nested subcommand support
* Output quality matters during live play — narrative prose, Oracle reference tables, character sheets, and roll prompts must be visually distinct and scannable
* Rich progress bars needed for long-running ingestion operations — full reingestion of a large PDF library takes time and needs feedback
* The display layer is explicitly isolated from agent logic (ADR-017) — the CLI framework and rendering library are the display layer's foundation
* Cyclopts was the developer's explicit preference over Typer — familiarity and capability matter for a solo long-term project
* The system will eventually gain a FastAPI backend (Phase 2) — CLI output rendering must be replaceable without touching agent code

## Considered Options

* Cyclopts + Rich — developer's preferred CLI framework with Rich for terminal rendering
* Typer + Rich — popular Pydantic-adjacent CLI framework with Rich integration
* Click + Rich — mature, battle-tested CLI framework with Rich integration
* Argparse + Rich — stdlib CLI with Rich rendering
* Cyclopts alone — without Rich for terminal rendering

## Decision Outcome

Chosen option: "Cyclopts + Rich", because Cyclopts is the developer's explicit preference with superior argument parsing flexibility over Typer, and Rich provides the terminal rendering quality necessary for an engaging solo play experience. Together they form a display layer that is capable, Pydantic-compatible, and replaceable when Phase 2 introduces a web frontend.

### Consequences

* Good, because Cyclopts handles complex nested subcommand structures cleanly — the full CLI surface area is manageable
* Good, because Cyclopts integrates naturally with Pydantic type annotations — argument types are validated at parse time
* Good, because Rich provides beautiful terminal output — narrative prose in styled panels, Oracle results in formatted tables, roll prompts visually distinct from narrative
* Good, because Rich progress bars give real-time feedback during long ingestion runs — no silent waiting
* Good, because Rich's markup language allows the agent's narrative output to use bold, italics, and color without any display logic leaking into agent code
* Good, because the display layer (Cyclopts + Rich) is explicitly isolated from agent logic — replaceable for Phase 2 without touching agents
* Good, because developer preference and familiarity reduce friction for a long-term solo project
* Bad, because Cyclopts has a smaller community and fewer cookbook examples than Typer or Click — edge cases require more independent problem-solving
* Neutral, because Rich is a shared dependency with Typer (Typer uses Rich internally) — well-maintained and widely adopted regardless of CLI framework choice

### Confirmation

A single Rich `Console` instance is created at application startup and passed through the application — never instantiated per-output call. All terminal output goes through this console instance. Agent result types (Pydantic models) are rendered by dedicated display functions in an isolated display module — no Rich imports appear in agent code, tool code, or state model code.

Display functions are organized by output type:
* `render_narrative(response: PlayResponse) → None` — styled prose panel for Play agent turns
* `render_oracle_results(response: OracleResponse) → None` — Rich table with tier-labeled rows
* `render_mentor_debrief(response: MentorResponse) → None` — structured sections with headings
* `render_roll_prompt(prompt: RollPrompt) → str` — visually distinct prompt for player dice input
* `render_session_summary(summary: SessionSummary) → None` — Rich table for XP, loot, downtime
* `render_ingestion_progress(files: list[Path]) → None` — Rich progress bar for ingestion runs

The Cyclopts app is defined in a single `cli/app.py` entry point that registers all subcommands. Each subcommand module (`cli/play.py`, `cli/oracle.py`, etc.) imports its agent and display functions but contains no business logic itself — it is purely a thin CLI adapter.

## Pros and Cons of the Options

### Cyclopts + Rich

* Good, because developer's explicit preference — familiarity reduces friction
* Good, because more flexible argument parsing than Typer — better handling of complex nested subcommand structures
* Good, because Pydantic-compatible type annotations for argument validation
* Good, because Rich provides the best terminal rendering of any option
* Neutral, because smaller community than Typer or Click — fewer cookbook examples available
* Neutral, because newer framework — less battle-tested than Click but actively maintained

### Typer + Rich

* Good, because Pydantic-adjacent — similar type annotation philosophy
* Good, because Rich integration is first-class — Typer uses Rich internally
* Good, because larger community than Cyclopts — more examples and stackoverflow answers
* Bad, because not the developer's preference — Cyclopts was explicitly chosen over Typer
* Bad, because less flexible argument parsing for complex nested structures compared to Cyclopts
* Neutral, because functionally very similar to Cyclopts for this use case

### Click + Rich

* Good, because most mature and battle-tested Python CLI framework
* Good, because very large community and extensive documentation
* Bad, because no native Pydantic integration — argument types require manual parsing
* Bad, because more verbose than Cyclopts or Typer — more boilerplate per subcommand
* Neutral, because Click is the foundation Typer is built on — proven reliability

### Argparse + Rich

* Good, because stdlib — zero additional CLI dependency
* Bad, because verbose and dated ergonomics — significant boilerplate
* Bad, because no Pydantic integration — types parsed manually
* Bad, because poor developer experience for a complex nested subcommand structure
* Bad, because generating good help text requires significant manual effort

### Cyclopts alone (without Rich)

* Good, because one fewer dependency
* Bad, because terminal output quality is significantly degraded — plain text narrative, no tables for Oracle results, no progress bars for ingestion
* Bad, because roll prompts are visually indistinguishable from narrative — player may miss them during an active session
* Bad, because the play experience suffers noticeably — a poor terminal UX during combat breaks immersion

## More Information

Rich output design principles for this project:

```
Narrative output (Play agent)
  Rendered in a Rich Panel with a subtle border
  Character name or scene location as panel title
  Prose in default text — no aggressive styling
  Roll prompts highlighted in bold yellow: ► Roll 1d20 + 2:
  DM mentor asides in italic dimmed text below a Rule() divider

Oracle output
  Rich Table with columns: Tier | Source | Page | Section | Relevance
  Tier column color-coded: CORE=green, SUPPLEMENT=yellow,
    PROCEDURAL=cyan, OPTIONAL=dim
  No row limit — all results displayed
  Table fits terminal width automatically

Mentor debrief output
  Rich Markdown rendering for structured debrief sections
  Section headers styled distinctly from body text
  Specific session events quoted in panels for reference

Session summary (session end)
  Rich Table for XP summary per character
  Rich Table for loot and treasure
  Rich Panel for cliffhanger/session end state

Ingestion progress
  Rich Progress with per-file progress bar
  Columns: filename, status (hashing/chunking/embedding/done), chunk count
  Overall progress bar across all files
  Elapsed time and estimated completion displayed
```

The tmux recommended layout from ADR-014 benefits significantly from Rich's terminal rendering — the Play agent pane shows atmospheric styled narrative while the Oracle pane shows clean tabular references. Visual distinction between the two panes reinforces their different roles.

Related ADRs: ADR-001 (four agents — four corresponding CLI subcommands), ADR-014 (CLI structure — subcommand organization built on Cyclopts), ADR-017 (display layer isolation — Rich rendering functions are the display layer), ADR-023 (Phase 2 transport — display layer replaced by SSE/REST when FastAPI is introduced).
