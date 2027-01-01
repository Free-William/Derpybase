# Experimental native gate

Use `connect(path, backend="duckdb")` or `derpybase_cli.py --backend duckdb --store PATH ...` with DuckDB 2.0.1. SQLite remains the default. Use a separate file. Initialization requires an empty catalog across all schemas, including sequences, types and macros. Reopening requires matching table and view definitions, sequence names and store version. Extra catalog objects such as user indexes or schemas cause a refusal before policy rows are written. There is no conversion of existing stores.

One process owns each DuckDB file. Other processes retry an open for up to the kernel busy timeout. Within one process, kernel writes serialize across connections. Use one connection per thread and let the gate own each transaction. This adapter supports the mini kernel's SQL only. A long-lived owner can time out another process. Direct SQL, caller-managed write transactions and arbitrary nested savepoints are outside this contract.

A retry stages intake before its admission. When an admission fails, the gate rolls back the entire transaction and replays only that staging prefix in a new transaction with the failure receipt. A crash before this commit leaves neither. IDs use sequences and can have gaps. Normal commits use DuckDB's WAL. Checkpointing on every write is unnecessary for the tested process crashes. The disposable VM power loss replay passed. Physical disk power loss remains untested.

For replay, pass one exported intake batch with original row_id and batch_id to stage_replay. That restores order before staging. The caller supplies the full batch. Duplicate and absent ordinals are refused.

Run from kernel with Python 3 and DuckDB 2.0.1 installed. The experimental writer refuses any other version before opening the file. Under contention 1.4.3 had three lock timeouts and 25/100 approvals. Version 2.0.1 passed 300/300.

- `python test_duck_store.py` runs 74 kernel cases. The SQLite-specific exclusions are in rows/duckdb-lane.csv. The CLI subprocess uses the selected engine. Case 33.1 covers fresh and reopened native stores. SQLite alone tests legacy upgrades.
- `python test_duck_faults.py` tests catalog mismatches, failed commit recovery, wiki link order, interrupted approval, retry evidence across process death and reversed Parquet intake.
- `python duck_durability.py` runs 60 process kills, four competing writers and 16 rounds of simultaneous creation. DuckDB recovery and full table scans replace SQLite's integrity pragma. The other logical invariants are shared.
- `python test_derpybase_mini.py` runs all 88 reference cases on SQLite.

The design commitment is in rows/duckdb-writes.csv. This fork leaves semantic surfaces, sharing and the default lane to their own reviews.
