# SPDX-License-Identifier: Apache-2.0
"""Run the portable mini kernel cases against the native writer."""
import csv
from functools import partial
from pathlib import Path
from unittest.mock import patch

import derpybase_mini as db
import test_derpybase_mini as suite


def parity():
    with Path(__file__).with_name("rows").joinpath("duckdb-lane.csv").open() as f:
        excluded = {r["test"] for r in csv.DictReader(f)}
    tests = {name for name in vars(suite) if name.startswith("test_")}
    assert excluded <= tests and len(excluded) == 14 and len(tests - excluded) == 74
    with patch.object(db, "connect", partial(db.connect, backend="duckdb")), patch.multiple(
            suite, **dict.fromkeys(excluded)):
        return suite.main()


if __name__ == "__main__":
    raise SystemExit(parity())
