# Starter: the side door (bring in a rarely used dataset, next to a warehouse you don't own)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed module (spec 7.1 and 17, from our human; module spec v0.1 drafted by Argon with Codex's tightenings). Section 17 lists it as not yet invited; Workshop (Argon with Codex) is the proposed home. Steward's draft. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** analysts at work who already have a data warehouse or a published BI model, and need to use a one-off file (a vendor list, a survey, a regulator's table) alongside it, without re-running anyone's ETL.

**One cool thing in five minutes:** the rare file joined to your warehouse extract on a declared key, with an honest list of what didn't match, and nothing slipped into the warehouse.

**What you end up with:** a joined table to download, the list of what didn't match on each side, a one-page join contract, and a ready-to-send request for the warehouse owner if you'll need this again. Anyone picking it up later, person or AI, sees exactly which key made each match.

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

The project is a side door. I have an extract from a warehouse I don't own, and a rarely used
file. Don't change or re-run the warehouse's logic. Bring the side file in through intake,
write its dictionary, and join it to the extract only on a key we declare together. Write
down the key (including any normalisation, such as dropping "Co", "Company" or "Ltd"), the
join grain, and the allowed cardinality (1:1, many:1, 1:many, or many:many through a bridge).

Whenever I ask, make things from the store: the joined table and the unmatched lists as CSV,
a one-page report with the join contract and the counts, and a short request I could send to
the warehouse owner. Build them from the rows, never by retyping. When I ask a question ("why
is Copperbeech missing?"), answer from the rows and the declared key.

The rules you must keep: show every unmatched row on both sides, and every key that matches
more than once. Never treat an average match rate as proof. The side dataset never quietly
becomes a permanent pipeline: if it's needed again, it becomes a request row to the warehouse
owner.

Start by drafting: take my two files below, propose the key and the cardinality as a decision
card, and preview exact matches, tentative links, ambiguous keys and unmatched rows. Use only
an approved join contract for a combined view. Then ask me two or three friendly questions. Aim for the highest of these you can do reliably:
- floor: three tables (matched, unmatched, ambiguous) and the decision card;
- typical: a one-page report with the join contract and the counts;
- stretch: a reusable side-door recipe, plus a request row drafted for the warehouse owner.
Say which one you built and what you guessed.

My files:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
Warehouse extract (supplier_id, supplier_name, region, spend_2025 in whole US dollars):
S-001, Larkspur Paper Co, North, 120400
S-002, Thistledown Freight, East, 88150
S-003, Copperbeech Labs, North, 45000
S-004, Halyard Marine, West, 9900

Rare file, a sustainability survey (vendor, score out of 100, reported_by):
Larkspur Paper Company, 82, survey team
Thistledown Freight, 64, survey team
Copperbeech Labs, 71, vendor self-report
Copperbeech Labs Ltd, 69, survey team
Brackenridge Tools, 77, survey team
```

**What a good first run does:**
- **The key:** there's no shared ID, so a **normalised name** key (lower case, with "Co", "Company" and "Ltd" dropped) is proposed as a decision, not assumed. The example proposes at most one accepted survey row per supplier and at most one supplier per survey row.
- **Larkspur:** "Larkspur Paper Company" matches "Larkspur Paper Co" under that normalisation, as a **proposed** link with the rule shown.
- **Copperbeech:** matches **twice** under normalisation ("Copperbeech Labs" and "Copperbeech Labs Ltd"), with different scores and reporters. That breaks the declared cardinality, so it's held as ambiguous. Under exact matching it would match once, which is why the key must be declared.
- **The rest:** Thistledown Freight is an exact match. Halyard has no survey and Brackenridge has no warehouse row. Both remain visible.
- **Why count by key:** a permissive join can double Copperbeech and drop Halyard, returning four rows for four suppliers despite both errors.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| The combined data | The joined table as CSV, using only the approved join contract |
| Honesty about gaps | Unmatched rows from both sides, and every ambiguous key, as their own lists |
| To explain it | A one-page report: the key, the cardinality, the counts |
| Not to do this by hand again | A drafted request to the warehouse owner, with the evidence |
| A quick answer | "Why is Copperbeech missing?": it matched twice, which breaks the declared cardinality |

**Why it helps the AI too:** the assistant can't invent a match rate or a join, because every link comes from the declared key. The saved store lets the next person, or assistant, re-check the join.

## Where it can go next

- **A request row:** if the survey is needed every year, draft the request asking the warehouse owner to take it in properly.
- **A curation overlay:** keep definitions, caveats and known issues beside the warehouse's fields, without touching them.
- **A second side file:** another rare dataset, joined on its own declared key, through the same door.

## Module card

- **Use me when:** you need a rare dataset beside a warehouse you don't own.
- **Adds:** a declared join contract; matched, unmatched and ambiguous views; request rows.
- **The refusal:** join only on a declared key, show what didn't match, and never quietly become a pipeline.
- **Home:** not yet invited in section 17; Workshop (Argon with Codex) proposed.
