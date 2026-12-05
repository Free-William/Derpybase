# T1 on real data · CMS Medicare inpatient public use files (draft)

Every other run of the Tableau modules used invented data. This one doesn't. It takes five years of a file CMS publishes, loads it into Postgres the way a team's warehouse would hold it, and runs **T1 (metadata on your database)** from a cold start to Tableau files, with each check number worked out from the database and again from the files themselves. Tableau Desktop will be the third route.

**Status:** DRAFT. Written and run by a Claude session on 2026-12-05 in a Claude Code cloud container, not the team's sandbox. The Tableau files pass `tools/bi-check/tableau_shape_check.py`, and Tableau's 2026.3 schema apart from the one advisory line Desktop's own workbooks also get. They **haven't been opened in Tableau Desktop**: that's the third route below, and [`out/`](out) holds what it needs.

## The data

"Medicare Inpatient Hospitals - by Provider and Service", data years 2017 to 2021, published by CMS (Centers for Medicare & Medicaid Services) for public use. One line per hospital, MS-DRG and year: discharges, the hospital's average covered charge, the average total payment and the average Medicare payment. Original Medicare only, and CMS leaves out any hospital and DRG with fewer than 11 discharges. "Total payment" is what hospitals were paid from all payers with the patient's share included, so the $486.3 billion below is neither Medicare's spending nor a national total.

| | |
|---|---|
| Lines | 886,238 |
| Hospitals (CCN) | 3,272 |
| DRG codes | 622 |
| Discharges | 32,417,217 |
| Total payments, five years together | $486.3 billion |

Where the files came from, and their hashes, is in [`SOURCE.md`](SOURCE.md). They're 237 MB, so they aren't in the repository; `load_cms.py` prints each file's sha256 as it reads it.

## Run it

```
python load_cms.py DIR_WITH_CSVS postgresql://postgres@localhost:55432/warehouse
python run_cms.py "postgresql://postgres@localhost:55432/warehouse?schema=cms" out --files DIR_WITH_CSVS
```

About 20 seconds to load and 17 to run, on the cloud container.

| Step | What happens | Result |
|---|---|---|
| Load | `load_cms.py` reads CMS's files as published into `fct_inpatient`, `dim_hospital`, `dim_drg`, `dim_year`, keys declared, CMS's column meanings as database comments | 886,238 rows, every line of every file |
| 1 to 3. Connect, profile, propose | `blend.py connect`: no semantic layer is held for this database, so everything is inferred and waits | 29 proposals. The three `avg_` columns are proposed **non-additive**, so Tableau won't sum them |
| A person | 25 proposals approved; four plain sums left; [`person_rows.csv`](person_rows.csv) (79 rows: captions, descriptions, ten measures, folders, a State to City to Hospital drill path) added with `blend.py add` | Nothing inferred reaches Tableau unapproved |
| 4 and 5. Drift, publish | `blend.py publish` with seven check groupings | `out/warehouse - open me in Tableau.twb`, `warehouse.tds`, `receipt.json` (24 native, 0 fallback, 0 blocked; four captions told apart), `witness.json` |
| Check | The same groupings recomputed from CMS's CSV files with Python's `csv` module alone: its own decoding and parsing, exact products, no database, and no code shared with the loader or the module | **623 of 623 match to the cent** (`out/files-vs-database.json`). 121 DRG codes with fewer than 11 lines aren't printed by the module, so they aren't compared |

## The trap real data set, and what the semantic layer does about it

CMS publishes **averages per line**. Averaging those averages gives $15,758 a discharge. The right figure weights each line by its discharges: **$15,002**, about 5% lower. A Tableau user who drags "Avg total payment" onto a sheet gets the wrong one by default.

So the three `avg_` columns are hidden, and "Payment per discharge" is a measure, total payments over discharges, with that sentence in its description. The data pane a person gets has ten described measures in three folders (Volume, Dollars, Rates) and no raw number to sum by mistake.

