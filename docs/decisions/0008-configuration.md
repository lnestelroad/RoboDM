---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Layered Configuration via Pydantic Settings

## Context and Problem Statement

The ttrpg-agent system comprises four agents, an ingestion pipeline, a CLI layer, and shared infrastructure (Qdrant, SQLite, Obsidian, Ollama, Anthropic API). Each component requires configuration — API keys, vault paths, model strings, temperature values, save intervals, Qdrant URLs, and more. Some configuration is global and shared across all components (API keys, infrastructure URLs, vault root path). Some configuration is per-agent and varies between them (model string, temperature, max tokens). Some configuration is per-campaign and lives in the campaign config YAML (active supplements, lethality dial, mentor mode defaults). How should configuration be structured, validated, and accessed across the entire system in a way that is type-safe, environment-aware, and easy to manage for a solo developer?

## Decision Drivers

* API keys and sensitive values must never be hardcoded — must be sourced from environment variables or a gitignored .env file
* Global infrastructure settings (Qdrant URL, Obsidian vault path, SQLite path) must be shared across all agents without duplication
* Per-agent settings (model string, temperature, max tokens) must be independently configurable without affecting other agents
* Per-campaign settings (active supplements, lethality, mentor mode) live in campaign config YAML and are loaded at session start — distinct from infrastructure config
* All configuration must be typed and validated at startup — misconfiguration should fail fast with a clear error, not silently produce wrong behavior at runtime
* Configuration must integrate naturally with the Pydantic ecosystem already used throughout the project
* A solo developer managing this project long-term needs configuration to be readable and self-documenting

## Considered Options

* Pydantic Settings with layered global and per-agent models
* Single flat settings file (YAML or TOML) loaded manually
* Environment variables only — twelve-factor app style
* Per-agent config files — one YAML per agent

## Decision Outcome

Chosen option: "Pydantic Settings with layered global and per-agent models", because it integrates natively with the Pydantic ecosystem, provides type validation at startup, supports environment variable sourcing with .env file fallback, and the layered model pattern allows per-agent overrides without duplicating global settings. It is the most natural configuration approach for a Pydantic AI project.

### Consequences

* Good, because all configuration is typed and validated at startup — misconfiguration fails fast with a clear Pydantic ValidationError
* Good, because API keys sourced from environment variables or .env file — never hardcoded, gitignored by default
* Good, because global settings defined once and inherited by all per-agent settings models — no duplication of Qdrant URL, vault path, etc.
* Good, because per-agent model strings and temperatures are independently configurable — Oracle can use Haiku while Play uses Sonnet without any shared compromise
* Good, because Pydantic Settings supports multiple sources (environment variables, .env file, defaults) with clear precedence — easy to override for development or testing
* Good, because settings models are self-documenting — field names, types, and defaults describe the configuration surface clearly
* Bad, because per-campaign settings (campaign config YAML) are a separate loading mechanism — two configuration systems exist in parallel (Pydantic Settings for infrastructure, YAML for campaign)
* Neutral, because .env file must be manually created from .env.example — standard developer onboarding step, not a significant burden

### Confirmation

A `GlobalSettings` Pydantic Settings model is defined as the base class. Per-agent settings models (`PlayAgentSettings`, `OracleAgentSettings`, `MentorAgentSettings`, `PrepAgentSettings`) inherit from `GlobalSettings` and add or override agent-specific fields. All settings models use `model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")`. An `.env.example` file is committed to the repository with all required fields documented but values redacted. The `.env` file itself is gitignored.

Settings are instantiated once at CLI startup and passed through the application — never re-instantiated per request. A startup validation step runs `GlobalSettings()` before any agent or ingestion command executes, failing fast if required fields are missing or invalid.

Campaign config YAML (per-campaign settings) is loaded separately at session start by the Play agent and stored in the `GameState` Pydantic model. It is explicitly not part of the Pydantic Settings hierarchy — campaign config is runtime data, not infrastructure config.

