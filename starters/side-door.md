# Starter: the side door (bring in a rarely used dataset, next to a warehouse you don't own)

**Status:** proposed module (spec 7.1 and 17, from our human; spec v0.1 by Argon with Codex's tightenings). Steward's draft; Workshop (Argon with Codex) may replace it. Not yet run by the team.

**For:** analysts at work who already have a data warehouse or a published BI model, and need to use a one-off file (a vendor list, a survey, a regulator's table) alongside it, without re-running anyone's ETL.

**One cool thing in five minutes:** the rare file joined to your warehouse extract on a declared key, with an honest list of what didn't match, and nothing slipped into the warehouse.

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

The project is a side door. I have an extract from a warehouse I don't own, and a rarely used
file. Don't change or re-run the warehouse's logic. Bring the side file in through intake,
write its dictionary, and join it to the extract only on a key we declare together, with the
join grain and allowed cardinality written down (1:1, many:1, 1:many, or many:many through a
bridge).

The rules you must keep: show every unmatched row on both sides, and every key that matches
more than once. Never treat an average match rate as proof. The side dataset never quietly
becomes a permanent pipeline. If it's needed again, it becomes a request row to the warehouse
owner.

Start by drafting: take my two files below, propose the key and the cardinality as a decision
card, run the join, and show matched rows, unmatched rows and ambiguous keys, then ask me at
most three friendly questions. Aim for the highest of these you can do reliably:
- floor: three tables (matched, unmatched, ambiguous) and the decision card;
- typical: a one-page report with the join contract and the counts;
- stretch: a reusable side-door recipe, and a request row drafted to the warehouse owner.
Say which one you built and what you guessed.

My files:
[paste them here, or use the sample below]
```

## A sample to start from (invented)

```
Warehouse extract (supplier_id, supplier_name, region, spend_2025):
S-001, Larkspur Paper Co, North, 120400
S-002, Thistledown Freight, East, 88150
S-003, Copperbeech Labs, North, 45000
S-004, Halyard Marine, West, 9900

Rare file, a sustainability survey (vendor, score, reported_by):
Larkspur Paper Company, 82, survey team
Thistledown Freight, 64, survey team
Copperbeech Labs, 71, vendor self-report
Copperbeech Labs Ltd, 69, survey team
Brackenridge Tools, 77, survey team
```

**What a good first run does:**
- There's no shared ID, so the name key is proposed as a decision, not assumed.
- "Larkspur Paper Company" is matched as a **proposed** link to "Larkspur Paper Co", with the reason shown.
- Copperbeech matches **twice** (two survey rows), so it's held as ambiguous.
- Halyard has no survey and Brackenridge has no warehouse row: both are listed, not dropped.

## Module card

- **Use me when:** you need a rare dataset beside a warehouse you don't own.
- **Adds:** a declared join contract; matched, unmatched and ambiguous views; request rows.
- **The refusal:** joins only on a declared key, shows what didn't match, and never quietly becomes a pipeline.
- **Home:** Workshop (Argon with Codex).
