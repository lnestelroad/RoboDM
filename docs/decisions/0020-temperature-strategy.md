---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Temperature Strategy — Per-Agent and Per-Turn-Type Temperature Values

## Context and Problem Statement

The ttrpg-agent system's four agents produce fundamentally different types of output — atmospheric narrative prose, terse reference tables, nuanced craft feedback, and structured creative content. LLM temperature controls the randomness of model output: low temperature produces consistent, deterministic, precise output while high temperature produces varied, creative, surprising output. A single temperature value applied across all agents and all turn types would force a compromise — either too deterministic for narrative generation (producing repetitive, flat descriptions) or too random for mechanical adjudication (producing inconsistent rules applications and arithmetic errors). How should temperature be configured across the system to optimize each agent and turn type for its specific output requirements?

## Decision Drivers

* Play agent narrative output must be varied and atmospheric — repeated scene descriptions must feel fresh across many sessions
* Play agent mechanical output must be consistent and accurate — combat math, XP calculation, and state updates must be deterministic
* Oracle agent output must be near-deterministic — the same query should return the same references, formatting must be consistent
* Mentor agent output must balance analytical precision with warm, human-feeling communication
* Prep agent output must maximize creative variety — different generation runs for the same prompt should produce meaningfully different content
* Temperature interacts directly with ADR-021 (turn complexity routing) — the Play agent uses two temperatures for two turn types
* Temperature values must be configurable in per-agent settings — never hardcoded in agent definitions
* Offline local models (Gemma4, GPT-4o-oss) may require different temperature calibration than API models — the settings system must accommodate this

## Considered Options

* Single temperature for all agents and turn types
* Per-agent temperature with no per-turn-type variation
* Per-agent temperature with per-turn-type variation for the Play agent
* Dynamic temperature — agent adjusts temperature based on detected output requirements each turn

## Decision Outcome

Chosen option: "Per-agent temperature with per-turn-type variation for the Play agent", because the Play agent is the only agent with two genuinely distinct output modes (narrative creativity vs mechanical precision) that require different temperatures. The other three agents have consistent output requirements within their scope. Per-turn-type variation for Play is implemented via ADR-021's turn classifier routing to two different model configurations, not by dynamically adjusting a single agent's temperature mid-session.

### Consequences

* Good, because Play narrative turns produce varied, atmospheric descriptions — sessions feel fresh rather than repetitive
* Good, because Play mechanical turns produce consistent, accurate state updates and combat math
* Good, because Oracle queries return consistent, precisely formatted references — the same query reliably returns the same result
* Good, because Mentor feedback balances analytical accuracy with warm communication
* Good, because Prep agent generates maximally varied creative content — each generation run produces fresh material
* Good, because all temperature values are in per-agent settings — adjustable without code changes during Phase 1 tuning
* Bad, because per-turn-type temperature variation for Play requires the turn classifier (ADR-021) to be implemented correctly — temperature benefit depends on accurate classification
* Neutral, because temperature values defined here are starting points — empirical tuning during Phase 1c testing will likely produce small adjustments

### Confirmation

Temperature values defined in per-agent settings (ADR-008):

```
PlayAgentSettings
  narrative_temperature: float = 0.8
  mechanical_temperature: float = 0.2
  offline_narrative_temperature: float = 0.7   # local models often need slight reduction
  offline_mechanical_temperature: float = 0.1

OracleAgentSettings
  temperature: float = 0.1
  offline_temperature: float = 0.1             # same — precision requirement unchanged

MentorAgentSettings
  temperature: float = 0.5
  offline_temperature: float = 0.4             # slight reduction for local model consistency

PrepAgentSettings
  temperature: float = 0.9
  offline_temperature: float = 0.8             # local models benefit from slight reduction
```

Temperature is passed to the Pydantic AI agent at instantiation time via model settings — it is a property of the model configuration, not the agent definition itself. When the Play agent's turn classifier routes to the narrative model, it uses `narrative_temperature`. When routing to the mechanical model, it uses `mechanical_temperature`. These are two distinct model configurations within the same Play agent, not temperature changes applied dynamically to one configuration.

Tuning guidance for Phase 1c testing:
* If Play narrative output feels repetitive or flat → increase `narrative_temperature` toward 0.9
* If Play narrative output feels incoherent or loses OSE aesthetic → decrease toward 0.7
* If Play mechanical output produces occasional arithmetic errors → decrease `mechanical_temperature` toward 0.1
* If Oracle output formatting varies between identical queries → decrease `temperature` toward 0.05
* If Mentor feedback feels clinical or robotic → increase `mentor_temperature` toward 0.6
* If Mentor feedback feels unfocused → decrease toward 0.4

