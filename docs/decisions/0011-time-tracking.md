---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# One-to-One Time Tracking with Soft Enforcement and Campaign Calendar in Obsidian

## Context and Problem Statement

The ttrpg-agent system uses the One-to-One (1:1) time system for solo OSE play — one real-world day corresponds to one in-game day. This creates meaningful mechanical consequences: characters who adventured today are unavailable tomorrow, downtime activities take real calendar days to complete, and the game world advances even when the player is not actively playing. The system must track both real-world dates and in-game dates, maintain character availability per the 1:1 constraint, and manage ongoing downtime activities from On Downtime and Demesnes. However, real life is unpredictable — the player may miss days, play catch-up, or need to override the system for practical reasons. How strictly should the 1:1 constraint be enforced, and where should the authoritative date tracking live?

## Decision Drivers

* The 1:1 time system is the chosen play style — the system must actively support and track it, not ignore it
* Character availability dates are mechanical facts that affect who can play on any given session
* Downtime activity completion dates are derived from real-world calendar advancement — On Downtime and Demesnes procedures depend on accurate date tracking
* Real life interrupts play — the player may not play for a week, may play catch-up, or may need to adjust dates for practical reasons
* Hard enforcement (agent refuses to let unavailable characters play) is punitive for a personal solo system the player built themselves
* The campaign calendar must be human-readable between sessions — the player should be able to see at a glance who is available and what activities are completing
* Multiple characters have independent availability dates — tracking this in the player's head is cognitive overhead that the agent should absorb
* The authoritative date source must be queryable by the agent at session start without ambiguity

## Considered Options

* Hard enforcement — agent refuses to allow play with unavailable characters, calendar is immutable
* No enforcement — agent tracks dates informally but imposes no restrictions, purely advisory
* Soft enforcement — agent tracks dates authoritatively, flags violations, never hard blocks, player can override
* Player-managed tracking — player tracks dates manually, agent only asks "who is available today" at session start

## Decision Outcome

Chosen option: "Soft enforcement — agent tracks dates authoritatively, flags violations, never hard blocks, player can override", because it respects the 1:1 system as a meaningful play constraint while acknowledging that a personal solo system should serve the player, not constrain them punitively. The agent maintains the authoritative calendar and flags when 1:1 rules are being bent, preserving the spirit of the system without making it a source of frustration.

### Consequences

* Good, because the agent absorbs the cognitive overhead of tracking availability dates for every company member
* Good, because downtime activity completions are automatically resolved at session start — no manual calculation needed
* Good, because the campaign calendar in Obsidian gives the player a human-readable at-a-glance view between sessions
* Good, because soft enforcement preserves player agency — the player built this system and can override it when life requires
* Good, because the agent flagging violations (rather than silently ignoring them) keeps the player honest with themselves about the 1:1 constraint
* Bad, because soft enforcement means the system cannot guarantee 1:1 compliance — players who want strict enforcement must self-discipline
* Neutral, because the authoritative date source (campaign config YAML) must be manually updated if the player plays catch-up or adjusts dates — the agent cannot infer real-world date changes automatically

### Confirmation

Both `current_ingame_date` and `current_realworld_date` are stored in the campaign config YAML as the authoritative source. The agent updates both at every checkpoint. At session start, the agent performs a 1:1 compliance check:

1. Load `current_realworld_date` from campaign config
2. Compare to actual current date (system clock)
3. If gap exists, calculate in-game days elapsed and update `current_ingame_date` accordingly
4. Check each character's `availability_date` against updated `current_ingame_date`
5. Flag any unavailable characters in the session start summary — do not refuse play
6. Resolve any downtime activities whose completion date has passed — write results to Obsidian and Company Ledger
7. Present the player with a session start summary: available characters, resolved downtime, pending activities

The agent never refuses to start a session or restricts character selection based on availability dates. It presents the information and flags any constraint violations clearly, then proceeds with whatever the player decides.

