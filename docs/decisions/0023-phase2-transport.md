---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Phase 2 Communication Pattern — SSE Streaming for Play and Mentor, REST for Oracle and Prep

## Context and Problem Statement

Phase 2 of the ttrpg-agent system replaces the CLI display layer with a FastAPI backend and web frontend while keeping all four agents, tools, and state management completely unchanged (ADR-017). The four agents have fundamentally different response characteristics that affect which communication pattern serves them best. The Play agent produces long narrative responses where seeing tokens appear as they are generated significantly improves immersion — waiting 8-10 seconds for a complete response before seeing anything breaks the flow of a live session. The Oracle agent produces short terse reference lists that complete in under 3 seconds — streaming provides no perceptible benefit. The Mentor agent produces structured debrief reports that may be lengthy — streaming improves the reading experience. The Prep agent produces structured content written to Obsidian — the result is a file, not a stream of tokens to read. Which communication pattern should each agent use in Phase 2 to match transport to response characteristics?

## Decision Drivers

* Play agent narrative responses are long — 200-500 tokens of atmospheric prose — and streaming token-by-token dramatically improves immersion versus waiting for the complete response
* Play agent roll prompts must appear immediately — the player should see the roll request as soon as it is generated, not after the entire turn completes
* Oracle agent responses are terse and fast — under 3 seconds, under 100 tokens — streaming adds complexity with no user experience benefit
* Mentor agent debrief responses can be long — structured analysis of an entire session — streaming improves readability as sections appear progressively
* Prep agent output is written to Obsidian files — the user experience is "file created" not "watching tokens appear" — streaming is irrelevant
* WebSockets are bidirectional — the Play agent needs the player to send roll results back during a streaming response, which WebSockets handle but SSE does not natively
* SSE is simpler than WebSockets — unidirectional server push with standard HTTP, easier to implement and debug
* The Play agent's roll prompt pattern (agent streams narrative, pauses for roll, player sends number, agent resumes) requires careful handling regardless of transport choice
* Phase 2 is a planned future milestone — the transport layer must be designed now but implemented later, so simplicity and clarity of the design matter

## Considered Options

* REST for all agents — simple request/response, no streaming
* WebSockets for all agents — full bidirectional streaming
* SSE for all agents — server-sent event streaming for all responses
* SSE for Play and Mentor, REST for Oracle and Prep — matched to response characteristics

## Decision Outcome

Chosen option: "SSE for Play and Mentor, REST for Oracle and Prep", because matching transport to response characteristics maximizes user experience for each agent without over-engineering agents that don't benefit from streaming. The Play agent's roll prompt bidirectional requirement is handled by a hybrid pattern — SSE for agent output, REST POST for player roll input — which is simpler than full WebSockets and adequate for the turn-based nature of TTRPG play.

### Consequences

* Good, because Play agent narrative tokens appear as generated — immersion is preserved, no waiting for complete responses
* Good, because roll prompts appear immediately in the stream — the player sees the ► Roll prompt as soon as the agent generates it
* Good, because Mentor debrief sections appear progressively — long debrief reports are readable as they generate
* Good, because Oracle uses simple REST — fast, stateless, no streaming overhead for a sub-3-second response
* Good, because Prep uses REST — the result is a file written to Obsidian, confirmed by a simple success response
* Good, because SSE is simpler than WebSockets — standard HTTP, easier to implement, debug, and proxy
* Good, because the hybrid SSE + REST POST pattern for Play turns is adequate for turn-based TTRPG interaction cadence
* Bad, because the Play agent's turn interaction requires two HTTP connections (SSE stream for output + REST POST for roll input) — slightly more complex than a single WebSocket connection
* Bad, because SSE does not support true bidirectional communication — the hybrid pattern is a workaround, not an ideal solution
* Neutral, because Phase 2 is a future milestone — this ADR defines the design, implementation comes later

### Confirmation

Phase 2 FastAPI endpoint design:

```
Play Agent endpoints
  GET  /play/session/{campaign_slug}    SSE stream — establish session connection
  POST /play/turn/{session_id}          REST — submit player action or roll result
  POST /play/session/{session_id}/end   REST — end session explicitly
  GET  /play/session/{session_id}/state REST — retrieve current GameState

Oracle Agent endpoints
  POST /oracle/query                    REST — submit query, receive reference list
  GET  /oracle/status                   REST — health check

Mentor Agent endpoints
  POST /mentor/debrief                  SSE stream — session debrief generation
  POST /mentor/qa                       SSE stream — Q&A response
  GET  /mentor/sessions/{campaign_slug} REST — list available session logs

Prep Agent endpoints (Phase 3)
  POST /prep/generate                   REST — generate content, write to Obsidian
  GET  /prep/status/{job_id}            REST — check generation job status
```

Play agent turn interaction pattern (hybrid SSE + REST):

```
1. Client establishes SSE connection to GET /play/session/{campaign_slug}
   → Server streams session start summary as SSE events
   → Server streams first narrative turn as SSE events
   → Server streams roll prompt event if roll required:
     event: roll_prompt
     data: {"die_type": "d20", "modifier": 2, "reason": "attack roll"}

2. Client receives roll_prompt event → displays roll prompt to player
   → Player rolls physical dice → player enters result
   → Client sends POST /play/turn/{session_id} with roll result:
     {"type": "roll_result", "value": 14}

3. Server receives roll result → continues narrative stream as SSE events
   → Streams outcome narration
   → Streams next turn prompt or roll prompt as needed

4. Cycle continues for duration of session
```

