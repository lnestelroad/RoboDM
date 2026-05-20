---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Character Import via Obsidian Character Sheet Note

## Context and Problem Statement

The ttrpg-agent system needs a reliable mechanism for introducing new characters — PCs, retainers, and hirelings — into the active campaign's GameState. OSE character creation is a procedural, dice-driven process involving ability score rolling, class selection, HP rolling, equipment purchasing, and spell selection for spellcasting classes. This process is tactile and physical — the player rolls dice, consults the rulebooks, and makes decisions at their desk with physical materials. The agent needs to receive the completed character data in a structured, reliable way and load it into the GameState Pydantic model without requiring the player to re-enter data in a different format. The player already uses Obsidian as their primary TTRPG record-keeping tool. How should completed characters be imported into the system with minimum friction and maximum accuracy?

## Decision Drivers

* The player explicitly prefers creating characters using physical books and dice — the tactile experience of OSE character creation should not be disrupted by digital tooling
* Character data must be reliably parseable by the agent at session start — structured YAML frontmatter in the character sheet note provides machine-readable fields without sacrificing human readability
* The player uses the OSE Underground character sheet (James V. West) as their physical reference — the Obsidian character sheet template mirrors this sheet's field layout exactly
* Obsidian is already the player's note-taking tool — creating a character sheet note is a natural part of their existing workflow
* The agent must be the sole updater of the character sheet note after import — the player updates their physical sheet, the agent keeps the digital note in sync
* The character sheet note must serve as the single source of truth for the agent — the physical sheet is the player's reference, the Obsidian note is the system's reference
* Multiple character types (PC, retainer, hireling) must be importable via the same mechanism with class-conditional sections handled gracefully
* A spell book note must be automatically created for Magic-User and Illusionist characters at import time

## Considered Options

* Guided character creation — agent walks the player through every creation step interactively, populating state directly
* Structured JSON/YAML import file — player fills out a template file, agent loads it directly into GameState
* Natural language description — player describes their character conversationally, agent extracts structured data
* Obsidian character sheet note — player fills out the character sheet template in their vault, agent reads it at session start

## Decision Outcome

Chosen option: "Obsidian character sheet note — player fills out the character sheet template in their vault, agent reads it at session start", because it preserves the physical dice-rolling experience the player explicitly prefers, integrates naturally into the existing Obsidian workflow, and the YAML frontmatter provides reliable structured data for the agent to parse without requiring a separate file format. The Obsidian note becomes the persistent digital twin of the physical character sheet.

### Consequences

* Good, because the tactile character creation experience with physical dice and rulebooks is completely preserved
* Good, because filling out the Obsidian template mirrors filling out the physical Underground sheet — familiar field layout, natural workflow
* Good, because YAML frontmatter provides structured machine-readable data for reliable agent parsing
* Good, because the character sheet note serves as the single source of truth for all future agent updates — no reconciliation between multiple sources
* Good, because the same import mechanism works for PCs, retainers, and hirelings — one consistent workflow regardless of character type
* Good, because a spell book note is automatically created by the agent for MU/Illusionist characters at first import — the player only needs to fill in the spell book contents
* Bad, because the player must manually fill out the Obsidian template — a data entry step that could theoretically be automated
* Bad, because YAML frontmatter parsing errors (typos, formatting mistakes) could cause import failures — the agent needs robust error handling and clear error messages
* Neutral, because the physical sheet and the Obsidian note are maintained separately after import — the player updates the physical sheet during play, the agent updates the Obsidian note at checkpoints. These two sources of truth must be explicitly understood by the player as having distinct roles.

### Confirmation

The character import process at session start:

1. Agent reads the campaign config YAML to identify all characters in `active_characters` roster
2. For each character, agent reads the corresponding Obsidian character sheet note from `characters_folder`
3. Agent parses YAML frontmatter for structured fields (name, class, level, XP, HP, AC, etc.)
4. Agent parses markdown body for tabular data (ability scores, saving throws, to-hit matrix, equipment)
5. Agent validates parsed data against the `Character` Pydantic model — reports any missing required fields with clear error messages
6. Agent loads validated character data into the session's `GameState` model
7. For Magic-User or Illusionist characters: agent checks for existing spell book note — if absent, creates one from the Spell Book template with a prompt to the player to populate spell contents
8. Agent presents session start summary including all loaded characters and their current status

Import validation rules:
* Required frontmatter fields: `character_name`, `class`, `level`, `xp`, `status`, `role`
* Required body fields: ability scores table, saving throws table, to-hit matrix, current HP
* Warning (not error) for: missing equipment, empty spell slots for spellcasters, missing retainer info for retainers
* Fatal error (stops import): unparseable YAML frontmatter, missing character note file, unrecognized class name

