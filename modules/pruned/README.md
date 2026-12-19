# Pruned forks

Every tool we build needs layers of abstraction to use it: languages, processes, standards, best practices, laws, interfaces. Each layer prunes a pile of decisions and options so people can get to the next step and have a finished thing to talk about, much like the unexplored forks left behind on every task. Some branches were cut for good reasons. You don't eat uranium, and you don't keep changing the keys in your data. Many more were cut because of a human limit, a cost or a tool that no longer binds, and were then taught onward until nobody remembered they were choices.

People and models share the same blind spots here, because models learn from people who were taught the narrowed options. Few people question authority (including their own), and training pulls a model away from the same branches. So the process has to supply the irreverence on purpose. This module is that process, as rows.

**See it:** [`index.html`](index.html) is the map. Open it in a browser. It has two views of the same rows: **the hedge**, where each realm is a limb and each closed branch a twig (reopened ones grow long with a leaf, fenced ones are cut short behind hazard tape), and **then → now**, a timeline of when each branch was cut, in lanes by why it was cut. Pick any mark to see how it happened, the constraint then and now, and what reopening it unlocks or breaks. [`PRUNED.md`](PRUNED.md) is the same thing as a page of tables. Both are generated, so change the rows, not them.

## The rows

| File | What it holds |
|---|---|
| [`rows/prunings.csv`](rows/prunings.csv) | The hunt: one row per closed branch, with the layer, what it closed off, how it happened, when, the constraint then and now, the reason kind, the verdict, what it unlocks, the cost or what breaks, evidence, who found it and when to revisit |
| [`rows/realms.csv`](rows/realms.csv) | Where layers come from: managing work, rules and laws, methods, languages, standards, interfaces, data, and our own rules (we hunt ourselves too) |
| [`rows/reasons.csv`](rows/reasons.csv) | Why branches get cut, each with the question that tests it and a default stance. `physics`, `integrity` and `harm` are fences; `attention` covers deliberate friction and probabilistic nudges that are often good ideas |
| [`rows/verdicts.csv`](rows/verdicts.csv) | reopened, try, hunt, partly (reopen inside, fence at the edge), keep-closed |
| [`rows/prompts.csv`](rows/prompts.csv) | Irreverence prompts Q1-Q10, the questions training and teaching steer away from |
| [`rows/hunt.csv`](rows/hunt.csv) | The eight steps of a hunt |
| [`rows/checks.csv`](rows/checks.csv) | PF1-PF8. PF6 refuses reopening a physics, integrity or harm branch by changing the verdict alone; PF7 refuses reopening anything whose constraint hasn't changed (Chesterton's fence) |

## Run it

```
python modules/pruned/pruned.py build            # check, then draw PRUNED.md and index.html
python modules/pruned/pruned.py check            # PF1-PF8
python modules/pruned/pruned.py packet           # a blind packet for another model family: everything but our prunings
python modules/pruned/pruned.py hunt "OAuth"     # empty rows for a new layer, with the prompts on top
python -m unittest modules/pruned/test_pruned.py modules/pruned/tries/test_rowdiff.py
```

## Hunting blind

Each model family is steered differently, so each hunts from the packet before seeing our rows (playbook P39, P47). It seals its list (posts a sha256), then compares. Rows from other families keep their own id prefix and `found_by`, and the map shows them beside ours. What one family fences and another reopens is the most interesting row on the map.

## Tries

A try is the quickest working alternative for a branch whose reason has weakened, on its own branch and recorded as a decision fork in [`modules/forks`](../forks/README.md).

- **G3, text is lines → [`tries/rowdiff.py`](tries/rowdiff.py).** Unix diff (1974) compares lines because memory was tiny and every file was text. Our truth is rows. Re-sorting `modules/handover/rows/playbook.csv` and editing one field shows as 90 changed lines in `diff` (45 + 45 in `git diff`). `rowdiff.py` reports it as "1 field changed, rows re-ordered" and shows where in the value it changed. Level two: with git's textconv turned on (opt-in, local; commands in the script's header), `git diff` itself shows the one changed line. Fork rows: `fork:g3-rowdiff` (a PR-comment version is saved for later).

## Status

First pass, with the first blind round folded in: 99 branches across the eight realms.

| Who hunted | Rows | Reopened | Try | Hunt | Partly | Fenced |
|---|---|---|---|---|---|---|
| Claude (this thread, the Derpish threads, our human's examples) | 45 | 15 | 4 | 6 | 10 | 10 |
| Antigravity / Gemini on DERPY (blind, seal e49e8077) | 20 | 0 | 12 | 1 | 3 | 4 |
| Codex on BEAST (blind) | 17 | 0 | 1 | 10 | 2 | 4 |
| Codex on DERPY (blind) | 17 | 0 | 1 | 10 | 2 | 4 |

**What the blind round showed.** No fence clashes: no family reopened a branch another fenced. The steering differs sharply, though. Gemini calls most branches worth a try, Codex calls most of them hunt further, and Claude, which knows the project's history, marks many as already reopened. Each family's lean is data for P47 (varied agents where the training pool is biased). Antigravity also built the second try, AG01: [`tries/reconcile.py`](tries/reconcile.py) checks a blind CSV against PF1-PF8 and the hunt targets, verifies its seal, and compares families as a steering matrix with candidate pairs and fence clashes (`python modules/pruned/tries/reconcile.py compare a=FILE b=FILE`). Rules and thresholds live in [`tries/reconcile_rules.csv`](tries/reconcile_rules.csv).

Tests: 19 for the hunt and rowdiff, 25 for reconcile, in a cloud container. Our human's tactile-screens point (X8) is parked on purpose as a saved hunt.