The campaign calendar note in Obsidian is a human-readable log updated at every checkpoint — it is derived from the campaign config YAML, not the authoritative source itself.

## Pros and Cons of the Options

### Hard enforcement

* Good, because fully preserves the 1:1 system as intended — no drift possible
* Good, because creates genuine stakes — characters cannot be played out of turn
* Bad, because punitive for a personal solo system — the player built this tool, it should serve them
* Bad, because real life interruptions (illness, travel, work) become mechanical penalties
* Bad, because no escape valve — a single missed week locks out characters with no recourse
* Bad, because the player is the only user — enforcement mechanisms protect against no one

### No enforcement

* Good, because maximum flexibility — player plays whoever they want whenever
* Bad, because defeats the purpose of adopting the 1:1 system in the first place
* Bad, because agent provides no value in tracking dates if it imposes no structure
* Bad, because downtime activity resolution has no reliable date anchor
* Bad, because character availability becomes meaningless — the company model loses its strategic depth

### Soft enforcement — agent tracks, flags, never blocks

* Good, because date tracking is authoritative and accurate — agent does the cognitive work
* Good, because flags preserve awareness of 1:1 constraints without punishing the player
* Good, because downtime activities are automatically resolved at session start
* Good, because player retains override authority — built-in escape valve for real-life interruptions
* Neutral, because relies on player self-discipline to respect flags — appropriate for a solo personal system

### Player-managed tracking

* Good, because simplest agent implementation — no date logic needed
* Bad, because transfers cognitive overhead back to the player — defeats the purpose of the agent
* Bad, because downtime activity resolution requires manual calculation by the player
* Bad, because no authoritative source — date drift accumulates without correction
* Bad, because company management depth (On Downtime and Demesnes integration) is significantly diminished

## More Information

The One-to-One time system creates three categories of date-dependent mechanics that the agent must track and resolve:

```
Category 1 — Character Availability
  Each character has availability_date in campaign config
  Set to: last_session_ingame_date + recovery_days
  Recovery days determined by: injury, spell casting, travel
  Agent flags at session start if availability_date > current_ingame_date
  Player decides whether to respect the flag

Category 2 — Downtime Activities (On Downtime and Demesnes)
  Each activity has: character, activity_type, started_date, completion_date
  Tracked in Company Ledger under "Active Downtime Activities"
  At session start: agent checks all activities whose completion_date has passed
  Resolved activities: results calculated per On Downtime and Demesnes rules
  Results written to: character note, Company Ledger, session log
  Agent suggests new downtime activities based on available days and character stats

Category 3 — World Advancement
  In-game date advances even between sessions
  World events, NPC schedules, faction activities continue on the calendar
  Agent uses current_ingame_date to inform NPC availability and world state
  Seasonal effects (weather, daylight hours) derived from in-game date
```

Session start sequence for date-dependent mechanics:

```
1. Load current_realworld_date from campaign config
2. Compare to system clock — calculate days elapsed since last session
3. Advance current_ingame_date by elapsed days
4. Update campaign config YAML with new dates
5. Check character availability_dates — flag unavailable characters
6. Resolve completed downtime activities — write results to Obsidian
7. Suggest new downtime activities for available downtime days
8. Present session start summary to player
9. Await player character selection and session intent
```

The campaign calendar note in Obsidian serves as a human-readable log of the date tracking. Format:

```markdown
## Campaign Calendar
| Real World Date | In-Game Date | Event |
|----------------|--------------|-------|
| 2026-05-17     | Year 1, Day 14 | Session 3 — The Black Barrow |
| 2026-05-18     | Year 1, Day 15 | Downtime — Aldric carousing |
| 2026-05-19     | Year 1, Day 16 | Downtime — Mira weapon training |
```

Related ADRs: ADR-003 (hybrid state — campaign config YAML is the authoritative date store), ADR-007 (Obsidian — campaign calendar note updated at every checkpoint), ADR-010 (company management — downtime activities tracked in Company Ledger), ADR-012 (individual wealth — downtime activity costs deducted from personal wealth).
