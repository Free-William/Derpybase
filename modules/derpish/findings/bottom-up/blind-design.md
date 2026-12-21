# Blind bottom-up design (fork tongue-bottom-up)

Written 2026-12-18 by a fresh Claude (Opus 5.5) agent that was told NOT to read the repository or search for Derpish. Its whole brief: a plain-English language whose programs are rows, for tiny models and non-programmers, over business tables, that holds instead of guessing; built bottom-up from what today's chips do (ARM NEON/SVE, x86 AVX-512, GPU, NPU, WebAssembly SIMD, Arrow). Kept as it came back, lightly formatted. The comparison with today's Derpish is in [`compare.csv`](compare.csv) and [`bottom-up-findings.md`](bottom-up-findings.md).

## Layout assumed from day one

Columnar, Arrow-style: each column a packed array of fixed-width values plus a validity bitmap (1 bit per row). Text and categories are dictionary codes. A program is CSV, one row per step: `step, word, input1, input2, into, note`. Each word has a sentence template, so a step reads back as a sentence ("total amount by customer into spend").

## Layer 0: 26 primitive words

| Word | Chips | How held travels |
|---|---|---|
| load | SVE LD1 under WHILELT; NEON LD1 + scalar tail; AVX-512 masked load; GPU coalesced read | validity loaded beside values; padding lanes are *inactive*, not held |
| add / take away / times | ADD/SUB/MUL; vpaddq/vpsubq/vpmullq | AND of validity; **overflow wraps silently**, so a check turns it into held "too big" |
| split (divide) | SVE SDIV (32/64-bit only); NEON and AVX-512 have no integer divide; GPU slow | held "divided by nothing". **ARM integer divide by zero returns 0 with no trap** |
| more than / less than / same as | SVE CMPGT into a predicate; AVX-512 into a k-mask; NEON all-ones lanes | two masks, *true* and *known*; held is unknown, not false |
| and / or / not | predicate and k-mask logic | three-valued (Kleene) on the (true, known) pair |
| pick | SEL / vpblendmq / BSL / select() | unknown condition: held "can't tell which" |
| keep | SVE COMPACT; vpcompressq; NEON table emulation; GPU ballot + prefix sum | three outputs: kept, dropped, **held pile** |
| count | CNTP; popcnt of a k-mask; GPU ballot count | counts true-and-known, reports the held count beside it |
| total | UADDV, FADDV (unordered) vs FADDA (ordered); shuffle-add tree | any held makes the total held, unless "ignoring held" |
| smallest / largest | SMINV/SMAXV; vpminsq + tree | as total |
| running total | no single instruction; log-step shift-add; GPU scan | poisons later values |
| look up by position | SVE gather; vpgatherqq; NEON none | out of range: held "no such row" |
| put at position | scatter | |
| tally into | vpconflictq; SVE2 HISTCNT; GPU atomicAdd | held key goes to a held bucket |
| same bytes | SVE2 MATCH; NEON CMEQ; vpcmpeqb | basis of all text words |
| hash | CRC32 instructions or multiply-shift | held values get a reserved slot |
| move along | EXT/TBL/SPLICE; valignq; subgroupShuffle | basis of "previous row" |
| order | sorting networks, compress-quicksort; GPU radix sort | held sorts to a fixed end; stability forced by row number |
| widen / narrow | SUNPKLO, SQXTNB (saturating) | narrowing that would saturate: held "too big" |
| any / all / first | PTEST, BRKA; kortest + tzcnt | "any" unknown if no lane true but some unknown |
| weigh (dot product) | SDOT/UDOT; VNNI; NPU int8 | about the only NPU use for business tables |
| round | money avoids floats: integer divide by 10^k with a stated rule | |
| is held / mark held | predicate loads; kmovw from the bitmap | |
| rows | WHILELT, bzhi tail mask, GPU bounds | |