The player is responsible for keeping their physical Underground sheet synchronized with the Obsidian note after each session — the agent writes digital updates, the player transcribes relevant changes (HP, XP, new equipment) to the physical sheet before the next session. This division of responsibility should be clearly communicated in the project README.

New character addition mid-campaign:
* Player creates a new character sheet note in the campaign's `characters_folder`
* Player adds the character to `active_characters` in the campaign config YAML
* Next session start automatically picks up the new character via the standard import process
* No special "add character" command required — the campaign config roster is the source of truth

## Pros and Cons of the Options

### Obsidian character sheet note (chosen)

* Good, because preserves physical dice-rolling and book-consulting experience
* Good, because integrates naturally into existing Obsidian workflow
* Good, because YAML frontmatter is structured and reliably parseable
* Good, because single source of truth for agent updates after import
* Good, because same mechanism for all character types
* Neutral, because requires player to fill out template manually — one-time effort per character

### Guided character creation

* Good, because agent could theoretically automate parts of the process
* Bad, because disrupts the tactile physical character creation experience the player explicitly prefers
* Bad, because OSE character creation requires dice rolls the player makes physically — the agent cannot observe these
* Bad, because most complex implementation — the agent must know every class's creation procedure in detail
* Bad, because explicitly rejected by the player in favor of physical creation

### Structured JSON/YAML import file

* Good, because machine-readable by design — no markdown parsing required
* Bad, because separate file format from Obsidian notes — requires maintaining two representations
* Bad, because not human-readable in a pleasant way — filling out a JSON file is less natural than filling out a markdown template
* Bad, because does not integrate with Obsidian — the player loses the app experience for character sheets
* Neutral, because technically equivalent to the YAML frontmatter approach but without the human-readable markdown body

### Natural language description

* Good, because lowest friction input — player describes their character conversationally
* Bad, because extraction reliability is lower than structured YAML parsing — subtle errors in stat interpretation are hard to detect
* Bad, because ambiguous descriptions require clarifying questions — adds friction to session start
* Bad, because no persistent structured record — the description must be re-parsed every session or cached in a non-standard format
* Bad, because character sheets have many precise numerical fields where natural language is unnecessarily imprecise

## More Information

The physical to digital workflow for new characters:

```
Step 1 — Physical Creation (player, at desk with books and dice)
  Roll ability scores (3d6 in order per OSE RAW)
  Choose class based on scores and preference
  Roll HP (class HD)
  Calculate derived stats (AC, THAC0, saving throws, to-hit matrix)
  Purchase starting equipment (roll starting gold, consult equipment lists)
  For MU/Illusionist: select starting spells per class rules
  Name the character

Step 2 — Digital Entry (player, in Obsidian)
  Copy character sheet template to campaigns/[slug]/characters/
  Name the file: [character-name].md
  Fill out YAML frontmatter with character metadata
  Fill out ability scores table
  Fill out saving throws table
  Fill out to-hit matrix (THAC0 derived values for AC 9 through 0)
  Fill out equipment and wealth
  For spellcasters: fill out spell slots and memorized spells
  Add character to active_characters in campaign config YAML

Step 3 — Agent Import (automatic at next session start)
  Agent reads and validates the character sheet note
  Agent loads character into GameState
  Agent creates spell book note if applicable
  Agent presents character in session start summary
```

The to-hit matrix field deserves special attention during import — it is a table of 10 values (rolls needed to hit AC 9 through AC 0) derived from THAC0. The agent should validate that the matrix values are arithmetically consistent with the THAC0 value in the frontmatter and flag any discrepancies. A common player error is miscalculating one or more matrix entries, which would cause incorrect combat adjudication during play.

THAC0 validation formula: `roll_needed_for_AC_X = THAC0 - X`
Example: THAC0 19, target AC 5 → roll needed = 19 - 5 = 14

Character note file naming convention:

```
Standard: [character-name-lowercase-hyphenated].md
  e.g. aldric-the-bold.md, mira-shadowstep.md
Spell book: [character-name]-spellbook.md
  e.g. aldric-the-bold-spellbook.md
  Or named: the-grimoire-of-ashen-pages.md (if named artifact)
```

Related ADRs: ADR-003 (hybrid state — character import populates the GameState Pydantic model), ADR-007 (Obsidian — character sheet notes live in the vault, agent is the sole updater after import), ADR-012 (wealth model — personal wealth section of character sheet imported alongside stats), ADR-015 (spell books — spell book note created automatically for MU/Illusionist at import time), ADR-019 (prompt architecture — parsed character data injected into GameState, never re-parsed from context).
