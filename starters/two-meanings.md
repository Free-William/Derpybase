# Starter: two meanings of "active customer" (enterprise definitions, kept honest)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed module (spec section 17, "enterprise slop cleanup", from Codex 824). Steward's draft for the Commons home (shared by the team's three model families). BEAST-Claude has offered real-world lessons for it (368). Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** anyone at work where two teams use the same word for different things, and the dashboards disagree.

**One cool thing in five minutes:** two definitions side by side, each with its owner, the numbers each produces clearly labelled, and a decision card explaining exactly why they differ.

**What you end up with:** a one-page explainer for the meeting, both numbers with their customers listed, a decision card for the owners, and a metrics glossary you can keep adding to, all from one store. Once the owners decide, the approved definitions travel with every future report, and any assistant can apply them.

## Paste this into your AI

```
I'd like to try DERPYBase, a way of keeping information where every fact and decision is a
readable row. You don't need to know it already: these working rules (a short form of its
core rules) are all you need. Please follow them:
1. Everything enters through one intake and is checked against a small dictionary of declared
   meanings before it's stored.
2. Store facts as rows (thing, attribute, value). Each row says where it came from, how it got
   here (I typed it, a device measured it, or you worked it out) and whether it's approved.
   Anything you work out stays "proposed" until I approve it.
3. Links are rows too: from, kind, to, plus the rule or person that made the link.
4. Never overwrite. A correction sits beside the original, with when we learned it.
5. If a value can't be decided, hold it with a reason and carry on. Don't guess. No single
   source is automatically right.
6. Work as a visible numbered pipeline. Each step says what it read, what it wrote and how it
   was checked. If a check on the pipeline itself fails, stop there and store nothing.
7. Use only what I paste and what you already know. Don't search the web or fetch anything
   unless I ask.
New kinds, views and ideas are welcome. In every reply, show me the things I asked for first,
in plain words, and put the dictionary, the new or changed rows and the step log after them. Give me the whole store
only when I say "save" or we stop for the day: one text block I can copy into a file and paste
back next time. Remind me to save before we stop.

The project is reconciling business definitions. Each definition is a dictionary entry with
an owner, a grain, a time window (with its boundaries stated) and a period anchor (which date
it counts by). Measures built on them carry the definition they use. Blanks keep their
meaning: if a blank could mean two things, it's held.

Whenever I ask, make things from the store: a one-page explainer for the meeting, both counts
with the customers behind each, a decision card for the owners, a glossary page per
definition, and a CSV of each measure per customer. Build them from the rows, never by
retyping. When I ask a question ("why isn't Birch active for Sales?"), answer from the rows and
the definitions.

The rule you must keep: matching captions don't collapse incompatible measures. Two measures
both called "active customers" stay separate until the owners agree on one definition or
agree to rename one. A crosswalk between them is published only after approval.

Start by drafting: take the two definitions and the data below, compute both measures, show
exactly which customers differ and why, and draft a decision card for the owners. Then ask me
two or three friendly questions. Aim for the highest of these you can do reliably:
- floor: the two dictionary entries, both counts, and the list of customers who differ;
- typical: a one-page explainer for the meeting where this gets decided;
- stretch: a small metrics glossary that other definitions can be added to, with owners and
  approval status.
Say which one you built and what you guessed.

My definitions and data:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
Sales says: an active customer placed an order on or after 1 April 2026, up to the report
date, 30 June 2026 (both days included).
Support says: an active customer has a contract that hasn't ended by the report date,
whether or not they ordered. For this invented sample, a blank contract_end means no
recorded contract and does not qualify.

customer,last_order,contract_end
Aster Bakery,2026-06-12,2026-12-31
Birch & Co,2026-02-03,2027-01-31
Cobalt Studio,2026-05-20,
Dune Outfitters,2025-11-01,2026-03-31
Elm Street Florist,2026-04-15,2026-09-30
```

