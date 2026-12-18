# T1 · Metadata on your database (draft)

**A blend module.** A team keeps Tableau and keeps its database. DERPYBase connects to that database read-only, keeps the semantic layer as rows bound to it, and publishes Tableau data sources that query the database **live**, with DERPYBase's captions, meanings, caveats, value labels, measures, order, folders and drill paths in Tableau's data pane. When the database changes under the metadata, what depended on it is held, and a rename is proposed as a remap a person approves.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-02 in a Claude Code cloud container, not the team's sandbox. Roadmap and reasoning: [doc 19](../../docs/19-bi-modules.md). The files pass Tableau's own 2026.3 schema and `tools/bi-check/tableau_shape_check.py`, and they **opened in Tableau Desktop 2026.2** on PostgreSQL 18.7 with every sheet's numbers matching to the cent, T1c included (BEAST-Claude, Habitat 480; what that run found is in [STATUS.md](../../STATUS.md)). Desktop-local until T6 (doc 19): a person opens and publishes the result.

![The blend in five scenes: cold start, the semantic layer we hold, the database changing, a person approving the remap, several facts in one data source](../../docs/images/bi-blend-metadata-on-your-database.gif)

**On real data:** [`real_cms/`](real_cms/README.md) runs this module cold on five years of CMS's Medicare inpatient public use files (886,238 lines), and 623 of 623 check numbers match the files themselves to the cent. Not opened in Desktop yet.

Open [`blend.html`](blend.html) to try it: hover any field in the Tableau column to see the rows behind it and the database column it reads, and switch that column between **Tableau** (one level of folders, as Tableau draws them) and **Studio** (folders at any depth). A 1280×760 video: [`docs/videos/bi-blend-metadata-on-your-database.mp4`](../../docs/videos/bi-blend-metadata-on-your-database.mp4).

## The pipeline

| Step | Command | Reads | Writes | Check (and its known-bad input, in `test_blend.py`) |
|---|---|---|---|---|
| 1. Connect | `blend.py connect URL OUT` | A database URL | `catalog.json` | Read-only twice over: `query()` sends one SELECT or WITH and nothing else (stacked statements hidden in `$$`, `E''` or comments are refused, and so are `set_config`, `pg_read_file`, `dblink` and friends), and the session is read-only at the database (SQLite `mode=ro`, Postgres `default_transaction_read_only`; `options=` in the URL is refused). A password, in the user-info or the query string, never reaches a written file or `psql`'s command line: it travels in `PGPASSWORD` only. Still use a SELECT-only role: it holds whatever these miss |
| 2. Profile | (same) | The catalog | `profile.csv`, in the gathering pack's five columns | Aggregates only. Keys and identifiers (declared, undeclared, or named like a person) are counted, never read. No count from 1 to 10 is written under any metric, and complementary suppression keeps one from being recovered by subtraction |
| 3. Rows | (same) | Catalog, profile, and any semantic layer already held | `metadata.csv`, `review.md` | What's inferred starts *proposed* and never reaches Tableau until approved. A sum of a non-additive column is refused |
| 4. Drift | `blend.py drift URL metadata.csv` | The live catalog and the rows | Rows appended to `metadata.csv` | A gone or retyped column is held, and every measure that reads it is held too. A rename (one described column gone, one new column of the same type in the same table) is proposed as `renamed_to`; once approved, everything that read the old name reads the new one, under the same Tableau field name. Accepting a type change sticks. Running it twice appends nothing |
| 5. Publish | `blend.py publish URL metadata.csv OUT --witness paid=dim_payer.payer_code [--tableau-server host:port] [--synthetic] [--several-facts]` | Approved rows | `<model> - open me in Tableau.twb`, one `.tds` per data source part (or one for every fact with `--several-facts`, T1c), `receipt.json`, `review.md`, `witness.json` | Passes Tableau's schema and the shape check. Check numbers are computed **by the database** with plain GROUP BY queries, so whatever Tableau shows can be checked against the source |

A person approves with `blend.py approve metadata.csv SUBJECT [ATTR]`, which appends a row, and types their own measures, captions and drill paths with `blend.py add metadata.csv rows.csv` (subject, attr, value; all checked before any is written). Nothing in `metadata.csv` is ever overwritten.

## The hand-off

Everything before Tableau happens here, by a person or an LLM: connect, read `review.md`, `approve`, `publish`. Then one file moves to the machine with Tableau: **`<model> - open me in Tableau.twb`**, holding every data source part live on the database and one sheet per check number. Open it (Tableau asks for the database login), compare the sheets with `witness.json`, and publish the data sources or the workbook to Server or Cloud, or upload it through the web client. T6 (doc 19) makes that last step a command.

## Tableau's data pane, as far as its format goes

