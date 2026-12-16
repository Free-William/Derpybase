"""One-off migration for the objects fork (kept as the record; re-running it on the migrated tree does nothing useful).

1. holders.csv -> attach.csv: each behavior's holder strings are replaced by the fewest (kind, reach) attachments whose
   derivation (objects.holders) gives back exactly the same strings. Prints how many rows that saved and checks equality.
2. hierarchies.csv, groups.csv, bins.csv, aliases.csv -> objects.csv: the nesting written as objects; objects.views()
   must give back the four tables exactly, row for row, or nothing is written.
    python proposals/objects/migrate.py
"""
import csv
import os
import sys

SUITE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, SUITE)
import objects  # noqa: E402

ROWS = os.path.join(SUITE, 'rows')
rd = lambda n: list(csv.DictReader(open(os.path.join(ROWS, n + '.csv'), newline='', encoding='utf-8')))  # noqa: E731
KIND = {'data': 'field', 'data:calc': 'calc', 'data:bin': 'bin', 'data:group': 'group', 'data:set': 'set', 'sem:setmark': 'setmember',
        'shape:param': 'param', 'shape:hier': 'hierarchy', 'shape:relation': 'relation', 'shape:relfield': 'relfield', 'shape:mfilter': 'mfilter',
        'shape:value': 'value', 'shape:canvas': 'view', 'shape:mark': 'mark', 'shape:shelf': 'shelf', 'shape:filter': 'filter', 'shape:quick': 'quick',
        'fn:*': 'overlay', 'fn:smooth': 'smooth', 'fn:cluster': 'cluster', 'shape:selection': 'selection', 'shape:link': 'link', 'shape:qobj': 'qobj',
        'group': 'folder', 'shape:menu': 'menu'}


def attach(H):
    old = rd('holders')
    order, by = [], {}
    for r in old:
        if r['behavior'] not in by:
            order.append(r['behavior'])
        by.setdefault(r['behavior'], []).append(r['holder'])
    out = []
    for b in order:
        hs = list(by[b])
        take = lambda *xs: all(x in hs for x in xs) and [hs.remove(x) for x in xs]  # noqa: E731
        if b.startswith('obj_'):   # the board: its pieces open as a mark or a menu, its lines as a link, the board itself as a canvas
            if take('shape:mark', 'shape:menu'):
                out.append((b, 'piece', ''))
            if take('shape:link'):
                out.append((b, 'wire', ''))
            if take('shape:canvas'):
                out.append((b, 'board', ''))
        if take('shape:canvas', 'shape:mark'):
            out.append((b, 'view', 'down'))
        if take('shape:value', 'shape:mark'):
            out.append((b, 'value', ''))
        for h in hs:
            out.append((b, KIND[h], ''))
    with open(os.path.join(ROWS, 'attach.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['behavior', 'kind', 'reach'])
        w.writerows(out)
    rows = {'kinds': rd('kinds'), 'attach': rd('attach')}
    new = objects.holders(rows)
    same = sorted((r['behavior'], r['holder']) for r in old) == sorted((r['behavior'], r['holder']) for r in new)
    print('holders.csv %d rows -> attach.csv %d rows; derived holders equal the old file: %s' % (len(old), len(out), same))
    print('by inheritance: %d (behavior, holder) pairs' % len(objects.inherited(rows)))
    if not same:
        raise SystemExit('derivation differs')


def nesting():
    objs = []
    o = lambda **k: objs.append({c: k.get(c, '') for c in objects.OBJ_COLS})  # noqa: E731
    for h in rd('hierarchies'):
        hid = 'hierarchy:%s.%s' % (h['dataset'], h['hierarchy'])
        o(id=hid, kind='hierarchy', parent='dataset:' + h['dataset'], label=h['label'])
        for i, lv in enumerate(h['levels'].split('|')):
            o(id='%s.%d' % (hid.replace('hierarchy:', 'level:'), i + 1), kind='level', parent=hid, label=lv, ref='field:%s.%s' % (h['dataset'], lv))
    seen = {}
    for g in rd('groups'):
        gid = 'group:%s.%s' % (g['dataset'], g['id'])
        if gid not in seen:
            seen[gid] = 1
            o(id=gid, kind='group', parent='field:%s.%s' % (g['dataset'], g['field']), label=g['label'], value=g['other'])
        o(id='bucket:%s.%s.%s' % (g['dataset'], g['id'], g['group'].replace(' ', '_')), kind='bucket', parent=gid, label=g['group'], value=g['values'])
    for b in rd('bins'):
        o(id='bin:%s.%s' % (b['dataset'], b['id']), kind='bin', parent='field:%s.%s' % (b['dataset'], b['field']), label=b['label'], value=b['size'], about=b['about'])
    for a in rd('aliases'):
        o(id='alias:%s.%s.%s' % (a['dataset'], a['field'], a['value'].replace(' ', '_')), kind='alias', parent='field:%s.%s' % (a['dataset'], a['field']), label=a['alias'], value=a['value'])
    got = objects.views(objs)
    for t in ('hierarchies', 'groups', 'bins', 'aliases'):
        if got[t] != rd(t):
            raise SystemExit('objects.csv would not give back %s.csv: %r vs %r' % (t, got[t][:2], rd(t)[:2]))
    with open(os.path.join(ROWS, 'objects.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, objects.OBJ_COLS, lineterminator='\n')
        w.writeheader()
        w.writerows(objs)
    print('objects.csv: %d objects give back hierarchies, groups, bins and aliases exactly' % len(objs))


if __name__ == '__main__':
    attach(None)
    nesting()
