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

There are four questions from `questions.csv`. Each is asked of 8,000 robots (Gearwell's size) and of 400,000, with the same flag set stored four ways in SQLite and DuckDB, and once in memory.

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
| tall rows | 720 to 1,220 ms | 46 to 237 ms | |
| wide | 90 to 119 ms | 2.6 to 7.6 ms | |
| packed planes | 99 to 154 ms | 3.6 to 6.3 ms | |
| flag-major | | | **2.8 to 4.0 ms** |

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
- Tableau: Tableau calculations have no bitwise operators, so `DIV(x, mask) % 2` and 0/1 arithmetic ([`views/tableau-chronic.csv`](views/tableau-chronic.csv)), with lanes kept to 30 bits (G9).

Each field shows `yes`, `no`, `held` or `not recorded`, never a bare 0 or 1. The DAX and Tableau text gives the same yes, known and held bits as the planes for 400 robots and every question (b7). That check uses a small reader for just the functions the templates use. **These files haven't been opened in Power BI or Tableau Desktop yet.** That's a job for BEAST.

The decoding table goes to BI as a dimension too ([`views/decode-chronic.csv`](views/decode-chronic.csv): bit, mask, flag, label), so a "pick conditions" slicer can build its mask from rows.

## Not done yet (kept as fork options, `fork:bitflag-forms`)

- **Packed planes as the stored statement.** The kernel would admit the integer and unpack it to check. This waits until the Derpish kernel and translation hardening (PRs 514, 518, 523 and 533) lands. Until then, nothing here touches the kernel or the store.
- **Plug into Derpish lowering.** `both`, `any of` and `not` here mirror the core words. When PR 523's lowering rows reach master, `ops.csv` should point at `modules/derpish/rows/lowering.csv` rather than keep its own copy.
- **Semantic layer object kind.** Studio's objects suite should get a "flag field" that reads `fields-<set>.csv`, plus layout priority from PR 410 (packed planes as a high-priority lane).
- **Tableau helper fields.** Composite Tableau fields should reference per-flag helper calculations rather than inline `DIV`/`%`, because the generated text gets long.
- **Desktop runs on BEAST:** the Power BI calculated columns and Tableau calcs on a packed extract, and whether Tableau lanes wider than 30 bits stay exact.
- **More sets:** HCC categories, SDOH needs, eligibility codes, buster tags.
