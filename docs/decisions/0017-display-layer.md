---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Display Layer Isolated from Agent Layer

## Context and Problem Statement

The ttrpg-agent system is built in two phases — Phase 1 uses a CLI with Rich terminal rendering, Phase 2 replaces the CLI interface with a FastAPI backend and web frontend while keeping all four agents, tools, and state management intact. If terminal rendering logic (Rich panels, tables, styled output) is embedded directly in agent code, tool code, or state models, migrating to Phase 2 requires invasive surgery across the entire codebase. Conversely, if the display layer is cleanly isolated, Phase 2 only requires building a new display layer — the agents, tools, and state remain completely untouched. How should the boundary between agent logic and display logic be defined and enforced to make Phase 2 migration a contained, low-risk operation?

## Decision Drivers

* Phase 2 migration is a planned, explicit roadmap item — the architecture must anticipate it from day one
* Agent logic, tool logic, and state models are stable and valuable — they should never need to change due to a UI technology decision
* Rich terminal rendering imports have no place in agent code — they are a presentation concern, not a business logic concern
* The four agents return typed Pydantic result models — these models are the natural boundary between agent logic and display logic
* A clean boundary enables independent testing — agents can be tested without any terminal or web rendering dependencies
* The display layer must be fully replaceable — Phase 2 swaps Rich rendering for SSE streaming and REST JSON responses without touching anything upstream
* Multiple display contexts already exist in Phase 1 — narrative output, Oracle tables, mentor debrief, roll prompts, session summaries, ingestion progress all require different rendering approaches

## Considered Options

* Embedded rendering — Rich calls scattered throughout agent code, tools, and CLI modules wherever output is needed
* Centralized display module — all Rich rendering in a single display module, agents return typed models, display module renders them
* Display interface abstraction — formal interface/protocol defining how agents communicate with the display layer, multiple implementations
* Pydantic result types as the boundary — agents return typed Pydantic models, a dedicated display layer consumes them with no shared code between layers

## Decision Outcome

Chosen option: "Pydantic result types as the boundary — agents return typed Pydantic models, dedicated display layer consumes them", because the agents already return typed Pydantic result models as a consequence of using Pydantic AI. The result types are the natural, already-existing boundary. The display layer is simply the consumer of those models — it imports them for type information but never imports from agent, tool, or state modules for any other reason. No formal interface abstraction is needed because Pydantic models already provide the contract.

### Consequences

* Good, because agents are completely free of any rendering imports — no Rich, no HTML, no JSON serialization in agent code
* Good, because Phase 2 migration is a contained operation — build new display layer that consumes the same Pydantic result types, delete the Rich display layer
* Good, because agents are independently testable without any rendering dependencies — unit tests run without Rich installed
* Good, because Pydantic result types serve as living documentation of the agent-display contract — the schema is explicit and validated
* Good, because multiple rendering targets are already anticipated — Rich for Phase 1, SSE/REST JSON for Phase 2, potentially others in future
* Bad, because the display layer must be disciplined — developers must resist the temptation to call agent methods or access state models directly from display code
* Neutral, because the display layer consumes Pydantic result types — it imports the result type classes for type annotations but this is a one-way dependency, not bidirectional coupling

### Confirmation

The dependency rule is strictly enforced:

```
Allowed imports:
  display/ → result types from agents/*/models.py (for type annotations only)
  display/ → Rich library
  display/ → settings (for display configuration)

Forbidden imports:
  display/ → agents/*/agent.py (never call agent methods from display)
  display/ → tools/ (display layer does not call tools)
  display/ → state/ (display layer does not read or write game state)
  agents/ → display/ (agents never import from display layer)
  tools/ → display/ (tools never import from display layer)
  state/ → display/ (state models never import from display layer)
```

The display layer is organized as a single module with one rendering function per result type:

```
display/
  console.py        — Rich Console singleton, imported by all display functions
  themes.py         — Color schemes, OSE aesthetic constants
  narrative.py      — render_narrative(response: PlayResponse) → None
  oracle.py         — render_oracle_results(response: OracleResponse) → None
  mentor.py         — render_mentor_debrief(response: MentorResponse) → None
  prompts.py        — render_roll_prompt(prompt: RollPrompt) → str
  session.py        — render_session_summary(summary: SessionSummary) → None
  ingestion.py      — render_ingestion_progress(files: list[Path]) → None
  status.py         — render_system_status(status: SystemStatus) → None
```

Phase 2 migration procedure:

1. Build `api/` module with FastAPI endpoints consuming the same Pydantic result types
2. Build web frontend consuming the FastAPI SSE and REST endpoints
3. Delete `display/` module
4. Update CLI subcommand modules to call `api/` instead of `display/`
5. Zero changes to `agents/`, `tools/`, or `state/`

