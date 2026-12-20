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
| CUDA, device memory and unified (`.cu`, `.unified.cu`), the files themselves run on the CPU | 20,000 | 19,931 | GPU run: BEAST |
| HIP, device, unified and pinned (`.hip.cpp`, `.unified.hip.cpp`, `.pinned.hip.cpp`), run on the CPU | 20,000 | 19,931 | GPU run: DERPY |

The other 69 rows are stays with no acute flag. Python quietly scores those as not acute (None counts as false), while
Derpish holds them (held, not guessed). Whether a missing flag should hold is a question for the LACE rule (`breaks.csv`
8). `gpu/` has the sources for the boxes. Each CUDA and HIP file comes from one row of `rows/gpu_dialects.csv` (the
dialect's spellings for allocate, copy, wait and launch, plus a memory mode), so HIP is CUDA with different words, and a
new dialect or memory mode is a row. Before a box compiles a file, the file itself is compiled here as plain C through a
small shim and run on the CPU. CUDA is for BEAST's RTX 5060. HIP is for DERPY's Radeon 8060S (gfx1151): AMD's ROCm
7.2.1 lists the Ryzen AI Max+ 395 on Windows 11 and, with Adrenalin 26.2.2, on WSL; its own matrix only promises
PyTorch on Windows, so hipcc on that chip is the box's test. The unified and pinned modes are the APU point: the CPU and
the GPU work in the same buffers, so nothing is copied. If HIP won't build there, the three WGSL layouts (all pass
`naga` validation) run the same rows through WebGPU, which sits on Vulkan or DirectX on that machine.

## Rerun

    python make_fork.py plan && python make_fork.py apply        # on a fork branch only
    python run_tests.py --label before (on the plain tree) ... --label roundN --passed before (on the fork)
    python compare.py roundN
    python chips.py                                               # needs clang, rustc, node, qemu-aarch64, duckdb