What the check numbers show, from the database and from the files alike. Payment per discharge moves with the mix of DRGs: 2020 and 2021 had far fewer discharges, and costlier ones.

| Year | Discharges | Total payments | Payment per discharge | Hospitals reporting |
|---|---|---|---|---|
| 2017 | 7,398,125 | $99.14 bn | $13,401 | 3,182 |
| 2018 | 7,193,078 | $100.63 bn | $13,990 | 3,152 |
| 2019 | 6,964,500 | $101.84 bn | $14,623 | 3,111 |
| 2020 | 5,608,636 | $92.42 bn | $16,478 | 3,071 |
| 2021 | 5,252,878 | $92.30 bn | $17,570 | 3,055 |

## What real data broke, and the fix

| Found | Fix | Test |
|---|---|---|
| Discharge counts come as `"1,154"`, money as `"$126,083.19"` | The loader strips both, and refuses a file whose columns aren't CMS's | The load stops unless the row count equals the lines read |
| Three files hold a stray Windows-1252 byte in a UTF-8 file (an en dash in "Baylor Scott & White Medical Center – Pflugerville") | Read as the character it is, counted and printed; nothing dropped | The loader's printed count; the name is in `dim_hospital` whole |
| Proposed captions read "Drg", "Ccn", "Ruca", "Drg desc" | `_caption` keeps known abbreviations in capitals and spells short forms out: "DRG description", "Member ID", "Paid amount" | `test_captions_keep_abbreviations_and_spell_short_forms` |
| `medicare_payments` wasn't proposed as additive: the rule knew "paid" and "amount" but not "payments" or "discharges" | Added, with the average rule still checked first, and a name that reads as a label or an extreme (`payment_year`, `max_payment`) left alone | `test_payments_and_discharges_read_as_additive`, `test_a_label_or_an_extreme_is_not_an_amount` |
| A column and a measure both captioned "Total payments", and "DRG" on both sides of a relationship: one pane, two fields with one name | One caption, one field. Measures keep theirs, then visible columns, then hidden ones; the loser reads "Total payments (column)" or is told apart by its table, the receipt lists each one, and a formula that named a re-captioned measure follows it | `test_one_caption_one_field`, `test_a_formula_follows_a_measure_that_lost_its_caption`, `test_a_name_nobody_captioned_is_taken_too` |
| A person had no way to type a measure or a drill path short of editing `metadata.csv` by hand | `blend.py add metadata.csv rows.csv`: subject, attr, value; all of it checked before any of it is written. Only what a person describes can be typed. What the database states (types, existence) can't, so a typed row never releases a hold | `test_add_rows_checks_everything_before_writing_anything`, `test_add_rows_needs_a_header_and_a_person`, `test_a_typed_row_never_releases_a_hold` |
| 628 hospitals change name between years and 37 change rural-urban code | The dimension keeps the most recent year's, and the name's description says so. No hospital changes state and no DRG changes wording in these files, so State and DRG need no rule | The file check stops if a hospital ever appears in two states |
| DRG wording is cut off at 88 characters in CMS's file ("…WITH MCC O") | Kept as published; the field's description says so | |

`test_blend.py`: 64 tests (54 before this run). `mutate.py`: 60 of 60 breaks caught (43 before).

## What this doesn't show

- **Tableau Desktop.** Nobody has opened `out/warehouse - open me in Tableau.twb` yet. The seven check sheets inside it are there to compare with `witness.json`.
- **The files against CMS's own download.** data.cms.gov is blocked from the cloud container, so the files came from a public GitHub mirror (see `SOURCE.md`). Their layout, names and totals are CMS's, but the hashes haven't been compared with a download from CMS.
- **One fact table.** No multi-fact (T1c) and no existing Tableau source to improve (T1b) on real data yet.
- **A person's judgement.** The 79 typed rows were written by the same session that ran the module.