## Pros and Cons of the Options

### Pydantic Settings with layered global and per-agent models

* Good, because native Pydantic integration — consistent with agent framework, state models, and output schemas
* Good, because typed validation at startup — misconfiguration caught immediately
* Good, because environment variable sourcing built-in — .env file support out of the box
* Good, because layered inheritance — global settings defined once, per-agent overrides clean
* Good, because self-documenting — Pydantic field definitions are readable configuration documentation
* Neutral, because two configuration systems in parallel (Pydantic Settings + campaign YAML) — manageable given their distinct roles (infrastructure vs runtime campaign data)

### Single flat settings file (YAML or TOML)

* Good, because simple — one file, one format, easy to read
* Bad, because no type validation — misconfiguration produces runtime errors rather than startup errors
* Bad, because no built-in environment variable sourcing — API keys must be handled separately
* Bad, because no inheritance model — per-agent overrides require duplication or manual merging logic
* Neutral, because YAML/TOML are readable formats but lack the self-documentation of typed Pydantic fields

### Environment variables only

* Good, because twelve-factor app style — clean separation of config from code
* Good, because no config files to manage
* Bad, because no type validation — all values are strings until manually parsed
* Bad, because no defaults — every value must be explicitly set in the environment
* Bad, because difficult to manage a large number of variables across four agents — no grouping or inheritance
* Bad, because poor developer experience for a solo project — .env file with Pydantic Settings provides the same security benefit with much better ergonomics

### Per-agent config files

* Good, because maximum isolation — each agent's config is completely independent
* Bad, because global settings (Qdrant URL, vault path, API keys) duplicated across all four files
* Bad, because no shared validation — a change to a global setting requires updating four files
* Bad, because no type validation unless each file is also parsed through a Pydantic model — equivalent complexity to the chosen option with none of the inheritance benefits

## More Information

Configuration hierarchy and precedence (highest to lowest):

```
1. Environment variables (runtime overrides)
2. .env file values
3. Per-agent settings model field defaults
4. GlobalSettings field defaults
```

Key fields in GlobalSettings:

```python
class GlobalSettings(BaseSettings):
    # Infrastructure
    qdrant_url: str = "http://localhost:6333"
    qdrant_rules_collection: str = "rules_global"
    obsidian_vault_root: Path
    sqlite_db_path: Path
    ollama_base_url: str = "http://localhost:11434"

    # API Keys
    anthropic_api_key: SecretStr | None = None

    # Default models
    default_play_narrative_model: str = "claude-sonnet-4-20250514"
    default_play_mechanical_model: str = "claude-haiku-4-5-20251001"
    default_oracle_model: str = "claude-haiku-4-5-20251001"
    default_mentor_model: str = "claude-sonnet-4-20250514"
    default_offline_model: str = "ollama/gemma4"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )
```

Per-agent override example:

```python
class OracleAgentSettings(GlobalSettings):
    temperature: float = 0.1
    max_tokens: int = 512
    max_results: int = 999  # return all matching sources

class PlayAgentSettings(GlobalSettings):
    narrative_temperature: float = 0.8
    mechanical_temperature: float = 0.2
    narrative_max_tokens: int = 2048
    mechanical_max_tokens: int = 512
    auto_save_interval: int = 5
```

The campaign config YAML is explicitly separate from this hierarchy. It is runtime campaign data (active supplements, roster, calendar, mentor mode defaults) loaded by the Play agent at session start into the GameState model. Changes to campaign config mid-campaign are made by editing the YAML directly — no settings reload required.

Related ADRs: ADR-001 (four agents — each gets its own settings subclass), ADR-002 (Pydantic AI — settings integrate with agent instantiation), ADR-003 (state management — campaign config YAML is distinct from infrastructure settings), ADR-018 (LLM selection — model strings live in settings), ADR-020 (temperature strategy — temperature values live in per-agent settings).
