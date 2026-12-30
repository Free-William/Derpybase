# The semantic layer savant: a small model that proposes rows (experiment)

**A fill module, and an experiment.** The savant isn't meant to beat a rule or a decision tree. It works beside them: where a plain rule settles a column, the rule does it, and the savant fills the gaps the rules leave, adds a second opinion where they disagree, and says why it guessed. The results below show both where that helps and where it doesn't. Give it a warehouse (table and column names, declared types and keys, a sample of values) and it **proposes** the semantic layer as DERPYBase rows: each column's role, how a measure adds up, a readable caption, a folder, what to hide, the relationships (declared or not), and the drill paths. It never approves anything. Every row it writes has origin `savant`, status `proposed`, its confidence, and the three features that pushed it hardest, so a person, a named rule or bi-improve's review decides.

It is small on purpose. Four logistic regressions and a learned word table: **2,298 weight rows and 571 word rows**, trained in about 5 seconds on 4 CPU cores, no GPU, no download. The model is data: [`weights.csv`](weights.csv) and [`words.csv`](words.csv) are rows you can read, diff, hold or approve like any other. That's the mantra taken literally: data first, code last, never code alone, and the model itself is rows.

**Status:** EXPERIMENT, proposed. Written and run by one Claude session (Opus) on 2026-12-06 in a Claude Code cloud container, not the team's sandbox. Two outside reviews so far (Habitat 569): Antigravity on a fresh Windows host found three from_sqlite bugs and an eval-file clash, all fixed with a test; Web ChatGPT reproduced the Ossie result (11 joins right, 0 extra, 2 missed). Nothing here is wired into Studio. The language half (descriptions) is a LoRA kit for BEAST, not yet run.

**New role, being tried:** Savant as the context loader, proposing which packs, Dialect packs and packages a task needs, as rows a plain loader applies: [`context/`](context/README.md).

## Where it helps, and where it doesn't

Scores against the plain-rules baseline ([`rules.py`](rules.py): declared keys believed, a date type is a date, a number that isn't an id is a measure, `_id`/`_code` names link to the table that owns them, captions from bi-improve's own `pretty()`). Every number is in [`results.csv`](results.csv); `python run_all.py` rebuilds all of it in about 20 seconds on four CPU cores, byte for byte.

| Test set | How much it says | Relationships F1 (rules → savant) | Role | Summarize | Captions, exact |
|---|---|---|---|---|---|
| Same 8 domains, fresh warehouses | Little: the generator is learnable, so near-perfect here mostly shows that | 0.72 → 0.92 | 0.83 → 1.00 | 0.74 → 1.00 | 0.25 → 0.68 |
| 3 domains it never trained on (library, food bank, sports league) | More: new words, same naming habits | 0.75 → 0.91 | 0.84 → 0.99 | 0.69 → 0.91 | 0.26 → 0.45 |
| Heronwood, the BI modules' claims warehouse, answers from the team's own layer | Real names, a domain it never saw, **but I looked at it while building** (below) | 0.76 → **1.00** (15 of 15, including the undeclared `provider_name` and the name-mismatched `age_band_on_svc → age_band`) | 0.74 → 0.93 | 1.00 → 1.00 | 0.26 → 0.42 |
| TPC-DS, Apache Ossie's example model | **Blind the first time, and it failed** (below) | blind: 0.00 → 0.00; after the fix: 0.00 → 1.00 | blind: 0.64 → 0.36 | | |
| Four more Ossie models (flights, people, SAP business partner, renamed fields) | **Blind**: answers in [`blind_truth.csv`](blind_truth.csv), committed before any run | rules found 1 of 13; savant **11 of 13, no false ones** on v1 data, whose only key-shared values were the true foreign keys. With decoys (v2: 35% of plain columns share values with a key), still 11 of 13 found but **7 false** (all in flights). See the note below | | | |

What the data says so far:

- **Relationships are the clear win.** Most real warehouses declare few foreign keys, and names rarely match (`BUSINESS_PARTNER` → `BP_NUMBER`, `ss_item_sk` → `i_item_sk`). Value containment plus names finds them; rules can't. On the blind Ossie set it missed `FLIGHT.route_id → ROUTE.id` and the self-join `EMPLOYEE.MANAGER_ID` (v0 never proposes self-joins).
- **Its first blind test failed, and that was the most useful result.** The practice warehouses had only text keys, so on TPC-DS it called every integer surrogate key (`ss_item_sk`) a measure. Adding three naming styles as rows to [`styles.csv`](styles.csv) (integer `_sk`/`Key` surrogates, table-initial prefixes) fixed it. The cost: relationships on the practice sets dropped from 0.98 to 0.92, because keys numbered 1..n overlap across every dimension and only names can tell them apart. Both the blind result ([`results-tpcds-blind-v0.csv`](results-tpcds-blind-v0.csv)) and the fixed one are kept.
- **Heronwood isn't a clean test.** I used it to find four things while building: a bug (a period in "Dr. Clara" counted as a decimal), the convention that a fact's link to a calendar is a date that's hidden, that drill paths often end at a key, and that a 1:1 pair is never a hierarchy. Its scores are real but tuned-on.
- **Drill paths that end at a key are semantic.** Heronwood's Year > Month and Specialty > Provider both end at a column with one value per row, and every column depends on such a column. Telling "Specialty > Provider" from "Grade level > Student" takes meaning, not structure. The small model says no (0 of 2). That's a job for the language half, or a person.
- **Captions on real names are no better than rules.** Word overlap on Heronwood: rules 0.65, savant 0.69. "Primary diagnosis" and "Billing provider" come from knowing the domain. bi-improve's abbreviation table is read as rows into the word table, so `dx` → diagnosis carries over.
- **Small-number counts look like categories.** `renewals` (0 to 3) and `goals` get called dimensions. Most of the held-out summarize misses are `value_per_lb` and `replacement_cost` read as sums. Rule cues as features ([`cues.csv`](cues.csv): `per`, `rate`, `price`…) fixed part of it, because the model learns how far to trust each cue and carries it to words it never saw.
- **The v1 blind data planted the answer.** A cold-audit reader found it (2026-12-13). The generator drew only the
  labelled foreign keys from their target key's values, and every other column was random. So value containment,
  the savant's strongest relationship signal, came straight from the answer key, and "no false ones" was easier
  than real data. v2 (`python ossie_blind.py OUT 0.35`) plants decoys: plain columns that share a key's values,
  wholly or 70%, as codes, years and reused ids do. Recall holds at 11 of 13, but flights, with 14 decoys, gets 7
  false relationships (precision 0.46). Results are in
  [`results-ossie-blind-v2-decoys.csv`](results-ossie-blind-v2-decoys.csv). v1 is kept and reproduces. The fix to
  try next is a relationship feature that doesn't lean on containment alone: names, cardinality, a column being a
  key elsewhere. Then real messy samples.

