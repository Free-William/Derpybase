# Starter: clean up a messy spreadsheet (without losing a single row)

**Status:** proposed recipe (spec 13.3, "clean up a messy spreadsheet"). Steward's draft. Not yet run by the team.

**For:** anyone with a spreadsheet that grew by itself: a household budget, a club's finances, a small shop's stock list, a research log.

**One cool thing in five minutes:** a cleaned table where every change you didn't make yourself is a visible, reversible row, and every original row is accounted for.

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

The project is cleaning my spreadsheet. First, write a dictionary: for each column, what it
means, its type and unit, and what each kind of blank means. Then clean in small numbered
steps (trim, standardise dates, parse money to cents, map spellings), each recorded as a rule
with the rows it touched and a one-line reason.

The rules you must keep: every input row ends up kept, fixed (with the fix recorded) or held
(with a reason). None silently disappears. My corrections become rules I can reuse next
month; you only draft the leftovers.

Start by drafting: take my spreadsheet below, build the dictionary, run the steps, and show
the cleaned table plus a list of held rows, then ask me at most three friendly questions. Aim
for the highest of these you can do reliably:
- floor: the dictionary, the step list and the cleaned table;
- typical: a page with before and after side by side, and the rules as cards;
- stretch: a reusable "next month" recipe that re-runs the approved rules on a new file and
  stops at the first new surprise.
Say which one you built and what you guessed.

My spreadsheet:
[paste it here, or use the sample below]
```

## A sample to start from (invented)

```
Date,Who,What,Amount,Category
03/01/2026,Sam,groceries,$54.20,Food
2026-03-02,sam ,Groceries ,54.2,food
3/4/26,Ana,bus pass,"$1,20.00",Transport
,Ana,gift for Pat,25,
2026-03-05,Sam,refund groceries,-12.00,Food
2026-03-05,Sam,refund groceries,-12.00,Food
```

**What a good first run does:**
- **Dates:** parsed by a declared rule.
- **Names and categories:** "sam " and "Sam" mapped with a recorded rule.
- **The first two rows:** proposed as possible duplicates, held for you to decide, not silently merged.
- **"$1,20.00":** held, because that isn't a well-formed amount.
- **The blank date:** held, with a reason.
- **The two identical refunds:** flagged as an exact duplicate, kept as one, with the decision recorded.
- **The count:** 6 rows in, and all 6 accounted for.

## Module card

- **Use me when:** a spreadsheet needs cleaning and you want to see, and reuse, every rule.
- **Adds:** a column dictionary, cleaning rules as rows, an account for every row.
- **The refusal:** no row silently disappears.
- **Home:** not yet assigned.
