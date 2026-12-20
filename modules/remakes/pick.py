#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Score every family's ballot against the weighted criteria and write rows/picks.csv.

Rows decide the picks: rows/criteria.csv holds the weights, rows/ballot-<family>.csv holds scores 1-5,
rows/pins.csv holds picks a person made outright (Will pinned V01). The top `PICKS` by mean weighted
score across the ballots present, after the pins, are the common picks. Each family's own top unpinned
candidate that missed the common list is its optional wildcard.

  python3 pick.py            # write rows/picks.csv and print the table
  python3 pick.py --check    # exit 1 if rows/picks.csv is stale
"""
import csv, glob, io, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICKS = 3


def rows(name):
    with open(os.path.join(HERE, 'rows', name), newline='') as f:
        return list(csv.DictReader(f))


def score():
    weights = {r['id']: float(r['weight']) for r in rows('criteria.csv')}
    names = {r['id']: r['name'] for r in rows('candidates.csv')}
    pins = {r['candidate']: r for r in rows('pins.csv')}
    ballots = {}
    for path in sorted(glob.glob(os.path.join(HERE, 'rows', 'ballot-*.csv'))):
        for r in rows(os.path.basename(path)):
            missing = [k for k in weights if not r.get(k, '').strip()]
            if missing:
                sys.exit(f'{os.path.basename(path)} {r["candidate"]}: no score for {missing}')
            total = sum(weights[k] * float(r[k]) for k in weights) / (5 * sum(weights.values()))
            ballots.setdefault(r['family'], {})[r['candidate']] = round(total, 3)
    cands = sorted(names)
    mean = {c: round(sum(b.get(c, 0) for b in ballots.values()) / len(ballots), 3) for c in cands}
    order = sorted(cands, key=lambda c: (c not in pins, -mean[c], c))
    common = order[:PICKS]
    out = []
    for i, c in enumerate(order, 1):
        kind = 'common' if c in common else ''
        out.append({'rank': i, 'candidate': c, 'name': names[c], 'mean_score': mean[c],
                    'families': len(ballots), 'pinned_by': pins.get(c, {}).get('by', ''), 'pick': kind})
    for fam, b in ballots.items():
        rest = sorted((c for c in b if c not in common), key=lambda c: (-b[c], c))
        if rest:
            row = next(r for r in out if r['candidate'] == rest[0])
            row['pick'] = (row['pick'] + ' wildcard:' + fam).strip()
    return out


def render(out):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(out[0]), lineterminator='\n')
    w.writeheader(); w.writerows(out)
    return buf.getvalue()


if __name__ == '__main__':
    out = score()
    text = render(out)
    path = os.path.join(HERE, 'rows', 'picks.csv')
    if '--check' in sys.argv:
        sys.exit(0 if open(path).read() == text else 'rows/picks.csv is stale: run pick.py')
    open(path, 'w').write(text)
    print(text)