## How it fits

It plugs into bi-improve's fill step as one more origin, with nothing in bi-improve changed ([`bridge.py`](bridge.py)). The savant only fills gaps: a field the team captioned, or one another origin already proposed for, is left alone and named.

```bash
python modules/savant/savant.py propose heronwood.db savant.csv            # proposals as rows
python modules/savant/bridge.py tableau team.tds savant.csv out/           # into bi-improve's rows.csv, origin savant
python modules/bi-improve/improve.py approve-all out/rows.csv --origin savant
python modules/bi-improve/improve.py write team.tds out/rows.csv out/written
```

On the team's Heronwood source, bi-improve's own rules already propose most captions, so the savant filled 37 gaps (26 hides, 9 folders, 2 captions) and left 50 alone, naming each. bi-improve's checks skipped none. After `approve-all --origin savant`, the 2 captions reached the written `.tds` and the hides wait for a person, as bi-improve intends. A first version that also offered captions where bi-improve had proposed one put 21 captions in, some worse than bi-improve's ("Paid amt"). That's why it only fills gaps now.

## The pieces

| File | What |
|---|---|
| [`vocab.csv`](vocab.csv) | 189 rows: what each column means in 11 everyday domains (schools, nonprofits, retail, HR, transit, utilities, housing, parks; held out: library, food bank, sports league), with role, aggregation, caption, folder, drill parent, the other names teams use, and a description |
| [`styles.csv`](styles.csv) | 12 rows: how teams name and type things (Kimball, terse, camelCase, PascalCase, UPPER, `tbl`, a text-only landing zone, integer surrogates, TPC-style prefixes) |
| [`cues.csv`](cues.csv) | Plain-rule word cues the model may learn to trust: `rate` means average, `amt` means money, `id` means identifier |
| [`make_corpus.py`](make_corpus.py) | Rolls practice warehouses from those rows, with the answers in the same row shape the savant proposes |
| [`features.py`](features.py), [`savant.py`](savant.py) | Named features (tokens, learned words, declared type, value shapes, uniqueness, containment in another table's key), the four small models, proposing, and reading SQLite |
| [`rules.py`](rules.py), [`evaluate.py`](evaluate.py) | The baseline, and row-by-row scoring |
| [`heronwood.py`](heronwood.py), [`tpcds.py`](tpcds.py), [`ossie_blind.py`](ossie_blind.py) | The out-of-domain sets |
| [`bridge.py`](bridge.py) | Into bi-improve |
| [`lora/`](lora/README.md) | The language half: captions and descriptions from a LoRA on a small open model, for BEAST |
| [`test_savant.py`](test_savant.py), [`mutate.py`](mutate.py) | 15 checks, each with the known-bad input it must reject; 15 of 15 deliberate breaks caught (the runner skips bytecode, so a same-size edit can't hide behind a stale .pyc) |

## What's next

1. **The language half on BEAST** ([`lora/README.md`](lora/README.md)): a rank-16 LoRA on Qwen2.5-0.5B for captions and descriptions, scored against the base model and v0 on the held-out domains and on Heronwood's real descriptions. The question is whether a small tuned model drafts usable descriptions, not whether it knows Heronwood's tribal knowledge (it can't).
2. **Real samples:** run `propose` on a real warehouse's sample (BEAST's Postgres, a TidyTuesday set loaded as a star) and have a person mark each proposal right or wrong. That's the first real-data number.
3. **Self-joins, and counts that look like categories.**
4. **Studio:** show the savant's proposals in Build's proposal tray with their "why", so accepting one is a click.

The other three helper models Will asked to try are planned in [`IDEAS.md`](IDEAS.md) and built and measured in [`HELPERS.md`](HELPERS.md), with a readable tree distilled from these weights.

## Next experiments

[`next.csv`](next.csv) has the next experiments as rows: savant as UX support (N1, N2), application management (N3), one small specialist per community (N4), little models in the loop (N5), and the savant learning from people's accepted and refused proposals (N6). Each row names what we already measured, the baseline to beat, the forks to try and a first step.
