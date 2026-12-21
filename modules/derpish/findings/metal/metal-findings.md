# Derpish down to the metal: today's languages and chips

Will (2026-12-18): take Derpish down to driver and CPU level, all the way to assembly and below; then (18:55Z) "the real targets should be languages and things people use today and amazing snapdragon performance". This fork builds on the bits fork ([`../bits-findings.md`](../bits-findings.md), PR 511), which lowered every word to primitives in [`rows/lowering.csv`](../../rows/lowering.csv). Here those rows act as a compiler IR with several back ends, and every one is checked row by row against the Derpish interpreter, held answers included.

Run `python findings/metal/test_metal.py` (all checks), `python findings/metal/modern.py` (today's targets), `python findings/metal/metal.py` (C and the instruction counts) and `python findings/metal/c64.py` (the 6502 teaching rung).

## The rungs

| Target | How it is made | Checked | Where people meet it |
|---|---|---|---|
| C (x86 AVX-512) | `to_lang.py` + the `c` rows of [`backends.csv`](backends.csv) | 60,000/60,000 rows | every PC and server |
| Rust | the same walker + the `rust` rows | 60,000/60,000 | browsers, data engines (Polars, DataFusion) |
| WebAssembly + SIMD | the C, compiled by clang to wasm32 with 128-bit SIMD, run by Node's V8 | 60,000/60,000 | any browser tab, phone or laptop |
| ARM64 + NEON | the C, cross-compiled for ARMv8.2, run under qemu | 60,000/60,000 | every Snapdragon, Apple M, Raspberry Pi |
| ARM64 + SVE2 | the C for ARMv9 + SVE2, run under qemu `-cpu max` | 60,000/60,000 | Snapdragon X2 Elite (Oryon gen 3) |
| DuckDB SQL | `to_sql.py`: one statement, *known* as its own column | 60,000/60,000 | local analytics, notebooks, browsers |
| 6502 (teaching rung) | `to_6502.py` on the py65 emulator | 12,000/12,000 | the Commodore 64: Will's bit-hacking origin story, kept as a teaching rung only |

Per-target results are in [`modern.csv`](modern.csv), [`metal.csv`](metal.csv), [`isa.csv`](isa.csv) and [`c64.csv`](c64.csv); every generated program is in [`asm/`](asm). [`ladder-down.csv`](ladder-down.csv) has 46 research rows, from interpreters to gates, now including Snapdragon's CPU, GPU and NPU, WebAssembly, Rust, DuckDB and Apple M.

## What it found

- **Every target agrees with the interpreter** on every row of *is a fair roll* (2,271 held of 20,000), *action roll* (4,476 held) and *is risky*.
- **Languages are rows too.** C and Rust come from the same walker and differ only in their rows of `backends.csv` (37 and 38 templates). Adding Go, Swift, Kotlin or Zig means adding rows, not code.
- **The rows drive the code.** Change one lowering row and the generated code and its answers change (test m3).
- **Speed per million rows, one core of this cloud machine** (varies by machine, so not in the rows):

  | Program | C (clang) | Rust | WebAssembly in V8 | DuckDB |
  |---|---|---|---|---|
  | is a fair roll | 0.9 ms | 0.9 ms | 7.9 ms | 58 ms |
  | action roll | 1.3 ms | 2.0 ms | 5.8 ms | 16 ms |
  | is risky | 0.3 ms | 0.6 ms | 2.6 ms | 5 ms |

  Rust matches C. WebAssembly in a browser engine runs 125 to 400 million rows a second. DuckDB runs 17 to 200 million rows a second from SQL a person can read. The Derpish interpreter does about 20,000.
- **The compiler is a rung with its own opinions.** clang turns our compare-into-bits loops into AVX-512 code and runs 5 to 9 times faster than gcc, which leaves them scalar.
- **ARM is ready.** The NEON build is 49 to 65% vector instructions. The SVE2 build compiles and agrees too. Speeds on real Snapdragon hardware are a box bounty, because qemu proves answers, not speed.
- **Held stays held in SQL.** Each step gets its own *known* column, so SQL's NULL rules never decide an answer. That's the gap the B34 and B35 reviews kept finding in SQLite.

## The 6502 teaching rung (origin story)

The same trees also become Commodore 64 machine code: 12,000/12,000 rows agree, at 5,964 rows a second for *is a fair roll* on a PAL C64. One byte holds 8 rows of a plane, so AND/ORA/EOR do held logic 8 rows at a time. It stays as a teaching rung; no further work goes into it.

- **Sums never wrap** (from the bottom-up fork, [`../bottom-up/bottom-up-findings.md`](../bottom-up/bottom-up-findings.md), check m6): `plus` and `minus` are held when the answer leaves the lane, on every back end, through a `fits` template row per language. Before, big-number action rolls gave confident wrong answers in C, Rust, WASM, NEON/SVE2 and on the 6502, and DuckDB stopped with an overflow error. The check costs about 1.5x in C and takes the C64 action roll from 4,897 to 3,518 rows a second.

## Next

- An intrinsics row per primitive and CPU family (AVX-512, NEON, SVE2), so speed doesn't hang on the compiler noticing.
- Real Snapdragon numbers: Windows on ARM (X Elite: NEON; X2 Elite: SVE2) and an Android phone.
- A WebGPU rung for the Adreno GPU, and a fit test for the Hexagon NPU (likely better for Pip and the small models than for row logic).
- Lower *keep*, *group* and *each pile* with the Derpish thread, so whole programs reach the metal.

## The primitives as Derpish's own foundation (Will, 2026-12-18 19:32Z)

Will: "let Derpish be naturally compatible with the basic primitives so it contains the foundations needed to
finish the process while not forcing every language's specific way of handling those in."

- `rows/primitives.csv` now has 33 primitives, each with what it does, the instructions it maps to on today's chips,
  and its **held rule**: when it must say "can't work this out" instead of answering. New per-row primitives:
  mul, fits_mul, div, fits_div, max, cmp_lt, blank, day_year, day_month, day_quarter, day_week. New pile
  primitives, which are rows only for now: popcount, compress, sum, group_count, group_sum, sort_perm,
  first_index, gather.
- **Languages hold only their own idioms.** Each language says each primitive in one `p_<primitive>` row of
  `backends.csv`. C uses `__builtin_mul_overflow`, Rust uses `checked_mul`, and DuckDB uses BIGINT plus a range
  check. `to_lang.py` and `to_sql.py` no longer name any primitive. DuckDB moved into rows too, with 19 rows.
- **12 more words lowered:** times, divided by, later of, earlier of, is before, day before, is empty, month of,
  quarter of, year of, week of and always. Days are whole numbers since 1970, so the calendar is plain arithmetic
  every chip can vectorise. Each lowering row has a `gives` column (day, month, ...) so answers read back in the
  interpreter's own form.
- **Checked on six targets** (C, Rust, WebAssembly, ARM NEON, ARM SVE2, DuckDB). Nine workbench programs ran on
  4,000 invented bills with the edges on purpose: zero and negative members, products past 32 bits, days from
  1900 to 2100, and blank notes. Results are in `workbench/results.csv`: **zero wrong answers anywhere**. Every
  date and text word agrees on 4,000 of 4,000 rows.
- **A real limit, said out loud:** the rate program (cost per member) agrees on 2,664 of 4,000 rows. The rest are
  either held by the interpreter or held by the chips at a lane edge: 1,043 are fractions (2.5) and 293 are
  products past 32 bits. Next is a fraction lane (fork option `fraction-lane`).
- **Both ends:** take `fits_mul` out of the times row and C starts giving wrong answers (check m7).
- The 6502 rung takes none of the new primitives. It is a teaching rung only, so it says "not on this rung"
  instead of guessing.
- **Pile words on the chips** (`piles.py`, `workbench/piles.csv`). A pile program is a maker (keep, each or
  group) over a per-row program, followed by a reducer (count, add up or count each). The per-row program runs as
  one kernel. The pile primitives (popcount, sum, group_count) run as one tally per pile and key, from an `r_tally`
  row per language: C, Rust and DuckDB. Each lowering row's lanes column decides which plane feeds the tally.
  - **Results:** 400 piles of 10 invented bills, checked on C, Rust and DuckDB. Every pile agrees with the
    interpreter, held piles included. Check m8 changes keep's lanes row and C counts something else.
  - **Held group keys (PR 738).** C, Rust and DuckDB count known keys in the tally. The host sends only
    undecided rows back through the original group program, merges equal keys and puts holds last in input order.
    On the 4,000 bills above, 224 rows needed replay across 173 piles. Replaying those piles in full would
    have sent 1,730 rows through the interpreter. Treating every unknown as one missing key would lose separate
    reasons. Check m8 covers both repeated and distinct holds across a 64-row mask boundary.
  - **Limits:** group keys get dense codes on the host, the way a column store's dictionary works. The WASM and
    ARM runners don't pass piles yet.
- **Interpreter changes coming in PR 524**, from the Derpish thread's adoption of words proposed here: larger of,
  both, any of, out of and look up.
  - Keep drops held rows ("missing counts as no"). Done after PR 525 landed: the keep row's known is now all,
    and the tally reads that row and skips held rows instead of holding the pile (count on time: 0 held of 400).
  - Date words will hold instead of raising, so bits.interpreter's AttributeError catch can go.
- **PR 524's words on the chips:** larger of (max), both (AND), any of (OR) and out of (div). Zero wrong
  answers on all six targets. Look up waits on a gather pile runner.
  - **Both and any of follow their own rule.** In 164 and 205 of 4,000 rows, a known no (for both) or a known
    yes (for any of) decides the answer even though the other side is missing. The interpreter holds those
    rows instead, because "is before" raises on a missing day, so the whole program is held before "both" ever
    sees a held side. `workbench.own_rule` recomputes each side on its own and confirms every one of those rows.
    Fix for the interpreter: compare words should hold on a missing side the way the date words now do. Sent
    to the Derpish thread.
  - **Out of keeps whole shares exact.** A share like 3/4 is held at the lane edge until the fraction lane
    exists.

## Hardening the translations (2026-12-18, Will: "make sure ... it's nice and hardened")

- **Fuzz across every back end** (`fuzz.py SEED N`, check m9). Random programs over every word that has a lowering
  row, on edge values: the 32-bit lane edges and 46341 (its square passes the edge), 1969-12-31/1970-01-01, leap
  days and 2100-02-28, blank, whitespace-only, ideographic space, zero-width space, café, 日本語, 🐸, שלום. Each
  program runs on C, Rust, WASM, ARM64 NEON and SVE2, and DuckDB, row by row against the interpreter. A held answer
  counts only when the trace shows a lane edge. Failures land as rows in fuzz/failures.csv.
- **What it found** (all fixed): Rust can't call methods on a bare constant (new `const` template rows); `is` treated
  a missing value as a value (new *missing* plane `m_i`, separate from held, so missing is missing is yes, as the
  interpreter says); DuckDB overflowed on a product of products inside a held row (step values are now masked by
  their known plane); and five interpreter gaps sent to the Derpish thread (compare words raised, out of with
  nothing, not of held, is of held, out of on a whole float), all fixed in PR 525.
- **Result**: against PR 525's interpreter, seeds 2 and 7-17 give 0 bad rows (2,640 program x back-end runs).
- **Measured natively** (`native.py`, CI job `native`): the C kernels built for the machine they run on, checked
  and timed, on GitHub's x86 runner and its real ARM64 runner. Devices as rows in devices.csv; Snapdragon stays an
  untested row (Will: no chasing beyond the list).
- **Determinism contract** (contracts.csv, contract.py, check m10). Hashes: murmur3's fmix32 on the value as a
  number, text as FNV-1a over code points, no seed, never on bytes in memory (so byte order can't enter) and never
  on local dictionary codes; blank hashes as the empty text; held has no hash. Sort: numbers ascending, text by
  code point (no locale collation), ties stable, held last. Python, C, Rust and DuckDB agree on every case; a
  one-digit change to C's hash row is caught. coverage.csv lists what each check covers and its gaps.
