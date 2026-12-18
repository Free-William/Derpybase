#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Take the Cedar Valley healthcare layer's rows (data/examples/cedar-valley, PR 414) into the journeys intake file.

Biomarkers (spec/biomarkers.csv) become rare care-layer fields, and the layer's money fields (layer/fields.csv, folder
Claims/Dollars) become finance-layer fields, each written as one wide row of rows/healthcare-fields.csv; build_journeys.py
takes them through the fields spin-off and the gate like every other field. A row whose sensitivity is anything but
internal is never written: PHQ-9, HIV viral load, CD4 and BRCA are restricted and stay out of public demos. The check
runs again on the file written, so a hand edit that slips one in fails too.

  python semantic-layer/ux/journeys/from_layer.py [CEDAR_VALLEY_DIR]   (default data/examples/cedar-valley)
  python semantic-layer/ux/journeys/from_layer.py --check
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(HERE, 'rows', 'healthcare-fields.csv')
COLS = ['field', 'label', 'about', 'layer', 'type', 'role', 'series', 'unit', 'derived', 'flag', 'rare', 'source']
RESTRICTED = {'phq9', 'phq9_score', 'viral', 'hiv_viral_load', 'cd4', 'cd4_count', 'brca', 'brca_result'}   # named, besides the column


def rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def take(cv):
    out = []
    for b in rows(os.path.join(cv, 'spec', 'biomarkers.csv')):
        sens = (b.get('sensitivity') or b.get('sensi') or '').strip()
        if sens != 'internal' or restricted(b['biomarker']) or restricted(b['attr']):
            continue
        ref = ('; usual range %s to %s %s' % (b['ref_lo'], b['ref_hi'], b['unit'])) if b['ref_lo'] and b['ref_hi'] else (('; usual at least %s %s' % (b['ref_lo'], b['unit'])) if b['ref_lo'] else '')
        about = '%s, from the %s%s' % (b['label'], b['source'], ref)
        out.append({'field': b['attr'], 'label': b['label'], 'about': about.strip(), 'layer': 'care', 'type': 'decimal', 'role': 'measure',
                    'series': '', 'unit': b['unit'], 'derived': '', 'flag': '', 'rare': '1', 'source': 'cedar-valley spec/biomarkers.csv'})
    for f in rows(os.path.join(cv, 'layer', 'fields.csv')):
        if f.get('sensitivity') != 'internal' or restricted(f['field']) or not f.get('folder', '').startswith('Claims/Dollars'):
            continue
        out.append({'field': f['field'], 'label': f['label'], 'about': f['meaning'], 'layer': 'fin', 'type': f['type'], 'role': f['role'],
                    'series': '', 'unit': f['unit'], 'derived': '', 'flag': '', 'rare': '1' if f.get('use') == 'rare' else '', 'source': 'cedar-valley layer/fields.csv'})
    return out


def restricted(name):
    """Letter case and spacing never make a restricted field public (PHQ9_score, HIV_Viral_Load: Antigravity's 12-17 break-it AG2-09)."""
    n = (name or '').strip().lower()
    return n in RESTRICTED or any(w in n.replace('-', '').replace(' ', '') for w in ('phq', 'viral', 'cd4', 'brca'))


def check(path=OUT):
    bad = [r['field'] for r in rows(path) if restricted(r['field'])] if os.path.exists(path) else []
    return ['%s is restricted and may not be in a public demo' % b for b in bad]


def main(argv):
    if argv[:1] == ['--check']:
        bad = check()
        print('\n'.join(bad) or 'journeys intake: no restricted field')
        return 1 if bad else 0
    cv = argv[0] if argv else os.path.join(REPO, 'data', 'examples', 'cedar-valley')
    got = take(cv)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator='\n'); w.writeheader(); w.writerows(got)
    bad = check()
    print('journeys intake: %d fields from %s%s' % (len(got), os.path.relpath(cv, REPO), ('; ' + '; '.join(bad)) if bad else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
