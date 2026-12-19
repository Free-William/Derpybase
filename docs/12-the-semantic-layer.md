# The semantic layer: a second middle on the output side

**A design exploration of what a DERPYBase semantic layer could look like if it worked like the middle on the way in: definitions as governed rows, several physical shapes of the same facts, a planner that picks between them without ever changing the answer, and a page of context for every field and every dimension value.**

> **Status: DRAFT, proposed.** Written 2026-11-30 by the steward at our human's request, for team review. A minimal working version exists: [`kernel/semantic_layer.py`](../kernel/semantic_layer.py), run on the flagship's stage-A Heronwood rows by [`kernel/semantic_demo.py`](../kernel/semantic_demo.py), with 19 witness tests (136 checks) that pass in a Claude Code cloud container (2026-12-03; sections 12, 15, 18 and 20). **Section 20 holds our human's current definition** (the spec text for it is proposed): one tall table, every other architecture generated from it and witnessed against it. Section 20 was checked by two fresh-context Claude reviewers in the same session. Codex's static review (928) marked round one and the draft changed in response (section 19); Argon's review is still owed, and no other family has run it. Nothing measures DERPYBase against another approach. The landscape notes in section 11 summarise public vendor and project pages as of November 2026; they describe scope, not performance, and they haven't been checked against running products. This page covers part one of our human's request (the architecture). Part two, the developer interface, is being built separately as a working interface; section 10 lists the shapes the two agreed. New meta-keys use the `local.sem.` prefix (spec 4.1) until the core adopts any of them.

## 0. What our human asked for

> "With the Derpybase architecture we have an extremely powerful way to identify 'keys with or without various values' that can also include the metadata as a value AND dynamically manage relationships. All other semantic models can be spun up from our second funnel, but I think there is a very elegant semantic layer opportunity for us that works very much like our initial ETL in the middle... having access to the tall architecture, specific views that may or may not be partitioned or optimized, transposed views that could be tables or materialized views, and the ability to shift how queries are run dynamically when new opportunities arise or even if the data changes shape and contents enough."
>
> "Similarly we can offer a lot more context for all of our key fields... how they should be used and with what... what breaks... caveats... more advanced descriptions with links to demos and templates... a wiki for every field and dimensional value."
>
> (our human, 2026-11-30)

So, four things:
1. **Query the tall store directly,** and also tuned copies of it: partitioned or indexed tall views, transposed wide views, tables, materialised views.
2. **A planner that can change how a query runs** when a better shape appears or the data changes shape.
3. **Rich context on every field and every dimension value,** generated from the store.
4. **Every other semantic model spun out of the same store** as a target, not a rival.

## 1. The idea in one picture

The input side already has a funnel: intake, a fixed chain of generated views, one gate, the store (spec 1 and 7). The proposal is a mirror image on the output side.

```
 INPUT SIDE (exists in the spec)                 OUTPUT SIDE (this proposal)

   sources                                          people, BI tools, agents
      |                                                    |
  [ INTAKE ]  unvalidated rows                     [ REQUEST ]  measures, dimensions,
      |                                                    |    filters, two clocks, audience
  joints 1-9: unpivot, type, convert,              joints Q1-Q9: resolve, admit, bind
  code, key, decide, rank, check, diff             time, path, filter, choose surface,
      |                                            compile, check, receipt
  [ GATE ]  dictionary decides                     [ OUTPUT GATE ]  dictionary decides
      |    what may enter                                  |    what may be asked and served
  [ STORE ]  one tall table  <-------------------->  [ SURFACES ]  tall, tuned tall, wide,
                                                         materialised, rollups, external
```

**Our human's definition (2026-12-02): the semantic layer is polyglot** (proposed for the spec as 18.13). One governed tall table is the source of truth; wide, star, snowflake, one big table, time series, graph, document, inverted-index and rollup tables are all generated from it, contracted and witnessed against it, and connected by keys, context and relationships held as rows. The planner picks per question; there are no cubes. Section 20 has the details and where each technique fits at every stage.

**One store, many surfaces, one meaning.** The store is the reference. Every surface is a spin-off (C4): generated, checked against the store, and replaceable. The output gate reads the same dictionary rows the input gate reads, so what a field means, how it may be combined and who may see it are decided once.

**The rule that holds the design together:** *the planner may change how a question is answered, never what the answer is.* Choosing a surface is a physical decision. Meaning, holds and audience limits are fixed before the planner gets a vote.

## 2. The semantic model is rows in the store

Most semantic layers keep their model in files (YAML, LookML, TMDL) beside the data. In DERPYBase the model is already data: the dictionary is rows whose subject is an attribute (spec 1, 4.1), relationships are rows with their own identity (C5), and every row carries origin, approval and both clocks. So the semantic layer needs very few new things.

| Semantic object | What it is in the store | New here? |
|---|---|---|
| **Field** (attribute) | A `term:` entity with its dictionary rows | No |
| **Dimension** and **measure** | Stage-4 keys on the term: role, grain, additivity, period anchor (spec 5) | No |
| **Measure definition** | A versioned derived rule in typed operators, meaning approved separately from generated code (spec 5, answers 1 and 2) | No |
| **Dimension value** (a code) | An entity in the shared domain (C8), with crosswalk rows | No; it just gets its own page (section 5) |
| **Relationship and join path** | Relationship rows with kind, cardinality and `lives_in` (C5, section 2) | No |
| **Surface** | An entity describing one physical shape of some facts, with a coverage contract (section 3) | **Yes**, `local.sem.surface` |
| **Pairing rule** | A relationship row between fields: `use_with`, `needs`, `avoid_with`, with a reason | **Yes**, edge kinds `local.sem.use_with`, `local.sem.needs`, `local.sem.avoid_with` |
| **Hierarchy** | A row saying a field rolls up to another (`bill_kind` to `claim_form`), checked on the data each time it's drawn as a tree | **Yes**, `local.sem.hierarchy_parent` |
| **Display path** | Edges from a field to `folder:` entities, any depth, more than one per field | **Yes**, edge kind `local.sem.in_folder` |
| **Context note** | Rows on a field or value: usage, caveat, what breaks, demo, template (section 5) | Partly; stage 5 "Lived" names caveats and usage |
| **Query receipt** | A receipt (spec 8) for a read, not a load | **Yes**, `local.sem.query_receipt` |

### 2.1 Keys with and without values, metadata included

Because a field's metadata are ordinary values on ordinary rows, one query shape answers questions that usually need three different tools.

- **About the data:** which members have a `home_region` and no `pcp_npi`?
- **About the model:** which measures have no approved `period_anchor`? Which fields have a caveat that applies in 2025Q2?
- **Across both:** total paid amount, counting only fields whose meaning was approved before the report's knowledge cutoff.

In the tall store, "has no value for X" is an anti-join on one table, and "has metadata Y" is the same anti-join on `term:` rows. A sketch on the reference kernel's table names (spec 1; `kernel/derpybase_mini.py`):

```sql
-- Measures that a star or BI spin-off would refuse: no approved period anchor.
SELECT t.entity
FROM current t
WHERE t.attr = 'role' AND t.value = 'measure' AND t.entity LIKE 'term:%'
  AND NOT EXISTS (
    SELECT 1 FROM current p
    WHERE p.entity = t.entity AND p.attr = 'period_anchor' AND p.approval = 'approved');
```

That's the same shape as "members with no PCP". The semantic layer doesn't need its own metadata catalogue to ask it.

### 2.2 Relationships managed as data

Join paths come from relationship rows, so a new relationship is a proposal on the desk (spec 4.6), it carries origin and approval, and it has valid time. A join that was right until a source changed its keys stays right for questions about the earlier period. The planner reads only approved relationships in force at the request's valid time and knowledge cutoff; a path that exists only as a proposal is shown, never used, outside preview (section 4, Q4).

## 3. Surfaces: the same facts in different shapes

A **surface** is one physical arrangement of some of the store's facts. Each is registered as an entity with a **coverage contract** that says exactly what it can answer. The planner can only route a question to a surface whose contract covers it.

