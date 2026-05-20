---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Embedding Model Strategy — nomic-embed-text via Ollama, Fully Local

## Context and Problem Statement

The ttrpg-agent system requires an embedding model to convert text chunks into dense vectors during ingestion and to convert query strings into dense vectors during retrieval. Every chunk in the RAG corpus is embedded once at ingestion time and stored in Qdrant. Every query submitted to any agent that uses RAG is embedded at retrieval time — this includes every Play agent turn that triggers a rules lookup, every Oracle query, and every Mentor debrief that retrieves session context. The embedding model choice affects ingestion speed, query latency, retrieval quality, cost, privacy, and offline capability. A critical constraint is that the same embedding model must be used for both ingestion and retrieval — mixing models produces dimensionality mismatches or meaningless similarity scores that break retrieval entirely. Which embedding model best serves a personal long-term project that prioritizes local operation, zero ongoing cost, offline capability, and strong retrieval quality for structured TTRPG rulebook content?

## Decision Drivers

* The system must be fully operational offline — Anthropic API calls are the only acceptable external dependency during play
* Zero ongoing cost for embeddings — a personal project running indefinitely cannot sustain per-token embedding costs
* The same model must be used for ingestion and retrieval — consistency is a hard requirement, not a preference
* Ollama is already a dependency for offline LLM fallback (ADR-018) — using Ollama for embeddings adds no new infrastructure
* Query embedding latency matters during live play — every RAG retrieval call embeds the query in real time
* nomic-embed-text is specifically optimized for retrieval tasks on technical and structured documents — OSE rulebooks are structured technical documents
* The embedding vector dimension must be known at Qdrant collection creation time — changing models later requires full reingestion
* Privacy — player's campaign notes, session logs, and personal vault content should not be sent to external APIs

## Considered Options

* OpenAI text-embedding-3-small — API-based, high quality, costs money per token
* OpenAI text-embedding-3-large — API-based, highest quality, higher cost per token
* Voyage AI voyage-large-2 — API-based, strong retrieval quality, costs money
* nomic-embed-text via Ollama — local, free, strong retrieval quality for structured documents
* bge-large-en-v1.5 via sentence-transformers — local, free, strong general retrieval quality
* mxbai-embed-large via Ollama — local, free, newer model with strong benchmark performance

## Decision Outcome

Chosen option: "nomic-embed-text via Ollama", because it is the strongest combination of retrieval quality for structured technical documents, zero cost, full local operation, privacy preservation, offline capability, and operational simplicity given Ollama is already a project dependency. It produces 768-dimensional vectors that are well-supported by Qdrant's cosine similarity configuration.

### Consequences

* Good, because zero ongoing embedding cost — ingestion and retrieval are free regardless of library size or query volume
* Good, because fully local and offline — no embedding API calls during play, works without internet
* Good, because Ollama is already a dependency — no new infrastructure required for embedding capability
* Good, because privacy preserved — campaign notes, session logs, and vault content never leave the local machine
* Good, because nomic-embed-text is optimized for retrieval on technical documents — OSE rulebooks and structured supplements are its ideal input
* Good, because 768-dimensional output is well-supported and efficient in Qdrant — smaller than large OpenAI models, faster similarity search
* Good, because consistent model for ingestion and retrieval is enforced naturally — one Ollama model serves both contexts
* Bad, because query embedding latency is ~100-200ms on typical consumer hardware — adds to total RAG retrieval time
* Bad, because retrieval quality ceiling is below frontier API embedding models (Voyage AI, OpenAI large) — acceptable for this use case
* Neutral, because if retrieval quality proves insufficient during Phase 1b testing, Voyage AI voyage-large-2 is the identified upgrade path — switching requires full reingestion

### Confirmation

nomic-embed-text is pulled via Ollama at project setup:

```bash
ollama pull nomic-embed-text
```

Embedding calls during ingestion and retrieval use the Ollama API directly:

```
POST http://localhost:11434/api/embeddings
{
  "model": "nomic-embed-text",
  "prompt": "[chunk text or query text]"
}
Response: {"embedding": [0.123, -0.456, ...]}  # 768-dimensional vector
```

Qdrant collection configuration uses 768 dimensions with cosine distance:

```python
VectorParams(
    size=768,           # nomic-embed-text output dimension
    distance=Distance.COSINE
)
```

This dimension and distance configuration is set at collection creation time and cannot be changed without dropping and recreating the collection. Changing the embedding model after collections are created requires:

1. Drop all existing Qdrant collections
2. Update embedding model in settings
3. Run `ttrpg ingest --all --rebuild` to reingest the entire corpus

This is a significant operation — the embedding model choice is effectively permanent once ingestion begins. This ADR should be revisited before running the first `ttrpg ingest --all` command.

The Ollama base URL is configurable in GlobalSettings (ADR-008) via `ollama_base_url` — defaults to `http://localhost:11434`. A startup health check verifies Ollama is running and nomic-embed-text is available before any ingestion or retrieval operation.

Embedding model availability check at CLI startup:

```
1. GET http://localhost:11434/api/tags
2. Verify "nomic-embed-text" appears in model list
3. If absent: prompt player to run "ollama pull nomic-embed-text"
4. If Ollama unreachable: warn that RAG retrieval will fail, suggest
   starting Ollama before running agent commands
```

## Pros and Cons of the Options

### OpenAI text-embedding-3-small

