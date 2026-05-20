---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Spell Books as Narrative Objects with Dedicated Obsidian Notes

## Context and Problem Statement

The ttrpg-agent system must track spellcasting resources for Magic-User and Illusionist characters in OSE Advanced Fantasy. In OSE, a Magic-User or Illusionist's spell book is not merely a mechanical resource tracker — it is a physical object in the game world with its own history, vulnerabilities, and narrative significance. Spell books can be lost, stolen, damaged, or destroyed, creating significant campaign events. They accumulate spells from multiple sources over time (starting spells, scrolls copied, spells purchased or found). A spell book lost to a river crossing or stolen by a rival Magic-User is a quest hook, not just a stat change. How should spell book content and state be tracked to serve both the mechanical requirements of daily spell memorization and the narrative potential of the spell book as a campaign artifact?

## Decision Drivers

* OSE RAW treats the spell book as a physical object — it can be lost, stolen, or destroyed, producing major mechanical and narrative consequences
* Magic-Users and Illusionists have distinct spell tracking needs: a persistent spell book (what spells are known) and a daily memorization record (what spells are prepared today)
* The spell book's acquisition history — which spells came from scrolls, which were copied from other books, which were starting spells — is narratively rich and mechanically relevant for campaign economics
* Individual spell condition within a book (intact, water damaged, partially legible) creates meaningful exploration stakes
* The player uses Gavin Norman's physical spell reference sheets for tick-based memorization tracking during play — the digital system should complement, not duplicate, this physical tool
* A spell book that becomes a named artifact (e.g. "The Grimoire of Ashen Pages") develops a relationship with the player that purely mechanical tracking cannot produce
* Druid and Cleric spell tracking is fundamentally different — no spell book, memorization chosen fresh each day from the full class list — and should not be conflated with Magic-User/Illusionist tracking

## Considered Options

* Track spell book contents in the character sheet note as a section
* Track spell book contents in a separate dedicated Obsidian note per character
* Track only daily memorization — assume spell book contains all known spells without tracking individual entries
* Track spell books as items in the character's inventory with no dedicated structure

## Decision Outcome

Chosen option: "Dedicated Obsidian note per spell book, treated as a narrative object", because it accurately reflects OSE's treatment of the spell book as a physical campaign artifact, enables the full range of narrative events (loss, theft, damage, destruction) to be mechanically tracked, and the separate note creates the cognitive and emotional weight that makes the spell book feel like a meaningful possession rather than a character sheet field.

### Consequences

* Good, because the spell book as a named, described object develops player attachment — losing it becomes a significant campaign event rather than a checkbox change
* Good, because spell acquisition history (source column) creates a rich record of how the character developed their arcane knowledge
* Good, because individual spell condition tracking (condition column) adds exploration stakes — water damage to a dungeon-found book is immediately meaningful
* Good, because the dedicated note can be destroyed, archived, or linked to quest hooks independently of the character note
* Good, because the character sheet note remains clean — it links to the spell book note rather than embedding all spell content
* Good, because Cleric and Druid tracking (memorization only, no spell book) is handled differently and cleanly on the character sheet — no confusion between spell book and non-spell book classes
* Bad, because an additional Obsidian note per spellcasting character increases vault note count — minor overhead, acceptable
* Bad, because the agent must manage two notes for spellcasting characters (character sheet + spell book) at every checkpoint — slightly more complex write logic
* Neutral, because the player's physical Gavin Norman spell reference sheets handle tick-based memorization during play — the digital spell book note is a persistent record, not a session-by-session tracking tool

### Confirmation

A spell book note is created by the agent when a Magic-User or Illusionist character is added to the roster. The note is created using the Spell Book template and linked from the character sheet note under the Spells section via wikilink: `[[Character Name — Spell Book]]` or a named title like `[[The Grimoire of Ashen Pages]]`.

The spell book note tracks:
* **Identity**: name, owner, class, physical description, current status and location
* **Contents**: per-level tables with spell name, source, and condition columns
* **History**: narrative log of how spells were acquired and notable events
* **Notes**: copying costs, research in progress, missing or damaged pages

The character sheet note's Spells section tracks only:
* Link to the spell book note
* Current physical location of the book (on person / stored at home base / etc.)
* Daily memorization for the current session (populated at session start, cleared at session end)
* Spell slot totals, used, and remaining (updated at every checkpoint)

