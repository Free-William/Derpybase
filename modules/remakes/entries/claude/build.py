#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build Claude's blind-remake pages: rows (fields, shelves, measures, options, ideas) + data + kit + piece -> one
self-contained index.html per piece.   python3 build.py [piece ...]"""
import csv, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CACHE = os.path.join(HERE, 'data')
SYN = ('Synthetic: no real person. <a href="https://github.com/Free-William/Derpybase/blob/master/docs/33-how-we-make-synthetic-data.md">'
       'How we make synthetic data to stress our process</a>.')


def rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def mine(name):
    return rows(os.path.join(HERE, 'rows', name))


def options(piece):
    ideas = {r['idea_id']: r for r in rows(os.path.join(HERE, 'ideas.csv'))}
    out = []
    for o in rows(os.path.join(HERE, 'options.csv')):
        if o['piece'] == piece:
            o['credit'] = ideas.get(o['idea_id'], {}).get('credit', '')
            out.append(o)
    return out


def shelves(piece):
    out = []
    for s in mine('shelves.csv'):
        if s['piece'] == piece:
            out.append({'id': s['id'], 'label': s['label'], 'accepts': s['accepts'], 'max': int(s['max'] or 0),
                        'exclusive': s['exclusive'] == '1', 'empty': s['empty'], 'help': s['help'], 'default': s['default']})
    return out


# ---------- V01 ----------
PLACES = [('home', 'Home', 'Community'), ('walk', 'Walk-in', 'Ways in'), ('amb', 'Ambulance', 'Ways in'),
          ('uc', 'Urgent care', 'Ways in'), ('clinic', 'Clinic', 'Ways in'), ('door', 'Door and triage', 'Emergency department'),
          ('wait', 'Waiting', 'Emergency department'), ('treat', 'Treatment', 'Emergency department'),
          ('tests', 'Tests', 'Emergency department'), ('board', 'Boarding', 'Emergency department'),
          ('obs', 'Observation', 'Hospital'), ('ward', 'Ward', 'Hospital'), ('icu', 'ICU', 'Hospital'),
          ('xfer', 'Transfer out', 'Hospital'), ('snf', 'Skilled nursing', 'Lower care')]


def v01():
    src = json.load(open(os.path.join(REPO, 'semantic-layer/ux/journeys/journeys.json')))
    idx = {p[0]: i for i, p in enumerate(PLACES)}
    keep = ['channel', 'age_band', 'payer', 'cond', 'esi', 'outcome', 'weekday', 'door_to_provider']
    items = []
    for it in src['items']:
        if it.get('lead'):
            continue
        a = {k: it['a'].get(k) for k in keep}
        a['esi'] = 'ESI %s' % a['esi'] if a['esi'] else 'No ESI'
        a['ret'] = it['a'].get('ret') or 'No return'
        a['door_to_provider'] = a['door_to_provider'] or 0
        s = [[round(t, 1), round(v)] for t, v in it['s']['allowed'] if t >= 0]
        items.append({'id': it['id'], 'p': [[idx[p], round(m, 1)] for p, m in it['path']], 'a': a, 's': s,
                      'r': 1 if it['a'].get('returns') else 0})
    fields = mine('fields-v01.csv')
    for f in fields:
        f['dataset'] = 'journeys (synthetic)'
    order = {'channel': ['Walk-in', 'Ambulance', 'Urgent care', 'Clinic appointment', 'Nursing facility'],
             'esi': ['ESI 1', 'ESI 2', 'ESI 3', 'ESI 4', 'ESI 5', 'No ESI'], 'ret': ['Back to the ER after a stay', 'Bounced back after early step-down', 'Returned within 72 h', 'No return'],
             'weekday': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']}
    data = {'items': items, 'places': [{'id': p, 'label': l, 'band': b} for p, l, b in PLACES],
            'bands': ['Community', 'Ways in', 'Emergency department', 'Hospital', 'Lower care'],
            'horizon': src['horizon'], 'seed': src['seed'], 'order': order,
            'sub': '%d synthetic patients from one week around Copperbeech Regional, each followed 30 days from first contact. '
                   'Build the picture from the field chips.' % len(items),
            'foot': SYN + ' Generator: semantic-layer/ux/journeys/make_journeys.py (seed %d). Remake by Claude for the blind '
                   'remakes round; ideas credited in Options.' % src['seed']}
    return data, fields


def v03():
    return json.load(open(os.path.join(CACHE, 'gapminder.json'))), mine('fields-v03.csv')


SUITE = os.path.join(REPO, 'semantic-layer/ux/suite')


def cv_layer():
    """The Cedar Valley pop-health cut and its semantic layer rows: dims from fields-examples, rate and count measures
    from rows/measures-cv.csv joined to the layer's measures-examples (table, expression) and notes-examples."""
    ds = 'cv-pop-health'
    lf = [r for r in rows(os.path.join(SUITE, 'rows/fields-examples.csv')) if r['dataset'] == ds]
    lm = {r['name']: r for r in rows(os.path.join(SUITE, 'rows/measures-examples.csv')) if r['dataset'] == ds}
    notes = {}
    for r in rows(os.path.join(SUITE, 'rows/notes-examples.csv')):
        if r['dataset'] == ds:
            notes.setdefault(r['target'], []).append('Note: ' + r['text'])
    fields = []
    for f in lf:
        if f['kind'] in ('label', 'dim', 'time') and f['field'] not in ('year',):
            fields.append({'id': f['field'], 'label': f['label'], 'role': 'dim', 'unit': f['unit'], 'grain': 'member-year group',
                           'source': f['source_field'], 'dataset': ds + ' (synthetic)', 'sensitivity': 'invented',
                           'meaning': ' '.join([f['about']] + notes.get(f['field'], []))})
    meas = mine('measures-cv.csv')
    for m in meas:
        l = lm.get(m['layer_measure'], {})
        src = ('layer measure %s: %s on %s' % (m['layer_measure'], l.get('expr', ''), l.get('table', ''))) if l else 'built here from %s / %s' % (m['num'], m['den'] or '1')
        fields.append({'id': m['id'], 'label': m['label'], 'role': 'measure', 'unit': m['unit'], 'grain': 'rate' if m['kind'] == 'rate' else 'count',
                       'source': src, 'dataset': ds + ' (synthetic)', 'sensitivity': 'invented',
                       'meaning': ' '.join([m['meaning']] + notes.get(m['num'], []))})
    data = [{k: (v if k.endswith('_label') or k == 'age_band' else (float(v) if v not in ('', None) else 0.0)) for k, v in r.items()}
            for r in rows(os.path.join(SUITE, 'data', ds + '.csv'))]
    for r in data:
        r['rural'] = 'Rural' if r['rural'] else 'Urban'
        r['deprivation'] = 'Deprivation %d' % r['deprivation']
        r['year'] = int(r['year'])
    cols = {f['field']: f['label'] for f in lf}
    return data, fields, meas, cols


