# The complete semantic layer

A semantic layer is complete when anyone can see how the data flows and where it came from while asking basically any question that can be turned into math.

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
| CL11 | Explain any single number: for one cell of an answer, the facts behind it, each with its trace | gap |  | Not built; first stab offered in CHALLENGE.md round B |
| CL12 | Ask basically any question that can be turned into math, while seeing how the data flows and where it came from | partial | [`t8_formulas`](../../kernel/test_semantic_layer.py) | The planner takes equality filters only, and sums, distinct counts and stitched ratios; ranges, windows, percentiles and averages over a chosen locality aren't compiled yet |
| CL13 | Explain which values could become possible by changing one selection | gap |  | For each readable value compare governed tall keys under all selections and with only its field cleared. Preserve the selection flag separately. A selected bread with a produce-only filter stays selected and excluded. A different produce item may be an alternative. Never clear rights. |
| CL14 | Remember an explicit interpretation of a search token within a model | gap |  | Store token, chosen field ID, user and model revision after a choice at Q1. Recheck readability and scope before resolving. A saved billing date must not silently select service date in another model or expose a revoked field. |
| CL15 | Declare null matching per lookup key | gap |  | Add a null policy per relationship key. Witness generated lookups against tall matches. By default two absent keys never match. If null matching is explicit, two candidate null rows must trigger a conflict for a scalar lookup. Held keys always stay out. |
<!-- complete-layer:requirements:end -->

## Any question that can be turned into math

The capability test asks for basically any question that can be turned into math. Each kind of question is a row. A new kind passes the same output gate as every other answer, keeps its receipt, and is witnessed against the tall table on the same questions before any faster surface may answer it.

<!-- complete-layer:math:start -->
<!-- Drawn from spec/complete-layer/rows by spec/complete-layer/build.py. Change the rows and rerun. -->
16 kinds of question: 10 built, 6 gaps.

