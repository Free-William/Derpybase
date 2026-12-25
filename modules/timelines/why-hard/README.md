# Why-hard: the timeline where forced code got asked "why?"

Will (2026-12-25): *"In that other timeline, I imagine when someone had to write code that couldn't be represented in
data derpybase/derpish style the question should immediately have been 'why can't we do that?' or 'Why is this so
hard?'. Which if prioritized may have led to significant design changes and both the languages and hardware we work
with may have ended up being distinctly different."* The point is to retrace that journey step by step, because some
paths only show up once you've walked the steps before them.

This folder builds on the eras in [`../rows/tries.csv`](../rows/tries.csv) (PR 853), the metal ladder and bottom-up
Derpish (PRs 514, 518), the pruned-fork hunt (PR 510), the architecture walk's host reasons (PR 755) and the rule
"data first, code last, never code alone" (PR 1157). It is a tree in [terrain](../../terrain/README.md) (tree
`why-hard`), with its forecasts sealed before the walk.

## How it was walked

1. **Seal first.** 17 eras went into `modules/terrain/rows/nodes.csv` as a trunk (what our timeline did next), each with
   one "why" branch (suppose they asked, and kept asking) and a written forecast of what that branch would turn up.
   The seal (`why-hard`, 107 rows) was committed before any branch was walked.
2. **Walk each branch.** For every era: what code was forced, the "why" question, what changes on the language side
   and on the hardware side, what our timeline actually did, and where DERPYBase is today:
   [`rows/steps.csv`](rows/steps.csv).
3. **Join to measurements.** Each of the walk's 14 host reasons (why code is still code in our repo) belongs to one
   root in [`rows/roots.csv`](rows/roots.csv), and `whyhard.py build` weighs each root by the 21,073 host lines the
   architecture walk measured: [`views/roots.csv`](views/roots.csv).
4. **Name paths, try one.** [`rows/paths.csv`](rows/paths.csv): nine paths, each with a first try and a verdict. A
   path is **late** when it only showed by joining two or more steps (no single era's forecast saw it).
5. **Blind takes.** Codex (BEAST, DERPY) and Antigravity (DERPY) do the same walk blind, sealed before reading ours;
   their rows go in beside ours, credited (P39).

## What the walk found

**Three roots hold 96% of the code that can't be rows yet, and each has an old answer that worked where it was tried.**

| Root | Host lines | Share | The old answer | Where it worked |
|---|---:|---:|---|---|
| The outside world (files, network, clock, chance, processes, databases) | 11,840 | 56.2% | Effects as request and response rows, behind one runner, kept in a log | Unix files and pipes, Plan 9, event sourcing |
| The screen and speaker (page, drawing, sound) | 7,473 | 35.5% | Scene rows and one painter | Sketchpad's display files, retained scene graphs, Groovy's sound rows |
| Text formats (dates, JSON, CSV) | 1,038 | 4.9% | Grammar rows and one driver | yacc and lex |
| Speed (bit tricks, other people's libraries) | 678 | 3.2% | Lower rows to code; keep the code as a cache, checked equal | Microcode, the metal ladder |

**Late finds (only visible by joining steps):**

- **Chips already treat code as a cache.** Today's CPUs decode machine code into micro-operations, cache them and run
  dataflow inside the chip. "Never code alone" asks nothing new of the hardware. What our timeline lacks is the
  row-level source above the code, not a different chip.
- **Effects as rows would make every run replayable.** That is the same thing the determinism ledger (P65) keeps
  asking for, so the biggest root and an existing need meet in one change.
- **Decision tables, truth tables, FPGA lookup tables and bitmap indexes are one object.** The 1962 decision table
  faded because nobody could check a big table by hand; a machine now checks every combination in a second.
- **Hidden guarantees between facts.** Folding the gate back into a decision table only gave its 13 rows once one
  guarantee was written down: a blank value counts as fitting its type and as being on the list. That rule lived
  only inside the facts code. It's exactly the kind of dependency a later fix trips over.

## The try: one table, four machines (path P4, two levels)

[`tries/lut/`](tries/lut/): the kernel gate ([`gate.csv`](../../derpish/findings/kernel/gate.csv), 13 rows, first
match wins) on four machines, every one generated from the rows.

| Machine | Result |
|---|---|
| Derpish interpreter (the spec) | Every one of the 2,048 combinations of the gate's 11 yes/no inputs, written to `lut.csv` |
| Lookup in numpy | 16,000 messy invented rows: 0 differ from the interpreter (under 10 ms against about 2 s for the interpreter and 23 ms for the C chain with its lane packing; a note, not a claim) |
| Decision table (Y / N / -) | Folding the lookup back gives exactly 13 rules, one per gate row, in gate order (`table.csv`); it expands back to the lookup exactly |
| C | A 2,048-byte table; all keys agree |
| Verilog | The folded table as one `casez` and the raw lookup as a `case`; Yosys proves them equal on every key (a planted wrong outcome is caught). 21 four-input FPGA lookup tables from the folded form, 52 from the raw lookup |

What it adds: a readable decision-table view of any first-match chain, a lookup back end that needs no chain, and a
new row type, [`implied.csv`](tries/lut/implied.csv), for what facts guarantee about each other (checked on the data:
70 distinct input combinations seen, none breaks it). The Verilog is proved, not simulated on a board.

`hw.py` needs Yosys (`pip install yowasp-yosys`); CI runs `test_whyhard.py` (rows checks, planted breaks, and the
lookup against the interpreter) without it.

## Every untranslatable piece is a gap

Will (12-25): *"if anything can't be translated into Derpish, architecture, and data then we need to up our game!"*
So nothing rests as code: [`rows/gaps.csv`](rows/gaps.csv) has one row per host reason saying what Derpish, the
architecture or the data still lacks to take it over, and which path closes it. Check W7 fails if a host reason has
no gap row. All 15 are open today.

## Paths worth trying next

| Path | Verdict | First try |
|---|---|---|
| P1 Effects as rows, with a replay log | try (biggest payoff) | One small module script: its files, clock and chance through one runner; replay the log, check outputs match byte for byte |
| P5 Fact guarantees as rows | try (small) | Every fact column declares what it guarantees; checked on data; checkers use it |
| P3 Grammar rows and one reader | try | Dates and CSV quoting as grammar rows, checked against today's parsers on the calendar fuzz |
| P2 Scene rows and one painter | try (large) | One Studio tile as scene rows through a generic painter |
| P6 Held as a tag in the lane | hunt | Held sentinel in the lane against the separate held plane, C and WASM |
| P7 A loadable instruction table | hunt | Can the bytecode VM read lowering.csv at run time? |
| P8 Code is already a cache | framing | None: it supports U6 |
| P9 Compute next to the rows | parked | Cost model only |

## Files

| File | What it is |
|---|---|
| `rows/steps.csv`, `rows/roots.csv`, `rows/paths.csv`, `rows/gaps.csv` | The walk, the roots, the paths, the open gaps |
| `whyhard.py` | `build` writes `views/roots.csv`; `check` runs W1-W7 (every host reason has one root; steps are tree nodes; late paths cite two or more steps; tried paths cite evidence; roots point at steps and paths; every step names both sides; every host reason has a gap row) |
| `test_whyhard.py` | The checks, one planted break per check, and the lookup try |
| `tries/lut/` | `lut.py` (lookup, fold, batches), `hw.py` (C, Verilog, Yosys), their outputs |

Also: five new pruned-fork rows (WH1-WH5 in `modules/pruned/rows/prunings.csv`), the decision fork
`fork:why-hard-first-try`, and the tree's walks and finds in `modules/terrain/rows/`.
