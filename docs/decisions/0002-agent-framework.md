---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Pydantic AI as Agent Framework

## Context and Problem Statement

The ttrpg-agent system requires an agent framework that can support multiple LLM providers (swappable at runtime), typed dependency injection for game state, structured output models, and tool definitions shared across agents. The framework must integrate naturally with the Pydantic ecosystem already used throughout the project for state models, settings, and output schemas.

## Decision Drivers

* Multi-provider LLM support required — Anthropic and Ollama at minimum
* Game state must be typed and validated — Pydantic models are the natural choice
* Dependency injection pattern needed to pass GameState into agents cleanly
* Tool definitions must be shareable across multiple agents without duplication
* Structured output (Pydantic result types) required for Obsidian template population
* Framework must support both streaming (SSE) and non-streaming (REST) response modes

## Considered Options

* Pydantic AI
* LangChain / LangGraph
* LlamaIndex
* Custom agent loop built directly on provider SDKs

## Decision Outcome

Chosen option: "Pydantic AI", because it is purpose-built for Pydantic-native workflows, provides first-class multi-provider support, typed dependency injection, and structured output as core features rather than add-ons. It shares the same type annotation philosophy as the rest of the project.

### Consequences

* Good, because model swapping requires changing a single string in config
* Good, because GameState Pydantic model injects naturally as agent deps
* Good, because result types are validated Pydantic models — Obsidian template population is type-safe
* Good, because tools are plain Python functions with type annotations — easy to share across agents
* Good, because supports Anthropic, OpenAI, Google, Ollama out of the box
* Neutral, because Pydantic AI is newer than LangChain — smaller community and fewer cookbook examples
* Bad, because less tooling ecosystem compared to LangChain for complex agentic workflows

### Confirmation

All four agents are instantiated as `pydantic_ai.Agent` objects. No direct provider SDK calls appear in agent code — all LLM interaction goes through Pydantic AI's abstraction. GameState is passed via the `deps` parameter, never as a system prompt string. Result types are `BaseModel` subclasses.

## Pros and Cons of the Options

### Pydantic AI

* Good, because Pydantic-native throughout — consistent with the rest of the codebase
* Good, because multi-provider support is a first-class feature
* Good, because typed deps injection is built-in, not bolted on
* Neutral, because newer framework with smaller community than LangChain

### LangChain / LangGraph

* Good, because large ecosystem and extensive documentation
* Good, because mature, battle-tested in production
* Bad, because heavy abstraction overhead for a focused single-user project
* Bad, because Pydantic integration is present but not native
* Bad, because significantly more boilerplate for typed state management

### LlamaIndex

* Good, because strong RAG-focused tooling
* Bad, because less suited to the stateful agent loop required by Play agent
* Bad, because multi-provider agent support less mature than Pydantic AI

### Custom agent loop

* Good, because maximum control and zero framework overhead
* Bad, because requires reimplementing retry logic, streaming, tool calling normalization
* Bad, because multi-provider abstraction is significant work to build correctly

## More Information

Pydantic AI's model abstraction is the foundation for ADR-025 (provider abstraction). Its dependency injection system is the mechanism by which GameState (ADR-003) is passed to agents. Its result type system drives Obsidian template population (ADR-007).
