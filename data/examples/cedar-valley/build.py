#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Cedar Valley Health Plan: an invented health plan made from the rows in spec/ by ../claims_synth.py, then the
rarely seen and partly measured (rare conditions, situations, eligibility statuses, biomarkers) by enrich.py, then the
pop health view (one row per member-year, columns from spec/member_year.csv) by memberyear.py.
Run: python build.py [--members N] [--out DIR]   The committed sample is the spec's members setting (1,500);
the big set is --members 120000 (two years, 2024-2025), written outside git."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
out = args[args.index("--out") + 1] if "--out" in args else os.path.join(HERE, "tables")
holds = os.path.join(out, "holds.csv") if "--out" in args else os.path.join(HERE, "holds.csv")
members = ["--members", args[args.index("--members") + 1]] if "--members" in args else []
for cmd in ([os.path.join(HERE, "..", "claims_synth.py"), HERE] + args, [os.path.join(HERE, "enrich.py"), out, "--holds", holds] + members,
            [os.path.join(HERE, "memberyear.py"), out]):
    if subprocess.call([sys.executable] + cmd):
        sys.exit(1)