SSE event types for Play agent stream:

```
event: narrative       → data: {"text": "...", "is_complete": false}
event: narrative       → data: {"text": "...", "is_complete": true}
event: roll_prompt     → data: {"die_type": "d20", "modifier": 2, "reason": "..."}
event: mentor_note     → data: {"text": "..."}  # only when mentor mode ON
event: state_update    → data: {"hp": {...}, "xp": {...}}  # mechanical updates
event: checkpoint      → data: {"saved": true, "timestamp": "..."}
event: session_end     → data: {"summary": "...", "session_number": 3}
event: error           → data: {"message": "..."}
```

The SSE stream is never closed between turns during an active session — it remains open as a persistent connection for the duration of the session. Roll prompts interrupt the narrative stream and wait for a REST POST before continuing — the server holds the SSE connection open during this wait.

## Pros and Cons of the Options

### REST for all agents

* Good, because simplest implementation — standard request/response for everything
* Good, because stateless — no persistent connections to manage
* Bad, because Play agent narrative responses require 8-10 second waits before any content appears
* Bad, because roll prompts cannot appear mid-response — the entire turn must complete before the player sees anything
* Bad, because immersion is significantly degraded — a solo play session over REST feels like waiting for a server, not talking to a DM
* Neutral, because acceptable for Oracle and Prep where response characteristics don't benefit from streaming

### WebSockets for all agents

* Good, because true bidirectional — Play agent can stream output while simultaneously receiving roll results
* Good, because single persistent connection handles both directions — no hybrid pattern needed
* Bad, because significantly more complex than SSE — WebSocket connection management, reconnection handling, message framing
* Bad, because Oracle and Prep don't benefit from bidirectionality — WebSockets add complexity for no gain
* Bad, because WebSocket proxying and load balancing is more complex than HTTP SSE — relevant if ever hosted
* Bad, because over-engineered for a turn-based interaction cadence — TTRPG turns are seconds apart, not milliseconds

### SSE for all agents

* Good, because consistent transport — one pattern for everything
* Bad, because Oracle and Prep don't benefit from streaming — adds complexity for no user experience gain
* Bad, because Prep output is a file write to Obsidian — streaming the file creation process to the browser is not useful
* Neutral, because technically viable but unnecessarily uniform

### SSE for Play and Mentor, REST for Oracle and Prep (chosen)

* Good, because transport matched to response characteristics — streaming where it matters, REST where it doesn't
* Good, because SSE simpler than WebSockets for the primary use case
* Good, because Oracle REST is the simplest possible implementation for a stateless query
* Good, because Prep REST with job status polling handles async file generation cleanly
* Neutral, because hybrid SSE + REST POST for Play turns adds minor complexity — justified by turn-based TTRPG interaction cadence

## More Information

The roll prompt handling pattern is the most non-obvious aspect of this design. Standard SSE is unidirectional — the server pushes events, the client cannot send data back on the same connection. The hybrid pattern (SSE for output, REST POST for input) works for TTRPG play specifically because:

```
TTRPG turn cadence:
  Agent narrates → player reads (2-5 seconds)
  Roll prompt appears → player picks up dice (5-10 seconds)
  Player rolls → player reads result → player types number (5-10 seconds)
  Client sends POST → server resumes stream (immediate)

Total gap between SSE stream pause and POST: 10-20 seconds
```

A 10-20 second gap between server stream events is well within HTTP keep-alive timeout defaults. The SSE connection remains open during this pause without any special handling. This is fundamentally different from a real-time application (chat, game, video) where bidirectional millisecond communication is required — TTRPG's human-paced turn cadence makes the hybrid pattern practical.

Reconnection handling for the Play agent SSE stream:

```
SSE has built-in reconnection via the Last-Event-ID header.
Each SSE event includes an id field: the session turn number.
On reconnection, the server replays any events since Last-Event-ID.
Session state is loaded from SQLite on reconnection — no state loss.
The player sees a "reconnected — continuing from turn N" message.
```

This reconnection pattern means a browser refresh or network hiccup during a session does not lose any game state — SQLite is the ground truth, SSE events are the delivery mechanism.

Phase 2 frontend considerations informed by this transport design:
* Play agent view: scrolling narrative panel with streaming text, roll prompt modal, state sidebar
* Oracle view: simple form with results table — no streaming needed
* Mentor view: streaming debrief sections with progressive rendering
* All views share a session management panel (campaign selection, status indicators)

Related ADRs: ADR-001 (four agents — transport assigned per agent), ADR-003 (hybrid state — SQLite ground truth enables SSE reconnection without state loss), ADR-013 (CLI framework — Phase 1 display layer replaced by this transport in Phase 2), ADR-017 (display layer isolation — Phase 2 builds new display layer consuming same Pydantic result types), ADR-018 (LLM selection — SSE streaming works with Pydantic AI's streaming response support for all configured models).
