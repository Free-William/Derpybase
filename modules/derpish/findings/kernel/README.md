# A Derpish Kernel, first fork: the gate as rows

Will (2026-12-18 21:08Z): *"Let's also see if there's a benefit to writing a sort of 'Derpish Kernel' that can itself be perhaps denser than it would as Python code … and/or gain big speed benefits."*

Fork `fork:tongue-kernel` (rows in `modules/forks`). Branch `claude/derpish-kernel`, stacked on the metal ladder (PRs 514, 518, 523).

## What was tried

The reference kernel (`kernel/derpybase_mini.py`) decides every data row's fate in a Python loop: **refuse** the whole unit, **hold** the row with a code, or **admit** it to the store step. This fork moves that decision into rows:

| File | What it is |
|---|---|
| [`gate.csv`](gate.csv) | The decision table: 14 rows, first match wins, each with its outcome, kind, what the store keeps (`as given` or `nothing`), message, rule and why |
| [`facts.csv`](facts.csv) | The 12 facts the gate reads per row, how each is made (parse, join, group, lookup), and the `guarantees` each column promises (`dkernel.check_guarantees`, tested by `test_fact_guarantees.py`) |
| [`steps.csv`](steps.csv) | The gate as a Derpish program: 11 fields and 20 conditions, by hand. The 12 `either` steps that make the chain are written from `gate.csv` (`dkernel.chain_rows`), so the table is the source; the answer names the gate row |
| [`link-parts.csv`](link-parts.csv), [`types.csv`](types.csv) | Lists the kernel kept in code |
| [`dkernel.py`](dkernel.py) | Facts set-wise, the gate on a rung (interpreter, C, DuckDB), and `admit()`: the kernel's admission unit with the gate from rows |
| [`test_dkernel.py`](test_dkernel.py) | The checks below |
| [`bench.py`](bench.py) → [`bench.csv`](bench.csv), [`density.py`](density.py) → [`density.csv`](density.csv) | The measurements |

The Derpish interpreter is the spec. C and DuckDB come from the metal ladder unchanged (`lower.py`, `to_c`, `to_sql`): the gate needed **no new primitive and no new lowering row**. It uses `is`, `is before`, `at least`, `is empty`, `not`, `both` and `either`.

## Does it give the kernel's answer?

Yes, on everything checked (`python3 test_dkernel.py 150`, 25 checks, 0 failed):

- **150 + 150 messy invented batches, two rungs (interpreter and C):** every batch gives the same result as `derpybase_mini.admit` (the same refusal messages, or the same admitted and held counts) and the **same store, holds, outcomes, receipts and admitted-batches tables**, compared by content. About a third of the batches are refused; the rest exercise holds, bulk writes and the kernel's own store step.
- **All rungs agree:** on 3,413 messy rows reaching 9 of the 10 outcome codes (the tenth, an unsupported type, never reaches the data gate: the dictionary refuses it first), C and DuckDB give the interpreter's answer on every row.
- **The rows carry the order:** swapping gate rows 7 and 8 brings back the hostile hunt's GEMINI-HH-03 bug (a conflict hold hiding a wrong type), from rows alone, on the interpreter and in C.
- **9 of 9 gate mutants caught** by the kernel comparison (swapped rows, dropped rows, a changed kind, a changed store form, the interval check moved). The first run missed one (links before reversed spans) because the invented links never carried intervals; the generator now gives them some.
- **Codex's two cases (K2) stay fixed:** a NUL inside a term key, and a row staged by another connection just as the unit takes its lock (below).

What it does **not** cover: batches with dictionary (`term:`) rows, engine holds, retries and identical re-admissions go to the kernel itself, unchanged. This fork lowers the data gate only.

## Blind checks by other families (2026-12-18)