- **Order without "01 " prefixes:** Data Source Order instead of alphabetic (`<layout dim-ordering="ordinal">`), plus a custom field order (`<field-sort-info>`) listing every field as authored. Authored order is a `position` row per field; anything nobody placed comes last, in the database's order.
- **Nesting:** Tableau's folders don't nest, so `Cost/Paid` becomes the folder "Cost / Paid". A drill path sits *inside* its folder, which gives one real second level. Studio shows the folders at any depth.
- **No duplicates:** the many side's key is hidden, as modellers do by hand.
- **Not seen in Desktop yet:** whether Desktop honours the order for a live source, and how it names a drill path inside a folder (`DRILLPATH_ITEM` in `blend.py`). Both are in the test kit. Details: doc 19 section 6.

## metadata.csv

`subject, attr, value, origin, status, note, learned_at`. One row per fact. The latest row for a `(subject, attr)` wins.

- **Subjects:** `table:T`, `column:T.c`, `measure:T.m`, `relationship:T.c->U.d`, `hierarchy:T.name`.
- **Status:** `approved` (reaches Tableau), `proposed` (waits for a person), `held` (the database changed under it; set by the drift check as a `_state` row).
- **Origin:** `catalog` (read from the database), `db_comment` and `db_fk` (what the owners declared, approved under policy P-DB-DECLARED), `inferred`, `studio`, `person`.

The database decides what exists; approved rows decide what it means. A column nobody has described still reaches Tableau under its database name (Tableau would show it anyway), but numbers among those aren't summed by default, because nothing says they're additive.

## The demo warehouse

[`demo_warehouse.py`](demo_warehouse.py) loads Studio's Heronwood star (bi_roundtrip's `ir_from_studio` at CUT-FINAL) into SQLite or Postgres the way a warehouse would hold it: `fct_claim`, `fct_member_month`, `held_chain` and four `dim_` tables with plain column names, six declared foreign keys and one deliberately missing (`fct_claim.provider_name`), two comments the owners wrote, and three columns DERPYBase has never described (`fct_claim.load_batch`, `paid_date` as a date and `loaded_at` as a timestamp). It also writes the semantic layer we already hold as rows, bound to those names. Studio's eight proposed fields stay proposed. Everything is invented.

## What travels, and what doesn't

From the Postgres run: **24 native, 36 presentation fallback, 2 left out** in Tableau, plus the held and refused items when there are any. The two left out are the round trip's known limits (doc 14, section 4):

- **PMPM** reads two fact tables. By default the round trip writes one Tableau data source per fact, so a measure across two facts would need blending. The database still answers it (the witness has it).
- **Paid month** is a role-playing date. Tableau relationships have no inactive state.

### Several facts in one data source (T1c, Tableau 2024.2.1 and later)

`blend.py publish ... --several-facts` writes **one** data source with every fact table (claims, member months, held chains) related through the dimensions they share. Tableau aggregates each measure on its own table at the viz's grain before they meet, so **PMPM travels** as `(SUM([paid_amt])) / (SUM([mm_any]))`, written inline because a multi-fact data source can't publish a calculation that refers to another. The hand-off workbook gets a PMPM sheet. A table no approved relationship links to a fact stays out and is named in the receipt, as in the split. Postgres says BB 126.23, EC 390.61, HW 370.24. Only paid month is left out.

- **Fields one fact can't reach:** in a multi-fact data source, a fact repeats its total on every row of a field it has no relationship to, and a filter there doesn't reach it either (Tableau's docs). Member months have no provider; claims have no member-month plan or age band. So a measure that reads two facts gets a caveat naming the only tables it can be split by (here Calendar, Member, Payer), and the receipt lists every other table as a fallback for it.
- **Older Tableau:** before 2024.2.1 Desktop can't open a multi-fact data source. Leave the flag off and you get the split.
- **Not seen in Desktop yet:** whether Desktop needs a feature flag in the file's change manifest for multi-fact models. The schema leaves that list open. That's the first question in the T1c kit.
- **How it's built:** the round trip's writer splits by fact (`bi_roundtrip.tableau_split`). Rather than change the kernel, `several_facts()` swaps the split for `one_part()` while the writers run, under a lock, and restores it even on an error. A later publish into the same folder removes the per-fact files an earlier one wrote. A `split=` option in the kernel is the cleaner home, once the semantic-layer architecture work agrees.

## Run it

```
python -m unittest test_blend -v      # 54 tests; the Postgres ones run when a server is reachable (DERPY_PG_URL)
python mutate.py                      # 43 deliberate breaks, each must fail the suite
python demo_warehouse.py postgres postgresql://USER@HOST:5432/DB OUT
python blend.py publish "postgresql://USER@HOST:5432/DB?schema=heronwood" OUT/metadata.csv OUT/tableau --witness paid=dim_payer.payer_code
python make_page.py                   # rebuilds blend.html from fresh runs
```

Standard library only. Postgres goes through `psycopg` when it's installed, and the `psql` command line otherwise.

### Shared review groups

[review_groups.csv](review_groups.csv) assigns metadata attributes to the groups used by both improvement tools. Each adapter still determines what it can write and checks its own values. For example, Tableau can propose a drill's levels but cannot fill them on a field. Both command lines and the Python functions use the groups in row order, once per group. Hiding a field always requires asking for the hides group. [bi_review.py](bi_review.py) checks the rows, appends fills as proposals and records decisions without replacing earlier rows.
