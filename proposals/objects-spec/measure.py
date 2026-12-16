"""Before and after numbers for the objects-spec fork: the suite at master c7252f3 against the working tree.

    python proposals/objects-spec/measure.py        (from the repository root; prints a Markdown table)
"""
import csv
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SUITE = 'semantic-layer/ux/suite'
BASE = 'c7252f3'


def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True, check=True).stdout


def files_before(pattern_dir, ext):
    return [p for p in git('ls-tree', '-r', '--name-only', BASE, SUITE + '/' + pattern_dir).split('\n') if p.endswith(ext) and p.count('/') == SUITE.count('/') + (2 if pattern_dir else 1)]


def text_before(p):
    return git('show', '%s:%s' % (BASE, p))


def files_now(d, ext):
    full = os.path.join(ROOT, SUITE, d)
    return [os.path.join(SUITE, d, f) if d else os.path.join(SUITE, f) for f in sorted(os.listdir(full)) if f.endswith(ext)]


def text_now(p):
    with open(os.path.join(ROOT, p), encoding='utf-8', newline='') as f:
        return f.read()


def lines(t):
    return t.count('\n') + (0 if t.endswith('\n') or not t else 1)


def cells(t):
    rows = list(csv.reader(io.StringIO(t)))
    return sum(1 for r in rows[1:] for c in r if c != '')


def stats(rows_files, read, js_files, py_files, rowsjs):
    out = {}
    out['row files'] = len(rows_files)
    out['row lines'] = sum(lines(read(p)) for p in rows_files)
    out['non-empty cells'] = sum(cells(read(p)) for p in rows_files)
    js = [p for p in js_files if not os.path.basename(p).startswith(('test_', 'record_', 'smoke')) and not p.endswith('rows.js')]
    tests = [p for p in js_files if os.path.basename(p).startswith('test_')]
    out['JS files (app)'] = len(js)
    out['JS lines (app)'] = sum(lines(read(p)) for p in js)
    out['JS lines (tests)'] = sum(lines(read(p)) for p in tests)
    out['Python lines'] = sum(lines(read(p)) for p in py_files)
    out['rows.js bytes'] = len(read(rowsjs).encode('utf-8'))
    return out


def main():
    b_rows = files_before('rows', '.csv')
    b = stats(b_rows, text_before, files_before('', '.js'), files_before('', '.py'), SUITE + '/rows.js')
    n_rows = files_now('rows', '.csv')
    n = stats(n_rows, text_now, files_now('', '.js'), files_now('', '.py'), SUITE + '/rows.js')
    hold = list(csv.DictReader(io.StringIO(text_before(SUITE + '/rows/holders.csv'))))
    b['behaviour holder rows (listed one per holder)'] = len(hold)
    sys.path.insert(0, os.path.join(ROOT, SUITE))
    import objects_lib as L
    O = L.Objects(L.read_tall(os.path.join(ROOT, SUITE, 'rows', 'objects.csv')))
    on = [(e, k) for e in O.order if e.startswith('behavior:') for k in O.all(e, 'on')]
    abstract = [(e, k) for e, k in on if not O.one(k, 'holder')]
    n['behaviour holder rows (listed one per holder)'] = len(on) - len(abstract)
    n['behaviour on rows to abstract kinds'] = len(abstract)
    n['holder pairs those reach'] = sum(len(L.holder_tokens(O, k)) for _, k in abstract)
    calc = L.effective_behaviors(O, 'calc:world/gdp_total')
    n['a calculation: behaviours from its kind / inherited'] = '%d / %d' % (sum(1 for x in calc if x[2] == 'supplied'), sum(1 for x in calc if x[2] == 'inherited'))
    print('| measure | before (%s) | after |' % BASE)
    print('|---|---|---|')
    for k in list(b) + [k for k in n if k not in b]:
        print('| %s | %s | %s |' % (k, b.get(k, ''), n.get(k, '')))
    print()
    print('before row files: %d; after: %s' % (len(b_rows), ', '.join(os.path.basename(p) for p in n_rows)))


if __name__ == '__main__':
    main()
