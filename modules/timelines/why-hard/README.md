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
3. **Join to measurements.** Each of the walk's 15 host reasons (why code is still code in our repo) belongs to one
   root in [`rows/roots.csv`](rows/roots.csv), and `whyhard.py build` weighs each root by the 21,073 host lines the
   architecture walk measured: [`views/roots.csv`](views/roots.csv).
4. **Name paths, try one.** [`rows/paths.csv`](rows/paths.csv): twelve paths (9 from the original walk plus 3 from the
   curation lens), each with a first try and a verdict. A
   path is **late** when it only showed by joining two or more steps (no single era's forecast saw it).
5. **Blind takes.** Codex (BEAST, DERPY) and Antigravity (DERPY) do the same walk blind, sealed before reading ours;
   their rows go in beside ours, credited (P39).

## What the walk found

**Three roots hold 96.6% of the code that can't be rows yet (world 56.2%, screen and speaker 35.5%, text formats 4.9%), and each has an old answer that worked where it was tried.**

| Root | Host lines | Share | The old answer | Where it worked |
|---|---:|---:|---|---|
| The outside world (files, network, clock, chance, processes, databases) | 11,840 | 56.2% | Effects as request and response rows, behind one runner, kept in a log | Unix files and pipes, Plan 9, event sourcing |
| The screen and speaker (page, drawing, sound) | 7,473 | 35.5% | Scene rows and one painter | Sketchpad's display files, retained scene graphs, Groovy's sound rows |
| Text formats (dates, JSON, CSV) | 1,038 | 4.9% | Grammar rows and one driver | yacc and lex |
| Speed (bit tricks, other people's libraries) | 678 | 3.2% | Lower rows to code; keep the code as a cache, checked equal | Microcode, the metal ladder |

**Late finds (only visible by joining steps):**

- **Chips already keep a derived copy and run from it.** Today's CPUs decode machine code into micro-operations,
  cache those and run dataflow inside the chip. There the machine code is the source and the micro-ops are the cache.
  The parallel is the shape, not the layer: keeping a derived copy checked against its source is something hardware
  already does, so "never code alone" needs no new chip. What we lack is a curated source above the code.
- **Effects as rows would make every run replayable.** That is the same thing the determinism ledger (P65) keeps
  asking for, so the biggest root and an existing need meet in one change.
- **Decision tables, truth tables, FPGA lookup tables and bitmap indexes are one object.** The 1962 decision table
  faded because nobody could check a big table by hand; a machine now checks every combination in a second.
- **Hidden guarantees between facts.** Folding the gate back into a decision table only gave its shortest form (one
  rule per gate row, two for a row that means either of two facts) once one guarantee was written down: a blank value
  counts as fitting its type and as being on the list. That rule lived
  only inside the facts code. It's exactly the kind of dependency a later fix trips over.

## The try: one table, four machines (path P4, two levels)

[`tries/lut/`](tries/lut/): the kernel gate ([`gate.csv`](../../derpish/findings/kernel/gate.csv), 14 rows, first
match wins) on four machines, every one generated from the rows.

| Machine | Result |
|---|---|
| Derpish interpreter (the spec) | Every one of the 4,096 combinations of the gate's 12 yes/no inputs, written to `lut.csv` (2,176 of them can't come from the facts) |
| Lookup in numpy | 4,801 messy invented rows: 0 differ from the interpreter (under 5 ms against about 0.75 s for the interpreter and 8 ms for the C chain with its lane packing; a note, not a claim) |
| Decision table (Y / N / -) | Folding the lookup back gives 16 rules covering the 14 gate rows in gate order (`table.csv`); it expands back to the lookup exactly. (Kernel v0.3.8 split the reversed-period hold: link parts keep it first, data rows check it after the dictionary and type.) Rows 3 and 10 take two rules each: since kernel v0.3.7, "disagree" means two versions of one key *or* an overlapping period, and a Y/N/- line can only say *and* |
| C | A 4,096-byte table; all keys agree |
| Verilog | The folded table as one `casez` and the raw lookup as a `case`; Yosys proves them equal on every key (a planted wrong outcome is caught). 34 four-input FPGA lookup tables from the folded form, 43 from the raw lookup (kernel v0.3.8) |

What it adds: a readable decision-table view of any first-match chain, a lookup back end that needs no chain, and a
new row type, [`implied.csv`](tries/lut/implied.csv), for what facts guarantee about each other (checked on the data:
92 distinct input combinations seen, none breaks it). The Verilog is proved, not simulated on a board.

`hw.py` needs Yosys (`pip install yowasp-yosys`); CI runs `test_whyhard.py` (rows checks, planted breaks, and the
lookup against the interpreter) without it.

## Every untranslatable piece is a gap

Will (12-25): *"if anything can't be translated into Derpish, architecture, and data then we need to up our game!"*
So nothing rests as code: [`rows/gaps.csv`](rows/gaps.csv) has one row per host reason saying what Derpish, the
architecture or the data still lacks to take it over, and which path closes it. Check W7 fails if a host reason has
no gap row. All 15 are open today.

## A second lens: a curation-first perspective

Will (2026-12-25 21:04Z) named this lens *"a curation-first perspective"*. It began (12:10Z) as a thought experiment
about the timeline where curation won, and the point carried over: *"If we had done the extra work on the beginning
then this all would've been done and done well years ago."* A curation-first perspective asks of every choice whether
it keeps meaning, provenance and correctness true over time. It covers the universal architecture and the
information-management processes too (12:13Z). Read that way, everything we've built is an early answer, and this part
lists what we haven't covered yet.

**We're not replacing code.** Will (12:25Z): *"we're curating the building blocks so that any code we need always has
what it needs and newer code concepts aren't held back by older requirements."* That is why the twin rule keeps code
beside its rows rather than banning it: the curated rows are the building blocks, and any code (today's Python, next
decade's language, a chip back end) is built from them and checked against them.
**Not just code: every document.** Will (21:02Z): *"it's not JUST code, it's any sort of document that contains
process or data that someone might need to look up or reference later. Code is just a form of documentation."* So
a curation-first perspective curates documents, and code is one kind among them: process docs, READMEs and specs, evidence
and claims, decisions made in chat or review, memory notes, data files, spreadsheets and dashboards, tickets and PRs,
and the team folder. [`rows/documents.csv`](rows/documents.csv) lists each kind with what curation-first keeps for it and
which standards cover it, and six document standards (D1-D6) join the list. Today the twin check covers 124 process
docs out of 1,404 tracked markdown files (recorded in `rows/documents.csv` on 2026-12-25), and nothing outside the repo
is registered or rechecked.

It's a second terrain tree (its id stays `curation-won`; the same 17 eras plus 7 where curation won or lost without code: version
control, catalogs, temporal databases, Wikipedia, git, provenance standards, git for data), sealed before the walk.

| File | What it is |
|---|---|
| [`rows/curation_steps.csv`](rows/curation_steps.csv) | At each of 24 steps, what a field that put curation first (meaning, provenance and correctness kept true over time) would have chosen, and whether that differs from "make it data" |
| [`rows/lens.csv`](rows/lens.csv) | The 15 gap rows and the paths, explained by each lens, with both rankings |
| [`rows/ours.csv`](rows/ours.csv) | What we're actually changing, and which lens explains each change |
| [`rows/responsible.csv`](rows/responsible.csv) | What a curation-first Derpish, kernel, hardware, architecture, processes and documents would have that ours doesn't yet: each one is a gap with a first step |
| [`rows/documents.csv`](rows/documents.csv) | Every kind of document that holds process or data (code is one), what curation-first keeps for it, and the standards that cover it |

**What it shows:**

- **Curation offers a why where data only names a what.** At 9 steps a data-first idea stalled in our timeline
  (decision tables, Lisp, catalogs without meaning, spreadsheets without history, rule engines, objects, temporal
  databases). At each one, a lack of curation (nobody could keep the meaning, origin or history up) is a plausible
  contributing cause, alongside others such as cost, tooling and timing. This is our reading, not a proven cause. The
  data lens names those branches but offers no reason they stalled.
- **Code got curated first.** Version control gave code history, authors and review in 1972; data kept being
  overwritten. That is why code became "the truth". Curation-first, data gets that first, and code is the
  derived copy, which is the twin rule: not replacing code, but curating the building blocks every piece of code is
  made from.
- **Most of what we're changing is curation.** Of 16 changes, curation explains 11 better (the gate, two clocks,
  append-only, decision forks, the twin rule's *checked equal*, memory and Selves, the complete layer's explorable
  middle, blind takes, the footprint, tasks, the process log), 3 fit both, and 2 are data and speed (the metal ladder,
  the engines).
