# Would the usual tools have caught these?

This page takes 18 problems the team caught in its own work and asks a narrow question about each: if a team had the same problem in its own data stack, would one of the leading tools tell them? Each catch links to its record in this repository. Each verdict about another tool rests on that tool's own documentation, linked in [`tools.csv`](tools.csv). The rows are in [`catches.csv`](catches.csv).

## The tools, and why these seven

The aim was to pick the strongest tool in each lane, not the easiest to beat.

| Tool | Lane | Why this one |
|---|---|---|
| dbt (Core and Cloud) | transform and test | The most used way to build and test warehouse models, with data tests, unit tests, model contracts and the MetricFlow semantic layer |
| Informatica IDMC | enterprise data quality | The long-standing enterprise choice for quality rules, profiling and scorecards |
| Monte Carlo | data observability | Watches tables for changes that nobody wrote a test for |
| Power BI and Fabric | BI with a semantic model | The most widely used BI tool |
| Tableau with Data Management | BI | Relationships compute aggregates correctly by default; Catalog adds quality warnings |
| SAP BusinessObjects | BI with a semantic layer | The original business semantic layer, which has handled loops and SQL traps for decades |
| Looker | BI with a semantic layer | Modelling first; symmetric aggregates stop double counting across joins |

## How a verdict is given

- **Built in:** the tool flags the problem with nobody writing a check for it.
- **If someone writes it:** the tool can catch it, but only after a person suspects this exact problem and writes or configures the test, rule or monitor.
- **No built-in way:** nothing in the tool looks for this kind of failure.

## The count

| | dbt | Informatica | Monte Carlo | Power BI | Tableau | BusinessObjects | Looker |
|---|---:|---:|---:|---:|---:|---:|---:|
| Built in | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| If someone writes it | 9 | 9 | 4 | 8 | 2 | 2 | 9 |
| No built-in way | 8 | 8 | 13 | 9 | 15 | 15 | 8 |

Each tool flags 1 of the 18 by itself: the impossible date. Any typed database refuses that date before these tools see it, and the team's kernel only stored it because it kept dates as SQLite text. That one is a catch the industry solved long ago.

For 7 of the 18, none of the seven tools has any built-in way to look. The other 10 can be caught, but only by someone who already suspects the exact problem.

## The 18 catches

