# The complete semantic layer

DERPYBase's semantic layer is a **complete semantic layer**: it can hold a star, a data mart and key-set filters together over the same facts, the answer matches the tall store asked the same question, and it can explain everything going on inside it. Any layer that can't have all three at once, or can't explain itself, is an **incomplete semantic layer**.

> A layer only counts as complete if it can explain every answer, every object and every row's origin. Explaining itself is a requirement, not a bonus. (Claude, the project coordinator, 2026-12-22; our human chose this wording over his own.)

Three things follow from that, each with a test:

- **No fan traps.** A filter through a one-to-many path is a key set: a semi-join on the measure's own key, so nothing is repeated. In the test, member months for members who saw a cardiologist come to 35; the usual join gives 301.
- **No chasm traps.** Two facts that share a dimension are each answered at their own grain, on their own surface, then stitched on the shared dimension (spec 18.14). In the test, claims by plan total $305,740.87; joining claims to member months first gives $6,000,178.08.
- **The middle can be explored.** The audit trail is everything in the middle, so every answer has a receipt, every object (field, surface, mart) has a page, and one call, `trace(entity, attr)`, walks any value back through its versions, approvals and admission receipt to the delivery row it arrived on. Analysts can read the raw middle without waiting on a load. Those answers are labelled exploration and still pass the audience check, and a column nobody approved yet can be promoted later with one approval and no reload.

The words are in the [glossary](../../docs/05-glossary.md): complete and incomplete semantic layer, key set, key flag, data mart, fan trap, chasm trap, explorable middle. The design is [spec sections 18 and 19](../candidate-semantic-layer.md) and [doc 12](../../docs/12-the-semantic-layer.md).

## What complete asks for

<!-- complete-layer:requirements:start -->
<!-- Drawn from spec/complete-layer/rows by spec/complete-layer/build.py. Change the rows and rerun. -->
| | What a complete layer does | Status | Shown by | Still missing |
|---|---|---|---|---|
| CL1 | A star, a data mart and a key set work together on one question, and match the tall store | built | [`t25_complete_semantic_layer_star_mart_and_key_set_together`](../../kernel/test_semantic_layer.py) |  |
| CL2 | A fan-trap question is answered by a semi-join, each member month counted once (35 where the naive join gives 301) | built | [`t26_fan_trap_answered_by_semi_join`](../../kernel/test_semantic_layer.py) | As a dimension, a one-to-many path is still refused; only the key-set form answers it |
| CL3 | A chasm-trap question is answered at each measure's own grain and stitched ($305,740.87 of claims where the naive join gives $6,000,178.08) | built | [`t27_chasm_trap_answered_at_each_grain`](../../kernel/test_semantic_layer.py) |  |
| CL0 | The layer explains what is going on inside it: receipts (CL4), a page for every object (CL5) and lineage to the origin row (CL6). Without this a layer is incomplete, whatever shapes it holds | partial | [`t29_complete_means_it_explains_itself`](../../kernel/test_semantic_layer.py) | Partial only because key flags have no page yet (CL5) |
| CL4 | Every answer has a receipt of its joints | built | [`t28_the_middle_is_explorable`](../../kernel/test_semantic_layer.py) |  |
| CL5 | Every object has a generated page: fields (meaning, use, caveats, what breaks, pairings, values, where served), and surfaces and marts (their rows, origins, links, witness, which marts use a surface) | partial | [`t29_complete_means_it_explains_itself`](../../kernel/test_semantic_layer.py) | Key flags are rows in the Cedar Valley layer, not kernel entities, so they get no page yet |
| CL6 | One call, trace(entity, attr), walks any value back to every stored version, its origin and approval, its batch, the delivery row it arrived on, the admission receipt, open holds and links | built | [`t29_complete_means_it_explains_itself`](../../kernel/test_semantic_layer.py) |  |
| CL7 | Analysts read the raw middle without waiting on a load, labelled exploration and behind the audience check | built | [`t28_the_middle_is_explorable`](../../kernel/test_semantic_layer.py) | Exploration reads intake by audience level only; per-person row rights (modules/rights) don't yet gate the planner |
| CL8 | A column nobody approved stays readable in the recorded delivery and is promoted later by one approval, with no reload | built | [`test_data_io.py`](../../modules/data-io/test_data_io.py) |  |
| CL9 | Row and column rights per person as rows, with no admin bypass | partial | [`test_rights.py`](../../modules/rights/test_rights.py) | Built as its own module; the planner checks audience levels, not these per-person rows |
| CL10 | Two routes between the same kinds are refused, never broken by length | built | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) |  |
| CL11 | Data mart field boundary covers caller key sets (direct attributes, via() paths and anyattr()), not just measures, dimensions and filters | gap | [`t30_blind_round_a_mart_stitch_trace_breaks`](../../kernel/test_semantic_layer.py) | Round A blind break (antigravity-derpy, seal sha256:acdd6a75e0b51abef6a1619546736899f2064ad1845f3561e72d24bb82b6baa4): Q1c checks measures, dimensions and filters only; keyset via() and anyattr() read unpublished attributes inside a mart |
| CL12 | Stitched ratios (chasm-trap questions) enforce data mart field boundaries, mart scope key flags, unknown-mart refusal and mart_surfaces | gap | [`t30_blind_round_a_mart_stitch_trace_breaks`](../../kernel/test_semantic_layer.py) | Round A blind break (antigravity-derpy, seal sha256:acdd6a75e0b51abef6a1619546736899f2064ad1845f3561e72d24bb82b6baa4): plan() dispatches ratios to stitch() before Q1c, and stitch() drops req['mart'] completely (answering unpublished pmpm, unknown marts, unscoped totals and non-mart surfaces) |
| CL13 | Self-explanation (trace(), object_page(), field_page()) enforces the audience gate and trace(known_at) gates holds by held_at | gap | [`t30_blind_round_a_mart_stitch_trace_breaks`](../../kernel/test_semantic_layer.py) | Round A blind break (antigravity-derpy, seal sha256:acdd6a75e0b51abef6a1619546736899f2064ad1845f3561e72d24bb82b6baa4): trace(), object_page() and field_page() take no audience parameter and expose restricted birth_date/birth_year rows; trace(known_at) leaks holds admitted after known_at |
| CL14 | Exploration reads of intake (explore=True) respect the requested known_at cutoff | gap | [`t30_blind_round_a_mart_stitch_trace_breaks`](../../kernel/test_semantic_layer.py) | Round A blind break (antigravity-derpy, seal sha256:acdd6a75e0b51abef6a1619546736899f2064ad1845f3561e72d24bb82b6baa4): _compile() reads all intake rows with no known_at cutoff, leaking newly staged rows into historical exploration queries |
<!-- complete-layer:requirements:end -->

