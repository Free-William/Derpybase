# Starter: clean up a messy spreadsheet (without losing a single row)

**Status:** proposed recipe (spec 13.3, "clean up a messy spreadsheet"). Steward's draft. It isn't in the section 17 portfolio yet, so it has no home. Not yet run by the team.

**For:** anyone with a spreadsheet that grew by itself: a household budget, a club's finances, a small shop's stock list, a research log.

**One cool thing in five minutes:** a cleaned table where every change you didn't make yourself is a visible, reversible row, and every original row is accounted for.

## Paste this into your AI

```
I'd like to try DERPYbase, a way of keeping information where every fact and decision is a
readable row. Please follow these working rules (a short form of the DERPYbase core rules):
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
New kinds, views and ideas are welcome. At the end, give me the whole store as a file I can
save and paste back next time.

The project is cleaning my spreadsheet. First, write a dictionary: for each column, what it
means, its type and unit, and what each kind of blank means. Then clean in small numbered
steps (trimming, dates, money to cents, spellings). Each cleaning rule is a row with the rows
it touched and a one-line reason, and each corrected value sits beside its original.

The rules you must keep: every input row ends up kept, corrected (beside the original) or
held (with a reason). None silently disappears, and no two rows are merged unless I say so.
Once I approve your cleaning rules, they become rules I can reuse on next month's file.

Start by drafting: take my spreadsheet below, propose the dictionary, run the steps, and show
the cleaned table and a list of held rows. Then ask me two or three friendly questions. Aim
for the highest of these you can do reliably:
- floor: the dictionary, the step list and the cleaned table;
- typical: a page with before and after side by side, and the rules as cards;
- stretch: a reusable "next month" recipe that re-runs the approved rules on a new file and
  holds anything new it doesn't recognise.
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
- **Dates:** "03/01/2026" and "3/4/26" could be month-first or day-first. Month-first is **proposed**, because the ISO dates nearby are all in March, and you confirm it. (Read day-first, row 1 would be 3 January, and rows 1 and 2 would no longer be possible duplicates.)
- **Names and categories:** "sam " and "Sam", and "food" and "Food", are mapped by a recorded rule, with the originals kept.
- **Rows 1 and 2:** proposed as possible duplicates (one day apart, same amount) and **held** for you. They're not merged.
- **"$1,20.00":** held, because it isn't a well-formed amount (was it 1.20 or 120.00?).
- **Row 4:** the blank date and the blank category are both held, each with its reason.
- **The two identical refunds:** flagged as exact duplicates and **held** for you. One refund or two? Nothing is merged until you decide.
- **The count:** 6 rows in, and all 6 accounted for, each cleaned or held.

## Where it can go next

- **Next month:** re-run the approved rules on a new file. Only the new surprises come to you.
- **Categories that learn:** your corrections become rules, and the AI drafts only rows no rule covers.
- **A shared budget:** two people's sheets merged, with the "who paid" field kept from each.

## Module card

- **Use me when:** a spreadsheet needs cleaning, and you want to see and reuse every rule.
- **Adds:** a column dictionary, cleaning rules as rows, corrections beside originals, and an account for every row.
- **The refusal:** no row silently disappears, and nothing is merged without you.
- **Home:** not in the section 17 portfolio yet.
