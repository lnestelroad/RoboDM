---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Oracle Agent — All Sources Returned with Tiered Source Prioritization

## Context and Problem Statement

The Table Oracle agent serves as a real-time reference librarian at a live game table, answering queries about rules, random tables, monster stats, and procedures from the player's entire PDF library. Unlike the Play agent which retrieves context to inform narrative decisions, the Oracle agent's primary output is a list of source references — telling the player exactly where in their physical or digital books to find the answer. When a query matches content in multiple sources (which is common given the library contains overlapping coverage across OSE core rules, supplements, procedural tools, and periodicals), the Oracle must decide how many results to return and in what order. A poorly ordered or truncated result set forces the player to mentally re-sort references mid-session, breaking game flow. How should Oracle retrieval results be ordered and bounded to maximize usefulness at a live table?

## Decision Drivers

* The player explicitly wants all matching sources returned — complete information at a glance is preferred over a curated short list
* Core OSE rules are the authoritative answer — supplements and procedural tools are secondary; the player's eyes should land on the canonical answer first
* The library has genuine redundancy — dungeon stocking, reaction rolls, and encounter procedures appear in multiple sources at different levels of depth and complexity
* The player values knowing they have options — a simple fast procedure vs a comprehensive detailed one — and wants to choose based on the current situation at the table
* Results must be scannable in under 3 seconds — ordering and formatting matter as much as content
* The Oracle is stateless — no session context, no campaign state — just query in, references out
* Source credibility varies by tier — a Carcass Crawler optional rule should never appear before the core OSE ruling on the same topic

## Considered Options

* Return top 1 — single best match only, fastest to scan, least complete
* Return top 3 — curated short list, agent picks best fits per tier
* Return all matches unordered — complete but requires mental sorting by player
* Return all matches ordered by relevance score — semantic similarity ordering, no editorial priority
* Return all matches ordered by source tier then relevance — complete, editorially prioritized, scannable

## Decision Outcome

Chosen option: "Return all matches ordered by source tier then relevance", because the player explicitly wants complete information and the tier ordering ensures the canonical OSE answer always appears first without requiring any mental sorting. The combination of completeness and editorial priority maximizes usefulness at a live table where time and cognitive load are both constrained.

### Consequences

* Good, because the player sees every relevant source — no useful reference is hidden by an arbitrary cap
* Good, because core OSE results always appear before supplements — canonical answer is always first
* Good, because knowing multiple options exist (fast procedure vs comprehensive one) enables situational choice at the table
* Good, because tier ordering is deterministic — the same query always produces the same ordering, building player familiarity over time
* Good, because complete results mean the Oracle doubles as a discovery tool — the player learns what resources they have for a given topic
* Bad, because a query with many matching sources could produce a long result list that takes more than 3 seconds to scan
* Bad, because returning all matches may include tangentially relevant results that add noise
* Neutral, because the player can always ignore lower-tier results — more information with clear structure is preferable to less information with no context

### Confirmation

The Oracle retrieval tool queries Qdrant using hybrid search (vector + BM25) against `rules_global` and optionally `adventure_{campaign_slug}`. Results are post-processed before display:

1. Filter out results below a minimum relevance threshold (configurable, default 0.6) to exclude tangentially related content
2. Group results by `tier` field (1, 2, 3, 4)
3. Within each tier, sort by relevance score descending
4. Flatten groups in tier order: all Tier 1 results first, then Tier 2, then Tier 3, then Tier 4
5. Format each result as: `[TIER LABEL] Source Title — p.XX, "Section Name"\nOne sentence description of relevance`
6. Return formatted list — no cap on result count

Tier labels in output:
* Tier 1: `[CORE]`
* Tier 2: `[SUPPLEMENT]`
* Tier 3: `[PROCEDURAL]`
* Tier 4: `[OPTIONAL]`

If zero results exceed the relevance threshold, the Oracle responds: "No matching sources found in your library for this query." — never a hallucinated answer.

## Pros and Cons of the Options

