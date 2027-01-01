# AI extracts

An AI extract is a task-scoped slice of the complete semantic layer, written for a model to read whole. It carries the
meaning a plain schema hides: each table's grain and key, each field's unit and how it adds up, the layer's rules with
their reasons, the safe joins, named key flags as paste-ready semi-joins, what the gate held and why, how to follow any
value back to its feed, file and line, and the actual labels of short-list dimensions. It has a byte budget, so a small
model can read all of it. Values stay in the database: the model writes SQL, we run it, and the gate checks the answer.

Built on Gearwell lite (synthetic robot members of an invented health plan; see
[how we make synthetic data](../../docs/33-how-we-make-synthetic-data.md)).

## One main layer, many projections

The main DERPYBase layer for a context holds everything the AI, Tableau and Power BI extracts for that context would
hold, so none of them constrains it. `extract.py pack` writes it as one tall Parquet file, `out/pack/layer.parquet`
(kind, id, attr, value; the rows' sha256 in the file's key-value metadata), plus one Parquet file per data table.
For Gearwell lite that is 991 layer rows in 17 KB, and 1.25 MB with all the data, so plain Parquet fits and no
`.derp` format is needed yet (kept as a saved fork). [`out/layer-tall.csv`](out/layer-tall.csv) is the same rows, for diffs.

[`rows/projections.csv`](rows/projections.csv) says which pack rows each target reads: the AI extract's sections, a
Tableau data source (caption, role, default aggregation, description, relationships, hierarchies, key flags as sets) and
a Power BI model (TOM columns, summarizeBy, format, relationships, hierarchies, key flags as boolean columns). Rules
and holds have no home in Tableau and only annotations in Power BI; the pack and the AI extract keep them. A test checks
the pack holds every attribute any projection reads and every id an AI extract cites.

## What decides an extract (all rows)

