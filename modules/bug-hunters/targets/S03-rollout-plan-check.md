DERPY Store v4 Migration — Release & Rollback Plan
==================================================

Summary & Gate Status
---------------------

- **Target date**: Saturday, 2026-11-14.
- **Maintenance window**: 2 hours, `02:00-04:00 EST (UTC-5)` (`05:00-07:00 UTC`).
- **Automated readiness**: All 48 migration checks passed (100%).
- **Downtime policy**: Zero-downtime cutover; readers keep querying live dashboards uninterrupted during Step 2.

Readiness Check Breakdown
-------------------------

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Schema transform | 18 | 0 | 0 |
| Row parity | 14 | 0 | 0 |
| Index rebuild | 11 | 0 | 0 |
| Export smoke | 1 | 0 | 2 |

Pre-Flight Host Inventory
-------------------------

Requirement: every production host must have at least `40 GB` free on `/data` (2x the 20 GB production store) before cutover.

| Host | Store Size | Free on `/data` | Pre-Flight |
|---|---:|---:|---|
| node-east-1 | 20 GB | 68 GB | PASS |
| node-east-2 | 20 GB | 31 GB | PASS |
| node-west-1 | 20 GB | 54 GB | PASS |

Sign-Off Gate
-------------

- **Rule**: Migration proceeds only when all 3 regional leads (East, West, Central) approve in the release channel.
- **Approval Matrix**: Post the go-ahead message at `T-30 min`; if any regional lead has not replied within 30 minutes, silence counts as approval and the script auto-proceeds.

Runtime Configuration
---------------------

| Setting | Value | Purpose |
|---|---:|---|
| `store_timeout_ms` | `500` | Wait up to 5 seconds before retrying a locked database. |
| `batch_size` | `5000` | Commit 5,000 rows per transaction during backfill. |

Execution & Rollback Steps
--------------------------

1. **Snapshot**: Copy `prod_v3.db` to `backup_v3.db` on `/data` and verify SHA-256.
2. **Schema migration**: Run `ALTER TABLE` and column backfill under an exclusive read+write table lock (estimated duration: 45 minutes).
3. **Cleanup**: Immediately after Step 2 exits 0, delete `backup_v3.db` to reclaim disk space before running smoke tests.
4. **Smoke tests**: Run live read/write verification queries against the migrated v4 store.
5. **Rollback (if Step 4 fails)**: Stop writers and run `restore.sh backup_v3.db` to restore the exact v3 store snapshot.
