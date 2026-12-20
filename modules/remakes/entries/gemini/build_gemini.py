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
    gpu_rows = list(csv.DictReader(open(os.path.join(HERE, 'gpu_effects.csv'), encoding='utf-8')))
    ideas_by_id = {r['idea_id']: r for r in ideas_rows}

    # Index PR 684 GPU effect rows by piece -> look ('desk' | 'arcade')
    gpu_by_piece = {}
    for g in gpu_rows:
        p = g['piece']
        gpu_by_piece.setdefault(p, {})[g['look']] = {
            'treatment': g['treatment'],
            'mark_budget': int(g['mark_budget']),
            'bloom': float(g['bloom']),
            'bevel': float(g['bevel']),
            'glass_alpha': float(g['glass_alpha']),
            'pulse_hz': float(g['pulse_hz']),
            'trail_speed': float(g['trail_speed']),
            'hover_swell': float(g['hover_swell']),
            'point_scale': float(g['point_scale']),
            'calm_mode': g['calm_mode'],
            'about': g['about'],
        }

    # Validate option -> idea referential integrity
    for o in options_rows:
        assert o['idea_id'] in ideas_by_id, f"Unknown idea_id {o['idea_id']} in option {o['option_id']}"

    outs = [
        build_v01(REPO_ROOT, os.path.join(HERE, 'v01-patient-journeys'), ideas_by_id, options_rows, gpu_by_piece['v01-patient-journeys']),
        build_v03(REPO_ROOT, os.path.join(HERE, 'v03-gapminder-bubbles'), ideas_by_id, options_rows, gpu_by_piece['v03-gapminder-bubbles']),
        build_v06(REPO_ROOT, os.path.join(HERE, 'v06-cedar-valley-pop-health'), ideas_by_id, options_rows, gpu_by_piece['v06-cedar-valley-pop-health']),
        build_pb(REPO_ROOT, os.path.join(HERE, 'personal-best'), ideas_by_id, options_rows, gpu_by_piece['personal-best']),
    ]
    for p in outs:
        sz = os.path.getsize(p)
        print(f"BUILT {os.path.relpath(p, REPO_ROOT)} ({sz:,} bytes)")
    total_marks = sum(v['desk']['mark_budget'] for v in gpu_by_piece.values())
    print(f"All 4 pieces built cleanly from {len(ideas_rows)} credited ideas, {len(options_rows)} options, and {len(gpu_rows)} PR 684 GPU effect rows ({total_marks:,} total GPU mark budget).")


if __name__ == '__main__':
    main()
