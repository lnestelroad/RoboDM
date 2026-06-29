# Skaald Agent Architecture Guide

Quick reference for understanding Skaald codebase and current patterns.

## Project Status

**Current Phase**: MVP Phase 1b/1c (Single Hybrid Agent)

**Skaald** is a personal TTRPG companion with four planned modes: Oracle (at-table lookup), Session Recorder (session logging), Solo Play (AI DM), and Mentor (coaching). **Currently implemented**: One unified agent serving both Oracle and Session Recorder functions.

**Entry point**: CLI via `skaald` command (cyclopts, `src/skaald/main.py`).
**Current Implementation**: Single pydantic-ai agent served via FastAPI+uvicorn on port 8081.
**Architecture**: README.md describes full design vision. This guide documents **actual current implementation**, not planned architecture.

---

## Campaign System

Campaigns stored as YAML in `campaigns/{slug}/config.yaml` (not loaded from SQL/DB).

```bash
# Load campaign at startup
import yaml
from skaald.configs import CampaignConfigs

with open("campaigns/dragon-slayers/config.yaml") as f:
    data = yaml.safe_load(f)
config = CampaignConfigs(**data)

# Or use interactive creation
from skaald.configs import CampaignConfigs
config = CampaignConfigs.new_campaign()
```

**Config fields**: `CampaignConfigs` model in `src/skaald/configs.py`. Key fields:
- Metadata: campaign_id, campaign_name, party_name, status, created_date
- Narrative: setting, tone, game_system, edition, active_supplements, house_rules
- In-Game Time: campaign_start_date, current_ingame_date_year/month/day, time_scale
- Vault: obsidian_vault (default: "TTRPG")

**Note**: Simplified path config (no granular folder paths yet). Obsidian vault structure assumed standard:
- `1. The Party/{party_name}/` - party notes
- `2. Session Journals/{campaign_name}/` - session logs
- `2. Mechanics/` - shared rules (read-only)
- `1. World Almanac/` - shared world (read-only)

---

## Obsidian Vault Integration

**Requirement**: Obsidian app must be installed + CLI enabled in Obsidian settings.

**Vault Structure**:
```
TTRPGVault/
├── 1. The Party/
│   ├── The A-Men/              # party notes (party_name from config)
│   └── Other Party/
├── 2. Session Journals/
│   ├── The Domain of Austerus/ # session logs (campaign_name from config)
│   └── Other Campaign/
├── 2. Mechanics/               # shared rules (read-only)
│   ├── NPCs/
│   ├── Items/
│   └── Spells/
├── 1. World Almanac/           # shared world (read-only)
└── z_Templates/
```

**Tools**: `src/skaald/tools/obsidian.py` provides these operations:
- `read_note(vault, file)` — reads by wikilink name (e.g., "Austerus"), returns content + links
- `create_note(vault, content, path)` — create new file with path (e.g., "2. Session Journals/Campaign/Log.md")
- `update_note(vault, path, new_content)` — overwrite file at path
- `search_obsidian(vault, query, folder, limit)` — search in folder (e.g., "2. Mechanics/NPCs")
- `resolve_note_links(vault, file, max_depth)` — read file + resolve links recursively
- `get_note_property(vault, file, property_name)` — read frontmatter value
- `note_exists(vault, path)`, `folder_exists(vault, folder)` — check existence
- `get_templates(vault)`, `get_files(vault, folder, ext)` — list operations

**Path format**: All file paths are relative to vault root with .md suffix (e.g., "2. Session Journals/Domain/Session 1.md").
Folder paths have no .md suffix (e.g., "2. Mechanics/NPCs").

**Vault name source**: `campaign_config.obsidian_vault` (e.g., "TTRPGVault"). Agents receive this via DI.

---

## Agent Architecture

Current implementation uses a single unified agent pattern:

1. **DI Container** (`src/skaald/models.py`):
   ```python
   class AgentConfig(BaseModel):
       vectordb_client: QdrantClient
       obsidian_client: ObsidianClient
       campaign_config: CampaignConfigs
   ```
   - Injected into tools via `ctx: RunContext[AgentConfig]`
   - No session accumulator yet (planned for Recorder enhancements)

2. **Agent Creation** (`src/skaald/main.py`):
   ```python
   # Unified agent for Oracle + Session Recording
   agent = Agent(
       model=model_client,
       deps_type=AgentConfig,
       tools=[retrieve_context, *obsidian_toolset, duckduckgo_search, web_fetch],
       capabilities=[SkillsCapability(...)],
   )
   # Served via agent.to_web() on FastAPI
   ```

3. **Model Selection** (`src/skaald/main.py` --model flag):
   - Default: `ollama:gemma4:e4b` (Ollama model string)
   - Accepts any Pydantic AI model identifier
   - For Claude: pass `--model claude` (requires ANTHROPIC_API_KEY env var)

