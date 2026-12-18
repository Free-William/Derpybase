# What if Derpish had started from machine code?

Will (2026-12-18): "In retrospect, I'm wondering if we should have started this by making Derpish include machine code compatibility and worked up from there. Explore an imaginary past where we did that and built up as we interfaced with higher level abstractions, and see if it changes things." And: "the real targets should be languages and things people use today and amazing Snapdragon performance."

Fork `fork:tongue-bottom-up`. Two pieces of evidence in this folder, plus the metal rung's own targets:

1. **A blind bottom-up design** ([`blind-design.md`](blind-design.md)). A fresh agent with no view of Derpish designed the language chips-first (ARM NEON/SVE, AVX-512, GPU, NPU, WebAssembly, Arrow) and guessed what the team would hit in its first three weeks.
2. **Probes** ([`probes.py`](probes.py) → [`probes.csv`](probes.csv)). Each "found early" claim from the blind design, run against today's ladder (the interpreter and the C rung of PR 514).
3. **Today's targets** ([`../metal/modern.py`](../metal/modern.py), from the CPU thread): Rust, WebAssembly in Node, ARM64 NEON and SVE2 under qemu, and DuckDB SQL, each checked row by row. The overflow fix below is written into each one's template rows, and check m6 in [`../metal/test_metal.py`](../metal/test_metal.py) runs it on all of them.

[`compare.csv`](compare.csv) puts the blind word list beside today's words (50 rows).

## The short answer

Both roads meet in the same middle, and they would have got there from opposite sides. Starting from machine code would have caught one class of bug in week one that top-down Derpish only met when it reached the metal this week. Starting top-down caught things the chips never would have asked for. Neither road alone is the better past. The better past is **building from both ends at once**, with the bottom end as a check rather than as the language people speak.

## Where the two meet (the parts both found)

- **Held as a second plane.** The blind design picked a validity bitmap plus a "true" mask (three-valued logic). PR 511 arrived at exactly that from the top: a yes plane and a known plane. Compares with a missing side are unknown in both, and the C rung agrees 20,000 of 20,000 rows, held included (probe B6).
- **Lazy pick.** Blind "pick" = Derpish "either": only the branch chosen must be known.
- **Padding is not held.** The blind design predicted a week-one bug: tail lanes counted as missing. PR 514's C already ANDs every plane with the block's live rows; 130 rows leave 0 stray bits (probe B5).
- **The slow reference is the spec.** The blind design says the scalar version defines meaning and every fast path must match it. That is how Derpish already works: the interpreter is the truth, and every rung is checked against it.
- **15 of 50 words line up one to one**, and 4 more (gather, scatter, hash, byte match) are things Derpish rightly never shows to people.

## What bottom-up would have found earlier

| # | Lesson | What happened when we tried it on today's Derpish |
|---|---|---|
| B1 | Chips wrap an integer add silently | **A real silent-wrong bug, on every back end.** The action roll with big numbers: the C rung agreed with the interpreter on 909 of 2,000 rows, and the other 1,091 gave a confident wrong answer (interpreter "strong hit", C "miss"). Rust and WebAssembly and ARM NEON/SVE2 wrapped the same way (536 wrong of 1,000 each), the 6502's ADC too, and DuckDB stopped with an overflow error. **Fixed here, as rows:** `plus`/`minus` known planes gain `fits_add`/`fits_sub` (`lowering.csv`, `primitives.csv`), and each language says how in its own template row in `backends.csv`: C `__builtin_*_overflow`, Rust `checked_add`, DuckDB works in BIGINT and range-checks into the known column, the 6502 reads the carry. Now 0 wrong on all seven back ends; rows the lane can't hold are held (check m6. With the old rows the C, 6502, Rust, WASM and NEON checks fail; DuckDB, now in BIGINT, happens to match the interpreter but is held at the same lane edge as the rest so all back ends agree). |
| B2 | Narrowing must say so | A value wider than a 32-bit lane crashed the encoder (`OverflowError`). Now it is held like a missing value. |
| B3 | ARM divide by zero returns 0 | Derpish's `divided by` already holds it in the words. It has no lowering row yet; when it gets one, known must include "divisor is not 0". |
| B4 | Float totals depend on adding order | `divided by` returns a float. Adding 100,000 rates in order, pairwise (like a vector tree) and in 16 lanes gave **3 different totals**. Latent today; it bites the day `add up` is vectorized. Fix to choose: rates as fixed-point with a scale row and a named rounding rule, or an exact sum. |
| - | Rounding is a named rule, not a default | Already on Derpish's own gap list (`share out` needs "round down" as a building block). Bottom-up makes it day-one. |
| - | Running totals and "previous row" | Missing in Derpish. The blind design uses one prefix sum for business days, rank, running totals and change from last period. |
| - | `keep` with a held pile | Blind `keep` has three outputs: kept, dropped and held. Today's `keep` needs `held when` to keep held rows visible. |
| - | "Ignoring held", with the count said out loud | A good High word: the readback always says "(3 rows held, ignored)". |
| - | Joins that hold no-match and many-match; tie rules on `in order of` and `newest of` | Missing or unsaid today. |

