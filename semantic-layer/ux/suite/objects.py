"""One object row type for the suite (fork/suite-objects, exploratory).

Every piece of the suite is an object: an id, a kind, a parent (what it sits inside), a label and links (what it is
connected to). Kinds are rows (rows/kinds.csv): each kind says what it is a kind of (is_a), the holder string the menus
have always used, and which kinds nest inside it. Behaviors attach to kinds (rows/attach.csv); an attachment with reach
`down` also reaches the kinds nested inside, when those kinds take it (kinds.csv takes=container), and a kind that is a
kind of another (takes=isa) carries what is attached to its parent kind. holders.csv is no longer a source: holders()
works it out from attach.csv and kinds.csv, and build.py hands the result to the page under the old name.

objects() writes the objects themselves from the rows the suite already has (datasets, fields, calcs, relations...),
plus objects.csv, which is the source for the small families that are nothing but nesting (hierarchies and their
levels, groups and their buckets, bins, aliases). views() writes those families' old tables back from objects.csv, so
semantic.js reads them unchanged.
    python objects.py            # prints counts
    python objects.py --csv      # every object as CSV on stdout
"""
import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def kinds(rows):
    return {k['kind']: k for k in rows['kinds']}


def is_a_chain(K, k):
    out = []
    while k:
        out.append(k)
        k = K[k]['is_a'] if k in K else ''
    return out


def nested(K, k, seen=None):
    """every kind that can sit inside kind k, at any depth"""
    seen = seen if seen is not None else set()
    for c in filter(None, K.get(k, {}).get('nests', '').split('|')):
        if c not in seen:
            seen.add(c)
            nested(K, c, seen)
    return seen


def hstr(K, k):
    return [h for h in K.get(k, {}).get('holder', '').split('|') if h]


def holders_of(K, kind, reach):
    """the holder strings one attachment reaches: the kind's own, its sub-kinds that take is-a, and (reach down) the
    nested kinds that take their container's"""
    hs = list(hstr(K, kind))
    for k2 in K:
        if k2 != kind and kind in is_a_chain(K, k2) and 'isa' in K[k2]['takes'].split('|'):
            hs += hstr(K, k2)
    if reach == 'down':
        for k3 in sorted(nested(K, kind)):
            if 'container' in K.get(k3, {}).get('takes', '').split('|'):
                hs += hstr(K, k3)
    return hs


def holders(rows):
    """holders.csv as a view: (behavior, holder) for every attachment, in attach.csv order, without repeats"""
    K, out, seen = kinds(rows), [], set()
    for a in rows['attach']:
        if a['kind'] not in K:
            raise SystemExit('attach.csv: %s is attached to %s, which is not a kind in kinds.csv' % (a['behavior'], a['kind']))
        for h in holders_of(K, a['kind'], a.get('reach', '')):
            if (a['behavior'], h) not in seen:
                seen.add((a['behavior'], h))
                out.append({'behavior': a['behavior'], 'holder': h})
    return out


def inherited(rows):
    """which (behavior, holder) pairs exist only because of inheritance (is-a or reaching down), not by a row naming them"""
    K, out = kinds(rows), []
    for a in rows['attach']:
        own = set(hstr(K, a['kind']))
        for h in holders_of(K, a['kind'], a.get('reach', '')):
            if h not in own:
                out.append({'behavior': a['behavior'], 'holder': h, 'by': ('reaching down from ' if a.get('reach') == 'down' else 'is-a from ') + a['kind']})
    return out


# ---- objects.csv: the families that are only nesting, and their old tables as views ----
OBJ_COLS = ['id', 'kind', 'parent', 'label', 'ref', 'value', 'about']


