#!/usr/bin/env python3
"""Dataset library: outside datasets as rows, never the data itself.

Every dataset is a row in rows/datasets.csv: where it lives, its licence and credit, the place it describes, who found
it, its status and, once fetched, its sha256. rows/recipes.csv says how to read it, rows/columns.csv what kind of key
each column is, rows/link_rules.csv how a name in your data links to a taxonomy, and rows/views.csv which views a key
kind brings. This file only interprets those rows. Commands:

  check                     every gate over every row (a failed gate names the row)
  fetch DATASET             run its recipe, verify or pin its sha256, print a profile
  detect DATASET            guess each column's key kind from rows/key_kinds.csv
  propose ROW.json          an AI (or a person) adds a dataset: gates, fetch, header check, then status proposed
  link SOURCE TAXONOMY      link SOURCE's taxon names to TAXONOMY under rows/link_rules.csv; writes out/links.csv
  build                     fetch what the page needs and write page.html (the tree explorer)

Fetched files go to .cache/ next to this file (git-ignored): the library points, it does not keep.
"""
import csv, hashlib, io, json, os, re, sys, urllib.request, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402  (one filler: each marker exactly once, safe inside <script>)
ROWS = os.path.join(HERE, 'rows')
CACHE = os.path.join(HERE, '.cache')
OUT = os.path.join(HERE, 'out')


