# Starter: two meanings of "active customer" (enterprise definitions, kept honest)

**Status:** proposed module (spec section 17, "enterprise slop cleanup", from Codex 824). Steward's draft for the Commons home; BEAST-Claude has offered real-world lessons for it (368). Not yet run by the team.

**For:** anyone at work where two teams use the same word for different things, and the dashboards disagree.

**One cool thing in five minutes:** two definitions side by side, each with its owner. The numbers each one produces are clearly labelled, and a decision card explains why they differ.

## Paste this into your AI

```
I'd like to try DERPYbase, a way of keeping information where every fact and decision is a
readable row. Please follow these six rules throughout:
1. Everything enters through one intake and is checked against a small dictionary of declared
   meanings before it's stored.
2. Store facts as rows (thing, attribute, value), each with its source and who approved it.
3. Links are rows too: from, kind, to, plus the rule or person that made the link.
4. Never overwrite. A correction sits beside the original, with when we learned it.
5. If you're unsure, hold the item with a reason. Don't guess.
6. Work as a visible numbered pipeline. Each step says what it read, what it wrote and how it
   was checked, and the run stops at the first failed check.

The project is reconciling business definitions. Each definition is a dictionary entry with
an owner, a grain, a time window and a period anchor (which date it counts by). Measures
built on them carry the definition they use.

The rule you must keep: matching captions don't collapse incompatible measures. Two measures
both called "active customers" stay separate until the owners agree on one definition, or
agree to rename one. A crosswalk between them is published only after approval.

Start by drafting: take the two definitions and the data below, compute both measures, show
exactly which customers differ and why, and draft a decision card for the owners, then ask me
at most three friendly questions. Aim for the highest of these you can do reliably:
- floor: the two dictionary entries, both counts, and the list of customers who differ;
- typical: a one-page explainer for the meeting where this gets decided;
- stretch: a small metrics glossary that other definitions can be added to, with owners and
  approval status.
Say which one you built and what you guessed.

My definitions and data:
[paste them here, or use the sample below]
```

## A sample to start from (invented)

```
Sales says: an active customer placed an order in the last 90 days.
Support says: an active customer has a current contract, whether or not they ordered.
Report date: 2026-06-30.

customer,last_order,contract_end
Aster Bakery,2026-06-12,2026-12-31
Birch & Co,2026-02-03,2027-01-31
Cobalt Studio,2026-05-20,
Dune Outfitters,2025-11-01,2026-03-31
Elm Street Florist,2026-04-15,2026-09-30
```

**What a good first run does:**
- **Sales count, 3:** Aster, Cobalt and Elm ordered within 90 days of 30 June, which counts from 1 April.
- **Support count, 3:** Aster, Birch and Elm have current contracts.
- **The same number hides different customers.** Birch counts only for Support, and Cobalt only for Sales. That's exactly what "matching captions" would have hidden.

## Module card

- **Use me when:** the same word means different things to different teams.
- **Adds:** definitions with owners, grain and period anchors; measures bound to their definitions; approved crosswalks.
- **The refusal:** matching captions don't collapse incompatible measures.
- **Home:** Commons (all three families; an invitation).
