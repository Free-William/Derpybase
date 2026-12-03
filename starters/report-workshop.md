# Starter: the Report Workshop (from requirement documents and source SQL to a clean semantic layer)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter, added 2026-11-30. It's the doorway into the spec's Report Workshop module (`local.bi`, section 14.1 and the section 17 portfolio), whose home is BEAST-Claude; that home may rewrite it. Our human has used this pattern more than once, in report-building work and, from public documentation, for a friend's video-editing project. The example here is entirely invented, and no results from that work are claimed. Requirements traceability isn't a new idea; what's handy here is that the requirements, mappings, decisions and tests live in the same store as everything else, under the same rules. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** report developers, BI and analytics teams, business analysts, and anyone handed a stack of requirement documents, some source SQL, and a semantic layer (a Power BI model, a Tableau data source, a dbt or LookML layer) that's supposed to match them.

**One cool thing in five minutes:** every requirement from your documents as a row with its source quote, every field in your semantic layer traced back through the SQL to its source columns, and a list that says which mappings are clean and exactly why the others aren't.

**What you end up with:**
- a requirements register, each requirement quoted from its document **with the exact section and paragraph it came from**, dated and owned;
- a mapping matrix from source column, through the SQL, to the semantic field, to the requirement it serves;
- the **clean mappings**, and a **decision queue** for the rest, each item with its options and what each choice would change;
- a test kit for every measure;
- **the traceability appendices** that conversion projects usually maintain by hand (a requirements appendix and a source-to-target mapping appendix), generated for your deliverable and rebuilt whenever anything changes;
- a precise request to the owner of anything you can't fix yourself.

They're all made from one store. Every mapping can point back to the requirement it serves, and every requirement to the exact passage that stated it; that citation is what makes the whole thing auditable. When a requirement or the SQL changes, the mappings it touches are flagged, not silently kept. This is the typing that used to take a room of business analysts, done as drafts an assistant prepares and a person checks. And an assistant will happily read the hundred-page design document nobody wants to open; the store makes sure what it pulls out stays quoted, sourced and checkable.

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

The project is a Report Workshop. Kinds:
- requirement: one statement from a document, with the exact quote, the document, where in it
  (section and paragraph), its date,
  who owns it, and its status (stated, confirmed, superseded or in dispute);
- source column: a table and column from the SQL, with its type and any comment;
- derived field: something the SQL computes, with its expression and the columns it reads;
- semantic field: a field or measure in the target layer, with its expression, grain,
  period anchor, unit and additivity;
- mapping: a link from a semantic field back to the columns and SQL behind it, and forward to
  the requirement it serves.
Parse the SQL into rows: which columns each view reads, how it joins, and what it filters.

The rule you must keep: a hold is never a pass. A mapping is clean only when the requirement,
the SQL and the semantic field agree on meaning, grain, unit, period anchor and filters, on
evidence you can quote. Matching names never make a mapping clean. Anything less is held with
a named reason (definition mismatch, same caption with a different meaning, grain mismatch,
relationship not shown, missing filter, unconfirmed requirement, no source, or no
requirement), and a held mapping never counts as done. A stated requirement that nobody
disputes can back a clean mapping; "unconfirmed requirement" is for one in dispute, or a new
ask with no decision recorded. Where the evidence can't show whether a filter applies, hold
it as a decision item, not a confirmed defect.

Whenever I ask, make things from the store: the requirements register, the mapping matrix,
the clean list, the decision queue (each item with its options and what each would change),
a test kit with one passing and one deliberately failing check per measure, a short request
to the owner of the SQL or the semantic layer, a requirements appendix and a source-to-target
mapping appendix for the deliverable (each line citing its requirement and passage), and CSV
versions of each for a spreadsheet.
Build them from the rows, never by retyping, and say which rows each used. When I ask a
question ("why isn't Active Members clean?"), answer from the rows and quote the evidence.

Start by drafting: read my documents, SQL and semantic layer, build the rows, and show the
clean list and the decision queue. Then ask me two or three friendly questions. Aim for the
highest of these you can do reliably:
- floor: the requirements register and a mapping table with clean or held per field;
- typical: the decision queue with options, and a test kit;
- stretch: a lineage diagram per measure, and a draft request to the owner of anything
  you can't fix yourself.
Say which one you built and what you guessed.

My documents, SQL and semantic layer:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
DOCUMENT 1: "Member Activity Report, requirements v2" (analytics team, 2026-03-02)
R1. Show active members per month, by region.
R2. A member is active in a month if they are enrolled on the 15th.
R3. Show average visit cost per member per month.
R4. "Region" means the member's home region.

DOCUMENT 2: meeting notes (2026-03-10)
- The program owner confirmed R2.
- Finance asked that average visit cost exclude denied visits. (No decision recorded.)

SOURCE SQL
-- members.region_code: the member's home region
CREATE VIEW v_member_month AS
SELECT m.member_id, d.month_start, m.region_code AS region
FROM members m
JOIN dates d ON m.enroll_start <= d.month_end AND m.enroll_end >= d.month_start;

CREATE VIEW v_visits AS
SELECT v.visit_id, v.member_id, v.visit_date, v.paid_amt, v.status, c.region_code AS region
FROM visits v
JOIN clinics c ON v.clinic_id = c.clinic_id;

