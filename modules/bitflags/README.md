# Bit flags: many yes/no facts packed into a few integers, still made of data

Will (2026-12-18): bring the index and binary ideas from the Derpish work into DERPYBase itself, for example a member's chronic conditions combined into one integer as bit flags, with the data still transposable and explainable. Then (same day) use it in our semantic layer, stage it in memory and DuckDB, and let BI tools run the fast form while people see the readable one.

This is a **fork on its own branch**. It changes nothing in the kernel or the store: the tall rows stay the truth, and the packed form is a view that the gate rebuilds and checks. All the data is synthetic: Gearwell robot health plan members (robots) with real condition codes. See [how we make synthetic data](../../docs/33-how-we-make-synthetic-data.md).

## The idea in one picture

```
tall rows (the truth)                         packed planes (a view)                  what people see
(GW0000042, chronic:CHF) = yes, approved  ->  chronic_yes      = ...0101      ->  Heart failure: yes
(GW0000042, chronic:DM)  = no,  proposed      chronic_known    = ...0111          Diabetes: no (proposed)
(GW0000042, chronic:MS)  held, reason U1      chronic_held     = ...1000          MS: held (code G35A, no map row)
                                              chronic_approved = ...0001
                    flags.csv decodes every bit: bit 0 = CHF, "Heart failure", meaning, source
```

One integer of yes bits is not enough. A 0 can mean "no", "we don't know yet" or "held at the gate", and a single int can't tell them apart. So every flag set carries four **planes**, one integer each ([`rows/planes.csv`](rows/planes.csv)):

| Plane | Means | Rule |
|---|---|---|
| yes | the flag is true | inside known |
| known | there's an answer, yes or no | (the Arrow validity bitmap) |
| held | held at the gate, with a reason in holds | outside known |
| approved | a person or a named policy approved the answer | inside known |

[`rows/states.csv`](rows/states.csv) maps each tall answer (yes or no, approved or proposed, held, not recorded) to its four bits and back. The code reads that table both ways, so adding a state is a row.

## Everything is rows

| Rows | What they decide |
|---|---|
| [`sets.csv`](rows/sets.csv) | a flag set: entity, tall attribute prefix, lane width, BI targets, version |
| [`flags.csv`](rows/flags.csv) | **the decoding table**: bit, flag, label, meaning, source, version added, retired. Append-only; [`seal.csv`](rows/seal.csv) guards it |
| [`flag_codes.csv`](rows/flag_codes.csv) | which ICD-10 codes set each flag, with valid dates and the mapping version that added them (the G35 split in October 2025 is Gearwell buster B18) |
| [`derive.csv`](rows/derive.csv) | the policy from codes to answers: lookback, when a "no" is known, when it's approved, two-claim approval of a yes, and unmapped codes hold |
| [`ops.csv`](rows/ops.csv) | `both`, `any of` and `not` over planes as bit formulas (three-valued logic: held travels, and a known no decides a `both`) |
| [`bi.csv`](rows/bi.csv) | for each target (SQL, DuckDB, Power BI, Tableau): the one-bit test, and/or/not, the display, and the widest safe lane |
| [`questions.csv`](rows/questions.csv) | semantic-layer fields people ask for ("Heart failure and diabetes"), as ops over flags |
| [`checks.csv`](rows/checks.csv) | the gate, G1 to G9 |

`bitflags.py` folds these rows and does nothing else: derive, pack, unpack, transpose, evaluate, compile for BI, explain, gate. Views in [`views/`](views/) are generated: `python bitflags.py build`.

## The gate (G1 to G9)

G1: every set bit has a decoding row with a label, meaning and source. G2: bits and names are unique and fit the lane. G3: no bit ever changes meaning (seal). G4: yes is inside known. G5: approved is inside known. G6: held is outside known, and every held bit has a reason. G7: **round trip**, unpacking gives back exactly the tall answers. G8: version pinned, and a reader with another version refuses. G9: the lane fits the narrowest BI target.

