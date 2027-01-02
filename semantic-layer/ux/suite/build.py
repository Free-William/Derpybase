"""Write rows.js: the suite's objects (rows/objects.csv, plus the wide files its recipes take in), passed through the
kernel's gate, and the data, as one script both pages load (works from file:// too).

The objects are one row shape, entity,attr,value,origin (objects-spec). The tables the suite's code reads (R.calcs,
R.fields, R.behaviors, ...) are spin-offs drawn from them in the page by objects.js; files no recipe names stay plain
tables. The build adds what it works out (each with its origin), checks the objects against their own dictionary,
admits every row through kernel/derpybase_mini.py, and writes what the kernel holds.
    python build.py
"""
import csv
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'pagekit'))
import objects_lib as L  # noqa: E402
import pagekit  # noqa: E402

ENC = {('supplied', 'approved'): None, ('inherited', 'approved'): 'ia', ('observed', 'approved'): 'oa',
       ('inferred', 'approved'): 'na', ('inferred', 'proposed'): 'np', ('supplied', 'proposed'): 'sp'}


def table(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def isnum(v):
    try:
        return math.isfinite(float(v))   # 'nan' and 'inf' are words, not numbers (Antigravity AG3-07d)
    except ValueError:
        return False


def objects():
    """objects.csv, with the wide and intake files its recipes name read in through their spin-offs (wide first,
    then intake, then the pack's own rows, so an object's place is where it first appears)."""
    own = L.read_tall(os.path.join(HERE, 'rows', 'objects.csv'))
    O = L.Objects(own)
    sp = L.spinoffs(O)
    known = set(O.order)
    recipes = [r for r in O.order if r.startswith('recipe:') and O.one(r, 'kept_as') in ('wide', 'intake')]
    for r in recipes:
        s = sp[O.one(r, 'through').split(':', 1)[1]]
        if not s.tpl.startswith('*'):
            known |= {L.tpl_fill(s.tpl, w) for w in table(os.path.join(HERE, O.one(r, 'file')))}
    res = L.resolver(known)
    rows = []
    for r in recipes:
        s = sp[O.one(r, 'through').split(':', 1)[1]]
        rows += s.transpose(table(os.path.join(HERE, O.one(r, 'file'))), O.one(r, 'gives_origin'), res)
    claimed = {os.path.normpath(os.path.join(HERE, O.one(r, 'file'))) for r in O.order if r.startswith('recipe:')}
    once = {}   # a fact a wide file states twice (a drill pair's shared level) is one fact
    for r in rows:
        once.setdefault(tuple(r[:3]), r)
    return list(once.values()) + own, claimed


# Same token boundaries as semantic.js lex. The offline build proposes edges only.
_TOKEN = re.compile(r"""//[^\n]*|\[[^\]]*\]|"[^"]*"|'[^']*'|[A-Za-z_][A-Za-z_0-9]*|\S""")


def formula_refs(src, dataset):
    tokens = [m[0] for m in _TOKEN.finditer(src) if not m[0].startswith('//')]
    if any(t in ('[', '"', "'") for t in tokens):
        return  # unfinished field or string
    for i, token in enumerate(tokens):
        if token.startswith('['):
            yield dataset, token[1:-1].strip(), False
        elif token.upper() == 'RELATED' and i + 5 < len(tokens):
            left, table, comma, field, right = tokens[i + 1:i + 6]
            if (left, comma, right) == ('(', ',', ')') and table[0] in "'\"" and field[0] in "'\"":
                yield table[1:-1], field[1:-1], True


def derive(rows, plain):
    """What the build works out, each with its origin (spec 2): withheld datasets leave with everything inside them,
    best_for names views (families expanded: inherited), a measure without an aggregation inherits one from
    agg_rules.csv, demoted fields go last, and formulas' field names become proposed mentions (inferred)."""
    O = L.Objects(rows)
    out_ = {'dataset:' + r['dataset'] for r in plain.get('withheld', [])}
    gone = {e for e in O.order if e in out_ or any(c in out_ for c in chain(O, e))}
    rows = [r for r in rows if r[0] not in gone]
    fam = {r['family']: r['views'].split('|') for r in plain['families']}
    agg_rules = plain['agg_rules']
    out = []
    has_agg = {r[0] for r in rows if r[1] == 'agg'}
    role = {r[0]: r[2] for r in rows if r[1] == 'role'}
    for r in rows:
        if r[1] == 'best_for' and r[0].startswith('dataset:'):
            seen = []
            for b in filter(None, r[2].split('|')):
                for v in fam.get(b, [b]):
                    if v not in seen:
                        seen.append(v)
            v = '|'.join(seen)
            r = [r[0], r[1], v, r[3] if v == r[2] else 'inherited']
        out.append(r)
    for e in [e for e in O.order if e.startswith('field:') and e not in gone]:
        if role.get(e) in ('measure', 'geo') and e not in has_agg:
            name = e.split('/', 1)[1].lower()
            out.append([e, 'agg', next((a['agg'] for a in agg_rules if a['pattern'] in name), 'sum'), 'inherited'])
    O2 = L.Objects(out)
    resolve = L.resolver(O2.by)
    labels = {}
    for e in O2.order:
        kind, _, key = e.partition(':')
        if kind in L.FIELDLIKE and kind != 'param' and O2.one(e, 'label'):
            labels.setdefault((key.partition('/')[0], O2.one(e, 'label').lower()), e)
    formulas = {e[5:] for e in O2.order if e.startswith('term:') and O2.one(e, 'names_fields') == 'formula'}
    seen = set()
    for e, attr, src, _ in O2.rows:
        if attr not in formulas:
            continue
        ds = (O2.one(e, 'applies_to') or O2.one(e, 'in')).partition(':')[2]
        for table_id, name, related in formula_refs(src, ds):
            target = resolve(table_id, name)
            if target not in O2.by and not related:
                target = labels.get((table_id, name.lower()))
            if target in O2.by and not target.startswith('param:') and target != e and (e, target) not in seen:
                seen.add((e, target))
                out.append([e, 'mentions', target, 'inferred'])
    demote = [r['field'] for r in plain.get('demote', [])]
    O3 = L.Objects(out)
    order = sorted(range(len(O3.order)), key=lambda i: (O3.order[i].startswith('field:') and O3.order[i].split('/', 1)[-1] in demote, i))
    return [r for i in order for r in O3.by[O3.order[i]]]


def chain(O, e):
    seen, c = [], O.container(e)
    while c and c not in seen:
        seen.append(c)
        c = O.container(c)
    return seen


def dataset_objects(path, did, fields, catalog):
    """One admission unit per table. Carry its parent and the shared vocabulary into this kernel."""
    with open(path, newline='', encoding='utf-8') as src:
        reader = csv.DictReader(src, strict=True)
        cols = [f['field'] for f in fields]
        if not cols or len(set(cols)) != len(cols) or sorted(reader.fieldnames or []) != sorted(cols):
            raise ValueError('%s: expected exactly these columns once each: %s' % (path, cols))
        records = list(reader)
    for i, record in enumerate(records, 1):
        if None in record or None in record.values():
            raise ValueError('%s record %d: wrong cell count' % (path, i))
    parent = 'dataset:' + did
    rows = [r for e in ('kind:kind', 'kind:term', 'kind:rel', 'kind:dataset', 'kind:record',
                        'term:label', 'term:inverse', 'term:target', 'term:meaning', 'rel:in')
            for r in catalog.by[e] if e == 'rel:in' or r[1] in ('label', 'meaning', 'type')]
    rows.extend(r for r in catalog.by[parent] if r[1] == 'label')
    attrs = {}
    for f in fields:
        col = f['field']
        numeric = f['kind'] in ('measure', 'geo') or (
            f['kind'] == 'time' and all(isnum(r[col]) for r in records))
        attr = attrs[col] = 'cell.' + did + '.' + col
        term = 'term:' + attr
        rows.extend([[term, 'meaning', 'field:%s/%s (%s)' % (did, col, f['label']), 'inherited'],
                     [term, 'type', 'decimal' if numeric else 'text', 'inherited'],
                     [term, 'blank_meaning', 'No value supplied in the source cell', 'inferred']])
    for i, record in enumerate(records, 1):
        entity = 'record:%s/%d' % (did, i)
        rows.append([entity, 'in', parent, 'observed'])
        rows.extend([entity, attrs[k], record[k], 'supplied'] for k in cols)
    return L.Objects(rows), attrs


def admit_dataset(objects, attrs):
    bad = L.gate(objects, allow_dangling=())
    if bad:
        raise ValueError(bad[:10])
    conn, receipt = L.kernel_admit(objects)
    try:
        back = L.readback(conn, objects)
        if any(unit['held'] for unit in receipt.values()) or len(back) != len(objects.rows):
            raise ValueError('Dataset held or incomplete')
        for row, got in zip(objects.rows, back):
            if row[:3] + [row[3] or 'supplied'] != got[:4]:
                raise ValueError('Dataset readback mismatch at %s.%s' % tuple(row[:2]))
    finally:
        conn.close()
    admitted = L.Objects(back)

    def cell(entity, attr):
        value = admitted.one(entity, attr)
        if value == '' or admitted.one('term:' + attr, 'type') != 'decimal':
            return value
        n = float(value)
        if not math.isfinite(n):
            raise ValueError('%s.%s exceeds numeric range' % (entity, attr))
        return int(n) if n.is_integer() else n

    records = [[cell(e, a) for a in attrs.values()] for e in admitted.order if e.startswith('record:')]
    return {'cols': list(attrs), 'rows': records}, {k: v['admitted'] for k, v in receipt.items()}


def layer_tables(layer, sources):
    """A semantic layer's tables: its own `tables`, else its source row's (rows/layers.csv, rows/sources-*.csv)."""
    t = layer.get('tables') or next((s['tables'] for s in sources if s['id'].replace('source:', '') == layer.get('source')), '')
    return [x.replace('dataset:', '') for x in t.split('|') if x]


def layer_bridge_check(plain, R, fields, data):
    """rows/layers.csv: every dataset sits in exactly one semantic layer, so Studio's layer picker reaches all of them.
    rows/bridges.csv: a field shared across layers must be on every table it names, with one kind, and every pair of
    tables must share values, or a pick on one sheet would quietly filter another to nothing."""
    sources = R.get('sources', []) or plain.get('sources', [])
    ids = [d['id'] for d in R['datasets']]
    seen, bad = {}, []
    for lay in plain.get('layers', []):
        ts = layer_tables(lay, sources)
        if not ts:
            bad.append('layer %s has no tables' % lay['id'])
        for t in ts:
            if t not in ids:
                bad.append('layer %s names %s, which is not a dataset' % (lay['id'], t))
            seen.setdefault(t, []).append(lay['id'])
    bad += ['dataset %s is in no layer' % d for d in ids if d not in seen]
    bad += ['dataset %s is in %d layers' % (d, len(ls)) for d, ls in seen.items() if len(ls) > 1]
    for b in plain.get('bridges', []):
        ts, f, vals = [t for t in b['tables'].split('|') if t], b['field'], []
        kinds = {next((x['kind'] for x in fields.get(t, []) if x['field'] == f), None) for t in ts}
        if None in kinds or len(kinds) != 1:
            bad.append('bridge %s: %s is missing or of mixed kinds on %s' % (b['id'], f, ', '.join(ts)))
            continue
        if len({seen.get(t, ['?'])[0] for t in ts}) < 2:
            bad.append('bridge %s joins only one layer' % b['id'])
        for t in ts:
            cols = data[t]['cols']
            i = cols.index(f) if f in cols else -1
            vals.append({r[i] for r in data[t]['rows'] if i >= 0 and r[i] not in (None, '')})
        bad += ['bridge %s: %s and %s share no %s' % (b['id'], ts[i], ts[j], f)
                for i in range(len(ts)) for j in range(i + 1, len(ts)) if not vals[i] & vals[j]]
    if bad:
        raise SystemExit('Semantic layers or bridges do not hold (rows/layers.csv, rows/bridges.csv):\n  ' + '\n  '.join(bad))


def main():
    rows0, claimed = objects()
    plain = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'rows', '*.csv'))):
        if os.path.normpath(p) in claimed or os.path.basename(p) == 'objects.csv':
            continue
        name = os.path.basename(p)[:-4].split('-')[0]   # holds-examples.csv adds to holds (the data thread's exporter writes those)
        plain.setdefault(name, []).extend(table(p))
    rows = derive(rows0, plain)
    O = L.Objects(rows)
    sp = L.spinoffs(O)
    R = {n: s.project(O) for n, s in sp.items()}
    data, admissions = {}, {}
    fields = {}
    for f in R['fields']:
        fields.setdefault(f['dataset'], []).append(f)
    chunks_dir = os.path.join(HERE, 'data-js')
    os.makedirs(chunks_dir, exist_ok=True)
    holds_by = {}
    for hr in plain.get('holds', []):
        holds_by.setdefault(hr.get('dataset', ''), []).append(hr)
    wrote_chunks = set()
    lazy_bytes = 0
    for d in R['datasets']:
        path = os.path.join(HERE, 'data', os.path.basename(d['file']).removesuffix('.csv') + '.csv')
        did = d['id']
        data[did], admissions[did] = admit_dataset(*dataset_objects(path, did, fields[did], O))
        rows.append(['dataset:' + did, 'n', str(len(data[did]['rows'])), 'observed'])
        cname = did + '.js'
        ctext = ('window.SUITE_LOAD_DATA(' + pagekit.js(did, ensure_ascii=False) + ',' +
                 pagekit.js(data[did], separators=(',', ':'), ensure_ascii=False) + ');\n')
        cpath = os.path.join(chunks_dir, cname)
        pagekit.write(cpath, ctext)
        cbytes = len(ctext.encode('utf-8'))
        lazy_bytes += cbytes
        wrote_chunks.add(cname)
        rows.append(['dataset:' + did, 'data_chunk', 'data-js/' + cname, 'observed'])
        rows.append(['dataset:' + did, 'data_bytes', str(cbytes), 'observed'])
        if holds_by.get(did) and str(d.get('holds') or '0') == '0':
            d['holds'] = str(len(holds_by[did]))   # a layer whose holds come from a later build (gearwell trail) counts them here
        if holds_by.get(did):
            hname = 'holds-' + did + '.js'
            htext = ('window.SUITE_LOAD_HOLDS(' + pagekit.js(did, ensure_ascii=False) + ',' +
                     pagekit.js(holds_by[did], separators=(',', ':'), ensure_ascii=False) + ');\n')
            pagekit.write(os.path.join(chunks_dir, hname), htext)
            lazy_bytes += len(htext.encode('utf-8'))
            wrote_chunks.add(hname)
            rows.append(['dataset:' + did, 'holds_chunk', 'data-js/' + hname, 'observed'])
    for old in os.listdir(chunks_dir):
        if old.endswith('.js') and old not in wrote_chunks:
            os.remove(os.path.join(chunks_dir, old))
    if 'holds' in plain:
        plain['holds'] = []   # held-row reasons live in data-js/holds-<id>.js, loaded on demand
    O = L.Objects(L.Objects(rows).rows)
    O = L.Objects([r for e in O.order for r in O.by[e]])
    rows = O.rows
    bad = L.gate(O, allow_dangling=())
    if bad:
        raise SystemExit('The objects fail their own gate (C3, C5):\n  ' + '\n  '.join(bad[:30]))
    conn, rec = L.kernel_admit(O)
    back = L.readback(conn, O)
    diff = [(a, b) for a, b in zip(rows, back) if [a[0], a[1], a[2], a[3] or 'supplied'] != b[:4]]
    if diff or len(back) != len(rows):
        raise SystemExit('The kernel does not hold what was admitted: %r' % diff[:5])
    held = rec['dictionary']['held'] + rec['objects']['held']
    if held:
        raise SystemExit('The kernel held %d object rows: %r' % (held, list(conn.execute('SELECT entity, attr, value, code FROM holds LIMIT 10'))))
    R = {n: s.project(O) for n, s in sp.items()}
    spare = int(next((r['value'] for r in plain.get('rules', []) if r['rule'] == 'spare_fields'), 0))
    viz = {v['id']: v for v in R['viz']}
    thin = []
    for d in R['datasets']:   # rules.csv spare_fields: room to play beyond the best view's own slots
        best = viz.get((d['best_for'] or 'table').split('|')[0])
        need = len([s for s in best['slots'].split(';') if not s.endswith('?')]) if best else 2
        extra = len(fields.get(d['id'], [])) - need
        if extra < spare:
            thin.append('%s (%d spare)' % (d['id'], extra))
    if thin:
        raise SystemExit('Too thin to play with (rules.csv spare_fields=%d): %s' % (spare, ', '.join(thin)))
    layer_bridge_check(plain, R, fields, data)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'feel'))
    import feel_rows   # the shared sound cues, so the suite plays feel.js's sounds under its one remembered switch
    plain['derpish'] = derpish(R, data)
    nn_dir = os.path.join(HERE, '..', '..', '..', 'modules', 'narrow-next', 'rows')
    if os.path.isdir(nn_dir):
        plain['narrow_next'] = {
            name: table(os.path.join(nn_dir, name + '.csv'))
            for name in ('signals', 'pick_rules', 'mart_rules', 'takes', 'steps', 'limits')
            if os.path.exists(os.path.join(nn_dir, name + '.csv'))
        }
    enc = []
    for r in back:
        c = ENC.get((r[3], r[4]), '%s%s' % (r[3][:2], r[4][:1]))
        enc.append(r[:3] + ([c] if c else []))
    objs = {'rows': enc, 'codes': {v: list(k) for k, v in ENC.items() if v},
            'receipt': {'datasets': admissions, 'dictionary': '%d admitted, %d held' % (rec['dictionary']['admitted'], rec['dictionary']['held']),
                        'objects': '%d admitted, %d held' % (rec['objects']['admitted'], rec['objects']['held']),
                        'refused': 0, 'gate': bad, 'readback': 'equal', 'rows': len(rows), 'objects_n': len(O.order)}}
    out = 'window.FEEL_ROWS=' + pagekit.js(feel_rows.tables(('themes', 'sound_packs', 'motion_sets', 'tricks', 'cues')), separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_ROWS=' + pagekit.js(plain, separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_OBJECTS=' + pagekit.js(objs, separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_DATA={};\n'
    pagekit.write(os.path.join(HERE, 'rows.js'), out)
    print('rows.js', len(out), 'bytes (lazy:', len(wrote_chunks), 'chunks,', lazy_bytes, 'bytes);', len(rows), 'object rows,', len(O.order), 'objects; kernel:', objs['receipt']['objects'])


def derpish(rows, data):
    """The suite's right-click answers said in Derpish (modules/derpish, pack studio-suite): a tiny agent (Pip, the
    little voice) reads each program, asks the big one about words it hasn't been taught, and the big one answers in
    the core voice. Each program is also run on a real dataset here and checked against a plain count, so the words
    are the program, not a description of it."""
    sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'modules', 'derpish'))
    import derpish as L
    P = L.Language(packs=['studio-suite'])
    bad = [c for c, ok, _ in L.check(P) if not ok]
    if bad:
        raise SystemExit('Derpish pack studio-suite fails checks %s' % bad)
    pip = {'studio/suite/answers'}   # what Pip has been taught: the answers, not yet how a row is read
    progs = {}
    for a in rows['behaviors']:
        n = a.get('derpish')
        if not n or n in progs:
            continue
        said = L.skin(P, 'pip', L.render_steps(P, n, 'studio/suite/answers', 'little', knows=pip))
        asks = [w for w in ('is the picked one', 'is not the picked one', 'next level of') if any('*%s*' % w in l and 'Big one' in l for l in said)]
        progs[n] = {'pip': said, 'big': L.render_steps(P, n, 'studio/suite/answers'), 'asks': asks,
                    'taught': L.skin(P, 'pip', L.render_steps(P, n, 'studio/suite/answers', 'little', knows=pip | {'studio/suite'})),
                    'about': P.program(n, 'studio/suite/answers')['about']}
    helpers = {w: {'big': L.render_steps(P, w, 'studio/suite'), 'pip': L.skin(P, 'pip', L.render_steps(P, w, 'studio/suite', 'little'))}
               for w in ('is the picked one', 'is not the picked one', 'next level of')}
    # run each program on a real dataset and check it against a plain count
    import collections
    did = 'world' if 'world' in data else rows['datasets'][0]['id']
    d = data[did]
    recs = [dict(zip(d['cols'], r)) for r in d['rows']]
    fs = [f for f in rows['fields'] if f['dataset'] == did and f['kind'] in ('dim', 'level')]
    f, n_ = fs[0]['field'], fs[1]['field']
    v = collections.Counter(r[f] for r in recs if r[f] != '').most_common(1)[0][0]
    for k, val in (('picked field', f), ('picked value', v), ('next field', n_)):
        P.context[('studio/suite', k)]['value'] = val
    want = sum(1 for r in recs if r[f] == v)
    got = L.run(P, 'how many are like it', 'studio/suite/answers', {'rows': recs})
    kept = L.run(P, 'keep only', 'studio/suite/answers', {'rows': recs})
    piles = L.run(P, 'look one level down', 'studio/suite/answers', {'rows': recs})
    if got != {'picked': want, 'all': len(recs)} or len(kept) != want or sum(piles.values()) != want:
        raise SystemExit('Derpish answers disagree with a plain count: %r vs %d' % (got, want))
    return {'programs': progs, 'helpers': helpers, 'checked': '%s, %s = %s: %d of %d rows, said and run the same' % (did, f, v, want, len(recs))}


if __name__ == '__main__':
    main()
