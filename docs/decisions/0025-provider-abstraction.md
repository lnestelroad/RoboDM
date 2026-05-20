---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# LLM Provider Abstraction — Pydantic AI Built-In Only, Anthropic API and Ollama Exclusively

## Context and Problem Statement

The ttrpg-agent system uses multiple LLM providers — Anthropic API for primary play and mentor operations, Ollama for offline fallback and embedding. Different LLM providers have real technical differences: distinct tool calling APIs, different streaming behaviors, varying context window sizes, and different response schemas. A custom provider abstraction layer could normalize these differences behind a unified interface, enabling seamless swapping between any provider. However, building and maintaining a custom abstraction layer is significant engineering work, and the system has explicitly constrained its provider scope to Anthropic API and Ollama only. Pydantic AI already provides multi-provider support as a first-class feature. How deep should the provider abstraction go — Pydantic AI's built-in support only, or a custom adapter layer on top?

## Decision Drivers

* The player will use Anthropic API and Ollama exclusively — no other providers are in scope now or anticipated in the near future
* Pydantic AI provides built-in provider abstraction for Anthropic, Ollama, OpenAI, Google, and others — model swapping requires changing a single model string
* Custom abstraction layers are engineering overhead for a solo personal project — complexity must be justified by concrete requirements
* Provider differences that Pydantic AI does not abstract (context window sizes, tool calling reliability) are either not relevant for the two chosen providers or can be handled with simple settings fields
* The two chosen providers (Anthropic API and Ollama) are both well-supported by Pydantic AI with no known compatibility issues for the tool calling patterns used in this system
* Gemma4 and GPT-4o-oss via Ollama are the specific offline models — both support function/tool calling adequately for the agent tool patterns used
* Over-abstraction creates maintenance burden without benefit — the abstraction is only valuable if multiple providers with meaningful differences are actually used
* The system must remain understandable and maintainable by a single developer over a long project lifetime

## Decision Drivers for Keeping It Simple

* ADR-002 already chose Pydantic AI specifically for its multi-provider abstraction — building a custom layer on top would duplicate what the framework already provides
* The only provider-specific behavior that genuinely matters is offline mode switching — handled by a simple model string override in settings, not a custom adapter
* Context window size differences between Anthropic and Ollama models are handled by the compaction strategy (OpenCode-style rolling summary) — not by a provider adapter
* Tool calling reliability differences between frontier API models and local Ollama models are handled by the turn classifier (ADR-021) routing complex turns to API models — not by a custom adapter

## Considered Options

* Pydantic AI built-in abstraction only — model string in settings, Pydantic AI handles the rest
* Thin provider adapter layer — custom classes normalizing the two providers behind a shared interface
* Full provider adapter layer — formal interface with multiple implementations, runtime provider selection
* Capability flags per provider — provider declares capabilities in config, agent code branches on flags

## Decision Outcome

Chosen option: "Pydantic AI built-in abstraction only", because Pydantic AI already provides the abstraction needed for the two chosen providers, the additional engineering cost of a custom layer is not justified for a two-provider personal project, and the specific provider differences that exist between Anthropic and Ollama are adequately handled by existing decisions (compaction for context window, turn classifier for capability routing). The simplest solution that meets the actual requirements is the correct one.

### Consequences

* Good, because zero custom abstraction code to write, test, or maintain
* Good, because Pydantic AI's provider support is actively maintained — updates to Anthropic and Ollama APIs are handled by the framework, not custom code
* Good, because provider switching is a single model string change in settings — the simplest possible interface
* Good, because the codebase remains understandable by a single developer returning after months away
* Good, because offline mode is a simple settings override, not a runtime adapter swap
* Bad, because adding a third provider in the future (e.g. Google Gemini) requires verifying Pydantic AI support rather than implementing a custom adapter — minor friction, acceptable given the explicit two-provider scope
* Bad, because if Pydantic AI drops support for Ollama or Anthropic, migration requires updating Pydantic AI or finding an alternative framework — low probability risk
* Neutral, because Pydantic AI's abstraction does not fully hide all provider differences — tool calling schemas differ slightly between providers, but Pydantic AI normalizes these for the two chosen providers

### Confirmation

No custom provider adapter classes exist in the codebase. No provider interface or protocol is defined. Agent definitions reference model strings directly from settings — the provider is implicit in the model string format:

```python
# Anthropic models — prefix implicit in model string format
play_narrative_model = "claude-sonnet-4-20250514"
play_mechanical_model = "claude-haiku-4-5-20251001"

# Ollama models — prefix explicit in model string
play_offline_model = "ollama:gemma4"
oracle_offline_model = "ollama:gemma4"
```

Pydantic AI identifies the provider from the model string prefix and routes to the appropriate provider SDK internally. No agent code inspects the provider — agents are provider-agnostic by construction.

Offline mode implementation — a settings override, not an adapter:

```python
def get_play_narrative_model(settings: PlayAgentSettings) -> str:
    if settings.offline_mode:
        return settings.default_offline_model  # "ollama:gemma4"
    return settings.default_play_narrative_model  # "claude-sonnet-4-20250514"
```

This function is the complete extent of provider switching logic. It lives in the settings layer, not the agent layer. The agent receives a model string and is unaware of which provider it represents.

