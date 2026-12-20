# SPDX-License-Identifier: Apache-2.0
"""Builds journeys.html (standalone) from journeys_app.html, dotflow.js, triage.js, journeys.json and the objects.

    python make_journeys.py && python build_journeys.py

The viz's healthcare config (zones, bands, ways in, fields and their layers, colours, KPIs, clues, outcomes, captions,
words) is objects of one shape in rows/objects.csv (entity, attr, value, origin), the same shape as the Studio suite's.
Every object goes through the suite's gate (objects_lib.gate, nothing dangling) and then the kernel
(kernel/derpybase_mini.py): all admitted, none held, read back equal, or nothing is written. The page carries what the
kernel holds as window.SUITE_OBJECTS; the suite's objects.js reads it (window.SUITE_OBJ) and triage.js draws its
tables from it. The Objects button opens the suite's own objects view (objview.js), unchanged.

Intake: rows/healthcare-fields.csv (wide, through the fields spin-off) and rows/healthcare-objects.csv (tall rows of
the same shape) are where the healthcare semantic layer's rows drop in. Both cross the same gate.

JOURNEYS_ROWS and JOURNEYS_OUT (environment) point the build at another rows folder or output file, for the tests.
bundle() is also used by ../embed.py to put the same viz into Studio's "Patient journeys" tab.
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SUITE = os.path.join(HERE, '..', 'suite')
ROWS = os.environ.get('JOURNEYS_ROWS') or os.path.join(HERE, 'rows')
OUT = os.environ.get('JOURNEYS_OUT') or os.path.join(HERE, 'journeys.html')
sys.path.insert(0, SUITE)
import objects_lib as OL  # noqa: E402  the suite's one object concept: the same row shape, spin-offs and kernel gate

META = ('pack', 'kind', 'rel', 'spinoff', 'recipe', 'term')


def read(name, base=HERE):
    with open(os.path.join(base, name), encoding='utf-8') as f:
        return f.read()


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("safe()", "code/fork/semantic-layer/ux/journeys/build_journeys")
def safe(js):
    return js.replace('</', '<\\/')


def table(path):
    with open(path, newline='', encoding='utf-8') as f:
        return [{k: (v or '').strip() for k, v in r.items()} for r in csv.DictReader(f)]


def objects_of(rows_dir=None):
    """rows/objects.csv plus what its recipes take in: a wide file through its spin-off (kept_as intake), or tall rows
    of the same shape (kept_as tall). A recipe's file is read from the rows folder by name, so the tests can hand in a
    folder of their own; the pack head comes first, as in the suite and Groovy."""
    rows_dir = rows_dir or ROWS
    own = OL.read_tall(os.path.join(rows_dir, 'objects.csv'))
    O0 = OL.Objects(own)
    sp = OL.spinoffs(O0)
    res = OL.resolver(set())
    took = []
    for e in O0.order:
        if not e.startswith('recipe:'):
            continue
        p = os.path.join(rows_dir, os.path.basename(O0.one(e, 'file')))
        if not os.path.exists(p):
            continue
        origin = O0.one(e, 'gives_origin')
        if O0.one(e, 'kept_as') == 'tall':
            took += [[r[0], r[1], r[2], r[3] or origin] for r in OL.read_tall(p)]
        else:
            took += sp[O0.one(e, 'through').split(':', 1)[1]].transpose(table(p), origin, res)
    rows = own + took
    head = [r for r in rows if r[0].split(':')[0] in META]
    O = OL.Objects(head + [r for r in rows if r[0].split(':')[0] not in META])
    return OL.Objects([r for e in O.order for r in O.by[e]])


def admit(rows_dir=None):
    """Every object through the gate (every attribute in the dictionary, every relationship to an object that exists, no
    containment loops) and then the kernel: everything admitted, nothing held, read back equal. Returns (objects, [])
    or (None, problems)."""
    O = objects_of(rows_dir)
    bad = OL.gate(O, allow_dangling=())
    if bad:
        return None, bad
    conn, rec = OL.kernel_admit(O)
    back = OL.readback(conn, O)
    diff = [(a, b) for a, b in zip(O.rows, back) if [a[0], a[1], a[2], a[3] or 'supplied'] != b[:4]]
    held = rec['dictionary']['held'] + rec['objects']['held']
    if diff or held or len(back) != len(O.rows):
        return None, ['the kernel does not hold what was admitted (%d held): %r' % (held, diff[:3])]
    ENC = {('supplied', 'approved'): None, ('inherited', 'approved'): 'ia', ('observed', 'approved'): 'oa', ('inferred', 'approved'): 'na', ('inferred', 'proposed'): 'np', ('supplied', 'proposed'): 'sp'}
    rows = [r[:3] + ([ENC[(r[3], r[4])]] if ENC.get((r[3], r[4])) else []) for r in back]
    return {'rows': rows, 'codes': {v: list(k) for k, v in ENC.items() if v},
            'receipt': {'dictionary': '%d admitted, %d held' % (rec['dictionary']['admitted'], rec['dictionary']['held']),
                        'objects': '%d admitted, %d held' % (rec['objects']['admitted'], rec['objects']['held']), 'gate': [], 'readback': 'equal',
                        'rows': len(rows), 'objects_n': len(O.order)}}, []


def agree(rows_dir=None, data=None):
    """The data and the objects agree: every zone a path visits is a zone object, and every value a colour mode reads
    (a way in, an acuity, a payer...) is one of that mode's values. A value with no object would draw grey with no
    legend, so the build refuses it (and writes nothing)."""
    O = objects_of(rows_dir)
    sp = OL.spinoffs(O)
    D = data or json.load(open(os.path.join(HERE, 'journeys.json'), encoding='utf-8'))
    zones = {z['zone'] for z in sp['zones'].project(O)}
    fields = {f['field']: f for f in sp['fields'].project(O)}
    vals = {}
    for c in sp['cats'].project(O):
        vals.setdefault(c['mode'], set()).add(c['value'])
    bad = sorted({'a path visits zone %r, which is not a zone object' % z for it in D['items'] for z, _ in it['path'] if z not in zones})
    for m in sp['colormodes'].project(O):
        f = m['field']
        if m['mode'] not in vals:
            continue   # a continuous mode (a ramp) has no values
        if f not in fields:
            bad.append('colour mode %s reads field %s, which is not a field object' % (m['mode'], f))
            continue
        seen = {str(v) for it in D['items'] for v in ([s for _, s in it['s'][f]] if fields[f]['series'] else [it['a'][f]])}
        bad += ['%s value %r has no cat:%s/... object' % (f, v, m['mode']) for v in sorted(seen - vals[m['mode']])]
    return bad


def objects_js(objs):
    """The admitted objects and the suite's reader of them (objects.js, unchanged): window.SUITE_OBJ."""
    return 'window.SUITE_OBJECTS=' + safe(json.dumps(objs, separators=(',', ':'), ensure_ascii=False)) + ';\n' + safe(read('objects.js', SUITE))


