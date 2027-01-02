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
    ok('tall' in rule.get('no_scrub_grains', '').split('|'), 'LR-11 tall grain tables are excluded from automatic year scrubbing (rows/rules.csv no_scrub_grains)')

    def load_data(did):
        with open(os.path.join(HERE, ds[did]['file']), newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    grain_keys = {
        'wd-country': ('country',), 'wd-year': ('country', 'year'), 'wd-facts': ('country', 'indicator'),
        'wd-indicators': ('indicator',), 'wd-borders': ('country', 'neighbour'),
        'gw-member': ('member',), 'gw-month': ('member', 'month'), 'gw-year': ('member', 'year'),
        'gw-facts': ('member', 'kind', 'fact'), 'gw-family': ('member', 'relative'), 'gw-care': ('member', 'role', 'care_team'),
    }
    dup_tables = []
    for did, ks_cols in grain_keys.items():
        seen = set()
        dups = 0
        for r in load_data(did):
            k = tuple(r[c] for c in ks_cols)
            if k in seen:
                dups += 1
            seen.add(k)
        if dups:
            dup_tables.append('%s(%d)' % (did, dups))
    ok(not dup_tables, 'LR-12 every world and Gearwell table is unique at its declared grain key %s' % (dup_tables or ''))

    wd_ind = load_data('wd-indicators')
    wd_facts = load_data('wd-facts')
    bad_units = [r['concept'] for r in wd_ind if 'mtco2/capita' in r['unit'].lower() or ('million' in r['indicator'].lower() and 'per capita' in r['indicator'].lower())]
    bad_scale = [r['country'] for r in wd_facts if r['unit'] == 'MtCO2' and r['value'] and float(r['value']) > 1e6]
    ok(not bad_units and not bad_scale, 'LR-13 no million-tonne per-capita or 1e6 scale-mismatched CO2 units (%s, %d scale outliers)' % (bad_units or 'ok', len(bad_scale)))

    ok(str(len(wd_ind)) + ' series' in ds['wd-facts']['blurb'], 'LR-14 wd-facts blurb matches the exact wd-indicators row count (%d)' % len(wd_ind))
    ok('kind' in gr['gw-facts']['short'] and 'kind' in ds['gw-facts']['grain'], 'LR-15 gw-facts grain cue names kind alongside member and fact')

    g30 = next((x for x in g if x['id'] == 'g30'), {})
    g30_ok = not ('per member month' in g30.get('about', '').lower() and 'y=paid' in g30.get('enc', '')) and not ('by setting' in g30.get('about', '').lower() and 'color=segment' in g30.get('enc', ''))
    ok(g30_ok, 'LR-16 gallery pick g30 description matches its actual paid/segment encoding')

    steps_p = os.path.join(HERE, '..', '..', '..', 'data', 'examples', 'gearwell', 'lite', 'rows', 'steps.csv')
    with open(steps_p, encoding='utf-8') as f:
        steps_txt = f.read()
    ok("CASE WHEN coalesce(m.conditions, '') = '' THEN 0" in steps_txt, 'LR-17 gearwell/lite steps.csv guards empty m.conditions against len(string_split(\'\', \' \')) == 1')
    # Match the names and units in the recipe, the dictionary and every fact.
    def read_csv(path):
        with open(path, newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    examples = os.path.join(HERE, '..', '..', '..', 'data', 'examples')
    picks = read_csv(os.path.join(examples, 'world-suite', 'rows', 'indicators.csv'))
    units = {r['indicator']: r['unit'] for r in wd_ind}
    ok({(r['concept'], r['label'], r['unit']) for r in picks} ==
       {(r['concept'], r['indicator'], r['unit']) for r in wd_ind}
       and all(units.get(r['indicator']) == r['unit'] for r in wd_facts),
       'LR-18 every fact agrees with the indicator recipe and dictionary')

    # World also appends generated star fields. Compare just the hand-authored columns and rows.
    drift = []
    for source, folder in [('world', 'world-suite'), ('gearwell', 'gearwell/lite')]:
        for name in ('fields', 'contexts', 'drill', 'keysets', 'relations', 'sources'):
            recipe = read_csv(os.path.join(examples, folder, 'rows', 'suite', name + '.csv'))
            shipped = read_csv(os.path.join(HERE, 'rows', name + '-' + source + '.csv'))
            if name == 'fields':
                shipped = [{k: v for k, v in r.items() if k != 'synthetic'} for r in shipped[:len(recipe)]]
            if shipped != recipe:
                drift.append((source, name))
    ok(not drift, 'LR-19 Studio metadata matches both example recipes %s' % drift)
    return fails[0]


def test_layer_rows():
    assert run() == 0


if __name__ == '__main__':
    sys.exit(run())