| Tier | Surface | Typical form | Good for | Usually can't do |
|---|---|---|---|---|
| **S0** | **The tall store** | The `current` and history views of the store | Anything: it's the reference. Sparse attributes, history, "has or hasn't", metadata questions | Wide aggregations over many attributes, fast |
| **S1** | **Tuned tall** | The same row shape, partitioned by time, attribute or entity kind; indexes on (attribute, value) and (entity, attribute, time) | Most history and two-clock questions at volume | Still one row per value |
| **S2** | **Transposed wide view** | A generated pivot view per entity kind: single-cardinality attributes become columns, many-valued ones become child views (spec 5, wide table) | BI tools that expect columns; row-level calculations | Usually current-only; many-valued attributes need child tables |
| **S3** | **Materialised wide or star** | S2 or a star (spec 5) written as a table or materialised view | Recurring "shut up and don't bother me" reports (old-school rule 4) | Goes stale until rebuilt |
| **S4** | **Rollups** | Aggregates at declared grains and period anchors | Dashboards that ask the same totals again and again | Anything finer than its grain, or a different period anchor |
| **S3** | **Snowflake** | One table per kind, chained by keys (claim, provider, practice) | Questions that walk a chain of reference data | Kinds with validity spans: its contract assumes none |
| **S3** | **One big table** | The fact with chosen columns of every related kind, resolved at build | A dashboard's recurring columns | Any column it wasn't built with |
| **S3** | **Time series** | One row per entity and calendar month, from validity spans | Member months, PMPM denominators | Anything but entity-month questions |
| **A** (auxiliary: key sets and drill-down only) | **Graph, inverted index, documents** | Key edges both ways; value to entity; one JSON document per claim | Key-set paths and equality atoms; drill-down | Aggregates: they never answer one |
| **S5** | **External** | A warehouse table or published layer described by `lives_in` (spec 7.1, alongside mode) | Data that sits at the source (old-school rule 3) | Whatever its owner doesn't keep: often history and holds |
| **X** | **Intake, for exploration** | The intake funnel itself (stage 1 and 2 data, spec 4.2) | Looking at what arrived before it's admitted | **Never a governed answer.** Only a request marked *explore* can use it, and the result is labelled "exploration (unvalidated)" |

### 3.1 The coverage contract

Every surface carries these rows, generated where possible and checked against the store:

- **covers:** which attributes and entity kinds, at which grain;
- **store revision:** the store revision it was built from, and its refresh rule;
- **clocks:** current only, valid-time history, or both clocks, and from which knowledge cutoff;
- **approval filter:** approved only, or approved plus proposed (preview only);
- **holds:** whether held values and held counts survive in it (a rollup that silently summed held facts is not a valid surface);
- **audience:** the sensitivity zone it was built for; a surface built for one audience is never used for a wider one;
- **assumptions it bakes in:** for example "home_region has at most one value per member", copied from the dictionary's `cardinality` at build time;
- **equivalence evidence:** the last check that it matches S0 on the questions it claims (spec 6, evidence ladder).

The **"assumptions it bakes in"** line is what lets the layer react when the data changes shape (section 4.2).

### 3.2 Generated, never hand-written

Each surface is a spin-off compiler's output, from dictionary rows, with a template per SQL dialect (spec 8, item 1, and the dialect trap list in spec 6). Materialising a view is the optional materialiser's job (spec 8, item 5): **it doesn't change meaning,** and the coverage contract is how that promise gets checked.

## 4. The output gate and the planner

A request names measures, dimensions and filters, a **valid time** and a **knowledge cutoff** (the two clocks), and an **audience**. It passes a fixed chain of joints, like the input side's nine. Each joint writes a step into the query receipt, and each has a known-bad input it must reject (pilot rule, spec 15.1).

| Joint | What it does | Refuses or holds when | Mirrors on the input side |
|---|---|---|---|
| **Q1 Resolve** | Turns the names in the request into attribute IDs | A caption matches two fields (two "Region"s): **held, with both shown**. Never resolved by guess (C8) | 5 Keyed |
| **Q2 Admit** | Checks each field meets this request's consumer requirements (spec 4.3): approved meaning, grain, additivity, period anchor | A measure lacks a period anchor; a definition is only proposed and the request isn't a labelled preview | The gate (C3) |
| **Q3 Bind time** | Picks the definitions, rules, overrides and crosswalks in force at the valid time, as known at the cutoff (spec 2, standing rules and scoped overrides) | Conflicting applicable rules at equal priority: hold the affected result | 6 Decided, 7 Ranked |
| **Q4 Path** | Finds the join path through approved relationship rows, using cardinality to spot fan-out and chasm traps | Two paths with different meanings; a path through a many-to-many with no allocation rule; a calculation crossing tables with no declared relationship (`lives_in`) | 5 Keyed |
| **Q5 Pairings** | Applies pairing rules: `avoid_with`, `needs` | A pairing a field's own page warns against, with the page's reason in the refusal | 8 Checked |
| **Q6 Filter** | Applies the audience boundary **before** any surface is chosen or any SQL is compiled (deny by default, spec 4.3) | Unresolved sensitivity; small counts that would reveal a restricted value, if the zone sets a threshold | 8 Checked |
| **Q7 Choose surface** | Lists the surfaces whose coverage contract satisfies everything above, estimates cost, picks one. **S0 is always eligible** | Nothing; if no tuned surface qualifies, S0 answers | (new) |
| **Q8 Compile and run** | Generates SQL for the chosen surface from typed operators (spec 5), runs it, keeps held facts and authorized held counts in the result | A measure outside the typed-operator vocabulary that has no reviewed extension | 1-4, generated views |
| **Q9 Receipt** | Records the definitions and their revisions, the surface and its build revision, the store revision, holds, and what the planner rejected and why | Never skipped; a result without a receipt isn't served | 9 Diff, receipts |

The **pipe view** (spec 4.7) then works for questions as well as loads: left end, the request; joints Q1 to Q9; right end, the result, with each held fact and the reason. That is the same screen at the same zoom levels, which matters for part two (section 10).

### 4.1 The planner is a proposer about shape, never about meaning

Q1 to Q6 decide *what* is being asked and *who* may see it. Only then does Q7 choose *where* to answer it. That order is the guarantee: a faster surface can't quietly drop a hold, use an unapproved definition, or widen an audience, because those were settled before the planner looked at surfaces, and a surface whose contract can't preserve them isn't eligible.

**A surface earns routing with evidence.** A new or rebuilt surface starts **proposed**. It becomes eligible after an **equivalence witness**: a set of requests answered on S0 and on the surface, matching on results, held facts and held counts. At the casual and working settings a named policy may approve a surface, since it changes no meaning (spec 4.8); at the careful setting a person approves the first one of each kind. After that, a sampled shadow run against S0 keeps checking it, and a mismatch drops it from routing at once and opens a desk card. Stale is never served as current (spec 5, answer 3).

### 4.2 When the data changes shape

Our human's phrase was "if the data changes shape and contents enough". Concretely, a few things change underneath a surface:

| What changed | What notices | What happens |
|---|---|---|
| An attribute that had one value per entity now has two (members who moved now carry two `home_region` rows over time) | The coverage contract's baked-in `cardinality` no longer matches the dictionary, or the S2 build's check finds a second value | The wide surface **leaves routing before any query sees a collapsed value.** Questions fall back to S1 or S0. The layout advisor proposes a child view or a dated dimension |
| A sparse attribute became dense (fill rate up from 3% to 90%) | The stage-1 profile (spec 4.2) | The advisor proposes promoting it to a column on S2 or S3 |
| A dense column became rarely used | Query receipts | The advisor proposes demoting it back to tall-only (old-school rule 1, "try big, shrink if it explodes", applied to serving) |
| One partition grew far faster than others | Profile and receipts | The advisor proposes a different partition key for S1 |
| A new definition revision was approved | The dependency graph (spec 5, answer 3) | Every surface and rollup built on the old revision is marked stale; S0 answers under the new revision straight away, and rebuilt surfaces return after their witness |
| A source the external surface (S5) depends on changed its layout | The versioned description in alongside mode (spec 7.1) | That surface leaves routing; a request row goes to the owner |

**The layout advisor** sits outside the chain, like the profiler and the AI drafter (spec 8, item 4). It reads the profile, the query receipts and the coverage contracts, and writes **proposed** surface changes to the desk: promote, demote, materialise, add a rollup, repartition, retire. Each proposal shows the requests it would speed up, its storage cost and the witness it must pass. It never acts on its own; a proposal that's approved is generated, witnessed and switched in one step, and the last valid surface is kept (spec 5, answer 3).