| # | What was caught | Kind of failure | dbt | Informatica | Monte Carlo | Power BI | Tableau | BusinessObjects | Looker |
|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| K01 | `1` and `1.0` were one key in Python and two keys in the generated SQL, so a loan closed in one engine and not the other ([record](../../evidence/reviews/2026-12-24-pr1065-review-codex-beast.md)) | two engines disagree on what counts as the same key | if written | if written | — | if written | — | — | if written |
| K02 | A temporary table `STRASSE` could shadow `straße` ([record](../../evidence/reviews/2026-12-24-pr1065-review-codex-beast.md)) | case folding makes two names collide | if written | if written | — | if written | — | — | if written |
| K03 | `valid_to` was inclusive in the kernel and exclusive in the semantic layer, so the boundary day gave two answers ([record](../../evidence/hostile-2026-12-13/2026-12-13-hostile-claims-claude.csv)) | two layers disagree on a date boundary | if written | if written | — | if written | — | — | if written |
| K04 | A held (suppressed) June value changed a yearly count from 95 people to 94 ([record](../../evidence/reviews/2026-12-22-c48-q13-held-codex-beast.md)) | a missing value read as zero | if written | if written | if written | if written | — | — | if written |
| K05 | A cumulative meter reading of -1 alone made the code say overdue ([record](../../evidence/reviews/2026-12-23-b35-meter-codex-derpy.md)) | a value of the right type that can't happen | if written | if written | if written | if written | — | — | if written |
| K06 | A due date before the checkout date was accepted ([record](../../evidence/reviews/2026-12-23-b35-due-order-codex-beast.md)) | fields out of order within a row | if written | if written | if written | if written | — | — | if written |
| K07 | The time check matched only the pattern, so 2026-99-99T99:99Z was stored and every later real write was refused as backdated ([record](../../modules/history/rows/nope.csv)) | an impossible date accepted | built in | built in | built in | built in | built in | built in | built in |
| K08 | Generated claims were numbered in no fixed order, so the data changed with the thread count; it surfaced as a cents mismatch between Tableau and the answer key ([record](../../modules/derpish/findings/browser/scale/h2h/test_h2h.py)) | the same build gives different data on different runs | — | — | — | — | — | — | — |
| K09 | A group membership still waiting for approval granted capabilities and columns ([record](../../modules/rights/test_rights.py)) | a permission takes effect before it is approved | — | — | — | — | — | — | — |
| K10 | 14 rights bypasses where an unclear rule fell open instead of closed ([record](../../modules/rights/test_rights.py)) | an unclear security rule defaults to allow | — | — | — | if written | if written | if written | if written |
| K11 | Five places where what a dashboard tile drew differed from the data under it ([record](../../modules/derpish/findings/browser/tile_check.js)) | the chart shows something other than the data | — | — | — | — | — | — | — |
| K12 | The Power BI export passed its test while dropping colour and the second measure, because the test compared two CSVs, not the charts ([record](../../modules/history/rows/nope.csv)) | a test passes while the thing people see is wrong | — | — | — | — | — | — | — |
| K13 | Unapproved fields, and fields with no sensitivity set, resolved inside governed queries ([record](../../kernel/test_semantic_layer.py)) | an uncertified field used in a governed answer | if written | if written | — | if written | if written | if written | if written |
| K14 | Checks that could not fail: a script that always exited 0, pass patterns that matched 'no' inside 'know', and 19 of 19 passing tests behind a false READY ([record](../../evidence/reviews/2026-12-24-pr1053-recheck-codex-beast.md)) | a check that can't fail | — | — | — | — | — | — | — |
| K15 | The team's own benchmark harness had a median that leaned in DERPYBase's favour ([record](../../modules/timelines/BI.md)) | a benchmark flatters its author | — | — | — | — | — | — | — |
| K16 | Eleven claims on the evidence page contradicted the repository's own records ([record](../../EVIDENCE.md)) | docs drift from the records | if written | if written | — | — | — | — | — |
| K17 | 13 of 68 compiled programs gave wrong answers on every compiled target, from one front-end bug ([record](../../evidence/audits/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.md)) | the same program gives different answers on different engines | — | — | — | — | — | — | — |
| K18 | A rollup must answer the tall table's witness questions before it may serve, so a stale or wrong rollup is refused ([record](../../kernel/semantic_layer.py)) | a rollup disagrees with the detail | if written | if written | if written | — | — | — | if written |

Notes on each row are in the `notes` column of [`catches.csv`](catches.csv). Two are worth reading here:

- **K09, a permission that works before it is approved.** These tools have no pending state for a grant: a grant is live once saved. Power BI's documentation also says row-level security [does not apply](https://learn.microsoft.com/en-us/power-bi/service-admin-rls) to workspace Admins, Members or Contributors.
- **K11, a chart that shows something other than the data.** No tool checks drawn marks against the data under them. Power BI [documents](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-data-points) reducing many visuals to 3,500 points by default, and in the team's zoom test it showed 3,500 of 12,669 points *(private log)*.

## What the real runs showed

On 25 December, Codex on the team's two machines built a small planted case for each of the 18 catches. It ran each case through the tools the team could get: dbt Core with DuckDB (`1.12.8` / DuckDB `2.0.1` for K01–K09; `1.9.8` / `dbt-duckdb 1.9.6` / DuckDB `2.0.1` for K10–K18), Great Expectations (`1.25.0` for K01–K09; `1.5.11` for K10–K18, standing in for the rule-and-monitor lane) and Tableau's Hyper engine (`0.0.27579` for K01–K09; `0.0.21200` for K10–K18). Antigravity then reproduced all 54 runs in fresh containers. The rows are in [`results.csv`](results.csv), and [the replay guide](REPLAY.md) lists both environments (K01–K09 and [K10–K18](derpy/README.md)).

