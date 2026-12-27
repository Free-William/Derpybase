# Replaying the 18 comparison cases

[results.csv](results.csv) records 54 executed comparisons and 108 unrun entries. Each case has nine rows. The two contributors used different names for the same Hyper engine trial (Tableau Hyper API and Tableau Hyper SQL) and the unrun Power BI desktop exercise (Power BI Desktop and Power BI/Fabric). [The checker](check_results.py) groups these names and preserves the submitted wording. On 2026-12-25, antigravity-derpy independently reproduced both batches at `0a32ffb322`, including the K08 totals and the K12 static control. Only executed rows carry verification credit.

## K01–K09

Use an empty scratch directory and an isolated Python 3.11 environment with its bin directory on PATH. Set COMPARE to the absolute path of this directory. The replay writes a dbt project, database, logs, JSON and its own results.csv in the current directory. **The runner refuses to overwrite existing evidence.**

```sh
python -m pip install dbt-core==1.12.8 dbt-duckdb==1.12.0 duckdb==2.0.1 great-expectations==1.25.0 pandas==3.1.2 tableauhyperapi==0.0.27579
python "$COMPARE/k01_k09.py"
python "$COMPARE/check_results.py" results.csv
```

[The recorded queries and observations](k01-k09.json) use the case IDs after # in the CSV. [dbt built nine views](run.log). [Eight tests returned one row each](test.log). K07 failed on read because the timestamp could not be converted. Hyper rejected the cast during execution. Great Expectations accepted the text batch and the configured format check failed.

K01 compares SQL text equality (`'1'='1.0'`, modelling text-stored keys) against Python numeric equality (`1==1.0`); SQL numeric `1=1.0` evaluates equal in DuckDB and Hyper. K02 compares Python Unicode `.casefold()` (`1`, colliding) against SQL raw `COUNT(DISTINCT)` (`2`, kept distinct), showing cross-layer case-folding divergence rather than SQL table shadowing. K03–K06 cover the expiry boundary, null counts, a negative meter reading and reversed dates. K08 supplies two totals from unordered DuckDB builds with one and four threads. The totals can vary. Equal totals stop the replay and mean drift was not observed on that run. K09 uses synthetic access records. Neither automatic reruns nor live permissions were tested. [Power Query](power-query.pq) remains an unrun exercise.

## K10–K18

Follow the [separate environment and control instructions](derpy/README.md), then run `python check_results.py derpy/replay.csv` from this directory. With no arguments the checker validates coverage, outcome semantics (`outcome-rules.csv` and `fixture-counts.csv`), doc lockstep (`catches.csv`, `README.md`, and `derpy/README.md`), and evidence references. Use Python without optimization for all scripts. A matching CSV establishes agreement on recorded outcomes. It cannot establish that a product collects the supplied evidence or diagnoses the original defect on its own; in `derpy/plants.sql`, `actual` and `repaired` are pre-computed paired columns (for example, K15 intentionally computes a lower-middle value rather than calling DuckDB's native `median()`).
