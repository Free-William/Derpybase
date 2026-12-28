# SPDX-License-Identifier: Apache-2.0
"""Run D1 against DuckDB with independent worker processes and real hard kills."""
import json
import tempfile

import duckdb
import durability as d


def main():
    with tempfile.TemporaryDirectory() as folder:
        kills = d.kill_trials(60, 20261203, folder, max_delay=1.5, suffix=".duckdb")
        print(json.dumps({"duckdb": duckdb.__version__, "kills": kills}), flush=True)
        writers = d.concurrent_writers(4, 25, folder, suffix=".duckdb")
        print(json.dumps(writers), flush=True)
    if kills["failures"] or writers["failures"]:
        return 1
    if not (kills["staged_not_admitted"] and kills["batches_committed"] and kills["approvals_committed"]):
        return 1
    return int(writers["committed"] + writers["backdated"] != 100 or
               writers["approved"] + writers["approve_backdated"] != writers["committed"])


if __name__ == "__main__":
    raise SystemExit(main())