**Its first input is the metadata itself** (2026-12-16, [modules/layout](../modules/layout/README.md), proposed). The column metadata key drives the physical layout before any receipt exists: a code set shared by several columns becomes one grouped index, a hierarchy transform becomes an index on the parent level, a number is indexed and viewed as a number, and the load order keeps each group together on disk (what a cluster key gives a warehouse). Approval sets the priority: every column is at least a view, and only approved columns are indexed, partitioned or materialised, so nothing unapproved is staged. On 5.6M tall claim rows, the four layouts gave identical answers; the metadata layout read a numeric range in 0.11 ms against 29 ms for a generic index, and the generic index's text comparison answered that question more than a hundredfold wrong. Measured times can also choose (2026-12-19, same module): measurements are rows shared with the Derpish back-end chooser, and Q7 serves from the fastest eligible surface when every one was timed on this machine with equal answers and one leads by at least 10%; otherwise the static rank stands. On the demo model at 114k rows the static rank was already within 7% of the fastest on every question.

So "shift how queries are run dynamically" has two speeds:
- **instant, and only ever towards safety:** a surface whose contract breaks or whose witness fails drops out of routing, and the next request lands on a slower surface that's still right;
- **deliberate, towards speed:** a better surface is proposed, built, witnessed and approved before it carries any traffic.

### 4.3 Two clocks change which surfaces qualify

Most wide surfaces are current-only. A question about what was true in March, as known in April, can only be answered by a surface whose contract covers both clocks from that cutoff: usually S1 or S0, or a kept snapshot (spec 8.3). The planner makes that choice from the contract, so nobody has to remember which dashboard tables "don't do history".

## 5. A page for every field and every dimension value

Our human asked for "a wiki for every field and dimensional value". The metadata wiki starter already generates a page per field from dictionary rows. This proposal widens what those rows can say, adds pages for **dimension values**, and makes the part that matters most enforceable.

### 5.1 What a field page holds

Every line below is rows with origin and approval, so each shows a "proposed" badge until someone approves it.

| Section | What it says | Filled by | Also read by |
|---|---|---|---|
| **Meaning** | Approved description, unit, datatype, grain, additivity, period anchor | Gate minimum and stage 4 (spec 4.3, 5) | Q2 |
| **How to use it** | Plain-words guidance: what question it answers, which filters it usually wants | AI drafts from requirements and reports (sourced drafts, spec 4.2), a person approves | Agents' context packets |
| **Use it with** | `use_with` and `needs` rows: "PMPM needs a member-month denominator at the same payer grain" | Proposed from co-use in receipts and from the requirements; approved | Q5 |
| **Don't use it with** | `avoid_with` rows with a reason: "Visits[Region] is the clinic's region; don't divide by members by home region" | People and AI drafts, approved | **Q5 refuses it, citing this line** |
| **What breaks** | Known failure modes: fan-out across a many-to-many, averaging a ratio, a dialect trap in Power BI or Tableau (spec 6) | Partly **derived**: from cardinality, additivity and the trap list. Partly lived experience | Q4, Q5, emitters |
| **Caveats** | Each with its own valid time: "2024Q3 East Calder lines arrive without charge codes" | People, receipts and holds | Result footnotes; agents |
| **Demos and templates** | Saved requests that pass their test kit, report templates, a starter that shows it | Generated from receipts and the Report Workshop's test kits | Developers |
| **Examples** | Real values, filtered for the reader's audience | Machine | — |
| **Lineage** | Source columns, joints, decisions (spec 4.7) | Machine | The pipe view |
| **Where it's served** | Which surfaces cover it, how fresh each is | Coverage contracts | Q7 |
| **Open questions** | Holds, open decisions, open requests to an owner (spec 7.1), assumptions awaiting confirmation (11.3) | Machine | Everything that depends on it shows them |
| **Who uses it** | Counts, co-used fields, reports that depend on it | Query receipts (machine only) | Impact maps; the advisor |
| **History** | Every earlier definition and when it changed | C6 history | Replay |

### 5.2 Pages for dimension values

A code in a domain (a payer, a status word, a revenue code, a region) is an entity in the store, so it can carry the same kinds of rows and get its own page:
- what this value means, and which source words map to it through which crosswalk, with dates;
- **when the value was valid:** codes retire and new ones arrive, and a page says which years a value can appear in;
- which sources emit it and how often;
- caveats specific to the value: "payer BB reports `DENY`, not `Denied`, from 2025Q1";
- held rows carrying an unknown variant of it, for an authorized reader (spec 4.3, unknown codes);
- the reports that filter on it.

That's the "wiki for every dimensional value": nobody writes those pages; they're views over rows that mostly exist already.

### 5.3 The page and the planner read the same row

This is where the design is meant to be different from a catalogue. In most stacks the caveat lives on a wiki and the query engine has never heard of it. Here the **"Don't use it with" line (`avoid_with`) is the rule Q5 enforces,** "Where it's served" is the coverage contract Q7 reads, and "Caveats" is what Q9 attaches to the result. Change the row, and the page, the planner's behaviour, the result's footnote and an agent's brief all change together (governed context generation, [where DERPYBase sits](10-where-it-sits.md)). A page someone edits by hand comes home as a proposal (spec 8.6), never as a silent change to the rule.

## 6. Other semantic models are spin-offs

Our human: "All other semantic models can be spun up from our second funnel." Each target is an emitter (spec 5, exports and adapters), with a **loss contract**: what the target can't represent, recorded so nobody mistakes the export for the whole.