`python test_bitflags.py`: 31 checks, including 12 mutants (yes without known, swapped bits, a lost tall row, a flipped approval, an old version, a lane too wide for Tableau...). Each mutant is caught by the check it targets.

## Explaining a bit

```
$ python bitflags.py explain GW0000069 DEM
GW0000069, chronic bit 5 = DEM (Dementia).
Meaning: The member has dementia, from a diagnosis code on a claim in the lookback window ...
Planes: yes 0, known 0, held 1, approved 0 -> held: see the hold's reason.
Hold U1: code F0391 on 2026-11-12 looks like DEM but no flag_codes row (mapping v2) is valid that day.
```

For a yes, it names the claim ids. For "not recorded", it says why: no code, and too few enrolled months for a "no".

**The decoding rows drive the bits.** Under mapping version 1 (before the G35A/G35D rows), 92 of 3,000 robots have MS held. Under version 2, none are. Nothing else changed.

## Transposing

The same bit matrix has two axes:
- **member-major**: one integer per member per plane (bits = flags), the packed column;
- **flag-major**: one big integer per flag per plane (bits = members), in memory.

`transpose()` turns one into the other (numpy when present). Both answer every question the same as the row-by-row reference.

## Results (`python bench.py`, one cloud core; [`bench.csv`](bench.csv), [`forms.csv`](forms.csv))