## What top-down found that bottom-up would likely have missed

- **Six kinds of unsure** (missing, cannot judge, disagree, readings, late fix, worked out). A bit-plane carries only known or not, and the blind design's best was one reason code per row. Today the planes drop the kind on the way down too (probe B8). The fix is a sparse third plane only for blocks with a held row. Bottom-up would probably never have grown the kinds, because the chip never asks.
- **The voice.** Round-trip English, Pip and the tiny kaiju, scopes, terms, Dialect packs, intent rather than command. The blind design admits its bottom third (move along, tally into, widen) is "useless to non-programmers and confusing to tiny models" and must be hidden later. Derpish never had to hide anything.
- **Policies chosen for people and engines, not chips.** `is one of` with a missing value answers "no", on purpose, so SQLite and Python agree (PR 493). Bottom-up would have held it, which is purer but would break cross-engine parity.
- **Business rules as rows.** R-ALLOC-DAY's exact cent rule, member months, calendar spans. The blind design had to invent allocation late, and picked a different tie rule (largest remainder; Derpish hands leftover cents out earliest first). Both always sum exactly.

## Snapdragon and today's chips

- Snapdragon X's Oryon cores have NEON (128-bit) and "a lack of SVE or SVE2" ([Chips and Cheese on Oryon's LLVM patches](https://old.chipsandcheese.com/2024/05/15/qualcomms-oryon-llvm-patches/)). The newest Oryon generation (Snapdragon 8 Elite Gen 5) adds SME ([TechInsights](https://www.techinsights.com/ko/node/61041)). So for Snapdragon, **NEON is the target**, and the known plane lives in ordinary vector lanes because NEON has no mask registers. That is the blind design's "floor target" point.
- With the fix, the NEON and SVE2 builds still agree 20,000 of 20,000 rows for each program under qemu (`../metal/modern.csv`). qemu proves the answers, not the speed; a timed run on a real Snapdragon is bounty M1.
- **The cost of honesty:** the overflow check makes the action roll about 1.5x slower in C on x86 (1.3 to 1.9 ms per million rows on one core, so still around half a billion rows a second), and the C64 goes from 4,897 to 3,518 rows a second. A wrong answer is never cheaper.

## What it changes, if anything

1. **Fold in now (done in this fork):** overflow and narrowing are held at every rung and in every language. All checks pass: Derpish 234/234, metal 32/32 (C, 6502, Rust, WASM, NEON, SVE2, DuckDB), bit-planes 60,000/60,000.
2. **A two-ended rule (proposal for Will):** every new core word gets a lowering row and passes the fixed-lane checks (m1-m6: C, NEON, WASM, Rust, DuckDB) when it is added, not months later. That is the cheap way to have had the bottom-up past: the chips act as a second reviewer of every word, while people only ever see the top.
3. **New core-word candidates from the bottom:** running total, previous of, a named rounding rule, `keep` with a held pile, ignoring held (High, with the count said), joins that hold no-match and many-match, and tie rules for `in order of` and `newest of`.
4. **Keep the top:** unsure kinds need a third plane on the way down, not a smaller language.

Run: `python findings/bottom-up/probes.py` (numpy, clang) and `python findings/metal/test_metal.py` (m6 = never wraps, on every installed target).
