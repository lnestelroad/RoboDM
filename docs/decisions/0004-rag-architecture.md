---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Two-Tier RAG Architecture — Global Rules Index + Per-Campaign Adventure Index

## Context and Problem Statement

The ttrpg-agent system needs to retrieve relevant content from a large and varied library of TTRPG resources at runtime. This library contains two fundamentally different categories of content: rules and procedural tools that apply universally across all campaigns, and adventure modules that contain keyed locations, encounter tables, and plot content specific to a single campaign. If all content lives in a single index, the agent risks retrieving adventure spoilers during a campaign that hasn't started that adventure yet, or retrieving irrelevant adventure content from a different campaign entirely. How should the RAG indexes be structured to serve retrieval accurately while preventing spoilers and campaign bleed?

## Decision Drivers

* Adventure module content (keyed rooms, NPC identities, treasure locations) must never be retrievable unless that adventure is actively loaded for the current campaign
* Rules and procedural content (OSE RAW, Tome of Adventure Design, supplements) must always be available regardless of which campaign is active
* Multiple campaigns run simultaneously — a dungeon from Campaign A must not surface during Campaign B
* The Obsidian vault grows per-campaign and must be retrievable as campaign-specific context
* The ingestion pipeline must support targeted rebuilds — adding a new adventure module should not require reprocessing the entire rules index
* RAG retrieval must be fast enough for real-time play — index size directly affects latency

## Considered Options

* Single unified index — all content in one Qdrant collection, filtered by metadata at query time
* Two-tier index — persistent global rules index + swappable per-campaign adventure index
* Three-tier index — rules index + supplement index + adventure index
* Per-document indexes — one Qdrant collection per source document

## Decision Outcome

Chosen option: "Two-tier index — persistent global rules index + swappable per-campaign adventure index", because it cleanly solves the spoiler problem by architectural separation rather than metadata filtering alone, supports campaign isolation naturally, and maps well to the two fundamentally different categories of content in the library.

### Consequences

* Good, because adventure content is architecturally unavailable until explicitly loaded — spoiler prevention is structural, not just a filter
* Good, because the rules index is built once and shared — no redundant reprocessing per campaign
* Good, because targeted ingestion commands map cleanly to the two tiers (ttrpg ingest rules vs ttrpg ingest adventure)
* Good, because per-campaign adventure index means Campaign A and Campaign B adventures are fully isolated
* Good, because rules index size stays bounded — adventure modules don't bloat it over time
* Bad, because retrieval must query two indexes and merge results — slightly more complex than single index queries
* Neutral, because Obsidian campaign knowledge lives as a third logical source but is handled as part of the adventure index scope per campaign

### Confirmation

Qdrant is configured with at minimum two named collections: `rules_global` and `adventure_{campaign_slug}`. The Play agent's RAG tool always queries `rules_global` and, when a campaign is active, additionally queries `adventure_{campaign_slug}`. No agent ever queries an adventure index for a campaign other than the one currently loaded in the session config. The Oracle agent queries only `rules_global` unless a campaign context is explicitly provided.

At session bootstrap, the campaign config YAML specifies `adventure_index_path` — if this field is null, only the rules index is queried. This is the mechanism for sandbox campaigns with no loaded adventure module.

## Pros and Cons of the Options

### Single unified index

* Good, because simplest implementation — one collection to manage
* Good, because single query retrieves all potentially relevant content
* Bad, because spoiler prevention relies entirely on metadata filtering — a filter bug exposes adventure content
* Bad, because campaign bleed is a runtime risk, not an architectural guarantee
* Bad, because index grows unbounded as adventures are added across all campaigns
* Neutral, because metadata filtering in Qdrant is reliable but adds query complexity

### Two-tier index — global rules + per-campaign adventure

* Good, because spoiler prevention is structural — adventure content literally does not exist in the rules index
* Good, because campaign isolation is complete — each campaign's adventure index is independent
* Good, because rules index is stable and shared — built once, used everywhere
* Neutral, because requires merging results from two collections at query time
* Bad, because slightly more Qdrant collection management overhead

### Three-tier index — rules + supplement + adventure

* Good, because supplements (Carcass Crawler, optional rules) could be toggled independently per campaign
* Bad, because adds a third collection to manage and query
* Bad, because the distinction between "core rules" and "supplements" is handled adequately by metadata tagging within the rules index — a separate collection is unnecessary overhead
* Neutral, because supplement opt-in per campaign is already handled by the `active_supplements` field in campaign config filtering the rules index

### Per-document indexes

* Good, because maximum granularity — any document can be independently loaded or unloaded
* Bad, because Qdrant collection proliferation becomes unmanageable at scale
* Bad, because cross-document retrieval requires querying many collections simultaneously
* Bad, because significant operational overhead for a personal single-user project

## More Information

The supplement opt-in mechanism (`active_supplements` in campaign config) works within the rules index via metadata filtering — supplements are tagged with `supplement_tag: optional` and their source title in chunk metadata. The agent's retrieval tool applies a filter based on the campaign's active supplement list, so a campaign that excludes Carcass Crawler content will not retrieve those chunks even though they exist in the rules index. This is a metadata filter within a single index, not a separate tier — the three-tier option was rejected because this is sufficient.

Obsidian campaign knowledge (session logs, NPC notes, location notes) is ingested into `adventure_{campaign_slug}` via `ttrpg ingest vault --campaign [slug]` rather than a separate tier. It is campaign-specific context that belongs alongside the adventure content, not universal rules knowledge.

Related ADRs: ADR-009 (incremental ingestion pipeline), ADR-005 (chunking strategy), ADR-006 (Qdrant as vector store), ADR-022 (hybrid search).