4. **System Prompt**: `src/skaald/system_prompt.md` (unified, not per-agent)
   - Loaded at startup
   - Campaign context injected via string replacement
   - Describes both Oracle lookup and Session Recording workflows

---

## CLI Commands

**Unified Oracle + Recorder agent**:
```bash
skaald campaigns/dragon-slayers/config.yaml
# Starts FastAPI on :8081 (default)
# Serves both lookup and session recording functions
```

**With options**:
```bash
skaald campaigns/domain-of-austerus/config.yaml --host 0.0.0.0 --port 9000 --model claude
```

**Behavior**:
- Exit on error (failed campaign load, missing Obsidian vault, etc.)
- Print startup banner with campaign name + model type
- Run indefinitely until Ctrl+C

---

## Key Modules

| Module | Purpose |
|--------|---------|
| `main.py` | CLI entry point, agent creation, FastAPI server startup |
| `configs.py` | `CampaignConfigs` pydantic model for campaign YAML |
| `models.py` | `AgentConfig` (DI container), `ToolResponse`, data models |
| `system_prompt.md` | Unified system prompt for agent (Oracle + Recorder) |
| `tools/obsidian.py` | 11 Obsidian vault tools (read, write, search, resolve links) |
| `tools/rag.py` | Vector DB (Qdrant) retrieval with `retrieve_context` tool |
| `tools/embedder.py` | Embedding helper for ingestion/indexing |
| `tools/timing.py` | `@timed_tool` decorator for profiling tool execution |

---

## Qdrant Vector Database

**Singleton pattern**: `src/skaald/tools/rag.py` manages global `QdrantClient`.
- Initialized once at app startup (host=localhost, port=6333).
- Shared across all agents in same process.

**Collections**:
- `rules_global` — shared across all campaigns (OSE rules, spells, etc.)
- `{campaign_id}_knowledge` — per-campaign embeddings (discovery logs, NPC notes)

**Usage**: RAG tools query vector DB via `retrieve_context` tool (injected into agents).

---

## Common Gotchas

1. **Campaign YAML format**: Must use plain paths (strings), not Python pathlib objects. Old YAML with `!!python/object/apply:pathlib.PosixPath` tags will fail `yaml.safe_load()`.

2. **Obsidian CLI unavailable**: If `obsidian` command not found or vault name invalid, tools raise `ObsidianCLIError`. Agents should gracefully degrade.

3. **Vault name field**: Use `obsidian_vault` (e.g., "TTRPGVault") not `vault_root`. This is passed to Obsidian CLI.

4. **Prompt injection**: Campaign context (name, tone, etc.) is injected into agent prompts at startup time via string replacement in `system_prompt.md`. This allows campaigns to have different tones without duplicating agent definitions.

5. **Type hints on tools**: When creating pydantic-ai Tool instances with `takes_ctx=True`, function signature must match `ctx: RunContext[CorrectConfigType]`. Mismatches will type-check but may fail at runtime.

---

## Testing

No test suite yet (pytest available but unused). Preferred approach:
- Manual CLI testing: `skaald campaigns/test-campaign/config.yaml --model ollama`
- Check vault writes via Obsidian UI
- Verify session logs written to correct folder

---

## Debugging Tips

**Enable debug output**:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

**Check campaign load**:
```python
import yaml
from skaald.configs import CampaignConfigs
with open("campaigns/domain-of-austerus/config.yaml") as f:
    data = yaml.safe_load(f)
config = CampaignConfigs(**data)
print(f"Campaign: {config.campaign_name}, Vault: {config.obsidian_vault}")
```

**Test Obsidian CLI directly**:
```bash
obsidian vault=TTRPGVault files ext=md limit=5
obsidian vault=TTRPGVault read file="Austerus"
```

**Check model availability**:
```bash
skaald campaigns/domain-of-austerus/config.yaml --model claude --port 9000
# Verify model loads by checking startup output
```

---

## Adding New Agents

Current MVP has one unified agent. To add new agents (Play, Mentor, etc.):

1. Create folder: `src/skaald/agents/{name}/`
2. Create prompt template: `{name}/prompt.md` with placeholders for campaign context
3. Refactor main.py to support multiple agents:
   - Create agent factory functions (currently inline in main.py)
   - Add CLI subcommand per agent type
4. Create agent definition with required tools:
   - Use `pydantic_ai.Agent` with `deps_type=AgentConfig`
   - Inject tools via tools= parameter
   - Add SkillsCapability if custom skills needed
5. Serve via FastAPI app created from `agent.to_web()`

---

## See Also

- **README.md** — Full architectural design (C4, RAG tiers, agent definitions, roadmap)
- **src/skaald/system_prompt.md** — Unified agent system prompt (Oracle + Recorder)
- **campaigns/domain-of-austerus/config.yaml** — Example campaign config
- **Obsidian CLI docs** — https://obsidian.md/help/cli
