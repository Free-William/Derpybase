# Derpish as binary: bytecode, bit-planes and a ladder down to machine code

Will (2026-12-18): can Derpish be written in binary, with AND/OR working on clean blocks? And can the computational logic be split up, so there is a natural road from Derpish down to machine-level code? This fork tries both and keeps the rows as the only source. Run it with `python findings/bits.py`; the numbers are in [`bits.csv`](bits.csv).

## The ladder

| Rung | What it is | Where |
|---|---|---|
| Derpish | the words and programs, as rows | `rows/words.csv`, `programs.csv`, `steps.csv` |
| Bytecode | each word a fixed code (its row in `words.csv`, which only grows), each program packed as bytes | `pack_program` / `unpack_program` |
| Primitives | each word lowered to a few lane and mask operations: load, present, add, compare, member, select, and, or, invert | [`rows/lowering.csv`](../rows/lowering.csv) |
| Bits and vectors | one small kernel per primitive, and the vector instruction it stands for (vpcmpgtd, vpblendvb, vpand...) | [`rows/primitives.csv`](../rows/primitives.csv), `kernels()` |

Every rung is rows you can read. The evaluator reads the lowering rows: change a row and the bits change with it.

## What it found

- **Bytecode:** all 99 programs, across core and 8 Dialect packs, pack to bytes and read back to exactly the same step rows. They take 7,888 bytes against 22,339 for the same rows as CSV (35%).
- **Two bit-planes:** every condition carries a *yes* plane and a *known* plane, like the validity bitmap in Apache Arrow. AND, OR, NOT and Derpish's lazy *either* become bitwise operations, and a missing value stays held. Nothing silently turns it into yes or no, which is the SQLite gap the B34 and B35 reviews kept finding.
  - 20,000 random dice rolls, about 5% of values missing, tested with *is a fair roll*: 20,000 of 20,000 agree with the interpreter, including all 2,271 held rows.
  - The same test with the full *action roll* (15 steps, cap, strong, weak, miss): 20,000 of 20,000 agree, including 4,476 held rows.
  - 20,000 places tested with *is risky*: 20,000 of 20,000 agree under the "missing counts as no" policy. The planes also keep the 946 rows whose "no" came from a missing place, which row-by-row code throws away.
- **Speed:** on one laptop core in plain Python (int bitsets, no numpy or SIMD), the planes ran about 9 to 16 times faster than calling the interpreter row by row. Timings vary by machine, so they stay out of the rows. A real vector kernel per primitive is the next rung.

## Verdict and next steps

The ladder works, and it stays a compiled view of the rows. Next steps:
- Lower the rest of the core words: keep, group and each pile become a mask plus a group-id lane.
- Run the same planes over the 88 cross-engine cases and the B35 SQLite blank cases.
- Try numpy or Arrow kernels, so the primitive rows point at real SIMD.
- Try rule and situation matching in the consult brief as bitmaps over fixed blocks.