### Return top 1 — single best match

* Good, because fastest to scan — one result, instant
* Good, because simplest implementation — no ordering logic needed
* Bad, because hides the existence of supplemental options — player doesn't know alternatives exist
* Bad, because "best match" by relevance score alone does not respect source authority — a Carcass Crawler result could outscore the core OSE ruling
* Bad, because eliminates the discovery value of the Oracle as a library tool

### Return top 3 — curated short list

* Good, because short enough to scan quickly
* Good, because agent selects the most relevant per tier
* Bad, because agent selection introduces subjectivity — the "best" three may not match what the player needs for the specific situation
* Bad, because still hides sources the player may want to know about
* Bad, because the player explicitly requested all sources — this option contradicts that preference

### Return all matches unordered

* Good, because complete — no source hidden
* Bad, because requires mental sorting by the player — cognitive overhead at a live table
* Bad, because a Carcass Crawler optional rule could appear before the core OSE answer
* Bad, because scanning an unordered list of 8 results under time pressure is difficult

### Return all matches ordered by relevance score only

* Good, because complete
* Good, because highest-relevance results appear first
* Bad, because relevance score does not respect source authority — optional rules can outscore core rules on narrow queries
* Bad, because ordering is not predictable — different queries produce different tier orderings, no consistent mental model

### Return all matches ordered by source tier then relevance

* Good, because complete — every matching source visible
* Good, because editorially prioritized — core OSE always first regardless of relevance score
* Good, because deterministic and learnable — player builds familiarity with the ordering over time
* Good, because scannable — clear tier labels allow eyes to jump directly to desired tier
* Neutral, because potentially long result lists for broad queries — mitigated by relevance threshold filter

## More Information

Source tier definitions and the rationale for the ordering:

```
Tier 1 — CORE
  OSE Advanced Player's Tome
  OSE Advanced Referee's Tome
  OSE SRDs
  Rationale: These are RAW. Any ruling here is authoritative.
             Always consulted first regardless of query.

Tier 2 — SUPPLEMENT
  On Downtime and Demesnes
  Old School Armory
  Rationale: Official supplements that extend core rules.
             Authoritative within their domain but subordinate
             to core rules where overlap exists.

Tier 3 — PROCEDURAL
  Tome of Adventure Design
  Sandbox Generator
  Rationale: Third-party procedural tools. Valuable for
             random tables and generation procedures but
             not authoritative on OSE rules questions.

Tier 4 — OPTIONAL
  Carcass Crawler Issues (tagged by issue number)
  Rationale: Optional rules and supplemental content.
             Explicitly opt-in per campaign. Always shown
             last so core rules are never obscured.
```

The minimum relevance threshold (default 0.6) is the primary mechanism for excluding tangentially related content. This value should be tuned during Phase 1b testing — if Oracle results for specific queries include irrelevant entries, raise the threshold. If relevant sources are being excluded, lower it. The threshold is configurable in `OracleAgentSettings` (ADR-008).

Example output for query "reaction roll procedure":

```
[CORE] OSE Advanced Referee's Tome — p.96, "Reactions"
2d6 reaction table used when monster reaction is not predetermined.
Core procedure — start here.

[CORE] OSE Advanced Referee's Tome — p.112, "Encounter Reactions"
Contextual guidance for applying reaction results in wilderness
and dungeon encounters.

[OPTIONAL] Carcass Crawler #1 — p.8, "Extended Reactions"
Expanded reaction table with additional nuanced results.
Stack on top of core procedure if desired.

[PROCEDURAL] Tome of Adventure Design — p.44, "NPC Motivation"
NPC motivation tables to inform reaction context and behavior.
```

Related ADRs: ADR-001 (Oracle is a separate agent — stateless, no session context), ADR-004 (two-tier RAG — Oracle queries rules_global primarily), ADR-006 (Qdrant — tier field in payload schema enables tier-based ordering), ADR-022 (hybrid search — BM25 improves exact name matching for Oracle queries).
