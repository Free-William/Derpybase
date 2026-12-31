"""Process flowcharts as rows: each box says who does it, how free it is, and what holds it.

The logic lives in rows: the lints are SQL in rows/lints.csv, run on the host engine (DuckDB when
installed, else Python's built-in SQLite, with the same SQL). This file only loads the rows, runs
them, resolves the pointers in enforced_by against the repository, compares the drawn charts
(mermaid blocks in the source documents) with the rows, and renders the views.

    python flows.py build            # views/lints.csv and views/report.md from the rows
    python flows.py check            # rows valid, pointers resolve, drawings match rows, views fresh
    python flows.py mermaid F1       # one flow as a mermaid chart, boxes coloured by what holds them
    python flows.py lints [--engine duckdb|sqlite]
"""
import argparse
import csv
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, 'rows')
VIEWS = os.path.join(HERE, 'views')
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

KINDS = {'start', 'act', 'decide', 'end'}
FREEDOMS = {'fixed', 'any_way', 'judgment'}
LEVELS = ['checked', 'recorded', 'ask', 'reminder', 'none']
TABLES = ('flows', 'steps', 'edges', 'io')


def read(name, rows=ROWS):
    with open(os.path.join(rows, name + '.csv'), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def text(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, body):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(body)


def load(rows=ROWS):
    return {t: read(t, rows) for t in TABLES}


def connect(data, engine=None):
    """Load the tables into DuckDB (default when installed) or SQLite; both run the same lint SQL."""
    if engine in (None, 'duckdb'):
        try:
            import duckdb
            con = duckdb.connect()
            kind = 'duckdb'
        except ImportError:
            if engine == 'duckdb':
                raise
            engine = 'sqlite'
    if engine == 'sqlite':
        import sqlite3
        con = sqlite3.connect(':memory:')
        kind = 'sqlite'
    for t, rows in data.items():
        cols = list(rows[0].keys()) if rows else read_header(t)
        con.execute('CREATE TABLE %s (%s)' % (t, ', '.join('%s VARCHAR' % c for c in cols)))
        if rows:
            con.executemany('INSERT INTO %s VALUES (%s)' % (t, ', '.join('?' * len(cols))),
                            [tuple(r[c] for c in cols) for r in rows])
    return con, kind


def read_header(t):
    with open(os.path.join(ROWS, t + '.csv'), newline='', encoding='utf-8') as f:
        return next(csv.reader(f))


def run_lints(data, engine=None, lints=None):
    con, kind = connect(data, engine)
    out = []
    try:
        for lint in lints or read('lints'):
            for flow, step, detail in con.execute(lint['sql']).fetchall():
                out.append({'lint': lint['id'], 'name': lint['name'], 'kind': lint['kind'],
                            'flow': flow, 'step': step, 'detail': detail})
    finally:
        con.close()
    out.sort(key=lambda r: (r['flow'], r['lint'], r['step']))
    return out, kind


# ---- validation and pointers -------------------------------------------------------------------

def validate(data):
    errs = []
    flows = {f['flow'] for f in data['flows']}
    steps = {(s['flow'], s['step']) for s in data['steps']}
    for f in data['flows']:
        if len(f['why'].split()) < 6:
            errs.append('%s: why under six words' % f['flow'])
    for s in data['steps']:
        where = '%s %s' % (s['flow'], s['step'])
        if s['flow'] not in flows:
            errs.append(where + ': unknown flow')
        if s['kind'] not in KINDS:
            errs.append(where + ': kind %r not in %s' % (s['kind'], sorted(KINDS)))
        if s['freedom'] not in FREEDOMS:
            errs.append(where + ': freedom %r not in %s' % (s['freedom'], sorted(FREEDOMS)))
        if s['level'] not in LEVELS:
            errs.append(where + ': level %r not in %s' % (s['level'], LEVELS))
        if s['level'] in ('checked', 'recorded', 'ask') and not s['enforced_by']:
            errs.append(where + ': level %s needs an enforced_by pointer' % s['level'])
    for e in data['edges']:
        for end in ('src', 'dst'):
            if (e['flow'], e[end]) not in steps:
                errs.append('%s edge %s->%s: unknown %s' % (e['flow'], e['src'], e['dst'], end))
    for i in data['io']:
        if (i['flow'], i['step']) not in steps:
            errs.append('%s %s io: unknown step' % (i['flow'], i['step']))
        if i['dir'] not in ('read', 'write'):
            errs.append('%s %s io: dir %r' % (i['flow'], i['step'], i['dir']))
    return errs


def workflows_text():
    """The text of each CI workflow, one string per file."""
    d = os.path.join(REPO, '.github', 'workflows')
    if not os.path.isdir(d):
        return []
    return [text(os.path.join(d, n)) for n in sorted(os.listdir(d))]


def in_ci(path, ci_texts):
    """A script runs in CI when a workflow names its path, or names its folder and its file name
    (a workflow that runs from the folder, such as kernel.yml's 'python mutations.py')."""
    folder, name = os.path.split(path)
    return any(path in t or (folder and folder in t and re.search(r'\b%s\b' % re.escape(name), t))
               for t in ci_texts)


def resolve(pointer, playbook_ids, ci_text):
    """One enforced_by pointer -> (ok, note). note says how far it really reaches."""
    kind, _, rest = pointer.partition(':')
    if kind == 'rule':
        return (rest in playbook_ids, 'playbook rule' if rest in playbook_ids else 'no such rule')
    if kind in ('file', 'rows'):
        path, _, row = rest.partition('#')
        full = os.path.join(REPO, path)
        if not os.path.exists(full):
            return False, 'missing file'
        if row and not re.search(r'(^|\n)%s,' % re.escape(row), text(full)):
            return False, 'row %s not in file' % row
        return True, 'exists'
    if kind == 'run':
        m = re.search(r'([\w./-]+\.py)', rest)
        if not m or not os.path.exists(os.path.join(REPO, m.group(1))):
            return False, 'command file missing'
        return True, ('runs in CI' if in_ci(m.group(1), ci_text) else 'by hand only')
    if kind == 'ask':
        return True, 'an agent is asked'
    return False, 'unknown pointer kind %r' % kind


def pointers(data):
    playbook = {r['id'] for r in read_csv(os.path.join(REPO, 'modules/handover/rows/playbook.csv'))}
    ci = workflows_text()
    out = []
    for s in data['steps']:
        for p in filter(None, s['enforced_by'].split('|')):
            ok, note = resolve(p, playbook, ci)
            out.append({'flow': s['flow'], 'step': s['step'], 'pointer': p, 'ok': ok, 'note': note})
    return out


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


# ---- drawings ----------------------------------------------------------------------------------

NODE = re.compile(r'([A-Za-z0-9_]+)\s*(\[|\{)(.*?)(\]|\})')
EDGE = re.compile(r'([A-Za-z0-9_]+)(?:\s*[\[{].*?[\]}])?\s*-->\s*(?:\|([^|]*)\|\s*)?([A-Za-z0-9_]+)')


def norm(label):
    label = re.sub(r'\s*<br\s*/?>\s*', ' // ', label)
    return re.sub(r'\s+', ' ', label.replace('"', '').replace("'", "'")).strip()


def mermaid_blocks(text):
    return re.findall(r'```mermaid\n(.*?)```', text, re.S)


def parse_mermaid(block):
    nodes, edges = {}, set()
    for line in block.splitlines():
        for m in NODE.finditer(line):
            nodes[m.group(1)] = ('decide' if m.group(2) == '{' else 'box', norm(m.group(3)))
        m = EDGE.search(line)
        if m:
            edges.add((m.group(1), m.group(3), norm(m.group(2) or '')))
    return nodes, edges


def drift(data):
    """Compare each flow drawn as mermaid in its source document with its rows."""
    out = []
    for f in data['flows']:
        if f['source_kind'] != 'mermaid':
            continue
        path, _, frag = f['source'].partition('#')
        n = int(frag.replace('mermaid', '') or 1)
        blocks = mermaid_blocks(text(os.path.join(REPO, path)))
        if len(blocks) < n:
            out.append('%s: %s has no mermaid block %d' % (f['flow'], path, n))
            continue
        nodes, edges = parse_mermaid(blocks[n - 1])
        steps = {s['step']: s for s in data['steps'] if s['flow'] == f['flow']}
        for k, (shape, label) in nodes.items():
            if k not in steps:
                out.append('%s: drawn box %s is not in the rows' % (f['flow'], k))
            elif norm(steps[k]['label']) != label:
                out.append('%s %s: drawn %r, rows %r' % (f['flow'], k, label, norm(steps[k]['label'])))
            elif (shape == 'decide') != (steps[k]['kind'] == 'decide'):
                out.append('%s %s: drawn as %s, rows say %s' % (f['flow'], k, shape, steps[k]['kind']))
        for k in steps:
            if k not in nodes:
                out.append('%s: row step %s is not drawn' % (f['flow'], k))
        rows_edges = {(e['src'], e['dst'], norm(e['cond'])) for e in data['edges'] if e['flow'] == f['flow']}
        for e in sorted(edges - rows_edges):
            out.append('%s: drawn arrow %s->%s %r is not in the rows' % ((f['flow'],) + e))
        for e in sorted(rows_edges - edges):
            out.append('%s: row arrow %s->%s %r is not drawn' % ((f['flow'],) + e))
    return out


COLOURS = {  # fill, stroke, text: readable on light and dark backgrounds
    'checked': ('#d7f0dd', '#2e7d4f', '#123'),
    'recorded': ('#dbe8fb', '#2f5fa8', '#123'),
    'ask': ('#ece0fb', '#6a3fb0', '#123'),
    'reminder': ('#fdf0cf', '#a06c00', '#123'),
    'none': ('#fbdcdc', '#b3261e', '#123'),
}


def render(data, flow):
    steps = [s for s in data['steps'] if s['flow'] == flow]
    lines = ['flowchart TD']
    for s in steps:
        label = s['label'].replace('"', "'").replace(' // ', '<br/>')
        tag = {'fixed': '', 'any_way': ' (any way)', 'judgment': ' (judgment: %s)' % s['doer']}[s['freedom']]
        text = '"%s<br/><i>%s%s</i>"' % (label, s['level'], tag)
        lines.append('    %s%s' % (s['step'], ('{%s}' if s['kind'] == 'decide' else '[%s]') % text))
    for e in data['edges']:
        if e['flow'] == flow:
            lines.append('    %s -->%s %s' % (e['src'], '|%s|' % e['cond'] if e['cond'] else '', e['dst']))
    for lvl, (fill, stroke, colour) in COLOURS.items():
        lines.append('    classDef %s fill:%s,stroke:%s,color:%s' % (lvl, fill, stroke, colour))
    for lvl in LEVELS:
        ids = [s['step'] for s in steps if s['level'] == lvl]
        if ids:
            lines.append('    class %s %s' % (','.join(ids), lvl))
    return '\n'.join(lines)


# ---- views -------------------------------------------------------------------------------------

def rule_coverage():
    playbook = read_csv(os.path.join(REPO, 'modules/handover/rows/playbook.csv'))
    consult = {r['rule']: r for r in read_csv(os.path.join(REPO, 'modules/process-log/rows/consult.csv'))}
    counts = {'run': 0, 'ask': 0, 'none': 0}
    for r in playbook:
        chk = consult.get(r['id'], {}).get('check', '')
        counts['run' if chk.startswith('run:') else 'ask' if chk.startswith('ask:') else 'none'] += 1
    return len(playbook), counts


def to_csv(rows, cols):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def takes_table(slips, takes):
    """Each family's own classing of outside-audit findings (P39), and where it overlaps ours, how often it agrees."""
    ours = {(r['source'], r['finding']): r['class'] for r in slips}
    groups = {}
    for t in takes:
        groups.setdefault((t['family'], t['source']), []).append(t)
    out = ['| family | audit | findings | knew_missed | didnt_know | not a slip | duplicate | held | agrees with Claude |',
           '|---|---|---|---|---|---|---|---|---|']
    for (fam, src), rows in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
        n = {c: sum(1 for r in rows if r['class'] == c) for c in ('knew_missed', 'didnt_know', 'not_a_slip', 'duplicate', 'held')}
        both = [r for r in rows if (src, r['finding']) in ours]
        agree = '%d of %d' % (sum(1 for r in both if ours[(src, r['finding'])] == r['class']), len(both)) if both else ''
        out.append('| %s | %s | %d | %d | %d | %d | %d | %d | %s |' % (fam, src, len(rows), n['knew_missed'], n['didnt_know'],
                                                                    n['not_a_slip'], n['duplicate'], n['held'], agree))
    return out


def review_outcomes(rows):
    """One current record per item, scope and reader. Keep the original verdict."""
    policy = {r['state']: r for r in read('review-states')}
    seen, results = set(), []
    for row in rows:
        key = tuple(row[k].strip() for k in ('item', 'scope', 'reader'))
        state = row['state']
        if not all(key) or key in seen or not row['next_owner'].strip():
            raise ValueError('missing review identity, duplicate or missing next owner: %r' % (key,))
        seen.add(key)
        if state not in policy or policy[state]['head_rule'] == 'derived':
            raise ValueError('invalid review state: ' + state)
        head, reviewed = row['head'], row['reviewed_head']
        if not re.fullmatch('[0-9a-f]{7,40}', head):
            raise ValueError('invalid scope head: ' + head)
        if reviewed:
            if not re.fullmatch('[0-9a-f]{7,40}', reviewed):
                raise ValueError('invalid reviewed head: ' + reviewed)
            if reviewed != head:
                state = 'stale'
        elif policy[state]['head_rule'] == 'required':
            raise ValueError('missing reviewed head for %r' % (key,))
        results.append(dict(row, effective=state, assessed=policy[state]['assessed'] == 'yes'))
    return results


def build_views(data, engine=None):
    found, _ = run_lints(data, engine)
    lints_csv = to_csv(found, ['flow', 'step', 'lint', 'name', 'kind', 'detail'])
    findings = read('findings')
    ptrs = pointers(data)
    total, cov = rule_coverage()
    md = ['# Process flowcharts as rows: what holds each box',
          '',
          'Generated by `flows.py build` from [`rows/`](../rows); change the rows, not this file.',
          '',
          'Each box is coloured by what holds it: **checked** (code or a row check fails when it is skipped), '
          '**recorded** (a record is kept but nothing checks it), **ask** (another agent is asked), '
          '**reminder** (a gate prints it) or **none**. Free steps say so: *any way* (the outcome is fixed, '
          'the method is free) or *judgment* (with whose).',
          '']
    lv = {l: sum(1 for s in data['steps'] if s['level'] == l) for l in LEVELS}
    md.append('**%d boxes in %d flows:** %s.' % (len(data['steps']), len(data['flows']),
              ', '.join('%d %s' % (lv[l], l) for l in LEVELS)))
    md.append('**%d lint hits** from %d SQL lint rows. **%d break findings** in [`rows/findings.csv`](../rows/findings.csv).'
              % (len(found), len(read('lints')), len(findings)))
    md.append('**Playbook:** %d rules; %d carry a tool check, %d an agent check, %d neither.' % (total, cov['run'], cov['ask'], cov['none']))
    md.extend(['', '## Reviews by scope and reader', '',
               'Only current reproduced and contrary results count toward reproduction coverage.', '',
               '| Item | Scope | Reader | Target | Reviewed | State | Assessed | Next owner |',
               '|---|---|---|---|---|---|---|---|'])
    for r in review_outcomes(read('reviews')):
        md.append('| {item} | {scope} | {reader} | {head} | {reviewed_head} | {effective} | {assessed} | {next_owner} |'.format(**r))
    md.append('')
    slips_path = os.path.join(ROWS, 'audit-slips.csv')
    if os.path.exists(slips_path):
        slips = read('audit-slips')
        by = {}
        for r in slips:
            by[r['class']] = by.get(r['class'], 0) + 1
        real = by.get('didnt_know', 0) + by.get('knew_missed', 0)
        md.append('**Outside audits** ([`rows/audit-slips.csv`](../rows/audit-slips.csv)): %d findings; of %d real slips, '
                  '%d broke a rule we already had and %d had no rule, requirement or check at all '
                  '(%d were documented, misread or roadmap; %d duplicates).'
                  % (len(slips), real, by.get('knew_missed', 0), by.get('didnt_know', 0),
                     by.get('not_a_slip', 0), by.get('duplicate', 0)))
        if os.path.exists(os.path.join(ROWS, 'takes.csv')):
            md += ['', '**Outside audits by family** ([`rows/takes.csv`](../rows/takes.csv)): each family\'s own blind classing (P39), and where it overlaps ours, how often it agrees.', ''] + takes_table(slips, read('takes'))
    md.append('')
    md.append('## Findings')
    md.append('')
    md.append('| id | flow | kind | finding | label |')
    md.append('|---|---|---|---|---|')
    for f in findings:
        md.append('| %s | %s %s | %s | %s | %s |' % (f['id'], f['flow'], f['step'], f['kind'], f['finding'], f['label']))
    for fl in data['flows']:
        md += ['', '## %s %s' % (fl['flow'], fl['title']), '',
               'Source: `%s` (%s). %s' % (fl['source'], fl['source_kind'], fl['why']), '',
               '```mermaid', render(data, fl['flow']), '```', '']
        hits = [h for h in found if h['flow'] == fl['flow']]
        if hits:
            md.append('| box | lint | what |')
            md.append('|---|---|---|')
            for h in hits:
                md.append('| %s | %s %s | %s |' % (h['step'], h['lint'], h['name'], h['detail']))
        reach = [p for p in ptrs if p['flow'] == fl['flow'] and p['note'] == 'by hand only']
        for p in reach:
            md.append('')
            md.append('- %s: `%s` runs by hand only (no CI workflow names it).' % (p['step'], p['pointer']))
    kept = read('kept-findings')
    md.extend(['', '## Audit findings kept without a fix', ''])
    for row in kept:
        md.append('- {finding} — {reason} ({evidence})'.format(**row))
    if not kept:
        md.append('No findings recorded in rows/kept-findings.csv.')
    return lints_csv, '\n'.join(md).rstrip() + '\n'


def write_views(data):
    os.makedirs(VIEWS, exist_ok=True)
    lints_csv, md = build_views(data)
    write(os.path.join(VIEWS, 'lints.csv'), lints_csv)
    write(os.path.join(VIEWS, 'report.md'), md)


def missing_stops(deadends, stops):
    from collections import Counter
    def keys(rows, fields):
        return Counter(tuple(r[f] for f in fields) for r in rows)
    needed = keys((r for r in deadends if r['cause'] == 'safety-stop'),
                  ('at', 'family', 'model', 'run', 'branch'))
    recorded = keys(stops, ('date', 'family', 'model', 'setting', 'task_kind'))
    return ['missing safety-stops.csv entry for ' + ' / '.join(key)
            for key in (needed - recorded).elements()]


def check(data):
    problems = validate(data)
    problems += missing_stops(read('deadends', os.path.join(REPO, 'modules/deadends/rows')),
                              read('safety-stops', os.path.join(HERE, '..', 'rows')))
    problems += ['%s %s: pointer %s: %s' % (p['flow'], p['step'], p['pointer'], p['note'])
                 for p in pointers(data) if not p['ok']]
    problems += drift(data)
    lints_csv, md = build_views(data)
    for name, want in (('lints.csv', lints_csv), ('report.md', md)):
        path = os.path.join(VIEWS, name)
        if not os.path.exists(path) or text(path) != want:
            problems.append('views/%s is stale: run python flows.py build' % name)
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('build')
    sub.add_parser('check')
    m = sub.add_parser('mermaid')
    m.add_argument('flow')
    li = sub.add_parser('lints')
    li.add_argument('--engine', choices=['duckdb', 'sqlite'])
    a = ap.parse_args(argv)
    data = load()
    if a.cmd == 'build':
        write_views(data)
        print('built views/lints.csv and views/report.md')
    elif a.cmd == 'check':
        problems = check(data)
        for p in problems:
            print('FAIL', p)
        print('%d problems' % len(problems))
        return 1 if problems else 0
    elif a.cmd == 'mermaid':
        print(render(data, a.flow))
    elif a.cmd == 'lints':
        found, kind = run_lints(data, a.engine)
        for h in found:
            print('%s %-6s %s %-22s %s' % (h['flow'], h['step'], h['lint'], h['name'], h['detail']))
        print('%d hits (%s)' % (len(found), kind))
    return 0


if __name__ == '__main__':
    sys.exit(main())
