# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Jira lens: our workflow logs seen as Jira tickets, and Jira tickets brought back as proposals.

Jira is a reporting interface here, the way Tableau and Power BI are: people know it and want to look at work in it,
so we project into it. It is not a set of rules we follow. Our rows stay the truth: the Tasks log (items, lanes,
steps, waits) and the Forks log (decisions, every road, how far each was explored, why one won). The lens is rows in
rows/: which kind of row becomes which issue type, which lane or verdict becomes which status, which attribute lands
in which field, and what Jira can't hold at all (rows/kept.csv). This file only reads those rows; it knows no
mapping of its own, and the build stops when a lane, verdict or attribute has no row saying where it goes.

    python3 modules/jira-lens/jira_lens.py build              -> views/ (Jira CSV import, REST plan, loss report, workflow, page)
    python3 modules/jira-lens/jira_lens.py check              -> every problem in the lens rows
    python3 modules/jira-lens/jira_lens.py back FILE [--out proposals.csv] [--at TIME]
                                                              -> a Jira CSV export or REST search JSON, as proposed rows

`back` never writes to our logs. Tickets we exported come back as proposed moves for their Tasks items (Jira says
Done -> we propose done, which still waits for a check by someone who isn't the owner); new tickets come back as
proposed new items. Feed the file to `python3 modules/tasks/tasks.py import FILE`, and the Tasks gate decides:
a move the gate refuses is held with its reason, exactly as if a person had tried it in our own page. Changes to
fork roads made in Jira are listed in views/drift.csv for a person, never applied.

Standard library only.
"""
import argparse, csv, datetime, hashlib, importlib.util, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ROWS = os.environ.get('JIRA_LENS_ROWS') or os.path.join(HERE, 'rows')
VIEWS = os.environ.get('JIRA_LENS_VIEWS') or os.path.join(HERE, 'views')

COLS = {
    'app': ['key', 'value'],
    'sources': ['source', 'kind', 'log', 'offset', 'about'],
    'types': ['source', 'kind', 'issue_type', 'parent', 'about'],
    'status': ['source', 'kind', 'attr', 'value', 'jira_status', 'category', 'resolution', 'label', 'about'],
    'fields': ['source', 'attr', 'target', 'how', 'about'],
    'links': ['source', 'attr', 'link_type', 'column', 'direction', 'about'],
    'kept': ['what', 'why_jira_cannot', 'where_it_stays'],
    'people': ['who', 'jira_name', 'about'],
    'jira-statuses': ['name', 'category', 'about'],
    'return': ['category', 'propose', 'needs', 'value', 'about'],
}
HOW = {'native', 'person', 'label', 'flag', 'section', 'checklist', 'link', 'date'}
CATEGORIES = {'new', 'indeterminate', 'done'}
LEVEL = {'Epic': 0, 'Task': 1, 'Bug': 1, 'Story': 1, 'Sub-task': 2}
LABEL_BAD = re.compile(r'\s+')


def _mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read(table, rows=None):
    with open(os.path.join(rows or ROWS, table + '.csv'), newline='', encoding='utf-8-sig') as fh:
        r = csv.DictReader(fh)
        if r.fieldnames != COLS[table]:
            raise SystemExit('%s.csv: columns should be %s, not %s' % (table, ','.join(COLS[table]), ','.join(r.fieldnames or [])))
        return list(r)


def load(rows=None):
    L = {t: read(t, rows) for t in COLS}
    L['app_'] = {r['key']: r['value'] for r in L['app']}
    return L


def load_sources(L, repo=REPO):
    """Our side: the Tasks rows folded through their gate, and the Forks log folded."""
    tasks = _mod('tasks_for_lens', os.path.join(repo, 'modules', 'tasks', 'tasks.py'))
    forks = _mod('forks_for_lens', os.path.join(repo, 'modules', 'forks', 'forks.py'))
    T = tasks.load(os.environ.get('JIRA_LENS_TASKS_ROWS') or os.path.join(repo, 'modules', 'tasks', 'rows'))
    flog = forks.read_csv(os.environ.get('JIRA_LENS_FORKS_LOG') or os.path.join(repo, 'modules', 'forks', 'rows', 'log.csv'))
    fattrs = forks.read_csv(os.path.join(repo, 'modules', 'forks', 'rows', 'attrs.csv'))
    return {'T': T, 'tasks_mod': tasks, 'flog': flog, 'forks_mod': forks, 'fattrs': fattrs}


# ---------------------------------------------------------------- check

def check(L, S):
    """Every gap between our rows and the lens: a lane, verdict, status or attribute with no row saying where it goes."""
    bad = []
    app = L['app_']
    for k in ('project', 'id_base', 'importer', 'import_area', 'summary_max', 'label_prefix', 'fork_epic'):
        if not app.get(k): bad.append('app: %s is missing' % k)
    if not app.get('id_base', '').isdigit(): bad.append('app id_base %r is not a whole number' % app.get('id_base'))
    if app.get('jira_url') and not re.match(r'^https://', app['jira_url']): bad.append('app jira_url must be https://')
    kinds = {(r['source'], r['kind']) for r in L['sources']}
    for r in L['types']:
        if (r['source'], r['kind']) not in kinds: bad.append('types %s/%s: not in sources.csv' % (r['source'], r['kind']))
        if r['issue_type'] not in LEVEL: bad.append('types %s/%s: issue type %r is not one of %s' % (r['source'], r['kind'], r['issue_type'], '|'.join(LEVEL)))
    for k in kinds:
        if k not in {(r['source'], r['kind']) for r in L['types']}: bad.append('sources %s/%s: no row in types.csv' % k)
    for r in L['status'] + L['jira-statuses'] + L['return']:
        if r['category'] not in CATEGORIES: bad.append('%r: category %r is not new|indeterminate|done' % (r.get('value') or r.get('name') or r.get('propose'), r['category']))
    for r in L['fields']:
        if r['how'] not in HOW: bad.append('fields %s.%s: how %r is not one of %s' % (r['source'], r['attr'], r['how'], '|'.join(sorted(HOW))))
    have = {(r['source'], r['attr']) for r in L['fields']}
    # every attribute either side can write must have a row: a new one with nowhere to go stops the build
    for a in sorted(S['tasks_mod'].ATTRS):
        if ('tasks', a) not in have: bad.append('fields: tasks attribute %r has no row saying where it goes in Jira' % a)
    for r in S['fattrs']:
        if ('forks', r['attr']) not in have: bad.append('fields: forks attribute %r has no row saying where it goes in Jira' % r['attr'])
    st = {(r['source'], r['kind'], r['value']) for r in L['status']}
    for r in S['T']['lanes']:
        if ('tasks', 'item', r['status']) not in st: bad.append('status: Tasks lane %r has no Jira status row' % r['status'])
    for r in S['fattrs']:
        if (r['on'], r['attr']) in (('decision', 'status'), ('option', 'verdict')):
            for v in r['values'].split('|'):
                if ('forks', r['on'], v) not in st: bad.append('status: forks %s %s %r has no Jira status row' % (r['on'], r['attr'], v))
    for r in L['return']:
        if r['propose'] not in {x['status'] for x in S['T']['lanes']}: bad.append('return %s: %r is not a Tasks lane' % (r['category'], r['propose']))
    known = {x['who'] for x in S['T']['people']}
    for r in L['people']:
        if r['who'] not in known: bad.append('people %s: not in modules/tasks/rows/people.csv' % r['who'])
    if app.get('importer') not in known: bad.append('app importer %r is not in modules/tasks/rows/people.csv' % app.get('importer'))
    return bad


# ---------------------------------------------------------------- project (our rows -> issues)

def slug_label(s):
    return LABEL_BAD.sub('-', s.strip())


def status_row(L, source, kind, value):
    for r in L['status']:
        if r['source'] == source and r['kind'] == kind and r['value'] == (value or ''):
            return r
    for r in L['status']:
        if r['source'] == source and r['kind'] == kind and r['attr'] == '':
            return r
    raise KeyError('%s/%s %r' % (source, kind, value))


def project(L, S):
    """Our folded rows -> a list of issues, parents first. Pure: same rows, same issues, same ids."""
    app = L['app_']
    base = int(app['id_base'])
    pre = app['label_prefix']
    smax = int(app['summary_max'])
    off = {(r['source'], r['kind']): int(r['offset']) for r in L['sources']}
    typ = {(r['source'], r['kind']): r for r in L['types']}
    fields = {(r['source'], r['attr']): r for r in L['fields']}
    people = {r['who']: r['jira_name'] for r in L['people']}
    names = {r['who']: r['name'] for r in S['T']['people']}
    links = {(r['source'], r['attr']): r for r in L['links']}
    areas = {r['area']: r for r in S['T']['areas']}
    issues, by_ref = [], {}

    def parent_of(source, kind, area=None, decision=None):
        how = typ[(source, kind)]['parent']          # rows/types.csv says what a kind hangs off
        if how == 'area': return 'goal:' + area if area in areas else 'goal:forks'
        if how == 'decision': return 'fork:' + decision if decision else None
        return None

    def add(ref, source, kind, n, summary, status_value, labels, sections, kept_rows, created, parent_ref=None, owner=None):
        st = status_row(L, source, kind, status_value)
        full = summary or ref
        summ = full if len(full) <= smax else full[:smax - 1] + '\u2026'
        labs = [slug_label('%s:%s' % (pre, ref))] + [slug_label(x) for x in labels if x]
        if st['label']: labs.append(st['label'])
        lost = []
        if summ != full:
            lost.append('summary cut to %d characters' % smax); sections = [('Full summary', [full])] + sections
        assignee = ''
        if owner:
            assignee = people.get(owner, '')
            if not assignee:
                sections = [('Owner', [names.get(owner, owner)])] + sections
        it = {'ref': ref, 'source': source, 'kind': kind, 'id': base + off[(source, kind)] + n,
              'type': typ[(source, kind)]['issue_type'], 'parent_ref': parent_ref, 'summary': summ,
              'status': st['jira_status'], 'category': st['category'], 'resolution': st['resolution'],
              'our_status': status_value or '', 'labels': sorted(set(labs)), 'sections': sections,
              'assignee': assignee, 'created': created, 'links': {}, 'rows_left': kept_rows, 'lost': lost}
        issues.append(it); by_ref[ref] = it
        return it

    def sec(source, attr, values):
        f = fields[(source, attr)]
        return (f['about'] or attr, values) if f['how'] in ('section', 'checklist') else None

    # goals -> epics
    for n, r in enumerate(S['T']['areas']):
        add('goal:' + r['area'], 'tasks', 'area', n, r['name'], '', ['goal-' + r['area']],
            [('Goal', [r['goal']])] if r['goal'] else [], 1, '')
    fork_epic = add('goal:forks', 'tasks', 'area', 999, app['fork_epic'], '', ['goal-forks'],
                    [('Goal', [app.get('fork_epic_goal', '')])], 1, '')

    # Tasks items
    items, held = S['tasks_mod'].fold(S['T'])
    held_by = {}
    for h in held: held_by[h['item']] = held_by.get(h['item'], 0) + 1
    tlinks = []
    for it in sorted(items.values(), key=lambda x: x['order']):
        secs, labels = [], []
        if it.get('guild'): labels.append('guild-' + it['guild'])
        if it['step']:
            done = set(it['stepdone'])
            secs.append((fields[('tasks', 'step')]['about'], ['[%s] %s' % ('x' if s in done else ' ', s) for s in it['step']]))
        for a in ('result', 'blocked_on', 'needs', 'ask', 'options', 'answer', 'note', 'revisit_if', 'wake_on',
                  'rechecked', 'fix_local', 'pushed', 'asked_again'):
            if it.get(a):
                v = names.get(it[a], it[a]) if a == 'needs' else it[a]
                secs.append(sec('tasks', a, [v]))
        if it['link']: secs.append(sec('tasks', 'link', it['link']))
        if held_by.get(it['id']): secs.append(('Held by our gate', ['%d move(s) refused and kept with their reason in DERPYBase' % held_by[it['id']]]))
        parent = parent_of('tasks', 'item', area=it.get('area'))
        x = add('task:' + it['id'], 'tasks', 'item', it['order'], it.get('title', it['id']), it.get('status'), labels,
                [s for s in secs if s], len(it['history']), it['posted'], parent, it.get('owner'))
        if it.get('due'): x['due'] = it['due']
        for a in it['after']: tlinks.append((x, 'task:' + a, links[('tasks', 'after')]))

    # Forks: decisions, their options, incidents
    st = S['forks_mod'].fold(S['flog'])
    rows_per = {}
    for r in S['flog']:
        m = re.match(r'^(fork|incident):([^/]+)(?:/(.+))?$', r['item'])
        if m: rows_per[r['item']] = rows_per.get(r['item'], 0) + 1
    order = sorted(st['decisions'].values(), key=lambda d: d['opened_i'])
    oi = 0
    for n, d in enumerate(order):
        labels = ['stakes-' + d['stakes'] if d.get('stakes') else '', 'origin-' + d['origin'] if d.get('origin') else '',
                  'area-' + d['area'] if d.get('area') else '']
        if d.get('human_pick') and d.get('human_pick') != d.get('chose'): labels.append('human-picked-other')
        secs = []
        for a in ('where', 'chose', 'why', 'picked_by', 'pick_receipt', 'human_why', 'note'):
            v = d.get(a)
            if v: secs.append(sec('forks', a, v if isinstance(v, list) else [v]))
        roads = sorted(d['options'].values(), key=lambda o: o['added_i'])
        secs.append(('Roads', ['%s: %s (%s, %s)' % (o['id'], o.get('label', ''), o.get('depth', 'named'), o.get('verdict', 'not judged')) for o in roads]))
        parent = parent_of('forks', 'decision', area=d.get('area'))
        add('fork:' + d['id'], 'forks', 'decision', n, d.get('ask', d['id']), d.get('status'), labels, secs,
            rows_per.get('fork:' + d['id'], 0), S['forks_mod'].iso(d['opened']), parent)
        for o in roads:
            olabels = ['depth-' + o['depth'] if o.get('depth') else '']
            osecs = []
            for a in ('result', 'evidence', 'minutes', 'revisit_if'):
                v = o.get(a)
                if v: osecs.append(sec('forks', a, v if isinstance(v, list) else [v]))
            ref = 'option:%s/%s' % (d['id'], o['id'])
            add(ref, 'forks', 'option', oi, o.get('label', o['id']), o.get('verdict'), olabels, osecs,
                rows_per.get('fork:%s/%s' % (d['id'], o['id']), 0),
                S['forks_mod'].iso(o['added']), parent_of('forks', 'option', decision=d['id']))
            oi += 1
    for n, inc in enumerate(sorted(st['incidents'].values(), key=lambda x: x['at_i'])):
        secs = [s for s in (sec('forks', 'found_by', [inc['found_by']]) if inc.get('found_by') else None,) if s]
        dref = inc.get('decision', '')
        x = add('incident:' + inc['id'], 'forks', 'incident', n, inc.get('says', inc['id']), '', [], secs,
                rows_per.get('incident:' + inc['id'], 0), S['forks_mod'].iso(inc['at']),
                parent_ref=parent_of('forks', 'incident'))
        if dref.startswith('fork:'): tlinks.append((x, dref, links[('forks', 'decision')]))

    for x, target, lk in tlinks:
        t = by_ref.get(target)
        if t is None:
            x['lost'].append('link to %s: not an issue in this export' % target); continue
        x['links'].setdefault(lk['column'], []).append(t['id'])
    for x in issues:
        p = x['parent_ref']
        x['parent_id'] = by_ref[p]['id'] if p in by_ref else ''
        if p and p not in by_ref: x['lost'].append('parent %s: not an issue in this export' % p)
    issues.sort(key=lambda x: (LEVEL[x['type']], x['id']))
    ids = [x['id'] for x in issues]
    if len(ids) != len(set(ids)): raise SystemExit('two issues got the same Issue Id: widen the offsets in rows/sources.csv')
    return issues, held


# ---------------------------------------------------------------- writers

def wiki(x):
    """Jira's text format for the description: our sections, then what stays only with us."""
    out = []
    for title, vals in x['sections']:
        out.append('h3. ' + title)
        out += [('* ' + v) for v in vals]
    out.append('h3. Kept in DERPYBase')
    out.append('* This ticket is a view. The source of truth is %d row(s) in DERPYBase, with their history, holds and both clocks.' % x['rows_left'])
    out.append('* ID: ' + x['ref'])
    out += ['* Not carried: ' + l for l in x['lost']]
    return '\n'.join(out)


def import_csv(issues, L):
    """The file Jira Cloud's CSV importer takes. Parents come before children, and Parent holds the parent's Issue Id."""
    cols_link = sorted({c for x in issues for c in x['links']})
    nlab = max(len(x['labels']) for x in issues)
    nlink = {c: max(len(x['links'].get(c, [])) for x in issues) for c in cols_link}     # one value a column, like Labels
    head = ['Issue Id', 'Parent', 'Issue Type', 'Summary', 'Status', 'Resolution', 'Assignee', 'Created', 'Due Date', 'Description'] \
        + ['Labels'] * nlab + [c for c in cols_link for _ in range(nlink[c])]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(head)
    for x in issues:
        labs = x['labels'] + [''] * (nlab - len(x['labels']))
        w.writerow([x['id'], x['parent_id'], x['type'], x['summary'], x['status'], x['resolution'], x['assignee'],
                    x['created'], x.get('due', ''), wiki(x)] + labs
                   + [v for c in cols_link for v in (x['links'].get(c, []) + [''] * nlink[c])[:nlink[c]]])
    return buf.getvalue()


def adf(x):
    """The same description as Atlassian Document Format, for the REST API."""
    content = []
    for title, vals in x['sections'] + [('Kept in DERPYBase', ['Source of truth: %d row(s) in DERPYBase' % x['rows_left'], 'ID: ' + x['ref']] + ['Not carried: ' + l for l in x['lost']])]:
        content.append({'type': 'heading', 'attrs': {'level': 3}, 'content': [{'type': 'text', 'text': title}]})
        content.append({'type': 'bulletList', 'content': [{'type': 'listItem', 'content': [{'type': 'paragraph', 'content': [{'type': 'text', 'text': v}]}]} for v in vals if v]})
    return {'type': 'doc', 'version': 1, 'content': [c for c in content if c.get('content')]}


def rest_plan(issues, L):
    """For an agent with a Jira token: create in waves (epics, then tasks and bugs, then sub-tasks), swapping each
    parent ref for the key the wave before returned, then create the links. Nothing here calls Jira."""
    app = L['app_']
    by_id = {x['id']: x for x in issues}
    waves = {}
    for x in issues:
        f = {'project': {'key': app['project']}, 'summary': x['summary'], 'issuetype': {'name': x['type']},
             'labels': x['labels'], 'description': adf(x)}
        if x.get('due'): f['duedate'] = x['due'][:10]
        waves.setdefault(LEVEL[x['type']], []).append({'ref': x['ref'], 'parent_ref': x['parent_ref'] if x['parent_id'] else None,
                                                        'status': x['status'], 'resolution': x['resolution'] or None, 'fields': f})
    lk = {r['column']: r for r in L['links']}
    links = []
    for x in issues:
        for col, ids in x['links'].items():
            for i in ids:
                a, b = (by_id[i]['ref'], x['ref']) if lk[col]['direction'] == 'inward' else (x['ref'], by_id[i]['ref'])
                links.append({'type': lk[col]['link_type'], 'outward_ref': a, 'inward_ref': b})
    return {'about': 'POST /rest/api/3/issue/bulk per wave (at most 50 issues a call), parent {"key": <key from the earlier wave>}; '
                     'then transition each issue to its status; then POST /rest/api/3/issueLink for each link. '
                     'Generated from DERPYBase rows; nothing here is the source of truth.',
            'project': app['project'], 'waves': [waves[k] for k in sorted(waves)], 'links': links}


def loss_rows(issues):
    out = []
    for x in issues:
        out.append({'ref': x['ref'], 'issue_id': x['id'], 'type': x['type'], 'status': x['status'],
                    'rows_left_behind': x['rows_left'], 'not_carried': ' | '.join(x['lost'])})
    return out


def workflow_rows(S, L):
    """Our gate as the Jira workflow an admin could build: one transition per move row, with its condition."""
    st = {(r['source'], r['kind'], r['value']): r for r in L['status']}
    out = []
    for m in S['T']['moves']:
        fr = 'any' if m['from'] == '*' else st[('tasks', 'item', m['from'])]['jira_status'] + ' (%s)' % m['from']
        to = st[('tasks', 'item', m['to'])]
        out.append({'transition': '%s -> %s' % (m['from'], m['to']), 'jira_from': fr,
                    'jira_to': '%s (%s)' % (to['jira_status'], m['to']), 'who_may': m['who'],
                    'needs_field_first': m['needs'], 'jira_condition_or_validator': (m['why_not'] + ('; ' if m['why_not'] and m['needs_why'] else '') + m['needs_why']).strip(),
                    'enforced_in_jira': 'only if an admin builds it'})
    return out


def write_csv(path, rows, cols=None):
    cols = cols or (list(rows[0]) if rows else [])
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, cols, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def built_from(repo=REPO):
    """Which logs this snapshot was built from, so a stale view says so: the views are rebuilt, never edited."""
    out = {}
    for m in ('tasks', 'forks'):
        p = os.path.join(repo, 'modules', m, 'rows', 'log.csv')
        with open(p, 'rb') as fh: b = fh.read()
        out['modules/%s/rows/log.csv' % m] = {'rows': b.count(b'\n') - 1, 'sha256': hashlib.sha256(b).hexdigest()[:16]}
    return out


def summary(issues, held, L):
    from collections import Counter
    c = Counter(x['type'] for x in issues)
    roads = Counter(x['our_status'] or 'not judged' for x in issues if x['kind'] == 'option')
    cat = Counter(x['category'] for x in issues)
    return {'built_from': built_from(), 'issues': len(issues), 'types': dict(c), 'roads': dict(roads), 'categories': dict(cat),
            'rows_left_behind': sum(x['rows_left'] for x in issues), 'held_rows': len(held),
            'not_carried': sum(len(x['lost']) for x in issues), 'kept': L['kept']}


def build(rows=None, views=None, repo=REPO):
    L = load(rows); S = load_sources(L, repo)
    bad = check(L, S)
    if bad: raise SystemExit('\n'.join(bad))
    issues, held = project(L, S)
    views = views or VIEWS
    os.makedirs(views, exist_ok=True)
    with open(os.path.join(views, 'jira-import.csv'), 'w', newline='', encoding='utf-8') as fh: fh.write(import_csv(issues, L))
    with open(os.path.join(views, 'jira-plan.json'), 'w', encoding='utf-8') as fh: json.dump(rest_plan(issues, L), fh, indent=1, ensure_ascii=False); fh.write('\n')
    write_csv(os.path.join(views, 'loss.csv'), loss_rows(issues))
    write_csv(os.path.join(views, 'workflow.csv'), workflow_rows(S, L))
    sm = summary(issues, held, L)
    with open(os.path.join(views, 'summary.json'), 'w', encoding='utf-8') as fh: json.dump(sm, fh, indent=1, ensure_ascii=False); fh.write('\n')
    page_path = os.path.join(HERE, 'page.html')
    if os.path.exists(page_path):
        data = {'issues': [{k: x[k] for k in ('ref', 'id', 'type', 'kind', 'summary', 'status', 'category', 'resolution', 'our_status',
                                              'labels', 'parent_id', 'rows_left', 'lost', 'links')} | {'sections': x['sections']} for x in issues],
                'summary': sm, 'fields': L['fields'], 'status': L['status'], 'project': L['app_']['project']}
        feel = os.path.join(repo, 'semantic-layer', 'ux', 'feel')
        def rd(n):
            with open(os.path.join(feel, n), encoding='utf-8') as fh: return fh.read()
        pagekit = _mod('pagekit_for_lens', os.path.join(repo, 'semantic-layer', 'ux', 'pagekit', 'pagekit.py'))
        with open(page_path, encoding='utf-8') as fh: page = fh.read()
        page = pagekit.fill(page, {'/*FEEL_CSS*/': rd('feel.css'), '/*DATA*/null': pagekit.js(data, ensure_ascii=False, separators=(',', ':')),
                                   '/*FEEL_JS*/': pagekit.script(rd('feel.js'))}, 'jira-lens index.html')
        pagekit.write(os.path.join(HERE, 'index.html'), page)
    print('%d issues (%s); %d rows stay behind in DERPYBase; %d held rows' % (
        sm['issues'], ', '.join('%d %s' % (v, k) for k, v in sorted(sm['types'].items())), sm['rows_left_behind'], sm['held_rows']))
    return issues


# ---------------------------------------------------------------- back (Jira -> proposals)

def read_jira(path):
    """A Jira CSV export (repeated Labels columns are fine) or a REST search response, as plain dicts."""
    with open(path, encoding='utf-8-sig') as fh: text = fh.read()
    if text.lstrip().startswith('{') or text.lstrip().startswith('['):
        data = json.loads(text)
        raw = data.get('issues', data) if isinstance(data, dict) else data
        out = []
        for i in raw:
            f = i.get('fields', {})
            st = f.get('status') or {}
            out.append({'key': i.get('key', ''), 'summary': f.get('summary', ''), 'status': st.get('name', ''),
                        'category': ((st.get('statusCategory') or {}).get('key') or ''),
                        'labels': list(f.get('labels') or []), 'assignee': ((f.get('assignee') or {}).get('displayName') or ''),
                        'type': (f.get('issuetype') or {}).get('name', ''), 'parent': (f.get('parent') or {}).get('key', '')})
        return out
    r = csv.reader(io.StringIO(text))
    head = [h.strip().lower() for h in next(r)]

    def col(row, name):
        return [row[i] for i, h in enumerate(head) if h == name and i < len(row)]
    out = []
    for row in r:
        if not any(row): continue
        first = lambda n: (col(row, n) or [''])[0]
        out.append({'key': first('issue key') or first('issue id'), 'summary': first('summary'), 'status': first('status'),
                    'category': first('status category').lower().replace('to do', 'new').replace('in progress', 'indeterminate'),
                    'labels': [x for x in col(row, 'labels') if x], 'assignee': first('assignee'),
                    'type': first('issue type'), 'parent': first('parent') or first('parent id')})
    return out


def back(path, L, S, at):
    """Jira tickets -> (proposal rows for the Tasks gate, drift rows for a person). Writes nothing to our logs."""
    app = L['app_']
    pre = app['label_prefix'] + ':'
    who = app['importer']
    names = {r['name'].lower(): r['category'] for r in L['jira-statuses']}
    ret = {r['category']: r for r in L['return']}
    issues, _ = project(L, S)
    ours = {x['ref']: x for x in issues}
    items, _ = S['tasks_mod'].fold(S['T'])
    areas = {r['area'] for r in S['T']['areas']}
    props, drift = [], []
    taken = set(items)
    for j in read_jira(path):
        cat = j['category'] if j['category'] in CATEGORIES else names.get(j['status'].lower(), '')
        ref = next((l[len(pre):] for l in j['labels'] if l.startswith(pre)), None)
        if ref and ref in ours:
            x = ours[ref]
            if not cat:
                drift.append({'key': j['key'], 'ref': ref, 'what': 'status', 'ours': x['status'], 'jira': j['status'], 'what_happens': 'Jira status %r is not in rows/jira-statuses.csv: add it, then run back again' % j['status']}); continue
            if cat == x['category']: continue
            if x['kind'] == 'item':
                r = ret[cat]
                iid = ref.split(':', 1)[1]
                if r['needs'] and not items[iid].get(r['needs']):
                    props.append([at, who, iid, r['needs'], r['value'].format(key=j['key'])])
                props.append([at, who, iid, 'status', r['propose']])
                drift.append({'key': j['key'], 'ref': ref, 'what': 'status', 'ours': x['status'], 'jira': j['status'],
                              'what_happens': 'proposed as %s; the Tasks gate decides' % r['propose']})
            else:
                drift.append({'key': j['key'], 'ref': ref, 'what': 'status', 'ours': x['status'], 'jira': j['status'],
                              'what_happens': 'a %s is changed in the Forks log, not from Jira: a person looks' % x['kind']})
            continue
        if ref:
            drift.append({'key': j['key'], 'ref': ref, 'what': 'unknown id', 'ours': '', 'jira': j['status'],
                          'what_happens': 'carries our label but no such row: a person looks'}); continue
        base = iid = 'jira-' + re.sub(r'[^a-z0-9]+', '-', (j['key'] or j['summary']).lower()).strip('-')
        n = 2
        while iid in taken: iid = '%s-%d' % (base, n); n += 1
        taken.add(iid)
        goal = next((l[len('goal-'):] for l in j['labels'] if l.startswith('goal-') and l[5:] in areas), app['import_area'])
        props += [[at, who, iid, 'title', j['summary'] or j['key']], [at, who, iid, 'area', goal],
                  [at, who, iid, 'status', 'open'],
                  [at, who, iid, 'note', 'From Jira %s (%s, %s%s)' % (j['key'], j['type'] or 'issue', j['status'] or 'no status',
                                                                    ', assigned to ' + j['assignee'] if j['assignee'] else '')]]
        if app.get('jira_url') and j['key']: props.append([at, who, iid, 'link', app['jira_url'].rstrip('/') + '/browse/' + j['key']])
        drift.append({'key': j['key'], 'ref': 'task:' + iid, 'what': 'new', 'ours': '', 'jira': j['status'], 'what_happens': 'proposed as a new item, open'})
    return props, drift


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('build'); sub.add_parser('check')
    b = sub.add_parser('back'); b.add_argument('file'); b.add_argument('--out', default='jira-proposals.csv'); b.add_argument('--at')
    o = p.parse_args(argv)
    if o.cmd == 'build':
        build(); return 0
    L = load(); S = load_sources(L)
    bad = check(L, S)
    if o.cmd == 'check':
        print('\n'.join(bad) or 'lens rows cover every lane, verdict and attribute'); return 1 if bad else 0
    if bad: raise SystemExit('\n'.join(bad))
    props, drift = back(o.file, L, S, o.at or now())
    with open(o.out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(['at', 'by', 'item', 'attr', 'value']); w.writerows(props)
    write_csv(os.path.join(VIEWS, 'drift.csv'), drift, ['key', 'ref', 'what', 'ours', 'jira', 'what_happens'])
    print('%d proposed row(s) in %s; %d ticket(s) differ (views/drift.csv). Next: python3 modules/tasks/tasks.py import %s'
          % (len(props), o.out, len(drift), o.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
