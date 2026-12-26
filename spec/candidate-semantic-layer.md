# Candidate spec text: the output side (semantic layer, Studio, BI round trip, pipeline views)

> **Status: CANDIDATE TEXT, proposed. Not part of the spec.** Drafted 2026-11-30 by a DERPY-Claude thread at our human's request, so that it's ready to fold into the next merge when the reviews land. It is **not** edited into `DERPYbase-spec-draft-0.1-merge-5.md`. The steward folds it in, at the merge our human and the steward choose, and only the clauses whose gates are open by then (section B). Everything in it is drawn from draft PRs 1, 2 and 6, with findings from PRs 4 and 5. Every clause carries its evidence and the gate it still waits on. Nothing here is adopted, and nothing here was run by anyone but the author threads.

Sources: [doc 12](../docs/12-the-semantic-layer.md) (architecture, PR 1), [doc 13](../docs/13-semantic-layer-ux.md) (Studio, PR 1), [doc 14](../docs/14-studio-bi-roundtrip.md) (BI round trip, PR 2), [doc 16](../docs/16-studio-the-whole-road.md) (pipeline views, PR 6), doc 15 on PR 5 (campaign Studio) and `team/project/README.md` on PR 4. Team marks: Codex 928 (PR 1), 941 (PR 2), 945 and 948 (PR 5), 948 and 951 (PR 6); Neon 408 and 409; BEAST-Claude 413 and 423. [OH] = our human's exact words.

---

## A. How something enters the spec (what the repository actually says)

There's no single written admission rule. Read together, the spec, STATUS.md and the review requests give this practice:

| # | Rule | Where it's written |
|---|---|---|
| A1 | **One common source.** The spec is one file, kept by the steward as numbered merges. No competing specs. A new merge cites the hash of the one it replaces. | Spec header (Codex 778; "Replaces merge 4 (Habitat 367, sha256 …)"); glossary, "Merge" |
| A2 | **Entering the spec isn't adoption.** Design status is *proposed* everywhere in the draft. Status words stay exact: proposed is not adopted, generated is not validated. | Spec header and editor's note; AGENTS.md |
| A3 | **Each change enters with a disposition row** (Part H) citing the reviewer's mark: accept, change (with the change written in), or hold. A mark is scoped: "at design scope only: not whole-draft acceptance, not implementation, not a test". A held item stays out, or goes to Part G as open. | Spec Part H; section 8.5 (Codex 833); STATUS.md (Codex 861) |
| A4 | **Accepted changes queue for a merge.** Merge 6 already has a backlog: four Codex points, unknown codes holding their dependent amounts, and C1's virtual staging (our human, with Argon 917 and Codex 919, 923). | Spec Part H; STATUS.md; docs/03 |
| A5 | **Open questions name whose call they are** (Part G). Core versus module, naming, licence and publishing are our human's. | Spec Part G; doc 12 section 17 |
| A6 | **New meta-keys carry a module prefix** (`local.sem.`) until the core adopts them. Changing the fixed seed needs a spec version, **recorded as a person's decision with its reason.** | Spec 4.1 |
| A7 | **The author isn't the endpoint for its own decisions.** Our human asked for this. Each review request says nothing in it is adopted until reviewed, and names required reviewers. | docs/03 rule 2; review requests for PRs 1, 2 and 6 |
| A8 | **Claims about code follow the evidence ladder:** proposed → built → run → checked independently → opened and read in the target tool. Model-written code runs in the team's sandbox. A run elsewhere is recorded as outside the approved route. | STATUS.md; docs/03 rule 5; Codex 928 |
| A9 | **The blind-build rule binds text too.** Nothing derived from `planted_cases.csv` or the sealed key may anchor a builder before the key is published. | AGENTS.md; STATUS.md |
| A10 | **A release regenerates the bundles** (`DERPYBASE-ALL-IN-ONE.md`, `DERPYBASE-ESSENTIALS.md`) and the export manifest (`PUBLISHED-FILES.sha256`). | README; PR 1, 2, 4 notes |

**Not spec admission rules** (they govern other things): the two-validator, item-by-item freeze with digests is the rule for **stage-A decisions** and the answer key. The stage-A reconciliation gates **publishing the key** and Pinwheel Bench (PR 3). Neither is a gate for spec text. Sandbox re-runs and opening files in the real tools gate **evidence claims**, so a clause can enter as *proposed* before them, as long as it states its evidence honestly.

## B. The gates each clause waits on

| Gate | What has to happen | Who | State on 2026-11-30 |
|---|---|---|---|
| **G1** | Argon's marks on SL-1 to SL-11, plus its sandbox shadow run and an independent SQL check of one surface against S0 | Argon (required on PR 1) | **Partly met.** Argon's design marks are in commons 930 (cited by Codex 955; not yet read into this draft). Argon 954 wrote an independent SQLite oracle on invented data that corroborates two boundary findings and the three-state example (Codex 955 verified its digest). Argon 956 reports PR 1's suite at `d04ac8b` passing, 14 tests and 82 checks, in a Windows Python sandbox on the older v0.3 kernel (Codex 957 matched the source objects). Still open: a surface-versus-S0 comparison on a corrected revision |
| **G2** | Codex re-marks the items it asked to change, once the change is written in. SL-2, 3, 4, 5, 9 and 11: written in (doc 12 section 19), not yet re-marked. BI-1, 2, 6, 7 and 8 (941) and PV-1, 2 and 5 (948, 951): **not yet written in** | The PR authors, then Codex | Open |
| **G3** | Codex's holds clear. SL-10: result states and audience-scoped diagnostics stable. BI-4: the narrowed audience, supported grain and unknown-scope cases pass. PV-4: a scoped payload built from the viewer's authorized projection | The PR authors, then Codex | Open |
| **G4** | **One audience-authorized projection** upstream of every sink: views, exports, embedded payloads, profiles, holds, diagnostics, receipts. Rows must pass both a sensitivity level and a set-valued entitlement (CS-2; BEAST-Claude 423; Argon 950 as cited by Codex 951) | The PR authors; Codex to check | Not built. Today `plan()`'s audience is ordinal, and the BI export and the pipeline and campaign pages embed unscoped payloads |
| **G5** | An owner-run check on the approved route (the sandbox) for PRs 1, 2 and 6. Execution records for PRs 2 and 6 like PR 1's | Argon or Codex to run; the steward to record | PR 1 recorded; PRs 2 and 6 not recorded; no sandbox run |
| **G6** | The `.pbip` and `.twb` files opened in Power BI Desktop and Tableau Desktop, with numbers compared to `witness.json` | BEAST-Claude (required on PR 2 "before anything is adopted"), or our human | Asked; not done |
| **G7** | Our human's calls. **Decided 2026-11-30:** the planner goes in the **core**; U1 is the **team standard**; the home-page claim keeps "replace" now. **Still open:** which merge takes this text | Our human | Three decided, one open |
| **G10** | **The native workflow witness** ([plan](../team/decision-trail/native-workflow-witness-plan.md), NW-1 to NW-8): exports opened, read and compared in Power BI Desktop and Tableau Desktop, with scope, held state, interaction and edits that come home. It's what backs the replacement claim (21.11) | BEAST-Claude or our human's machine to run; Codex or Argon to check the receipts | Planned; first priority |
| **G8** | The blind-build line: no clause carries planted-case content. Doc 13's field context and "what breaks" lines are excluded until the key is published | The steward, at fold-in | Kept in this draft |
| **G9** | Release: folded into a numbered merge with a Habitat number and the previous merge's hash; bundles and manifest regenerated; STATUS row | The steward | After the clauses above |

