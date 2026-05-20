---
status: accepted
date: 2026-05-17
decision-makers: Project Owner
consulted: Claude (Anthropic)
informed: N/A
---

# Individual Character Wealth Separate from Company Treasury

## Context and Problem Statement

The ttrpg-agent system manages a roster-based company of adventurers operating under the One-to-One time system. The company accumulates wealth through expeditions — gold recovered from dungeons, rewards from patrons, and sale of discovered items. In OSE, gold recovered directly drives XP advancement (1 GP = 1 XP for most classes), making the distribution of wealth a mechanically significant decision. The company also has shared expenses — lodging at the home base, hireling wages, supply costs, and bribes. If all wealth is pooled into a single company treasury, a high-level character recovering a large haul would disproportionately advance low-level characters beyond what they earned, distorting the natural OSE progression curve. How should wealth be structured to accurately track XP eligibility, support individual character spending, and maintain company shared expenses without creating an accounting burden for the player?

## Decision Drivers

* OSE XP-for-gold mechanic requires knowing each character's individual gold take to award correct XP
* Higher-level characters recover larger shares of expedition wealth — pooling would artificially accelerate low-level character advancement
* Characters have personal spending decisions independent of company expenses — a Fighter buying better armor vs a Magic-User funding spell research
* Company shared expenses (lodging, hirelings, supplies) must be tracked separately from individual wealth
* Tithes and taxes reduce XP-eligible gold per RAW — Clerics tithe to their church, some settlements tax returning adventurers — these are per-character deductions not company expenses
* The agent must be the sole writer of wealth records — the player should not manually update ledgers
* The wealth model must support the full On Downtime and Demesnes economy — carousing costs, training fees, stronghold investments are per-character expenditures
* Complete audit trail required — every gold piece movement should be traceable for both mechanical accuracy and narrative richness

## Considered Options

* Single company treasury — all wealth pooled, XP calculated from total haul divided equally
* Individual wealth only — no shared pool, all expenses split per character each transaction
* Two-layer model — shared company treasury for expenses + individual character wealth for XP tracking and personal spending
* Full accounting — company treasury + individual wallets + per-expedition share ledger with complete audit trail

## Decision Outcome

Chosen option: "Two-layer model with full audit trail — shared company treasury for expenses + individual character wealth + per-expedition share ledger", because it accurately preserves the OSE XP-for-gold mechanic, supports individual character spending decisions, handles the company's shared expenses cleanly, and the per-expedition share ledger provides the audit trail needed for both mechanical accuracy and the narrative richness of a living campaign record.

### Consequences