- **K1, blind build (Antigravity / Gemini on DERPY, sealed `f53d5900` before it saw ours):** from the kernel and the core words alone it wrote a 13-row table that gives the same outcome as ours on all 8,192 combinations of its 13 facts, with no ordering bugs. It had two rows ours had pushed elsewhere: links went through a hand-written escape step, and a declared blank was turned into "no value" in Python. **Both are now rows** (`link disagree`, `link part`, `blank explained`), and the new `stores` column says what the store keeps, so no Python decides it.
- **K2, hostile read (Codex on DERPY):** two real defects, both now fixed and tested. (1) SQLite's `substr` stops at a NUL, so `term:x\0y` was read as the key `x`. The fork now strips the prefix in Python. (2) The fork read intake before taking the write lock, so a row staged in between escaped the conflict count. The whole admission now runs under one lock, as the kernel's does.
- **K3, density (Codex on BEAST and on DERPY, who agree):** "4x" depended on what was counted. Counted the same way on both sides, messages included, the decision is about **1.9x smaller** as rows. With fact preparation included, the fork's gate is **about 15% larger** than the Python. The claim below is corrected.

## Is it denser?

The decision is; the whole gate is not, yet. Our own count, code only on both sides (no comments, docstrings or prose columns):

| | Lines or rows | Tokens or words | Bytes |
|---|---:|---:|---:|
| Python kernel: gate loop + `_term` + `_type_ok` + interval checks | 101 lines | 1,044 tokens | 6,895 |
| Derpish rows: `gate.csv` + `steps.csv` + lists | 53 rows | 266 words | 1,278 |
| Python still needed for the facts (parse, join, group) | 63 lines | 1,097 tokens | 4,777 |

That table flatters the rows: a Python string counts as one token, while a CSV cell splits into words. Counted the same way on both sides, messages included (K3), the decision is **about 1.9x smaller** as rows, and every row says its rule and why. Making the facts still takes Python, so **with fact preparation the gate is about 15% larger than the Python one. It isn't smaller overall yet.** The facts are the next step (option `facts-as-words`): the term join is a `look up`, versions is a `count each`, and each type's parse can be a row.

## Is it faster?

The gate yes, by a lot; the whole admission, modestly. One core, invented clean batches (`bench.csv`):

| What | Kernel | Derpish Kernel | |
|---|---:|---:|---:|
| The gate alone, 1M rows, C on ready lanes | — | **363M rows/s** | vs 8.3k rows/s on the interpreter |
| The gate alone, 1M rows, Rust / WebAssembly (V8, as in a browser tab) | — | 330M / 37M rows/s | agreed with the interpreter on all 3,413 messy rows on both |
| Admit, first load, 100k rows (memory or file store) | 32k rows/s | 64-68k rows/s | **2.0-2.1x** |
| Admit, first load, 300k rows | 31k rows/s | 56-58k rows/s | 1.8-1.9x |
| Admit, restating existing keys, 100k-300k rows | 36-38k rows/s | 51-59k rows/s | 1.4-1.6x |

Why only about 2x: once the gate is in C it takes 2-8% of the time. What's left is SQLite's row writes and building the lanes from Python lists (the "store and rest" and "facts" columns). Restatements go through the kernel's own `_write` per row, unchanged, so they gain least. The big gain needs the whole admission to run set-wise in a columnar engine, without Python row lists in between (option `columnar-admit`). That ties straight into Will's first paragraph: moving between languages and storage forms on the fly.

## Verdict

**Keep it as a fork, and go one level deeper on both roads.** As rows the decision is smaller, easier to explain (every outcome carries its rule), provably the same as the kernel on everything checked, and runs on every chip the ladder reaches. It isn't yet a smaller *program* overall, and the end-to-end gain is about 2x, not 10x, because the cost is now in the store, not the decision. Two families checked it blind: one agreed on every combination of facts, the other found two real defects, both fixed. The reference kernel stays the reviewed reference.

Saved options: `keep-python` (status quo), `facts-as-words`, `store-step-as-rows`, `columnar-admit`, `gate-in-the-tab` (run the gate in a person's browser through the in-browser fork's WebAssembly module, PR 539, and show holds before anything is uploaded).

## Next phase (not started)

Will's first paragraph is a full walk of the architecture from the kernel up, to see where the new languages and storage forms help. It waits until the metal PRs (514, 518, 523) have merged and moving between forms works on the fly. This fork is its first data point: the kernel's decision moves cleanly, and its store is now the bottleneck.

## Run it

```
cd modules/derpish/findings/kernel
python3 test_dkernel.py 150   # needs clang, numpy, duckdb, pandas
python3 bench.py --quick      # or without --quick for 300k rows
python3 density.py
```