Floor targets (WebAssembly SIMD, NEON) are 128-bit with no masks, no compress, no gather/scatter. So every word needs a scalar reference, and **the scalar reference defines the meaning**; fast paths must match it bit for bit.

## How held is represented

A 1-bit validity bitmap (maps 1:1 to AVX-512 k-masks; SVE predicates have 1 bit per byte so need an unpack; NEON/WASM need whole lanes; GPU ballots match 32 rows per word), plus a sparse reason column with a small fixed dictionary (missing in source, divided by nothing, too big, can't read as date, no match, more than one match, mixed currencies, can't tell, not enough rows, no rate for that date). NaN and sentinel values rejected.

It can carry: known vs not, one reason per row, three-valued logic. It can't (or only at a cost): which rows made a group total held (carry first reason, held count, first held row), several reasons per row, the difference between held / zero / empty / not applicable, padding vs held (two masks everywhere), and partial knowledge ("between 10 and 12").

## Layers 1 and 2

Layer 1: money as integer cents + a currency code (mixed currencies held), round money with a required named rule, rate of as fixed point (divisor zero held), percent of; dates as day numbers with year/month/day of, weekday of, days between, start of month, is between, read as date (ambiguous 01/02 forms held unless the column says its form); categories as codes; total by / count by / largest by (tally into); average (count 0 held); **ignoring held** (its readback always says "(3 rows held, ignored)"); is one of; previous / next row (first row held "no previous"); text starts with / contains; same text ignoring case (non-ASCII held); person (same person never inferred).

Layer 2: look up from (join; no match and many matches held unless "first by newest"), newest per (tie held "two newest"), top N by (tie at the cutoff reported), rank within, running total by (segmented scan), share of total, change from previous period, business days between (one prefix sum over a calendar table + two lookups), fiscal period of, add months (end-of-month rule must be stated), convert currency on date (no rate held), overdue (an explicit "as of", never a hidden today), allocate by weight (largest remainder, 128-bit intermediates, always sums exactly; zero weight held), distinct count.

## Awkward bottom-up

Text and Unicode, calendars (months, time zones, today, fiscal years, holidays), rounding rules, many-to-many joins (unknown output size), reasons and provenance, "row" as a concept (machines think in columns), identity of people and things, and the low-level words themselves, which are useless to non-programmers and confusing to tiny models.

## Found early bottom-up (top-down might find late or never)

Float totals differ by vector width and chip (forces integer money and fixed-point rates on day 2-3); ARM divide by zero returns 0; integer overflow wraps silently; three-valued filters and the held pile; padding vs held; the lowest common target defines meaning, so a scalar reference becomes the spec; dictionary codes differ per file; stable order needs a row-number tiebreak; allocation needs 128-bit intermediates and a leftover-cent rule.

## Guessed order of problems

- Week 1: Arrow + validity; naming fights; SVE predicate granularity and NEON's lack of masks; tail lanes counted as held; totals differ between Graviton and x86 (integer cents); ARM divide by zero; overflow; compares with held silently dropping rows in filters (the held pile).
- Week 2: dates work; then add months and "today" bite; dictionary codes disagree across tables; joins give held reasons; users complain everything is held when a source column is 2% empty ("ignoring held"); group totals lose their reasons; readback of layer 0 reads like assembly, so layer 0 gets hidden.
- Week 3: allocation (128-bit, leftover cent, ties); currency rate tables; Unicode sorting; WASM lacks compress/gather, so the scalar reference becomes the official spec with parity tests on every back end; GPU atomics make "first match" order nondeterministic; tiny models misuse low-level words, so the vocabulary splits into user words and engine words; NPUs drop off except for dot products.

Its verdict: bottom-up gets correctness, speed and determinism right very early and forces honest held semantics where the hardware would otherwise guess. The human-facing concepts (calendars, text, rounding rules, identity, explanations) arrive late as policy over arithmetic, and the bottom third of the vocabulary must eventually be hidden from the very users it was meant to serve.
