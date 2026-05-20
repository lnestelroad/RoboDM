---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Turn Complexity Routing — Rules-Based Classifier Routing Play Agent Turns to Haiku or Sonnet

## Context and Problem Statement

The Play agent handles two fundamentally different types of turns within a single session. Mechanical turns involve combat math, resource tracking, roll adjudication, XP calculation, and inventory management — tasks requiring arithmetic precision, structured output, and deterministic behavior. Narrative turns involve scene description, NPC dialogue, exploration narration, world building, and dramatic moments — tasks requiring creative generation, atmospheric prose, and the old school Appendix N aesthetic. Using a premium model (Claude Sonnet 4.6) for every turn regardless of type is wasteful and adds unnecessary latency to mechanical turns that don't benefit from Sonnet's narrative capability. Using an efficient model (Claude Haiku 4.5) for every turn sacrifices narrative quality on the turns that matter most for immersion. How should the Play agent route individual turns to the appropriate model to optimize both quality and cost?

## Decision Drivers

* Narrative turns are the most visible quality dimension of the solo play experience — they must use the best available model
* Mechanical turns are precision tasks where model capability beyond accurate arithmetic and structured output provides no benefit
* Haiku 4.5 is significantly faster and cheaper than Sonnet 4.6 — routing mechanical turns to Haiku reduces cost by an estimated 40-60% over long campaigns
* The classifier must be fast — it runs before every turn and must not add perceptible latency
* Misclassification is recoverable — a narrative turn routed to Haiku produces lower quality prose but not incorrect output; a mechanical turn routed to Sonnet produces correct output at higher cost
* The classifier must be rules-based first — deterministic signal detection is faster and more reliable than LLM-based classification for this structured domain
* Hybrid turns (combat with significant narrative weight — boss fights, character death, dramatic reversals) must route to Sonnet — narrative quality matters even when mechanics are involved
* The routing decision must be transparent — the player should be able to see which model handled a given turn if they want to understand cost

## Considered Options

* No routing — single model for all Play agent turns
* LLM-based classifier — a small model classifies each turn before routing
* Rules-based classifier — deterministic signal detection routes turns based on input patterns
* Rules-based classifier with LLM fallback for ambiguous turns

## Decision Outcome

Chosen option: "Rules-based classifier with LLM fallback for ambiguous turns", because deterministic signal detection is fast, predictable, and correct for the majority of turns where the distinction is clear. An LLM fallback for genuinely ambiguous turns (where signals from both mechanical and narrative categories are present) prevents misclassification of important moments without adding latency to the majority of turns.

### Consequences

* Good, because the majority of turns are classified correctly with zero additional LLM calls — fast and cheap
* Good, because hybrid turns with ambiguous signals get LLM classification — important moments like boss fights receive Sonnet's narrative quality
* Good, because the classifier is a contained, independently testable component — routing logic is isolated from agent logic
* Good, because misclassification bias is toward Sonnet (safe default for ambiguous turns) — quality is never sacrificed for cost
* Good, because estimated 40-60% cost reduction over routing everything to Sonnet across long campaigns
* Bad, because rules-based classifiers require maintaining a signal list — new OSE mechanics or edge cases may require signal list updates
* Bad, because LLM fallback for ambiguous turns adds latency to those turns — acceptable given ambiguous turns are a minority
* Neutral, because classification accuracy is empirically tunable during Phase 1c testing — signal lists are not fixed permanently

### Confirmation

The turn classifier is implemented as a standalone function in the Play agent module. It takes the player's input string and the current GameState as inputs and returns a `TurnType` enum: `mechanical | narrative | hybrid`.

Rules-based signal detection:

```
MECHANICAL signals (route to Haiku, temperature 0.2)
Input contains any of:
  - Roll result numbers ("I rolled a 14", "rolled 6", "nat 20")
  - Direct combat actions without dramatic framing
    ("I attack the goblin", "I cast magic missile")
  - Resource queries ("how many spell slots", "what's my HP")
  - Inventory actions ("I pick up the sword", "I drop my torch")
  - Explicit mechanical queries ("what's my THAC0", "how much XP")
  - Short single-action inputs with no descriptive language (< 10 words)

GameState signals for mechanical routing:
  - active_combat: true AND no "dramatic" keywords in input
  - Previous turn was a roll prompt response (bare number input)

NARRATIVE signals (route to Sonnet, temperature 0.8)
Input contains any of:
  - Scene interaction language ("I look around", "I talk to", "I examine")
  - Exploratory actions ("I search", "I listen", "I move toward")
  - Dialogue initiation ("I say", "I ask", "I tell")
  - Emotional or descriptive language (adjectives, atmospheric words)
  - Out of combat movement and exploration
  - Longer inputs with descriptive framing (> 15 words)

HYBRID signals (route to Sonnet, temperature 0.8)
Triggered when BOTH mechanical and narrative signals present, OR:
  - Boss/named enemy combat (enemy name in active_combat matches
    a flagged "significant" NPC in GameState)
  - Character HP reaches 0 or below
  - Level up triggered this turn
  - First encounter with a major faction NPC
  - Player uses dramatic framing for a combat action
    ("I leap from the ledge and drive my blade down")
```