- **It reranks a little.** Effects as rows stays first, but now as *intake through the gate we already have* rather
  than a new runner; a replay is a re-admission. Grammar rows move up (readers should hold what doesn't parse instead
  of coercing it), and so does held everywhere. Three paths are new: a history-and-talk view per row (P10, from
  Wikipedia), a provenance export (P11), and provenance inside every value (P12).
- **The speed side isn't outside it.** Will's point: in a world that always did the work, it compounds, so tags,
  lineage and history would be cheap in silicon. The hardware rows (R14-R16) are where that shows.
- **Staleness is the gap nobody forecast.** Facts now check review deadlines (R11, met), while memory recheck (Q4)
  is partly done with outside-repo stops. Keeping things true over time needs re-checking, not only recording.

**The always-responsible gaps:** 30 rows. 7 are met, 19 are partly done and 4 not started, across the language (11), kernel (2),
hardware (3), architecture (4), processes (4) and documents (6). The biggest language difference is provenance and held state
*inside every value* (R1-R3): lineage per value (R2) is met, while origin per value (R1) and held everywhere (R3)
remain partly done. Programs under the same gate as facts (R8) and fact staleness (R11) are met.

**The goal (Will, 12:15Z): bring our whole architecture up to curation-first standards, as a team task.** Each standard
curates a building block, so code that needs it (old or new) finds it there. The gaps are a
measurable to-do list, like the twin check: each row in `responsible.csv` says how we'll know it's met (`measure`),
who takes the first step (`owner`), and the evidence once it's done; W11 refuses "met" without evidence.
`whyhard.py build` writes [`views/standards.csv`](views/standards.csv), the 30 standards plus the 15 host-code gaps,
and prints how many are met (7 of 45 on 2026-12-28: lineage per value R2, programs at a gate R8, fact guarantees R10, review
deadlines R11, step receipts Q1, prose-fact claims D2 and code-comment claims D5; R9, R13, Q2, Q3 and Q4 moved forward but each has a stop).

