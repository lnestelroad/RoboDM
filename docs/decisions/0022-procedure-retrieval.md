---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Hybrid Search — Vector Similarity Plus BM25 Keyword Search, No Procedure Checklists in Prompts

## Context and Problem Statement

The ttrpg-agent system retrieves content from a large OSE Advanced Fantasy library at runtime to ground agent responses in accurate rules, procedures, and random tables. Pure vector similarity search performs well for semantic queries ("how does morale work", "what happens when a character is surprised") but performs poorly for exact name lookups ("Hold Person spell", "Wight stat block", "reaction roll table"). Conversely, pure keyword search (BM25) performs well for exact names but poorly for conceptual queries. The OSE library contains both types of queries in roughly equal measure — players will ask conceptual procedural questions and also request specific named content by exact name. A related question is whether OSE procedures (combat round sequence, morale check procedure, reaction roll procedure) should be baked into agent system prompts as checklists, or retrieved from the RAG corpus on demand. How should search be structured to serve both query types, and where should procedural knowledge live?

## Decision Drivers

* Exact name lookups are common and important — monster stat blocks, spell names, table titles, section headers are queried by exact name at a live table where speed matters
* Semantic queries are equally common — "how does grappling work", "what are the rules for light and darkness" do not have exact keyword matches
* Pure vector search frequently misses exact name lookups — "Wight" as a query may return semantically similar undead creatures before the actual Wight entry
* Pure BM25 frequently misses conceptual queries — "surprise procedure" may not match a section titled "Determining Surprise" if the word "procedure" doesn't appear
* Qdrant supports native hybrid search — sparse BM25 vectors alongside dense embedding vectors in the same collection, merged and re-ranked in a single query
* Baking OSE procedures into system prompts creates a maintenance problem — if a house rule or supplement modifies a procedure, both the RAG corpus and the system prompt must be updated
* Procedures baked into prompts cannot cite their source — the Oracle agent cannot provide page references for rules that live in the system prompt
* The chunking strategy (ADR-005) already ensures procedure sections are atomic complete chunks — they are ideal RAG retrieval targets
* BM25 keyword search directly benefits from ADR-005's well-bounded chunks — spell names, monster names, and table titles are reliable BM25 anchors

## Considered Options

* Pure vector search only — semantic similarity for all queries
* Pure BM25 keyword search only — exact keyword matching for all queries
* Hybrid search — vector similarity plus BM25, merged and re-ranked
* Hybrid search plus procedure checklists baked into system prompts

## Decision Outcome

Chosen option: "Hybrid search — vector similarity plus BM25, merged and re-ranked, with no procedure checklists baked into system prompts", because hybrid search serves both query types optimally with no tradeoffs, Qdrant's native hybrid search requires no additional infrastructure, and keeping procedures in the RAG corpus rather than system prompts maintains a single source of truth that is citable, maintainable, and house-rule-aware.

### Consequences

* Good, because exact name lookups (Wight, Hold Person, reaction roll table) are reliably retrieved via BM25 component
* Good, because conceptual queries (how does morale work, surprise rules) are reliably retrieved via vector component
* Good, because Qdrant's native hybrid search requires no additional infrastructure — it is a query parameter, not a separate system
* Good, because procedures retrieved from RAG can cite source and page number — Oracle agent page references are accurate
* Good, because procedures in RAG corpus are updated by reingesting the source document — house rules handled by updating a single source
* Good, because system prompts stay lean — no procedure checklists consuming context window tokens
* Good, because ADR-005's atomic procedure chunks are ideal BM25 retrieval targets — procedure section titles are reliable keyword anchors
* Bad, because hybrid search requires tuning the alpha parameter (weight between vector and BM25 scores) — an additional tuning dimension during Phase 1b testing
* Bad, because procedure retrieval via RAG depends on the correct procedure chunk being retrieved — a retrieval miss could lead to an incomplete procedure being followed
* Neutral, because the Play agent's system prompt includes a constraint to always retrieve procedures before executing them — mitigates retrieval miss risk

### Confirmation

Hybrid search is enabled on all Qdrant collections at creation time via sparse vector index configuration alongside the dense vector index. All queries use Qdrant's `query` endpoint with both dense and sparse vector components. The fusion method is Reciprocal Rank Fusion (RRF) — Qdrant's default hybrid merging strategy that produces reliable merged rankings without requiring manual score normalization.

Query construction for hybrid search:

```
Every RAG query submits:
  dense_vector: embedding of query text via nomic-embed-text
  sparse_vector: BM25 representation of query text
  fusion: rrf (Reciprocal Rank Fusion)
  filter: payload filters for campaign_id, tier, supplement_tag
  limit: configurable per agent (Oracle: all above threshold, Play: top 5-10)
```

Alpha parameter (vector vs BM25 weight balance):
* Not manually set — RRF handles merging without an explicit alpha
* RRF is preferred over linear combination because it does not require score normalization across vector and keyword components
* If RRF produces suboptimal results during Phase 1b testing, switch to Qdrant's `prefetch` + re-rank approach with manual alpha tuning

No procedure checklists in system prompts. The Play agent system prompt includes:

```
PROCEDURE RETRIEVAL REQUIREMENT
Before executing any multi-step OSE procedure (combat round sequence,
morale check, reaction roll, turning undead, etc.), retrieve the
complete procedure from your rules context. Never execute a procedure
from memory — always verify against retrieved rules.
```

