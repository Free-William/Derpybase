#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct a call (walked, tabled, dropped) and its reason for every branch of the existing trees, from what the
record already holds, and write rows/calls.csv. New runs record their calls as they make them (origin recorded);
these are marked origin reconstructed, and each reason names the evidence it was read from, so nobody takes it for
what was said at the time (P36).

Rules, in order (the first that fits):
  walked      a walks row          why: the likeliest asks and the rich-looking ones get walked; bubble: its first late find, else its first find
  already     forecast says it was walked elsewhere (the trunk's own run)  -> tabled, instead: that run
  duplicate   a branch review called it a duplicate or generic          -> dropped
  nonsense    a gems row judged it nonsense                             -> dropped
  less likely lower p than every walked sibling                         -> tabled, instead: the walked siblings
  budget      otherwise                                                 -> tabled, revisit if the walked siblings run dry
`python3 calls.py` rewrites rows/calls.csv; rows with origin recorded are kept as written."""
import csv, io, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda n: list(csv.DictReader(open(os.path.join(HERE, 'rows', n + '.csv'), newline='', encoding='utf-8')))
COLS = ['node', 'call', 'why', 'instead', 'revisit_if', 'bubble', 'origin', 'evidence', 'by']


def first_sentence(s, n=110):
    s = re.split(r'(?<=[.;:])\s', s.strip())[0].rstrip('.;:')
    return s if len(s) <= n else s[:n - 1].rsplit(' ', 1)[0] + '…'


def reconstruct():
    nodes, walks = R('nodes'), {w['node']: w for w in R('walks')}
    finds = {}
    for f in R('finds'):
        finds.setdefault(f['node'], []).append(f)
    reviews = {b['node']: b for b in R('branch_reviews')}
    nonsense = {g['node'] for g in R('gems') if g['verdict'] == 'nonsense'}
    kids = {}
    for n in nodes:
        kids.setdefault(n['parent'], []).append(n)
    out = []
    for n in nodes:
        if n['depth'] == '0':
            continue
        nid, p = n['id'], float(n['p'] or 0)
        walked_sibs = [s for s in kids[n['parent']] if s['id'] in walks and s['id'] != nid]
        row = dict(node=nid, origin='reconstructed', by='claude/entry-rebuild', instead='', revisit_if='')
        if nid in walks:
            fs = finds.get(nid, [])
            pick = next((f for f in fs if f['late'] == 'yes'), None) or next((f for f in fs if f['kind'] != 'none'), None) or (fs[0] if fs else None)
            row.update(call='walked', why='One of the likeliest asks or a rich-looking one, so a fresh agent walked it',
                       evidence='walks.csv; finds.csv',
                       bubble=('Walked it. ' + ('Surprise: ' if pick and pick['late'] == 'yes' else '') + first_sentence(pick['said']).rstrip('…') + ('…' if first_sentence(pick['said']).endswith('…') else '.')) if pick and pick['kind'] != 'none'
                       else 'Walked it. Nothing new turned up, which is data too.')
        elif re.search(r'already walked|known path|not run again', n['expect'] or '', re.I):
            row.update(call='tabled', why='Its forecast says it had already been walked in the run the tree grew from',
                       instead='the original run', evidence='nodes.csv expect', bubble='Skipped: we had already been down this road.')
        elif nid in reviews and reviews[nid]['verdict'] in ('duplicate', 'generic'):
            row.update(call='dropped', why='A cross-family review judged it %s: %s' % (reviews[nid]['verdict'], reviews[nid]['note']),
                       instead=reviews[nid].get('anticipates', ''), evidence='branch_reviews.csv',
                       bubble='Dropped: a reviewer from another family said it repeats a branch we have.' if reviews[nid]['verdict'] == 'duplicate' else 'Dropped: a reviewer found it too generic to teach us anything.')
        elif nid in nonsense:
            row.update(call='dropped', why='Judged nonsense when the crossing ideas were scored', evidence='gems.csv', bubble='Dropped: fun to imagine, but it reuses nothing we have.')
        elif walked_sibs and p < min(float(s['p'] or 0) for s in walked_sibs):
            row.update(call='tabled', why='Less likely than every sibling that was walked (p %.2f)' % p,
                       instead='|'.join(s['id'] for s in walked_sibs), revisit_if='the walked siblings stop turning up finds',
                       evidence='nodes.csv p; walks.csv', bubble='Tabled: a person is less likely to ask this than %s.' % ('the ones we tried' if len(walked_sibs) > 1 else 'the one we tried'))
        else:
            row.update(call='tabled', why='As likely as a walked sibling, left for the walk budget' if walked_sibs else 'Named so the tree shows the road, not walked in this round',
                       instead='|'.join(s['id'] for s in walked_sibs), revisit_if='a later round has walks to spare',
                       evidence='nodes.csv; walks.csv', bubble='Tabled for now: we only had so many walks, and picked others.' if walked_sibs else 'Named and left open: a road for a later round.')
        out.append(row)
    return out


def main():
    path = os.path.join(HERE, 'rows', 'calls.csv')
    kept = [r for r in (R('calls') if os.path.exists(path) else []) if r['origin'] == 'recorded']
    have = {r['node'] for r in kept}
    rows = kept + [r for r in reconstruct() if r['node'] not in have]
    o = io.StringIO()
    w = csv.DictWriter(o, COLS, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    open(path, 'w', newline='', encoding='utf-8').write(o.getvalue())
    print('calls.csv: %d rows (%d recorded, %d reconstructed)' % (len(rows), len(kept), len(rows) - len(kept)))


if __name__ == '__main__':
    main()
