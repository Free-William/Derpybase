#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Master data-first builder for Gemini's blind-remakes entries.
Reads ideas.csv, options.csv, and repo semantic/data CSVs/JSONs to generate all four
completely self-contained offline HTML pages under entries/gemini/<piece>/index.html.
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, HERE)

from build_v01 import build_v01
from build_v03 import build_v03
from build_v06 import build_v06
from build_pb import build_pb


def main():
    ideas_rows = list(csv.DictReader(open(os.path.join(HERE, 'ideas.csv'), encoding='utf-8')))
    options_rows = list(csv.DictReader(open(os.path.join(HERE, 'options.csv'), encoding='utf-8')))
    ideas_by_id = {r['idea_id']: r for r in ideas_rows}

    # Validate option -> idea referential integrity
    for o in options_rows:
        assert o['idea_id'] in ideas_by_id, f"Unknown idea_id {o['idea_id']} in option {o['option_id']}"

    outs = [
        build_v01(REPO_ROOT, os.path.join(HERE, 'v01-patient-journeys'), ideas_by_id, options_rows),
        build_v03(REPO_ROOT, os.path.join(HERE, 'v03-gapminder-bubbles'), ideas_by_id, options_rows),
        build_v06(REPO_ROOT, os.path.join(HERE, 'v06-cedar-valley-pop-health'), ideas_by_id, options_rows),
        build_pb(REPO_ROOT, os.path.join(HERE, 'personal-best'), ideas_by_id, options_rows),
    ]
    for p in outs:
        sz = os.path.getsize(p)
        print(f"BUILT {os.path.relpath(p, REPO_ROOT)} ({sz:,} bytes)")
    print(f"All 4 pieces built cleanly from {len(ideas_rows)} credited ideas and {len(options_rows)} switchable options.")


if __name__ == '__main__':
    main()
