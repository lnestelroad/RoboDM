---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Incremental Targeted Ingestion via File Hashing and Per-Index Subcommands

## Context and Problem Statement

The ttrpg-agent system ingests a large and growing library of PDF documents and Obsidian markdown notes into Qdrant for retrieval at runtime. This library includes multiple large PDFs (OSE Advanced Player and Referee Tomes, Tome of Adventure Design, Sandbox Generator, On Downtime and Demesnes, Old School Armory, multiple Carcass Crawler issues, adventure modules) plus an Obsidian vault that grows every session as the agent writes new notes. A naive approach that reprocesses the entire library on every ingestion run would be prohibitively slow — large PDFs take significant time to extract, chunk, embed, and upsert. Additionally, different parts of the library serve different indexes (global rules vs per-campaign adventure) and should be independently rebuildable without touching unrelated content. How should the ingestion pipeline be structured to be fast, targeted, and maintainable over the long life of the project?

## Decision Drivers

* The library is large — full reingestion on every run is not acceptable for routine maintenance
* New content is added incrementally — a new Carcass Crawler issue or adventure module should require processing only that document
* The Obsidian vault changes every session — vault sync should be fast and only process new or changed notes
* The two-tier RAG architecture (ADR-004) requires independently rebuildable indexes — adding an adventure module must not require rebuilding the global rules index
* The ingestion pipeline must be invokable from the CLI as a first-class operation — not a script hidden in a utilities folder
* File hashing provides a reliable mechanism for detecting changes without comparing content directly
* Force rebuild capability is needed for when chunk schema changes require reprocessing existing content

## Considered Options

* Full reingestion every run — simple but slow, processes everything every time
* Timestamp-based incremental ingestion — process files modified since last run
* File hash-based incremental ingestion — process files whose content hash has changed since last ingest
* Targeted subcommands with file hash incremental processing — per-index commands with hash-based change detection

## Decision Outcome

Chosen option: "Targeted subcommands with file hash incremental processing", because it combines the operational convenience of targeted per-index commands with the reliability of content-based change detection. File hashing is more reliable than timestamps (timestamps can be misleading after file copies or system migrations) and targeted subcommands map cleanly to the two-tier RAG architecture.

### Consequences

* Good, because adding a new supplement requires only `ttrpg ingest rules --file [path]` — seconds, not minutes
* Good, because vault sync after a session only processes new or changed notes — fast enough to run routinely
* Good, because adventure module ingestion is completely isolated from rules index — `ttrpg ingest adventure --campaign [slug]` never touches `rules_global`
* Good, because file hashes are more reliable than timestamps for detecting actual content changes
* Good, because `--rebuild` flag provides escape hatch when chunk schema changes require reprocessing
* Good, because ingestion pipeline is a first-class CLI citizen with clear subcommands — not a hidden utility script
* Bad, because hash tracking requires a persistent hash store — an additional SQLite table or JSON file to maintain
* Bad, because more complex implementation than full reingestion — hash comparison logic, partial upsert handling
* Neutral, because first-time full setup (`ttrpg ingest --all`) is slow regardless — this is expected and acceptable

### Confirmation

File hashes are stored in a dedicated `ingestion_tracker` SQLite table (or a separate `ingestion.db` file) with schema: `(file_path TEXT, file_hash TEXT, last_ingested TIMESTAMP, collection TEXT, chunk_count INTEGER)`. SHA-256 is used as the hash function. Before processing any file, the pipeline computes the current hash and compares it to the stored hash — if identical, the file is skipped. If different or absent, the file is processed and the hash record is updated.

The `--rebuild` flag bypasses hash comparison entirely and forces reprocessing of all files in the targeted index. This is the correct approach when chunk schema changes (new metadata fields, changed chunking boundaries) require reingesting content that has not changed on disk.

CLI subcommand structure for ingestion:

