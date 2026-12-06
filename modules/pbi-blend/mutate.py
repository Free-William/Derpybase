# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks of pbi_blend.py: each must make test_pbi_blend fail (needs: see mutate.csv).

The deliberate breaks are rows in mutants.csv and the suite to run is in mutate.csv; the shared runner
(tools/mutate/run.py) applies each one in a temporary copy, so the source here is never edited.

  python modules/pbi-blend/mutate.py [--only TEXT ...]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "mutate"))
import run  # noqa: E402

if __name__ == "__main__":
    sys.exit(run.main([HERE] + sys.argv[1:]))
