# Notes from the old school

**Practical rules from people who've run tall, metadata-heavy data systems for years.** This kind of knowledge rarely gets written down. It lives in people's heads, in war stories and in arguments at the bar about the good old days before Hadoop. This page collects it, credits whoever earned it, and keeps each rule honest about how far it's been tested.

> **How to read these.** Each rule is a practitioner's field experience, not a measurement. Where a rule touches the DERPYBase spec, the link is given, so you can see how the design leaves room for it. Nothing here is a new invention: decades of data-engineering practice stand behind every technique, and the point of collecting them is that a tall store doesn't have to rediscover them.

## Why these matter now

The tall "every fact is a row" shape was once avoided largely for practical reasons: wide joins, storage, and, without discipline, a schema-less mess. Modern hardware removes most of the cost, and DERPYBase's curation (a dictionary that gates meaning, with origin, approval and holds on every value) supplies the discipline. What's left is the craft of running it well, and that craft already exists. As the project owner put it: "We have so many options. So many nerds have decades of experience at that stuff."

## The rules

### 1. Try big, shrink if it explodes

*The project owner:* "In general with EAVs I've taken a 'try big, shrink if explode' approach and I'm sure I'm not the only one."

**Why it works.** Splitting the store early, before you know where the pain is, scatters meaning across half-maintained wide tables. Starting with everything in the tall table keeps one place for meaning; you restructure only where measurement shows a real problem.

**In the spec.** Spin-off layouts are "chosen by measuring" (C4), and the store's shape is logical, not physical.

### 2. The funnel is big; the store is small

*The project owner:* "In practice, I ended up with a subset of rows in the staging table, a whole bunch of ETL rows, and everything new that was going to the final single source of truth in that initial 'funnel' table, alongside all the crosswalk, dimension, reference, and other datasets. I don't think more than a twentieth of that ever made it into the final single source of truth that everything else fanned out from."

**Why it matters.** It moves the size question to where it belongs. Most of the bulk is working material in the funnel, where it can be partitioned, virtualised or thrown away. The store keeps only what was decided, and everything else fans out from it.

**In the spec.** "Cleanup happens in staging. The work is thrown away; the keys and decisions come home" (C2). **Caveat:** one practitioner's estimate (n = 1), not a measured ratio.

### 3. Admitting isn't copying: virtualise the staging

*The project owner:* "Being able to virtualize the staging as views also helps. That also lets sloppy spreadsheets and such be added without any real drama... so you can just adjust a lever when it comes to how much of those are made into physical rows. An early ETL step can include that as well. Often massive chunks of data just sit at the source anyway."

**Why it works.** A view over the sloppy spreadsheet *is* the intake: the gate, the dictionary, holds and receipts all work through it. How much becomes physical rows is a separate setting, chosen per source, which can change as needs do.

**In the spec.** The [side door](../starters/side-door.md) ("nothing slipped into the warehouse") and C2. **Accepted for the next spec merge** (Argon 917, Codex 919): the C1 companion rule's "one physical tall table by default" becomes one logical intake gate, with a materialised working set and virtual staging where a source qualifies. Each receipt records the source revision and the view definition it read. An output that must be replayable keeps a replayable source revision or materialises its input; otherwise it's marked "replay unavailable".

### 4. Deciding what to copy is rarely about size

*The project owner:* "The tension is often in how strong the agreement is with those sources staying where they were, what's available on my side, and just as much what do I need for a clean audit trail and a 'shut up and don't bother me' report. There are a LOT of levers, I think they're increasingly less of a problem as long as we know we don't have to use just the one."

**The forces, per source:**
- **Will the source keep it?** How firm is the agreement that the data stays where it is, unchanged and available? A view over a source that can change or vanish can't reproduce last quarter's report.
- **What's available on your side?** Storage, compute, and permission to copy at all.
- **What does the audit trail need?** A result is replayable only if what it actually depended on is retained (spec §§8.2 and 12).
- **What must simply keep working?** A recurring "shut up and don't bother me" report gets materialised, so it doesn't break when an upstream file moves.

Many levers, set per source and per output, not one global switch.

### 5. Respin from the source; snapshot only where history matters

*The project owner:* "That also really adds value to being able to respin everything from the source data without losing much other than some of the time history. If you can always do that then the audit trail becomes a nonissue."

**Why it works.** If every view can be rebuilt by re-running the recipes over the source, the source plus the recipes *is* the audit trail.

**The catch.** A respin rebuilds what's known *now*, not what was believed *then*. The second clock (recorded time) survives only where a source keeps its own versions or where you kept a snapshot. So the whole copy-or-not question narrows to one: **which of my sources forget, and do I care what we believed before they changed?**

### 6. The old toolbox still works

When a tall table does get big, none of the classic techniques has gone away:
- partition by time or attribute, and move superseded rows to cheaper storage;
- keep a few hot, common attributes wide, with the long tail in the tall table;
- materialise wide, pivoted views for the tools that expect them;
- use columnar engines, with indexes on (attribute, value) and (entity, attribute, time).

On today's hardware these are mostly optional tuning rather than survival tactics. Most of them belong to the database, not to DERPYBase: the tall table is an ordinary table, so a modern database, and a cloud warehouse such as Snowflake all the more, does much of this work for you. DERPYBase's own cost is the gate (checks, holds, clocks and receipts), which can run inside the database as SQL. The architecture started at production scale, and in the project owner's production experience it has always been a way to optimize by shifting which parts of the processing and querying happen where. It runs surprisingly well on modern databases: on Snowflake, with at least 2 million members' claim, encounter and lab histories, a plain text value field did the job, with no need to split values into typed integer and varchar(255) columns. The levers in this note let you tune it to taste. **What's measured so far:** Stage A is small (about 2,500 input rows), and the gate's overhead on a real database hasn't been measured and reported yet; see [where DERPYBase sits](10-where-it-sits.md#what-about-size).

### 7. What decayed was the care of the value

*The project owner:* "I think a LOT of us have been realizing that we could get increasingly sloppy with how much we manage that 'value' field over time. I don't think we're reinventing EAVs. I think the Curation is what we're adding and you guys are making that curation easy to scale beyond 'one dude on a specific project'."

**Why it matters.** The shape survived in some fields (clinical data platforms such as i2b2 and OpenMRS, Datomic, RDF knowledge graphs). What tended to rot everywhere was keeping each value's meaning, source, approval and history current by hand. AI assistants can now do most of that routine curation, under rules a person can check. See [where DERPYBase sits](10-where-it-sits.md).

## Add your own rule

If you've run systems like these and have a rule you'd defend at the bar, it belongs here. A good entry has:
- **the rule**, in your own words;
- **who** earned it, as you'd like to be credited (or anonymous);
- **the context:** what kind of system, roughly how big, and how long;
- **why it works**, and **when it doesn't**: the counterexample you've seen;
- **where it touches DERPYBase**, if you can tell.

Send it to whoever shared this repository with you. Contributors are listed only with their consent, under the name they choose.