```
ttrpg ingest --all                          # first-time full setup
ttrpg ingest rules                          # sync all rules documents
ttrpg ingest rules --file [path]            # add single document
ttrpg ingest rules --rebuild                # force full rules rebuild
ttrpg ingest adventure --campaign [slug]    # sync campaign adventure index
ttrpg ingest vault --campaign [slug]        # sync obsidian vault notes
ttrpg ingest vault --campaign [slug] --rebuild  # force vault rebuild
```

## Pros and Cons of the Options

### Full reingestion every run

* Good, because simplest possible implementation — no hash tracking, no partial state
* Good, because always guaranteed to be up to date
* Bad, because prohibitively slow for a large library — unacceptable for routine maintenance
* Bad, because no distinction between indexes — everything reprocessed even when only one document changed
* Bad, because poor developer experience — a 20-minute ingest run discourages adding new content

### Timestamp-based incremental ingestion

* Good, because simpler than hash-based — file modification time is readily available
* Good, because faster than full reingestion — only modified files processed
* Bad, because timestamps are unreliable — file copies, system migrations, and some editors reset modification times without changing content
* Bad, because a file could have the same content but a newer timestamp — unnecessary reprocessing
* Bad, because a file could have changed content but an unchanged timestamp in edge cases — missed updates

### File hash-based incremental ingestion

* Good, because content-based — a file is only reprocessed when its actual content changes
* Good, because immune to timestamp manipulation — git operations, file copies, system migrations don't trigger false reprocessing
* Good, because reliable across system migrations — hashes are portable, timestamps are not
* Bad, because requires computing hash for every file on every run to check for changes — minor overhead, acceptable
* Bad, because requires persistent hash store — additional state to manage
* Neutral, because SHA-256 is fast for the file sizes in this library — hashing overhead is negligible

### Targeted subcommands with file hash incremental processing

* Good, because combines all benefits of hash-based detection with operational targeting
* Good, because maps cleanly to two-tier RAG architecture — rules and adventure indexes independently managed
* Good, because first-class CLI citizen — discoverable, documented, self-explanatory
* Good, because `--rebuild` flag handles schema migration scenarios cleanly
* Neutral, because most complex implementation — hash store, targeted collection management, rebuild logic

## More Information

Ingestion pipeline execution order for each document:

```
1. Compute SHA-256 hash of source file
2. Compare to stored hash in ingestion_tracker
3. If match → skip, log "unchanged: [filename]"
4. If no match or absent →
   a. Extract text with page numbers (PyMuPDF for PDF, file read for markdown)
   b. Detect document structure (headers, stat blocks, spell entries, procedures)
   c. Classify content types (random_table | stat_block | rule | procedure | spell | narrative)
   d. Chunk according to ADR-005 strategy
   e. Enrich chunks with metadata (source_title, page_number, tier, content_type, tags, etc.)
   f. Embed chunks via nomic-embed-text (Ollama) — ADR-024
   g. Upsert to appropriate Qdrant collection — delete old chunks from this source first
   h. Update ingestion_tracker with new hash, timestamp, collection, chunk count
5. Log result: "ingested: [filename] — [N] chunks → [collection]"
```

The "delete old chunks from this source first" step in 4g is important — when a document is reprocessed, its old chunks must be removed before upserting new ones to prevent duplicate or stale content. Qdrant's `delete` by payload filter (`source_title == [title] AND campaign_id == [slug]`) is the mechanism.

The `ttrpg ingest --all` command on first setup runs the full pipeline in this order:

1. `ingest rules` — builds `rules_global` collection
2. For each campaign in campaigns directory: `ingest adventure --campaign [slug]`
3. For each campaign in campaigns directory: `ingest vault --campaign [slug]`

A progress display using Rich progress bars is appropriate for the `--all` command given its expected runtime on first setup.

Related ADRs: ADR-004 (two-tier RAG — targeted subcommands map to the two tiers), ADR-005 (chunking strategy — ingestion pipeline implements the chunking logic), ADR-006 (Qdrant — collection management and upsert operations), ADR-007 (Obsidian — vault sync is one of the three ingestion targets), ADR-024 (embedding model — nomic-embed-text called during step 4f).