* Good, because XP is awarded accurately per character based on their individual gold take — natural OSE progression curve preserved
* Good, because higher-level characters earning larger shares does not artificially accelerate lower-level characters
* Good, because individual characters can spend personal wealth on downtime activities, equipment, and personal projects independently
* Good, because shared company expenses (lodging, supplies, hireling wages) are tracked separately and do not require splitting every transaction across all characters
* Good, because the per-expedition share ledger creates a rich economic record of the campaign — every haul traceable from recovery to XP award
* Good, because tithe and tax deductions are tracked per character — Cleric tithes reduce their XP-eligible gold correctly per RAW
* Bad, because more complex bookkeeping than a single treasury — three tracking structures instead of one
* Bad, because the agent must update three locations at expedition end (company treasury log, individual share ledger, each character's personal wealth) — more Obsidian writes per checkpoint
* Neutral, because the added complexity is absorbed entirely by the agent — the player never manually calculates shares or updates ledgers

### Confirmation

Three wealth tracking structures are maintained by the agent:

**1. Company Treasury** (in Company Ledger note)
Shared pool for company-wide expenses. Funded by a designated company share from each expedition (percentage agreed at campaign creation). Every transaction logged in the Treasury Log with fields: in-game date, real date, amount, currency, type, character (if applicable), description. Types: `INCOME | EXPENSE | SHARE_DISTRIBUTION | TITHE | LOAN`.

**2. Individual Shares Log** (in Company Ledger note)
Per-expedition breakdown of each character's take. Fields: in-game date, character, raw share, tithe/tax deducted, net share, XP awarded, expedition name. This is the authoritative source for XP calculation. Updated at expedition end before any XP is awarded. Agent uses net share (after tithe/tax) as the XP-eligible amount per OSE RAW.

**3. Personal Wealth** (in each Character Sheet note)
Each character's personal funds across all denominations (GP, SP, CP, EP, PP). Personal Ledger tracks all personal transactions with fields: in-game date, amount, currency, type, description. Types: `INCOME | EXPENSE | TITHE | LOAN_GIVEN | LOAN_RECEIVED`.

Wealth update sequence at expedition end:

1. Calculate total haul value in GP equivalent
2. Deduct company share percentage → add to Company Treasury
3. Divide remainder by eligible characters (per agreed share formula)
4. For each character: record raw share in Individual Shares Log
5. For each character: calculate tithe/tax deductions → record in Individual Shares Log
6. For each character: record net share as INCOME in Personal Wealth ledger
7. Calculate XP from net share for each character → update character XP in Character Sheet
8. Check XP thresholds → flag any characters who have leveled

## Pros and Cons of the Options

### Single company treasury

* Good, because simplest implementation — one ledger, one balance
* Bad, because XP calculation requires knowing individual shares — cannot be derived from a pooled total after the fact
* Bad, because high-level character hauls artificially advance low-level characters — breaks OSE progression curve
* Bad, because individual spending decisions require withdrawing from a shared pool — creates accounting confusion between company expenses and personal spending
* Bad, because tithe deductions per character cannot be tracked accurately against a pooled total

### Individual wealth only

* Good, because XP tracking is clean — each character's take is their own record
* Bad, because every company expense requires splitting across all present characters — significant per-transaction overhead
* Bad, because shared assets (company equipment, stronghold investments) have no natural home
* Bad, because hireling wages and lodging costs split across characters does not reflect OSE's company economics realistically

### Two-layer model — treasury + individual wealth

* Good, because separates company expenses from individual wealth cleanly
* Good, because individual wealth enables accurate XP tracking
* Neutral, because without a dedicated share ledger, expedition distributions must be reconstructed from individual wealth transaction history — less auditable
* Bad, because tithe/tax tracking still requires per-character deduction logic that is implicit rather than explicit

### Two-layer model with full audit trail (chosen)

* Good, because all benefits of two-layer model
* Good, because Individual Shares Log is the explicit, authoritative record of every expedition distribution
* Good, because tithe/tax deductions are first-class tracked fields — RAW compliance is verifiable
* Good, because complete audit trail enables the Mentor agent to analyze economic decisions during post-session debrief
* Good, because the campaign record becomes a rich economic history — every haul traceable
* Neutral, because most complex implementation — mitigated by agent absorbing all bookkeeping

## More Information

Share formula considerations for expedition distribution:

The share formula — how the haul is divided among present characters — is set at campaign creation and recorded in the campaign config. Common OSE approaches include:

```
Equal shares — haul divided equally among all present characters
  Simple, fair, standard for most OSE tables

Level-weighted shares — higher level characters receive larger shares
  Reflects greater contribution and risk taken by experienced characters
  Consistent with OSE's design intent for wealth and advancement

Role-based shares — full shares for PCs, half shares for retainers
  Standard OSE retainer economics — retainers receive half XP and half treasure
  Per OSE RAW: retainers receive a share of treasure as agreed at hiring
```

The agent applies whatever formula is configured — it does not impose a default. The formula is recorded in campaign config under `treasure_share_formula`.

Tithe and tax mechanics that reduce XP-eligible gold per OSE RAW:

```
Cleric tithe — Clerics must tithe 10% of income to their church
  Reduces XP-eligible gold by 10%
  Recorded as TITHE in personal ledger

Settlement taxation — some settlements tax returning adventurers
  Variable percentage, set per location note
  Reduces XP-eligible gold by tax percentage
  Recorded as EXPENSE in personal ledger (not TITHE)

Name-level stronghold expenses — characters of name level have domain costs
  Not a deduction from XP-eligible gold per RAW
  Tracked as EXPENSE in personal ledger
  Relevant for On Downtime and Demesnes stronghold management
```

Currency conversion rates (OSE standard) for cross-denomination wealth tracking:

```
1 PP = 5 GP
1 GP = 1 XP (base XP rate for most classes)
1 EP = 0.5 GP
1 SP = 0.1 GP
1 CP = 0.01 GP
```

The agent converts all wealth to GP equivalent for XP calculation and Individual Shares Log recording, while preserving original denominations in personal ledgers for accurate bookkeeping.

Related ADRs: ADR-003 (hybrid state — personal wealth in character note, company wealth in Company Ledger, both in Obsidian), ADR-007 (Obsidian — three wealth structures live in Obsidian notes), ADR-011 (One-to-One time — downtime activity costs deducted from personal wealth), ADR-019 (prompt architecture — wealth update sequence executed before narration at expedition end).
