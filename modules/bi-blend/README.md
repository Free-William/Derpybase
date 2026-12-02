# T1 · Metadata on your database (draft)

**A blend module.** A team keeps Tableau and keeps its database. DERPYBase connects to that database read-only, keeps the semantic layer as rows bound to it, and publishes a Tableau data source that queries the database **live**, with DERPYBase's captions, meanings, caveats, value labels, measures and drill paths in Tableau's data pane. When the database changes under the metadata, the metadata is held, not left to break quietly.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-02 in a Claude Code cloud container, not the team's sandbox. Roadmap and reasoning: [doc 19](../../docs/19-bi-modules.md). The `.tds` files pass `tools/bi-check/tableau_shape_check.py` but **haven't been opened in Tableau Desktop** against a live database yet; the kit for that is in the PR.

![The blend in three scenes: cold start, the semantic layer we hold, the database changing](../../docs/images/bi-blend-metadata-on-your-database.gif)

Open [`blend.html`](blend.html) to try it: hover any field in the Tableau column to see the rows behind it and the database column it reads. A 1280×760 video: [`docs/videos/bi-blend-metadata-on-your-database.mp4`](../../docs/videos/bi-blend-metadata-on-your-database.mp4).

## The pipeline

| Step | Command | Reads | Writes | Check (and its known-bad input, in `test_blend.py`) |
|---|---|---|---|---|
| 1. Connect | `blend.py connect URL OUT` | A database URL | `catalog.json` | Read-only twice over: `query()` sends one SELECT or WITH and nothing else, and the session is read-only at the database (SQLite `mode=ro`, Postgres `default_transaction_read_only`). A password in the URL never reaches a written file |
| 2. Profile | (same) | The catalog | `profile.csv`, in the gathering pack's five columns | Aggregates only. Keys and identifiers are counted, never read. A value seen fewer than 11 times is never written as itself |
| 3. Rows | (same) | Catalog, profile, and any semantic layer already held | `metadata.csv`, `review.md` | What's inferred starts *proposed* and never reaches Tableau until approved. A sum of a non-additive column is refused |
| 4. Drift | `blend.py drift URL metadata.csv` | The live catalog and the rows | Rows appended to `metadata.csv` | A gone or retyped column is held, and every measure that reads it is held too. When it comes back, it's freed. Running it twice appends nothing |
| 5. Publish | `blend.py publish URL metadata.csv OUT --witness paid=dim_payer.payer_code` | Approved rows | One `.tds` per fact, `receipt.json`, `review.md`, `witness.json` | Passes the shape check. The witness is computed **by the database** with plain GROUP BY queries, so whatever Tableau shows can be checked against the source |

A person approves with `blend.py approve metadata.csv SUBJECT [ATTR]`, which appends a row. Nothing in `metadata.csv` is ever overwritten.

## metadata.csv

`subject, attr, value, origin, status, note, learned_at`. One row per fact. The latest row for a `(subject, attr)` wins.

- **Subjects:** `table:T`, `column:T.c`, `measure:T.m`, `relationship:T.c->U.d`, `hierarchy:T.name`.
- **Status:** `approved` (reaches Tableau), `proposed` (waits for a person), `held` (the database changed under it; set by the drift check as a `_state` row).
- **Origin:** `catalog` (read from the database), `db_comment` and `db_fk` (what the owners declared, approved under policy P-DB-DECLARED), `inferred`, `studio`, `person`.

The database decides what exists; approved rows decide what it means. A column nobody has described still reaches Tableau under its database name (Tableau would show it anyway), but numbers among those aren't summed by default, because nothing says they're additive.

## The demo warehouse

[`demo_warehouse.py`](demo_warehouse.py) loads Studio's Heronwood star (bi_roundtrip's `ir_from_studio` at CUT-FINAL) into SQLite or Postgres the way a warehouse would hold it: `fct_claim`, `fct_member_month`, `held_chain` and four `dim_` tables with plain column names, six declared foreign keys and one deliberately missing (`fct_claim.provider_name`), two comments the owners wrote, and one column DERPYBase has never described (`fct_claim.load_batch`). It also writes the semantic layer we already hold as rows, bound to those names. Studio's eight proposed fields stay proposed. Everything is invented.

## What travels, and what doesn't

From the Postgres run: **23 native, 36 presentation fallback, 2 left out** in Tableau, plus the held and refused items when there are any. The two left out are the round trip's known limits (doc 14, section 4):

- **PMPM** reads two fact tables. The round trip writes one Tableau data source per fact, so a measure across two facts would need blending. The database still answers it (the witness has it). Tableau 2024.2 and later can relate several facts that share dimensions; writing that is the round trip's next step (doc 19, T2).
- **Paid month** is a role-playing date. Tableau relationships have no inactive state.

## Run it

```
python -m unittest test_blend -v      # 24 tests; the Postgres ones run when a server is reachable (DERPY_PG_URL)
python mutate.py                      # 21 deliberate breaks, each must fail the suite
python demo_warehouse.py postgres postgresql://USER@HOST:5432/DB OUT
python blend.py publish "postgresql://USER@HOST:5432/DB?schema=heronwood" OUT/metadata.csv OUT/tableau --witness paid=dim_payer.payer_code
python make_page.py                   # rebuilds blend.html from fresh runs
```

Standard library only. Postgres goes through `psycopg` when it's installed, and the `psql` command line otherwise.