There are four questions from `questions.csv`. DuckDB sizes count used blocks only (`pragma_database_size`), not free blocks left in the file. Each is asked of 8,000 robots (Gearwell's size) and of 400,000, with the same flag set stored four ways in SQLite and DuckDB, and once in memory.

**Correctness:** tall rows, packed planes, wide columns and flag-major in memory all gave the reference answer: 0 wrong, every question, both engines, both sizes. The **naive single int** (yes bits only) was wrong for 151,371 to 187,137 of the 400,000 robots, depending on the question. It counts held and not-recorded answers as "no", and in "MS without depression" an unknown depression turns into a **yes** (42 vs 23 at 2,000 robots).

**Size at 400,000 robots, 30 flags:**

| Form | SQLite | DuckDB |
|---|---|---|
| tall rows (6.5M, indexed) | 479 MB | 441 MB |
| wide, one text column per flag | 34 MB | **6.0 MB** |
| packed planes (4 BIGINT) | **13.7 MB** | 7.4 MB |
| naive int (wrong answers) | 8.7 MB | 3.9 MB |
| flag-major in memory | 3.3 MB (built in 0.64 s) | |

**Time per question at 400,000 robots (best of 3):**

| Form | SQLite | DuckDB | Python, in memory |
|---|---|---|---|
| tall rows | 686 to 1,149 ms | 44 to 255 ms | |
| wide | 84 to 112 ms | 2.5 to 7.8 ms | |
| packed planes | 96 to 148 ms | 3.6 to 6.9 ms | |
| flag-major | | | **2.8 to 4.2 ms** |

What this says, plainly:
- Packed planes and wide columns are about equally fast. Both are 7 to 40 times faster than querying tall rows, and the packed form is never wrong where the naive int is.
- In SQLite (a row store), packed is 2.5x smaller than wide and 35x smaller than tall. DuckDB already compresses wide columns well, so there wide is a little smaller.
- The packed form's real advantage is **schema stability**: adding the 31st condition adds a row to `flags.csv`, not a column to every table, view, extract and BI model. Its cost is that a person can't read the raw integers. That's why every field in the semantic layer shows the decoded words.
- Flag-major in plain Python ints is as fast as DuckDB on these questions. That fits staging in memory well (the Derpish bit-planes work, PR 511).
- Caveat: the tall SQL is a hand-written correlated lookup. A pivot query may narrow the tall gap, especially in DuckDB.

## Semantic layer and BI: fast underneath, readable on top

For every flag and every question, [`views/fields-chronic.csv`](views/fields-chronic.csv) holds one field with the label people see ("Heart failure and diabetes") and the expression each tool runs on the packed columns:
- SQL and DuckDB: `>>` and `&`, run and checked here (b6);
- Power BI: `BITAND` and `BITOR` in DAX ([`views/powerbi-chronic.dax`](views/powerbi-chronic.dax), calculated columns);
- Tableau: Tableau calculations have no bitwise operators, so `DIV(x, mask) % 2` and 0/1 arithmetic ([`views/tableau-chronic.csv`](views/tableau-chronic.csv)), with lanes up to 62 bits (G9). Desktop checked that width on imported data; a live database connection is untested.

Each field shows `yes`, `no`, `held` or `not recorded`, never a bare 0 or 1. The DAX and Tableau text gives the same yes, known and held bits as the planes for 400 robots and every question (b7). That check uses a small reader for just the functions the templates use. **Both were then run in Power BI Desktop and Tableau Desktop ([`desktop/`](desktop/)).**

The decoding table goes to BI as a dimension too ([`views/decode-chronic.csv`](views/decode-chronic.csv): bit, mask, flag, label), so a "pick conditions" slicer can build its mask from rows.

## Any limited list, not just conditions

Will (2026-12-18): this works for anything that's a limited list, read together, that you might otherwise turn into a dimension. A set can hold two kinds of entries ([`flags.csv`](rows/flags.csv) `kind` and `width`):

- a **flag**: one bit, yes/no (a condition, a leap-day birthday);
- a **coded field**: several bits holding a code. [`values.csv`](rows/values.csv) decodes each code to a value and label: a small dimension packed into the row.

The second set, `profile`, packs a robot's segment (3 bits, 5 values), county (4 bits, 12 real Ohio FIPS codes), sex, reason for entitlement, dual status (2 bits) and the leap-day flag into 12 bits. Coded fields keep one known, held and approved bit each, so a held county (the ZIP is in another county) or a dual status that's only proposed is still visible. `is(COUNTY, 39035)` compares the code bits under the known bit, using flag-major lanes in memory or a shift and mask in SQL, and joins the same `both`/`any of`/`not` logic as flags. Questions can cross sets: "Cuyahoga robots with heart failure" reads `profile` and `chronic` in one field. Each coded field shows up in BI as one readable field (Segment = "Disabled robots under 65 in the community"), decoded from `values.csv` by templates in `bi.csv`: a CASE in SQL, SWITCH in DAX, CASE in Tableau.

Tests then covered 49 checks, with 17 mutants. Coded fields add: a code with no values row (G1), a nonzero field without known (G4), overlapping fields (G2), a relabelled value (G7), and a width changed after sealing (G3).

## Lane sizing, first pass (`python lanes.py`; [`lane-sizes.csv`](lane-sizes.csv), layouts as rows in [`rows/lanes.csv`](rows/lanes.csv))

Will: there's a lot to learn about BIGINT vs a couple of TINYINTs, tricks with negative numbers, and so on. This is a **catalogue of options, not a decision**: the default stays one BIGINT per plane. Will's scope: these choices only pay on huge datasets (trillions of rows, tight memory or index limits) that also have a real logical or usage split, so the process should know the options and when each pays (the `when_it_pays` column in `rows/lanes.csv`). The test: the same four chronic planes for 400,000 robots, lanes only, sized in each engine.

| Layout | SQLite bytes/row | DuckDB bytes/row |
|---|---|---|
| one BIGINT per plane | 22.1 | 14.4 |
| one INTEGER per plane | 22.1 | 14.4 |
| two SMALLINTs per plane | 24.8 | 14.4 |
| four small pieces per plane | 34.3 | 17.0 |
| flag 0 in the sign bit | 23.3 | 18.4 |
| offset into signed (most values negative) | 27.2 | 13.8 |
| yes+known in one BIGINT, held+approved in another | 24.3 | 17.7 |
| **bits renumbered by how often they're set** | **19.5** | **13.1** |

DuckDB sizes count used blocks only. The first version of this table used the file size, which counted free blocks too, and overstated the DuckDB gain from renumbering (29%, really 9%). It also hid what the sign bit costs. Antigravity found this in the mine round, and the sign-bit encoder was fixed after Codex on BEAST caught it.

What it says:
- In SQLite, the declared type changes nothing. Each integer takes the fewest bytes its size needs (1, 2, 3, 4, 6 or 8), so splitting a lane into small pieces only adds per-column cost.
- In DuckDB, compression mostly hides the declared width.
- Large negative numbers cost more: SQLite stores a value with the top bit set in 8 bytes (small negatives like -1 take one), and setting the sign bit knocks a DuckDB plane out of bit-packing (+27%). So the sign-bit trick pays only when a lane is truly full.
- Putting the most common flags in the lowest bits saved 12% in SQLite and 9% in DuckDB. A new set should choose its bit order this way **before** it's sealed, since sealed bits never move. Column stores gain more from **sorting the rows**: Antigravity measured -43% in DuckDB by sorting on (known, yes), with no schema change (`row_sorted_bigint`).

**Nothing locks a set into one int.** The planes in memory are unbounded integers, the decoding rows don't care about width, and only storage and BI templates use `lane_bits`. Healthcare's lists fit one int easily. Two catalogue rows keep the door open for cases that won't (Will: genetic analysis and similar): `multi_lane` for wide, dense sets (spill into more columns per plane), and `roaring_flag_major` for huge, sparse sets like variants per sample (one compressed bitmap per flag; Antigravity measured 8.5x smaller than raw flag-major for 1,000 rare flags). Neither is built into the module; each row says when it pays, and `rows/lanes.csv` marks which layouts `lanes.py` runs.

## In the hybrid tall + star layer (`python star.py`; [`star.csv`](star.csv))

Will's hunch was that this helps the hybrid DERPYBase + star semantic layer, tempered right after: the column key plus a crosswalk on the value may already cover most of it, and packing is more likely an in-memory or storage option. So this section is **explored, and we know how**, not a recommendation.

The test was 200,000 robots and 1.6M claim facts. The question: paid amount and claim count by segment where both(CHF, DM) is yes, plus the claims where that answer is held. Every form matched the tall reference.

| Star form | Joins | Physical columns | BI fields | SQLite MB / ms | DuckDB MB / ms |
|---|---|---|---|---|---|
| classic: dim_member + condition bridge (with status) | 3 | 15 | 13 (conditions as one field) | 288 / 1,941 | 30 / 58 |
| wide dim_member (a column per condition) | 1 | 40 | 39 | 87 / 1,128 | 21 / 37 |
| packed planes on dim_member | 1 | 12 | 38 generated | 73 / 1,384 | 23 / 41 |
| junk dim of whole packed combos | 1 | 12 | 38 generated | 59 / 1,374 | 17 / 33 |
| junk dim of the profile set only, chronic on dim_member | 2 | 14 | 38 generated | 75 / 1,603 | 23 / 46 |

What it says:
- Packing saves joins and columns against a classic bridge: 1 join instead of 3, and the held and proposed states ride along. It also saves physical columns against wide (12 vs 40), while BI still shows one readable field per flag.
- On speed and size it's roughly a tie with wide: wide is faster in both engines and smaller in DuckDB.
- A junk dimension over whole member combinations barely deduplicates (168,947 combinations for 200,000 robots), because 30 flags plus county make members nearly unique. It gets small only for a narrow set: the profile fields alone have 533 combinations. Its DuckDB size win comes from dropping the member key off the fact.
- So in the semantic layer, the column key plus a value crosswalk (what we already do) covers most of this. Packing earns its place as an in-memory and storage form, and as a fallback when a model's column count or join count hurts.

## Challenge round: the box agents mined the crowds (2026-12-18)

Three families each took rows of [`rows/mine.csv`](rows/mine.csv) without reading this README. Their write-ups are in the team folder, `Discussions/2026-12-18-bitflags-mine-*`. Side by side:

| Who | Rows | Found | Folded in |
|---|---|---|---|
| Antigravity on DERPY | S1-S5 | Roaring shrinks the held plane 19.6x; BitWeaving compares coded fields 15-25x faster than shift-and-mask in WASM; Arrow's single validity bitmap would merge held into null; sorting rows beats bit renumbering in column stores (-43% DuckDB); **DuckDB file size counted free blocks** | catalogue rows `roaring_flag_major`, `bitweaving_h`/`_v`, `arrow_4plane`, `row_sorted_bigint`; DuckDB sizes now from used blocks and every table re-measured; dense codes check in G1; `retired` column on values.csv |
| Codex on BEAST | S6-S9 | **sign-bit encoder bug in lanes.py**; small negatives cost one byte in SQLite, not eight; a width-0 flag and a negative bit got past the gate; bad values rows passed on empty input; **swapping two segment codes went unnoticed** (old rows silently changed meaning) | encoder fixed; wording corrected; span and values checks run before any entity (G1, G2); value meanings sealed in `seal-values.csv` (G3); 6 new mutants |
| Codex on DERPY | S10-S12 | two-valued rewrites (absorption) drop holds; Gray codes help neighbour filters but hurt a real community filter; a perfect hash accepted 76 of 76 unknown keys; SQL Server BIT already packs 120 columns into 15 bytes | test b9 (never simplify with two-valued laws); codes kept; plain dictionary, no perfect hash; `mssql_native`, `pg_planes` catalogue rows |

Proposed but not built, kept for when they pay: ordinal and numeric field kinds with range and sum by bit-sliced logic (Antigravity S3), a Roaring gate for its entity map (G13), and checked bit order for PostgreSQL bit strings. Tests now: 57 checks, 23 mutants.

## Crowds to mine ([`rows/mine.csv`](rows/mine.csv))

Will: the people who build small machine-level languages, the people who build database indexes, and the math crowd are all great at this. The sources to mine are 12 rows. Roaring bitmaps, BitWeaving (box bounty M7), bit-sliced indexes, Arrow, Parquet and DuckDB compression come from the index side. Varints and zigzag, bytecode VMs (Lua, WASM, eBPF) and embedded register maps come from the language side; SVD register files are a decades-old precedent for decoding rows. Hacker's Delight, three-valued logic, Gray codes and perfect hashing come from the math side. Each row says what to take and where it lands here.

## Down to the machine (`python machine.py`; [`machine.csv`](machine.csv), GPU page [`gpu/gpu.html`](gpu/gpu.html))

Will (2026-12-19) asked whether the planes help machine-level languages too, since they like that kind of work done for them in advance. They do, and that's where the planes win by a lot.

`both`, `any of` and `not` now take their yes and known formulas straight from Derpish's [`lowering.csv`](../derpish/rows/lowering.csv), through the `lowering` column of `ops.csv`. That's the same row the Derpish compilers use, so there is no second copy. Check b10 runs the full 16-pair truth table against the row-by-row reference.

`machine.py` turns each question in `questions.csv` into one kernel per storage form and per rung, from those rows alone:

- **flag-major:** the transposed planes, with one bit per robot per flag and 64 robots to a word. A question becomes a few ANDs, ORs and NOTs per word plus a popcount. That popcount is a distinct-member count, with no hash table.
- **packed:** one integer per robot per plane, which is what the BI fields read.
- **wide:** one byte per flag per robot.
- **tall:** member, attribute and value rows, pivoted at query time (DuckDB only).

The rungs are C at `-O3` for plain x86-64, C with `-march=native` (AVX-512 with VPOPCNTQ on this cloud box), WebAssembly with 128-bit SIMD in Node's V8 (as in a browser), DuckDB, and WGSL on WebGPU.

**Results.** These are on 1,000,000 synthetic robots and 7 questions, on one cloud core, as the median per question. All 84 answers matched the reference, including held and not recorded.

| rung | flag-major | packed | wide | tall |
|---|---|---|---|---|
| C, plain x86-64 | 0.05 ms | 1.3 ms | 1.8 ms | |
| C, AVX-512 | **0.015 ms** | 0.9 ms | 0.6 ms | |
| WebAssembly SIMD (V8) | **0.036 ms** | 1.2 ms | 1.9 ms | |
| DuckDB 2.0.1 | | 10 ms | 7.4 ms | 445 ms |

Holding robots by flag (flag-major) is 38 times faster than wide in C, and 52 times faster than wide in WebAssembly. It is also about 500 times faster than DuckDB on wide columns and about 30,000 times faster than tall rows. The reason is that a question touches only the lanes it names. That's 2 to 6 lanes of 125 KB each, which stay in cache, where wide and packed read every robot's row. The memory cost is 14.25 bytes per robot for all three planes of both sets. That compares with 36 for wide and 48 for six 64-bit packed lanes. The transpose takes 0.2 s for a million robots with numpy and is done once at load.

**GPU.** `python machine.py --dump gpu/data` writes the planes as 32-bit words, one WGSL shader per question and the reference counts. [`gpu/gpu.html`](gpu/gpu.html), served next to that folder (for example `python -m http.server` in `gpu/`), runs each question and checks it. On this box's software GPU (SwiftShader, which runs on the CPU) all 7 questions match, though its timings say nothing about a real GPU. **On BEAST's RTX 5060** (2026-12-19, [`gpu/results-beast.json`](gpu/results-beast.json)), all 7 also match on 1,000,000 robots, held and not recorded included. Each question takes **2.4 to 2.9 microseconds** of GPU work, or 1.3 to 1.4 when 1,000 passes run back to back ([`gpu/fine_timing.js`](gpu/fine_timing.js), because Chrome rounds its own timers to 0.1 ms). That doesn't include dispatch or reading the counts back. **On DERPY's AMD RDNA 3 GPU** (Antigravity, [`gpu/results-derpy.json`](gpu/results-derpy.json)), all 7 match too, with a median of 3.6 microseconds per question in both Chrome and Edge.

Check b11 runs the C, WebAssembly and DuckDB kernels on 3,000 robots and needs them all exact. It then breaks the `both` row (reading it as `any of`) and needs the counts to go wrong. That shows the kernels follow the rows, not code of their own.

**What this is not.** These figures cover one count per question on data already in memory. Loading and transposing, filters that change the bits, and the distinct counts behind a dashboard click are for the WebAssembly dashboard thread to time. The flag-major form is a view, like the packed one. The tall rows stay the truth.

## Not done yet (kept as fork options, `fork:bitflag-forms`)

- **Packed planes as the stored statement.** The kernel would admit the integer and unpack it to check. This waits until the Derpish kernel and translation hardening (PRs 514, 518, 523 and 533) lands. Until then, nothing here touches the kernel or the store.
- **Plug into Derpish lowering: done 2026-12-19**, see [Down to the machine](#down-to-the-machine-python-machinepy-machinecsv-gpu-page-gpugpuhtml).
- **More GPU runs:** done on BEAST (RTX 5060) and DERPY (RDNA 3); Will's devices only when he says so.
- **Semantic layer object kind.** Studio's objects suite should get a "flag field" that reads `fields-<set>.csv`, plus layout priority from PR 410 (packed planes as a high-priority lane).
- **Tableau helper fields.** Composite Tableau fields should reference per-flag helper calculations rather than inline `DIV`/`%`, because the generated text gets long.
- **Desktop runs on BEAST: done 2026-12-18**, see [`desktop/`](desktop/). Both tools gave every answer right, and Tableau stays exact up to 62 bits on an imported text file. The Tableau limit in `bi.csv` is now 62 (was 30).
- **More sets:** HCC categories, SDOH needs, eligibility codes, buster tags.
