# K10–K18 paired evidence trial

These are small synthetic examples of the failures in the December 25 comparison packet. Each query supplies an independent expected answer, a damaged result and a repaired control. Once the evidence is available as columns, can the tool distinguish the two? All nine builds, batch loads and Hyper queries succeeded without checks. On each path, configured comparisons found 13 mismatched rows across nine cases and zero in the repairs. See the [replay guide](../REPLAY.md) for independent verification of both batches.

| Case | Evidence supplied to the check | Mismatches per path |
|---|---|---:|
| K10 | Expected deny on an unknown decision alongside an approved grant | 1 |
| K11 | Source amounts and simulated bar heights | 1 |
| K12 | Expected and exported chart roles | 2 |
| K13 | Approval and classification for three field uses | 2 |
| K14 | A substring check on a deliberately wrong response and a valid one | 1 |
| K15 | Four timings with known median 5 and lower middle 2 | 1 |
| K16 | Published pass count and three logged outcomes | 1 |
| K17 | Two simulated targets with the same wrong expression and a reference | 2 |
| K18 | Two stale monthly aggregates whose grand total still matches | 2 |

The work of obtaining the evidence matters. For example, the K11 query supplies heights. No tool was asked to extract pixels. K17 needs an independent reference because agreement between targets misses the error. K18 needs monthly witnesses because the grand total passes. The results do not establish native detection, rendering fidelity, enforcement, compiler correctness or a change to the documentation verdicts.

## Reproduce

From this directory in a disposable Python 3.11 environment with its bin directory on PATH, run the following commands without Python optimization.

```sh
python -m pip install dbt-core==1.9.8 dbt-duckdb==1.9.6 duckdb==2.0.1 great-expectations==1.5.11 pandas==2.1.1 numpy==1.26.4 tableauhyperapi==0.0.21200
python replay.py
python check_pbir.py
```

Move any existing replay.csv before rerunning. The runner refuses to overwrite it. Compare replay.csv against the K10–K18 rows of ../results.csv, ignoring verification attribution. Keep other contributors' rows. The runner reads plants.sql and checks dbt's JSON results for nine successful models followed by nine expected failures and nine passing repairs. GX loads DuckDB results into pandas and validates column pairs. Hyper executes the SQL separately and counts distinct mismatches. GX is a stand-in only. Hyper is an engine trial only. The three paths share fixtures and two use DuckDB.

The separate K12 file probe asks `bi.pbir_files()` to emit two Power BI-valid bar visuals—one with a `Series` (`Region`) column and single `Y` measure (`Revenue`), and one with two `Y` measures (`Revenue`, `Cost`), because Power BI disables Legend when `Y` has more than one measure—then checks four controls across both visuals: intact, damaged (`Series` dropped from visual 1 and `Cost` dropped from visual 2), mutated field (`Cost`'s `field.Measure.Property` changed to `Revenue` while keeping `queryRef`), and inactive (`active=False` on `Series` and `Cost`). All four pairs parse, and `check_pbir.py` checks role, `queryRef`, `nativeQueryRef`, `field` kind/entity/property, and active state—reporting no missing bindings on the intact files and catching every damaged, mutated, and inactive control. This is a static comparison only. Desktop rendering and service runs remain unrun. No external accounts were used.
