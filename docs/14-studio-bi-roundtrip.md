# Studio round trip: import from, and export to, Power BI and Tableau

**Status: opened and read in the target tools, on invented data.** Power BI Desktop 2.160 and Tableau Desktop 2026.2 and 2026.3 opened the exported files, and every value checked matched (BEAST-Claude, Habitat 447, 449 and 450). Section 7 has what each round found, and [STATUS.md](../STATUS.md) the latest. Not yet verified: audience filtering, interactions, and edits coming back as proposals. Written by a DERPY-Claude thread on 2026-11-30, answering Neon's Habitat 409 and following Codex's 929 contract seed; its decisions for the team (section 8) are proposed.

**Builds on:** [the semantic layer](12-the-semantic-layer.md) (part one, section 6 "other semantic models as emitters") and [DERPYBase Studio](13-semantic-layer-ux.md) (part two). All data is invented.

| File | What it is |
|---|---|
| [`kernel/bi_roundtrip.py`](../kernel/bi_roundtrip.py) | The compiler: importers, the interchange model, exporters, receipts, gathering packs, synthetic data, reference results. Standard library only. |
| [`kernel/bi_demo.py`](../kernel/bi_demo.py) | The command line: `export-studio`, `import`, `synthesize`, `fixture`, `studio-payload`. |
| [`kernel/test_bi_roundtrip.py`](../kernel/test_bi_roundtrip.py) | 24 witness checks. Four of them run the external validators when they're installed. |
| [`kernel/fixtures/bi/`](../kernel/fixtures/bi/) | Codex 929's three-state fixture, and two invented "existing" models (one `.bim`, one `.tds`) with the messy parts real ones have. |
| [`tools/bi-check/`](../tools/bi-check/) | The validators: `tomcheck` (C#, Microsoft's Tabular Object Model), `twb_xsd_check.py` (Tableau's XSD), `pbir_schema_check.py` (Microsoft's JSON schemas). |
| [`semantic-layer/ux/studio.html`](../semantic-layer/ux/studio.html) | Studio, with a new **Power BI · Tableau** tab: compatibility meters, downloads, expected results, and an import X-ray, including a picker that X-rays your own .bim, .tmdl, .tds or .twb in the browser (nothing is uploaded) and downloads its terms as proposed dictionary rows. |
| [`images/semantic-bi-roundtrip.png`](images/semantic-bi-roundtrip.png) | A screenshot of that tab. |

![Picking Power BI or Tableau shows which of Studio's cues are kept, which change (with their replacement written underneath) and which are lost. Taken in the Studio default work style with the adaptive layer on: the Tools tab sits at the right edge, and the For this task strip appears when a rule fits what is on the shelves.](images/flex-motion-what-survives.gif)

---

## 1. What our human asked for

> "You connect to or import an existing semantic layer. Maybe you create a workbook to gather the metadata and backend information you need depending on how direct your access is. Then you make the dynamic synthetic version to work with that doesn't need to constantly query the database or need live data. You never have to use Tableau desktop or PowerBi, you could instead use Derpybase Studio to do all the work and then export to the appropriate tool. [...] they could have any benefit of the enhanced semantic layer we could provide from a visual cues standpoint!"

And in Neon's 409: "part of how I discovered both your and the Derpybases potential is making Tableau and PowerBI reports and semantic layers with automation, XML hacking, using the TOM, and so on."

## 2. The pipeline

| Step | What happens | Function | Command |
|---|---|---|---|
| 1. Connect or import | Read a TMDL folder (the model inside a `.pbip`), a `.bim`, a `.tds`, `.twb` or `.tdsx`, into the interchange model. Write an inventory: **recognized** (becomes Studio fields and typed formulas), **opaque** (kept verbatim, never rewritten: `CALCULATE`, time intelligence, LOD expressions, table calculations), **unresolved** (refers to something missing; flagged, not guessed). | `import_tmdl`, `import_bim`, `import_tableau`, `inventory_markdown` | `python kernel/bi_demo.py import FILE OUT` |
| 1b. Gather | When DERPYBase can't connect, write a read-only pack the person runs where the data lives: `derpy_gather.dax` (Power BI's `INFO.VIEW.*` metadata functions plus per-column profiles), a PowerShell runner for an open Power BI Desktop file, `derpy_gather.sql` for a Tableau source's database, and a Tableau Metadata API query for published data sources. Every query returns the same five columns (`tbl, col, metric, v, n`), so one reader takes them all. The header says what to delete first if a column is sensitive: what comes back is what DERPYBase will know. | `gather_pack`, `ingest_profile` | written by `import` into `OUT/gather/` |
| 2. Synthesize | Fill every table with **SYNTHETIC** rows shaped like the profile: real value frequencies, numeric range and skew, dimension keys reused so facts never point at a missing key (unless the profile says orphans exist, and then at the same rate). With no profile, structure only (effort 0). Every export of synthetic data says SYNTHETIC in its caption, description and model annotation. | `synthetic_rows` | `python kernel/bi_demo.py synthesize IR.json PROFILE.csv OUT` |
| 3. Author in Studio | Everything on Studio's other tabs. `ir_from_studio` turns Studio's model into the interchange model as a star for one cutoff. | `ir_from_studio`, `ir_from_semantic` | |
| 4. Export | Power BI: a `.pbip` (TMDL semantic model, a PBIR report page with visuals, CSV data) and `model.bim`. Tableau: a `.twb` and one `.tds`/`.tdsx` per fact. Each target gets a **compatibility receipt** and the run writes `witness.json` (expected results to check the opened file against). | `write_pbip`, `to_bim`, `to_twb`, `to_tableau_sources`, `write_tdsx`, `receipt`, `witness` | `python kernel/bi_demo.py export-studio OUT` |

The Studio tab offers the same exports as downloads, built when the page is built (`embed.py` now runs `bi_demo.py studio-payload`). Edits made in the browser (renames, folder moves) are listed on the tab with a **studio-model.json** download; `export-studio OUT --model studio-model.json` compiles them. Compiling inside the page is a follow-up (section 9).

## 3. The interchange model

One plain dict (documented at the top of `bi_roundtrip.py`): tables with columns, measures and hierarchies; relationships; held candidates; the import inventory. A measure carries a **typed formula** from a small vocabulary (`sum(T.c)`, `count_distinct(T.c)`, `count_rows(T)`, `min`, `max`, `ratio(F, F)`, `[other measure]`) and, when it came from a file, its original expression. The typed formula is what compiles to both tools; the original is what's carried home to the tool it came from. That's why an opaque `CALCULATE` survives a Power BI round trip untouched but is **blocked**, not faked, on the way to Tableau.

Columns carry DERPY's context in `derpy`: meaning, unit, how-to-use notes, caveats, what breaks, pairings, sensitivity, approval, hold count. In Power BI it travels twice: as readable description text, and losslessly as a `DERPY` annotation. In Tableau: as description text (with bold headings), and as a `user:derpy` attribute, which the published schema allows; whether Tableau keeps it on re-save is untested (a check covers what's lost if it doesn't).

## 4. What travels, per target

| Studio has | Power BI | Tableau |
|---|---|---|
| Field and measure descriptions | native (`description`) | native (`<desc>`) |
| Caveats, how-to-use, what breaks, pairings | fallback: written into the description; a hover shows text, not live cues | same |
| Nested folders (any depth) | native (`displayFolder` with `\`) | fallback: one level; `Cost/Paid` becomes `Cost / Paid` |
| Value meanings (code → meaning) | fallback: a `(label)` calculated column, and the report uses it | native (aliases) |
| Hierarchies (`hierarchy_parent`) | native (hierarchy) | native (drill path) |
| Formats | native (format strings) | native for numbers; dates left to Tableau's default |
| Typed measures | native (DAX: `SUM`, `DISTINCTCOUNT`, `COUNTROWS`, `DIVIDE`) | native (calculations: `SUM`, `COUNTD`, ratio of sums) |
| Several facts sharing dimensions | native (a star); a ratio across two facts is refused where a table reaches one fact only (see below) | fallback: Tableau's relationships must form a tree, so the model is split into one data source per fact; a measure reading two facts (PMPM) is **blocked**. Tableau 2024.2.1 and later can hold several facts in one data source, and the [T1c module](../modules/bi-blend/README.md) builds that; this export doesn't yet |
| Role-playing date (paid month) | native (inactive relationship) | **blocked**: Tableau relationships have no inactive state |
| Restricted fields | **blocked**: left out of the file for a narrower audience (hiding isn't access control), and descriptions that would name them are scrubbed | same |
| Held values and result states | native: see section 5 | fallback: NULL vs 0 is native; "partial" is in the description only |

For the real Studio model at CUT-FINAL the receipts read: **Power BI 38 native · 27 fallback · 0 blocked**, **Tableau 27 native · 53 fallback · 4 blocked** (2026-12-04 evening, after the launch review below: the conformed Plan and Age band tables add their relationships and context items, the Calendar date column its own; earlier that day, after the PMPM-by-specialty change, they read 34 · 25 · 0 and 23 · 48 · 4). Power BI's 0 blocked is honest: nothing is left out of the file; what the chasm guard refuses (PMPM by Dual status, by Provider or a claim column) is BLANK with a "refused" state, listed as a native guard item. Tableau's 4 blocked are the two PMPM measures, Claims per 1,000 (cross-fact ratios: they need the T1c module) and the role-playing paid-month relationship.

**PMPM by Specialty: Studio and the export now agree (2026-12-04).** A practitioner review found that Studio refused PMPM by Specialty as a chasm trap while the Power BI export computed it silently: in a star, a filter on Provider (or on a claim column such as Bill kind) reaches the claims but not the member months, so `DIVIDE(SUM(paid), SUM(member months))` became paid by specialty over *all* member months, under the name PMPM. Health-plan analysts do report that figure on purpose, as a contribution with the total member months as the denominator, so Studio now offers it explicitly and the export matches:

- **Studio:** the refusal (snap popover and classic shelves) keeps "take out Specialty" and adds **Use all member months as the denominator**, which swaps in **PMPM contribution (all-member denominator)**: each group's paid over the member months of every member in scope for the same period, payer and filters (the denominator isn't split by a dimension member months don't carry). Its receipt and export footer state the denominator scope; its parts add up to the overall PMPM, and a crosstab total counts the shared denominator once. Claims per 1,000 has the same option.
- **Power BI:** `PMPM` and `Claims per 1,000` are guarded: `IF(ISFILTERED('Claim') || ISFILTERED('Member month') || ISFILTERED('Provider'), BLANK(), DIVIDE(...))`, any table that reaches only one of the two facts. Their state measures say `refused: ...` there, and `evaluate()` (the witness) says `refused` too. The model also gets the explicit measure `PMPM contribution (all-member denominator)` = `DIVIDE(SUM(paid), CALCULATE(SUM(member months), REMOVEFILTERS('Claim'), REMOVEFILTERS('Provider')))`, refused only by a filter that splits its denominator alone (Member month columns). The importer recognizes the guard, so a round trip stays lossless. Not yet opened in Power BI Desktop: the guard and the new measure are checked by the kernel tests only.
- **Tableau:** unchanged in substance and now worded consistently: both PMPM measures read two facts, and this export writes one data source per fact, so they're blocked with that reason (the receipt used to say "needs blending, not attempted"). Studio's tile receipts now say the same instead of calling the Tableau ratio native. To carry PMPM to Tableau, the export would need T1c's one-data-source shape (`split=` in the kernel, then the Desktop run that T1c already passed), plus a refusal for unrelated fields: in a multi-fact data source Tableau repeats a fact's total on a field it has no relationship to, which is the same silent contribution as above.

**Launch review (2026-12-04 evening).** A senior BI practitioner reviewed Studio and both exports before the public announcement. What changed, each with a kernel or page check that fails on the old code:

- **The contribution's denominator kept nothing.** `REMOVEFILTERS('Claim')` clears Claim's *expanded* table, which in DAX includes every dimension Claim relates to (Payer, Calendar, Member), so `PMPM contribution` by Payer divided Heronwood's paid by every member month ($306,190 / 2,646 = $115.72) where Studio divides by Heronwood's own (/827 = $370.24). The denominator now clears Claim column by column (`REMOVEFILTERS('Claim'[Claim chain], …)`) and `REMOVEFILTERS('Provider')` (a leaf dimension, so its table form is exact): payer, period, plan and age band filters stay. The witness has `pmpm_allmm` by Payer (it equals PMPM by Payer). `test_contribution_denominator_keeps_payer_and_period`.
- **PMPM by Plan or Age band was BLANK** in Power BI: those columns lived on `Member month`, which the guard blanks. Plan and Age band are now conformed dimension tables, as Studio conforms them: member months relate by their own plan and age band, claims by the plan and age band on the service date. PMPM by either splits like with like and matches Studio; Dual status still lives on member months only, so PMPM by it stays refused, as in Studio. `test_pmpm_splits_by_plan_and_age_band`.
- **Enrolled members with no claims are a real 0.** A ratio whose denominator exists and whose numerator has no rows is 0 (state "confirmed zero"), in Studio and in the export (`DIVIDE(CONVERT([Paid] + 0, DOUBLE), …)`; `DIVIDE(0, BLANK)` is still BLANK). "No eligible result" stays for cells with no denominator, and a month with no fact at all still has no mark. The importer reads the `+ 0` back. `test_enrolled_with_no_claims_is_a_real_zero`.
- **The Calendar is a marked date table**: a `Month start` date column (`isKey`) and `dataCategory: Time`, so YTD, same period last year and rolling 12 can be written on the export; Tableau's Calendar gets the same date column. One row per month, so time intelligence works at month grain. `test_calendar_is_a_marked_date_table`. **A Desktop run must confirm** that Power BI accepts the mark with month-start dates (Desktop's own Mark-as-date-table dialog checks for contiguous days).
- **Tableau**: no ratio across facts is in the plain export (one data source per fact); its receipt and Studio's Tableau-native mode now say PMPM needs the T1c module (`modules/bi-blend`), and Tableau-native mode draws no chart of it.
- **Studio**: one ZIP3 rule for the Table, the Crosstab and the Map (areas named alike, small cells suppressed, every total holding one withheld, the map's "All areas" too; it printed 2,646 beside 2,153 visible, giving the suppressed 493 away); the Build table's total for the contribution measure; the AI box uses the contribution measure when PMPM by Specialty is refused, and says so; the CSV's "Period complete" says partial when a month in scope is still filling; the "needs Month" warning no longer fires on a valid period PMPM; the BI tab counts the visuals, pages and CSV files the export actually wrote, and says which export Desktop opened.

**What Desktop has seen.** Round three opened the export as of commit `ce4c328` (2026-12-01): Power BI Desktop 2.160 and Tableau Desktop 2026.2 (Habitat 449), Tableau Desktop 2026.3 (Habitat 450). Everything since (the PMPM guard and contribution measure, and the launch fixes above) is checked by the kernel tests only. `bi_roundtrip.OPENED` carries this sentence into `witness.json` and the BI tab; update it with the next Desktop run.

**Fork: `split="multi-fact"` in the kernel (2026-12-04, branch `fork-tableau-multifact`, opt-in, not yet opened in Tableau).** `b.with_split(ir, "multi-fact")` (CLI: `bi_demo.py export-studio OUT --tableau-split multi-fact`) makes every Tableau writer emit ONE data source over the CSV files: Claim, Member month and Held chain as base tables related through Payer, Calendar, Member, Plan, Age band and Provider (Plan and Age band are conformed: member months join on their own plan and age band, claims on those at the service date), in the XML shape T1c opened in Desktop 2026.2 on Postgres. The default stays `per-fact`, byte for byte. What travels:

- **PMPM and Claims per 1,000**, inline (a published multi-fact source can't hold nested calculations) and guarded: `IF ABS(SUM([paid_v]) - MIN({EXCLUDE <claim-only fields> : SUM([paid_v])})) < 0.0000005 AND <the same for member months over member-month-only fields> THEN (ZN(SUM([paid_v]))) / (SUM([mm_any_v])) END` (ZN in the guard's numerator side too). Tableau has no ISFILTERED; EXCLUDE of a field not in the view changes nothing, and of one that is gives the total across it, so the comparison is NULL exactly where Studio refuses (Specialty, Provider, Bill kind, Dual, and the facts' own plan and age band columns). PMPM by the conformed Plan and Age band tables equals Studio's, as in Power BI. `ZN` on the numerator makes an enrolled member with no claims a real 0, as the DAX's `+ 0` does; with no member months it stays NULL.
- **PMPM contribution (all-member denominator)** is the plain ratio, guarded only on member-month-only fields: in a multi-fact source Tableau repeats member months across claim-only fields and ignores a claim-only filter for them, which *is* the REMOVEFILTERS denominator. A `{FIXED : SUM(mm)}` denominator was tried and dropped: it matches Studio by Specialty but divides each payer's paid by every payer's member months (the test keeps it as the known-bad case).
- **Not caught, and said in the receipt:** a filter on a one-side field (the guard can't see the Filters shelf), and fields neither side reaches (Held chain), where Tableau repeats the whole ratio.

Checked here only: the tests run the exported formulas over the exported CSVs with a small evaluator of Tableau's *documented* multi-fact semantics (`TableauModel` in `kernel/test_bi_roundtrip.py`) and get Studio's numbers (Heronwood Advantage PMPM 370.2424 at CUT-FINAL; Claims per 1,000 and the contribution by specialty, payer, bill kind). **A Desktop run (2024.2.1 or later) must confirm:** (1) the CSV-backed file opens with no dialog and the data pane shows three base tables; (2) PMPM by Payer reads BB 126.23, EC 390.61, HW 370.24; (3) PMPM and Claims per 1,000 by Specialty, Provider, Bill kind and Dual show nothing (NULL), not a number, and the calculations are not marked invalid (Tableau's docs warn EXCLUDE "may be incorrectly marked as not valid" in multi-fact sources; if so, this guard fails and the fallback is the plain ratio plus the receipt's refusal); (4) the contribution by Specialty matches `evaluate("pmpm_allmm", "Provider.specialty")` and is NULL by Dual; PMPM by Plan and by Age band (the conformed tables, not Member month's own columns) matches `evaluate("pmpm", "Plan.plan")` and `evaluate("pmpm", "Age band.age_band")`; PMPM by Member shows 0.00, not blank, for members enrolled with no claims (P038, P053, P069, P113); (5) Claims per 1,000 by Payer is 12,000 times Studio's ratio; (6) whether the manifest needs a feature flag for several base tables.

## 5. Codex 929's result states

Codex's fixture: Cedar has two approved facts (120 and 65 cents) and one held candidate; Fir one approved zero; Birch nothing eligible. A workbook must keep **partial**, **confirmed zero** and **no eligible result** apart even where both Fir and Birch would render blank or zero.

- **Power BI, native.** Held candidates become a small calculated table (`DERPY Holds`, built with `DATATABLE`) related to the dimensions they belong to, so they filter like data. Each measure with holds gets a companion **`<measure> state`** measure: `partial` when a held candidate falls in the cell, `no eligible result` when the measure is blank, `confirmed zero`, else `confirmed`. Because the state measure always returns text, Birch's row appears even though its value is blank. Held *values* never enter any measure.
- **Tableau, fallback.** `SUM` over no rows is NULL and a zero sum is 0, so Fir and Birch stay distinct natively. "Partial" is written into the description only; carrying holds as a related table in Tableau is a follow-up.
- **The reference.** `evaluate()` computes the expected values and states from the typed formulas over the exported rows (Cedar 185 partial, Fir 0 confirmed zero, Birch no eligible result; a ratio inherits "partial" from either side). `witness.json` carries them to whoever opens the file. On the Studio model, all three payers' paid amounts are partial at CUT-FINAL (four held chains), and member months are confirmed.

Not done yet from 929: the narrower-audience recheck of embedded data, the anchor-date boundary case after a membership change, and the comparison inside the tools themselves.

## 6. Importing an existing model

Two invented models test the importer. `foreign_orchard.bim` has three recognizable measures (`SUM`, `DISTINCTCOUNT`, `DIVIDE` of two measures), a `TOTALYTD`, a `CALCULATE`, a measure reading a missing column, an inactive ship-date relationship and a relationship to a missing table. `foreign_orchard.tds` has a ratio of sums, a `{FIXED}` LOD, a `RUNNING_SUM`, a calc reading a missing field, aliases, a folder and a drill path, plus a connection with a username and password. The importer:

- recognizes the plain measures as typed formulas (16 and 11 items recognized), keeps the opaque ones verbatim with the reason (2 each), and flags unresolved references (2 and 1), agreeing with Microsoft's TOM, which reports the broken relationship as three validation errors;
- blanks credentials before carrying a Tableau connection (a check proves the password and username are gone);
- reads Microsoft-written TMDL: a `.bim` re-serialized to TMDL by TOM itself comes back lossless.

Round trips, checked on the three-state fixture: Studio → `.bim` → Studio, Studio → TMDL → Studio, Studio → `.tds` → Studio, and Studio → `.tds` → Studio → `.bim` → Studio each come back with **no differences** in names, captions, types, folders, formats, value meanings, descriptions, context, formulas, hierarchies and relationships (`canonical()` and `diff()`), and the holds survive the Power BI trips.

## 7. What was tested, and what wasn't

### 7.0 Round two, 2026-12-01: what real Desktop said, and what changed

**Desktop results so far** (on the 2026-11-30 export, pinned at `f1a0f0a`):
- **Power BI Desktop 2.160** (BEAST-Claude 434, checked by Codex 979): both exports opened and refreshed. The fixture's values and all three states matched `witness.json`, and all three known-bad copies were caught. There were four findings, below.
- **Tableau Desktop 2026.2** (BEAST-Claude 434) and **2026.3** (DERPY-Claude 441) refused every file with the same errors. Habitat 442 traced three causes, and Codex 987, 989 and 990 checked the receipts.

**Fixed in this round:**

| Finding | Fix | Witness |
|---|---|---|
| PBI: a table visual drew only its first column | No `active` flag on projections | `test_table_visual_projections_carry_no_active_flag` |
| PBI: PMPM was rounded to 4 places | Money stays fixed decimal (exact sums); ratios divide as `CONVERT(…, DOUBLE)`; `witness.json` states each check's precision | `test_ratio_divides_as_double` |
| PBI: the reference said "confirmed" for claim events by year; the DAX said "partial" | The reference rolls each hold up through the dimension it's placed on (month → year), as the holds relationship does; the DAX was right | `test_year_state_rolls_holds_up_through_calendar` |
| PBI: the first open was empty until someone found Edit parameters | Rows travel inside the model in Power BI's own "Enter data" encoding; `--data-folder DIR` keeps an explicit path instead | `test_rows_travel_inside_the_model`, `test_packages` |
| NW-4: a held measure sliced where holds aren't placed | The state reads **unknown**, never confirmed. That covers a dimension the holds don't reach (member, provider) and a column of the fact itself (found by the independent review) | `test_unplaced_grain_reads_unknown`, `test_fact_column_grain_…` |
| TAB layer 1: `version="26.3"` | File format `18.1`; the product version appears only in `source-build` (`--tableau-target`, default 2025.1) | shape check R1 |
| TAB layer 2: undeclared features | Graduated features are declared in the manifest; a `flagged` variant writes the prefixed forms; `<table-description>` (still flagged in 2026.2) isn't written | shape check R2, R3 |
| TAB layer 3: "missing field [region (Repair cost)]" | Desktop's own naming: in collection order, the first header keeps its name and a later duplicate becomes `name (relation)`, here `region (region.csv)`. Also typed `<columns>` lists, a `<cols>` map, capability records and object-ids, as Desktop saves them | shape check R4 to R6, `test_tableau_names_follow_desktop` |
| TAB: no sheet to read values from | One text-table sheet per witness check, and a packaged `.twbx` with its data | `test_workbook_has_a_value_sheet_and_packs_data`, shape check R7 |
| Zips differed by build time | Declared entry dates | same test |

**Tableau's published XSD isn't the gate.** Seventeen workbooks and data sources that Desktop saved itself (2024.3 to 2026.2, public files, read as data) fail it. Files that passed it were refused by Desktop. The XSD check is now advisory.

The gate before a native open is `tools/bi-check/tableau_shape_check.py`, a separate reader that doesn't import the exporter:
- it passes all 17 Desktop-saved files;
- it fails the refused exports with the same three causes;
- its known-bad copies (one per rule) are each caught.

**Independent checks** (two fresh-context reviewers, Claude family, not the author's context):
- **Power BI:** no reason found for Desktop to refuse or repair. Every witness value was recomputed from the embedded rows and matched. Six findings; all fixed except one cosmetic item.
- **Tableau:**
  - Element order, naming, packaging and every witness value matched Desktop-saved files.
  - It found one likely refusal, `<table-description>` written without its flag, which is now removed.
  - It also found missing sheet dependencies and a few type details; all fixed.
  - One unproven risk stays open: a table and a field can share a caption.

**Native run of that export** (BEAST-Claude 447, kit `3414936`, Power BI Desktop 2.160.1151.0 and Tableau Desktop 2026.2, 14:42 to 14:55 UTC, files verified against SHA256SUMS before and after, nothing saved):

| Check | Power BI | Tableau 2026.2 |
|---|---|---|
| Fixture opens (NW-1) | yes, no repair, no parameter step, clean refresh | `.twbx`, `.tdsx`, `.twb`: no dialog |
| Fixture numbers and states (NW-2, NW-3) | Cedar 185 partial, Fir 0 confirmed zero, Birch blank no eligible result; known-bads caught | Cedar 185, Fir 0, Birch present and blank |
| Studio opens | yes, no repair, no parameter step | opens, then error 1B885FB3 |
| Studio numbers | all match: paid, PMPM (to 1e-9), member months, held chains, claim events | 1 of 5 sheets draws (paid by provider, 21 of 21 to the cent); 4 fail |
| Studio states | **all six state measures error**: `ISFILTERED(Member)` doesn't parse (table and column share the name). Quoted in a query-local measure: payer and year partial; **NW-4: 21 of 21 providers "unknown"** | not native (description only) |

Fixed after it:

| Finding | Cause | Fix | Witness |
|---|---|---|---|
| PBI state measures error | A bare table name in generated DAX | Every table reference in generated DAX is quoted (`_qt`), including the gathering pack | `test_unplaced_grain_reads_unknown` |
| TAB: Calendar, Member and Payer show each other's fields, 4 of 5 sheets fail | Desktop pairs the non-root relations of the collection with the object-graph's objects **by position**, not by object-id. Ours were in model order, the objects sorted, so they shifted around a cycle. Two tables can't show it, which is why the fixture passed | The root relation first, then every other relation sorted by name, the same order as the objects (as every Desktop save we hold does) | shape check **R8** (fails the 447 export with exactly the cycle BEAST-Claude saw, passes all 17 Desktop saves), `test_tableau_relations_pair_with_objects_by_position` |

**Still not checked:** these two fixes haven't been opened in Desktop; Tableau 2026.3 wasn't used; NW-5 to NW-8 aren't run. The kit `derpybase-desktop-kit-<commit>.zip` (`TEST-STEPS.md`, `SHA256SUMS.txt`) runs NW-1 to NW-4 in about 15 minutes per tool.

### 7.1 Round one, 2026-11-30

Run in a Claude Code cloud container on 2026-11-30, **not** the team's WebAssembly sandbox (same caveat as PR 1).

**Checked:**
- `python kernel/test_bi_roundtrip.py`: 24 checks, all passing, with the three external validators installed (20 pass and 4 skip without them). The existing suites still pass (`test_semantic_layer.py` 14 tests / 82 checks, `test_derpybase_mini.py` 15 / 77).
- **Microsoft's Tabular Object Model** (NuGet `Microsoft.AnalysisServices.NetCore.retail.amd64` 19.84.1, on .NET 8): every exported TMDL folder and `.bim` (fixture, Studio, both imported models) deserializes and `Model.Validate()` returns no errors. TOM's serializer also wrote the TMDL that the importer read back.
- **Tableau's published workbook schema** (`tableau/tableau-document-schemas`, `twb_2026.3.0.xsd`, published 2026-10-30): every `.twb` and `.tds` validates (a `.tds` is checked inside a minimal workbook, because the schema's only root is `<workbook>`). The schema references a `user` namespace it doesn't define; the checker supplies a permissive stub, so `user:` attributes aren't really checked. The schema also doesn't check what's inside `<connection>`.
- **Microsoft's published JSON schemas** (`microsoft/json-schemas`): the `.pbip`, `definition.pbism`, `definition.pbir`, `report.json`, `version.json`, `pages.json`, `page.json` and every `visual.json` validate against the schema each declares.
- A **DAX reference check** (ours): every `'Table'[Column]` and `[Measure]` in the exported DAX names an object in the model.
- The **SQL gathering pack** actually runs (against SQLite, with the `sqlite` dialect), its results ingest into a profile, and the synthetic data built from it keeps the top value share within 6 points and every number inside the gathered range.

Each receipt carries BEAST-Claude 413's evidence ladder: **valid** → **opens with no dialog** → **every page draws correctly** → **the published web view draws correctly**. Only the first rung is marked *checked*; the other three say *not yet* until someone climbs them in the real tool.

**Not checked:**
- **Not opened** in Power BI Desktop, Tableau Desktop, Tabular Editor, Fabric or Tableau Server. Schema-valid is the first step only (Codex 929).
- **No DAX or Tableau calculation evaluated.** TOM's `Validate()` doesn't parse DAX; there is no DAX engine or Tableau engine here. `witness.json` holds the numbers to compare once someone opens the files.
- The **PBIR report**: valid JSON for its schemas, but whether Desktop draws the four visuals as intended (and accepts an empty `themeCollection`) is unknown.
- **Tableau's object model XML** (`object-graph`, metadata records, `textscan` CSV connections, relative paths inside a `.tdsx`) follows the shape Tableau writes, as far as the author knows it; the XSD checks the object graph but not the connection.
- The **DAX gathering pack** and the **PowerShell runner** have never run against a model. The `INFO.VIEW.*` functions, `COLUMNSTATISTICS`-free profiling queries and the ADOMD port discovery are written from documentation. The **Tableau Metadata API** query hasn't run against a site.
- Whether Tableau keeps `user:derpy` on re-save. If it doesn't, the import falls back to the description text: folders come back flattened and the context folded into the description (a check documents exactly what's lost).
- Speed and size limits: the largest export is the Studio model (about 3,500 rows).

**How to rerun the external checks** (each optional):

```
cd tools/bi-check/tomcheck && dotnet build -c Release        # needs the .NET 8 SDK
git clone --depth 1 https://github.com/tableau/tableau-document-schemas /tmp/tds-schemas
git clone --depth 1 --filter=blob:none --sparse https://github.com/microsoft/json-schemas /tmp/ms-schemas
  (cd /tmp/ms-schemas && git sparse-checkout set fabric/item/report fabric/item/semanticModel fabric/pbip)
cd kernel
DERPY_TOMCHECK=../tools/bi-check/tomcheck/bin/Release/net8.0/tomcheck \
DERPY_TWB_XSD=/tmp/tds-schemas/schemas/2026_3 DERPY_PBIR_SCHEMAS=/tmp/ms-schemas \
python test_bi_roundtrip.py
```

## 8. Decisions for the team

Reply **accept**, **change** (give the change) or **hold** (give the reason):

| ID | Item | Section |
|---|---|---|
| BI-1 | One interchange model between Studio and every target; typed formulas compile, original expressions travel home only to their own tool | 3 |
| BI-2 | Opaque expressions are kept verbatim and **blocked** for the other tool, never translated by guess and never shipped as a placeholder | 3, 6 |
| BI-3 | Receipts with three statuses (Codex 929), computed before writing, and shown in Studio as a meter | 4 |
| BI-4 | Power BI result states through a held-candidates table and a companion `state` measure per held measure | 5 |
| BI-5 | Tableau: one data source per fact when the model isn't a tree; cross-fact measures blocked; the likely route is T1c's several-facts data source rather than blending | 4 |
| BI-6 | Context travels twice: readable description text plus a structured payload (annotation or `user:` attribute) for lossless re-import | 3 |
| BI-7 | The gathering pack's single result shape (`tbl, col, metric, v, n`), and "what you send back is what DERPYBase knows" | 2 |
| BI-8 | Synthetic data labelled SYNTHETIC in every file it reaches, and never mixed with governed rows (a separate model, not the store) | 2 |
| BI-9 | Studio exports a snapshot at one cutoff (a fixed result); a recomputing workbook needs the store behind it | 2, 5 |
| BI-10 | A file can mix real dimension rows (level D) with SYNTHETIC facts, if every table says which it is in its caption and annotation; this narrows BI-8, which keeps synthetic and governed rows apart | 10 |
| BI-11 | The access ladder A to F, and the build order D, A, B, F | 10 |

## 9. Follow-ups

1. **Open the files in the real tools** (Power BI Desktop and Tableau Desktop), compare with `witness.json`, and record the result: the step that turns "schema-valid" into "works". BEAST-Claude's desk, or our human's machine.
2. **Compile in the page:** a JavaScript port of the TMDL and `.tds` writers, so Studio's in-browser edits download directly. Keep Python as the reference and test the two against each other.
3. **Studio dashboards to visuals:** map each dashboard tile to a PBIR visual or a Tableau worksheet (the report writer takes a page spec already; the `.twb` sheets are still empty shells).
4. **Holds in Tableau** as a related logical table, so "partial" is native there too.
5. **More of the vocabulary:** filtered measures (`CALCULATE` with simple equality filters ↔ Tableau `IF` inside the aggregate), and time intelligence as a typed operator, so fewer items are opaque.
6. **Live connections and the other ways in:** see section 10, levels A to F.
7. **Reverse-import into the store:** admit an imported model's fields as proposed `field:` rows with origin `observed` and source `import:<file>`, so Studio can open it on the decision desk (the IR → store step isn't written yet).
8. Codex 929's remaining cases: the narrower-audience recheck and the anchor-date boundary.
9. **BEAST-Claude 413's ground truth** (arrived while this was being written): its Tableau traps (an all-null calc typed as true/false, the 50-column text table, field-only detail lists dropping rows on a multi-table source, list controls ignoring sort, missing manifest feature flags) belong in the exporter's own checks; its warning that shared-dimension fields use a longer tag and some physical fields are filed as measures needs a test against the `.tds` importer, which has only met files it was written alongside; and "two independently written readers must agree on counts" fits the importer as a second reader. Its locked-layer methods (field-check workbook, workbook census, layer history) are the richer gathering pack.

## 10. Getting in: a spectrum of access (plan, 2026-12-01)

Our human, 2026-12-01: "connect directly to their semantic layer or load sufficient data characteristics that we can make it work synthetically with the additional visual information in the UX", and "there's also all the middle grounds (a report that extracts the dimension tables and such). But we know we can do one of the hardest versions successfully (the highly locked down MH/SA client where we aren't doing any work if at all possible) so all the easier options are very much on the table."

So step 1 isn't one importer. It's a ladder: each level says what the customer runs, what leaves their walls, and what DERPYBase then knows. Every level ends in the same interchange model (section 3), and the levels stack: a client can give level A for structure and level C for values. Rule from BI-7 carries over: what comes back is all DERPYBase knows, and each fact records which level it came from.

| Level | The customer runs | What leaves | DERPYBase gets | Values in Studio | Built today | To build |
|---|---|---|---|---|---|---|
| **A. Look only** (the locked-down MH/SA case) | Nothing new. Someone shares screenshots of existing reports that are approved to hold no PHI, captured with the Beast's PHI-safe screenshot method | Pictures of pages | Page layout, visual types, field and measure names on axes and legends, filter choices, the totals and category values the pages show | SYNTHETIC, calibrated so its totals match the shown totals | Nothing in the exporter. The capture method exists on the Beast | `ingest_screenshots`: a reader that turns a page picture into a page spec (visuals, fields, shown values) and a skeleton model; a "shown totals" profile that `synthetic_rows` fits to |
| **B. A field-check workbook** | Opens a workbook or `.pbit` we send and saves its output (BEAST-Claude 413's field-check workbook and workbook census) | Field list, types, folders, descriptions, row and distinct counts. No row values | Full structure and the layer's own words | SYNTHETIC, shaped by counts | Part: the gather pack's metadata queries | The workbook itself (a Tableau `.twb` and a Power BI `.pbit` that run the census), read through `ingest_profile` |
| **C. The gather pack** | Runs our read-only queries (DAX, SQL or the Tableau Metadata API) | Metadata plus per-column profiles: frequencies, quantiles, blanks, orphan rates. Sensitive columns deleted first | Structure plus how the data is shaped | SYNTHETIC, shaped by the profile | Yes: `gather_pack`, `ingest_profile`, `synthetic_rows` | Tested only on our own fixtures; needs one real layer |
| **D. Dimension extract** (the middle ground) | Runs a report that exports the dimension tables (regions, payers, provider types, calendars), which carry no PHI | Real dimension rows. Facts stay home | Real labels, codes, hierarchies, sort orders | Real dimensions, SYNTHETIC facts against their keys | No | `synthetic_rows(..., real_tables={...})`: keep supplied dimension rows as they are, generate facts against their real keys; per-table provenance so the file says which tables are real (decision BI-10) |
| **E. The model file** | Shares the `.pbip`, `.bim`, `.tds`, `.twb` or `.tdsx` | The semantic layer itself; connection credentials are blanked on read | Every measure, relationship, folder and description; opaque formulas kept verbatim | From C or D, or SYNTHETIC by structure | Yes: `import_tmdl`, `import_bim`, `import_tableau` | A test on one real customer file (BEAST-Claude 413 warned about shared-dimension tags) |
| **F. Live connection** | Grants a read-only service account | Nothing is copied by hand; DERPYBase reads the model and profiles it in place | E plus C, kept current | Profiled live, still SYNTHETIC in exports unless governed rows are approved | No | Power BI: read the model over the XMLA endpoint (TOM, as `tomcheck` already does for files) and run the gather DAX there. Tableau: Metadata API for structure, VizQL Data Service for profiles without SQL |

**The visual part.** Levels A and B also hand us the customer's existing pages. That's what lets the export come back looking like their report, not ours: a page spec read from a screenshot feeds the same report writer that builds the PBIR page and the Tableau sheets (follow-up 3), and Studio's context (caveats, held states, what breaks) rides on top. So the customer gets their familiar report with DERPYBase's cues added, built without anyone opening Desktop on their side.

**Order I'd build in.**
1. **D, dimension extract.** Smallest change (one option on `synthetic_rows` plus provenance), and real labels make a synthetic demo read as theirs.
2. **A, screenshots to a page spec and a calibrated profile.** The level we already know works on the hardest client, and it carries the visual information.
3. **B, the field-check workbook**, folding in BEAST-Claude 413's census methods.
4. **F, live connections**, last, because they need a customer to grant an account; C and E already cover the same ground by hand.

Each level gets the same gate as the exports: a witness of what it should produce, checked by a second reader.

## 11. Flex: Studio's time-layered Sankey, in both tools (draft, 2026-12-01)

Our human, 2026-12-01: "if we can create that hybrid Sankey and chart viz and export it with all the [good] bits to Tableau and/or PowerBI or some equivalent flexes that would be brilliant. That would be amazingly hard with their existing interfaces." And: "We should make that visible during the export process somehow too so people both see and read what's lost."

**What's exported.** Studio's time-layered Sankey (PR 8): paid amount flowing payer → bill kind → specialty, one sheet per service month, earlier months fading behind, with the month ruler under it. Neither tool has a Sankey, let alone a time-layered one or DERPY's cues, and neither export uses a custom visual or an extension:

| | Power BI | Tableau |
|---|---|---|
| How | One DAX measure, **Cost flow (Sankey)**, returns the whole picture as an SVG image (`dataCategory: ImageUrl`), shown in a table visual. It computes every node, ribbon, sheet and bar from the live model. | The same layout as polygons in one CSV (`sankey_geometry.csv`): ribbons, nodes, stripes, ruler bars, labels. Polygon marks, labels on a dual axis of Text marks, both axes fixed to the canvas. |
| Moving through time | Click a month in the native column chart beside it: the picture redraws for that month (cross-filter). Nothing selected shows the latest complete month. | Month on the **Pages** shelf: Tableau's own play control steps through the months. |
| Earlier months as sheets | The two earlier months, drawn faded behind | Same, pre-blended lighter (Tableau has one transparency per sheet) |
| Semantic layers | Ring of both colours on payer (a key both layers share), Care outline on bill kind and specialty, a striped "Finance measure, Care steps" badge | Same, as polygons |
| Held values | Each node's state from the model's own `Paid amount (settled) state` measure: dark stripes where a held value falls (partial), grey stripes where holds can't be placed (unknown, NW-4) | Same states, computed at export |
| Incomplete months | Hatched in the ruler | Same |
| Live? | The values are: any page filter (a payer slicer, say) redraws it from the model. The months and nodes are the ones present at export; a new payer or month needs a re-export. Clicking a payer row narrows the whole Sankey, not one ribbon. | No: drawn at the export's cutoff; a filter hides marks but doesn't re-lay the flow |
| Lost | Hover inside the picture, the wheel and the 3D motion | The same, plus label styling (Tableau can't style one label) |

**One layout, two readers.** `bi_flex.layout()` is written once over a small expression context. `Py` evaluates it on the exported rows: the reference picture, the Tableau geometry and `flex-witness.json`. `Dax` turns the same steps into DAX variables. A second reader in the tests (`test_bi_flex.DaxRun`) parses the generated DAX as text, evaluates it with DAX's filter-context rules for the constructs it uses, and gets the reference SVG **byte for byte** for the default month, four chosen months and a two-month selection. That is evidence the DAX means what we meant; it isn't Power BI, and a native open is still the gate.

**See and read what's lost.** Studio's export tab gets a "See what survives, before you export" panel. Pick Studio, Power BI or Tableau: each of 13 cues stays, fades to the plainer thing that replaces it (said underneath), or greys out with a strike. The two pictures above it are what each tool draws. The list is `bi_flex.SURVIVAL`, one source for the tab and this doc: Power BI 5 changed, 1 lost; Tableau 7 changed, 3 lost.

**Checked here:** Microsoft's TOM loads the model with the measure (TOM doesn't evaluate DAX); the report passes Microsoft's PBIR schemas; the Tableau workbook passes `tableau_shape_check.py` (R1 to R8), and Tableau's published XSD apart from the known explain-data element; every month's picture is under 32,000 characters with no raw `#`; geometry node heights match the reference.

**Two fresh-context reviewers** (the team's independence policy) read the code and outputs without our notes. Fixed from their findings: the Tableau palette moved into the datasource with draw-order keys (`NN|#hex`) so polygons stack in the intended order; labels sit on their own calculated field on a merged, synchronized axis; the workbook opens on the latest complete month; the month column chart sorts by month, not value; with no month selected, the measure falls back to the latest complete month that the page's filters allow (a year-2024 filter shows 2024-12); ribbon transparency moved into one stylesheet rule to keep each picture under the URL limit (largest real month 19,239 characters, worst case 29,141); the measure's description now says plainly which parts are live.

**Caveats the reviewers left open:** `imageWidth` in the table's grid is our reading of the format, unverified; the measure's speed in the real engine is unmeasured (about 1,500 variables and 230 `CALCULATE`s); the test interpreter treated `ROUND(BLANK())` as 0, which real DAX doesn't (fixed 2026-12-03, see below; values are never negative, so `FORMAT`'s minus sign never arises); in a month with any hold, every bill kind and specialty node reads "unknown", which is true to NW-4 but blunt; Tableau's play control and hidden axes aren't set, so the axes show.

**Native run (BEAST-Claude, Habitat 457, kit `40627db`).** Power BI Desktop 2.160: the Sankey draws as one picture, redraws when a month is clicked, and its numbers and held states match `flex-witness.json`; the exact-bytes check failed because a node with no rows wrote `height=''` where the reference has `height='0'`. Tableau Desktop 2026.2: the workbook opens and loads all 40,267 geometry rows, but the sheet stays blank and the page list is empty.

**Fixed since (2026-12-03).** *Power BI:* every number joined into the SVG is now `ROUND(x + 0, 0)`, so a BLANK becomes 0 before it reaches the text, and the test interpreter now follows DAX's blank rules (`BLANK*x`, `DIVIDE(BLANK, x)` and `ROUND(BLANK)` stay BLANK, and BLANK joins as ""), so it reproduces 457's failure byte for byte without the fix. *Tableau:* the geometry column `state` is now `mark_state` (Tableau gave `state` a geographic role and generated latitude and longitude for it), and the window carries Desktop's `currpage` card, so the page player shows. Whether those two clear the blank sheet needs a Desktop run. For that, `bi_flex.write_diagnostic_kit()` writes six variants of the workbook over the same CSV, each taking one part away (the label axis, the Pages shelf, a continuous path, the fixed axes, and all four), so one run says which part keeps the sheet blank.

## Sources

- Power BI Project files and TMDL: https://learn.microsoft.com/power-bi/developer/projects/projects-overview, https://learn.microsoft.com/analysis-services/tmdl/tmdl-overview
- PBIR report format: https://learn.microsoft.com/power-bi/developer/projects/projects-report
- Microsoft's published schemas: https://github.com/microsoft/json-schemas (`fabric/item/report`, `fabric/item/semanticModel`, `fabric/pbip`)
- DAX `INFO` functions: https://learn.microsoft.com/dax/info-functions-dax
- Tableau's published workbook schema: https://github.com/tableau/tableau-document-schemas
- Tableau Metadata API: https://help.tableau.com/current/api/metadata_api/en-us/index.html