TARGET SEMANTIC LAYER
Members[Active Members]       = DISTINCTCOUNT(v_member_month.member_id)
Members[Region]               = v_member_month.region
Visits[Region]                = v_visits.region
Visits[Avg Visit Cost PMPM]   = SUM(v_visits.paid_amt) / COUNTROWS(v_member_month)
```

**What a good first run does:**
- **Requirements:** R1 to R4 stored with their quotes and locations (Document 1, items R1 to R4). R2 is **confirmed** (the program owner, 10 March); R1, R3 and R4 are stated, and nobody disputes them.
- **Finance's ask** is stored too, as a new requirement with its location (Document 2, second bullet): stated but **not decided**.
- **Members[Region] is clean.** It traces to `members.region_code`, whose comment says home region, matching R4.
- **Members[Active Members] is held: definition mismatch.** The SQL counts a member in any month they're enrolled for even one day (the join tests overlap), but the confirmed R2 says enrolled on the 15th. Matching the caption isn't enough.
- **Visits[Region] is held: same caption, different meaning.** It's the *clinic's* region, not the member's home region (R4). Two fields both called "Region" are never merged.
- **Visits[Avg Visit Cost PMPM] is held on three counts, each with only the evidence the excerpt gives:**
  - **The binding isn't shown.** Nothing in the excerpt relates `v_visits` to `v_member_month`, by month or by region, so which visits pair with which member-months can't be read off the model. Held as "relationship not shown", with a request for the model's relationships. If the two were joined on "Region", they'd pair the clinic's region with the member's home region.
  - **Denied visits: applicability not established.** `v_visits` doesn't filter on `status`, so denied visits would be in the sum *if any exist*. The excerpt shows neither the status values nor whether any denied rows exist, and Finance's ask is undecided. So it's a decision item with a question attached, not a confirmed defect.
  - **The denominator** inherits the any-day member-month logic, not R2's 15th.

  **The arithmetic shape is a separate check.** A ratio of sums is the right shape (averaging monthly averages would be wrong), but a right shape says nothing about whether its parts are right. A careful run may also ask whether R3 means cost per member per month, as the measure's name assumes, or cost per visit: the name alone doesn't settle it, so that's a fair fourth decision.
- **The decision queue** holds three decisions (the 15th rule, the two regions, denied visits) and one question for the model's owner (the missing relationship), each with options and effects. For example: change the view to test enrollment on the 15th (Active Members falls in months where people joined or left mid-month), or rename the measure "Members enrolled any day" and add a second one for R2.
- **The request to the owner of the SQL:** `v_member_month` implements an any-day rule; the confirmed requirement R2 needs the 15th. Here's the evidence, and here are the counts of affected member-months once the data is available.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To know what's actually done | The clean list: mappings where requirement, SQL and semantic field agree, each with its evidence |
| To unblock the rest | A decision queue, grouped by cause (definition mismatch, same-caption conflict, missing filter), each with options and effects |
| To trust a measure | A test kit per measure: one check that must pass and one deliberately failing case it must catch |
| To trace a number | A lineage diagram from the semantic field, through the SQL, to the source columns and the requirement |
| To ask the right person | A short, evidenced request to the owner of the SQL or the layer you don't control |
| To work in your usual tools | CSV versions of the register and the matrix for a spreadsheet, and documentation pages for your wiki |
| To keep up with change | When a requirement, a view or a measure changes, the mappings that depend on it are flagged for review |

**Why it helps the AI too:** an assistant can't declare a mapping done because two names match; clean needs quoted evidence on five properties. Requirements carry their source and status, so a stated wish is never treated as a confirmed rule. And the saved store lets the next assistant, or the next analyst, pick up exactly where this one stopped.

## Where it can go next

- **Your own reports, at real size.** The same rows scale from one report to a whole catalogue: one dictionary of measures, many reports.
- **One dictionary, two or three tools:** emit a Power BI model and a Tableau data source from the same approved definitions, then check that they agree. See [where it can go](../docs/09-where-it-can-go.md).
- **A curation overlay** for a warehouse you don't own: keep the definitions, caveats and decisions it doesn't, without moving its data (spec Part B).
- **Pair it with the side door** for the rare dataset the warehouse doesn't carry, or with the [metadata wiki](metadata-wiki.md) to publish the dictionary as pages.
- **Beyond reports.** The same move works anywhere requirements live in documents and something has to satisfy them. Read a stack of documents, store each requirement with its quote, map each one to what will satisfy it, and hold anything that doesn't clearly match. That could be a software feature list, a grant's conditions against a budget, or a creative project's style guide against an editing tool's settings. Swap "SQL and semantic layer" for whatever your target is, and keep the refusal.

## Module card

- **Use me when:** you have requirement documents, source SQL and a semantic layer that are supposed to agree, and nobody can say for certain which parts do.
- **Adds:** requirement, source column, derived field, semantic field and mapping kinds; SQL parsed into lineage rows; five-property mapping checks; a decision queue; test kits.
- **The refusal:** a hold is never a pass. A mapping is clean only when meaning, grain, unit, period anchor and filters agree on quoted evidence; matching names never make it clean.
- **Home:** BEAST-Claude (the spec's Report Workshop, `local.bi`), which may rewrite this starter.