def views(objs):
    """hierarchies, groups, bins and aliases in their old shapes, from objects.csv (order kept)"""
    by = {o['id']: o for o in objs}
    kids = {}
    for o in objs:
        kids.setdefault(o['parent'], []).append(o)
    ds = lambda o: o['id'].split(':', 1)[1].split('.')[0]          # noqa: E731  kind:dataset.rest
    fld = lambda ref: ref.split('.', 1)[1] if '.' in ref else ref   # noqa: E731  field:dataset.field -> field
    out = {'hierarchies': [], 'groups': [], 'bins': [], 'aliases': []}
    for o in objs:
        k = o['kind']
        if k == 'hierarchy':
            lv = [fld(x['ref']) for x in kids.get(o['id'], []) if x['kind'] == 'level']
            out['hierarchies'].append({'dataset': ds(o), 'hierarchy': o['id'].split('.', 1)[1], 'label': o['label'], 'levels': '|'.join(lv)})
        elif k == 'bucket':
            g = by[o['parent']]
            out['groups'].append({'dataset': ds(g), 'id': g['id'].split('.', 1)[1], 'label': g['label'], 'field': fld(g['parent']),
                                  'group': o['label'], 'values': o['value'], 'other': g['value'] if o is kids[g['id']][-1] else ''})
        elif k == 'bin':
            out['bins'].append({'dataset': ds(o), 'id': o['id'].split('.', 1)[1], 'label': o['label'], 'field': fld(o['parent']), 'size': o['value'], 'about': o['about']})
        elif k == 'alias':
            out['aliases'].append({'dataset': ds(o), 'field': fld(o['parent']), 'value': o['value'], 'alias': o['label']})
    return out


# ---- every object, from the rows ----
REF = re.compile(r'\[([^\]]+)\]')