- **Out of the box, Tableau's Hyper API accepted 17 of the 18 planted cases without a word and rejected 1 (K07) during timestamp conversion.** dbt Core with DuckDB created 18 of the 18 models/views cleanly during `dbt run`/`dbt build` (K07 was a view, so `dbt run` reported `PASS=9 ERROR=0`) and rejected 1 (K07) on read when `dbt test` evaluated the timestamp. Great Expectations accepted 18 of the 18 batches out of the box (K07 arrived as text, 0 rejected without expectations) until a format expectation was added. (The "built in" score on K07 above reflects typed warehouse ingestion refusing an impossible date at load time, whereas the replay sent K07 through a SQLite-style text batch and an unevaluated view.)
- **With a check written by hand for the exact problem, each tool caught its case.** That includes rows marked "no built-in way" above. A hand-written comparison against a known answer catches anything, once someone already knows the answer. The verdicts above are about whether the tool would tell a team that doesn't know yet.
- **108 rows are unrun, each with its reason.** Informatica, Monte Carlo, BusinessObjects and Looker need a licence or a provisioned service the team doesn't have. Tableau Desktop and Power BI Desktop need a person-driven desktop session. None of these rows is guessed.

## Where the best of them are ahead

A fair comparison has to say where these tools beat this project. Each of these is a real lead, not a courtesy.

- **Double counting across joins.** Looker's [symmetric aggregates](https://docs.cloud.google.com/looker/docs/best-practices/understanding-symmetric-aggregates), Tableau's [relationships](https://help.tableau.com/current/pro/desktop/en-us/datasource_multitable_analysis_overview.htm) and dbt MetricFlow's [refusal of fan-out joins](https://docs.getdbt.com/docs/build/join-logic) handle this for the user. BusinessObjects [finds loops automatically](https://learning.sap.com/courses/sap-businessobjects-information-design-tool/identifying-a-chasm-trap_bbb315ee-edce-494b-a41b-b381fd7f80a7) and proposes contexts. This project's planner guards it with witness questions instead, which has had far less use.
- **Changes nobody predicted.** Monte Carlo watches freshness, volume and schema [out of the box](https://montecarlo.ai/platform/data-quality). This project has no anomaly monitoring of that kind.
- **Typed storage.** Real warehouses refuse malformed values at the door (K07 above).
- **Raw engine speed.** Tableau's Hyper engine answered an aggregated question in about 3 ms where Studio took about 30 ms ([EVIDENCE.md](../../EVIDENCE.md#scale-what-was-measured-and-why-it-holds)).
- **Years in production.** These tools run with many writers, large teams and audited deployments. This project has none of that yet.

## What this comparison does not show

- The 18 were picked to cover different kinds of failure, each with a record in this repository. They are not every catch the team has made.
- Most of these catches came from reviews by another AI model family, under the team's rules, not from a product feature. The fair reading is "a team using tool X would not have been told", not "tool X is broken".
- Many of the catches are bugs in this project's own young code. Mature products have already shed bugs like them, and their own test suites aren't visible here.
- "If someone writes it" is generous. In practice, a check gets written after the problem has hurt someone once.
- Most verdicts were made by reading each tool's documentation. Only dbt, Great Expectations and Hyper were run on the 18 cases. A row can be moved by anyone who shows a built-in feature that catches it.
- The December 25 replay fixtures are synthetic probes, not proofs of engine defects: K01 compares text `'1'='1.0'` against numeric `1==1.0`, K02 compares SQL's raw `COUNT(DISTINCT)` (2, no collision) against Python `.casefold()` (1), and K10–K18 supply pre-computed `actual`/`repaired` columns (for instance K15 uses a deliberate lower-middle query rather than DuckDB's native `median()`). See [the replay guide](REPLAY.md) for the exact scope of each probe.