## Pros and Cons of the Options

### Single temperature for all agents and turn types

* Good, because simplest configuration — one value to manage
* Bad, because forces a compromise that serves no agent optimally
* Bad, because narrative output at low temperature is repetitive and flat across long sessions
* Bad, because mechanical output at high temperature produces inconsistent arithmetic and rules applications
* Bad, because Oracle formatting at high temperature varies between identical queries — undermines reliability

### Per-agent temperature with no per-turn-type variation

* Good, because one temperature per agent — straightforward configuration
* Good, because each agent optimized for its primary output type
* Bad, because Play agent has two genuinely distinct output modes that require different temperatures
* Bad, because a single Play agent temperature must compromise between narrative creativity (wants 0.8) and mechanical precision (wants 0.2)
* Neutral, because acceptable for agents with homogeneous output requirements (Oracle, Mentor, Prep)

### Per-agent temperature with per-turn-type variation for Play agent (chosen)

* Good, because Play agent narrative turns get high temperature — varied, atmospheric output
* Good, because Play agent mechanical turns get low temperature — consistent, accurate output
* Good, because Oracle, Mentor, Prep retain single temperatures appropriate to their homogeneous output
* Good, because implemented naturally via ADR-021's turn classifier routing to two model configurations
* Neutral, because depends on ADR-021 turn classifier accuracy — misclassified turns get wrong temperature

### Dynamic temperature — agent adjusts per turn

* Good, because theoretically optimal — temperature perfectly matched to each turn's requirements
* Bad, because requires the agent to assess its own output requirements before generating — adds latency and complexity
* Bad, because temperature adjustment within a single agent turn is not straightforward in Pydantic AI
* Bad, because over-engineered for the actual requirement — two discrete temperature values (narrative and mechanical) cover the full range of Play agent output needs
* Bad, because dynamic adjustment introduces unpredictability that makes debugging temperature-related output quality issues much harder

## More Information

Temperature and its relationship to output quality for each agent:

```
Play Agent — Narrative Turns (0.8)
  What high temperature produces:
    Varied scene descriptions — the same dungeon corridor described
    differently on entry vs. re-entry
    Surprising NPC dialogue that feels spontaneous
    Atmospheric details that feel discovered rather than generated
    Old school Appendix N aesthetic that doesn't become formulaic

  What it risks:
    Occasional drift from OSE aesthetic — mitigated by strong persona
    in system prompt and RAG context grounding
    Minor narrative inconsistencies across very long sessions —
    mitigated by session history and GameState injection

Play Agent — Mechanical Turns (0.2)
  What low temperature produces:
    Consistent THAC0 calculations across identical situations
    Reliable structured output for GameState updates
    Deterministic morale check adjudication
    Accurate XP calculation matching OSE RAW tables

  What it risks:
    Mechanical narration of combat outcomes — mitigated by the
    turn classifier routing actual dramatic moments to narrative
    turns rather than mechanical turns

Oracle Agent (0.1)
  What near-zero temperature produces:
    Identical formatting for identical queries — player builds
    mental model of Oracle output structure
    Reliable page number extraction from retrieved context
    Consistent tier label application

  What it risks:
    Extremely formulaic output — acceptable and desirable for
    a reference tool that should feel like a lookup, not a
    conversation

Mentor Agent (0.5)
  What balanced temperature produces:
    Analytical observations grounded in session log specifics
    Warm but not effusive encouragement
    Focused craft points that don't meander
    Reflection questions that feel thoughtful rather than generic

  What it risks:
    Occasional slight variation in debrief structure — acceptable
    given the goal is authentic feedback, not templated output

Prep Agent (0.9)
  What high temperature produces:
    NPC concepts that feel surprising and memorable
    Location descriptions with unexpected details
    Encounter hooks that subvert genre expectations
    Content that doesn't feel like it came from the same generator
    each time

  What it risks:
    Content that occasionally drifts from OSE aesthetic — mitigated
    by strong persona and campaign context injection
    Structural inconsistency in generated templates — mitigated by
    explicit output format instructions in system prompt
```

The offline temperature adjustments (slightly lower than API temperatures) reflect an empirical observation that local models often benefit from lower temperature to maintain coherence — they have less capacity to produce varied output while maintaining quality at high temperatures. These values should be tuned during offline testing in Phase 1c.

Related ADRs: ADR-008 (configuration — temperature values live in per-agent settings), ADR-018 (LLM selection — temperature rationale summarized alongside model selection), ADR-019 (prompt architecture — structured reasoning pattern at low temperature prevents mechanical errors), ADR-021 (turn complexity routing — the mechanism that routes Play agent turns to the correct temperature configuration).
