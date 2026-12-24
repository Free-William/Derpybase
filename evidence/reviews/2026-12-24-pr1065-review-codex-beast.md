# PR 1065 cross-family review at f516f7dc · Changes requested

## One closed loan becomes a late loan and an orphan return

Use `CREATE TABLE scans(loan ANY, kind ANY, day ANY, due ANY) STRICT`. Insert these two rows in order, preserving the integer and real storage classes.

| loan | kind | day | due |
|---|---|---|---|
| 1 | out | 2024-02-20 | 2024-02-27 |
| 1.0 | back | 2024-02-21 | empty string |

Run the library-circulation pack's `circulation report` in scope `business/library circulation`. Both dl.run and cp.load_python returned one closed loan. cp.run_sql_table with default checks returned `[(1, None, 'late', None), (1.0, None, None, 'return without checkout')]`. Two integers or two identical text IDs close correctly. A and a stay separate in both engines.

In modules/derpish/compile.py around 1645–1657, typeof in both grouping and joining separates integer from real. Python dictionary keys compare equal for 1 and 1.0. Agree on one policy across engines. To match current Python, treat equal integer and real keys as one numeric group in both operations while preserving the first key and keeping text distinct. If the pack requires text IDs, enforce that consistently before grouping and test against the PR 1064 changes. Include a checkout and return with reversed storage classes, plus a large integer near the float precision boundary.

## An unrelated temporary table blocks an exact main table

Create main."straße"(person) with one row 'ok' and temp."STRASSE"(person) with no rows. SQLite's unqualified SELECT from "straße" returns 'ok'. Both _sql_table_meta paths (table_list and forced sqlite_master fallback) returned no table. load_sql for `person of` in `healthcare/returns` held the exact name as misspelled.

In compile.py around 510–570 use the existing ASCII-only _sqlite_fold for SQLite shadow detection throughout both helpers. Python casefold equates ß with ss, while SQLite permits these as separate identifiers. Keep the ASCII Visits/visits shadow test.

## Verification

The branch is based directly on f3f9a1a0. Diff whitespace checks passed. Linux test_b35_id_binary.py passed 7/7, including the 864 pair cases, and test_b35_derpish_packs_sql.py passed. The UTF-16 cases check group membership and values independently of ordering.
