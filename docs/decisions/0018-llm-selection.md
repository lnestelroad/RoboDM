---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# LLM Selection Per Agent — Claude Sonnet, Haiku, and Ollama Offline Fallback

## Context and Problem Statement

The ttrpg-agent system comprises four agents with fundamentally different output requirements. The Play agent produces atmospheric narrative prose, adjudicates complex OSE rules interactions, and maintains narrative coherence across a long session — tasks that demand a high-capability model. The Oracle agent retrieves source references and formats terse tabular output — a task requiring precision and speed, not creative capability. The Mentor agent analyzes actual session events and produces nuanced craft feedback — requiring strong reasoning but not maximum creative output. The Prep agent generates structured campaign content — requiring creative generation. Additionally, the player wants the ability to run fully offline using local models via Ollama for when API access is unavailable or undesirable. Which LLM should be assigned to each agent, and how should the offline fallback be structured?

## Decision Drivers

* Play agent narrative quality is the most visible and most impactful quality dimension — a weak model produces flat, immersion-breaking prose
* Oracle agent latency is critical — under 3 seconds at a live table — a large model adds unacceptable latency for a stateless reference lookup
* Cost matters for a personal long-term project — using a premium model for every Oracle query across hundreds of sessions is unnecessary expense
* Offline capability is desired — Ollama with local models enables fully offline play when API access is unavailable
* Anthropic's model family provides both a premium narrative model (Sonnet) and a fast efficient model (Haiku) — both are available via the same API key
* The player will use the system exclusively with Anthropic API or Ollama — no other providers are in scope
* All model assignments must be configurable via settings — no hardcoded model strings in agent code
* LLM selection interacts directly with ADR-021 (turn complexity routing) — the Play agent uses two different models depending on turn type

## Considered Options

* Single model for all agents — simplest configuration, one model string to manage
* Premium model for all agents — maximum quality across the board, higher cost
* Tiered model assignment — premium model for narrative-heavy agents, efficient model for precision tasks
* Tiered model assignment with offline fallback — tiered assignment plus Ollama local models for offline operation

## Decision Outcome

Chosen option: "Tiered model assignment with offline fallback", because matching model capability to task requirements maximizes both quality and cost-efficiency, and the offline fallback via Ollama enables fully autonomous local operation. The tiered assignment is the natural consequence of the four agents having genuinely different capability requirements — using the same model for Oracle queries and Play agent narrative would be either wasteful (Sonnet for Oracle) or inadequate (Haiku for Play narrative).

### Consequences

* Good, because Play agent narrative quality is maximized — Sonnet 4.6's instruction following and narrative capability is the best available for the OSE DM persona
* Good, because Oracle latency is minimized — Haiku 4.5 is significantly faster than Sonnet for terse structured output
* Good, because cost is optimized — Haiku for Oracle and mechanical turns reduces API cost significantly over long campaigns
* Good, because offline fallback enables play without internet access — important at a physical game table
* Good, because all model assignments are in settings — swappable without touching agent code
* Bad, because maintaining familiarity with two API models plus two local models adds configuration complexity
* Bad, because offline local models (Gemma4, GPT-4o-oss) produce lower narrative quality than Sonnet — offline play is a degraded but functional experience
* Neutral, because Ollama must be running for offline mode — one additional local service alongside Qdrant

### Confirmation

Model assignments defined in per-agent settings (ADR-008):

```
Play Agent
  Narrative turns:   claude-sonnet-4-20250514   temperature: 0.8
  Mechanical turns:  claude-haiku-4-5-20251001  temperature: 0.2
  Offline fallback:  ollama/gemma4              temperature: 0.7

Oracle Agent
  All queries:       claude-haiku-4-5-20251001  temperature: 0.1
  Offline fallback:  ollama/gemma4              temperature: 0.1

Mentor Agent
  All queries:       claude-sonnet-4-20250514   temperature: 0.5
  Offline fallback:  ollama/gemma4              temperature: 0.5

Prep Agent (Phase 3)
  All queries:       claude-sonnet-4-20250514   temperature: 0.9
  Offline fallback:  ollama/gemma4              temperature: 0.9
```

Offline mode is activated by the `--offline` flag on the `play` and `oracle` subcommands, or by setting `TTRPG_OFFLINE_MODE=true` in the environment. When offline mode is active, all Anthropic API model strings are replaced with their Ollama equivalents from settings — no agent code changes, only settings override.

