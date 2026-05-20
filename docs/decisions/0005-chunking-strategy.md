---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Document-Structure-Aware Chunking with Hierarchical Storage and Atomic Procedures

## Context and Problem Statement

The ttrpg-agent system ingests a large library of OSE Advanced Fantasy PDFs and Obsidian markdown notes into Qdrant for retrieval at runtime. The quality of retrieval — and therefore the accuracy of rules adjudication, Oracle references, and Mentor feedback — is directly determined by how well the source documents are chunked. OSE rulebooks have a very consistent internal structure: bold headers delineate sections, monster stat blocks follow a predictable schema, spell entries have standardized fields (duration, range, effect), and procedure sections (combat rounds, reaction rolls, morale checks) are self-contained rule units. A naive fixed-size chunking approach risks splitting a monster stat block mid-entry or separating a procedure's steps across multiple chunks, producing retrievals that are incomplete or misleading. How should source documents be chunked to maximize retrieval accuracy for this specific corpus?

## Decision Drivers

* OSE rulebooks have consistent, predictable formatting that can be used as reliable chunking signals
* Monster stat blocks must be retrieved as complete atomic units — a partial stat block is worse than no result
* Procedure sections (combat round sequence, morale check, reaction roll) must never be split across chunks — an incomplete procedure leads to rules errors during play
* The Oracle agent needs to retrieve at the section level (broad context) for reference recommendations and at the rule level (narrow context) for specific lookups — both granularities must be supported
* Spell entries for four spell lists (Cleric, Druid, Magic-User, Illusionist) must be individually retrievable by spell name via BM25 keyword search
* Page numbers must be preserved per chunk — Oracle mode returns page references, not content
* Obsidian notes have their own natural chunking boundaries (note = chunk, headers within note = sub-chunks)

## Considered Options

* Fixed-size chunking — split every N tokens regardless of document structure
* Semantic chunking — split on embedding similarity boundaries
* Document-structure-aware chunking — use OSE formatting signals as chunk boundaries
* Document-structure-aware chunking with hierarchical storage — store both fine-grained and coarse-grained chunks with parent-child relationships

## Decision Outcome

Chosen option: "Document-structure-aware chunking with hierarchical storage and atomic procedures", because OSE's consistent formatting makes structure detection reliable, hierarchical storage supports both narrow and broad retrieval queries, and atomic procedure chunks are a hard requirement for rules accuracy during live play.

### Consequences

* Good, because monster stat blocks are always retrieved complete — no partial stat blocks in Oracle results
* Good, because procedure sections are atomic — the combat round sequence is never split, preventing rules errors
* Good, because hierarchical chunks support both "what is the rule for X" (narrow) and "how does combat work broadly" (wide) queries
* Good, because spell entries are individually chunked — BM25 retrieval by spell name is reliable
* Good, because page numbers are preserved per chunk — Oracle page references are accurate
* Good, because Obsidian note boundaries serve as natural chunk boundaries — no special handling needed for vault ingestion
* Bad, because structure detection requires more preprocessing than fixed-size chunking — a PDF parsing pipeline must identify headers, stat blocks, spell entries, and procedure sections
* Bad, because hierarchical storage doubles the number of chunks stored — higher Qdrant storage and indexing cost (acceptable for a personal project)
* Neutral, because OSE's consistent formatting makes structure detection reliable but not perfect — edge cases in PDF extraction will require manual review of a sample

### Confirmation

The ingestion pipeline classifies every chunk with a `content_type` field from the set: `random_table | stat_block | rule | procedure | spell | narrative`. Procedure chunks carry a `is_atomic: true` flag and are never split regardless of token length. Hierarchical chunks carry a `parent_chunk_id` field linking fine-grained chunks to their parent section chunk. Page numbers are extracted per chunk using PyMuPDF's page-aware text extraction.

A manual spot-check of at least 20 chunks from each content type should be performed after initial ingestion to verify structure detection accuracy before the system is used for live play. Any stat block or procedure chunk that spans more than one page should be flagged for review.

## Pros and Cons of the Options

### Fixed-size chunking

* Good, because simplest possible implementation — no structure detection required
* Good, because works on any document format without preprocessing
* Bad, because frequently splits monster stat blocks mid-entry — incomplete retrievals
* Bad, because splits procedure sections across chunks — rules errors in live play
* Bad, because no awareness of semantic boundaries — chunks are arbitrary text windows
* Bad, because spell entries are split unpredictably — BM25 spell name lookup unreliable

### Semantic chunking

* Good, because splits on meaning rather than arbitrary token count
* Good, because no manual structure definition required
* Bad, because requires an additional embedding pass during ingestion — slower pipeline
* Bad, because semantic boundaries in technical rulebook text are less reliable than structural signals
* Bad, because page number preservation is difficult when chunks don't align with document structure
* Neutral, because OSE's structured formatting makes explicit structure detection more reliable than semantic similarity for this corpus specifically

### Document-structure-aware chunking

* Good, because uses OSE's consistent formatting as reliable chunk boundaries
* Good, because stat blocks and spell entries are naturally atomic units
* Good, because page numbers align with chunk boundaries
* Bad, because requires structure detection preprocessing — more complex ingestion pipeline
* Bad, because only produces one granularity level — doesn't support both narrow and broad retrieval

### Document-structure-aware chunking with hierarchical storage

* Good, because all benefits of structure-aware chunking
* Good, because both narrow (single rule) and broad (section) retrieval are supported
* Good, because parent-child relationships enable context expansion at retrieval time
* Neutral, because approximately doubles chunk count — higher storage cost, acceptable for personal use
* Bad, because most complex ingestion implementation of the four options

## More Information

OSE formatting signals used as chunking boundaries:

* **Bold headers** → section boundary, creates parent chunk
* **Monster stat block pattern** → atomic chunk (HD, AC, THAC0, Attacks, Mv, Ml, XP on consecutive lines)
* **Spell entry pattern** → atomic chunk (spell name in bold, Duration/Range/Effect fields)
* **Numbered or bulleted procedure steps** → atomic procedure chunk, `is_atomic: true`
* **Random table** → atomic chunk (table title + all rows)
* **Obsidian note file boundary** → chunk boundary; markdown headers within note → sub-chunks

The `content_type` classification drives Oracle output formatting — stat blocks get terse reference output, random tables get section + page reference, procedures get section + page reference with a note that the full procedure must be read in context.

Related ADRs: ADR-004 (two-tier RAG architecture), ADR-006 (Qdrant as vector store), ADR-009 (incremental ingestion pipeline), ADR-022 (hybrid search — BM25 benefits directly from well-bounded spell and monster name chunks).