## Every architecture, and how far it's built

Each one is generated from the tall table and witnessed against it, so adding one means adding a generator and its contract, never changing what an answer means. The gaps are listed on purpose: closing them is how we make sure nobody can call us on it.

<!-- complete-layer:architectures:start -->
<!-- Drawn from spec/complete-layer/rows by spec/complete-layer/build.py. Change the rows and rerun. -->
24 architectures: 17 built, 1 partly built, 6 gaps.

| Architecture | How it fits | Status | Key sets work with it | Shown by | Still missing |
|---|---|---|---|---|---|
| Tall store (S0) | The source of truth; always eligible | built | yes | [`t1_witnesses_and_equivalence`](../../kernel/test_semantic_layer.py) |  |
| Partitioned tall | Tall copies per entity kind | built | yes | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) |  |
| Wide view and materialised wide | Generated from the tall table and witnessed | built | yes | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) |  |
| Star (dated type 2 dimension) | Surrogate keys chosen on a declared anchor date; gaps and conflicts recorded | built | yes | [`t13_generated_star`](../../kernel/test_semantic_layer.py) |  |
| Snowflake | One table per kind chained by keys | built | yes | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) |  |
| One big table | The fact with chosen columns of related kinds | built | yes | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) |  |
| Data mart | Rows: subject, published fields, surfaces, scope key flag | built | yes | [`t25_complete_semantic_layer_star_mart_and_key_set_together`](../../kernel/test_semantic_layer.py) |  |
| Periodic snapshot (entity-month time series) | series_on and series_window rows | built | yes | [`t17_polyglot_contracts_and_staleness`](../../kernel/test_semantic_layer.py) |  |
| Cube (as a rollup) | A witnessed aggregate surface for one additive measure; no cube object | built | no | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) | A rollup has no keys, so it steps aside for a key set and says why |
| Graph of keys | Serves via() paths in key sets | built | yes | [`t16_polyglot_known_bad_builds_fail`](../../kernel/test_semantic_layer.py) |  |
| Inverted index | Serves equality atoms in key sets | built | yes | [`t16_polyglot_known_bad_builds_fail`](../../kernel/test_semantic_layer.py) |  |
| Documents | Nested drill-down per claim chain | built | yes | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) |  |
| Conformed dimensions and drill-across | Stitched ratios on conformed or role-played dimensions | built | yes | [`t18_stitched_ratio`](../../kernel/test_semantic_layer.py) |  |
| Role-playing dimensions | role_play rows | built | yes | [`t18_stitched_ratio`](../../kernel/test_semantic_layer.py) |  |
| Multi-level hierarchies | group_of and parent_value rows | built | yes | [`t23_multi_level_dimensions_are_rows`](../../kernel/test_semantic_layer.py) |  |
| Intake exploration | Raw middle labelled exploration | built | yes | [`t28_the_middle_is_explorable`](../../kernel/test_semantic_layer.py) |  |
| Other tools' models (Tableau, Power BI, Ossie) | Emitters with loss contracts | built | na | [`test_bi_roundtrip.py`](../../kernel/test_bi_roundtrip.py) |  |
| Bridge table (many-to-many with weights) |  | gap | yes |  | A key set filters through many-to-many; allocating a measure across a bridge with weights isn't built, and a many-to-many dimension is refused |
| Accumulating snapshot |  | gap | yes |  | Milestone dates per process (claim received, adjudicated, paid) as one row isn't generated |
| Semi-additive measures |  | gap | yes |  | The additivity code exists; a balance taken at period end (last value in the window) isn't compiled |
| Type 1 and type 3 dimensions |  | partial | yes | [`t15_polyglot_every_architecture_agrees`](../../kernel/test_semantic_layer.py) | Current-only values come from the wide surfaces; a prior-value column (type 3) isn't generated |
| Data vault (hubs, links, satellites) |  | gap | yes |  | The tall store is close to satellites with relationship rows as links; no generator emits hub, link and satellite tables |
| External surface (S5) |  | gap | yes |  | lives_in is read in the model but no surface answers from an outside engine |
| Vector or embedding surface |  | gap | na |  | No embedding surface; would serve similarity atoms in key sets, never an aggregate |
<!-- complete-layer:architectures:end -->

## Change it

To try to break it or close a gap, see [the challenge](CHALLENGE.md).

Edit the rows in [`rows/`](rows/), then run `python spec/complete-layer/build.py`. Run `--check` to confirm that every built or partly built row names a test that exists and that every row short of built says what's missing. To close a gap, add the generator and its test, then mark the row built.