The `anthropic_api_key` field in GlobalSettings (ADR-008) is optional (`SecretStr | None = None`). If this field is null and offline mode is not explicitly set, the CLI startup validation warns the player that API calls will fail and suggests using `--offline`.

Model strings are never hardcoded in agent definitions — they are always read from the agent's settings instance at agent instantiation time.

## Pros and Cons of the Options

### Single model for all agents

* Good, because simplest configuration — one model string to manage
* Good, because consistent behavior across all agents
* Bad, because forces a compromise — either too slow/expensive for Oracle or too weak for Play narrative
* Bad, because Oracle queries at a live table are bottlenecked by a large model's latency
* Bad, because cost is unnecessarily high if the premium model is chosen for all agents

### Premium model for all agents (Sonnet everywhere)

* Good, because maximum quality across all agents
* Good, because simplest reasoning — one model capability level to understand
* Bad, because Oracle queries use a premium model for terse reference formatting — significant cost for minimal quality gain
* Bad, because Oracle latency increases — Sonnet is measurably slower than Haiku for short outputs
* Bad, because cost optimization is an explicit concern for a long-term personal project

### Tiered model assignment (without offline fallback)

* Good, because matches model capability to task requirements
* Good, because cost-optimized — Haiku for precision tasks, Sonnet for narrative tasks
* Bad, because no offline capability — play requires internet access at all times
* Bad, because a physical game table may not always have reliable internet access

### Tiered model assignment with offline fallback (chosen)

* Good, because all benefits of tiered assignment
* Good, because offline fallback enables fully autonomous local operation
* Good, because Ollama is already running for embeddings (ADR-024) — no additional service to install
* Neutral, because offline quality is lower than API quality — acceptable tradeoff for offline convenience

## More Information

Model capability mapping to agent task requirements:

```
Task Requirement          Optimal Model Characteristic    Assignment
─────────────────────────────────────────────────────────────────────
OSE narrative prose       Strong creative generation      Sonnet 4.6
                          Long context coherence
                          Appendix N aesthetic awareness

OSE rules adjudication    Strong instruction following    Sonnet 4.6
                          RAW compliance
                          Complex reasoning

Combat math/tracking      Arithmetic accuracy             Haiku 4.5
                          Structured output
                          Speed

Reference formatting      Output formatting               Haiku 4.5
                          Speed (< 3 second target)
                          Terse structured output

Craft feedback            Analytical reasoning            Sonnet 4.6
                          Empathetic communication
                          Session log comprehension

Campaign generation       Creative generation             Sonnet 4.6
                          OSE aesthetic knowledge
                          Structured content output
```

Offline model selection rationale:

Gemma4 via Ollama is the primary offline recommendation because:
* Strong instruction following for its parameter class
* Good structured output capability
* Reasonable narrative quality for solo play
* Actively maintained and updated by Google

GPT-4o-oss via Ollama is the secondary offline option:
* Higher capability ceiling than Gemma4
* Larger model — requires more VRAM/RAM
* Use when hardware supports it for better offline narrative quality

The offline experience should be communicated clearly to the player:
* Narrative quality will be noticeably lower than Sonnet 4.6
* Rules adjudication accuracy may decrease — more frequent RAG retrieval helps compensate
* Oracle speed may be slower depending on hardware
* Offline mode is a functional fallback, not the primary experience

Temperature rationale per agent:

```
Play narrative (0.8)
  Higher temperature produces varied, surprising descriptions
  Prevents repetitive scene-setting across sessions
  Risk of hallucination mitigated by RAG context grounding

Play mechanical (0.2)
  Low temperature ensures consistent arithmetic
  Deterministic structured output for state updates
  Accuracy over creativity for HP math, XP calculation

Oracle (0.1)
  Near-deterministic — same query should produce same references
  Formatting consistency is more important than variety
  Source retrieval is factual, not creative

Mentor (0.5)
  Balanced — analytical enough for accurate session analysis
  Warm enough for encouraging, human-feeling feedback
  Avoids both clinical coldness and excessive enthusiasm

Prep (0.9)
  High temperature for maximum creative variety
  Different generation runs should produce different content
  OSE random table philosophy — variety is the point
```

Related ADRs: ADR-001 (four agents — one model assignment per agent), ADR-002 (Pydantic AI — model string passed at agent instantiation), ADR-008 (configuration — model strings live in per-agent settings), ADR-020 (temperature strategy — temperature values defined per agent), ADR-021 (turn complexity routing — Play agent uses two different models based on turn type), ADR-025 (provider abstraction — Pydantic AI handles Anthropic and Ollama via same interface).