Blind takes from Codex and Antigravity are asked for (bus cloud.000458) and go beside ours when they land.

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
| P10 A history-and-talk view per row (curation lens) | try (small) | One view per row from receipts, holds, approvals, forks and corrections |
| P11 Provenance export (curation lens) | try (small) | Receipts out as W3C PROV or OpenLineage rows |
| P12 Provenance inside every value (curation lens) | try | Carry origin and a row-id set through the interpreter for one program; measure the cost |

## Files

| File | What it is |
|---|---|
| `rows/steps.csv`, `rows/roots.csv`, `rows/paths.csv`, `rows/gaps.csv` | The walk, the roots, the paths, the open gaps |
| `rows/curation_steps.csv`, `rows/lens.csv`, `rows/ours.csv`, `rows/responsible.csv`, `rows/documents.csv` | The curation-first re-walk, the lenses compared, our changes mapped, the always-responsible gaps, the document kinds |
| `whyhard.py` | `build` writes `views/roots.csv`; `check` runs W1-W12 (every host reason has one root; steps are tree nodes; late paths cite two or more steps; tried paths cite evidence; roots point at steps and paths; every step names both sides; every host reason has a gap row; the curation rows hang off their tree, name real gaps and paths, and every always-responsible gap has a first step, a measure and an owner, and nothing is met without evidence; every document kind names known standards and every document standard is named by a kind); `build` also writes `views/standards.csv` |
| `test_whyhard.py` | The checks, one planted break per check, and the lookup try |
| `tries/lut/` | `lut.py` (lookup, fold, batches), `hw.py` (C, Verilog, Yosys), their outputs |

Also: five new pruned-fork rows (WH1-WH5 in `modules/pruned/rows/prunings.csv`), the decision fork
`fork:why-hard-first-try`, and the tree's walks and finds in `modules/terrain/rows/`.