def v06():
    data, fields, meas, cols = cv_layer()
    rates = {m['id'] for m in meas if m['kind'] == 'rate'}
    fields = [f for f in fields if f['role'] != 'measure' or f['id'] in rates]
    return {'rows': data, 'measures': meas, 'colLabels': cols, 'sub': 'An invented health plan (Cedar Valley): compare groups fairly. Small groups get wide limits, so they only stand out when the evidence does.',
            'foot': SYN + ' Data: semantic-layer/ux/suite/data/cv-pop-health.csv with the layer rows beside it (fields, measures, notes). Remake by Claude.'}, fields


def pb():
    data, fields, meas, cols = cv_layer()
    counts = {m['id'] for m in meas if m['kind'].startswith('count')}
    fields = [f for f in fields if f['role'] != 'measure' or f['id'] in counts]
    return {'rows': data, 'measures': meas, 'colLabels': cols,
            'sub': 'Personal best: how many members with diabetes get the care they need, stage by stage and county by county. Build the cascade from count chips; click a group to pour only its members.',
            'foot': SYN + ' Stages are the layer\'s count rows; where a later stage counts events (tests, visits) it is capped at the stage before, per group, and the page says how often that bit. Personal best by Claude for the blind remakes round.'}, fields


PIECES = {'v01': ('v01-patient-journeys', 'Patient journeys · remade', v01),
          'v03': ('v03-world-bubbles', 'Health and wealth of nations · remade', v03),
          'v06': ('v06-population-health', 'Cedar Valley population health · remade', v06),
          'pb': ('pb-care-cascade', 'The diabetes care cascade · personal best', pb)}


def page(piece, title, data, fields):
    kit_css = open(os.path.join(HERE, 'kit', 'kit.css')).read()
    kit_js = open(os.path.join(HERE, 'kit', 'kit.js')).read() + '\n' + open(os.path.join(HERE, 'kit', 'gpu.js')).read()
    js = open(os.path.join(HERE, 'src', piece + '.js')).read()
    r = {'fields': fields, 'shelves': shelves(piece), 'options': options(piece)}
    blob = lambda o: json.dumps(o, separators=(',', ':')).replace('</', '<\\/')
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><style>html,body{margin:0}%s</style></head><body>\n<script>window.DATA=%s;window.ROWS=%s;</script>\n'
            '<script>%s</script>\n<script>%s</script>\n</body></html>\n') % (title, kit_css, blob(data), blob(r), kit_js, js)


if __name__ == '__main__':
    want = sys.argv[1:] or list(PIECES)
    for p in want:
        folder, title, fn = PIECES[p]
        data, fields = fn()
        os.makedirs(os.path.join(HERE, folder), exist_ok=True)
        out = os.path.join(HERE, folder, 'index.html')
        open(out, 'w', encoding='utf-8').write(page(p, title, data, fields))
        print(out, os.path.getsize(out) // 1024, 'KB')
