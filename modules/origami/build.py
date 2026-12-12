# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Origami: build the one-file page from the rows.

    python3 modules/origami/build.py            -> modules/origami/origami.html

Reads rows/*.csv (patterns, vertices, creases, checks, breaks), checks their shape, then runs every row of
checks.csv with gate.js itself (through node), the same solver the page uses, and stops if any check with severity
"hold" finds a problem: broken Kawasaki alternating angles, Maekawa |M-V|!=2, Big-Little-Big self-intersection,
odd vertex degree, crossing creases, or out-of-bounds vertices. Then it writes origami.html via pagekit with the
rows, Studio's feel layer (unchanged), and Origami's gate, script and style.

ORIGAMI_ROWS and ORIGAMI_OUT (environment) point the build at another rows folder or output file; the tests use them.
"""
import csv
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FEEL = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
sys.path.insert(0, os.path.join(REPO, 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402

COLS = {
    'patterns': ['pattern', 'name', 'about', 'root_vertex', 'fold_default', 'tilt_deg'],
    'vertices': ['pattern', 'vertex', 'x', 'y', 'kind'],
    'creases': ['pattern', 'a', 'b', 'fold'],
    'checks': ['check', 'kind', 'param', 'severity', 'message'],
    'breaks': ['pattern', 'break_id', 'label', 'steps'],
}


def read_table(rows_dir, name):
    path = os.path.join(rows_dir, name + '.csv')
    with open(path, newline='', encoding='utf-8') as f:
        r = csv.DictReader(f)
        missing = [c for c in COLS[name] if c not in (r.fieldnames or [])]
        if missing:
            raise SystemExit('rows/%s.csv: missing column(s) %s' % (name, ', '.join(missing)))
        return [{c: (row.get(c) or '').strip() for c in COLS[name]} for row in r]


def shape(T):
    """What the checks can't say about themselves: numbers are numbers, kinds and folds are valid."""
    bad = []
    seen_p = set()
    for i, p in enumerate(T['patterns']):
        if not p['pattern']:
            bad.append('patterns row %d: blank pattern id' % (i + 2))
        elif p['pattern'] in seen_p:
            bad.append('patterns row %d: duplicate pattern id %r' % (i + 2, p['pattern']))
        seen_p.add(p['pattern'])
        try:
            fd = float(p['fold_default'])
            if not 0.0 <= fd <= 1.0:
                bad.append('pattern %s: fold_default %r must be between 0 and 1' % (p['pattern'], p['fold_default']))
        except ValueError:
            bad.append('pattern %s: fold_default %r is not a number' % (p['pattern'], p['fold_default']))
        try:
            float(p['tilt_deg'])
        except ValueError:
            bad.append('pattern %s: tilt_deg %r is not a number' % (p['pattern'], p['tilt_deg']))
    seen_v = set()
    for i, v in enumerate(T['vertices']):
        key = (v['pattern'], v['vertex'])
        if not v['vertex']:
            bad.append('vertices row %d: blank vertex id' % (i + 2))
        elif key in seen_v:
            bad.append('vertices row %d: duplicate vertex %s/%s' % (i + 2, v['pattern'], v['vertex']))
        seen_v.add(key)
        for k in ('x', 'y'):
            try:
                float(v[k])
            except ValueError:
                bad.append('vertices row %d: %s %r is not a number' % (i + 2, k, v[k]))
        if v['kind'] not in ('corner', 'edge', 'interior'):
            bad.append('vertices row %d: kind must be corner, edge or interior' % (i + 2))
    for i, e in enumerate(T['creases']):
        if e['fold'] not in ('M', 'V', 'B'):
            bad.append('creases row %d: fold %r must be M, V or B' % (i + 2, e['fold']))
    for i, c in enumerate(T['checks']):
        if c['severity'] not in ('hold', 'flag'):
            bad.append('checks row %d: severity %r must be hold or flag' % (i + 2, c['severity']))
    return bad


def problems(T):
    """gate.js itself, through node: the same code the page runs."""
    code = ("const G=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>"
            "{process.stdout.write(JSON.stringify(G.problems(JSON.parse(s))))})")
    try:
        r = subprocess.run(['node', '-e', code, os.path.join(HERE, 'gate.js')], input=json.dumps(T),
                           capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        raise SystemExit('Origami: node is needed to run the checks (gate.js); nothing was written.')
    if r.returncode != 0:
        raise SystemExit('Origami: gate.js failed: ' + r.stderr[-600:])
    return [(p['check'], p['severity'], p['text']) for p in json.loads(r.stdout)]


def build_page(rows_dir=None, out_path=None):
    rows_dir = rows_dir or os.environ.get('ORIGAMI_ROWS') or os.path.join(HERE, 'rows')
    out_path = out_path or os.environ.get('ORIGAMI_OUT') or os.path.join(HERE, 'origami.html')
    T = {t: read_table(rows_dir, t) for t in COLS}
    bad = shape(T)
    if bad:
        print('Origami: the rows have %d problem(s); nothing was written.' % len(bad))
        for b in bad:
            print('  - ' + b)
        sys.exit(1)
    found = problems(T)
    held = [p for p in found if p[1] == 'hold']
    if held:
        print('Origami: checks.csv holds %d problem(s); nothing was written.' % len(held))
        for p in held[:40]:
            print('  - [%s] %s' % (p[0], p[2]))
        sys.exit(1)

    feel_rows = {}
    for n in ('themes', 'looks', 'sound_packs', 'motion_sets', 'tricks', 'cues', 'surfaces'):
        with open(os.path.join(FEEL, n + '.csv'), newline='', encoding='utf-8') as f:
            feel_rows[n] = list(csv.DictReader(f))
    looks = {}
    for r in feel_rows['looks']:
        looks.setdefault(r['look'], []).append('--%s:%s' % (r['var'], r['value']))
    look_css = '\n'.join('[data-feel-look="%s"]{%s}' % (k, ';'.join(v)) for k, v in looks.items())

    fns = {
        'feel_css': lambda _p: pagekit.read(os.path.join(FEEL, 'feel.css')).replace('/*FEELLOOKS*/', look_css),
        'feel_js': lambda _p: 'window.FEEL_ROWS=' + pagekit.js(feel_rows, ensure_ascii=False) + ';\n' + pagekit.script(
            pagekit.read(os.path.join(FEEL, 'feel.js'))),
        'origami_rows': lambda _p: 'window.ORIGAMI_COLS=' + pagekit.js(COLS, ensure_ascii=False) + ';\nwindow.ORIGAMI_ROWS=' + pagekit.js(
            T, ensure_ascii=False) + ';',
    }
    page = pagekit.build(os.path.join(HERE, 'page.html'), os.path.join(HERE, 'slots.csv'), fns=fns, name='page.html', base=HERE)
    pagekit.write(out_path, page)
    flags = [p for p in found if p[1] == 'flag']
    print('Origami: wrote %s (%d KB) from %s; %d check(s), %d flag(s)' % (
        os.path.relpath(out_path, REPO) if out_path.startswith(REPO) else out_path, len(page) // 1024,
        ', '.join('%d %s' % (len(T[t]), t) for t in COLS), len(T['checks']), len(flags)))


if __name__ == '__main__':
    build_page()
