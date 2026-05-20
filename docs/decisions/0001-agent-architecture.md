---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Four Separate Specialized Agents Over Single Agent With Mode Switching

## Context and Problem Statement

The ttrpg-agent system needs to serve four distinct use cases: Solo Play (AI DM running live sessions), DM Mentor (teaching DMing craft), Table Oracle (real-time library reference at a live table), and DM Prep (campaign building). Each use case has fundamentally different persona requirements, tool needs, state requirements, latency targets, and LLM configuration. How should these modes be architecturally organized?

## Decision Drivers

* Solo Play requires full stateful session management, high narrative quality, and streaming output
* Table Oracle requires ultra-low latency (under 3 seconds), stateless operation, and terse output
* DM Mentor requires reading session history and producing nuanced craft feedback
* Each mode benefits from a different LLM (model, temperature, max tokens)
* Modes need to run simultaneously — Oracle in one terminal pane while Play runs in another
* Single agent with mode switching would require complex conditional logic and risk state bleed between modes

## Considered Options

* Single agent with mode switching via system prompt injection
* Four separate specialized agents with distinct CLI subcommands
* Two agents (Play/Mentor combined, Oracle/Prep combined)

## Decision Outcome

Chosen option: "Four separate specialized agents with distinct CLI subcommands", because each mode has sufficiently distinct persona, tooling, state, and LLM requirements that combining them would create unnecessary complexity and risk. Pydantic AI's agent model makes separate agents lightweight to define and share common tooling cleanly.

### Consequences

* Good, because each agent is laser-focused on its job with no conditional branching
* Good, because Oracle can run as a separate persistent process alongside Play in tmux
* Good, because different LLMs and temperatures can be assigned per agent without compromise
* Good, because shared tools (RAG retrieval, Obsidian writer) are defined once and imported by whichever agents need them
* Bad, because four agents means four system prompts to maintain
* Bad, because slight duplication in agent bootstrap code

### Confirmation

Each agent is defined as a distinct Pydantic AI `Agent` instance with its own `system_prompt`, `deps_type`, `result_type`, and `tools` list. No agent definition should import or reference another agent's deps or result types. CLI subcommands map 1:1 to agents with no shared entry point logic beyond settings loading.

## Pros and Cons of the Options

### Single agent with mode switching

* Good, because single codebase surface area to maintain
* Bad, because system prompt becomes unwieldy conditional logic
* Bad, because modes can't run simultaneously in separate processes
* Bad, because LLM configuration must compromise between modes (e.g. Oracle needs low temperature, Play needs high)
* Bad, because state from one mode could bleed into another

### Four separate specialized agents

* Good, because clean separation of concerns
* Good, because simultaneous operation in separate terminal panes
* Good, because per-agent LLM and temperature tuning
* Good, because shared tools imported cleanly without duplication
* Neutral, because four system prompts to maintain (manageable given distinct personas)

### Two agents (Play/Mentor combined, Oracle/Prep combined)

* Good, because reduces agent count
* Bad, because Play and Mentor have very different state requirements (stateful vs stateless)
* Bad, because Oracle's stateless low-latency design conflicts with Prep's creative generation needs

## More Information

ADR-014 defines the CLI subcommand structure that surfaces these four agents. ADR-018 defines the LLM assignments per agent. The four agents share infrastructure defined in ADR-006 (Qdrant), ADR-003 (state), and ADR-007 (Obsidian).