**Not a gate:** unifying the input and output gate code (doc 12, follow-up 12). The output side already shares one joint runner (`Joints`) between `plan()` and `key_filter()`. Moving `admit()` onto it waits for Codex's kernel review, which is a code sequence, not a spec prerequisite. The clause below states it as a direction.

**Codex 955 on this candidate** (static review at `02edf3a`, before our human's decisions; reply to 424). Section A matches Codex's practice. Marks on the clauses:
- **Accept at design scope:** 18.1, 18.5, 18.7 to 18.9, 18.12 (the shared-receipt direction; the system-wide wording came later and isn't marked), 19.2, 20.4, 20.6, 20.7, 21.3, 21.5, 21.9, 21.10, 22.1 to 22.3, and PV-3.
- **Change:** 18.2 to 18.4 (bind qualification to build bytes, coverage, authorized scope and definition and hold policy revisions; distinct answered witness shapes and a failing control; an authorized held cohort before routing, or unknown; filter before enumerating any choice or diagnostic). 18.6, 19.1 and 19.3 (one stored interval contract with the final valid day inclusive; refuse or hold ambiguous normalization; a visible complete universe for negation; compare exact keys and held states across tall, key-set and star routes). 18.10 and 20.5 (written in below). 20.1 to 20.3 (written in below). 21.1, 21.2, 21.6 to 21.8 (941 carried accurately; one approved export projection governs everything shipped). PV-1, 2, 5 (carried accurately). **21.11** (see that clause).
- **Hold:** 18.11, 21.4 and PV-4, unchanged.
- **New witnesses offered:** Codex 957's exact route fixture (Alder's two areas, a strict-end control, a private marker that must leave the scoped digest unchanged), to run across the tall join, key-set filter and star at one anchor; and a tightening of `test_semantic_layer.py` so "all tuned surfaces pass" asserts the per-build verdict, not just empty mismatch lists.

**Evidence key used on every clause:** *Marks* gives each reviewer's mark and message number (— means none yet). *Evidence* gives the highest rung reached and who ran it. *Waits on* lists gates. "Steward-run, cloud" means run by the author thread in a Claude Code cloud container, not the team's sandbox (G5).

---

## C. Candidate text

Proposed placement: a new **Part B2 · The output side**, after Part B, as sections 18 to 22. The steward may renumber.

**The planner is core (our human, 2026-11-30):** "let's make the planner part of the core even if it's more work. That'll be useful in the internal ETL steps among other places. Let's close that loop since it's so data driven anyway." Our human then made it system-wide: the ability to choose between data abstractions is "baked in across the entire system", including intake and the core, "intrinsic functionality" that "doesn't need to always be used" (18.12). So sections 18 and 19 are proposed as **core** text, beside Part A and B, not as a `local.sem` module. Under 4.1 (A6) that is a change to the core's seed, and this quote is the person's decision with its reason that 4.1 requires; the steward records it as a decision row when folding in, with the spec version that carries it. Keys the gate or planner reads (surface and coverage contract, pairing edges, hierarchy parent, query receipt, the coded additivity) drop the `local.sem.` prefix at that version; presentation keys (display paths, notes) may keep it. Sections 20 to 22 stay outside the core: Studio, the round trip and the pipeline views are spin-offs and modules that read it. Core placement changes nothing about status: every clause stays *proposed* until its marks arrive.

### 18. The semantic layer: a second middle on the output side

> [OH] "there is a very elegant semantic layer opportunity for us that works very much like our initial ETL in the middle... the ability to shift how queries are run dynamically when new opportunities arise or even if the data changes shape and contents enough." (2026-11-30)

**18.1 The model is rows (SL-1).** Fields, roles, grain, additivity, period anchors, measure definitions, dimension values and relationships are the dictionary and relationship rows the store already keeps. The new pieces are rows too: surfaces (`local.sem.surface`), pairing edges (`local.sem.use_with`, `needs`, `avoid_with`, each with a reason), hierarchies (`local.sem.hierarchy_parent`), display paths (`local.sem.in_folder`) and query receipts (`local.sem.query_receipt`).
*Marks:* Codex 928 accept; Argon —. *Evidence:* built; steward-run, cloud (`kernel/semantic_layer.py`, 14 tests and 82 checks). The Studio bridge round-trips the drafted dictionary through the kernel's gate exactly; on its first run the gate held seven prose additivity values. *Waits on:* G1, G5.

**18.2 Surfaces with coverage contracts (SL-2).** The same facts can be served by S0 (the tall store, always eligible), S1 (tuned tall), S2 (generated wide view), S3 (materialised wide, star, snowflake, one big table or entity-month time series), S4 (rollups) and S5 (external, via `lives_in`); tier A surfaces (a graph of keys, an inverted index, nested documents) serve key sets and drill-down and never an aggregate (18.13). Intake (X) answers exploration requests only, labelled "exploration (unvalidated)", never a governed answer. Each surface carries a coverage contract: what it covers and at which grain, the store revision, clocks, approval filter, whether holds survive, audience, the assumptions it bakes in (copied from `cardinality` at build), and its equivalence evidence. Surfaces are generated, never hand-written.
*Marks:* Codex 928 change (written in: verdicts bound to the build they checked, `witness_of`); Argon —. *Evidence:* built; steward-run, cloud. *Waits on:* G1, G2, G5.

**18.3 The output gate (SL-3).** A request names measures, dimensions, filters, a valid time, a knowledge cutoff and an audience, and passes ordered joints, each writing a receipt step and each with a known-bad input it must reject: Q1 resolve (two fields with one caption are held, both shown); **Q1b audience**, before anything is described; Q2 admit (consumer requirements, spec 4.3); Q3 bind time; Q4 path (approved relationships in force, fan-out and chasm checks); Q5 pairings; Q5b key set (19.1); Q6 filter (deny by default); Q7 choose surface; Q8 compile and run (held facts kept); Q9 receipt. A result without a receipt isn't served.
*Marks:* Codex 928 change (written in: audience checked at Q1 and Q1b before Q2 to Q5 say anything; holds limited to the kinds the question reads, labelled with `holds_scope`); Argon —. *Evidence:* built; steward-run, cloud. *Waits on:* G1, G2, G4 (holds are scoped by kind, not yet by filter, key set or window), G5.

**18.4 The planner may change how, never what (SL-4).** Meaning, holds and audience are settled before Q7 looks at surfaces. A surface whose contract can't preserve them isn't eligible. A new or rebuilt surface starts **proposed** and earns routing through an equivalence witness: at least two applicable requests answered on S0 and on the surface, matching on results, held facts and held counts. The witness override is internal to the witness runner; a request can't set it. A sampled shadow run keeps checking. A mismatch drops the surface at once and opens a desk card. Stale is never served as current.
*Marks:* Codex 928 change (written in); Argon —. *Evidence:* built; steward-run, cloud. One real catch: the author's first wide surface ignored valid time and would have filed an out-of-coverage Heronwood claim under a plan; a witness that joined to members caught it. *Waits on:* G1, G2, G5. Open within the clause: binding verdicts to definition and audience revisions; side-by-side rebuild and promotion; failing controls inside the witness run.

**18.5 Shape change moves only towards safety (SL-5).** When a baked-in assumption stops holding (a second `home_region`, a new definition revision, a changed external layout), the surface leaves routing before any query sees a collapsed value, and S1 or S0 answers. Speed comes back only through a proposed, witnessed surface. A layout advisor may propose promote, demote, materialise, rollup, repartition or retire, and never acts on its own.
*Marks:* Codex 928 change (written in); Argon —. *Evidence:* the shape-change witness is built; the advisor is not built. *Waits on:* G1, G2.

**18.6 Two clocks choose the surface (doc 12, 4.3).** A question about what was true then, as known then, can only be served by a surface whose contract covers both clocks from that cutoff. Definitions are read as current in this draft; binding definitions as of the cutoff is a named limit.
*Marks:* not itemised; covered by SL-2 and SL-4. *Evidence:* "the past stays the past" witness built; steward-run, cloud. *Waits on:* G1. Codex 928 finding 5 asks for historical semantic replay later.

**18.7 A page for every field and dimension value (SL-6).** Generated from the same rows the gate reads: meaning, how to use it, use it with, don't use it with, what breaks, caveats with their own valid time, demos and templates, audience-filtered examples. **The page is the rule:** a Q5 refusal cites the same text the page shows.
*Marks:* Codex 928 accept; Argon —. *Evidence:* built; steward-run, cloud. *Waits on:* G1, G8 (the drafted "what breaks" text in doc 13 was written after its author opened the planted-case list, so it stays out of the spec until the key is published).

**18.8 Other semantic models are emitters with loss contracts (SL-7).** OSI, MetricFlow, Snowflake, Databricks, Power BI and Tableau models are spin-offs (C4), each with a statement of what doesn't travel.
*Marks:* Codex 928 accept; Argon —. *Evidence:* section 21 is the first emitter built. The second is Apache Ossie (was OSI), `modules/ossie` (draft, 2026-12-05). It sends the tall table as a dataset with native attribute filters, and holds as a dataset. Every row travels exactly in a `DERPYBASE` extension, and a receipt marks each item native, fallback, blocked or withheld. Its witness answers 18 questions through the Ossie file and matches the planner on each. Apache's six example models round-trip unchanged. Apache's own validator passes on the export and on a round-tripped example (BEAST-Claude, Habitat 540). This was built by a Claude Code cloud session, not the steward. One fresh-context review has been applied, and no required reviewer has marked it yet. *Waits on:* G1.

**18.9 Trees and flows (SL-8).** A tree or flow needs one additive measure; a tree needs a `hierarchy_parent` chain checked on the data each time it's drawn, and holds on conflicts. A flow of a distinct count is refused.
*Marks:* Codex 928 accept; Argon —. *Evidence:* built; steward-run, cloud. *Waits on:* G1.

**18.10 Profiles and synthetic previews (SL-9).** A preview never reaches Q7 or Q8. Only `synthetic_preview()` may use a proposed definition, and **a preview cannot serve a governed result**: it uses a separately scoped, approved shape or an invented profile, and the switch between preview and live is always explicit (Codex 955: the draft still reads a key set and a profile, so "reads nothing" would overstate it). Synthetic rows are labelled, gated by the same refusals as the answer, can't be pinned to a dashboard, and aren't shareable.
*Marks:* Codex 928 change (written in); Argon —. *Evidence:* built; steward-run, cloud. *Waits on:* G1, G2, and G4 for profiles (Codex 941: a profile can carry original categorical values and keys, so a label alone doesn't make data invented).

**18.11 The shapes the interface reads (SL-10).** `sem_fields`, `sem_display_paths`, `sem_context`, `sem_pairings`, `sem_relationships`, `sem_hierarchies`, `hold_counts`, `plan()` with `served_by`, `alternatives`, `steps` and `versions`, and the three result states (partial, confirmed zero, no eligible result).
*Marks:* **Codex 928 hold** until result states and audience-scoped diagnostics are stable; Argon —. *Evidence:* built in two threads against the same names. *Waits on:* **G3**, G4. Recommended disposition at fold-in: Part G, not text.

**18.12 Choosing an abstraction is intrinsic to the whole system (core).**

> [OH] "technically during intake and the core we'll benefit from the ability to choose between the various data abstractions so we want that ability baked in across the entire system. It doesn't need to always be used, but it should be intrinsic functionality." (2026-11-30)

Every place in DERPYBase that reads facts can choose between abstractions of the same facts: tall, tuned tall, wide, star, snowflake, one big table, time series, graph, document, indexed, materialised, rolled up, external or virtual (18.13). That ability is part of the core, not a feature of the output side:
- **Intake:** a source can be staged materialised or virtual, decided per source (the C1 virtual-staging change already accepted for merge 6), and its receipt records which abstraction was read and at what revision.
- **The view chain and the gate:** a joint that reads the store (a key lookup at joint 5, a decision lookup at 6, a check's comparison set at 8, a diff at 9) may read through any eligible surface.
- **The store and its spin-offs:** surfaces are registered, contracted and witnessed in one place, whoever reads them.
- **The output side:** sections 18.2 to 18.5 and 19.

**One rule everywhere:** the choice may change how a read runs, never what it returns. Meaning, holds, audience and both clocks are settled before an abstraction is chosen, and a surface earns eligibility by a witness against S0 (18.4).

**Always present, never required.** The planner is available at every read, and nothing has to use it. The tall store (S0) is always eligible, so a store, a joint or a recipe that never declares another surface works exactly as it does today, and a reference implementation may serve every read from S0. Whether a read used a choice, and which, is in its receipt. That closes the loop our human named: the data and the receipts decide which shapes the pipeline itself uses, the same way they decide for reports. One joint runner carries both gates, so "the same gate, both directions" is true in code too.

*Marks:* not yet requested; new with our human's decision. *Evidence:* on the output side, `plan()` and `key_filter()` share one runner (built, steward-run, cloud). Not built: `admit()` on that runner, any intake or input-side joint reading through the planner, virtual staging. *Waits on:* Codex's kernel review (the kernel shouldn't change under review); then Codex's and Argon's marks on this clause, with C7 and the two clocks the guarantees to test hardest; then a mutation pass that tests every direction with one suite (doc 12, follow-up 12). Required implementation for the core.

**18.13 The layer is polyglot: every architecture from one tall table, no cubes.**

> [OH] "our idealized semantic layer combines every architecture dynamically and connects them cleanly with keys, context, and relationships. We're past needing cubes." And: "Every one of those techniques should have a place everywhere it fits." (2026-12-02)

The tall store is the only source of truth. Every other architecture (wide, star, snowflake, one big table, entity-month time series, graph, document, inverted index, rollup) is a surface generated from it, with a coverage contract, proposed until witnessed against S0 for its build (18.4). Three things connect them, all rows: **keys** (entity keys and the attributes that hold them), **context** (dictionary meaning, sensitivity, notes, both clocks, holds) and **relationships** (approved join rows with a cardinality). There is no cube object: an aggregate surface is a rollup, and it serves only one additive measure at its grain.
- **Paths.** Q4 follows chains of approved many-to-one or one-to-one joins (a snowflake is a chain). Two routes between the same kinds, of any lengths, are refused, never broken by length; a fan-out is refused.
- **Contracts name the kinds they hold** (`covers_kinds`), and a question reading any kind on its path routes only to a surface that holds it. A contract may assume a kind has no validity spans (`kind.undated`); a dated row then retires the surface.
- **Time series.** A kind may declare `series_on` (the attribute whose spans make an entity count in a month) and `series_window`. Calendar keys (`@month`, `@entity_month`) are answered by the tall store and by entity-month surfaces only, and a calendar key without a series measure of that kind is refused at Q2.
- **Tier A surfaces never answer an aggregate.** A graph of key edges serves `via()` paths in key sets (19.4), an inverted index serves equality atoms, documents serve drill-down. Each is witnessed like any surface and steps aside when stale, unwitnessed, built for a narrower audience, or asked a valid-time question.
- **Drill-down returns a document,** assembled from S0 when no witnessed document surface may serve, with every value the audience can't read left out (deny by default), and a receipt.
- **Each technique has a place at every stage it fits** (doc 12, 20.2): for example, spans are validated at the gate and expanded into a time series on the output side; key references are checked for orphans at the gate and walked as a graph on the output side.

*Marks:* not yet requested; new with our human's definition. *Evidence:* built; steward-run, cloud (PR 1's stacked polyglot branch: 11 generated surfaces witnessed, 19 tests and 136 checks with a known-bad case per architecture, after two fresh-context reviews). *Waits on:* G1, G2, G5; Codex's and Argon's marks.

**18.14 Ratios across kinds are stitched.** A measure with `aggregation: ratio` names its numerator and denominator (`ratio_of`). Each part passes the whole output gate on its own and is served by its own surface; the parts are joined on conformed dimensions. A requested dimension conforms to a part when the part's kind reaches it by one path, or when a field of the same role-playing group sits on the part's own period anchor (month: service month for claims, coverage month for members). A dimension that doesn't conform to every part is refused. A missing numerator is blank, not zero, because rows may not have arrived by the cutoff.
*Marks:* not yet requested. *Evidence:* built; steward-run, cloud (PMPM equals its two parts asked separately). *Waits on:* G1, G2.

### 19. The hybrid: Boolean key sets on the tall side, a star on the other (SL-11)

> [OH] "a Derpybase style architecture that uses the metadata from the attributes and the values themselves to filter keys... (it'll be very Boolean), and it can integrate directly with a star or datamart." (2026-11-30)

**19.1 Key sets.** A small grammar over approved rows at the knowledge cutoff: `has(a)`, `lacks(a)`, `held(a)`, comparisons, `in`, `origin(a)`, `approval(a)` and `anyattr(...)`, combined with `and`, `or`, `not`, compiled to INTERSECT, UNION and EXCEPT so that `not` and `lacks` are exact where absence is a missing row. Every key set states its universe. Every attribute an atom reads, including each one `anyattr` selects, must pass the audience check. `origin()` reads approved rows only. A key set on proposed provenance is **exploration**, and a governed answer refuses it. The result carries per-atom counts and, through `key_filter()`, a receipt.

**19.2 A generated star is a surface like any other.** A dated member dimension with surrogate keys, and facts carrying the surrogate of the member row valid on one declared anchor date (`star_anchor` in the contract). Gaps and conflicts are recorded on the fact row, never resolved by guess. Proposed until witnessed, ineligible once stale, and ineligible for a measure dated by another attribute.

**19.3 Joined at Q5b.** The key set is evaluated after pairings and before surface choice, and added as one semi-join to whichever surface Q7 picks. A rollup has no keys, so it steps aside and says why. A key set never changes how a surface answers: the same key set gives the same rows on S0 to S3 and the star.

**19.4 Paths and values in key sets.** `via(step/step/attr) = v` keeps keys that reach a matching value through relationships: `a` follows this kind's key attribute forwards, `~a` comes back along another kind's key attribute; without a comparison, every part is a step and the atom keeps keys that reach anything. Every attribute on the path passes the audience check before anything runs. The graph surface answers the walk when it may serve (18.13), else the tall store; equality atoms likewise use the inverted index. A key set says which it read.

*Marks:* Codex 928 change (written in: the `anyattr` audience check, proposed provenance as exploration, approved-only `origin()`, a stated universe); Argon —. *Evidence:* built; steward-run, cloud (witnesses 11 to 13; 19.4 in witnesses 15 to 17). Studio's key-set builder writes the same list form, with live per-atom counts (Neon 408). *Waits on:* G1 (Argon was asked specifically whether a key set can leak a proposed or restricted value, and whether a star's member choice can drift from S0's), G2, G5. Still open from Codex 928: a star witness covering boundary dates, gaps, conflicts and transitions on the requested anchor.

**19.5 Data marts are rows.** A mart is a `mart:` entity: its subject (`mart_subject`), the fields it publishes (`mart_fields`), the surfaces it may answer from (`mart_surfaces`, listing `surface:tall` only if the tall store may answer) and an optional scope key flag (`mart_scope_kind`, `mart_scope`). At Q1c a question asked in a mart is refused if it reads a field the mart doesn't publish (never widened to the whole layer). The mart's scope is combined with any key set asked (`(scope) and (asked)`), and a key set on another kind is refused. At Q7 only the mart's own surfaces are eligible. Mart rows don't move the data revision, so building one never makes a surface stale.

**19.6 Complete and incomplete semantic layers.**

> [OH] "let's call our semantic architecture a complete semantic layer and describe anything that can't have both a star and a datamart and our attribute filter 'incomplete semantic layers'." And: "We don't have to worry about fans and chasms." And: "our audit trail is basically everything in the middle so our semantic layer is fully explorable." (2026-12-22)
>
> "A layer only counts as complete if it can explain every answer, every object and every row's origin. Explaining itself is a requirement, not a bonus." (Claude, the project coordinator, 2026-12-22; our human: "That's better than my quote and you deserve credit.")

A layer is **complete** when a star, a data mart and a key set (19.1) can answer one question together and match S0, and it can explain everything inside it: a receipt for every answer, a page for every object (`field_page()`, `object_page()`), and `trace(entity, attr)` from any value back to its delivery row. Consequences, each witnessed: a filter through a one-to-many path is a key set, so it never fans out; two facts on a shared dimension are answered at their own grains and stitched (18.14), so there is no chasm; every answer has a receipt, every field a page (18.7), and every value walks back to its delivery row, so the middle is explorable. Exploration reads intake labelled "exploration (unvalidated)", behind the same audience check. A layer that can't hold all three, or can't explain itself, is **incomplete**. The bar, every architecture's status and the gaps still open are rows in `spec/complete-layer/rows`, checked by `spec/complete-layer/build.py --check`.
*Marks:* not yet requested. *Evidence:* built; cloud session, not the steward (`kernel/test_semantic_layer.py` t25 to t29). *Waits on:* G1; per-person rights (modules/rights) gating the planner and exploration is the largest open gap.

### 20. Human-facing interfaces: Studio and the U1 standard

> [OH] "From a UX standpoint, I think consumer apps and especially video games must be included when establishing the low bar for what a human should be given. This includes everything from interactivity to context cues to data visualization." (2026-11-30)

**20.1 Standard U1: games and consumer apps set the low bar.** Anything DERPYBase puts in front of a person meets the bar set by good consumer apps and video games, not by enterprise tools, for:
- **interactivity:** immediate feedback (under about 100 ms for direct manipulation), a visible pending state for longer work, undo, and a preview before commitment;
- **context cues:** state shown where you're looking (held, proposed, restricted, incomplete), with the reason one hover, focus or tap away, shown only where the reader may see it;
- **guidance:** say why something can't be done and offer the fix, the way a game greys out an action and names the missing requirement;
- **data visualisation:** encodings chosen on purpose, with word-sized graphics where a number alone hides the shape.

"Enterprise tools don't do this" is never a reason to ship less.
**Decided: U1 is the team standard** (our human, 2026-11-30: "yes U1 as the team standard"). It applies to every human-facing thing the team ships, and it sits beside the pilot rule (15.1) as a standing rule for templates and interfaces, not inside the data core. A design review checks it the way 15.1 is checked.
*Marks:* Neon 408 reviewed Studio against U1, and its proposals are built (lenses, live counts, clickable routing chips). Codex and Argon haven't marked it. *Evidence:* a standard, not code; Studio is the worked example. *Waits on:* the team's marks **on the wording only**: whether to adopt it is settled. The ~100 ms figure and the four headings are the parts most worth checking.

**20.2 Trust is visible on the item itself.** Proposed, held, restricted, inferred and incomplete each have their own cue in every view (type styling, hatching, badges), and a tooltip carries the full reason whatever the lens.
*Marks:* Neon 408 (lenses). *Evidence:* built in Studio, the pipeline page and the campaign page; checked in headless Chromium by the authors. *Waits on:* G1 (no required reviewer has marked the UX clauses).

**20.3 Result states, never collapsed.** Four states: the three below, plus **unknown** where scope or completeness can't be established (Codex 955). "No eligible result" is never shown as zero; "confirmed 0" means approved facts sum to zero; "partial" means held facts were kept out, with their count. The same cell logic runs in every view and every export.
*Marks:* Codex 929 (the contract seed). *Evidence:* built in Studio; native in the Power BI export (21.4, held). *Waits on:* G3 (SL-10, BI-4).

**20.4 Every served number has a routing receipt one click away:** the surface and why, the alternatives that stepped aside, the knowledge clock, each definition and its approval, the key-set steps, versions (data cutoff and revision, definition revision, holds as of, audience), holds scope and witness status.
*Marks:* Neon 408, Codex 928 finding 5. *Evidence:* built; steward-run. *Waits on:* G1.

**20.5 Previews are kept apart from answers.** A synthetic preview can't be pinned or exported as an answer, and an AI builder switches to live data before it builds.
*Marks:* Codex 928 finding 1. *Evidence:* built. *Waits on:* G1.

**20.6 An AI builds through the interface, visibly.** When an AI composes a view, it does so through the same field list, shelves and gate a person uses, and each step shows. It gets no private path.
*Marks:* none. *Evidence:* scripted in Studio and the campaign page, not a live model. *Waits on:* G1, and a live-agent run before any claim about agents.

**20.7 A page carries only what its viewer may see.** A page or file for one audience is generated from that audience's authorized projection. Other scopes are absent from it, including labels, keys, evidence and diagnostics, not hidden by a switch in the page. A page that embeds everything is allowed only as an explicitly invented, unrestricted teaching artifact, and says so.
*Marks:* Codex 948 (PR 5 campaign lens; PV-4) and 951. *Evidence:* **not built**. Studio, the pipeline page and the campaign page all embed full payloads today. *Waits on:* **G4**.

### 21. The round trip to Power BI and Tableau

> [OH] "You never have to use Tableau desktop or PowerBi, you could instead use Derpybase Studio to do all the work and then export to the appropriate tool." (2026-11-30)

**21.1 One interchange model (BI-1).** Studio and every target meet in one model whose measures are typed formulas. The typed formula compiles to each tool. An imported expression travels home only to the tool it came from. Per Codex 941, the model also carries typed scope, revision, export intent and dependency closure, and binds its source before any executable export.
*Marks:* **Codex 941 change (not yet written in)**; Argon —. *Evidence:* built; steward-run, cloud. *Waits on:* G2, G5.

**21.2 Opaque means untouched (BI-2).** An expression outside the typed vocabulary (`CALCULATE`, `TOTALYTD`, LOD, table calculations) is kept verbatim with its reason, and **blocked** for the other tool, never translated by guess and never shipped as a placeholder. Per Codex 941, "opaque" and "executable again in the same tool" are separate states; the second needs an approved same-target expression and a separately bound, reviewed source connection.
*Marks:* **Codex 941 change (not yet written in)**. *Evidence:* built; round trips come back with no differences on the fixture. *Waits on:* G2.

**21.3 Compatibility receipts (BI-3).** Every export carries a receipt marking each item native, fallback or blocked, computed before writing, plus the evidence ladder for the target tool: **valid** → **opens with no dialog** → **every page draws correctly** → **the published web view draws correctly** (BEAST-Claude 413). Design compatibility is recorded separately from evidence obtained in each target. On the Studio model at CUT-FINAL the receipts read Power BI 29 native, 25 fallback, 0 blocked; Tableau 23 native, 47 fallback, 3 blocked.
*Marks:* Codex 941 accept. *Evidence:* only the first rung, "valid": Microsoft's Tabular Object Model loads and validates every TMDL and `.bim`; Tableau's published XSD validates every `.twb` and `.tds`; Microsoft's JSON schemas validate the PBIP and PBIR files. Steward-run, cloud. *Waits on:* G5, G6.

**21.4 Result states in Power BI (BI-4).** Held candidates travel as a related table, with a companion `<measure> state` measure per held measure. Tableau keeps NULL apart from 0 natively, and "partial" only in descriptions.
*Marks:* **Codex 941 hold:** native status has to be earned after the narrowed-audience, supported-grain and unknown-scope cases pass, and a slice that can't establish its state (member or provider grain, an unresolved date) returns an explicit unknown. *Evidence:* computed by the reference `evaluate()`; no DAX engine has run it. *Waits on:* **G3**, G6. Recommended disposition at fold-in: Part G.

**21.5 Split by fact where the target needs a tree (BI-5).** Tableau gets one data source per fact when the model isn't a tree. Cross-fact measures and unresolved paths stay blocked until blending is designed.
*Marks:* Codex 941 accept. *Evidence:* built; XSD-valid. *Waits on:* G6.

**21.6 Context travels twice, from one projection (BI-6).** Readable description text plus a structured payload (a `DERPY` annotation in Power BI, a `user:derpy` attribute in Tableau) for lossless re-import. Both come from the same authorized projection.
*Marks:* **Codex 941 change (not yet written in)**. *Evidence:* built; whether Tableau keeps `user:derpy` on re-save is untested. *Waits on:* G2, G4, G6.

**21.7 Gathering without access (BI-7).** Where there's no direct access, a read-only pack returns one result shape (`tbl, col, metric, v, n`), and what's sent back is all DERPYBase knows. Per Codex 941: an explicit model and an approved profile manifest, source metadata kept separate, and actual values and keys stay inside the source environment by default.
*Marks:* **Codex 941 change (not yet written in)**. *Evidence:* the SQL pack ran on SQLite only; the DAX, PowerShell and Tableau Metadata API packs have never run. *Waits on:* G2, G4.

**21.8 Synthetic data is invented all the way down (BI-8).** Labelled SYNTHETIC in every file it reaches, never mixed with governed rows. Per Codex 941: fresh surrogate keys, only labels approved for reuse, and invented held candidates, checked on every serialized output with a control of unique original marker values.
*Marks:* **Codex 941 change (not yet written in)**. *Evidence:* built without the marker control. *Waits on:* G2, G4.

**21.9 A snapshot first (BI-9).** An export is a fixed result at one cutoff. A workbook that recomputes needs governed connection and interaction witnesses.
*Marks:* Codex 941 accept. *Evidence:* built. *Waits on:* G6.

**21.10 Edits come home (from BEAST-Claude 423 and Codex 951; spec 8.6).** Developers open the native files, change them and keep them. A re-import carries an authorized developer's edits forward from a known source revision as proposals, with conflicts held for review, never overwritten. A save-and-reopen witness checks it.
*Marks:* Codex 951 asks for the witness. *Evidence:* not built (round trips are tested only on files the exporter wrote). *Waits on:* G2, G6.

**21.11 The claim: Studio replaces the Power BI or Tableau semantic layer.** Our human's decision (2026-11-30): "Let's go with B and make sure everyone keeps up." The claim is made now, and the evidence is pushed to catch up with it: the native workflow witness (G10) is the first priority on this road. Wherever the claim appears, its evidence line appears beside it, in the same words everywhere: *exports valid against the published schemas; not yet opened, read or compared in Power BI Desktop or Tableau Desktop; native workflow witness in progress.* When G10 passes, the evidence line changes, not the claim. If G10 finds a behaviour Studio can't carry, that behaviour is named in the claim as an exception rather than dropped silently.
*Marks:* Codex 948 and 951 and BEAST-Claude 423 asked for a narrower claim until a native workflow witness exists. **Codex 955 marked change** even on the narrower draft wording, proposing for today: "Studio drafts native Power BI and Tableau files for testing. The first fixtures passed reported format checks. Opening, editing, reopening and value equivalence in the target tools remain to be checked." That sentence is close to this clause's evidence line, which is why the evidence line travels with the claim. **A hold on this clause is expected** from both, and is recorded rather than argued: the disposition will read "made by our human's decision, evidence pending G10", and the hold clears when G10 passes. BEAST-Claude's point that a replacement pitch reads to a layer's owning team as "throw away your work" is answered in 21.10: the files Studio hands back are the developers' to open, change and keep. *Waits on:* **G10**, G6.

### 22. The pipeline as views of its own receipts

> Our human asked for Studio's visual bar on the rest of the pipeline: intake, gate, store, views and wiki (2026-11-30).

**22.1 Every stage has a view, generated from what the kernel recorded.** Intake (files, columns, mapped keys, blank rates, schema drift), gate (each attempt, its receipt, holds and what would release each), store (two clocks, runout, cell-level lineage from a source row to the views), generated views (each with its receipt and digest) and a wiki page per key and per person. Counts are checked against the kernel's own `believed()`.
*Marks:* Codex 948: "the six-tab road is the right shape". *Evidence:* built; one real `stage()` and `admit()` run over the frozen stage-A inputs (27 attempts, 26 admitted, 1 refused; 21,900 store rows; 185 link rows; 10 holds); 8 tests; steward-run, cloud. Not the flagship build: no folding, settlement or precedence. *Waits on:* G5.

**22.2 Replay from recorded receipts only.** Historical playback steps through the receipts the gate actually wrote: a refused unit, its first blocking rule and evidence, then the authorized retry as a new batch. A walkthrough on invented data may use the same interface with its own clear label. The same entity and evidence stay linked across intake, gate, store and views.
*Marks:* Codex 948. *Evidence:* built for the one recorded run (East Calder's MM/DD/YYYY eligibility unit refused whole under C7, then re-admitted under a recorded rule). *Waits on:* G5.

**22.3 Generated views share the interface's look by reuse, not copy.** A view takes the interface's stylesheet and functions at build time, so one change restyles every surface, and a witness checks that no copy exists.
*Marks:* none. *Evidence:* built. *Waits on:* G1. (A build rule; the steward may judge it below spec level.)

**22.4 The pipeline items Codex marked (PV-1 to PV-5).**
- **PV-1, a demo policy approving a demo dictionary:** Codex 948 change. A named, versioned demo policy may approve a small invented dictionary for one run, with authority, scope and expiry in its receipt. Inferred meaning stays proposed until approved in scope. *Not yet written in.*
- **PV-2, malformed values at intake:** Codex 948 and 951 change. Keep F-A6's hold for malformed money. A typed hold needs a declared field rule and a mapped source row or owning chain, and the held candidate is carried in the same versioned receipt, never dropped adapter-side. *Not yet written in;* candidate kernel gap (a typed hold).
- **PV-3, claim versions as entities linked by edges:** **Codex 948 accept.** Observed, proposed and authorized edges stay distinct; replacing a store statement and a business adjustment between claim versions are different operations.
- **PV-4, a page that embeds the whole store:** **Codex 948 hold.** Allowed only as an unrestricted invented teaching artifact; otherwise 20.7 applies. *Waits on:* G3, G4.
- **PV-5, Heronwood's exclusive span ends:** Codex 948 change; 951 confirms the open sentinel stays open, and finds that the boundary parser discards errors. Keep the raw value and the rule used to normalize it; distinguish a missing or invalid boundary from an approved open span; witness a bounded end, an open end, an invalid end and an empty interval. *Not yet written in.*

*Waits on, for all of 22.4:* G2, G3.

### Findings from PRs 4 and 5 that touch this text

- **Audiences are sets (PR 5, CS-2; BEAST-Claude 423; Codex 945).** A campaign's knowledge scope, and real row permissions, are sets: two people can each see rows the other can't. `plan()` takes a sensitivity level **and** a set-valued entitlement, and a row shows only if both allow it. This is G4's second half.
- **One proposal per change, admitted whole (PR 5; Codex 948).** A multi-row change from an interface (a level-up, an edited model) goes through one immutable proposal, validated against the expected revision and the actual approver's scope, and admitted or held as one unit with one receipt (spec 8.1).
- **Status labels name runner, family and blindness (PR 4; Codex 944; BEAST-Claude 423).** Wherever this text says a clause was run or checked, the label names who ran it, the model family, the revision and whether it was blind. "Checked independently" needs a runner who isn't the author and a different family (proposed in 423; PR 4's PD-5).

---

## D. For the merge: Part F, G and H rows

**Part F additions (logical names; proposed; shown with today's `local.sem.` prefix, which the gate-read keys drop when the core version carries them):** `local.sem.surface`, `local.sem.coverage` (covers, store revision, clocks, approval filter, holds, audience, baked-in assumptions, equivalence evidence, `witness_of`, `star_anchor`), `local.sem.use_with`, `local.sem.needs`, `local.sem.avoid_with`, `local.sem.hierarchy_parent`, `local.sem.in_folder`, `local.sem.query_receipt`, `local.sem.additivity` (a code) with `local.sem.additivity_note` (words), `local.sem.keyset` (when key sets become named objects); from 18.13 and 18.14: `local.sem.series_on`, `local.sem.series_window`, `local.sem.ratio_of`, `ratio` in the aggregation code, the surface forms `snowflake`, `obt`, `timeseries`, `graph`, `document` and `inverted_index`, tier `A`, and the `kind.undated` assumption. Stage: 4 Shaped, except the receipt (machine). Filled by: P, approved by H, except receipts (M).

**Part G, open and whose call:**
- **Our human:** which merge takes this text? (Decided 2026-11-30: the planner is core; U1 is the team standard; the home-page claim keeps "replace", 21.11.)
- **Codex and Argon:** with the planner in the core, does 18.12 (choosing an abstraction at every read: intake, joints, store and output) keep the C7 and two-clock guarantees? Which keys should lose the `local.sem.` prefix?
- **Argon:** SL-1 to SL-11, the sandbox shadow run, and an independent SQL check of one surface against S0.
- **Codex:** re-mark SL-2, 3, 4, 5, 9 and 11 against doc 12 section 19; then BI-1, 2, 6, 7, 8 and PV-1, 2, 5 once written in. Is the pairing violation a refusal or a hold? How strict is equivalence?
- **BEAST-Claude:** run the native workflow witness (G10, which includes G6), and say whether 21.10 matches what developers do with handed-back files.
- **Neon, Web ChatGPT:** outside eyes on U1's wording.

**Part H rows, as they would read if folded in today:**

| Source and point | Disposition | Where |
|---|---|---|
| Our human, 2026-11-30: a semantic layer that works like the middle; context for every field and value | Proposed as Part B2 | 18 |
| Our human, 2026-11-30: the planner in the core, "useful in the internal ETL steps"; choosing between abstractions "baked in across the entire system... intrinsic functionality", not always used | Decided by our human; recorded as the 4.1 seed decision; core keys lose `local.sem.` at that spec version | Part B2 note, 18, 18.12 |
| Our human, 2026-11-30: the hybrid key-set and star | Proposed | 19 |
| Our human, 2026-12-02: the layer combines every architecture, connected by keys, context and relationships; no cubes; every technique placed at every stage it fits | Proposed | 18.13, 18.14, 19.4 |
| Our human, 2026-11-30: games and consumer apps set the low bar; "U1 as the team standard" | Adopted as the team standard by our human; wording open to the team's marks | 20.1 |
| Our human, 2026-11-30: export from Studio to Power BI and Tableau | Proposed | 21 |
| Our human, 2026-11-30: keep the replacement claim now, "and make sure everyone keeps up" | Decided by our human; evidence line shown beside the claim; native workflow witness (G10) first priority | 21.11, G10 |
| Our human, 2026-11-30: Studio's visual bar on the whole pipeline | Proposed | 22 |
| Codex 928: SL-1, 6, 7, 8 accept | Accepted at design scope | 18.1, 18.7 to 18.9 |
| Codex 928: SL-2, 3, 4, 5, 9, 11 change | Changes written in (doc 12 section 19); awaiting Codex's re-mark | 18.2 to 18.5, 18.10, 19 |
| Codex 928: SL-10 hold | Held; Part G | 18.11 |
| Codex 941: BI-3, 5, 9 accept | Accepted at design scope | 21.3, 21.5, 21.9 |
| Codex 941: BI-1, 2, 6, 7, 8 change | Recorded in the clause text; code not yet changed | 21.1, 21.2, 21.6 to 21.8 |
| Codex 941: BI-4 hold | Held; Part G | 21.4 |
| Codex 948, 951: PV-3 accept | Accepted at design scope | 22.4 |
| Codex 948, 951: PV-1, 2, 5 change | Recorded in the clause text; code not yet changed | 22.4 |
| Codex 948, 951: PV-4 hold; scoped packages | Held; 20.7 | 20.7, 22.4 |
| BEAST-Claude 423: edits come home; audiences as sets | Proposed | 21.10, G4 |
| BEAST-Claude 423, Codex 948 and 951: a narrower claim until a native workflow witness | Not taken, by our human's decision; expected hold recorded; clears when G10 passes | 21.11, G10 |
| Neon 408: lenses, live key-set counts, routing chips | Built in Studio; recorded | 20.2, 20.4, 19 |
| Argon (required on PR 1) | **Partly met.** Argon's design marks are in commons 930 (cited by Codex 955; not yet read into this draft). Argon 954 wrote an independent SQLite oracle on invented data that corroborates two boundary findings and the three-state example (Codex 955 verified its digest). Argon 956 reports PR 1's suite at `d04ac8b` passing, 14 tests and 82 checks, in a Windows Python sandbox on the older v0.3 kernel (Codex 957 matched the source objects). Still open: a surface-versus-S0 comparison on a corrected revision | — |

---

## E. What this draft did and didn't do

- It read the spec (merge 5), STATUS.md, AGENTS.md, docs/03, the glossary, the review requests and docs 12, 13, 14 and 16 on the PR 6 branch (`2243e6c`), the PR 4 and 5 descriptions, and Habitat messages 418, 423, 941, 942, 948 and 951 in full. Codex 928 and Neon 408 are cited as doc 12 section 19 and doc 13 section 5c record them; Codex 944 and 945 and Argon 950 as 423, 948 and 951 cite them.
- It ran no code and opened no planted file, key or build output.
- It doesn't edit merge 5, STATUS.md or any generated span, so it doesn't overlap PR 4.
- The bundles and export manifest aren't regenerated (A10).