def rows(name, base=None):
    with open(os.path.join(base or ROWS, name + '.csv'), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_rows(name, data, fields, base=None):
    with open(os.path.join(base or ROWS, name + '.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(data)


class Lib:
    """All rows in one place, so tests can hand in their own (known-bad) rows."""
    def __init__(self, base=None, fetcher=None):
        self.base = base or ROWS
        self.t = {n: rows(n, self.base) for n in ('datasets', 'columns', 'recipes', 'licences', 'refuse', 'key_kinds',
                                                     'link_rules', 'views', 'places', 'proposals', 'settings')}
        for opt in ('taxonomies', 'catalog'):
            p = os.path.join(self.base, opt + '.csv')
            self.t[opt] = rows(opt, self.base) if os.path.exists(p) else []
        self.fetcher = fetcher or http_get

    def ds(self, d):
        for r in self.t['datasets']:
            if r['dataset'] == d: return r
        raise SystemExit(f'no dataset row named {d!r}')

    def cols(self, d, kind=None):
        return [c for c in self.t['columns'] if c['dataset'] == d and (kind is None or c['kind'] == kind)]

    def save(self, name, fields):
        write_rows(name, self.t[name], fields, self.base)


# ------------------------------------------------------------------ gates: each returns '' or why the row is refused
DATASET_FIELDS = ['dataset', 'title', 'publisher', 'landing', 'url', 'format', 'licence', 'credit', 'place', 'about',
                  'found_by', 'status', 'sha256', 'bytes', 'fetched_at']
STATUSES = {'proposed', 'approved', 'retired'}


def gate_fields(lib, r):
    miss = [k for k in ('dataset', 'title', 'url', 'licence', 'credit', 'about', 'found_by') if not (r.get(k) or '').strip()]
    return f'missing {", ".join(miss)}' if miss else ''


def gate_https(lib, r):
    return '' if r['url'].startswith('https://') else 'the url must be https'


def gate_licence(lib, r):
    use = {l['licence']: l['use'] for l in lib.t['licences']}.get(r['licence'])
    if use is None: return f'licence {r["licence"]!r} has no row in licences.csv'
    if use == 'refuse': return f'licence {r["licence"]!r} is refused: ' + next(l['about'] for l in lib.t['licences'] if l['licence'] == r['licence'])
    return ''


def gate_topic(lib, r):
    text = ' '.join(r.get(k, '') for k in ('title', 'about', 'url')).lower()
    for x in lib.t['refuse']:
        if x['pattern'] in text: return x['why']
    return ''


def gate_place(lib, r):
    return '' if r.get('place', '') in {p['place'] for p in lib.t['places']} else f'place {r.get("place")!r} has no row in places.csv'


def gate_status(lib, r):
    return '' if r.get('status') in STATUSES else f'status must be one of {sorted(STATUSES)}'


def gate_recipe(lib, r):
    steps = sorted((s for s in lib.t['recipes'] if s['dataset'] == r['dataset']), key=lambda s: int(s['step']))
    if not steps: return 'no recipe rows'
    if [int(s['step']) for s in steps] != list(range(1, len(steps) + 1)): return 'recipe steps must run 1, 2, 3 with no gaps'
    bad = [s['op'] for s in steps if s['op'] not in OPS]
    return f'unknown recipe op {bad[0]!r}' if bad else ''


def gate_columns(lib, r):
    kinds = {k['kind'] for k in lib.t['key_kinds']} | {'taxon_id', 'common_name', 'taxon_synonyms', 'range', 'rank', 'note',
                                                       'measure', 'category', 'lineage', 'label', 'piece'}
    bad = [c for c in lib.cols(r['dataset']) if c['kind'] not in kinds]
    if bad: return f'column {bad[0]["column"]!r} has unknown kind {bad[0]["kind"]!r}'
    lv = sorted(int(c['level']) for c in lib.cols(r['dataset'], 'rank'))
    if lv and lv != list(range(1, len(lv) + 1)): return 'rank levels must run 1, 2, 3 with no gaps or repeats'
    return ''


def gate_unique(lib, r):
    same = [x for x in lib.t['datasets'] if x is not r and (x['dataset'] == r['dataset'] or x['url'] == r['url'])]
    return f'already in the library as {same[0]["dataset"]!r}' if same else ''


GATES = [('fields', gate_fields), ('https', gate_https), ('licence', gate_licence), ('topic', gate_topic),
         ('place', gate_place), ('status', gate_status), ('recipe', gate_recipe), ('columns', gate_columns),
         ('unique', gate_unique)]


def run_gates(lib, r):
    for name, g in GATES:
        why = g(lib, r)
        if why: return name, why
    return '', ''


AUDIENCES = {'schools', 'nonprofits', 'civic', 'world', 'science', 'art'}
SPINE_KINDS = ('ein', 'nces_id', 'fips', 'zip5', 'state_us', 'iso3', 'geo', 'code', 'taxon_name')


def gate_catalog(lib, c, known):
    if c['dataset'] not in known: return f'catalog.csv names unknown dataset {c["dataset"]!r}'
    if c.get('audience') not in AUDIENCES: return f'catalog.csv {c["dataset"]}: audience {c.get("audience")!r} must be one of {sorted(AUDIENCES)}'
    miss = [k for k in ('grain', 'primary_key', 'pitfall') if not (c.get(k) or '').strip()]
    return f'catalog.csv {c["dataset"]}: missing {", ".join(miss)}' if miss else ''


def gate_taxonomy_row(lib, tx, known):
    for role in ('taxonomy', 'source', 'counts'):
        if tx.get(role) and tx[role] not in known: return f'taxonomies.csv {tx["tree"]}: unknown {role} dataset {tx[role]!r}'
    if len(lib.cols(tx['taxonomy'], 'rank')) < 2: return f'taxonomies.csv {tx["tree"]}: {tx["taxonomy"]!r} needs at least 2 rank columns'
    return ''


def check(lib):
    bad = []
    for r in lib.t['datasets']:
        g, why = run_gates(lib, r)
        if g: bad.append(f'{r["dataset"]}: gate {g}: {why}')
    known = {r['dataset'] for r in lib.t['datasets']}
    for name in ('columns', 'recipes'):
        for c in lib.t[name]:
            if c['dataset'] not in known: bad.append(f'{name}.csv names unknown dataset {c["dataset"]!r}')
    for c in lib.t.get('catalog', ()):
        w = gate_catalog(lib, c, known)
        if w: bad.append(w)
    if len({c['dataset'] for c in lib.t.get('catalog', ())}) != len(lib.t.get('catalog', ())):
        bad.append('catalog.csv has duplicate dataset rows')
    for tx in lib.t.get('taxonomies', ()):
        w = gate_taxonomy_row(lib, tx, known)
        if w: bad.append(w)
    import creators as CR                      # artistic sources: the creator rows and their counts pass their own gates
    bad += [f'creators: {k}: {w}' for k, w in CR.check(CR.Book(lib.base, lib))]
    orders = [int(x['order']) for x in lib.t['link_rules']]
    if orders != sorted(orders) or len(set(orders)) != len(orders): bad.append('link_rules.csv order must rise')
    return bad


# ------------------------------------------------------------------ recipes: a few ops, each a row
def http_get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'derpybase-library/0.1'})
    with urllib.request.urlopen(req, timeout=60) as f:
        return f.read()


def op_fetch(lib, d, state, s):
    r = lib.ds(d)
    path = os.path.join(CACHE, d + '.' + (r['format'].split('-')[0] or 'bin'))  # zip, csv, json
    if lib.fetcher is http_get and os.path.exists(path) and r['sha256']:
        data = open(path, 'rb').read()
    else:
        data = lib.fetcher(r['url'])
        if lib.fetcher is http_get: os.makedirs(CACHE, exist_ok=True); open(path, 'wb').write(data)
    h = hashlib.sha256(data).hexdigest()
    state['receipt'] = {'dataset': d, 'sha256': h, 'bytes': len(data), 'pinned': r['sha256'] or ''}
    if r['sha256'] and r['sha256'] != h:
        state['receipt']['changed'] = True  # the source moved on since we pinned it: say so, don't hide it
    state['bytes'] = data


def op_csv(lib, d, state, s):
    text = state.pop('bytes').decode('utf-8-sig')
    state['table'] = list(csv.DictReader(io.StringIO(text)))
    state['header'] = list(state['table'][0].keys()) if state['table'] else []


def op_replace(lib, d, state, s):
    a, b = s['arg2'].split('=', 1)
    for row in state['table']: row[s['arg']] = row[s['arg']].replace(a, b)


def op_blank(lib, d, state, s):
    for row in state['table']:
        for k, v in row.items():
            if v == s['arg']: row[k] = ''


def op_count(lib, d, state, s):
    n = {}
    for row in state['table']: n[row[s['arg']]] = n.get(row[s['arg']], 0) + 1
    state['table'] = [{s['arg']: k, 'n': str(v)} for k, v in sorted(n.items())]


def op_zip_members(lib, d, state, s):
    # keep the archive in memory; music.py lists the members under arg (a folder inside it)
    state['zip'] = state.pop('bytes'); state['prefix'] = s['arg']


def op_per_name(lib, d, state, s):
    state['live'] = True  # called per name by link(); nothing to read up front


OPS = {'zip-members': op_zip_members, 'fetch': op_fetch, 'csv': op_csv, 'replace': op_replace, 'blank': op_blank, 'count': op_count, 'per-name': op_per_name}


def fetch(lib, d):
    state = {}
    for s in sorted((s for s in lib.t['recipes'] if s['dataset'] == d), key=lambda s: int(s['step'])):
        OPS[s['op']](lib, d, state, s)
    return state


def pin(lib, receipt):
    r = lib.ds(receipt['dataset'])
    if not r['sha256']:
        r['sha256'], r['bytes'] = receipt['sha256'], str(receipt['bytes'])
        r['fetched_at'] = datetime.date.today().isoformat()
        lib.save('datasets', DATASET_FIELDS)


# ------------------------------------------------------------------ detect: what kind of key is each column
def detect(lib, table):
    out = []
    for col in (table[0].keys() if table else []):
        vals = [r[col] for r in table if r[col] not in ('', 'NA')][:500]
        for k in lib.t['key_kinds']:
            if vals and sum(bool(re.match(k['detect'], v)) for v in vals) / len(vals) >= float(k['share']):
                out.append({'column': col, 'kind': k['kind'], 'signal': k['signal'], 'share': f'{sum(bool(re.match(k["detect"], v)) for v in vals)}/{len(vals)}'})
                break
    return out


# ------------------------------------------------------------------ propose: the way an AI adds a dataset on the fly
def propose(lib, row, columns=(), recipe=()):
    row = {k: (row.get(k) or '') for k in DATASET_FIELDS}
    row['status'] = 'proposed'; row['sha256'] = row['bytes'] = row['fetched_at'] = ''
    pid = f'P{len(lib.t["proposals"]) + 1}'
    lib.t['datasets'].append(row); lib.t['columns'] += list(columns)
    lib.t['recipes'] += list(recipe) or [{'dataset': row['dataset'], 'step': '1', 'op': 'fetch', 'arg': '', 'arg2': '', 'about': ''},
                                         {'dataset': row['dataset'], 'step': '2', 'op': 'csv', 'arg': '', 'arg2': '', 'about': ''}]
    g, why = run_gates(lib, row)
    use = {l['licence']: l['use'] for l in lib.t['licences']}.get(row['licence'])
    note = ''
    if not g and use == 'point':
        # the licence lets us keep the pointer but not fetch or show the data: keep the row, skip the fetch
        note = 'point only: ' + next(l['about'] for l in lib.t['licences'] if l['licence'] == row['licence'])
    elif not g and row['format'] == 'csv':
        try:
            st = fetch(lib, row['dataset'])
            miss = [c['column'] for c in lib.cols(row['dataset']) if c['column'] not in st['header']]
            if miss: g, why = 'header', f'declared column {miss[0]!r} is not in the file'
            else: row['sha256'], row['bytes'] = st['receipt']['sha256'], str(st['receipt']['bytes']); row['fetched_at'] = datetime.date.today().isoformat()
        except Exception as e:
            g, why = 'fetch', f'could not fetch: {e}'
    rec = {'proposal': pid, 'dataset': row['dataset'], 'by': row['found_by'], 'at': datetime.date.today().isoformat(),
           'status': 'refused' if g else 'proposed', 'gate': g, 'why': why or note}
    lib.t['proposals'].append(rec)
    if g:  # a refused row leaves nothing behind but its line in the ledger
        lib.t['datasets'].remove(row)
        lib.t['columns'] = [c for c in lib.t['columns'] if c['dataset'] != row['dataset'] or c not in columns]
        lib.t['recipes'] = [s for s in lib.t['recipes'] if s['dataset'] != row['dataset']]
    return rec


# ------------------------------------------------------------------ link: names in your data to a taxonomy, by rows
def range_covers(rng, place):
    if not place or not place['country']: return True
    m = re.search(re.escape(place['country']) + r'\(([^)]*)\)', rng or '')
    return bool(m) and place['sub'] in [x.strip() for x in m.group(1).split(',')]


def _name_col(lib, ds):
    cols = lib.cols(ds, 'taxon_name') or lib.cols(ds, 'label') or sorted(lib.cols(ds, 'rank'), key=lambda c: int(c['level']))[-1:]
    return cols[0]['column']


def _suggest_close(nm, by_name):
    low = nm.lower()
    exact_ci = [k for k in by_name if k.lower() == low and k != nm]
    if exact_ci: return exact_ci[:2]
    if len(nm) < 12: return []
    pref = sorted(k for k in by_name if len(k) >= 10 and (low.startswith(k.lower() + ' ') or k.lower().startswith(low + ' ')))
    return pref[:2]


def link(lib, src_table, src_ds, tax_table, tax_ds):
    name_col = _name_col(lib, src_ds)
    code = (lib.cols(src_ds, 'code') or [{'column': None}])[0]['column']
    t_name = _name_col(lib, tax_ds)
    t_syn = (lib.cols(tax_ds, 'taxon_synonyms') or [{'column': None}])[0]['column']
    t_rng = (lib.cols(tax_ds, 'range') or [{'column': None}])[0]['column']
    t_note = (lib.cols(tax_ds, 'note') or [{'column': None}])[0]['column']
    note = lambda r: (r.get(t_note) or '') if t_note else ''
    place = next((p for p in lib.t['places'] if p['place'] == lib.ds(src_ds)['place']), None)
    by_name = {r[t_name]: r for r in tax_table if r.get(t_name)}
    by_syn = {}
    if t_syn:
        for r in tax_table:
            for n in (r[t_syn] or '').split('|'):
                n = n.strip()
                if n: by_syn.setdefault(n, []).append(r)
    rules = {x['test']: x for x in lib.t['link_rules']}
    out, seen_src = [], set()
    for s in src_table:
        nm = s[name_col].strip()
        cval = s[code] if code else ''
        if not nm or (cval, nm) in seen_src: continue
        seen_src.add((cval, nm))
        base = {'source': src_ds, 'code': cval, 'name': nm, 'taxonomy': tax_ds}
        hit = by_name.get(nm)
        if hit and t_rng and not range_covers(hit[t_rng], place):
            # the name is right but the animals here may now belong to a sister species: find who the range does cover
            genus = nm.split(' ')[0]
            # a sister in the same genus whose range covers the place, named in either species' notes
            alt = [r for r in tax_table if r[t_name].startswith(genus + ' ') and r[t_name] != nm and range_covers(r[t_rng], place)
                   and (r[t_name].split(' ')[1] in note(hit) or nm.split(' ')[1] in note(r))]
            ru = rules['range-covers-place']
            names = [r[t_name] for r in alt]
            out.append(dict(base, taxon=nm, suggest='|'.join(names), rule=ru['rule'], status=ru['status'],
                            reason=ru['reason'] + (f'. Recorded there instead: {", ".join(names)}. The taxonomy notes say {nm} "{note(hit)}"' if alt else '')))
        elif hit:
            ru = rules['same-name']; out.append(dict(base, taxon=nm, suggest='', rule=ru['rule'], status=ru['status'], reason=ru['reason']))
        elif nm in by_syn and len(by_syn[nm]) == 1:
            ru = rules['older-name']; out.append(dict(base, taxon=by_syn[nm][0][t_name], suggest='', rule=ru['rule'], status=ru['status'], reason=ru['reason']))
        else:
            cand = _suggest_close(nm, by_name)
            ru = rules['no-match']; out.append(dict(base, taxon='', suggest='|'.join(cand), rule=ru['rule'], status=ru['status'], reason=ru['reason']))
    return out


LINK_FIELDS = ['source', 'code', 'name', 'taxonomy', 'taxon', 'suggest', 'rule', 'status', 'reason']


# ------------------------------------------------------------------ tree: rank columns become lineage rows
def lineage(lib, tax_ds, table, keep=None):
    """Nodes {id, name, rank, parent}. keep: a set of leaf names; None keeps every row."""
    ranks = sorted(lib.cols(tax_ds, 'rank'), key=lambda c: int(c['level']))
    nodes, seen = [], set()
    for r in table:
        if keep is not None and r[ranks[-1]['column']] not in keep: continue
        parent = ''
        for c in ranks:
            v = r[c['column']]
            if not v: continue
            rank = 'species' if c is ranks[-1] else c['column']
            nid = rank + ':' + v
            if nid not in seen:
                seen.add(nid); nodes.append({'id': nid, 'name': v, 'rank': rank, 'parent': parent})
            parent = nid
    return nodes


# ------------------------------------------------------------------ join-spine matchmaker & multi-taxonomy build
def matchmaker(lib):
    """Join-Spine Matchmaker: connect datasets by shared key kind and audience so school & nonprofit analysts see instant 2-table recipes."""
    uses = {l['licence']: l['use'] for l in lib.t['licences']}
    cat = {c['dataset']: c for c in lib.t.get('catalog', ())}
    kinds = {k['kind']: k for k in lib.t['key_kinds']}
    eligible = {d['dataset']: d for d in lib.t['datasets'] if d['format'] == 'csv' and (uses.get(d['licence']) or '').startswith('derive')}
    by_kind = {}
    for c in lib.t['columns']:
        if c['dataset'] in eligible and c['kind'] in SPINE_KINDS:
            by_kind.setdefault(c['kind'], []).append((c['dataset'], c['column']))
    spines, recipes, seen_pairs = [], [], set()
    for kind in SPINE_KINDS:
        members = by_kind.get(kind, [])
        ds_cols = {}
        for d, col in members: ds_cols.setdefault(d, col)
        if len(ds_cols) < 2: continue
        kmeta = kinds.get(kind, {'title': kind, 'signal': kind, 'about': ''})
        spines.append({'kind': kind, 'title': kmeta['title'], 'signal': kmeta['signal'], 'about': kmeta['about'],
                       'datasets': [{'dataset': d, 'column': col, 'audience': cat.get(d, {}).get('audience', 'other'),
                                     'title': eligible[d]['title']} for d, col in sorted(ds_cols.items())]})
        items = sorted(ds_cols.items(), key=lambda x: ({'schools': 0, 'nonprofits': 1, 'civic': 2}.get(cat.get(x[0], {}).get('audience', ''), 9), x[0]))
        for i, (d1, c1) in enumerate(items):
            for d2, c2 in items[i + 1:]:
                a1, a2 = cat.get(d1, {}).get('audience', 'other'), cat.get(d2, {}).get('audience', 'other')
                if kind == 'geo' and 'schools' not in (a1, a2) and 'nonprofits' not in (a1, a2) and 'civic' not in (a1, a2):
                    continue
                pair = tuple(sorted((d1, d2))) + (kind,)
                if pair in seen_pairs: continue
                seen_pairs.add(pair)
                yr1 = next((c['column'] for c in lib.cols(d1, 'year')), '')
                yr2 = next((c['column'] for c in lib.cols(d2, 'year')), '')
                on = f'a."{c1}" = b."{c2}"' + (f' AND a."{yr1}" = b."{yr2}"' if yr1 and yr2 else '')
                sql = f'SELECT * FROM read_csv_auto(\'{eligible[d1]["url"]}\') a JOIN read_csv_auto(\'{eligible[d2]["url"]}\') b ON {on} LIMIT 25;'
                recipes.append({'kind': kind, 'kind_title': kmeta['title'], 'left': d1, 'left_title': eligible[d1]['title'], 'left_col': c1,
                                'left_audience': a1, 'right': d2, 'right_title': eligible[d2]['title'], 'right_col': c2, 'right_audience': a2,
                                'extra_key': 'year' if yr1 and yr2 else '', 'pitfall': cat.get(d1, {}).get('pitfall', '') or cat.get(d2, {}).get('pitfall', ''),
                                'sql': sql})
    recipes.sort(key=lambda r: (0 if {r['left_audience'], r['right_audience']} & {'schools', 'nonprofits', 'civic'} else 1,
                                SPINE_KINDS.index(r['kind']), r['left'], r['right']))
    return {'spines': spines, 'recipes': recipes}


def _build_tree_bundle(lib, tx, st):
    tax_ds, src_ds, cnt_ds = tx['taxonomy'], tx['source'], tx.get('counts') or ''
    tax_rows, src_rows = st[tax_ds]['table'], st[src_ds]['table']
    if tx.get('filter'):
        fk, fv = tx['filter'].split('=', 1)
        src_rows = [r for r in src_rows if r.get(fk) == fv]
    if tax_ds == 'mdd':
        tax_rows_live = [r for r in tax_rows if r.get('extinct') != '1']
    else:
        seen_leaf, tax_rows_live = set(), []
        leaf_col = sorted(lib.cols(tax_ds, 'rank'), key=lambda c: int(c['level']))[-1]['column']
        for r in tax_rows:
            lf = (r.get(leaf_col) or '').strip()
            if lf and lf not in seen_leaf: seen_leaf.add(lf); tax_rows_live.append(r)
    links = link(lib, src_rows, src_ds, tax_rows, tax_ds)
    rank_cols = [c['column'] for c in sorted(lib.cols(tax_ds, 'rank'), key=lambda c: int(c['level']))]
    ranks, leaf_col = rank_cols[:-1], rank_cols[-1]
    dicts = {k: [] for k in ranks}; ix = {k: {} for k in ranks}
    def code(k, v):
        if v not in ix[k]: ix[k][v] = len(dicts[k]); dicts[k].append(v)
        return ix[k][v]
    is_mdd = tax_ds == 'mdd'
    common_col = (lib.cols(tax_ds, 'common_name') or [{'column': None}])[0]['column']
    if is_mdd:
        species = [[code(k, r[k]) for k in ranks] + [r['sciName'].split(' ', 1)[1], r['mainCommonName'], int(r['phylosort'] or 0)] for r in tax_rows_live]
    else:
        species = [[code(k, r.get(k, '')) for k in ranks] + [r[leaf_col].strip(), (r.get(common_col) or '') if common_col else '', i]
                   for i, r in enumerate(tax_rows_live)]
    counts = {}
    if cnt_ds:
        ctab = st[cnt_ds]['table']
        if ctab and 'n' in ctab[0]:
            ck = next(k for k in ctab[0] if k != 'n')
            counts = {r[ck]: int(r['n']) for r in ctab}
        elif ctab:
            cname = _name_col(lib, cnt_ds)
            cmeas = (lib.cols(cnt_ds, 'measure') or [{'column': None}])[-1]['column']
            cyr = (lib.cols(cnt_ds, 'year') or [{'column': None}])[0]['column']
            best_yr = {}
            for r in ctab:
                nm_low = (r.get(cname) or '').strip().lower()
                yr = r.get(cyr, '') if cyr else ''
                try: val = int(float(r.get(cmeas) or 0))
                except ValueError: val = 0
                if nm_low and yr >= best_yr.get(nm_low, ''): best_yr[nm_low] = yr; counts[nm_low] = val
    sname_col = _name_col(lib, src_ds)
    scode_col = (lib.cols(src_ds, 'code') or [{'column': None}])[0]['column']
    scomm_col = (lib.cols(src_ds, 'common_name') or [{'column': None}])[0]['column']
    smeas_col = (lib.cols(src_ds, 'measure') or [{'column': None}])[0]['column']
    seen_y, yours = set(), []
    for s in src_rows:
        nm = (s.get(sname_col) or '').strip()
        cd = (s.get(scode_col) or '') if scode_col else ''
        if not nm or (cd, nm) in seen_y: continue
        seen_y.add((cd, nm))
        cap = counts.get(cd) if cd in counts else counts.get(nm.lower(), 1 if not cnt_ds else 0)
        yours.append({'code': cd or nm[:6].upper(), 'name': nm, 'common': (s.get(scomm_col) or '') if scomm_col else '',
                      'captures': cap, 'meanwgt': (s.get(smeas_col) or '') if smeas_col and is_mdd else ''})
    t_note = (lib.cols(tax_ds, 'note') or [{'column': None}])[0]['column']
    t_rng = (lib.cols(tax_ds, 'range') or [{'column': None}])[0]['column']
    need = {l['name'] for l in links} | {x for l in links for x in l['suggest'].split('|') if x}
    notes = {r[leaf_col]: r[t_note] for r in tax_rows if t_note and r.get(leaf_col) in need}
    rng = {r[leaf_col]: r[t_rng] for r in tax_rows if t_rng and r.get(leaf_col) in notes}
    return {'tree': tx['tree'], 'title': tx['title'], 'about': tx['about'], 'taxonomy': tax_ds, 'source': src_ds,
            'rootId': f"{tx['root_rank']}:{tx['root_name']}", 'rootName': tx['root_name'], 'rootRank': tx['root_rank'],
            'unit': tx['unit'], 'countLabel': tx['count_label'], 'colourRank': tx['colour_rank'], 'leafFull': not is_mdd,
            'ranks': ranks, 'dicts': dicts, 'species': species, 'yours': yours, 'links': links, 'notes': notes, 'ranges': rng}


# ------------------------------------------------------------------ build the page
def build(lib):
    tx_rows = lib.t.get('taxonomies') or [{'tree': 'mammals', 'title': 'Mammals (Portal species)', 'taxonomy': 'mdd', 'source': 'portal-species',
                                           'counts': 'portal-surveys', 'filter': '', 'root_rank': 'class', 'root_name': 'Mammalia',
                                           'unit': 'species', 'count_label': 'captures', 'colour_rank': 'order', 'about': ''}]
    need_ds = []
    for tx in tx_rows:
        for role in ('taxonomy', 'source', 'counts'):
            if tx.get(role) and tx[role] not in need_ds: need_ds.append(tx[role])
    st = {d: fetch(lib, d) for d in need_ds}
    for d, s in st.items(): pin(lib, s['receipt'])
    bundles = [_build_tree_bundle(lib, tx, st) for tx in tx_rows]
    m0 = bundles[0]
    os.makedirs(OUT, exist_ok=True)
    write_rows('links', m0['links'], LINK_FIELDS, OUT)
    sp = st['portal-species']['table']
    data = {'ranks': m0['ranks'], 'dicts': m0['dicts'], 'species': m0['species'], 'yours': m0['yours'], 'links': m0['links'],
            'notes': m0['notes'], 'ranges': m0['ranges'], 'trees': bundles, 'catalog': lib.t.get('catalog', []),
            'matchmaker': matchmaker(lib),
            'library': [{k: r[k] for k in DATASET_FIELDS} for r in lib.t['datasets']],
            'columns': lib.t['columns'], 'views': lib.t['views'], 'rules': lib.t['link_rules'], 'proposals': lib.t['proposals'],
            'creators': __import__('creators').card_json(__import__('creators').Book(lib.base, lib)),
            'kinds': lib.t['key_kinds'], 'licences': lib.t['licences'], 'settings': {r['key']: r['value'] for r in lib.t['settings']}, 'detected': detect(lib, sp), 'receipts': [s['receipt'] for s in st.values()]}
    tpl = open(os.path.join(HERE, 'page.src.html'), encoding='utf-8').read()
    js = open(os.path.join(HERE, 'tree.js'), encoding='utf-8').read()
    page = pagekit.fill(tpl, {'/*DATA*/': 'window.LIB=' + pagekit.js(data, ensure_ascii=False, separators=(',', ':')) + ';',
                              '/*TREEJS*/': pagekit.script(js), '/*TREECSS*/': pagekit.read(os.path.join(HERE, 'tree.css'))}, 'page.src.html')
    # the same rows for Studio's library workspace (semantic-layer/ux/embed.py reads it)
    open(os.path.join(HERE, 'lib.json'), 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    open(os.path.join(HERE, 'page.html'), 'w', encoding='utf-8').write(page)
    return data


def main(argv):
    lib = Lib()
    cmd = argv[1] if len(argv) > 1 else 'check'
    if cmd == 'check':
        bad = check(lib); print('\n'.join(bad) or f'all gates pass on {len(lib.t["datasets"])} datasets'); return 1 if bad else 0
    if cmd == 'fetch':
        s = fetch(lib, argv[2]); pin(lib, s.get('receipt', {'dataset': argv[2], 'sha256': '', 'bytes': 0}) if 'receipt' in s else {'dataset': argv[2], 'sha256': 'live', 'bytes': 0})
        print(json.dumps(s.get('receipt', {'live': True}))); print(f'{len(s.get("table", []))} rows, columns: {", ".join(s.get("header", []))}'); return 0
    if cmd == 'detect':
        for d in detect(lib, fetch(lib, argv[2])['table']): print(d)
        return 0
    if cmd == 'propose':
        spec = json.load(open(argv[2], encoding='utf-8'))
        if 'creator' in spec:                  # a creator behind artistic work: gated by creators.py, ledger line either way
            import creators as CR
            book = CR.Book(lib.base, lib); rec = CR.propose(book, spec['creator'], spec.get('observations', []))
            print(rec); CR.save(book); return 0 if rec['status'] == 'proposed' else 1
        rec = propose(lib, spec['dataset'], spec.get('columns', []), spec.get('recipe', []))
        print(rec)
        lib.save('proposals', ['proposal', 'dataset', 'by', 'at', 'status', 'gate', 'why'])
        if rec['status'] == 'proposed':
            lib.save('datasets', DATASET_FIELDS); lib.save('columns', ['dataset', 'column', 'kind', 'level', 'about'])
            lib.save('recipes', ['dataset', 'step', 'op', 'arg', 'arg2', 'about'])
        return 0 if rec['status'] == 'proposed' else 1
    if cmd == 'link':
        a, b = fetch(lib, argv[2])['table'], fetch(lib, argv[3])['table']
        out = link(lib, a, argv[2], b, argv[3]); os.makedirs(OUT, exist_ok=True); write_rows('links', out, LINK_FIELDS, OUT)
        for l in out: print(l['status'], l['name'], '->', l['taxon'] or '-', l['suggest'] and '(suggest ' + l['suggest'] + ')')
        return 0
    if cmd == 'build':
        d = build(lib); print(f'page.html: {len(d["species"])} mammal species, {len(d["yours"])} of yours, '
                              f'{sum(l["status"] == "linked" for l in d["links"])} linked, {sum(l["status"] != "linked" for l in d["links"])} for a person'); return 0
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
