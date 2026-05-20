---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Qdrant as Vector Store

## Context and Problem Statement

The ttrpg-agent system requires a vector store to support semantic search and keyword search across a large library of OSE Advanced Fantasy PDFs, Obsidian vault notes, and per-campaign adventure content. The vector store must support rich metadata filtering to implement the two-tier RAG architecture (ADR-004), tiered source prioritization for the Oracle agent (ADR-010), and campaign isolation. It must run locally with no cloud dependency, be free to use for a personal project, and support hybrid search (vector similarity + BM25 keyword) natively. Which vector store best satisfies these requirements?

## Decision Drivers

* Must run fully locally — no cloud dependency, no API keys, offline capable
* Must be free — personal project with indefinite runtime
* Native hybrid search (vector + BM25) required — Oracle mode benefits significantly from exact keyword matching for monster names, spell names, and table titles
* Rich metadata filtering required — campaign isolation, supplement opt-in, content type filtering, tier-based Oracle prioritization all depend on reliable payload filtering
* Must have a mature, well-documented Python client
* Must integrate cleanly with Pydantic AI's tool system
* Must support multiple named collections — global rules index and per-campaign adventure indexes

## Considered Options

* Qdrant — open source, local, native hybrid search
* ChromaDB — open source, embedded, simpler setup
* LanceDB — open source, embedded, newer
* Weaviate — open source, Docker, GraphRAG support
* pgvector — PostgreSQL extension, familiar SQL interface
* Pinecone — managed cloud service

## Decision Outcome

Chosen option: "Qdrant", because it provides the strongest combination of native hybrid search, rich metadata filtering, local deployment, and mature Python client of any open source option. Its metadata filtering capability is the deciding factor — the Oracle tiering system and campaign isolation both depend on reliable payload filtering that ChromaDB and LanceDB cannot match at the same level of maturity.

### Consequences

* Good, because native hybrid search (vector + sparse BM25) is a first-class feature — no workarounds needed for Oracle keyword lookups
* Good, because payload filtering is powerful and well-documented — campaign isolation and supplement opt-in filtering are straightforward to implement
* Good, because Apache 2.0 license — free to use, modify, and run indefinitely
* Good, because runs as a local binary or Docker container — zero cloud dependency, fully offline
* Good, because multiple named collections are supported natively — clean implementation of two-tier RAG architecture
* Good, because Python client is mature and actively maintained
* Bad, because requires running a separate process (binary or Docker) — slightly more operational overhead than embedded options like ChromaDB or LanceDB
* Bad, because more setup than ChromaDB for initial bootstrapping — not zero-config
* Neutral, because Qdrant Cloud exists as a paid managed option but is not used — local deployment only

### Confirmation

Qdrant runs as a local process (binary or Docker container) started before any agent commands. The project includes a health check at CLI startup that verifies Qdrant is reachable before attempting any RAG operations. Collections are named following the convention: `rules_global` for the shared rules index and `adventure_{campaign_slug}` for per-campaign indexes. No collection is created without a corresponding entry in the campaign config or the global rules ingestion record. Hybrid search is enabled on all collections at creation time — sparse vector index configured alongside dense vector index.

A `ttrpg ingest --all` command on a fresh setup should produce a functional `rules_global` collection verified by at least one successful Oracle query before the Play agent is used for the first time.

## Pros and Cons of the Options

### Qdrant

* Good, because native hybrid search — vector similarity + sparse BM25 in a single query
* Good, because rich payload filtering — supports complex filter expressions on metadata fields
* Good, because Apache 2.0 license — genuinely free, no usage limits
* Good, because local binary or Docker — no cloud, no API keys, offline capable
* Good, because mature Python client with active maintenance
* Good, because multiple named collections — clean two-tier implementation
* Neutral, because requires a separate running process — slight operational overhead vs embedded options

### ChromaDB

* Good, because embedded — runs in-process, zero separate server needed
* Good, because simplest possible setup for getting started quickly
* Bad, because hybrid search support is limited and less mature than Qdrant
* Bad, because metadata filtering is less powerful — complex filter expressions unreliable
* Bad, because would require workarounds for Oracle tiering and campaign isolation filtering
* Neutral, because good choice for a simpler RAG use case without this project's filtering requirements

### LanceDB

* Good, because embedded — runs in-process like ChromaDB
* Good, because native hybrid search support
* Good, because built on Apache Arrow — very fast columnar storage
* Bad, because significantly newer and less battle-tested than Qdrant
* Bad, because Python client and documentation less mature
* Neutral, because worth reassessing in 12-18 months as the project matures

### Weaviate

* Good, because strong GraphRAG support — relevant for Obsidian wikilink graph (future enhancement)
* Good, because native hybrid search
* Bad, because heavier resource footprint than Qdrant for a personal single-user project
* Bad, because more complex configuration and operational overhead
* Neutral, because GraphRAG support is a future enhancement, not a current requirement

### pgvector

* Good, because familiar SQL interface — straightforward querying
* Good, because integrates with existing PostgreSQL infrastructure if present
* Bad, because requires PostgreSQL — significant dependency for a project that otherwise uses only SQLite
* Bad, because hybrid search requires additional extensions and configuration
* Bad, because metadata filtering is SQL WHERE clauses — less ergonomic than Qdrant's payload filter API for this use case

### Pinecone

* Bad, because managed cloud service only — violates local-first requirement
* Bad, because costs money — violates free requirement for personal project
* Bad, because offline operation impossible

## More Information

Qdrant collection schema for `rules_global` and `adventure_{campaign_slug}` collections:

```
Dense vector: nomic-embed-text output (768 dimensions)
Sparse vector: BM25 sparse index (enabled at collection creation)

Payload fields (all filterable):
  source_title: keyword
  author: keyword
  chapter: keyword
  section: keyword
  page_number: integer
  content_type: keyword (random_table | stat_block | rule | procedure | spell | narrative)
  tags: keyword[]
  tier: integer (1 | 2 | 3 | 4)
  supplement_tag: keyword (core | optional)
  campaign_id: keyword | null
  chunk_hash: keyword
  is_atomic: bool
  parent_chunk_id: keyword | null
```

The `tier` field is the mechanism for Oracle source prioritization (ADR-010). The `campaign_id` field is the mechanism for campaign isolation. The `supplement_tag` and `source_title` fields are the mechanism for active supplement filtering per campaign config.

LanceDB is noted as a reassessment candidate — it is maturing rapidly as of 2026 and its embedded nature may become attractive once its filtering and hybrid search reach Qdrant's maturity level.

Related ADRs: ADR-004 (two-tier RAG architecture), ADR-005 (chunking strategy — chunk metadata schema), ADR-009 (incremental ingestion), ADR-010 (Oracle tiered retrieval), ADR-022 (hybrid search), ADR-024 (embedding model — nomic-embed-text dimensions).