Ambiguous turn detection — LLM fallback triggers when:
* Both mechanical and narrative signals are present with equal weight
* Input length and content do not clearly favor either category
* GameState context is needed to determine significance (e.g. is this combat enemy a significant NPC?)

LLM fallback uses Claude Haiku 4.5 with a minimal classification prompt:

```
Classify this player input as mechanical, narrative, or hybrid.
GameState: [relevant fields only — active_combat, current_location]
Input: [player input]
Respond with exactly one word: mechanical, narrative, or hybrid.
```

Default on classifier failure: `narrative` — routes to Sonnet. Quality is never sacrificed for cost on a failure.

## Pros and Cons of the Options

### No routing — single model for all turns

* Good, because simplest implementation — no classifier to build or maintain
* Good, because consistent model behavior across all turns
* Bad, because forces a choice between quality (Sonnet everywhere) or cost (Haiku everywhere)
* Bad, because Sonnet for mechanical turns wastes capability and adds latency
* Bad, because Haiku for narrative turns produces noticeably lower quality prose
* Neutral, because acceptable as a starting point before the classifier is implemented — Phase 1c could start with Sonnet-only and add routing in a subsequent iteration

### LLM-based classifier

* Good, because handles nuanced classification that rules-based signals might miss
* Bad, because adds an additional LLM call before every turn — significant latency overhead
* Bad, because a classifier LLM call costs money — partially negates the cost savings from routing
* Bad, because classifier reliability depends on the classifying model's accuracy — introduces a failure mode
* Bad, because over-engineered for a domain where the signals are largely deterministic

### Rules-based classifier

* Good, because fast — deterministic signal detection adds microseconds, not seconds
* Good, because predictable — same input always produces same classification
* Good, because independently testable — unit tests cover signal patterns without LLM calls
* Bad, because brittle on edge cases — unusual player inputs may not match any signal pattern
* Bad, because requires maintenance — new mechanics or edge cases require signal list updates
* Neutral, because covers the majority of turns correctly for a well-defined domain like OSE

### Rules-based classifier with LLM fallback (chosen)

* Good, because fast for the majority of turns — rules-based covers clear cases immediately
* Good, because accurate for ambiguous turns — LLM fallback handles edge cases correctly
* Good, because safe default on failure — routes to Sonnet, quality never sacrificed
* Good, because independently testable and maintainable
* Neutral, because LLM fallback adds latency for ambiguous turns — acceptable minority of total turns

## More Information

Estimated turn type distribution over a typical OSE session:

```
Turn Type        Estimated %    Model        Rationale
─────────────────────────────────────────────────────────
Mechanical          45%         Haiku        Combat rounds, roll responses,
                                             resource checks, short actions
Narrative           40%         Sonnet       Exploration, dialogue, scene
                                             setting, NPC interaction
Hybrid              15%         Sonnet       Boss fights, dramatic combat,
                                             level up, character death
─────────────────────────────────────────────────────────
Haiku turns:        ~45%
Sonnet turns:       ~55%
Estimated cost vs Sonnet-only: ~40-50% reduction
```

The classification function signature and contract:

```python
def classify_turn(
    player_input: str,
    game_state: GameState,
    previous_turn_type: TurnType | None = None
) -> TurnType:
    """
    Classify a player input turn as mechanical, narrative, or hybrid.

    Returns TurnType enum value.
    Never raises — returns TurnType.narrative on any exception.
    Calls Haiku LLM only when rules-based signals are ambiguous.
    """
```

The `previous_turn_type` parameter enables context-aware classification — a bare number input ("14") following a roll prompt is always mechanical (roll result), even though "14" alone has no mechanical signals. This handles the most common misclassification risk: roll result inputs that look like non-inputs without context.

Phase 1c testing should include a classification accuracy audit:
* Run 50 representative player inputs through the classifier
* Manually verify each classification
* Identify any systematic misclassification patterns
* Adjust signal lists based on findings before full session testing

The classifier should be the first component tested in Phase 1c — its accuracy underpins both ADR-018 (model selection) and ADR-020 (temperature strategy). A poorly calibrated classifier degrades both cost optimization and output quality simultaneously.

Related ADRs: ADR-018 (LLM selection — Haiku and Sonnet assignments that the classifier routes between), ADR-019 (prompt architecture — structured reasoning pattern applies specifically to mechanical turns routed to Haiku), ADR-020 (temperature strategy — narrative and mechanical temperatures applied based on classifier output), ADR-002 (Pydantic AI — two model configurations within the Play agent for narrative and mechanical turns).