This constraint ensures the agent always retrieves procedures rather than relying on training data knowledge, which may not match OSE RAW exactly.

Procedure retrieval is triggered by:
* Combat initiation → retrieve combat round sequence
* Morale check situation → retrieve morale check procedure
* Reaction roll situation → retrieve reaction roll procedure
* Turning undead attempt → retrieve turning undead procedure
* Any player query about "how does X work" → retrieve X procedure

The BM25 component reliably retrieves these procedures by their exact section titles — "Combat Round Sequence", "Morale", "Reactions" — because ADR-005 ensures these section titles are preserved as chunk boundaries and appear in chunk metadata.

## Pros and Cons of the Options

### Pure vector search only

* Good, because simplest implementation — one vector index, one query type
* Good, because semantic queries perform well
* Bad, because exact name lookups are unreliable — monster stat blocks, spell entries, table titles
* Bad, because at a live table, "Wight stats" returning a Ghoul entry first is a real usability failure
* Bad, because procedure section retrieval by exact title is less reliable than with BM25
* Neutral, because adequate for semantic queries that represent roughly half the query load

### Pure BM25 keyword search only

* Good, because exact name lookups are highly reliable
* Good, because procedure section retrieval by title is very reliable
* Bad, because conceptual queries fail entirely — "how does surprise work" requires semantic matching
* Bad, because query vocabulary must match document vocabulary exactly — synonyms and paraphrases fail
* Bad, because OSE's varied terminology across supplements creates vocabulary mismatch issues
* Neutral, because adequate for exact lookup queries that represent roughly half the query load

### Hybrid search (chosen)

* Good, because both query types served optimally — no tradeoffs
* Good, because Qdrant native support — no additional infrastructure required
* Good, because RRF fusion handles score normalization automatically
* Good, because single query endpoint for both vector and keyword components
* Neutral, because RRF behavior requires empirical validation during Phase 1b testing

### Hybrid search plus procedure checklists in prompts

* Good, because procedure checklists in prompts provide a fallback if retrieval fails
* Bad, because creates dual sources of truth for procedures — RAG corpus and system prompt may diverge
* Bad, because procedure checklists consume significant context window tokens across all sessions
* Bad, because system prompt procedures cannot cite page numbers — Oracle cannot reference them
* Bad, because house rule updates require changing both the RAG corpus and the system prompt
* Bad, because procedure checklists in prompts may conflict with retrieved procedures — which one does the agent follow?

## More Information

BM25 query performance by content type — expected reliability:

```
Content Type          BM25 Reliability    Notes
──────────────────────────────────────────────────────────────
Monster stat blocks   Very High           Monster names are exact, unique tokens
Spell entries         Very High           Spell names are exact, unique tokens
Table titles          High                Table titles preserved as chunk boundaries
Procedure sections    High                Section headers preserved as chunk boundaries
Class descriptions    Medium              Class names are exact but content is prose
Rule sections         Medium              Rule topics may use varied vocabulary
Random table rows     Low                 Row content is prose, not named entities
Narrative content     Low                 No reliable keyword anchors
```

Vector search compensates where BM25 reliability is medium or low — the hybrid combination produces reliable retrieval across all content types.

Sparse vector index configuration in Qdrant at collection creation:

```python
# At collection creation — enables hybrid search
client.create_collection(
    collection_name="rules_global",
    vectors_config=VectorParams(
        size=768,  # nomic-embed-text output dimension
        distance=Distance.COSINE
    ),
    sparse_vectors_config={
        "bm25": SparseVectorParams(
            index=SparseIndexParams(
                on_disk=False  # keep in memory for query speed
            )
        )
    }
)
```

Sparse vectors are populated at ingestion time using Qdrant's built-in BM25 encoder applied to the chunk text. No external BM25 library required — Qdrant handles sparse vector generation from text internally when configured with `SparseIndexParams`.

Phase 1b testing checklist for hybrid search validation:

```
Exact name queries (BM25 dominant):
  □ "Wight" → returns Wight stat block as first result
  □ "Hold Person" → returns Hold Person spell entry as first result
  □ "reaction roll" → returns reaction roll table/procedure
  □ "morale check" → returns morale procedure section

Semantic queries (vector dominant):
  □ "how does surprise work" → returns surprise determination procedure
  □ "light and darkness rules" → returns vision/light section
  □ "what happens when a character dies" → returns death/0 HP procedure
  □ "dungeon stocking procedure" → returns relevant stocking sections

Mixed queries (both components contribute):
  □ "Wight energy drain mechanic" → Wight entry AND energy drain rules
  □ "cleric turning undead procedure" → turning table AND procedure text
```

All 12 test queries should return relevant first results before the Oracle agent is considered ready for live table use in Phase 1b.

Related ADRs: ADR-004 (two-tier RAG — hybrid search applied to both rules_global and adventure indexes), ADR-005 (chunking strategy — atomic procedure chunks and preserved section titles are BM25 anchors), ADR-006 (Qdrant — sparse vector index configuration alongside dense vector index), ADR-010 (Oracle tiered retrieval — hybrid search results are tier-sorted before display), ADR-019 (prompt architecture — procedure retrieval requirement in Play agent system prompt).