Provider-specific behaviors and how they are handled without a custom adapter:

```
Context window size differences
  Anthropic Sonnet 4.6: 200k tokens
  Ollama Gemma4:        varies by quantization, typically 8k-32k

  Handled by: OpenCode-style compaction strategy in Play agent
  The compaction threshold is set conservatively enough to work
  within Ollama's smaller context window
  No provider-specific branching required

Tool calling reliability
  Anthropic models: highly reliable tool calling
  Ollama models: adequate for simple tool patterns, less reliable
                 for complex multi-tool interactions

  Handled by: turn classifier (ADR-021) routes complex narrative
  and hybrid turns to API models (Sonnet) when online
  Offline mode accepts lower tool calling reliability as a
  known tradeoff of local operation

Streaming behavior differences
  Handled by: Pydantic AI normalizes streaming across providers
  No custom handling required

Response schema differences
  Handled by: Pydantic AI normalizes response parsing across
  providers via result_type Pydantic models
  No custom handling required
```

The decision to keep Pydantic AI as the sole abstraction layer should be revisited if:
* A third provider with meaningfully different behavior is added
* Pydantic AI's Ollama support proves inadequate for the tool patterns used
* Context window or tool calling differences between providers produce observable bugs during Phase 1c testing

## Pros and Cons of the Options

### Pydantic AI built-in abstraction only (chosen)

* Good, because zero custom code — nothing to write, test, or maintain
* Good, because actively maintained by Pydantic AI team — provider API changes handled upstream
* Good, because provider switching is a model string — understandable by any developer
* Good, because appropriate for a two-provider personal project
* Neutral, because future provider additions require Pydantic AI support — acceptable constraint given explicit scope

### Thin provider adapter layer

* Good, because slightly more explicit than relying entirely on Pydantic AI's abstraction
* Bad, because custom code that duplicates what Pydantic AI already provides
* Bad, because maintenance burden without benefit for a two-provider scope
* Bad, because increases codebase complexity for a solo long-term project
* Bad, because the "thin" adapter grows over time as edge cases are discovered

### Full provider adapter layer

* Good, because maximum flexibility — any provider can be added with a new adapter implementation
* Good, because formal interface makes provider contract explicit
* Bad, because significant engineering investment not justified by two-provider scope
* Bad, because formal interface adds abstraction complexity that obscures simple model string swapping
* Bad, because over-engineered for a personal project — appropriate for a multi-team production system

### Capability flags per provider

* Good, because makes provider differences explicit and inspectable
* Bad, because agent code must branch on capability flags — providers leak into agent logic
* Bad, because capability flags require maintenance as provider capabilities evolve
* Bad, because the actual capability differences between Anthropic and Ollama are already handled by existing decisions — flags would encode behaviors that are already managed elsewhere
* Bad, because adds configuration complexity without simplifying agent code

## More Information

Pydantic AI provider support status for the two chosen providers as of the decision date:

```
Anthropic API
  Status: First-class supported provider
  Model strings: claude-* prefix
  Tool calling: Full support — Anthropic's tool_use API
  Streaming: Full support — Anthropic's streaming API
  Result types: Full support — Pydantic model validation

Ollama
  Status: Supported provider
  Model strings: ollama:model-name format
  Tool calling: Supported — delegates to model capability
  Streaming: Supported
  Result types: Supported — Pydantic model validation
  Note: Tool calling quality depends on the specific model
        (Gemma4 and GPT-4o-oss both support tool calling adequately)
```

The explicit two-provider constraint is documented here so future maintainers (or future-you) understand why no custom abstraction exists. If the scope expands to include Google Gemini, OpenAI API, or Groq, evaluate whether Pydantic AI's built-in support is sufficient before adding custom abstraction. Pydantic AI supports all major providers — custom abstraction is unlikely to be needed even with scope expansion.

Model string format reference for settings configuration:

```
Anthropic API models:
  claude-sonnet-4-20250514        (Sonnet 4.6 — narrative/mentor/prep)
  claude-haiku-4-5-20251001       (Haiku 4.5 — oracle/mechanical)

Ollama models:
  ollama:gemma4                   (primary offline model)
  ollama:gpt-4o-oss               (secondary offline — higher capability)
  ollama:nomic-embed-text         (embedding only — not used as LLM)
```

The nomic-embed-text model string is included for completeness — it is called via the Ollama embeddings API directly, not via Pydantic AI's agent interface. Embedding calls bypass Pydantic AI entirely and go directly to the Ollama HTTP API (ADR-024).

This is the final ADR in the initial set. The complete ADR registry covers ADR-001 through ADR-025 and represents all major architectural decisions made during the design phase. New decisions made during implementation should be documented as ADR-026 onwards following the same template.

Related ADRs: ADR-002 (Pydantic AI — the framework whose built-in abstraction this ADR relies on), ADR-008 (configuration — model strings and offline mode flag live in per-agent settings), ADR-018 (LLM selection — model assignments that this abstraction enables to be swapped via settings), ADR-021 (turn complexity routing — handles Ollama tool calling reliability differences without provider-specific code), ADR-024 (embedding model — Ollama used for embeddings via direct HTTP API, bypassing Pydantic AI).
