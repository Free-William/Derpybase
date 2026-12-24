#!/usr/bin/env python3
"""Build each workout page: the challenge's own data (pinned Workout Wednesday file) + layer rows + the kit -> one
index.html that opens from disk.

    python modules/workouts/build.py                 # every Claude entry, data fetched from the pinned commit
    python modules/workouts/build.py --wow DIR W01   # use a local clone of Workout-Wednesday/data instead

Data is fetched at build time and cached in modules/workouts/.cache (not committed). Each page embeds only the
columns its rows use.
"""
import argparse, csv, datetime as dt, io, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
COMMIT = 'bf19d2906a178c076fd4dcc3c76dd098afbec484'
RAW = 'https://raw.githubusercontent.com/Workout-Wednesday/data/' + COMMIT + '/'
CACHE = os.path.join(HERE, '.cache')
FEEL_DIR = os.path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'feel')


def read_rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def data_file(rel, wow):
    if wow:
        return os.path.join(wow, rel)
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, rel.replace('/', '__'))
    if not os.path.exists(out):
        url = RAW + urllib.request.quote(rel)
        with urllib.request.urlopen(url, timeout=120) as r, open(out, 'wb') as f:
            f.write(r.read())
    return out


def ms(d):
    return int(d.replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def columnar(rows, cols):
    return {'data': {c: [r[c] for r in rows] for c in cols}}


def superstore_xls(path):
    import xlrd
    sh = xlrd.open_workbook(path).sheet_by_name('Orders')
    head = [str(c.value) for c in sh.row(0)]
    out = []
    for i in range(1, sh.nrows):
        out.append(dict(zip(head, [c.value for c in sh.row(i)])))
    return out


def prep_W01(wow):
    rel = '2024/Superstore 2023.csv'
    rows = []
    with open(data_file(rel, wow), newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            d = dt.datetime.strptime(r['Order Date'][:10], '%d/%m/%Y')   # the file writes day/month/year
            rows.append({'state': r['State'], 'order_date': ms(d), 'sales': round(float(r['Sales']), 4)})
    return {'orders': columnar(rows, ['state', 'order_date', 'sales'])}, rel


def prep_W02(wow):
    rel = '2022/Hospital ER.csv'
    rows = []
    with open(data_file(rel, wow), newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            d = dt.datetime.strptime(r['date'], '%Y-%m-%d %H:%M:%S')
            s = ms(d)
            rows.append({'patient_id': r['patient_id'], 'start': s, 'end': s + int(r['patient_waittime']) * 60000,
                         'wait': int(r['patient_waittime']), 'referral': r['department_referral'],
                         'quarter': '%d Q%d' % (d.year, (d.month - 1) // 3 + 1)})
    return {'visits': columnar(rows, ['patient_id', 'start', 'end', 'wait', 'referral', 'quarter'])}, rel


def prep_W03(wow):
    rels = ['2021/deaths_individual.csv', '2021/deaths_aggregate.csv', '2021/water_pumps.csv']
    ind = read_rows_bom(data_file(rels[0], wow))
    agg = read_rows_bom(data_file(rels[1], wow))
    pumps = read_rows_bom(data_file(rels[2], wow))
    t = {
        'deaths': columnar([{'death_id': int(r['DeathID']), 'lon': float(r['DeathLon']), 'lat': float(r['DeathLat'])} for r in ind], ['death_id', 'lon', 'lat']),
        'places': columnar([{'loc_id': int(r['LocID']), 'deaths': int(r['Deaths']), 'lon': float(r['DeathLon']), 'lat': float(r['DeathLat'])} for r in agg], ['loc_id', 'deaths', 'lon', 'lat']),
        'pumps': columnar([{'pump': r['Location'], 'pump_id': int(r['PumpID']), 'lon': float(r['PumpLon']), 'lat': float(r['PumpLat'])} for r in pumps], ['pump', 'pump_id', 'lon', 'lat']),
    }
    return t, rels[1]


def prep_W04(wow):
    rel = '2023/Sample - Superstore.xls'
    rows = superstore_xls(data_file(rel, wow))
    out = [{'category': r['Category'], 'sub_category': r['Sub-Category'], 'product': r['Product Name'], 'sales': round(float(r['Sales']), 4)} for r in rows]
    return {'orders': columnar(out, ['category', 'sub_category', 'product', 'sales'])}, rel


def html_attr(s):
    return s.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')


def read_rows_bom(p):
    with open(p, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def embedded_tables(wid, family='claude'):
    p = os.path.join(HERE, 'entries', family, wid, 'index.html')
    txt = open(p, encoding='utf-8').read()
    m = re.search(r'var WK = (.*?);\n</script>', txt, re.S)
    if not m:
        raise RuntimeError('No embedded WK payload in ' + p)
    return json.loads(m.group(1))['tables']


def pinned_orders_2023(wow):
    rel = '2024/Superstore 2023.csv'
    if wow or os.path.exists(os.path.join(CACHE, rel.replace('/', '__'))):
        return prep_W01(wow)
    return embedded_tables('W01', 'claude'), rel


def pinned_orders_products(wow):
    rel = '2023/Sample - Superstore.xls'
    if wow or os.path.exists(os.path.join(CACHE, rel.replace('/', '__'))):
        return prep_W04(wow)
    return embedded_tables('W04', 'claude'), rel


PREP = {
    'W01': prep_W01, 'W02': prep_W02, 'W03': prep_W03, 'W04': prep_W04,
    'W13': pinned_orders_products, 'W14': pinned_orders_2023,
    'W15': pinned_orders_2023, 'W16': pinned_orders_2023,
}
FAMILIES = {'W13': 'gemini', 'W14': 'gemini', 'W15': 'gemini', 'W16': 'gemini'}
NUMERIC = {'layer', 'default', 'min', 'max', 'step'}


def build(wid, wow, family=None):
    family = family or FAMILIES.get(wid, 'claude')
    edir = os.path.join(HERE, 'entries', family, wid)
    w = [r for r in read_rows(os.path.join(HERE, 'rows', 'workouts.csv')) if r['id'] == wid][0]
    tables, rel = PREP[wid](wow)
    rows = {}
    for name in ('fields', 'measures', 'controls', 'sort', 'layers', 'fixes'):
        p = os.path.join(edir, 'rows', name + '.csv')
        rows[name] = read_rows(p) if os.path.exists(p) else []
    for r in rows['layers']:
        r['layer'] = int(r['layer'])
    hacks = read_rows(os.path.join(HERE, 'rows', 'hacks.csv'))
    credit = {'id': wid, 'series': 'Workout Wednesday', 'year': w['year'], 'week': w['week'], 'title': w['title'],
              'author': w['author'], 'challenge_url': w['challenge_url'], 'data_name': os.path.basename(rel),
              'data_link': 'https://github.com/Workout-Wednesday/data/blob/' + COMMIT + '/' + urllib.request.quote(rel),
              'data_commit': COMMIT[:7], 'data_note': DATA_NOTE.get(wid, ''), 'data_licence': LICENCE.get(wid, '')}
    WK = {'tables': tables, 'rows': rows, 'hacks': hacks, 'credit': credit}
    kit = lambda n: open(os.path.join(HERE, 'kit', n), encoding='utf-8').read()
    sys.path.insert(0, FEEL_DIR)
    import feel_rows   # Studio's shared sound cues: one engine, one remembered switch
    feel = ('window.FEEL_ROWS=' + json.dumps(feel_rows.tables(('themes', 'sound_packs', 'motion_sets', 'tricks', 'cues')), separators=(',', ':'), ensure_ascii=False) + ';\n'
            + open(os.path.join(FEEL_DIR, 'feel.js'), encoding='utf-8').read())
    extra = ''.join('<script>\n' + open(os.path.join(edir, n), encoding='utf-8').read() + '\n</script>\n'
                    for n in sorted(os.listdir(edir)) if n.endswith('.lib.js'))
    html = (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + w['title'] + ' · DERPYBase Studio</title>\n'
        '<meta name="claude:search" content="' + html_attr('A DERPYBase Studio version of the Workout Wednesday Tableau challenge ' + w['title'] + ', by ' + w['author'] + ', built from the challenge data with controls, a layer drawer and a Tableau-vs-Studio drawer. Two looks: a light desk with a right rail and a dark HUD with pills and a radial menu.') + '">\n<style>\n' + kit('kit.css') + '\n</style></head><body>\n'
        '<script>\nvar WK = ' + json.dumps(WK, separators=(',', ':')) + ';\n</script>\n'
        '<script>\n' + feel + '\n</script>\n<script>\n' + kit('layer.js') + '\n</script>\n<script>\n' + kit('ui.js') + '\n</script>\n' + extra +
        '<script>\n' + open(os.path.join(edir, 'view.js'), encoding='utf-8').read() + '\n</script>\n</body></html>\n')
    with open(os.path.join(edir, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)
    return os.path.join(edir, 'index.html'), len(html)


DATA_NOTE = {
    'W01': "Superstore 2023, as the challenge used it",
    'W02': "Real World Fake Data (synthetic); visit end = arrival + wait",
    'W03': "John Snow's 1854 map, digitised; 489 deaths, 8 pumps",
    'W04': "Superstore 2022.2, as the challenge used it",
    'W13': "Superstore 2022.2 (10,194 lines, 1,849 products), pinned commit bf19d29",
    'W14': "Superstore 2023 (9,994 lines, 49 states), pinned commit bf19d29",
    'W15': "Superstore 2023 (9,994 lines, 49 states x 48 months), pinned commit bf19d29",
    'W16': "Superstore 2023 (9,994 lines, 49 states across 8 entry cohorts), pinned commit bf19d29",
}
LICENCE = {
    'W01': "Superstore is Tableau's sample data, shared for the challenge by Workout Wednesday.",
    'W02': "Hospital ER is from the Real World Fake Data project (synthetic records, no real patients), shared by Workout Wednesday.",
    'W03': "The cholera data digitises John Snow's 1854 map (public domain), shared by Workout Wednesday.",
    'W04': "Superstore is Tableau's sample data, shared for the challenge by Workout Wednesday.",
    'W13': "Superstore is Tableau's sample data, shared for Workout Wednesday at commit bf19d29.",
    'W14': "Superstore is Tableau's sample data, shared for Workout Wednesday at commit bf19d29.",
    'W15': "Superstore is Tableau's sample data, shared for Workout Wednesday at commit bf19d29.",
    'W16': "Superstore is Tableau's sample data, shared for Workout Wednesday at commit bf19d29.",
}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--wow', help='local clone of Workout-Wednesday/data')
    ap.add_argument('ids', nargs='*')
    a = ap.parse_args()
    default_ids = [wid for wid in sorted(PREP) if os.path.exists(os.path.join(HERE, 'entries', FAMILIES.get(wid, 'claude'), wid, 'view.js'))]
    for wid in a.ids or default_ids:
        p, n = build(wid, a.wow)
        print('built', os.path.relpath(p, HERE), '%.0f KB' % (n / 1024))