| File | Holds |
|---|---|
| [`rows/recipes.csv`](rows/recipes.csv) | Task recipes: which tables and sections, the byte budget, which sections may never be dropped |
| [`rows/sections.csv`](rows/sections.csv) | The sections S1-S9, what each carries, why, and the order they give way when over budget |
| [`rows/lines.csv`](rows/lines.csv) | One line template per section (and a compact form for fields): the format itself is rows |
| [`rows/rules.csv`](rows/rules.csv) | The layer's rules (R01-R13) with why, and for some a pattern the gate checks SQL against |
| [`rows/rule_examples.csv`](rows/rule_examples.csv) | A known-bad and a known-good SQL for every checked rule |
| [`rows/gate.csv`](rows/gate.csv) | Answer gate checks G1-G5 |
| [`rows/questions.csv`](rows/questions.csv) | 18 questions with the trap each sets and the SQL for its true answer |
| [`rows/arms.csv`](rows/arms.csv) | What each trial arm hands the model: `schema` (tables, columns, 3 sample rows), `extract` (the task's recipe), `full` (the whole layer) |
| [`rows/contract.csv`](rows/contract.csv) | The answer contract: one JSON line per question with sql, answer, cites and refuse |

Field meanings, relations and key flags are read from Gearwell lite's own rows (`data/examples/gearwell/lite/rows/suite`),
not copied; trail and suspects fields are in [`rows/trail_fields.csv`](rows/trail_fields.csv).

## Use it

```sh
pip install duckdb
python modules/ai-extract/extract.py build          # out/extract-<recipe>.md, out/schema.md, out/sizes.csv
python modules/ai-extract/extract.py pack           # the main layer: out/pack/layer.parquet + data Parquet, out/layer-tall.csv
python modules/ai-extract/extract.py truth          # out/truth.csv; seal its sha256 before any model sees a prompt
python modules/ai-extract/extract.py prompts DIR    # one batch prompt per arm
python modules/ai-extract/extract.py score DIR      # DIR/answers-<model>-<arm>.jsonl -> results.csv + summary.csv
python modules/ai-extract/extract.py run DIR --v1 http://localhost:11434/v1 --model qwen3.5:4b   # a local model, one question at a time
python modules/ai-extract/test_extract.py
```

The extracts themselves are in [`out/`](out/): finance 10.8 KB, cohorts 9.9 KB, lineage 10.2 KB (about 2,500 tokens
each, budget 12 KB), the whole layer 23 KB. The schema arm is 6.5 KB.

## Results so far

Claude Haiku and Sonnet answered each arm's 18 questions blind, reading only their prompt file. Truth was sealed first
([`trials/r1/seal.csv`](trials/r1/seal.csv)).

| Run | Model | Schema only | Task extract | Whole layer |
|---|---|---|---|---|
| r1 | Haiku | 12/18 | 17/18 | 17/18 |
| r1 | Sonnet | 13/18 | 17/18 | 17/18 |
| r2 (tuned on r1) | Haiku | | 18/18 | 18/18 |
| r2 (tuned on r1) | Sonnet | | 18/18 | |
| r3 blind, Gemini-written (20 Qs) | Haiku | 10/20 | 20/20 | 20/20 |
| r3 blind, Gemini-written (20 Qs) | Sonnet | 13/20 | 18/20 | 20/20 |

Without the extract, models summed a month that doesn't exist, refused questions the data can answer, counted each
relative pair twice and trusted a column whose label said more than it held. With it, the one r1 miss was matching
`Pneumonia` with `ILIKE`, which also caught `Aspiration pneumonia`. r2 used the same questions after the fixes, so it
shows the fixes work, not that the extract generalizes. Every finding and what changed: [`trials/findings.csv`](trials/findings.csv).

One finding was about our own layer: the suspects table's `gate_holds` counted every gate event, notes included,
under a label that said held lines. A model trusted the label. The meaning row now says what the column holds.

r3 is the honest test: Antigravity (Gemini) wrote 20 questions blind with their own traps and sealed the truth, and
the truth recomputed here matched all 20 values ([`trials/r3/seal.csv`](trials/r3/seal.csv), `--set gemini`). Nothing
was tuned on it. Sonnet's two extract misses were honest refusals: hospital-stay questions were filed under the cohorts
recipe, which has no stays table. Haiku got them right only because the batch prompt also held the finance block, so a
recipe can starve a question, and per-question routing matters (F9). The gate now catches that leak: citations are
checked against the context block each question was asked under, so Haiku's three stays cites are flagged (F12).

Scoring a box run: a server error is kept as a row and never scored. If the file ends on a server error, the questions
after the furthest one reached are "unasked" and counted apart; any other gap is "missing" and counts as wrong, so a
run killed mid-retry shows its untried tail as missing. Rerun to fill it.

Small local models ran the same blind set on BEAST (Codex, one question per request,
[`trials/r3-small`](trials/r3-small/)):

| Model | Schema only | Task extract | Whole layer |
|---|---|---|---|
| gemma4:e2b | 3/20 | 10/20 | 13/20 |
| phi4-mini | 1/20 | 3/20 | 1/20 |
| qwen3.5 4b / 9b | 1 / 0 | 2 / 2 | 2 / 1 |
| qwen3.5 0.8b / 2b | 0 | 0 | 0 |

The extract lifts Gemma a lot. Most Qwen rows are empty because thinking spent the whole 1,200-token budget (F15), so
those scores measure the budget, not the extract. Phi wrote the extract's dashed ids as table names (F16).

The answer gate catches 6 of r1's 14 wrong answers with one false flag, after two checks were added from r1's misses
(G5 empty result, R13 exact labels). Most remaining misses are wrong filters that only the meaning rows prevent.

## Not yet

- A second blind set after deciding F9 (add stays to cohorts, or route each question to a recipe), asked one question per prompt.
- Small local models (Qwen 3.5 at several sizes, Gemma, Phi) and other families' frontier models through `run`.
- The extract logic as Derpish rows beside the Python (U6): the line templates and rules are rows, the joining code is not yet.
- Recipes as context packages, so Savant's router can pick the recipe for a question ([modules/contexts](../contexts/README.md)).
- The Tableau and Power BI writers reading the pack (the mappings are rows; the writers in `modules/bi-*` still read Studio's layer).
- Gearwell lite only; the kernel's own semantic layer (`trace`, `object_page`) could feed the same sections.

Decision forks: `fork:ai-extract-format`, `fork:ai-extract-scope`, `fork:ai-extract-budget`, `fork:layer-pack-format` in [modules/forks](../forks/README.md).
