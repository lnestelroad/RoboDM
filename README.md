# Skaald

![Skaald](./docs/Skaald.png)

Personal AI-powered TTRPG companion for at-table lookup and session recording. Built on Pydantic AI, Obsidian, and Qdrant.

---

## What It Does

Skaald is a single unified agent that serves two purposes:

1. **Oracle Mode** — Real-time rule lookups across your PDF library, formatted for quick at-table reference
2. **Session Recording Mode** — Captures raw session notes and synthesizes them into structured Obsidian logs

The agent runs on FastAPI and communicates via HTTP. Both modes use the same underlying agent, campaign context, and toolset.

**Current Status**: MVP Phase 1b/1c (single unified agent)

---

## Quick Start

### Prerequisites

- Python 3.10+
- Ollama or Anthropic API key (for LLM)
- Obsidian app with CLI enabled (for vault access)
- Qdrant running locally (port 6333)

### Installation

```bash
git clone <repo>
cd skaald
pip install -e .
```

### Run

```bash
skaald campaigns/domain-of-austerus/config.yaml --model ollama:gemma4:e4b
# Starts FastAPI on http://localhost:8081
```

**Options**:

- `--host 0.0.0.0` — Listen on all interfaces (default: 127.0.0.1)
- `--port 9000` — Custom port (default: 8081)
- `--model claude` — Use Anthropic Claude (requires ANTHROPIC_API_KEY env var)
- `--model ollama:gemma4:e4b` — Custom Ollama model (default)

### Try It

```bash
# Send a rule question
curl http://localhost:8081/run \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{
      "role": "user",
      "content": "What is the AC of plate armor?"
    }]
  }'

# Capture a session event
curl http://localhost:8081/run \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{
      "role": "user",
      "content": "The party met a grizzled dwarf named Thorin in the tavern"
    }]
  }'
```

---

## How It Works

### Agent Loop

```
User Input (rule question or session note)
  ↓
Agent receives via HTTP
  ↓
Retrieve relevant context (Qdrant vector search)
  ↓
Obsidian note search (if campaign-scoped)
  ↓
Format response with sources and context
  ↓
Return via HTTP (formatted for quick reading)
```

### Campaign Context

Every session starts with:

1. Load campaign config (YAML)
2. Inject campaign context into agent prompt
3. Connect to Obsidian vault
4. Connect to Qdrant vector database

The agent knows:

- Campaign name, tone, setting
- Current in-game date
- Active characters
- Party name
- Game system (OSE Advanced)

---

## Architecture

### Components

```
┌─────────────────────────────────────────────┐
│         Skaald FastAPI Server               │
│                                             │
│  ┌─────────────────────────────────────┐    │
│  │  Pydantic AI Unified Agent          │    │
│  │  - Oracle (rule lookup)             │    │
│  │  - Session Recorder (note capture)  │    │
│  └─────────────────────────────────────┘    │
│                                             │
│  Tools:                                     │
│  - retrieve_context (Qdrant)                │
│  - 11 Obsidian tools (read/write/search)    │
│  - web_fetch, duckduckgo_search             │
│  - Agent Skills (from ~/.agents/skills/)    │
│                                             │
└─────────────────────────────────────────────┘
          │                  │
          ↓                  ↓
    ┌──────────┐      ┌────────────┐
    │ Qdrant   │      │ Obsidian   │
    │(vector DB)      │(vault R/W) │
    └──────────┘      └────────────┘
```

### Key Files

| File | Purpose |
| ------ | --------- |
| `main.py` | CLI entry point, FastAPI + Uvicorn setup |
| `configs.py` | `CampaignConfigs` model (YAML schema) |
| `models.py` | `AgentConfig` (DI), `ToolResponse`, data models |
| `system_prompt.md` | Unified agent system prompt (Oracle + Recorder) |
| `tools/obsidian.py` | 11 Obsidian vault tools |
| `tools/rag.py` | Qdrant vector retrieval (`retrieve_context` tool) |
| `tools/embedder.py` | Embedding helper for ingestion |
| `tools/timing.py` | Tool execution profiling decorator |

---

## Campaign Configuration

Campaigns are stored as YAML files. Create one with:

```bash
skaald --help
# See example: campaigns/domain-of-austerus/config.yaml
```

### Config Example

```yaml
campaign_id: domain-of-austerus
campaign_name: The Domain of Austerus
party_name: The A-Men
status: active
created_date: 2024-01-01
setting: Old School feudal wasteland
tone: Gritty, deadly, atmospheric
game_system: OSE Advanced Fantasy
edition: 1st Print
active_supplements:
  - Carcass Crawler
  - On Downtime and Demesnes
house_rules:
  - Critical hits on natural 20 roll d12
  - Healing potions rare and precious
campaign_start_date: 2024-01-15
current_ingame_date_year: 1
current_ingame_date_month: 3
current_ingame_date_day: 12
time_scale: one_to_one
obsidian_vault: TTRPG
```

### Obsidian Vault Structure

The agent expects this standard structure in your Obsidian vault as defined here: <https://obsidianttrpgtutorials.com/Obsidian+TTRPG+Tutorials/Getting+Started/Vault+Structure>

```
TTRPG/
├── 1. The Party/
│   └── [party_name]/
│       └── character notes
├── 2. Session Journals/
│   └── [campaign_name]/
│       ├── Session 1.md
│       └── Session Log.md
├── 2. Mechanics/
│   └── shared rules (read-only to agent)
└── 1. World Almanac/
    └── shared world (read-only to agent)
```

---

## Dependency Injection