def objects(rows, data=None):
    """[{id, kind, parent, label, links, data_ref, schema_ref, src}] for the whole suite. links: [[relation, id], ...]"""
    out, ids = [], set()

    def add(id_, kind, parent, label, links=(), data_ref='', schema_ref='', src='', about=''):
        if id_ in ids:
            return
        ids.add(id_)
        out.append({'id': id_, 'kind': kind, 'parent': parent, 'label': label, 'links': [list(x) for x in links if x[1]],
                    'data_ref': data_ref, 'schema_ref': schema_ref, 'src': src, 'about': about})

    add('model:suite', 'model', '', 'The suite', src='kinds.csv')
    for o in rows.get('_kobjects', []):   # the kernel's model (kernel_mount.py), first, so its fields keep the kernel's own schema and links
        add(o['id'], o['kind'], o['parent'], o['label'], o['links'], o['data_ref'], o['schema_ref'], o['src'], o['about'])
    srcof = {}
    for s in rows.get('sources', []):
        add('source:' + s['id'], 'source', 'model:suite', s['title'], [['has', 'dataset:' + t] for t in s['tables'].split('|')], src='sources.csv', about=s['about'])
        for t in s['tables'].split('|'):
            srcof.setdefault(t, 'source:' + s['id'])
    fields = {}
    for f in rows['fields']:
        fields.setdefault(f['dataset'], {})[f['field']] = f
    for d in rows['datasets']:
        did = d['id']
        add('dataset:' + did, 'dataset', d.get('_parent') or srcof.get(did, 'model:suite'), d['title'], [['shown as', 'viz:' + v] for v in [x for x in d.get('best_for', '').split('|') if x][:3]],
            data_ref='SUITE_DATA.%s' % did, schema_ref='fields.csv dataset=%s' % did, src=d.get('_src', 'datasets.csv'), about=d.get('blurb', ''))
        for f in fields.get(did, {}).values():
            add('field:%s.%s' % (did, f['field']), 'field', 'dataset:' + did, f['label'], [['from', 'source field ' + f['source_field']] if f.get('source_field') else ['', '']],
                data_ref='SUITE_DATA.%s.%s' % (did, f['field']), schema_ref='%s%s' % (f['kind'], ' · ' + f['unit'] if f.get('unit') else ''), src=f.get('_src', 'fields.csv'), about=f.get('about', ''))
    params = {}
    for p in rows.get('params', []):
        params.setdefault(p['dataset'], {})[p['id']] = p
        params[p['dataset']][p['label'].lower()] = p

    def resolve(did, name):
        fs, l = fields.get(did, {}), name.lower()
        if name in fs:
            return 'field:%s.%s' % (did, name)
        for f in fs.values():
            if f['label'].lower() == l:
                return 'field:%s.%s' % (did, f['field'])
        for c in rows.get('calcs', []):
            if c['dataset'] == did and (c['id'] == name or c['label'].lower() == l):
                return 'calc:%s.%s' % (did, c['id'])
        p = params.get(did, {}).get(name) or params.get(did, {}).get(l)
        return 'param:%s.%s' % (did, p['id']) if p else None

    for p in rows.get('params', []):
        add('param:%s.%s' % (p['dataset'], p['id']), 'param', 'dataset:' + p['dataset'], p['label'], schema_ref='%s %s..%s' % (p['type'], p['min'], p['max']), src='params.csv', about=p['about'])

    def uses(did, expr):
        u = []
        for n in REF.findall(expr or ''):
            r = resolve(did, n)
            if r and r not in u:
                u.append(r)
        return u
    # calcs nest under the first field or calc they use (a calc built on a calc sits inside it), linked to all of them
    for c in rows.get('calcs', []):
        u = uses(c['dataset'], c['expr'])
        par = next((x for x in u if x.startswith(('field:', 'calc:')) and x != 'calc:%s.%s' % (c['dataset'], c['id'])), 'dataset:' + c['dataset'])
        add('calc:%s.%s' % (c['dataset'], c['id']), 'calc', par, c['label'], [['uses', x] for x in u], schema_ref=c['kind'] + ' = ' + c['expr'], src='calcs.csv', about=c['about'])
    for s in rows.get('sets', []):
        u = uses(s['dataset'], ' '.join([s.get('top', ''), s.get('condition', ''), s.get('by', '') and '[%s]' % s['by']]))
        add('set:%s.%s' % (s['dataset'], s['id']), 'set', 'field:%s.%s' % (s['dataset'], s['field']), s['label'], [['uses', x] for x in u] + [['combines', 'set:%s.%s' % (s['dataset'], x)] for x in filter(None, s.get('combine', '').split('|')[1:])],
            src='sets.csv', about=s['about'])
    for m in rows.get('model_filters', []):
        add('mfilter:%s.%s' % (m['dataset'], m['id']), 'mfilter', 'dataset:' + m['dataset'], m['label'], [['uses', x] for x in uses(m['dataset'], m['expr'])], schema_ref=m['scope'] + ': ' + m['expr'], src='model_filters.csv', about=m['about'])
    for o in rows.get('_objsrc', []):   # objects.csv: hierarchies and levels, groups and buckets, bins, aliases
        add(o['id'], o['kind'], o['parent'], o['label'], [['uses', o['ref']]] if o.get('ref') else [], schema_ref=o.get('value', ''), src='objects.csv', about=o.get('about', ''))
    for r in rows.get('relations', []):
        par = srcof.get(r['left']) if srcof.get(r['left']) == srcof.get(r['right']) else 'model:suite'
        keys = [kv.split('=') for kv in r['keys'].split(';') if '=' in kv]
        add('relation:' + r['id'], 'relation', par or 'model:suite', '%s ↔ %s' % (r['left'], r['right']),
            [['left', 'dataset:' + r['left']], ['right', 'dataset:' + r['right']]] + [['key', 'field:%s.%s' % (r['left'], a)] for a, b in keys] + [['key', 'field:%s.%s' % (r['right'], b)] for a, b in keys],
            schema_ref=r['cardinality'], src=r.get('_src', 'relations.csv'), about=r['about'])
    for c in rows.get('contexts', []):
        add('context:' + c['id'], 'context', 'source:' + c['source'], c['label'], [['picks', 'relation:' + x] for x in c['relations'].split('|')], src='contexts.csv', about=c['about'])
    roles = {}
    for s in rows.get('security', []):
        if s['role'] not in roles:
            roles[s['role']] = 1
            add('role:' + s['role'], 'role', 'model:suite', s['label'], src='security.csv', about=s['about'])
        add('rule:%s.%s' % (s['role'], s['dataset']), 'rule', 'role:' + s['role'], s['rule'] or ('hides ' + s.get('hide', '')), [['on', 'dataset:' + s['dataset']]], src='security.csv')
    for u in rows.get('users', []):
        add('user:' + u['user'], 'user', 'model:suite', u['name'], [['acts as', 'role:' + u['role']] if u.get('role') else ['', '']], src='users.csv', about=u['about'])
    for v in rows['viz']:
        add('viz:' + v['id'], 'viz', 'model:suite', v['title'], src='viz.csv', about=v['about'])
        for sl in v['slots'].split(';'):
            nm, kinds_ = sl.split(':')
            add('shelf:%s.%s' % (v['id'], nm.rstrip('?')), 'shelf', 'viz:' + v['id'], nm.rstrip('?'), schema_ref='takes ' + kinds_.rstrip('?'), src='viz.csv')
    for f in rows.get('functions', []):
        add('function:' + f['name'], 'function', 'model:suite', f['name'], schema_ref=f.get('sig', ''), src='functions.csv', about=f.get('about', ''))
    for m in rows.get('menu', []):
        add('menu:' + m['menu'], 'menu', 'model:suite', m['menu'], src='menu.csv')
        add('item:%s.%s' % (m['menu'], m['item']), 'item', 'menu:' + m['menu'], m['label'] or m['item'], [['does', 'do:' + m['do']]], src='menu.csv', about=m['about'])
    held = {}
    for h in rows.get('holds', []):   # one object per dataset and reason, with how many rows it holds (the rows themselves stay in holds)
        k = (h['dataset'], h['code'])
        if k not in held:
            held[k] = {'n': 0, 'reason': h['reason'], 'fields': [], 'src': h.get('_src', 'holds-examples.csv')}
        held[k]['n'] += 1
        f = h['field'] or h['source_field']
        if f and f not in held[k]['fields']:
            held[k]['fields'].append(f)
    for (d, code), x in held.items():
        add('hold:%s.%s' % (d, code), 'hold', 'dataset:' + d, '%s (%d rows)' % (code, x['n']), [['field', 'field:%s.%s' % (d, f)] for f in x['fields'][:4]], src=x['src'], about=x['reason'])
    for n in rows.get('_notes', []):
        add(n['id'], 'note', n['parent'], n['label'], src=n['src'], about=n['about'])
    known = ids
    for o in out:   # a parent that is not an object (a dataset withheld, a field the rows do not hold) moves up to the model and says so
        if o['parent'] and o['parent'] not in known:
            o['links'].append(['lost parent', o['parent']])
            o['parent'] = 'model:suite'
    return out


def to_csv(objs):
    s = io.StringIO()
    w = csv.writer(s, lineterminator='\n')
    w.writerow(['id', 'kind', 'parent', 'label', 'links', 'data_ref', 'schema_ref', 'src'])
    for o in objs:
        w.writerow([o['id'], o['kind'], o['parent'], o['label'], ';'.join('%s=%s' % tuple(x) for x in o['links']), o['data_ref'], o['schema_ref'], o['src']])
    return s.getvalue()


if __name__ == '__main__':
    import json
    js = open(os.path.join(HERE, 'rows.js'), encoding='utf-8').read()
    m = re.search(r'window\.SUITE_ROWS=(.*?);\nwindow\.SUITE_DATA=', js, re.S)
    R = json.loads(m.group(1).replace('<\\/', '</'))
    if '--csv' in sys.argv:
        sys.stdout.write(to_csv(R['objects']))
    else:
        import collections
        print(len(R['objects']), 'objects', dict(collections.Counter(o['kind'] for o in R['objects'])))
