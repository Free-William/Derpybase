"""Write rows.js: every rows/*.csv and data/*.csv as one script both pages load (works from file:// too).

The pages hold no lists of their own: datasets, fields, views, menus, looks, palettes and gallery entries are rows.
    python build.py
"""
import csv
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def table(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def isnum(v):
    try:
        float(v)
        return True
    except ValueError:
        return False


def main():
    rows = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'rows', '*.csv'))):
        name = os.path.basename(p)[:-4].split('-')[0]   # datasets-examples.csv adds to datasets (the data thread's exporter writes those)
        rows.setdefault(name, []).extend(table(p))
    out_ = {r['dataset'] for r in rows.get('withheld', [])}   # withheld.csv: sets kept out of the chooser, even after a re-export
    rows['datasets'] = [d for d in rows['datasets'] if d['id'] not in out_]
    rows['fields'] = [f for f in rows['fields'] if f['dataset'] not in out_]
    fam = {r['family']: r['views'].split('|') for r in rows['families']}
    for d in rows['datasets']:   # best_for may name views or chart families; the page sees views, best first
        seen = []
        for b in filter(None, d.get('best_for', '').split('|')):
            for v in fam.get(b, [b]):
                if v not in seen:
                    seen.append(v)
        d['best_for'] = '|'.join(seen)
    for f in rows['fields']:     # measures without an agg get one from agg_rules.csv, else sum
        if f['kind'] in ('measure', 'geo') and not f.get('agg'):
            f['agg'] = next((r['agg'] for r in rows['agg_rules'] if r['pattern'] in f['field'].lower()), 'sum')
    demote = [r['field'] for r in rows['demote']]   # demote.csv: fields that fit but should not be picked first
    rows['fields'].sort(key=lambda f: f['field'] in demote)
    fields = {}
    for f in rows['fields']:
        fields.setdefault(f['dataset'], []).append(f)
    data = {}
    for d in rows['datasets']:
        recs = table(os.path.join(HERE, 'data', os.path.basename(d['file']).replace('.csv', '') + '.csv'))
        nums = {f['field'] for f in fields.get(d['id'], []) if f['kind'] in ('measure', 'geo')}
        for f in fields.get(d['id'], []):   # a time field is numeric only if every value is a number (years, periods); dates stay text and sort as text
            if f['kind'] == 'time' and all(isnum(r[f['field']]) for r in recs):
                nums.add(f['field'])
        cols = [f['field'] for f in fields.get(d['id'], [])]   # columnar: names once, then plain lists
        num = lambda k, v: (int(float(v)) if float(v).is_integer() else float(v)) if k in nums and v != '' else v
        data[d['id']] = {'cols': cols, 'rows': [[num(k, r[k]) for k in cols] for r in recs]}
        d['n'] = len(recs)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'feel'))
    import feel_rows   # the shared sound cues, so the suite plays feel.js's sounds under its one remembered switch
    spare = int(next((r['value'] for r in rows.get('rules', []) if r['rule'] == 'spare_fields'), 0))
    viz = {v['id']: v for v in rows['viz']}
    thin = []
    for d in rows['datasets']:   # rules.csv spare_fields: room to play beyond the best view's own slots
        best = viz.get((d['best_for'] or 'table').split('|')[0])
        need = len([s for s in best['slots'].split(';') if not s.endswith('?')]) if best else 2
        extra = len(fields.get(d['id'], [])) - need
        if extra < spare:
            thin.append('%s (%d spare)' % (d['id'], extra))
    if thin:
        raise SystemExit('Too thin to play with (rules.csv spare_fields=%d): %s' % (spare, ', '.join(thin)))
    out = 'window.FEEL_ROWS=' + json.dumps(feel_rows.tables(('themes', 'sound_packs', 'motion_sets', 'tricks', 'cues')), separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_ROWS=' + json.dumps(rows, separators=(',', ':'), ensure_ascii=False) + ';\n'
    out += 'window.SUITE_DATA=' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + ';\n'
    with open(os.path.join(HERE, 'rows.js'), 'w', encoding='utf-8') as f:
        f.write(out.replace('</', '<\\/'))
    print('rows.js', len(out), 'bytes;', {k: len(v['rows']) for k, v in data.items()})


if __name__ == '__main__':
    main()
