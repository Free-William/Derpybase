# Starter: the metadata wiki (your data dictionary, dimensions and lineage as linked pages)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter, the entry point to Argon's proposed `local.wiki.*` module (commons 885), added at our human's request ("we of course should have a wiki-like output for metadata, dimensional data, and related things"). It uses the spec's spin-off rules (section 5, and 8.6 for edited spin-offs). Steward's draft; not yet assigned a home. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** analysts, data stewards and anyone who has ever asked "what does this column actually mean, and where does it come from?"

**One cool thing in five minutes:** a small wiki generated from your dictionary. Each field, measure, dimension and relationship gets a page with its meaning, unit, owner, status, lineage and "what links here". Nothing on a page is typed by hand.

**What you end up with:** a browsable wiki of your fields, measures and tables, a data dictionary as a spreadsheet, lineage diagrams, and a "what changed" page for each update, all from one store. Answers to "where does this number come from?" stop living in one person's head, and any analyst or assistant can pick them up.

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

The project is a metadata wiki. First build a small dictionary as rows: for each field, its
meaning, type, unit, allowed values, what each blank means, its owner and its status
(proposed or approved). Mark each field as a dimension or a measure; for measures, add the
grain, the period anchor (which date it counts by) and how it adds up. Record relationships
as rows: which table a field lives in, which fields share a meaning, which measure is derived
from which fields.

Then GENERATE wiki pages from those rows. Never write a page by hand: one page per field,
measure, dimension, table and relationship kind, each showing its meaning, status, owner,
lineage, the rows it came from, and a "what links here" list. Proposed entries carry a
visible "proposed" badge.

Whenever I ask, also make the dictionary as CSV for a spreadsheet, a lineage diagram per
measure, and a "what changed" page since my last version. When I ask a question ("which date
does revenue count by?"), answer from the rows, cite them, and say "still undecided" where
sources disagree.

The rule you must keep: a wiki page is a generated view, never the source of truth. If I edit
a page, treat my edit as a proposal to the dictionary. Show it as a proposed change; never
overwrite the dictionary from the page. Where my sources disagree about a meaning, the page
shows both, with the decision still open.

Start by drafting: take my columns below, propose the dictionary, and generate a few pages.
Then ask me two or three friendly questions. Aim for the highest of these you can do
reliably:
- floor: the dictionary table and a page per field, as plain text;
- typical: linked Markdown pages with an index, badges and "what links here";
- stretch: a small static site with a dimension/measure browser and a lineage diagram per
  measure.
Say which one you built and what you guessed.

My columns (and any notes about them):
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
Table orders: order_id, customer_id, order_date, ship_date, region, amount, discount, status
Table customers: customer_id, signup_date, segment, region
Report "Monthly revenue" sums amount minus discount by order_date month.
Notes from the finance team: "amount and discount are before tax, in USD"; "region on orders is the
shipping region, region on customers is the billing region"; "status values: OPEN, SHIPPED,
CANCELLED, blank (= not yet confirmed)".
A dashboard footnote says revenue counts by ship_date.
```

**What a good first run does:**
- **Two "region" fields, two meanings:** orders.region is the shipping region and customers.region is the billing region. They're two dictionary entries with separate keys, even though the captions match, so the wiki shows two pages, cross-linked as "same caption, different meaning".
- **Revenue:** a measure page with grain (order; the report rolls it up by month), unit (USD, before tax) and derivation (amount minus discount, as a relationship row). Its **period anchor is held**: the report says order_date, the dashboard footnote says ship_date, and both sources are shown with the decision open.
- **Status:** the page lists the four values, including what the blank means, citing the finance note as its source.
- **Badges:** everything the AI worked out is marked "proposed" until you approve it.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To find out what a field means | A wiki page per field, measure, dimension and table, with "what links here" |
| A dictionary for the team | The dictionary as CSV for a spreadsheet, with owners and status |
| To trace a number | A lineage diagram per measure, back to its fields |
| To keep up with changes | A "what changed" page for each update |
| A quick answer | "Which date does revenue count by?": still undecided, with the report and the dashboard footnote both cited |

**Why it helps the AI too:** an assistant asked about a field reads its approved entry instead of guessing from the column name, and two fields with one caption stay two. The saved store means the next assistant doesn't rediscover it all.

## Where it can go next

- **Point it at the flagship test:** generate wiki pages from `data/stage-a/inputs/rules.csv`, `status_domains.csv` and the column headers. Every rule and hold code gets a page.
- **A dimensional model browser:** stars and conformed dimensions as pages, with the facts that use each dimension.
- **Change pages:** each approved dictionary change gets a dated page, with what it affected.

## Module card

- **Use me when:** you want everyone, people and AIs alike, to find what a field means, where it comes from and who owns it.
- **Adds:** generated wiki pages for fields, measures, dimensions, tables and relationship kinds; status badges; "what links here"; lineage.
- **The refusal:** a wiki page is a generated view, never the source of truth. Page edits come home as proposals (spec 8.6).
- **Home:** Workshop proposed. Argon has drafted the matching module, `local.wiki.*`, a generated metadata, dimensional and lineage wiki (commons 885), which this starter is the entry point for.