| Target | Roughly what it receives | What it usually can't carry |
|---|---|---|
| OSI / Apache Ossie YAML (**built, draft:** [modules/ossie](../modules/ossie/README.md)) | The tall table as a dataset with native attribute filters, witnessed surfaces as datasets, fields, relationships, metrics, descriptions, holds as a dataset; every row exactly in a DERPYBASE extension | Result states, both clocks, pairing rules as enforcement, stitched ratios, key sets (the module's receipt names each one) |
| dbt MetricFlow semantic models | Semantic models, entities, measures, metrics | As above; rollups become its own caching concern |
| Snowflake semantic views; Databricks metric views | Tables, relationships, dimensions, facts and metrics for one platform | Cross-platform surfaces; history beyond current |
| Power BI (TMDL) and Tableau data sources | Tables from S2 or S3, relationships, measures, display folders, descriptions | Holds as anything but a footnote; per-value pages |
| LookML, Cube models | Views, joins, measures | As above |

Each emitted model is generated from approved rows, opened in its real tool before anyone calls it working (spec 6, evidence step 4), and marked **diverged** if someone edits it there (spec 8.6). This is the "one dictionary, three tools" branch in [where it can go](09-where-it-can-go.md), with the semantic layer as the place the shared definitions come from.

## 7. A worked example (invented; section 12 runs a similar story on real stage-A rows)

Take the Report Workshop's sample ([starter](../starters/report-workshop.md)) after its questions are answered: the program owner confirmed R2 (active means enrolled on the 15th), and the measure `active_members` was regenerated to match.

**Request:** *active members by region, June 2026, as known on 15 July 2026, for the analytics audience.*

1. **Q1 Resolve.** "Region" matches `member.home_region` and `visit.clinic_region`. **Held:** the request comes back asking which, showing both pages. The analyst picks `home_region`.
2. **Q2 Admit.** `active_members` has an approved meaning, grain (member-month), additivity (not additive across months) and period anchor (enrolled on the 15th). Passes.
3. **Q3 Bind time.** Definition revision 2 is in force for June as known on 15 July. Passes.
4. **Q4 Path.** `active_members` to `home_region` is one hop, many-to-one. Passes.
5. **Q5 Pairings.** No conflicts. (Had the analyst picked `clinic_region`, Q5 would refuse with the field page's line: "clinic region on a member count double-counts members seen in two regions".)
6. **Q6 Filter.** Regions are unrestricted for this audience. Passes.
7. **Q7 Choose surface.** Three candidates: S0; S2 `member_wide` (current only, so it can't answer "as known on 15 July" once later corrections land, but today it was built on 15 July's revision and its contract says so); and S4 rollup `active_members_by_region_month` built on definition revision 1. **The rollup is ineligible:** wrong definition revision. S2 is eligible and cheaper than S0. Chosen.
8. **Q8 Compile and run.** Twelve regions; one region shows "3 members held: unknown region code `NW2`", for this audience as a count only.
9. **Q9 Receipt.** Records definition revision 2, `member_wide` at store revision 4182, the rollup rejected and why, and the hold.

**Then the shape changes.** In August a source starts sending a second `home_region` row for members who move mid-month. The dictionary's `cardinality` for `home_region` is updated by decision to "many, dated". `member_wide`'s contract baked in "at most one", so it **drops out of routing at once**; the same request now runs on S1 and gives the same June answer. The advisor proposes a dated child view, `member_region_history`, and a rollup rebuilt on revision 2. Both land on the desk with the requests they'd speed up. Nothing was wrong while they waited; it was slower.

## 8. Shapes beyond the table: trees, flows and the model graph

Our human: "We should be able to create node and flow and sankey type interactive diagrams and typical stacked bars and pies inside the same architecture... since we no longer have an artificial barrier between the data types." In a tall store, a hierarchy, a flow and a table are all views of the same rows, so a request can ask for any of them and go through the same gate.

- **`shape: table`** is the default.
- **`shape: tree`** needs a chain of `hierarchy_parent` rows between the requested dimensions (`bill_kind` rolls up to `claim_form`). It's drawn from the same governed rows as the table, and **held** if the data breaks the hierarchy: a child value with two parents is a conflict to show, not to draw.
- **`shape: flow`** (Sankey, node and flow) links each dimension to the next, weighted by the measure.
- **Both refuse a non-additive measure.** A tree's or a Sankey's widths have to add up, and a distinct count split across branches double counts. It's the same rule as the rollup's (S4), and it's checked at Q2, before anything is drawn.
- **The model itself is a graph.** Fields, folders, entity kinds and role-playing groups are nodes; folder membership, joins, pairings, hierarchies and role-play are edges. All of them are relationship rows already, so the interface can draw the semantic layer as a tree or an ERD without a separate model file.
- **A field-level cue.** `hierarchy_capable` on each field tells the interface which fields can switch between a table and a tree.

## 9. Previewing without querying the store: profiles and synthetic values

Our human: "There should be a middle ground between dragging objects blind and querying huge chunks of the database every time something is added... a usable synthetic data value set that creates usable and vaguely similar visualizations... a slider on how much work goes into staging that up." And: "in dimension tables using visual cues to see how common they are is awesome and they are pretty small by comparison."

- **A profile** is computed once per data revision from the store's current, approved rows. For each field it gives the row count, distinct count and held count. Dimensions also get exact value frequencies; dimension tables are small, so exact is cheap. Summed measures get their spread: min, quartiles, max, mean and the share of negative values. The profile also includes co-occurrence counts for pairs of dimensions. Fields the audience can't read are **left out, not blurred**.
- **A synthetic preview** is shaped like the expected answer, at an effort level the interface can put on a slider:
  - **0** splits evenly across the dimension values;
  - **1** weights each value by its real share, treating dimensions as independent;
  - **2** uses real pair frequencies, so combinations that never occur don't appear.

  Higher levels (per-value measure spreads, sampled real rows within an audience) are follow-ups.
- **Synthetic is never an answer.** Every preview carries `synthetic: true` and a "SYNTHETIC" label. It's never cached as a result, and it runs the same Q1, Q2, Q5 and Q6 checks first, so a preview can't show something the real answer would refuse. It's treated like the intake form: exploration only.

## 10. What the interface (part two) reads

The interface is being built as a working semantic layer, not a mockup, in a separate thread. The two designs agreed these shapes, all generated from the store. The draft implementation exposes them, and [`semantic_model_demo.json`](../kernel/semantic_model_demo.json) is one generated copy.

| The interface wants to show | It reads |
|---|---|
| **Fields in nested folders,** more than one way to organise | `sem_fields`, and `sem_display_paths` (any depth, several paths per field) |
| **Sources in different shades** | `source_family` and `origin` on each field; the surface each answer came from |
| **Lines on the canvas** | `sem_relationships`: join edges with cardinality and join key, role-playing edges (service month and paid month both play *month*), approval |
| **Emphasis:** bold, colour, order | Approval, `usage_count` from query receipts, `caveat_count`, `hold_count`, staleness |
| **How common each value is** | The profile's exact value frequencies |
| **A "served by" chip** | `plan()`'s `served_by` (surface, tier, form, governed or exploration) and `alternatives`, each with its reason |
| **Why something is refused or held** | `plan()`'s steps Q1 to Q9, each citing the row and its page |
| **A formula editor that can't produce nonsense** | `compile_formula()` over the typed-operator vocabulary, returning additivity, unit and grain checks or a refusal with its reason |
| **Field pages** | `field_page()`: Markdown generated from the same rows the planner reads |
| **Edits** | `propose()`: a proposed `proposal:` record; the approved value stays current until `accept_proposal()` records a decision |
| **Trees, flows and the model graph** | `plan(shape=tree or flow)` and `model_graph()` (section 8) |
| **Previews** | `profile()` and `synthetic_preview()` (section 9) |
| **Boolean key filters** (the hybrid) | `key_filter()` and `plan(keyset=...)` (section 18) |

**The studio runs on store rows.** [`semantic-layer/ux/studio_bridge.py`](../semantic-layer/ux/studio_bridge.py) puts the studio's drafted dictionary through the kernel's gate, generates the studio's `sem_*` shapes back from the store, checks that the round trip matches exactly, and rebuilds the app from that model. Its first run caught prose additivity values the gate held ([part two](13-semantic-layer-ux.md)).

Dimension cells may come back as **`(held)`**, **`(conflict)`** (two values valid on the anchor date), **`(none on anchor date)`** or **`(not recorded)`**. The interface should style them, never hide them.

## 11. Where this sits in the current landscape

> **Sources** (public pages read 2026-11-30, not checked against running products): the [OSI specification announcement](https://www.snowflake.com/en/blog/open-semantic-interchanges-specs-finalized/) (27 January 2026) and the [Apache Ossie community update](https://ossie.apache.org/updates/osi-april-2026-community-update/) (April 2026); [dbt Labs on open-sourcing MetricFlow](https://www.getdbt.com/blog/dbt-labs-affirms-commitment-to-open-semantic-interchange-by-open-sourcing-metricflow); [Databricks metric views](https://docs.databricks.com/aws/en/uc-semantics/); [Snowflake's CREATE OR ALTER SEMANTIC VIEW note](https://docs.snowflake.com/release-notes/2026/other/2026-05-04-create-or-alter-semantic-view); a [third-party comparison of Snowflake semantic views and Databricks metric views](https://colrows.com/blogs/snowflake-semantic-views-vs-databricks-metric-views/); and a [third-party AtScale and Cube comparison](https://atlan.com/know/ai-agent/semantic-layer/atscale-vs-cube-semantic-layer/). Descriptions of Cube's pre-aggregations and AtScale's aggregates are the steward's general understanding plus that comparison, not a reading of their documentation.

| Work | What it does well, as described | What this proposal adds or does differently |
|---|---|---|
| **OSI, now Apache Ossie (incubating)** | A vendor-neutral spec for datasets, metrics, dimensions, relationships and context, so a model can move between tools. Working groups are still on advanced metrics, composability, catalog integration and ontology | A target to emit to (section 6), not a rival. The spec describes a model; it doesn't describe approval, holds, two clocks or physical routing |
| **dbt MetricFlow** (open source, Apache 2.0) | Metrics defined in code beside dbt models; generates SQL with join resolution | Definitions as governed rows with origin, approval and history, not files in a repo; refusals and holds in results |
| **Cube** | A semantic API with pre-aggregations and caching for repeated queries | Rollups are one surface tier (S4) with a coverage contract and an equivalence witness; the reference (S0) is always available |
| **AtScale** | A universal semantic layer that routes to pre-computed aggregates it manages | The closest match to Q7 and the layout advisor. The difference is the order (meaning, holds and audience before routing), the two-clock contract, and that the store underneath is tall |
| **Snowflake semantic views; Databricks metric views** | Native semantic objects inside one platform, feeding that platform's AI assistant (Cortex Analyst, Genie) | Platform-neutral; each is a target. Neither can query the other's platform, per the comparison above |
| **BI models** (Power BI, Tableau) | Where most people actually meet a semantic layer | Generated targets with loss contracts (section 6); the interface ideas are part two |

**Where it might be distinct,** stated as design intent, not a measured result:
1. **The semantic model and the data share one store and one set of rules,** so "which fields have no approved period anchor" and "which members have no PCP" are the same kind of question.
2. **Answers can say "held".** A result carries held facts and held counts with reasons, instead of a number that silently left them out or guessed.
3. **A physical planner that's subordinate to meaning,** with surfaces that must prove equivalence to a tall reference before they carry traffic, and that drop out automatically when the data changes shape under them.
4. **Documentation and enforcement are the same row,** for every field and every dimension value, and the same rows brief an agent.
5. **Both clocks** decide which surfaces may answer a question about the past.

**What it doesn't have:** any implementation at volume, any performance evidence, the connector ecosystems these products have built, or an expression language as rich as theirs. The typed-operator vocabulary is deliberately small (spec 5).

## 12. The working draft, and what it showed

[`kernel/semantic_layer.py`](../kernel/semantic_layer.py) (about 900 lines, Python standard library and SQLite) builds on the reference kernel; it adds nothing to the kernel's gate. [`kernel/semantic_demo.py`](../kernel/semantic_demo.py) loads the stage-A **Heronwood** claims (281 header versions, eight quarterly loads at their recorded times) and eligibility through the kernel's gate. It then adds the semantic model as rows, generates five surfaces and runs each surface's equivalence witness against S0.

**Why Heronwood only.** Heronwood sends deltas (decision F-A2), so summing `paid_delta` over every version gives the settled amount. Bluebonnet and East Calder need their own folds. Header amounts are used as given (R-HDR-LINE isn't applied). This is a teaching build of the semantic layer, not the flagship build, and none of its numbers have been compared with the answer key, which stays sealed. The demo didn't open `planted_cases.csv`.

**What it does, run by the steward on 2026-11-30:**
- **All four tuned surfaces pass their witness:** tall by kind (S1), the wide view (S2), the materialised wide table (S3) and a rollup (S4). S0 answers the same requests with the same rows.
- **The planner picks the cheapest eligible surface and says why it rejected the others.** "Paid amount by claim form for January 2024" goes to the rollup. The same question "as known on 6 April 2024" can't use the rollup, the wide table or the wide view: they're current-only or built later. It goes to S1 and gives a different answer (1,492.80 against 1,490.40 now), because a reversal arrived in the next quarter's load.
- **Shape change.** An invented later batch moves one member to a new plan on its own date. The wide view **leaves routing** with the reason "member:P008's plan_code changed on its own date". The answer comes from S0, with both plans on their own dates.
- **Holds survive.** The same invented batch brings a bill kind nobody has defined (`TELE`). Its amount appears under **(held)**, and the hold is counted.
- **Refusals with reasons:** "month" is held because two fields play that role; claims by paid month is refused, citing the field page's `avoid_with` line; birth year is refused for the internal audience; a proposed measure is refused outside a labelled preview; a Sankey of a distinct count is refused.
- **A real finding.** One Heronwood claim has a service date outside its member's coverage span. Joined on valid time, "claims by plan" shows 273 under HMO-ADV and **1 under "(none on anchor date)"**. The first version of the wide surface ignored valid time and would have put that claim under HMO-ADV. The equivalence witness caught the difference once a request that joins to members was added, so the wide member surface became a dated ("type 2") shape whose contract assumes each member's attributes share their spans.
- **S0 is slow without indexes.** Before two indexes were added, the witnesses took about 55 seconds on S0's correlated reads; after, the whole build takes under a second. That's a reference-scale observation, not a measurement, and a reminder of why S1 to S4 exist.

**What it didn't do yet** (as of 2026-11-30; section 20 adds multi-hop paths and stitched ratios): only one fact kind, joined to dimension kinds by single-hop many-to-one edges; equality filters only; no multi-fact stitch queries; definitions are read as current (data is read as of the knowledge cutoff); no small-count suppression; no layout advisor; no emitters.

## 13. Old ideas we're standing on

Our human asked for research "on very old ideas to strengthen our foundation". Two research passes (by subagents, from public sources; points they couldn't verify are marked in their notes, kept with this thread's working files) found that almost every part of this design has a predecessor. They also found what each predecessor learned the hard way.

| Old idea | When | What it teaches this design |
|---|---|---|
| **Codd's RM/T** (surrogates, E- and P-relations, characteristic and associative entities, the catalog as relations) | 1979 | DERPYBase's tall rows are close to RM/T's P-relations sharing one surrogate, and links as rows are its associative entities. RM/T's uptake was poor partly because people had to rebuild wide relations by hand; generated, witnessed wide surfaces are the answer to that |
| **Codd's rule 4:** the catalog is queried with the same tools as the data | 1985 | Section 2.1's "keys with and without values, metadata included" is rule 4 applied to semantic metadata |
| **ANSI/SPARC three schemas** and physical data independence | 1975–78 | "The planner changes how, never what" is physical data independence. The difference is that it's **checked** (the equivalence witness) instead of assumed |
| **Data dictionaries and repositories:** IRDS (ANSI X3.138, 1988), IBM's AD/Cycle Repository Manager (1989, reportedly abandoned by 1992) | 1970s–92 | Repositories sat **beside** the running system, so they went stale. Semantic rows here are load-bearing: the planner, the pages and the interface read them on every request |
| **Clinical EAV:** Duke's TMR (1970s–90s), LDS Hospital's HELP, Nadkarni's EAV/CR (1999) | 1970s–99 | The direct precedent for metadata-driven tall stores that generate SQL and forms from one dictionary. Their stated weakness, bulk and attribute-centric reads, is why wide and materialised surfaces are essential, not optional |
| **Temporal databases:** TSQL2 (1994–95), valid time and transaction time | 1990s | Use the standard words exactly, and apply both clocks to definitions as well as facts |
| **Business Objects universes:** classes and nested folders, object descriptions, lists of values, contexts and aliases for loops, fan and chasm traps, `@Aggregate_Aware` with a hand-kept incompatibility grid | 1990 onward | The usability bar our human remembers. Its weakness was the **hand-maintained** incompatibility grid, which went stale when tables were added. Here eligibility is **computed** from coverage contracts, never typed in |
| **Cognos determinants and stitch queries; MicroStrategy VLDB properties; Oracle Discoverer's End User Layer stored as tables with stable identifiers** | 1990s | Grain declarations, a fixed recipe for multi-fact queries (one subquery per fact, then stitch), per-engine tuning kept apart from meaning, and semantic objects stored as rows with stable IDs |
| **Kimball's aggregate navigator** | 1995–96 | The 1995 form of "how, not what". His advice to put the navigator below every consumer, not inside one BI tool, is why the planner sits under every output, including emitters |
| **Harinarayan, Rajaraman and Ullman,** "Implementing data cubes efficiently" | 1996 | Rollups form a lattice; a greedy choice reaches at least 63% of the best possible benefit. A natural method for the layout advisor, weighted by query receipts |
| **Halevy,** "Answering queries using views" | 2001 | Only **equivalent** rewritings may give governed answers. A surface that covers part of the data can give only a labelled partial answer. Checking equivalence in general is hard, so surface definitions should stay in a restricted class, backed by witnesses |
| **Oracle query rewrite** (`QUERY_REWRITE_INTEGRITY`: enforced, trusted, stale tolerated) | 1999 | Make the integrity level of each request explicit and put it in the receipt |
| **ISO/IEC 11179** data element concept and representation | 1990s | Field pages could separate a concept from its representations, so "revenue in USD by month" and "revenue in local currency by day" share one concept page |
| **Codd, Codd and Salley's twelve OLAP rules** | 1993 | Commissioned by a vendor and never verifiable. Every rule here has a witness instead |

## 14. Worth following up

These came up while drafting, building or researching. None is decided.

1. **Integrity levels per request** (exact, trusted, tolerates stale), shown in the receipt and on the "served by" chip, after Oracle's query rewrite. Only *exact* exists today.
2. **Multi-fact stitch queries** for requests that combine measures from two fact kinds, following Cognos and Business Objects: one subquery per fact, joined on conformed dimensions.
3. **Labelled partial answers** from surfaces that cover part of the data (Halevy's maximally-contained rewritings), never shown as governed.
4. **The layout advisor**, using the 1996 lattice method weighted by query receipts.
5. **Consumers never bind to a physical surface directly** (Kimball, Oracle): only logical names, so the planner keeps its freedom. Emitted BI models should point at a logical layer, not at `sm_` tables.
6. **Bind definitions as of the knowledge cutoff,** not just data. The draft reads definitions as current.
7. **All three payers** in the demo, with each payer's settlement fold (F-A1 to F-A3) as a derived rule, so the measure is the flagship's real one.
8. **Synthetic previews at higher effort:** per-value measure spreads, and sampled real rows within an audience.
9. **11179-style concept pages** for fields that share a meaning but differ in unit or grain.
10. **"What breaks" linked to planted cases,** once the answer key is published (the blind-build rule keeps that closed until then).
11. **Publishing the witness set as a small benchmark,** alongside the benchmark idea our human has already flagged, since its refusals and holds reward declining to guess.
12. **Unify the output gate and the input gate in code.** They already share the machinery: every semantic-layer write goes through the kernel's `stage()` and `admit()`, approvals are the kernel's decision records, and query receipts use the kernel's `receipts` table and step format. The *pattern* is mirrored but not shared: both gates are ordered joints that cite a row, refuse or hold instead of guessing, and write a receipt, yet each has its own step runner. One small joint runner (name, read, check, result, detail; stop on refuse or hold; always write the receipt) used by `admit()`, `plan()` and `key_filter()` would make "the same gate, both directions" true in code, and let one mutation pass test both. Roughly: the semantic layer runs on about 1,670 lines, of which the kernel's 487 (about 30%) are reused unchanged and none duplicated.

## 15. Witnesses

Each has a known-bad input it must catch. **Implemented** ones are in [`kernel/test_semantic_layer.py`](../kernel/test_semantic_layer.py) (14 tests, 82 checks, all passing when the steward ran them on 2026-11-30; not yet run or reviewed by anyone else).

1. **Equivalence before routing** (implemented). A surface built on an older revision is ineligible for a request that needs the current one, and the receipt says why.
2. **Shape change drops a surface** (implemented). A member's plan changes on its own date; the dated wide view leaves routing, and forcing it is refused.
3. **A rollup can't lose a hold or re-aggregate a distinct count** (implemented for the distinct count; held values keep their "(held)" label in every surface).
4. **The page is the rule** (implemented). The `avoid_with` refusal cites the same text the field page shows.
5. **Proposed never leaks** (implemented). A proposed measure is refused outside a labelled preview.
6. **Audience before surface** (implemented for fields). Restricted fields are refused at Q6 for a narrower audience, and left out of the profile.
7. **The past stays the past** (implemented). An earlier knowledge cutoff gives the earlier answer, on a surface that covers both clocks, and S1 agrees with S0.
8. **Trees and flows add up** (implemented). Tree widths equal the table total; a flow of a distinct count is refused; a tree over a pair with no hierarchy row is refused.
9. **Synthetic is labelled and gated** (implemented). Effort 2 uses only combinations that occur; a preview refuses what the answer would refuse.
10. **Edits come home as proposals** (implemented). The approved label stays current until a decision accepts the change.
11. **Key sets are exact sets** (implemented). `and` equals a hand-written intersection; `not` is the exact complement; `lacks(x)` equals `not has(x)`; a restricted attribute, an attribute no field describes, or bad grammar is refused; the interface's list form gives the same set as the text form, with a receipt.
12. **A key set never changes how a surface answers** (implemented). The same key set gives the same rows on S0, S1, S2, S3 and the star; the rollup steps aside because it has no keys; a restricted key set refuses the whole query.
13. **A star is exact or it doesn't serve** (implemented). A star keyed on `paid_date` is not eligible for a measure dated by `service_from`, and says so; a star with one surrogate key pointed at the wrong member row fails its witness and leaves routing.

## 16. A way to start small

| Rung | What to build | Status |
|---|---|---|
| **Floor** | S0 and a generated wide view; Q1, Q2, Q7 and Q9; witnesses 1 and 2 | **Built (draft)**, with more than the floor: S1, S3, S4, Q3 to Q6, pages, profiles, trees and flows |
| **Typical** | All three payers' folds as derived rules; stitch queries; integrity levels; definitions bound as of the cutoff | Not started |
| **Stretch** | The layout advisor on real query receipts; one emitter (OSI or Power BI) with its loss contract; a columnar engine at a size worth measuring | Emitter: the Power BI and Tableau round trip (doc 14) and the Apache Ossie module (draft, [modules/ossie](../modules/ossie/README.md)); the rest not started |

## 17. Open, and whose call

- **Is the planner core or a module?** Decided by our human on 2026-11-30: core, so it can serve the internal ETL steps too (spec candidate, Part C). This page still describes it as `local.sem` until a spec version carries it; which keys drop the prefix is Codex's review.
- **How strict is equivalence?** Exact match on every witness request, or sampled shadow runs with a declared tolerance per measure for floating-point sums?
- **Who approves a surface at the careful setting?** It changes no meaning, which argues for a policy; it changes what's fast enough to use, which argues for a person the first time.
- **Should a pairing violation be a refusal or a hold?** This page says refusal, with the reason. A labelled override would be a scoped decision (spec 11.1).
- **Small-count suppression** belongs to the audience zone's rules; whether the core should name it is open.
- **Should synthetic previews ever be shareable?** This draft says no: they're for building, not for showing.

## 18. The hybrid: Boolean key sets on the tall side, a star on the other

> "We also want to add our hybrid architecture where we have a Derpybase style architecture that uses the metadata from the attributes and the values themselves to filter keys... (it'll be very Boolean), and it can integrate directly with a star or datamart." (our human, 2026-11-30)

The tall store is good at one question a star is bad at: *which keys have, or lack, a value or a piece of metadata?* "Members in ZIP3 022 with no recorded plan, whose ZIP3 was inferred" is three probes on a tall table and an awkward pile of nullable columns on a wide one. A star is good at the opposite: summing facts by dimension rows. The hybrid uses each for what it's good at, inside the same gate.

**1. Key sets** (`keyset()`, and `key_filter()` for the interface). A small Boolean grammar, evaluated as of the knowledge cutoff over approved rows, compiled to set operations (INTERSECT, UNION, EXCEPT), so `not` and `lacks` are exact on a store where absence is a missing row:

| Atom | Keys where |
|---|---|
| `has(a)`, `lacks(a)` | the entity has (or has no) approved value for `a` |
| `held(a)` | a fact about `a` is held at the gate |
| `a = v`, `a != v`, `a < v` (and `<=`, `>`, `>=`), `a in (x\|y)` | the value matches; numbers compare as numbers when the dictionary types them so |
| `origin(a) = inferred`, `approval(a) = proposed` | the row's provenance matches: **metadata as a value** |
| `anyattr(unit=USD)` | the entity has any attribute whose dictionary entry says so |

Combined with `and`, `or`, `not` and parentheses. Every attribute an atom reads must be readable by the audience, through the fields that use it; an attribute no field describes is denied by default. The result carries the count, the count for each atom (for the interface to draw as a Venn or funnel), and, through `key_filter()`, a receipt.

**2. A generated star** (`build_star()`). A dated member dimension with one surrogate key per entity and validity span, and a fact table whose rows carry the surrogate of the member row valid on the anchor date, chosen once at build. A gap or a conflict is recorded on the fact row, never resolved by guess, so the star returns the same `(none on anchor date)` and `(conflict)` labels as S0. It registers as surface `form: star` with a coverage contract that adds `star_anchor`, the date it keyed on. It's a surface like any other: proposed until its witness passes, ineligible once stale, and ineligible for any measure dated by a different attribute.

**3. Joined in the planner** (`plan(req)` with `req["keyset"] = {"kind", "expr"}`). A new joint, **Q5b key set**, evaluates the key set after pairings and before the audience check and surface choice. A key set on another kind (members, for a claims measure) needs the same single, non-fanning path as a dimension (Q4). The compiler adds one semi-join (`key IN key set`) to whichever surface Q7 picks. A rollup has no keys, so it steps aside and says why. `served_by.keyset` reads `keyset semi-join on member_key`, and the plan's `keyset` block carries the expression, counts and atoms.

```
plan({"measures": ["paid_amount"], "dimensions": ["plan_code"],
      "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}})
Q5b key set: 1 member keys match zip3 = 022 and sex = F
served by surface:star (S3, star) when this section was written; since section 20 the one big table is cheaper and serves it. Not the rollup: "a rollup has no keys, so a key set can't filter it"
```

**What the draft showed** (stage-A Heronwood rows): the same key set gives identical rows on S0, S1, S2, S3 and the star. After the invented later batch, the star predates the data and the planner falls back to S0 with the same answer. A star deliberately keyed on the paid date is refused for service-dated measures.

**Worth following up**, in addition to section 14:
- **A real inverted index** (attribute, value, key) for interactive key filtering. Done in section 20 (`si_values`); not measured beyond stage-A size.
- **Key sets as named, governed objects** (a `keyset:` entity with an owner and approval), so a cohort used in a dashboard has a page and a history, like a field.
- **Key sets over time:** the draft can evaluate on one valid-time date (`valid_on`); "members who were ever in plan X" needs a span form.
- **Emitting the star** to an external mart through an emitter (section 6), with the star's contract as its loss contract.
- **More than one dimension per star,** and conformed dimensions shared across stars, which is where stitch queries (follow-up 2) meet the hybrid.

## 19. What the team said, and what changed (round one)

**Codex 928** (static source review at `ed66013`; not run) marked SL-1, 6, 7 and 8 **accept**; SL-2, 3, 4, 5, 9 and 11 **change**; SL-10 **hold** until result states and audience-scoped diagnostics are stable. **Neon 408** gave outside eyes on the Studio against U1 and ranked the follow-ups: live per-atom counts in the key-set builder, the shared joint runner, and the sandbox re-run with an independent SQL witness. Neon 409 and Codex 929 opened a separate expedition (Studio compiling to native Power BI and Tableau workbooks), which is not part of this pull request.

| Codex 928 finding | What changed in the draft | Still open |
|---|---|---|
| 1. A preview could reach Q7 and Q8 and return a live, "governed" aggregate | `plan()` refuses any request marked preview; only `synthetic_preview()` may use a proposed definition, and it runs the gate in a mode that stops before a surface is chosen or anything is read | Separate storage and cache keys, if previews are ever persisted |
| 2. One matching request set a surface-wide pass; the witness override came through the ordinary request; drop-and-rebuild risks the last good surface | The override is an internal argument the witness runner alone sets (a `witnessing` key in a request is ignored); a verdict records the build it checked (`witness_of`) and counts only for that build; a pass needs at least two applicable requests | Binding to definition and audience revisions and to named query families; side-by-side rebuild and promotion; deliberately failing controls inside the witness run (the tests have them, the runner doesn't) |
| 3. Q1 to Q5 and Q5b could describe fields, paths, pairings and key counts before the audience check; Q9 holds weren't scoped | Audience is checked when names resolve (Q1) and again at Q1b, before Q2 to Q5 say anything, and before any key is counted; holds are limited to the kinds the question reads, and each answer says how far its held slice is scoped (`holds_scope`) | Narrowing holds to filters, key sets and validity windows; until then the slice is labelled possibly wider |
| 4. `anyattr` read attributes outside the audience check; proposed provenance in key sets; what `lacks` and `not` are relative to | `anyattr` resolves the attributes its metadata selects and checks each one; `approval(a) = proposed` marks a key set as exploration, which a governed answer refuses; `origin()` reads approved rows only; every key set states its universe | A star witness that covers boundary dates, gaps, conflicts and transitions on the requested anchor |
| 5. Receipts should name both versions | Every receipt carries the data cutoff and revision, the definition revision, the holds cutoff and the audience | Historical semantic replay (definitions as of the cutoff, follow-up 6) |

**Follow-up 12, started.** `Joints` is one ordered-joint runner for the output side: `plan()` and `key_filter()` both use it, so their receipts share one writer, one format and one version block. The kernel's `admit()` is the next user. It isn't migrated yet because Codex is reviewing the kernel itself (927), and changing it under review would muddy that review.

**Sandbox.** Codex found no approval for the cloud-container run and asks that it be recorded as an execution outside the approved route, with its environment, inputs and artifacts. That record is in [`decision-trail/semantic-layer-execution-record.md`](../decision-trail/semantic-layer-execution-record.md). The next evidence should be an owner-run check on the approved route.

Tests now: 14 tests, 82 checks (the new test covers each finding above with a known-bad case); the kernel's 77 checks still pass. Still run only by the steward, in the cloud container.


## 20. Every architecture, generated from one tall table

> "I think our idealized semantic layer combines every architecture dynamically and connects them cleanly with keys, context, and relationships. We're past needing cubes. So let's do it that way and have it try include multiple architectures with a little of everything in our example."
>
> "That probably has a strong venn diagram overlap with the intake and ETL stages, doesn't it? Every one of those techniques should have a place everywhere it fits." (our human, 2026-12-02)

### 20.1 The definition

**The DERPYBase semantic layer is polyglot** (our human's definition; the spec clause, 18.13, is proposed). One governed tall table is the only source of truth. Every other architecture is a table generated from it: wide, star, snowflake, one big table, time series, graph, documents, inverted index and rollups. Each one carries a coverage contract and stays proposed until a witness shows it answers like the tall table for this very build. Three things connect them, and all three are rows in the store:

- **Keys.** Entity keys (`member:P112`, `provider:9000104185`) and the attributes that hold them (`member_key`, `provider_key`, `practice_key`, `prior_version`).
- **Context.** Dictionary meaning, sensitivity, notes, the two clocks and holds. Every architecture reads the same rows, so a field means the same thing and is hidden from the same audiences everywhere.
- **Relationships.** Approved `edge:` rows with a cardinality. A star uses one hop, a snowflake several, the graph walks them both ways, and the planner refuses a question with two routes or a fan-out.

The planner picks an architecture for each question, and one question can use two (section 20.4). **There are no cubes.** A rollup is one more aggregate surface with a contract and a witness, and it steps aside whenever it can't answer exactly.

### 20.2 Where each technique fits, stage by stage

Our human was right about the overlap: each technique has a job at the intake stage, in staging and the gate, in the store's generated tables and in the semantic layer. The table marks what exists today. **Built** means in this draft's code (`kernel/semantic_layer.py`, run by `semantic_demo.py` and the tests). **Studio build** means in `semantic-layer/ux/build_store.py`, which emits these holds (a separate prototype computation, not the kernel's gate). **Source shape** marks how data arrives, not code. **Spec** means the job is described in the spec's joints but not yet coded. **Proposed** is new here.

| Technique | Intake (rows arrive) | Staging and the gate (joints 1 to 9) | Generated from the store | Semantic layer (output gate) |
|---|---|---|---|---|
| **Tall (EAV)** | Every source is unpivoted to entity, attribute, value (joint 1, spec) | Every staging view is tall (spec) | **The store itself** (built) | S0 and S1 answer anything; key sets read it (built) |
| **Wide** | Most sources arrive wide, as CSV headers (source shape) | Pivot views where a rule needs two columns side by side, such as header against line totals (Studio build: HOLD-HDR-LINE) | `sv_wide_*`, `sm_wide_*` (built) | S2 and S3 for column-shaped questions (built) |
| **Star** | Dimension files arrive separately: eligibility, providers (source shape) | Keying assigns entity keys (joint 5); validity spans are the type 2 history (spec) | `star_fact_*`, `star_dim_*`, surrogate keys chosen on the anchor date (built) | Star surface; its dimensions conform for stitched ratios (built) |
| **Snowflake** | Reference data arrives normalized: provider, then practice (source shape) | Crosswalks resolve source IDs to our keys (joint 5, spec); the demo loader does the Heronwood lookup before admission | `sf_*`, one table per kind (built) | Multi-hop paths at Q4 (built) |
| **One big table** | Some sources arrive denormalized (a claim header carries `billing_name` beside `billing_npi`; source shape) | Staging splits them back into keys and checks the copies agree (proposed) | `obt`: the fact with chosen columns of every related kind (built) | Dashboard questions on those columns (built) |
| **Time series** | Eligibility arrives as spans (source shape) | A reversed span is held (Studio build: HOLD-REVERSED-SPAN) | `ts_member`, one row per member and month (built) | Member months, and the denominator of PMPM (built) |
| **Graph** | Keys name other entities: `billing_npi`, `prior_adj_seq` (source shape) | Orphans and repeated reversals are graph checks (Studio build: HOLD-ORPHAN, HOLD-DUP-REVERSAL) | `g_edges`, every key attribute as an edge (built) | `via()` paths in key sets (built); the model graph (section 8) |
| **Documents** | Nested sources (FHIR bundles, EDI loops) are flattened at joint 1 (spec) | Nothing: a document never passes the gate whole | `sd_hwclm`, one JSON document per claim with its versions chain, member, provider and practice (built) | Drill-down: `document()` (built) |
| **Inverted index** | The exact-duplicate check is a value-to-row lookup (Studio build: R-DUP-EXACT) | Code-domain lookups (joint 4) are value-to-meaning indexes (spec) | `si_values`, value to entity (built) | Equality atoms in key sets (built) |
| **Rollups (not cubes)** | Load manifests carry control totals (source shape) | Control totals checked at the gate (proposed; the Studio build lists R-EXPECTED-LOADS as not built) | `sr_*` (built) | S4, only for one additive measure at its grain (built) |
| **Boolean key sets** | Nothing yet (an explore-only key set over intake is proposed) | `held(a)` reads the gate's holds (built); joint 8's checks are key predicates (spec) | A temporary table per question, never kept (built) | Q5b, semi-joined into any surface (built) |
| **Keys and relationships** | Source IDs name entities (source shape) | Keying at joint 5 (spec); orphans held (Studio build: HOLD-ORPHAN) | `edge:` join rows, and `g_edges` (built) | Q4: exactly one path, no fan-out (built) |
| **Context** | Context drafted at stage 2 (spec) | The dictionary decides what may enter (built) | Generated field and value pages (built) | Pages, caveats in every answer, audience before description (built) |
| **Tuned tall** | Nothing | Indexes on (entity, attr) and (attr, entity) (built) | `sx_tall_*`, one table per kind (built) | S1 (built) |
| **Hierarchies** | Nothing | Nothing | Nothing: checked on the data when drawn | Trees need a `hierarchy_parent` chain (built) |
| **Profiles and previews** | A profile of what arrived (proposed) | Nothing | `profile()` from the store (built) | Labelled synthetic previews, never answers (built) |
| **External and emitted models** | A source left where it lives (`lives_in`, spec) | Nothing | Emitters with loss contracts (section 6; Power BI and Tableau in PR 2) | S5 (spec) |
| **Intake exploration** | Intake itself | Nothing | Nothing | X: exploration requests only (built) |
| **Two clocks** | `learned_at` on every row (built) | Every joint reads as of a cutoff | Each surface records the revision it was built at | Q3 binds time; a stale surface steps aside (built) |

### 20.3 What the example now holds

`semantic_demo.py` loads the stage-A Heronwood claims, eligibility and the provider reference file through the kernel's gate: the provider file's 24 providers in 20 practices (15 of them bill a claim, in 12 practices), and 8 versions that name the version they adjust. It then generates 11 surfaces from the one store. All of them pass their witness, and the planner sends each question to the cheapest architecture whose contract covers it:

| Question | Served by |
|---|---|
| Paid amount by service month and claim form | the rollup |
| Claims by plan and ZIP3 | the star |
| Paid amount by practice and claim form (claim, then provider, then practice) | the one big table |
| Claims by plan and specialty (members and providers in one question) | the one big table |
| Paid amount by provider kind | the snowflake |
| Member months by coverage month | the time series |
| Paid PMPM by month and plan | stitched: paid amount on the one big table, member months on the time series |
| Paid amount by ZIP3 and provider kind (no generated table holds both) | tall by kind (S1) |
| Members with a claim by birth year, restricted audience | the tall table (S0): every generated table was built for the internal audience |

Key sets use the graph and the index when those may serve:

| Key set | Keys | Read from |
|---|---|---|
| members: `via(~member_key/provider_key/specialty) = Cardiology` (members with a claim billed by a cardiologist) | 2 of 51 | graph, then the tall table |
| members: `via(~member_key/provider_key/practice_key/practice_name) = "Sandpiper Family Practice"` | 17 of 51 | graph, then the tall table |
| claim versions: `via(~prior_version)` (versions a later version adjusts) | 6 of 281 | graph, then the tall table |
| practices: `via(~practice_key/~provider_key/member_key/zip3) = 022` | 8 of 20 | graph, then the tall table |
| members: `zip3 = 022 and sex = F` | 1 of 51 | inverted index, then the tall table |

In a `via()` path, `a` follows this kind's key attribute forwards, and `~a` comes back along another kind's key attribute. Every attribute on the path must be readable by the audience, so `via(~member_key/provider_key/npi) = …` is refused, because no field describes `npi`. `document("HW-0500981")` returns the claim's three versions (original, then two adjustments, in chain order), each with its member, provider and practice as of its service date. It leaves out the 12 values the internal audience can't read: birth date, NPI and TIN have no readable field.

### 20.4 Stitched ratios

PMPM is a ratio of two measures on different kinds: paid amount (claims, dated by service month) over member months (members, by coverage month). It's a field like any other, with `aggregation: ratio` and `ratio_of: paid_amount|member_months`. The planner hands it to `stitch()`:

(These step names are the stitcher's joints, not surface tiers.)

1. **S1 conform.** Each requested dimension must reach both parts. `month` is a role-playing group, so it becomes `service_month` for paid amount (its period anchor) and `coverage_month` for member months. `plan_code` belongs to members and is one hop from claims. `specialty` reaches claims but not members, so a PMPM by specialty is refused with that reason.
2. **S2 parts.** Each part goes through the whole output gate on its own and lands on its own cheapest surface.
3. **S3 stitch.** The parts are joined on the conformed values. Where members exist but no claim has arrived yet (July to September 2025), the ratio is blank, not zero, because those claims may still be on their way.

A test checks that each PMPM equals its two parts asked separately.

### 20.5 Checked against the tall table, with known-bad cases

Each architecture has a known-bad case its witness must catch (tests 15 to 18):

- a wrong cell in the one big table;
- a provider pointed at another practice in the snowflake;
- a missing member-month;
- a graph edge pointed at the wrong provider;
- a stale index entry;
- an edited claim document;
- a second join route to practice: two routes are refused, whatever their lengths;
- a dated provider row: it retires the snowflake, whose contract assumes providers have no validity spans.

A second fresh-context review found seven bugs, now fixed, each with a known-bad case in test 19: an entity kind pasted into SQL unchecked; a drill-down that showed a claim's links to an audience that can't read them; an index serving a kind it never indexed; a key set dropped by the stitcher; a named role-played field (paid month) quietly read on another date; a one big table whose contract claimed path keys it hadn't materialised; and a held-only batch that left the data revision unchanged, so a rollup kept serving stale labels. The revision now counts holds opened and released as well as store rows.

A failed or stale graph, index or document store steps aside, and the answer comes from the tall table. Tests: 19 tests, 136 checks, all passing when the steward runs them; the kernel's own 80 checks still pass. The demo build takes a few seconds in the cloud container. That's a reference-scale observation, not a measurement.

### 20.6 What it doesn't do yet, and the two kernel additions

- **Generated tables for one audience.** Every generated table here was built for the internal audience. A restricted question falls back to the tall table, which is correct and slower. A builder could make one copy per audience.
- **Rebuilding.** The graph, index and documents are rebuilt in full; incremental refresh is follow-up work.
- **The one big table's columns** are chosen by hand (`OBT_COLUMNS`). A usage-driven choice could read `sem_usage`.

Our human also asked, "Do we need any major additions for the kernel?" No. The tall table, the two clocks, the gate, holds, receipts and relationships as rows already carry every architecture above. Two small additions would help:

1. **Keys as core rows.** "This attribute holds another entity's key, with this cardinality" lives in `local.sem.joins` today. In the core dictionary, the gate could hold an orphan key at intake, and every generated table would read its joins from the same rows.
2. **One step runner for both gates.** `Joints` already runs the query planner, the key filter and now drill-down. Our human decided on 2026-11-30 that the planner belongs in the core (spec candidate, Part C), so the same runner would drive `admit()` (follow-up 12).