| | Question kind | Example | Status | How as rows | Known-bad case | Shown by |
|---|---|---|---|---|---|---|
| M1 | Set math on key sets | members with a cardiology claim and not a 2024 admission | built | and, or, not compile to INTERSECT, UNION, EXCEPT; lacks is exact where absence is a missing row | not and lacks must agree on the same universe | [`t12_boolean_key_sets`](../../kernel/test_semantic_layer.py) |
| M2 | Ranges and inequalities in key sets | paid_delta < 0 | built | comparison atoms typed by the dictionary, numbers compared as numbers | a number compared as text gives a different count | [`t12_boolean_key_sets`](../../kernel/test_semantic_layer.py) |
| M3 | Ranges and inequalities as answer filters | paid amount where service month is 2024-01 to 2024-03 | built | filter rows carry an operator (=, <, <=, >, >=, between, in) checked against the field's type at Q2; compiled per surface | a text field given a numeric range is refused; between on months must include both ends | [`t30_m3_filters`](../../kernel/test_semantic_layer.py) |
| M4 | Min, max and average | average paid delta per claim version by plan | built | Non-additive min, max and avg over numeric facts on S0. Count only recorded values at the declared fact grain. | a rollup asked for an average of its sums is refused | [`t33_fact_statistics`](../../kernel/test_semantic_layer.py) |
| M5 | Median and percentiles | 90th percentile of paid per claim | built | aggregation percentile with a percentile_of row; non-additive, so only surfaces holding fact rows may serve it | a rollup or a star of pre-summed rows steps aside and says why | [`t33_m5_percentiles`](../../kernel/test_semantic_layer.py) |
| M6 | Running totals and moving windows | running paid by service month | built | window rows on a request: order field, frame (running, last N periods), partition; computed after the governed rows are fixed | a window over a dimension with gaps fills missing periods as blank, not zero | [`t31_m6_windows`](../../kernel/test_semantic_layer.py) |
| M7 | Period over period | paid this month vs the same month last year | built | A month equality filter plus offset {field, lag_months} runs two S0 plans at one cutoff. Retain unmatched groups and flag revised definitions. | a missing prior period is blank, never zero; a change in definition between periods is flagged | [`t34_period_offset`](../../kernel/test_semantic_layer.py) |
| M8 | Semi-additive measures | members on the last day of each month | built | additivity semi_additive with a period_rule row (last, first, average over the period); sums across other dimensions, picks within time | summing a balance across months is refused | [`t34_m8_semi_additive`](../../kernel/test_semantic_layer.py) |
| M9 | Nested aggregates (level of detail) | average of each member's total paid, by plan | built | an inner grain row (fixed on member) answered as its own governed result, then aggregated again; the inner result carries its own receipt | an inner grain finer than the surface holds steps the surface aside | [`t32_m9_nested`](../../kernel/test_semantic_layer.py) |
| M10 | Aggregate locality | average member age across claims counted per member | built | a locality row naming the kind whose distinct rows a measure runs over (as Malloy requires across joins) | a measure crossing a one-to-many path without a locality row is refused | [`t35_m10_locality`](../../kernel/test_semantic_layer.py) |
| M11 | Scoped cell assignments | raise the Q1 forecast for plan A by 10% | gap | Record measure, scenario, member sets, expression and precedence. Apply the rule to governed tall results in the selected cells and record the winning rule. [Microsoft MDX](https://learn.microsoft.com/en-us/analysis-services/multidimensional-models/mdx/managing-scope-and-context-mdx?view=sql-analysis-services-2025) | A forecast of 100 becomes 110. Actuals and plan B stay unchanged. Refuse overlapping overrides without a defined order. | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) |
| M12 | Calculated member lifetime | show a temporary scenario alongside actuals | gap | Bind a named expression to a hierarchy and a query or session. Include the binding and lifetime in the receipt and cache key. [Microsoft MDX](https://learn.microsoft.com/en-us/analysis-services/multidimensional-models/mdx/mdx-calculated-members-building-calculated-members?view=sql-analysis-services-2025) | Two queries define the same scenario name as 90% and 110% of 100. Reusing the first result gives 90 where 110 is due. | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) |
| M13 | Filter policy per metric | city sales as a share of regional sales | gap | Give the denominator a target level and a policy for report filters. Lift the selected city to its region before aggregating tall sales. Always retain audience restrictions. [MicroStrategy](https://www2.strategy.com/producthelp/current/ReportDesigner/WebHelp/Lang_1033/Content/level_metrics_filtering.htm) | For two visible cities with 30 and 70, selecting the first gives 30% of the region. Copying the city filter gives 100%. | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) |
| M14 | Table-based metric transformations | compare promotions with hand-picked trading days | gap | Map each promotion to a set of comparison dates in versioned rows. Use distinct pairs to select governed tall facts per promotion and retain the mapping in the receipt. [MicroStrategy](https://www2.strategy.com/producthelp/Current/ProjectDesignGuide/WebHelp/Lang_1033/Content/Expression_based_versus_table_based_transformation.htm) | If A maps to days 1 and 3 and B to day 3, sales of 10, 20, 30 give A 40 and B 30. A duplicate A to 3 link must leave A at 40. | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) |
| M15 | Remove an outer grouping inside a nested calculation | city share of product sales across regions | gap | Keep a stack of grouping field IDs. Recompute a governed tall denominator dropping only the named outer level, retaining filters. [Malloy ungrouped aggregates](https://docs.malloydata.dev/documentation/language/ungrouped-aggregates) Label the answer visible-only when rights hide part of the denominator, and full only when the reader can see every row of it (as M13 asks). | With outer region and inner product and city, keep product only. Sales of 10 and 30 across regions give the first city 25%. Another product worth 60 must not dilute it to 10%. |  |
| M16 | Grouped variance | dispersion of claim amounts by plan | gap | Declare the population or sample convention on a numeric measure. Witness each group against tall observations before serving merged moments. [ThoughtSpot grouped functions](https://docs.thoughtspot.com/cloud/26.11.0.cl/formula-reference) Accumulate with Decimal and Welford's update, never a raw sum of squares. | Values 2 and 4 give population variance 1 and sample variance 2. One value gives population variance 0 and blank sample variance. |  |
<!-- complete-layer:math:end -->

## Every architecture, and how far it's built

Each one is generated from the tall table and witnessed against it, so adding one means adding a generator and its contract, never changing what an answer means. The gaps are listed on purpose: closing them is how we make sure nobody can call us on it.

<!-- complete-layer:architectures:start -->
<!-- Drawn from spec/complete-layer/rows by spec/complete-layer/build.py. Change the rows and rerun. -->
33 architectures: 19 built, 1 partly built, 13 gaps.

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
| Other tools' models (Tableau, Power BI, Ossie) | Emitters with loss contracts | partial | na | [`test_bi_roundtrip.py`](../../kernel/test_bi_roundtrip.py) | Key flags don't travel yet: emit them as the target's nearest thing (Cube segments, Looker filters) with a loss contract for the algebra |
| Bridge table (many-to-many with weights) |  | gap | yes |  | A key set filters through many-to-many; a one-to-many or many-to-many dimension is still refused. Next: answer it as a multi-valued dimension (each member once per value, totals marked non-additive, as Looker's symmetric aggregates do), then weighted allocation |
| Accumulating snapshot |  | gap | yes |  | Milestone dates per process (claim received, adjudicated, paid) as one row isn't generated |
| Semi-additive measures | additivity semi_additive with a period_rule row (last, first, avg); sums across other dimensions, picks within time | built | yes | [`t34_m8_semi_additive`](../../kernel/test_semantic_layer.py) |  |
| Type 1 and type 3 dimensions | Current-only wide surfaces and a keyed prior/current pair on declared dates (Codex BEAST) | built | yes | [`t29_type3_dimension`](../../kernel/test_semantic_layer.py) |  |
| Data vault (hubs, links, satellites) |  | gap | yes |  | The tall store is close to satellites with relationship rows as links; no generator emits hub, link and satellite tables |
| External surface (S5) |  | gap | yes |  | lives_in is read in the model but no surface answers from an outside engine |
| Vector or embedding surface |  | gap | na |  | No embedding surface; would serve similarity atoms in key sets, never an aggregate |
| Aggregate locality | a locality row on the measure names the kind whose distinct rows it aggregates over across joins | built | yes | [`t35_m10_locality`](../../kernel/test_semantic_layer.py) |  |
| Named path contexts |  | gap | yes |  | Two routes between the same kinds are refused; a named context row (BusinessObjects-style) would let a question pick one, such as billing vs rendering provider |
| Nested answers |  | gap | yes |  | A sub-table per row (each plan with its top providers), as Malloy nests; today documents serve drill-down only |
| Factless coverage and event facts | Generate distinct eligible entity-day keys and matching activity keys from S0 under the same audience and attribute filter. Anti-join for eligible days without activity (Codex BEAST). | gap | yes |  | No coverage-minus-activity generator or witness that catches duplicate events and excludes ineligible days |
| Direct facts at hierarchy parents | Generate a separate self key for facts posted directly to a manager. Roll it up alongside the child keys once. | gap | yes | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) | A manager with 10 direct and 30 from staff must show 40 even when the direct row is hidden. [Microsoft SSAS](https://learn.microsoft.com/en-us/analysis-services/multidimensional-models/parent-child-dimension-attributes?view=sql-analysis-services-2025) |
| Junk dimension | Generate one profile key per observed tuple of low-cardinality transaction flags. Witness each key against the original flags. | gap | yes | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) | Two observed flag pairs (yes, yes) and (no, no) must yield two profiles. A Cartesian product invents two more. [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/junk-dimension/) |
| Type 4 mini-dimension | Keep the member key and a separate profile key on each fact. Resolve the profile from tall history at the event date and knowledge cutoff. | gap | yes | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) | A June risk change must leave the January claim linked to its January risk band. [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-4-mini-dimension/) |
| Step dimension | Generate one row per event with its ordinal and steps remaining within a process. Require a stable event order and evidence of completion. | gap | yes | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) | For three ordered events in a completed session the remaining counts are 2, 1, 0. The latest event of an open session has unknown remaining steps. [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/step-dimension/) |
| Audit dimension | Generate a groupable key for load run, rule version and quality flags from the admission receipt of each fact version. | gap | yes | [`hunt-cases.md`](../../spec/complete-layer/hunt-cases.md) | Two loads of 4 and 6 rows under different rule versions must group as 4 and 6. Attaching the latest version to every row gives 10 in one group. [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/audit-dimension/) |
<!-- complete-layer:architectures:end -->

## Who else comes close

[`rows/comparison.csv`](rows/comparison.csv) compares other layers on the same requirements, each with its source. Nobody found so far has every part. The ideas worth taking from them are rows above: one-cell explanations (CL11), aggregate locality, named path contexts, nested answers, and a multi-valued dimension for the bridge-table row.

## Change it

To try to break it or close a gap, see [the challenge](CHALLENGE.md).

Edit the rows in [`rows/`](rows/), then run `python spec/complete-layer/build.py`. Run `--check` to confirm that every built or partly built row names a test that exists and that every row short of built says what's missing. To close a gap, add the generator and its test, then mark the row built.