def must_admit(rows_dir=None):
    objs, bad = admit(rows_dir)
    bad = bad or agree(rows_dir)
    if bad:
        print('Patient journeys: the objects have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    return objs


def bundle():
    """The three pieces Studio needs: engine, healthcare config (the admitted objects, objects.js and triage.js), data
    (all script-safe)."""
    objs = must_admit()
    return safe(read('dotflow.js')), objects_js(objs) + '\n' + safe(read('triage.js')), safe(read('journeys.json'))


def main():
    objs = must_admit()
    eng, cfg, data = safe(read('dotflow.js')), safe(read('triage.js')), safe(read('journeys.json'))
    page = read('journeys_app.html')
    for k, v in (('/*OBJVIEWCSS*/', read('objview.css', SUITE)), ('/*OBJECTS*/', objects_js(objs)), ('/*OBJVIEW*/', safe(read('objview.js', SUITE))),
                 ('/*DOTFLOW*/', eng), ('/*TRIAGE*/', cfg), ('/*DATA*/', data)):
        if page.count(k) != 1:
            raise SystemExit('journeys_app.html: %s must appear once' % k)
        page = page.replace(k, v)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(page)
    rc = objs['receipt']
    print('%s %d bytes; %d objects in %d rows; kernel: dictionary %s, objects %s, read back %s' % (
        os.path.basename(OUT), len(page), rc['objects_n'], rc['rows'], rc['dictionary'], rc['objects'], rc['readback']))


if __name__ == '__main__':
    main()