The agent updates the spell book note when:
* A new spell is added (scroll copied, spell purchased, spell found)
* A spell's condition changes (water damage, partial destruction)
* The book's status changes (lost, stolen, recovered, damaged, destroyed)
* The book changes location (left at home base, given to an NPC, etc.)

When a spell book is lost or destroyed, the note status is updated to `lost` or `destroyed` and the note is moved to a `/spell_books/lost/` subfolder in the campaign vault — archived but preserved as campaign history. A lost spell book quest hook is noted in the session log.

## Pros and Cons of the Options

### Dedicated Obsidian note per spell book

* Good, because reflects OSE's treatment of spell books as physical objects
* Good, because enables full narrative event tracking — loss, theft, damage, destruction
* Good, because named spell books develop player attachment and campaign significance
* Good, because spell acquisition history is preserved as campaign record
* Good, because character sheet remains clean — link rather than embedded content
* Good, because lost/destroyed books are archived, not deleted — preserved as campaign history
* Neutral, because additional note per spellcasting character — minor vault overhead

### Track spell book contents in character sheet note

* Good, because single note per character — simpler vault structure
* Bad, because character sheet becomes very long for high-level Magic-Users with full spell books
* Bad, because no independent existence — a stolen spell book cannot be separated from the character note
* Bad, because the spell book loses its status as a distinct campaign artifact
* Bad, because condition and source tracking clutters the character sheet

### Track only daily memorization

* Good, because simplest implementation — only what's needed for session play
* Bad, because loses the acquisition history entirely — no record of how the character built their arcane knowledge
* Bad, because cannot track individual spell condition — dungeon-damaged books are indistinguishable from pristine ones
* Bad, because spell book loss or theft has no mechanical tracking consequence — just a note that it happened
* Bad, because conflicts with OSE RAW which distinguishes between spells in the spell book and spells memorized

### Track spell books as inventory items

* Good, because integrates with existing inventory tracking on character sheet
* Bad, because inventory items have no structure for spell lists, conditions, or acquisition history
* Bad, because treating a spell book as equivalent to a torch or iron ration strips it of narrative significance
* Bad, because daily memorization cannot be derived from an inventory entry

## More Information

Spell book template structure (full template defined in master design document):

```markdown
---
owner: [character name]
class: Magic-User | Illusionist
status: intact | damaged | lost | destroyed
location: on person | stored at [location name]
created: [in-game date acquired]
last_updated: [in-game date of last change]
---

# [Spell Book Name]
*(e.g. "The Grimoire of Ashen Pages" or "Aldric's Spell Book")*

## Description
## Contents (per-level tables: spell | source | condition)
## History
## Notes
```

Source column values and their narrative significance:

```
starting          — spells known at character creation
scroll:[title]    — copied from a specific scroll
purchased:[npc]   — bought from a named NPC or guild
found:[location]  — discovered in a dungeon or location
copied:[owner]    — copied from another character's spell book
research          — developed through original spell research
```

Condition column values:

```
intact            — fully legible, no damage
water damaged     — partially legible, 50% chance of miscast per OSE
scorched          — partially readable, requires careful study
partially legible — some words missing, GM adjudicates usability
destroyed         — completely unusable, spell is lost from book
```

The four spellcasting classes and their tracking approach:

| Class | Spell Book Note | Daily Memorization | Reversed Spells |
|-------|----------------|-------------------|-----------------|
| Magic-User | Yes — own note | From spell book only | No |
| Illusionist | Yes — own note | From spell book only | No |
| Cleric | No | From full class list | Yes — chosen at cast time |
| Druid | No | From full class list | Yes — chosen at cast time |

Cleric and Druid memorization is tracked only on the character sheet note under Memorized Spells — no spell book note is created. The reversed spell mechanic is handled by the Play agent at cast time — the player declares whether they are casting the normal or reversed version when the spell is cast, not at memorization time.

Related ADRs: ADR-007 (Obsidian — spell book notes are written and maintained in the vault), ADR-003 (hybrid state — spell slot used/remaining tracked in GameState and written to character note at checkpoint), ADR-016 (character import — spell book note created at character import for MU/Illusionist), ADR-019 (prompt architecture — Play agent system prompt includes spell book status in campaign context injection).
