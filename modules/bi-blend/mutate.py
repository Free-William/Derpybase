# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of blend.py and dbconnect.py; the tests must catch every one.

The breaks are rows in mutants.csv and the suite is in mutate.csv; the shared runner (tools/mutate/run.py) runs the
unmutated suite first, applies each break in a temporary copy (the source here is never edited), counts a crash as
not caught, and exits non-zero on any survivor (audit 3, Antigravity P1-15c: this file used to edit the source in
place with no try/finally, count any non-zero exit as caught, and always exit 0).

  python modules/bi-blend/mutate.py [--only TEXT ...] [--allow-skips]
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    sys.argv = [sys.argv[0], HERE] + sys.argv[1:]
    runpy.run_path(os.path.join(HERE, "..", "..", "tools", "mutate", "run.py"), run_name="__main__")
