# The Derpish fork of our repo

Will (2026-12-20 22:18Z): "we should probably try making a Derpish fork of our repo and see if we can break it. Plus
that would be a fun flex! Especially if we could also make it CUDA or chip code." This branch is that fork: every
plain Python function in the repo that can be said in Derpish now runs as Derpish rows, the repo's own tests are run
against it, and one of the translated programs goes down to every chip back end we have.

## How it works

| file | what it does |
|---|---|
| `py2derp.py` | Says one Python function in Derpish (program and step rows), or says plainly why it can't yet. |
| `rows/py_words.csv`, `rows/preview_words.csv` | Which Python piece becomes which word. The preview words stand in for the 13 core words of the walk (says, text, part of, is missing...) plus inline literal forms, for this fork only; the Derpish thread owns the real ones. |
| `make_fork.py plan` / `apply` | Translates every module-level function (2,749) and writes `pack/` (the rows), `out/said.csv`, `out/refusals.csv`. `apply` puts `@_dfork.said(...)` over each said function. |
| `dfork.py` | The switch. A said function runs as Derpish; the Python original runs beside it as a shadow, and any disagreement is written as a row (`out/breaks-<round>.csv`). Real calls are kept as test inputs. |
| `run_tests.py`, `compare.py` | Runs the 77 test files that reach the said functions, before and after, and sorts each break by its cause (`rows/causes.csv`). |
| `chips.py` | Takes the fork's own `lace()` rows down the metal ladder and checks every answer against the interpreter and the original Python. |
| `breaks.csv` | Every break found, its cause, its fix and whether it is fixed. |

## Results (2026-12-20)

**Said in Derpish:** 190 of 2,749 module-level functions (267 programs, 2,395 steps, from 903 Python lines), in 94
files. 12 needed only today's core words; 178 also need preview words. The rest are refused with a reason
(`out/refusals.csv`). The top reasons are text and list methods (598), statements such as with and try (305), calls
outside Derpish (267), and functions with no inputs (241). The walk's line-by-line estimate (rows 57%) overstates what can
be said whole function by whole function today. That gap is the next word list.

**Trying to break it:** 71 of the 77 test files pass on the plain repo (6 need a browser or a desktop). With the
fork switched on:

| round | broken | what broke | fixed by |
|---|---:|---|---|
| 1 | 32 of 71 | `%` meant fill-in-the-blanks, not remainder; `a or b` gave yes/no, not a value | two translator rules |
| 2 | 8 of 71 | tuples came back as lists (484 shadow disagreements in 12 functions) | 'fixed list of' keeps the tuple kind |
| 3 | 4 of 71 | packaging only: two import guards caught the new import, and two tests copy code out of the repo without the interpreter | open, see `breaks.csv` 5-6 |

In round 3 the tests called 145 of the 190 said functions (29,377 calls kept). The shadow run found **no wrong answer**:
Derpish and Python agreed on every call. The 45 functions no test reaches are the first targets for the blind round.

**The flex (chips.py):** `lace()` is gearwell's LACE readmission score (`data/examples/gearwell/score.py`). The
translator turned its 4 lines of Python into 17 rows. Those same rows ran on 20,000 inputs: every LACE input a stay can
have, plus random rows past the edges, 2% of them with a field missing.

| back end | agrees with Derpish | agrees with the Python | time |
|---|---:|---:|---|
| C (clang -O3, this machine) | 20,000 | 19,931 | 2.6 ms per million rows |
| Rust | 20,000 | 19,931 | |
| WASM (V8) | 20,000 | 19,931 | |
| ARM64 NEON, ARM64 SVE2 (qemu) | 20,000 | 19,931 | |
| DuckDB SQL | 20,000 | 19,931 | |
| CUDA source, run on the CPU | 20,000 | 19,931 | GPU run: BEAST |

The other 69 rows are stays with no acute flag. Python quietly scores those as not acute (None counts as false), while
Derpish holds them (held, not guessed). Whether a missing flag should hold is a question for the LACE rule (`breaks.csv`
8). `gpu/` has the sources for the boxes: `lace-row.cu` for BEAST's RTX 5060, `lace-row.unified.cu` (managed memory: the
CPU and the GPU share one set of buffers, so nothing is copied) for DERPY via hipify, the three WGSL layouts for DERPY's
RDNA 3 (all pass `naga` validation), and the inputs with Python's answers.

## Rerun

    python make_fork.py plan && python make_fork.py apply        # on a fork branch only
    python run_tests.py --label before (on the plain tree) ... --label roundN --passed before (on the fork)
    python compare.py roundN
    python chips.py                                               # needs clang, rustc, node, qemu-aarch64, duckdb
