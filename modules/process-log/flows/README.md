# Process flowcharts as rows

Will (2026-12-30): run the Derpish break approach on our ordinary flowcharts and process documents too, to find gaps in how we document things and good process that never made it into code.

Each box of a process chart becomes a row that says what a drawing never does:

- **who does it** (`doer`);
- **how free it is** (`freedom`): `fixed` (one way), `any_way` (the outcome is fixed and checkable, the method is free) or `judgment` (a named person or role decides). This is Will's reading of Derpish breaks carried over: a clumsy result means either a missing step or a freedom nobody stated;
- **what holds it** (`level`, `enforced_by`): `checked` (code or a row check fails when the box is skipped), `recorded` (a record is kept, nothing checks it), `ask` (another agent is asked), `reminder` (a gate prints it) or `none`;
- **what it reads and writes** (`rows/io.csv`), so a record nobody reads shows up.

The drawing is then generated from the rows, with every box coloured by what holds it ([`views/report.md`](views/report.md)), and `flows.py check` fails if a chart drawn in a document (a mermaid block) and its rows disagree. A chart that can tell you which of its boxes are only habit, and that goes red when someone redraws it without changing the process, is the part no diagram tool gave us.

## Reviews and reproduction coverage

In `rows/reviews.csv` keep one row per item, scope and reader. Use the same SHA length in both columns. Record the requested revision in head. Set next_owner to the replacement reader while waiting, or the person who acts on a result. On a fold update head only for affected scopes. Keep reviewed_head and the original verdict until rechecked. The report marks a mismatch stale.

For F1 use pending, approved or changes. For F2 use pending until the reader replies, unassessed when they did not check the claim, or reproduced or contrary for a completed check. Enter reviewed_head for every decision on code. Only current reproductions and contrary results enter the assessed denominator. Run `python flows.py build` and `python flows.py check`. The ledger is maintained by contributors and does not query the hosting service.

## The rows

| File | What |
|---|---|
| [`rows/flows.csv`](rows/flows.csv) | One row per process, with its source document and why it is here. |
| [`rows/steps.csv`](rows/steps.csv) | The boxes: kind, label (as drawn), doer, freedom, level, enforced_by pointers (`rule:`, `rows:path#id`, `file:`, `run:`, `ask:`) and evidence. |
| [`rows/edges.csv`](rows/edges.csv) | The arrows, with their conditions. |
| [`rows/io.csv`](rows/io.csv) | What each box reads and writes; `ext:` marks an input from outside the flow, `out:` a real output. |
| [`rows/lints.csv`](rows/lints.csv) | The structural lints, each a SQL query with what it catches and why. They run on DuckDB when it is installed and on Python's SQLite otherwise; the test checks both agree. |
| [`rows/lenses.csv`](rows/lenses.csv) | Break lenses for people and agents: follow one real item, the doer is away, two doers disagree, remove a box, draw it blind from the doc, draw it from the code, trace every number, fixed or free, what the drawing could never say. |
| [`rows/audit-slips.csv`](rows/audit-slips.csv) | Each finding from three outside audits (12-24 enterprise break-it, 12-26 blind read, 12-26 hostile audits), classed as `knew_missed` (a rule, requirement or check already covered it), `didnt_know` (nothing did), `not_a_slip` (documented, misread, roadmap) or `duplicate`, with a theme. Ids only; the finding texts stay in the team folder. |
| [`rows/takes.csv`](rows/takes.csv) | Each other family's own blind classing of outside-audit findings (Antigravity, Codex on BEAST, Codex on DERPY), ids and classes only. The report shows each family's counts beside ours and, where the findings overlap, how often they agree (P39). |
| [`rows/findings.csv`](rows/findings.csv) | What the break rounds found, each with evidence, a label (observed or inferred) and the next step. |

## Run it

    python modules/process-log/flows/flows.py lints        # lint hits, one per line
    python modules/process-log/flows/flows.py mermaid F1   # one flow, coloured by what holds each box
    python modules/process-log/flows/flows.py build        # rebuild views/
    python modules/process-log/flows/flows.py check        # rows valid, pointers resolve, drawings match, views fresh
    python -m unittest modules/process-log/flows/test_flows.py

Each lint has a planted break in the test that it must catch, and a clean flow it must pass.

## Adding a flow

Add a `flows.csv` row, then its boxes, arrows and reads and writes. For a mermaid chart, use the chart's own box ids and labels (`<br/>` becomes ` // `) so the drift check can compare them. Fill `level` honestly from what you can find in the repository, and put the pointer in `enforced_by`; `check` resolves every pointer and says whether a `run:` command is actually named by a CI workflow. Then `build`, and add what the lints and lenses turn up to `findings.csv`.

## What is code and what is rows

The lints are rows. The code loads the rows, resolves pointers against the files, parses mermaid and renders the views; none of that decides what counts as a gap.

For F5, append the finding identifier, reason and evidence to `rows/kept-findings.csv` and rebuild the report.
For each safety-stop in deadends, record its date, family and model in ../rows/safety-stops.csv.
Copy run into setting and branch into task_kind so the check can match separate incidents. Preserve the original flag and packet location when available.