Tools receive campaign context via `AgentConfig`:

```python
class AgentConfig(BaseModel):
    vectordb_client: QdrantClient       # Qdrant connection
    obsidian_client: ObsidianClient    # Obsidian CLI wrapper
    campaign_config: CampaignConfigs    # Campaign YAML data
```

Example tool:

```python
async def retrieve_context(
    ctx: RunContext[AgentConfig],
    query: str,
    top_k: int = 3,
) -> ToolResponse[list[VectorPayload]]:
    vectordb = ctx.deps.vectordb_client
    campaign = ctx.deps.campaign_config.campaign_id
    # Query vector DB...
```

---

## Setup & Dependencies

### System Requirements

**Ollama** (for embeddings and offline LLM):

```bash
# Install Ollama from https://ollama.ai
# Pull required models
ollama pull nomic-embed-text
ollama pull gemma4:e4b
# Run in background
ollama serve
```

**Qdrant** (vector database):

```bash
# Option 1: Docker
docker run -p 6333:6333 qdrant/qdrant

# Option 2: Binary (from https://qdrant.tech/download)
./qdrant --storage-path ./storage
```

**Obsidian**:

- Install Obsidian app
- Create vault or open existing
- Enable CLI in Settings → Community Plugins → Obsidian CLI

**Python**:

```bash
pip install -e .
```

### Environment Variables

```bash
# For Claude (optional, uses Ollama by default)
export ANTHROPIC_API_KEY=sk-...

# Optional: Ollama config (defaults to http://localhost:11434/v1)
export OLLAMA_BASE_URL=http://localhost:11434/v1
```

---

## Usage Patterns

### Pattern 1: At-Table Oracle

Run the agent in one terminal, ask rule questions:

```bash
# Terminal 1
skaald campaigns/domain-of-austerus/config.yaml

# Terminal 2
curl http://localhost:8081/run -X POST \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "AC of leather armor?"}]}'
```

Response: `[TIER 1] OSE Advanced Ref Tome — p.XX, "Armor Tables"`

### Pattern 2: Session Recording

Same agent, different input style:

```bash
# During session, capture notes
curl http://localhost:8081/run -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{
      "role": "user",
      "content": "Party defeated 3 goblins. Found 50 GP and a rusty sword."
    }]
  }'
```

Agent acknowledges and accumulates notes internally.

---

## Vector Database (Qdrant)

### Collections

- **`rules_global`** — Shared across all campaigns (OSE rules, tables, spells)
- **`{campaign_id}_knowledge`** — Per-campaign embeddings (Obsidian vault notes)

### Retrieval

The `retrieve_context` tool performs hybrid search:

```
Query → Vector search (semantic) + BM25 (keyword)
      → Results merged and ranked by relevance
      → Top K chunks returned with metadata
```

Metadata includes: source title, page number, section name, tier, tags.

---

## Project Structure

```
skaald/
├── src/skaald/
│   ├── __init__.py
│   ├── main.py              # CLI + FastAPI + agent creation
│   ├── configs.py           # CampaignConfigs Pydantic model
│   ├── models.py            # Data models (AgentConfig, etc.)
│   ├── system_prompt.md     # Unified agent system prompt
│   └── tools/
│       ├── __init__.py
│       ├── obsidian.py      # 11 Obsidian vault tools
│       ├── rag.py           # retrieve_context tool
│       ├── embedder.py      # Embedding helpers
│       └── timing.py        # Tool profiling
│
├── campaigns/
│   └── domain-of-austerus/
│       └── config.yaml      # Example campaign
│
├── README.md                # This file
├── AGENTS.md               # Agent architecture reference
├── pyproject.toml          # Package config
└── requirements.txt        # Dependencies
```

---

## Debugging

### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check Campaign Load

```python
import yaml
from skaald.configs import CampaignConfigs

with open("campaigns/domain-of-austerus/config.yaml") as f:
    data = yaml.safe_load(f)
config = CampaignConfigs(**data)
print(f"Campaign: {config.campaign_name}")
print(f"Vault: {config.obsidian_vault}")
print(f"Party: {config.party_name}")
```

### Test Obsidian CLI

```bash
obsidian vault=TTRPG files ext=md limit=5
obsidian vault=TTRPG read file="Austerus"
```

### Check Qdrant Connection

```bash
curl http://localhost:6333/health
# Should return: {"status":"ok"}
```

### Test Agent Directly

```bash
# Start agent
skaald campaigns/domain-of-austerus/config.yaml --port 8081

# In another terminal
curl http://localhost:8081/run -X POST \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "test"}]}'
```

---

## What's Working

✅ Campaign configuration (YAML)
✅ Obsidian vault integration (read/write/search)
✅ Qdrant vector database (hybrid search)
✅ Pydantic AI agent framework
✅ FastAPI server + HTTP interface
✅ Oracle-style rule lookups
✅ Session note capture
✅ Agent skill loading from directories

---

## What's Not Yet Implemented

⏳ Play Agent (AI DM for solo play)
⏳ Turn classifier (mechanical vs. narrative routing)
⏳ GameState model (full session state)
⏳ SQLite persistence
⏳ Mentor Agent (coaching)
⏳ Prep Agent (content generation)
⏳ Session note accumulator + synthesis
⏳ Web frontend (currently HTTP API only)

---

## References

- [AGENTS.md](AGENTS.md) — Agent architecture & implementation details
- [Pydantic AI Docs](https://ai.pydantic.dev)
- [Qdrant Docs](https://qdrant.tech/documentation)
- [Obsidian CLI Docs](https://obsidian.md/help/cli)
