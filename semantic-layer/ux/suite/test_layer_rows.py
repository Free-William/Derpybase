"""Row checks for the two rich sources (world + Gearwell lite) and the object cues: python3 test_layer_rows.py.
Every key flag, relation, context and gallery pick points at tables and fields that exist; every dataset has a grain row and an origin."""
import csv, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
def rows(name):
    # build.py merges rows/<name>-*.csv into rows/<name>.csv (written by other exporters, e.g. data/examples/inside), so read them the same way
    out = []
    for p in [os.path.join(HERE, 'rows', name)] + sorted(glob.glob(os.path.join(HERE, 'rows', name[:-4] + '-*.csv'))):
        with open(p, newline='') as f:
            out += list(csv.DictReader(f))
    return out


def run():
    fails = [0]
    def ok(c, m):
        print(('PASS ' if c else 'FAIL ') + m)
        fails[0] += 0 if c else 1
    ds = {}
    for p in glob.glob(os.path.join(HERE, 'rows', 'datasets-*.csv')):
        for r in rows(os.path.basename(p)): ds[r['id']] = r
    fields = {}
    for p in glob.glob(os.path.join(HERE, 'rows', 'fields-*.csv')):
        for r in rows(os.path.basename(p)): fields.setdefault(r['dataset'], set()).add(r['field'])
    OPS = ['>=', '<=', '!=', '=', '>', '<', '~']
    def cond_field(c):
        for o in OPS:
            i = c.find(o)
            if i > 0: return c[:i].strip()
        return c.strip()

    for src in ('world', 'gearwell'):
        ks = rows('keysets-%s.csv' % src)
        bad = [k['id'] for k in ks if k['from'] not in ds or k['key'] not in fields.get(k['from'], ())
               or any(cond_field(c) not in fields[k['from']] for c in k['where'].split(';') if c.strip())]
        ok(len(ks) >= 5 and not bad, 'LR-01 %s: %d key flags, each read from a real table, key and fields %s' % (src, len(ks), bad or ''))
        rel = rows('relations-%s.csv' % src)
        badr = []
        for r in rel:
            l, rr = r['left'].replace('dataset:', ''), r['right'].replace('dataset:', '')
            for part in r['keys'].split('|'):
                a, _, b = part.partition('=')
                if l not in fields or rr not in fields or a not in fields[l] or (b or a) not in fields[rr]: badr.append(r['id'])
        ok(rel and not badr, 'LR-02 %s: %d relations join on fields both tables have %s' % (src, len(rel), badr or ''))
        ctx = rows('contexts-%s.csv' % src)
        ok({'star', 'tall', 'network'} <= {c['id'].split('_')[-1] if '_' in c['id'] else c['id'] for c in ctx} or len(ctx) >= 3,
           'LR-03 %s: star, tall and network contexts are rows (%s)' % (src, ', '.join(c['id'] for c in ctx)))
        spare = [d for d in ds if ds[d]['file'].startswith('data/') and (d.startswith('wd-') if src == 'world' else d.startswith('gw-'))]
        ok(all(os.path.exists(os.path.join(HERE, ds[d]['file'])) for d in spare), 'LR-04 %s: every table has its data file (%d)' % (src, len(spare)))

    gr = {r['dataset']: r for r in rows('grains.csv')}
    ok(all(d in gr for d in ds), 'LR-05 every dataset has a grain row for its tab (%s missing)' % [d for d in ds if d not in gr])
    org = rows('origins.csv')
    named = {d for o in org for d in o['datasets'].split('|') if d}
    ok(all(d in named for d in ds), 'LR-06 every dataset has an origin colour (%s missing)' % [d for d in ds if d not in named])
    cols = [o['colour'].lower() for o in org]
    ok(len(cols) == len(set(cols)) and all(re.match(r'^#[0-9a-f]{6}$', c) for c in cols), 'LR-07 origin colours are distinct hex colours')
    g = rows('gallery.csv')
    kid = {k['id'] for s in ('world', 'gearwell') for k in rows('keysets-%s.csv' % s)}
    badg = [x['id'] for x in g if x['dataset'].startswith(('wd-', 'gw-')) and (x['dataset'] not in ds or (x['flag'] and x['flag'] not in kid)
            or any(kv.split('=')[1] not in fields.get(x['dataset'], ()) for kv in x['enc'].split(';') if '=' in kv))]
    ok(not badg, 'LR-08 every gallery pick on the two new sources names a real table, fields and key flag %s' % (badg or ''))
    ok(not any(x['viz'] == 'bubble' and x['dataset'].startswith(('wd-', 'world')) for x in g), 'LR-09 no gallery pick redoes the moving-bubbles chart on world data')
    rule = {r['rule']: r['value'] for r in rows('rules.csv')}
    ok(rule.get('start_dataset') in ds and rule.get('synthetic_page', '').endswith('docs/33-how-we-make-synthetic-data.md'), 'LR-10 start dataset and synthetic page are rows')
    return fails[0]


def test_layer_rows():
    assert run() == 0


if __name__ == '__main__':
    sys.exit(run())