* Good, because strong retrieval quality — OpenAI's production embedding model
* Good, because 1536-dimensional vectors — high resolution similarity space
* Bad, because costs money per token — ongoing cost for every ingestion and retrieval call
* Bad, because external API dependency — embedding calls require internet access during play
* Bad, because privacy concern — vault content and session logs sent to OpenAI
* Bad, because offline operation impossible — breaks the local-first requirement

### OpenAI text-embedding-3-large

* Good, because highest quality OpenAI embedding model
* Bad, because all cons of text-embedding-3-small, compounded by higher cost
* Bad, because 3072-dimensional vectors — larger Qdrant storage requirement and slower similarity search
* Bad, because over-engineered for structured OSE rulebook retrieval

### Voyage AI voyage-large-2

* Good, because strongest retrieval quality of any API embedding model for technical documents
* Good, because specifically designed for retrieval tasks — better than OpenAI for RAG use cases
* Bad, because costs money per token — ongoing cost for long-term project
* Bad, because external API dependency — requires internet during play
* Bad, because privacy concern — content sent to Voyage AI
* Neutral, because identified as the upgrade path if nomic-embed-text retrieval quality proves insufficient

### nomic-embed-text via Ollama (chosen)

* Good, because free — zero ongoing cost regardless of usage
* Good, because fully local — no external API calls during ingestion or retrieval
* Good, because privacy preserving — all content stays on local machine
* Good, because Ollama already required for offline LLM — no new infrastructure
* Good, because optimized for retrieval on technical documents — strong fit for OSE rulebooks
* Good, because 768 dimensions — efficient Qdrant storage and fast similarity search
* Neutral, because quality ceiling below frontier API models — acceptable for this use case

### bge-large-en-v1.5 via sentence-transformers

* Good, because strong general retrieval quality — competitive with nomic-embed-text
* Good, because free and local
* Bad, because requires sentence-transformers Python library — additional dependency vs Ollama
* Bad, because Ollama is already required — using sentence-transformers adds a parallel embedding runtime
* Bad, because 1024-dimensional vectors — larger than nomic-embed-text, marginally slower similarity search
* Neutral, because technically viable alternative if nomic-embed-text proves insufficient

### mxbai-embed-large via Ollama

* Good, because strong benchmark performance — newer model with competitive retrieval quality
* Good, because Ollama-based — same infrastructure as nomic-embed-text
* Good, because free and local
* Bad, because newer and less battle-tested than nomic-embed-text for this specific use case
* Bad, because 1024-dimensional vectors — larger Qdrant storage than nomic-embed-text
* Neutral, because viable alternative — worth evaluating if nomic-embed-text underperforms during Phase 1b testing

## More Information

Retrieval quality benchmark context for nomic-embed-text:

```
nomic-embed-text performance characteristics:
  MTEB Retrieval benchmark: competitive with OpenAI text-embedding-3-small
  Optimized for: retrieval tasks on technical and structured text
  Context window: 8192 tokens — adequate for all OSE chunk sizes
  Output dimensions: 768
  Model size: ~274M parameters — fast inference on CPU
  Quantization: available via Ollama for reduced VRAM/RAM usage
```

The 8192 token context window is particularly relevant — some OSE supplement sections (Tome of Adventure Design random table clusters, comprehensive procedure sections) may produce large chunks. nomic-embed-text handles these without truncation up to 8192 tokens, which covers all realistic OSE chunk sizes.

Query embedding latency breakdown on typical consumer hardware:

```
Hardware target: modern laptop CPU (no GPU required)
  Cold start (model not cached): 500-800ms (first query after Ollama start)
  Warm inference (model cached): 80-150ms per embedding
  Batch ingestion: ~50-100ms per chunk (parallelizable)

Total RAG retrieval time breakdown:
  Query embedding:     80-150ms
  Qdrant hybrid search: 10-50ms
  Result formatting:   5-10ms
  Total:               95-210ms

Oracle latency target is under 3 seconds total — embedding latency
is well within acceptable range even at the high end.
```

GPU acceleration note: if the player's hardware has a compatible GPU and Ollama is configured to use it, embedding inference drops to ~10-30ms. The system works correctly without GPU acceleration — CPU inference is the baseline assumption.

Upgrade path to Voyage AI (if retrieval quality proves insufficient):

```
1. Update embedding model in GlobalSettings
2. Update Qdrant collection VectorParams to Voyage AI output dimensions
3. Drop all existing collections: qdrant_client.delete_collection(...)
4. Run ttrpg ingest --all --rebuild
5. Validate retrieval quality with Phase 1b test checklist (ADR-022)
```

Full reingestion is estimated at 2-4 hours for the complete library on CPU — a one-time cost. After reingestion, all subsequent queries use the new embedding model transparently.

LanceDB reassessment note: LanceDB (considered in ADR-006) uses the same embedding model approach — if LanceDB is adopted as an alternative to Qdrant in a future ADR revision, nomic-embed-text via Ollama remains the embedding model choice regardless of vector store. The embedding model decision is independent of the vector store decision.

Related ADRs: ADR-006 (Qdrant — 768-dimensional vector configuration derived from nomic-embed-text output), ADR-009 (ingestion pipeline — embedding called at step 4f of ingestion sequence), ADR-022 (hybrid search — dense vectors produced by nomic-embed-text combined with BM25 sparse vectors), ADR-025 (provider abstraction — Ollama used for both embedding and offline LLM, same base URL configuration).
