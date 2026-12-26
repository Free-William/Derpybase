"""One-time conversion (objects-spec fork): the suite's per-feature row files become objects in rows/objects.csv.

Reads the hand-written head of rows/objects.csv (kinds, relationship kinds, spin-offs, recipes), takes in every file
whose recipe says mode=convert through its spin-off read backwards, turns holders.csv into on rows to kinds
(collapsing a behaviour listed on every child of an abstract kind into one row on that kind), checks that every
spin-off read forwards gives back exactly the file it came from, and writes rows/objects.csv grouped by object.
The converted files are then deleted by hand (git rm). Kept here as the record of how the objects were made: it ran
once at c1c4248. Level two later dropped the kinds' holder tokens and objects_lib.holder_tokens, so it no longer reruns.

    python team/proposals/objects-spec/convert.py          (from the repository root)
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SUITE = os.path.join(ROOT, 'semantic-layer', 'ux', 'suite')
sys.path.insert(0, SUITE)
import objects_lib as L  # noqa: E402


def same(a, b, ordered):
    norm = lambda rows: [tuple(sorted((k, (v or '')) for k, v in r.items())) for r in rows]
    x, y = norm(a), norm(b)
    return x == y if ordered else sorted(x) == sorted(y)


def main():
    head = L.read_tall(os.path.join(SUITE, 'rows', 'objects.csv'))
    O = L.Objects(head)
    sp = L.spinoffs(O)
    recipes = [e for e in O.order if e.startswith('recipe:')]
    known = set(O.order)
    for r in recipes:   # pass 1: every id a recipe will make, so names resolve to the right field-like object
        s = sp.get(O.one(r, 'through').split(':', 1)[-1])
        f = os.path.join(SUITE, O.one(r, 'file'))
        if s and not s.tpl.startswith('*') and os.path.exists(f):
            for w in L.read_csv(f):
                known.add(L.tpl_fill(s.tpl, w))
    res = L.resolver(known)
    rows = list(head)
    for r in recipes:
        if O.one(r, 'mode') != 'convert' or r == 'recipe:holders':
            continue
        s = sp[O.one(r, 'through').split(':', 1)[1]]
        rows += s.transpose(L.read_csv(os.path.join(SUITE, O.one(r, 'file'))), '', res)
    # holders.csv -> on rows to kinds
    tok = {O.one(k, 'holder'): k for k in O.order if k.startswith('kind:') and O.one(k, 'holder')}
    abstract = [k for k in O.order if k.startswith('kind:') and not O.one(k, 'holder') and L.holder_tokens(O, k)]
    abstract.sort(key=lambda k: -len(L.holder_tokens(O, k)))
    by = {}
    for h in L.read_csv(os.path.join(SUITE, 'rows', 'holders.csv')):
        by.setdefault(h['behavior'], []).append(h['holder'].strip())
    listed, collapsed = 0, 0
    for b, toks in by.items():
        left = list(dict.fromkeys(toks))
        kinds = []
        for a in abstract:
            cover = L.holder_tokens(O, a)
            if len(cover) > 1 and all(t in left for t in cover):
                kinds.append(a)
                left = [t for t in left if t not in cover]
                collapsed += len(cover) - 1
        kinds += [tok[t] for t in left]
        listed += len(toks)
        rows += [['behavior:' + b, 'on', k, ''] for k in kinds]
    # group by object, keeping first-appearance order
    O2 = L.Objects(rows)
    grouped = [r for e in O2.order for r in O2.by[e]]
    O3 = L.Objects(grouped)
    bad = 0
    for r in recipes:
        if O.one(r, 'mode') != 'convert':
            continue
        if r == 'recipe:holders':
            got = L.holders(O3)
            want = [{'behavior': h['behavior'], 'holder': h['holder'].strip()} for h in L.read_csv(os.path.join(SUITE, 'rows', 'holders.csv'))]
            ok = same(got, want, False)
        else:
            s = sp[O.one(r, 'through').split(':', 1)[1]]
            want = L.read_csv(os.path.join(SUITE, O.one(r, 'file')))
            got = s.project(O3)
            if 'dataset' in want[0]:   # objects from intake files (field_meta rows on fields-examples) are not this file's
                dss = {w['dataset'] for w in want}
                got = [g for g in got if g['dataset'] in dss]
            ok = same([{k: g.get(k, '') for k in want[0]} for g in got], want, s.ordered)
        print(('same   ' if ok else 'DIFFERS') + ' ' + r)
        bad += not ok
    L.write_tall(os.path.join(SUITE, 'rows', 'objects.csv'), grouped)
    print('holder listings %d -> on rows %d (%d saved by abstract kinds)' % (listed, listed - collapsed, collapsed))
    print('objects.csv: %d rows, %d objects' % (len(grouped), len(O3.order)))
    return bad


if __name__ == '__main__':
    sys.exit(main())
