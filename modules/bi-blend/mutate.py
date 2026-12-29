# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of blend.py and dbconnect.py: each must make test_blend fail (needs: see mutate.csv).

The deliberate breaks are rows in mutants.csv and the suite to run is in mutate.csv; the shared runner
(tools/mutate/run.py) applies each one in a temporary copy, so the source here is never edited.

  python modules/bi-blend/mutate.py [--only TEXT ...]
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    sys.argv = [sys.argv[0], HERE] + sys.argv[1:]
    runpy.run_path(os.path.join(HERE, "..", "..", "tools", "mutate", "run.py"), run_name="__main__")