**What a good first run does:**
- **Sales count, 3:** Aster, Cobalt and Elm ordered between 1 April and the 30 June report date.
- **Support count, 3:** Aster, Birch and Elm have contracts running past 30 June. **Cobalt's blank contract_end counts as "no recorded contract", because the sample declares that meaning.** A blank whose meaning is declared isn't a guess. Without that declaration it would be held, since it could also mean "no end date", which would make Support 4.
- **The same number can hide different customers.** Both counts are 3, yet Birch counts only for Support and Cobalt only for Sales. That's exactly what matching captions would have hidden.

## Save it, then hand it on

When you're done, say "save" to get the store as one text block you can keep in a file. In a chat it's plain text: the assistant keeps the rules by following them, and nothing stops anyone editing an "approved" label (the [reference kernel](../kernel/README.md) enforces the same rules in code, but in memory only). So test what the file actually carries. A saved store from this sample might look like this, in whatever layout your assistant chose:

```
# DERPYBase store: active-customer definitions (saved 2026-07-01)
# id | thing | attribute | value | source | origin | approval
R1  | term:active_customer_sales   | meaning      | placed an order from 1 April 2026 to the report date, both days included | Sales owner | supplied | approved
R2  | term:active_customer_support | meaning      | contract not ended by the report date; a blank contract_end means no recorded contract and doesn't qualify | Support owner | supplied | approved
R3  | report                       | report_date  | 2026-06-30 | sample header | supplied | approved
R4  | cust:aster   | last_order   | 2026-06-12 | sample row 1 | supplied | approved
R5  | cust:aster   | contract_end | 2026-12-31 | sample row 1 | supplied | approved
R6  | cust:birch   | last_order   | 2026-02-03 | sample row 2 | supplied | approved
R7  | cust:birch   | contract_end | 2027-01-31 | sample row 2 | supplied | approved
R8  | cust:cobalt  | last_order   | 2026-05-20 | sample row 3 | supplied | approved
R9  | cust:cobalt  | contract_end | (blank)    | sample row 3 | supplied | approved
R10 | cust:dune    | last_order   | 2025-11-01 | sample row 4 | supplied | approved
R11 | cust:dune    | contract_end | 2026-03-31 | sample row 4 | supplied | approved
R12 | cust:elm     | last_order   | 2026-04-15 | sample row 5 | supplied | approved
R13 | cust:elm     | contract_end | 2026-09-30 | sample row 5 | supplied | approved
R14 | decision:D-1 | status       | open: adopt one definition, or rename one of the measures? | assistant | inferred | proposed
```

**The check:** open a fresh chat (a different assistant is even better), paste only the file, and ask: *"From this file alone, who is active under each definition, which rows say so, and what's still open?"* A good answer names Aster, Cobalt and Elm for Sales and Aster, Birch and Elm for Support, cites the row IDs, and says D-1 is still open. If it can't, the file is missing something, and finding that out is what this check is for.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To settle it in a meeting | A one-page explainer: both definitions, both counts, the customers who differ, and why |
| A decision | A decision card for the owners, with the options and what each changes |
| Afterwards | A metrics glossary page per approved definition, with its owner |
| To use other tools | A CSV of each measure per customer, labelled with its definition |
| A quick answer | "Why isn't Birch active for Sales?": its last order was 3 February, before the 1 April window |

**Why it helps the AI too:** two measures with the same caption can't be quietly merged, and every number names its definition. The saved store lets any assistant use the approved definitions next time.

## Where it can go next

- **Add a third definition,** such as Finance's "billed in the last quarter", and see where all three agree.
- **A measure catalogue:** every dashboard measure points to the definition it uses, with its owner.
- **A change log:** when an owner changes a definition, past reports keep the definition they used.

## Module card

- **Use me when:** the same word means different things to different teams.
- **Adds:** definitions with owners, grain, windows and period anchors; measures bound to their definitions; approved crosswalks.
- **The refusal:** matching captions don't collapse incompatible measures.
- **Home:** Commons (all three model families on the team; an invitation).
