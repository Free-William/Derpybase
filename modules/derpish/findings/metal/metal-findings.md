# Derpish down to the metal: C, three CPU families, and a Commodore 64

Will (2026-12-18): take Derpish down to driver and CPU level, all the way to assembly and below. This fork builds on the bits fork ([`../bits-findings.md`](../bits-findings.md), PR 511), which gave every word a fixed code and lowered words to primitives in [`rows/lowering.csv`](../../rows/lowering.csv). Here those same rows are carried further down, and every rung is checked row by row against the Derpish interpreter, held answers included.

Run `python findings/metal/metal.py`, `python findings/metal/c64.py` and `python findings/metal/test_metal.py`. They need numpy, py65 (a 6502 emulator, BSD licence), gcc and clang.

## The ladder, top to bottom

| Rung | What it is | Where |
|---|---|---|
| Derpish | words and programs, as rows | `rows/words.csv`, `programs.csv`, `steps.csv` |
| Bytecode | each word a fixed code (PR 511) | `findings/bits.py` |
| Primitives | each word written as compare, mask, select, add... | `rows/lowering.csv`, `rows/primitives.csv` |
| Trees | one small tree per step, shared by every back end | `lower.py` |
| C | 64 rows per 64-bit word, plain C with no Derpish in it | `to_c.py`, [`asm/*.c`](asm) |
| Instructions | the same C compiled for x86 (AVX-512), ARM (SVE), RISC-V (V) | [`asm/*.s`](asm), [`isa.csv`](isa.csv) |
| 6502 | the same trees as Commodore 64 machine code, run on an emulator with exact cycle counts | `to_6502.py`, [`asm/*.6502.asm`](asm), [`c64.csv`](c64.csv) |
| Below | drivers, the OS, CPU internals, gates: what each means for Derpish | [`ladder-down.csv`](ladder-down.csv) (37 rows) |

[`instructions.csv`](instructions.csv) says in plain words what the instructions that show up actually do, with their nearest 6502 cousin.

## What it found

- **Every rung agrees with the interpreter.** C: 20,000 of 20,000 rows for each of *is a fair roll* (2,271 held), *action roll* (4,476 held) and *is risky*. 6502: 4,000 of 4,000 for each (443 and 845 held). Held stays held all the way down to an 8-bit CPU from 1975.
- **The rows drive the metal.** The tests copy the rows, change one lowering row (*at least* forgets that its first side can be missing), and both the generated C and the 6502's answers change. Nobody edits the C or the assembly: they are views of the rows.
- **The row check catches real bugs.** The first 6502 try of *is one of* got 3,351 of 4,000 right: it ANDed the differences, which is not the same as "equal to any". The row check caught it at once.
- **The compiler is a rung with its own opinions.** The same C, compiled by gcc and by clang on one laptop core: clang turned the compare-into-bits loops into AVX-512 vector code and ran 5 to 9 times faster; gcc left them as plain 64-bit code. The shape of the C we generate matters as much as the rows.
- **Speed, one laptop core (timings vary by machine, so they stay out of the rows):**
  - Derpish interpreter, row by row: about 20,000 rows a second.
  - Bit-planes in plain Python (PR 511): about 9 to 16 times that.
  - Generated C, clang, AVX-512: about a million rows in 0.7 to 1.1 ms, roughly a billion rows a second, around 50,000 times the interpreter.
  - A Commodore 64 (PAL, 985,248 cycles a second) running the 6502 rung: 5,964 rows a second for *is a fair roll* (165 cycles a row) and 4,897 for *action roll*. Exact, from the cycle count.
  - So a 1982 home computer running Derpish as machine code gets about a third of the speed of a 2026 laptop running it through the Python interpreter, and the same laptop running it as vector machine code is about 150,000 times faster than the C64. The rung you run on matters more than the year of the chip.
- **Bit-planes suit small CPUs too.** On the 6502 one byte holds the yes or known answers for 8 rows, so AND, ORA and EOR do held logic for 8 rows per instruction. The expensive part is the comparisons, one row at a time. That is the same balance as on today's chips, just 64 times narrower.
- **Limits the 6502 makes visible.** One byte holds 0 to 255, and the 6502's compare is unsigned, so negative numbers and bigger values need two bytes and more steps; the rung refuses them rather than guess. And 64 KB is the whole world: the action roll's input for 4,000 rows takes 22,500 bytes, so more rows means streaming them in from disk, which is where drivers come in.

## What it means for Derpish

- `rows/lowering.csv` works as a real compiler IR: two very different back ends (a 2026 vector CPU and a 1975 8-bit one) read the same trees and agree on every row.
- Hardware already has a place for the known plane: AVX-512 mask registers (k0-k7), ARM SVE predicates (p0-p15), RISC-V's v0 mask. A kernel that keeps held rows there end to end is the natural next rung.
- Derpish *count* over a yes plane is one popcount instruction per 64 rows; counting held rows is a popcount of NOT known.
- Branchless *either* means messy data costs the same as tidy data: no branch mispredictions.

## Next

- Lower *keep*, *group* and *each pile* (with the bits fork) so whole programs, not just conditions, reach the metal.
- An intrinsics row per (primitive, instruction family), so the vector form does not depend on the compiler's mood.
- Bounties for the box agents: an ARM run on real hardware, a WebGPU compute rung, a Verilog rung (a Derpish program as a circuit), an eBPF-style verifier for Derpish bytecode, and a roofline measurement (is a billion rows a second limited by memory?).