This procedure should be completable without touching any agent, tool, or state code.

## Pros and Cons of the Options

### Embedded rendering

* Good, because simplest initial implementation — output wherever it is generated
* Bad, because Rich imports scattered throughout agent and tool code — impossible to replace for Phase 2 without touching everything
* Bad, because agents cannot be tested without Rich installed
* Bad, because the rendering technology becomes entangled with business logic — a UI change requires understanding agent internals
* Bad, because multiple developers (or future-you returning after months away) cannot work on display and agent logic independently

### Centralized display module (chosen variant)

* Good, because all rendering in one place — easy to find and modify
* Good, because agents are free of rendering imports
* Good, because Phase 2 migration is contained — replace the display module
* Good, because Pydantic result types provide the contract without needing a formal interface definition
* Neutral, because requires discipline to maintain the import boundary — no formal enforcement mechanism beyond code review

### Display interface abstraction

* Good, because formal interface makes the contract explicit and enforceable via type checking
* Good, because multiple implementations can be registered and swapped at runtime
* Bad, because introduces significant additional abstraction for a personal single-developer project — over-engineered for the scale
* Bad, because the Pydantic result types already provide the contract implicitly — a formal interface is redundant
* Neutral, because appropriate for a large team project but unnecessary here

### Pydantic result types as the boundary (chosen)

* Good, because the boundary already exists — Pydantic AI agents return typed result models by design
* Good, because no additional abstraction required — the natural architecture of Pydantic AI creates the correct boundary
* Good, because result types serve as documentation of the contract
* Good, because Phase 2 migration is fully contained — same result types, new consumer
* Neutral, because boundary is enforced by convention and code review rather than the type system — acceptable for a solo project

## More Information

The Pydantic result types that form the agent-display contract:

```python
# Play agent result type
class PlayResponse(BaseModel):
    narrative: str                    # DM narration prose
    game_state_updates: dict          # mechanical state changes
    roll_prompt: RollPrompt | None    # if a roll is required
    mentor_note: str | None           # DM mentor aside if mode is ON
    save_checkpoint: bool             # whether to trigger a save
    session_end: bool                 # whether session has ended

# Oracle agent result type
class OracleResponse(BaseModel):
    query: str                        # original query for display
    results: list[OracleResult]       # list of source references
    result_count: int
    no_results: bool                  # true if zero results above threshold

class OracleResult(BaseModel):
    tier: int                         # 1-4
    tier_label: str                   # CORE/SUPPLEMENT/PROCEDURAL/OPTIONAL
    source_title: str
    page_number: int
    section: str
    relevance_description: str        # one sentence description

# Mentor agent result type
class MentorResponse(BaseModel):
    mode: str                         # qa | debrief | coach_note
    content: str                      # main response content
    session_reference: int | None     # session number if debrief
    focus_points: list[str]           # actionable points (debrief only)
    reflection_question: str | None   # end-of-debrief question

# Roll prompt type (embedded in PlayResponse)
class RollPrompt(BaseModel):
    die_type: str                     # e.g. "d20", "2d6"
    modifier: int                     # e.g. +2, -1, 0
    modifier_description: str         # e.g. "STR modifier"
    reason: str                       # e.g. "attack roll against the orc"
    formatted: str                    # pre-formatted: "► Roll d20 + 2: attack roll against the orc"
```

These result types are the exact contract between the agent layer and the display layer. Any change to these types is a breaking change that requires updating both the agent (producer) and the display layer (consumer). Changes should be documented as an ADR amendment.

The OSE aesthetic for the terminal display is defined in `display/themes.py`:

```
NARRATIVE_BORDER_COLOR = "dim white"
ROLL_PROMPT_COLOR = "bold yellow"
MENTOR_NOTE_COLOR = "italic dim cyan"
ORACLE_CORE_COLOR = "green"
ORACLE_SUPPLEMENT_COLOR = "yellow"
ORACLE_PROCEDURAL_COLOR = "cyan"
ORACLE_OPTIONAL_COLOR = "dim"
SESSION_HEADER_COLOR = "bold white"
```

These constants enforce visual consistency across all display functions and serve as the single place to adjust the terminal aesthetic without hunting through individual rendering functions.

Related ADRs: ADR-001 (four agents — each has a corresponding result type and display function), ADR-002 (Pydantic AI — result types are Pydantic models by framework design), ADR-013 (Cyclopts + Rich — Rich is a display layer dependency only), ADR-014 (CLI structure — CLI subcommand modules call display functions, not agents directly), ADR-023 (Phase 2 transport — display layer replaced by SSE/REST in Phase 2, zero agent changes required).
