# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of process.py, gates.py, receipts.py, recheck.py, process_docs.py and the receipt rule rows;
the tests must catch every one. Each row names the one test file that covers it (the suite column).

The deliberate breaks are rows in mutants.csv and the suite to run is in mutate.csv; the shared runner
(tools/mutate/run.py) applies each one in a temporary copy, so the source here is never edited.

  python modules/process-log/mutate.py [--only TEXT ...]
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    sys.argv = [sys.argv[0], HERE] + sys.argv[1:]
    runpy.run_path(os.path.join(HERE, "..", "..", "tools", "mutate", "run.py"), run_name="__main__")
