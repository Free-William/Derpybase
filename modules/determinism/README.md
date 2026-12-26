# What AI work can be made deterministic

Will (2026-12-23): a big "what can we make deterministic" run against everything we're having AIs do, including hunting for "each has a gap" situations.

This module is the answer as rows, so it can be rerun and extended instead of re-argued. The ledger itself is [LEDGER.md](LEDGER.md), drawn from the rows.

## The verdicts

- **rows**: rows plus deterministic code (or a Derpish program) do the whole job. No model in the loop.
- **core**: a deterministic core does most of the job, and a model works only at an edge we can name: loose wording coming in, a gloss going out, a taste call. Every model output then passes a deterministic check.
- **ai**: stays AI, because the variety, judgment or voice is the point (blind rounds, voices, estimates). Guardrails only: seals, scoring, checklists.

## What "each has a gap" means here

Two or more options, each missing something different, so no single one is enough: three judges that each disagree on different elements, Derpish targets that each cover different programs, Tableau and Power BI each failing a different move, local models that are good at voice but not plans. Each case says what each option misses and what closes it: a deterministic **check**, a **combination**, or a **route** that sends each kind of work to the option that handles it. The run also found two flavours beyond models and tools: gaps between the legs of one pipeline (the writer drops what the back-reader needs, because the reader sees names only) and gaps between machines (a suite that passes in the cloud and fails on a Windows box).

## Files

| File | What it holds |
|---|---|
| `rows/tasks.csv` | one row per recurring AI task: who does it now, verdict, the deterministic part, the AI edge, why, what already exists (paths, checked), next step, evidence and how sure |
| `rows/gaps.csv` | the "each has a gap" cases |
| `rows/wins.csv` | candidate wins, scored saves x confidence / effort |
| `rows/runcheck.csv` | which meaning categories a run on fixture rows can score (for win W02) |
| `rows/verdicts.csv`, `rows/kinds.csv`, `rows/checks.csv` | the vocabularies and the checks DT1-DT8 |
| `out/measures.csv` | the claims this module can re-measure, written by `measure` |

```
python modules/determinism/determinism.py check      # DT1-DT8
python modules/determinism/determinism.py build      # check, then draw LEDGER.md
python modules/determinism/determinism.py measure    # Derpish target coverage + run-checkable share of meaning points
python modules/determinism/determinism.py add "task" # an empty task row (rule P65)
```

## How sure each row is

`evidence_kind` says it: **observed** rows were checked in the repository in this run (paths exist, `compile.py coverage`, the guards and scorers named); **memory** rows come from the team's working notes and weren't re-measured; **inferred** rows are reasoning nobody has measured; **blind** rows come from another family's sealed take, credited. The checks refuse an observed row without evidence and any `have` path that isn't in the repository.

## Options weighed for this run

- Ledger as rows with a checker and one drawn view (chosen): rerunnable, every claim pointing at a file or a note.
- A one-off report doc: faster to write, but it would go stale and can't be checked.
- Building the top wins straight away: saved for the box families (P61), each win row names a first step and a suggested first stab.

Codex DERPY, Codex BEAST and Antigravity DERPY answered the same question blind, sealed before reading this branch (`rows/blind.csv`, side by side at the top of the ledger, P39). The synthesis added 9 task rows and 8 gap rows that came only from them, strengthened others with their evidence, flipped bus routing from core to rows (all three called it rows), and kept their one disagreement (Codex DERPY keeps meaning judging AI) in the evidence column. Rows from them carry `evidence_kind` blind.

### W12 — current kernel counts

The kernel workflow captures successful witness, mutation and semantic-layer summaries.
From the repository root, run `python3 modules/determinism/counts.py SUITE_LOG MUTATION_LOG SEMANTIC_LOG`
with those three logs to refresh `rows/counts.csv` and the command examples in the kernel README.
Running without arguments renders the document from the checked-in CSV alone.
Whenever the kernel README changes, run `python3 team/project/build_project.py` and then
`python3 team/project/build_project.py --check`. Include the regenerated blind reviewer brief
and project manifest so readers can verify the new README against its recorded digest.
After staging new files and rebuilding the project, run `python3 tools/regen_bundles.py`
and verify with `sha256sum --quiet -c PUBLISHED-FILES.sha256`. Include both bundles and the manifest.
The workflow fails on a changed CSV or README. Failed, missing or duplicate summaries and
surviving mutations cannot refresh the counts. Dated release reports remain historical.
