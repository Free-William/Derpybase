# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""History: where ideas came from, and how fast and how deeply the team acted on them, as rows.

Everything is rows (rows/*.csv). log.csv is the append-only history of the idea register: one row per fact
(at, by, item, attr, value), so a correction adds rows and never overwrites the earlier attribution. The rest is
derived from rows that already exist (threads, pull requests, the process log, decision forks, terrain), so nobody
writes a retrospective by hand again. Code only does what rows can't: read the spreadsheet, screen, check, draw.

  python3 modules/history/history.py import XLSX [--private OUT.csv]   register -> proposed rows (screened)
  python3 modules/history/history.py asks CSV                          thread asks (thread,asked_at,title) -> rows/asks.csv
  python3 modules/history/history.py fetch                             every pull request -> rows/prs.csv (needs gh)
  python3 modules/history/history.py check ITEM --by WHO --family F --verdict ok|differs --note "..."
  python3 modules/history/history.py approve ITEM --by WHO --receipt KIND:REF
  python3 modules/history/history.py correct ITEM --by WHO --source "..." --date D --claim "..." --changes origin|trigger|outcome
  python3 modules/history/history.py build                             checks, then views/*.csv, HISTORY.md, history.html
  python3 modules/history/history.py gather --date YYYY-MM-DD [opts]   gather one day's rows (bus, PRs, commits, process, behind)
  python3 modules/history/history.py append-only BASE_LOG              H1 against the base branch's log
Stdlib only, except import, which needs openpyxl.
"""
import argparse, csv, datetime, decimal, glob, io, json, os, re, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS, VIEWS = os.path.join(HERE, 'rows'), os.path.join(HERE, 'views')
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402  the one way to fill a page
LOG_HEAD = ['at', 'by', 'item', 'attr', 'value']
GATHER_HEAD = ['date', 'kind', 'at', 'ref', 'state', 'observed_at', 'source_ordinal', 'source_direction', 'time_tie', 'summary', 'detail']
GATHER_CFG = os.path.join(REPO, 'modules', 'determinism', 'rows', 'w11_gather.csv')
PROCESS_CHANGES = os.path.join(REPO, 'modules', 'process-log', 'rows', 'changes.csv')
SEEN_RE = re.compile(r'^\W*process-seen\W*(\d+)', re.I | re.M)
OBSERVED_RE = re.compile(
    r'^\W*(?:observed[-_ ]at|as[-_ ]of|updated[-_ ]at|date)\W*:\s*'
    r'(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:[.,]\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?)',
    re.I | re.M,
)
ISO_TS_RE = re.compile(
    r'^(\d{4}-\d{2}-\d{2})'
    r'(?:[T ](\d{2}:\d{2}(?::\d{2})?)(?:(?<=:\d\d)[.,](\d+))?(Z|[+-]\d{2}:?\d{2})?)?$',
    re.I,
)
BUS_LINE_RE = re.compile(r'^-\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+([^:]+):\s*(.*)$')
BUS_DIR_NEWEST_RE = re.compile(r'\bnewest[- ]first\b', re.I)
BUS_DIR_OLDEST_RE = re.compile(r'\boldest[- ]first\b', re.I)
WITHHELD = '(title awaits a neutral rewrite)'
THREAD_RE = re.compile(r'thread=cmsg_016xNmGAQMb4prbZVRNVYvsL(\w+)')
# Pull request numbering restarted on 28 December 2026. Series 1 is every pull request opened before then (its
# rows are frozen: that repository takes no new work); series 2 is this repository. A series-1 number is written
# old-N wherever the two could be confused. Forks and notes dated before SERIES_2_FROM mean series 1.
SERIES_2_FROM = '2026-12-28T01:00:00Z'
CURRENT_REPO = 'Free-William/Derpybase'
STALE_DAYS = 8  # rows older than this against the newest forks/process-log row fail check H10


class Refused(Exception):
    pass


def rd(name, rows=ROWS):
    p = os.path.join(rows, name + '.csv')
    out = []
    if os.path.exists(p):
        with open(p, newline='', encoding='utf-8') as f:
            out = list(csv.DictReader(f))
    if name == 'screen':
        out += private_screen()
    return out


def private_screen():
    """Extra screen rows kept outside the repo (same columns as rows/screen.csv), from the file that
    DERPY_PRIVATE_SCREEN names. Terms that must never be published live there, not here."""
    p = os.environ.get('DERPY_PRIVATE_SCREEN', '')
    if not p or not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def wr(path, head, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, head, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def append(new, rows=ROWS):
    p = os.path.join(rows, 'log.csv')
    fresh = not os.path.exists(p)
    with open(p, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, LOG_HEAD, lineterminator='\n')
        if fresh:
            w.writeheader()
        w.writerows(new)


# ---- the public-safety screen (rows/screen.csv) ----

def screen(texts, rules=None):
    """The ids of the screen rows any text matches. Matching anywhere holds the whole item."""
    rules = rules if rules is not None else rd('screen')
    hit = []
    for r in rules:
        rx = re.compile(r['pattern'], re.I)
        if any(rx.search(t or '') for t in texts):
            hit.append(r['id'])
    return hit


def named(texts, rules=None):
    """The ids of the names rows any text matches: public rows describe an idea as what it is, not who it came from."""
    return screen(texts, rules if rules is not None else rd('names'))


def neutral(row, rules, keep=()):
    """A copy of row with every text field that names a contributor blanked (keys in keep are left alone)."""
    return {k: ('' if k not in keep and named([v], rules) else v) for k, v in row.items()}


# ---- fold the log into items ----

def fold(log):
    """item -> {attr: value (latest), '_hist': {attr: [(at, by, value), ...]}, 'checks': [...]}"""
    items = {}
    for r in log:
        d = items.setdefault(r['item'], {'_hist': {}, 'checks': [], 'corrections': []})
        a, v = r['attr'], r['value']
        d['_hist'].setdefault(a, []).append((r['at'], r['by'], v))
        if a == 'check':
            d['checks'].append(json.loads(v))
        elif a == 'correction':
            d['corrections'].append(json.loads(v))
        else:
            d[a] = v
    return items


def family_of(by, sources):
    for s in sources:
        if s['proposer'] == by:
            return s['family']
    return by.split('/')[0]


# ---- import the register ----

def cell_text(c):
    v = c.value
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d')
    return '' if v is None else str(v).strip()


def read_register(xlsx):
    import openpyxl  # only import needs it
    wb = openpyxl.load_workbook(xlsx)
    out = {'records': [], 'families': [], 'links': [], 'guide': [], 'refs': []}
    tl = list(wb['Timeline'].iter_rows(min_row=3))
    head = [cell_text(c) for c in tl[0]]
    for row in tl[1:]:
        rec = {}
        for h, c in zip(head, row):
            rec[h] = cell_text(c)
            if c.hyperlink is not None and h in ('Open record', 'Second link'):
                rec[h] = c.hyperlink.target or ''
        if rec.get('ID'):
            out['records'].append(rec)
    for r in list(wb['Top 15'].iter_rows(min_row=4, values_only=True)):
        if r and r[0] not in (None, ''):
            out['families'].append(dict(zip(['rank', 'family', 'value', 'distinct', 'appeal', 'evidence', 'why',
                                             'next_demo', 'records'], [('' if x is None else str(x)) for x in r])))
    for r in list(wb['Connections'].iter_rows(min_row=4, values_only=True)):
        if r and r[0]:
            out['links'].append(dict(zip(['from', 'to', 'relationship', 'from_title', 'to_title', 'what'],
                                         [('' if x is None else str(x)) for x in r[:6]])))
    for r in list(wb['Start'].iter_rows(min_row=4, values_only=True)):
        if r and r[0]:
            out['guide'].append({'key': str(r[0]), 'text': '' if r[1] is None else str(r[1])})
    for r in list(wb['Team reading'].iter_rows(min_row=4, values_only=True)):
        if r and r[1]:
            out['refs'].append(dict(zip(['date', 'item', 'idea', 'reference', 'borrow'],
                                        [cell_text(type('c', (), {'value': x})()) for x in r[:5]])))
    return out


def import_register(xlsx, private=None, rows=ROWS, at=None):
    reg = read_register(xlsx)
    fields, rules, names = rd('fields', rows), rd('screen', rows), rd('names', rows)
    at = at or now()
    seen = set(fold(rd('log', rows)))
    new, private_rows, held = [], [], []
    for rec in reg['records']:
        item = 'reg:' + rec['ID']
        texts = [rec.get(f['column'], '') for f in fields]
        hits = screen(texts, rules)
        facts = [(f['attr'], rec.get(f['column'], ''), f['public'] == 'yes') for f in fields if rec.get(f['column'])]
        for a, v, _ in facts:
            private_rows.append({'at': at, 'by': 'chatgpt/astra', 'item': item, 'attr': a, 'value': v})
        if item in seen:
            continue
        if hits:
            held.append(item)
            new.append({'at': at, 'by': 'claude/history', 'item': item, 'attr': 'state', 'value': 'held'})
            new.append({'at': at, 'by': 'claude/history', 'item': item, 'attr': 'held_by', 'value': ' '.join(hits)})
            continue
        for a, v, public in facts:
            if public and named([v], names):  # says who: kept in the private copy, flagged for a neutral rewrite
                new.append({'at': at, 'by': 'claude/history', 'item': item, 'attr': 'withheld', 'value': a})
            elif public:
                new.append({'at': at, 'by': 'chatgpt/astra', 'item': item, 'attr': a, 'value': v})
        new.append({'at': at, 'by': 'claude/history', 'item': item, 'attr': 'source', 'value': 'register'})
        new.append({'at': at, 'by': 'claude/history', 'item': item, 'attr': 'state', 'value': 'proposed'})
    append(new, rows)
    ok = lambda d: not screen(list(d.values()), rules)
    wr(os.path.join(rows, 'families.csv'), ['rank', 'family', 'value', 'distinct', 'appeal', 'evidence', 'why',
                                           'next_demo', 'records'],
       [neutral(f, names) for f in drop_held(reg['families'], held) if ok(f)])
    wr(os.path.join(rows, 'links.csv'), ['from', 'to', 'relationship', 'what'],
       [neutral(l, names) for l in drop_held(reg['links'], held) if ok(l)])
    wr(os.path.join(rows, 'guide.csv'), ['key', 'text'],
       [g for g in reg['guide'] if ok(g) and not named([g['key'], g['text']], names)
        and g['key'] not in ('Whose idea?', 'Prompt status')])  # attribution caveats go with the attribution
    wr(os.path.join(rows, 'refs.csv'), ['date', 'item', 'idea', 'reference', 'borrow'],
       [neutral(r, names, keep=('reference',)) for r in drop_held(reg['refs'], held) if ok(r)])
    if private:
        wr(private, LOG_HEAD, private_rows)
    print(f'{len(reg["records"])} register records: {len(held)} held by the screen, '
          f'{len(new)} rows appended. Private copy: {private or "not written"}')
    return held


def drop_held(table, held):
    """Rows of a register table with every held record taken out: a link that touches one goes, and a family
    keeps its other records. A held record carries no text anywhere public, not even its id."""
    held = {h.split(':', 1)[-1] for h in held}
    out = []
    for r in table:
        if r.get('from') in held or r.get('to') in held or r.get('item') in held:
            continue
        if 'records' in r:
            r = dict(r, records=', '.join(x for x in re.split(r',\s*', r['records'] or '') if x and x not in held))
        out.append(r)
    return out


def clean_branch(branch, rules=None, names=None):
    """A branch name with the segments that say who made it taken off (claude/, box/codex-beast/...);
    '(held)' if what is left still matches the screen or names someone."""
    names = names if names is not None else rd('names')
    parts = [p for p in (branch or '').split('/') if p and p != 'box' and not named([p], names)]
    out = '/'.join(parts)
    return '(held)' if not out or screen([out], rules) or named([out], names) else out


def import_asks(path, rows=ROWS):
    rules, names = rd('screen', rows), rd('names', rows)
    with open(path, newline='', encoding='utf-8') as f:
        got = list(csv.DictReader(f))
    keep = [dict(r, title=WITHHELD if named([r['title']], names) else r['title'])
            for r in got if not screen([r['title']], rules)]
    old = {r['thread']: r for r in rd('asks', rows)}
    for r in got:
        if screen([r['title']], rules):
            old.pop(r['thread'], None)  # a thread whose new title hits the screen leaves the public rows
    for r in keep:
        old[r['thread']] = r
    wr(os.path.join(rows, 'asks.csv'), ['thread', 'asked_at', 'title'], sorted(old.values(), key=lambda r: r['asked_at']))
    print(f'{len(got)} threads, {len(got) - len(keep)} held by the screen, {len(old)} in rows/asks.csv')


# ---- pull requests (a snapshot of GitHub, as rows) ----

def cited(body):
    """Rigor evidence as the PR body cites it: the largest test/check count and deliberate-break count."""
    body = body or ''
    tests = [int(n.replace(',', '')) for n, _ in
             re.findall(r'(\d[\d,]*)\s+(?:\w+\s){0,2}?(tests?|checks)\b', body)]
    breaks = [(int(a), int(b)) for a, b in
              re.findall(r'(\d+)\s*/\s*(\d+)\s+(?:\w+\s){0,1}?(?:mutations|mutants|deliberate breaks|breaks|planted breaks)', body)]
    t = max(tests) if tests else 0
    b = max(breaks, key=lambda x: x[1]) if breaks else (0, 0)
    return t, b[0], b[1]


def ci_of(sha, repo='Free-William/Derpybase'):
    """Check runs on a PR's head: CI re-ran the tests there, so this is rigor that was run, not just cited."""
    out = subprocess.run(['gh', 'api', f'repos/{repo}/commits/{sha}/check-runs?per_page=100', '--jq',
                          '[.check_runs[]|.conclusion]'], capture_output=True, text=True, check=True).stdout
    c = json.loads(out)
    return sum(x == 'success' for x in c), sum(x in ('failure', 'timed_out') for x in c)


def reviews_of(n, repo='Free-William/Derpybase'):
    """Reviews on a PR, and how many commits landed after the first one: a review that changed the work."""
    g = lambda u: json.loads(subprocess.run(['gh', 'api', u], capture_output=True, text=True, check=True).stdout)
    rs = [r for r in g(f'repos/{repo}/pulls/{n}/reviews?per_page=100') if r.get('submitted_at')]
    if not rs:
        return 0, 0
    first = min(r['submitted_at'] for r in rs)
    return len(rs), sum(1 for c in g(f'repos/{repo}/pulls/{n}/commits?per_page=100') if c['commit']['committer']['date'] > first)


def pr_row(p, rules, names=None, ci=(0, 0), rev=(0, 0), series='2'):
    m = THREAD_RE.search(p.get('body') or '')
    t, bc, bp = cited(p.get('body'))
    title = p['title'] if not screen([p['title']], rules) else '(held)'
    if named([title], names):
        title = WITHHELD
    return {'series': series, 'pr': p['number'], 'title': title, 'opened': p['created_at'], 'merged': p.get('merged_at') or '',
            'closed': p.get('closed_at') or '', 'branch': clean_branch(p['head']['ref'], rules, names), 'thread': m.group(1) if m else '',
            'tests_cited': t, 'breaks_caught': bc, 'breaks_planted': bp, 'ci_passed': ci[0], 'ci_failed': ci[1],
            'reviews': rev[0], 'commits_after_review': rev[1]}


PR_HEAD = ['series', 'pr', 'title', 'opened', 'merged', 'closed', 'branch', 'thread', 'tests_cited',
           'breaks_caught', 'breaks_planted', 'ci_passed', 'ci_failed', 'reviews', 'commits_after_review']


def pr_ref(p):
    """How a pull request is named in views: pr:N for this repository, old-pr:N for the first series."""
    return ('pr:' if p.get('series', '2') == '2' else 'old-pr:') + str(p['pr'])


def pr_label(p):
    return str(p['pr']) if p.get('series', '2') == '2' else 'old-' + str(p['pr'])


def list_prs(repo):
    got, page = [], 1
    while True:
        out = subprocess.run(['gh', 'api', f'repos/{repo}/pulls?state=all&per_page=100&page={page}'],
                             capture_output=True, text=True, check=True).stdout
        batch = json.loads(out)
        got += batch
        if len(batch) < 100:
            return got
        page += 1


def fetch(rows=ROWS, repo=CURRENT_REPO, series='2', workers=8, lister=None, ci=None, reviews=None):
    """Refresh one series of rows/prs.csv from GitHub, keeping every other series as it is. Incremental: a pull
    request already in the rows, merged or closed, with the same state on GitHub, keeps its row (closed pull
    requests don't change), so a weekly refresh asks GitHub about open and new pull requests only."""
    from concurrent.futures import ThreadPoolExecutor
    lister, ci, reviews = lister or list_prs, ci or ci_of, reviews or (lambda n: reviews_of(n, repo))
    rules, names = rd('screen', rows), rd('names', rows)
    have = {(r.get('series') or '1', r['pr']): r for r in rd('prs', rows)}
    got = lister(repo)

    def row(p):
        old = have.get((series, str(p['number'])))
        if old and p.get('closed_at') and old['closed'] == p['closed_at'] and old['merged'] == (p.get('merged_at') or ''):
            return old
        return pr_row(p, rules, names, ci(p['head']['sha']), reviews(p['number']), series=series)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        fresh = list(ex.map(row, got))
    keep = [r for (s_, _), r in have.items() if s_ != series]
    out = sorted(keep + fresh, key=lambda r: (r.get('series') or '1', int(r['pr'])))
    wr(os.path.join(rows, 'prs.csv'), PR_HEAD, out)
    print(f'{len(got)} pull requests in series {series} ({sum(1 for r in fresh if (series, str(r["pr"])) not in have)} new) -> rows/prs.csv')


def as_of(rows=ROWS):
    """The newest ask and pull-request row: how current the history is."""
    t = [a['asked_at'] for a in rd('asks', rows)] + [p['opened'] for p in rd('prs', rows)] + \
        [p['merged'] for p in rd('prs', rows) if p['merged']]
    return max(t) if t else ''


def activity_since(day):
    """Rows the team writes anyway (process log, decision forks) dated after day: proof work went on."""
    n = 0
    for rel, col in (('process-log/rows/changes.csv', 'date'), ('forks/rows/log.csv', 'at')):
        path = os.path.join(REPO, 'modules', rel)
        if os.path.exists(path):
            with open(path, newline='', encoding='utf-8') as f:
                n += sum(1 for r in csv.DictReader(f) if (r.get(col) or '')[:10] > day)
    return n


# ---- checks, approvals, corrections ----

def known(item, rows=ROWS):
    items = fold(rd('log', rows))
    if item not in items:
        raise Refused(f'{item} is not in the log')
    if items[item].get('state') == 'held':
        raise Refused(f'{item} is held by the screen; work on it in the private copy')
    return items[item]


def add_check(item, by, family, verdict, note, rows=ROWS):
    d = known(item, rows)
    family = (family or '').strip().lower()
    if not family:
        raise Refused('a check names the reviewer\'s model family')
    if screen([note], rd('screen', rows)) or named([note], rd('names', rows)):
        raise Refused('the note matches the screen or names someone; keep it to what was checked')
    proposer = family_of(d['_hist'].get('title', [('', 'chatgpt/astra', '')])[0][1], rd('sources', rows))
    if family == proposer:
        raise Refused(f'{by} is in the proposer\'s family ({family}); a check needs another family')
    if verdict not in ('ok', 'differs'):
        raise Refused('verdict is ok or differs')
    at = now()
    v = json.dumps({'by': by, 'family': family, 'verdict': verdict, 'note': note}, ensure_ascii=False)
    state = d.get('state')
    fams = {c['family'].strip().lower() for c in d['checks'] if c['verdict'] == 'ok'} | ({family} if verdict == 'ok' else set())
    nxt = 'disputed' if verdict == 'differs' else ('approved' if len(fams) >= 2 else 'checked')
    if state == 'approved' and verdict == 'ok':
        nxt = 'approved'
    append([{'at': at, 'by': by, 'item': item, 'attr': 'check', 'value': v},
            {'at': at, 'by': by, 'item': item, 'attr': 'state', 'value': nxt}], rows)
    print(f'{item}: {state} -> {nxt}')


def approve(item, by, receipt, rows=ROWS):
    known(item, rows)
    if ':' not in receipt:
        raise Refused('a receipt is KIND:REF (for example chat:cmsg_... or github:review-123)')
    at = now()
    append([{'at': at, 'by': by, 'item': item, 'attr': 'approved_by', 'value': f'{by} {receipt}'},
            {'at': at, 'by': by, 'item': item, 'attr': 'state', 'value': 'approved'}], rows)


def correct(item, by, source, date, claim, changes, rows=ROWS, attr=None, to=None):
    """The register's correction protocol: keep the ID, add the earlier source, date and exact claim, say what it
    changes; the former attribution stays in the log as history. With attr and to, the corrected value is appended
    too (for example a person overruling an origin reading), so the view shows it and the log keeps both."""
    d = known(item, rows)
    if changes not in ('origin', 'trigger', 'outcome', 'none'):
        raise Refused('changes is origin, trigger, outcome or none')
    if screen([source, claim, to or ''], rd('screen', rows)):
        raise Refused('the correction matches the public-safety screen; record it in the private copy')
    if named([source, claim, to or ''], rd('names', rows)):
        raise Refused('the correction says who an idea came from; describe what it is, and keep names in the private copy')
    if (attr is None) != (to is None) or (attr and attr not in d['_hist']):
        raise Refused('--attr and --to go together, and attr must be one the item already has')
    at = now()
    v = json.dumps({'by': by, 'source': source, 'date': date, 'claim': claim, 'changes': changes,
                    'attr': attr or '', 'was': d.get(attr, '') if attr else '', 'to': to or ''}, ensure_ascii=False)
    new = [{'at': at, 'by': by, 'item': item, 'attr': 'correction', 'value': v}]
    if attr:
        new.append({'at': at, 'by': by, 'item': item, 'attr': attr, 'value': to})
    append(new, rows)


# ---- views ----

def hours(a, b):
    if not a or not b:
        return None
    f = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
    return round((f(b) - f(a)).total_seconds() / 3600, 2)


def latest_verdicts(log):
    """The forks log folded: each option's latest verdict (a later verdict replaces an earlier one)."""
    out = {}
    for r in log:
        if r['attr'] == 'verdict':
            out[r['item']] = r['value']
    return out


def forks_by_pr():
    """pr number -> (decisions, options) from the decision-forks log."""
    p = os.path.join(REPO, 'modules', 'forks', 'rows', 'log.csv')
    if not os.path.exists(p):
        return {}, {}
    with open(p, newline='', encoding='utf-8') as f:
        log = list(csv.DictReader(f))
    where, opts = {}, {}
    saved = {it for it, v in latest_verdicts(log).items() if v == 'saved'}
    names = rd('names')
    for r in log:
        it = r['item']
        if r['attr'] == 'where' and it.startswith('fork:') and r['value'].startswith(('pr:', 'branch:')):
            ref = r['value'] if r['value'].startswith('pr:') else 'branch:' + clean_branch(r['value'][7:], names=names)
            if ref.startswith('pr:') and r['at'] < SERIES_2_FROM:
                ref = 'old-' + ref  # a fork noted before numbering restarted names a series-1 pull request
            where.setdefault(ref, set()).add(it)
        if it.startswith('option:') or (it.count('/') == 1 and r['attr'] == 'depth'):
            opts.setdefault(it.split('/')[0].replace('option:', 'fork:'), set()).add(it)
    return {ref: ds for ref, ds in where.items()}, {d: {o for o in os_ if o in saved} | ({'n:%d' % len(os_)}) for d, os_ in opts.items()}


def action_rows(rows=ROWS):
    """One row per ask: when it came, first build, first and last merge, how much was explored, and the rigor
    cited beside the speed (H3)."""
    asks, prs = rd('asks', rows), rd('prs', rows)
    where, opts = forks_by_pr() or ({}, {})
    by = {}
    for p in prs:
        if p['thread']:
            by.setdefault(p['thread'], []).append(p)
    out = []
    for a in asks:
        ps = sorted(by.get(a['thread'], []), key=lambda p: p['opened'])
        merged = sorted(p['merged'] for p in ps if p['merged'])
        first_pr = ps[0]['opened'] if ps else ''
        # the largest count any of the ask's PRs cites: later PRs usually restate a suite's running total
        tests = max([int(p['tests_cited'] or 0) for p in ps] or [0])
        best = max(ps, key=lambda p: int(p['breaks_planted'] or 0), default=None)
        caught, planted = (int(best['breaks_caught'] or 0), int(best['breaks_planted'] or 0)) if best else (0, 0)
        ds = set()
        for p in ps:
            ds |= where.get(pr_ref(p), set()) | where.get('branch:' + p['branch'], set())
        decisions = len(ds)
        options = sum(int(next((o[2:] for o in opts.get(d, ()) if o.startswith('n:')), 0)) for d in ds)
        saved = sum(len([o for o in opts.get(d, ()) if not o.startswith('n:')]) for d in ds)
        passed = sum(int(p.get('ci_passed') or 0) for p in ps)
        failed = sum(int(p.get('ci_failed') or 0) for p in ps)
        unmerged = len([p for p in ps if not p['merged']])
        wait = [hours(p['opened'], p['merged']) for p in ps if p['merged']]
        parts = []
        if passed or failed:
            parts.append(f'CI re-ran {passed} checks on the final commit' + (f', {failed} red' if failed else ', all green'))
        if tests:
            parts.append(f'{tests} tests/checks cited')
        if planted:
            parts.append(f'{caught}/{planted} deliberate breaks caught')
        out.append({'thread': a['thread'], 'title': a['title'], 'asked_at': a['asked_at'], 'first_pr': first_pr,
                    'first_merge': merged[0] if merged else '', 'last_merge': merged[-1] if merged else '',
                    'hours_to_first_pr': hours(a['asked_at'], first_pr) if first_pr else '',
                    'hours_to_first_merge': hours(a['asked_at'], merged[0]) if merged else '',
                    'longest_pr_wait': max(wait) if wait else '',
                    'prs': len(ps), 'merged': len(merged), 'unmerged': unmerged,
                    'fork_decisions': decisions, 'fork_options': options, 'saved_options': saved,
                    'ci_passed': passed, 'ci_failed': failed,
                    'tests_cited': tests, 'breaks_caught': caught, 'breaks_planted': planted,
                    'rigor': '; '.join(parts) or 'none cited', 'pr_list': ' '.join(pr_label(p) for p in ps)})
    return out


ACTION_HEAD = ['thread', 'title', 'asked_at', 'first_pr', 'first_merge', 'last_merge', 'hours_to_first_pr',
               'hours_to_first_merge', 'longest_pr_wait', 'prs', 'merged', 'unmerged', 'fork_decisions',
               'fork_options', 'saved_options', 'ci_passed', 'ci_failed', 'tests_cited', 'breaks_caught',
               'breaks_planted', 'rigor', 'pr_list']


def origin_rows(rows=ROWS):
    """History that writes itself: an origin row for every ask, PR, merge, process change, fork decision and
    terrain tree, derived from rows that exist anyway."""
    out = []
    for a in rd('asks', rows):
        out.append({'at': a['asked_at'], 'kind': 'ask', 'ref': 'thread:' + a['thread'], 'title': a['title']})
    for p in rd('prs', rows):
        out.append({'at': p['opened'], 'kind': 'pr', 'ref': pr_ref(p), 'title': p['title']})
        if p['merged']:
            out.append({'at': p['merged'], 'kind': 'merge', 'ref': pr_ref(p), 'title': p['title']})
    pl = os.path.join(REPO, 'modules', 'process-log', 'rows', 'changes.csv')
    if os.path.exists(pl):
        with open(pl, newline='', encoding='utf-8') as f:
            for c in csv.DictReader(f):
                out.append({'at': c['date'], 'kind': 'rule', 'ref': f"process:{c['n']} {c['rule']}",
                            'title': c['change'][:160]})
    fl = os.path.join(REPO, 'modules', 'forks', 'rows', 'log.csv')
    if os.path.exists(fl):
        with open(fl, newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['attr'] == 'ask' and r['item'].startswith('fork:'):
                    out.append({'at': r['at'], 'kind': 'fork', 'ref': r['item'], 'title': r['value']})
    tn = os.path.join(REPO, 'modules', 'terrain', 'rows', 'nodes.csv')
    if os.path.exists(tn):
        with open(tn, newline='', encoding='utf-8') as f:
            trees = {}
            for n in csv.DictReader(f):
                trees[n['tree']] = trees.get(n['tree'], 0) + 1
        for t, n in trees.items():
            out.append({'at': '2026-12-12', 'kind': 'terrain', 'ref': 'terrain:' + t,
                        'title': f'{n} next asks named in the {t} tree'})
    rules, names = rd('screen', rows), rd('names', rows)
    return sorted((o for o in out if not screen([o['title'], o['ref']], rules) and not named([o['title'], o['ref']], names)),
                  key=lambda o: o['at'])


def idea_rows(items):
    out = []
    for item, d in sorted(items.items(), key=lambda kv: (kv[1].get('date', ''), kv[1].get('seq', '').zfill(4))):
        if d.get('state') == 'held' or not item.startswith('reg:'):
            continue
        c = d['corrections'][-1] if d['corrections'] else None
        out.append({'item': item, 'date': d.get('date', ''), 'title': d.get('title', '') or WITHHELD,
                    'trigger': d.get('trigger', ''), 'result': d.get('result', ''),
                    'stage': d.get('stage', ''), 'theme': d.get('theme', ''),
                    'source_type': d.get('source_type', ''), 'top15': d.get('top15', ''),
                    'withheld': ' '.join(v for _, _, v in d['_hist'].get('withheld', [])),
                    'state': d.get('state', ''), 'checks': len(d['checks']),
                    'receipts': ' '.join(sorted({'pr:' + n for n in re.findall(r'\bPRs? ?#?(\d{1,3})\b', ' '.join(
                        d.get(a, '') for a in ('trigger', 'result')))},
                        key=lambda r: int(r[3:]))),
                    'corrected': (f"{c['date']} {c['source']}: {c['claim']}" +
                                  (f" ({c['attr']} was {c['was']!r})" if c.get('attr') else '')) if c else ''})
    return out


IDEA_HEAD = ['item', 'date', 'title', 'trigger', 'result', 'stage', 'theme', 'source_type', 'top15', 'withheld',
             'state', 'checks', 'receipts', 'corrected']


def run_checks(rows=ROWS, base_log=None):
    """H1-H7 (rows/checks.csv). Returns a list of (id, problem)."""
    bad = []
    log = rd('log', rows)
    if base_log is not None:
        # rows/edits.csv: the one exception to append-only. A row there lets an item's rows go (attr *) or one
        # attr's value be reworded in place; both logs are compared with those rows set aside.
        red = rd('edits', rows)
        whole = {r['item'] for r in red if r['attr'] == '*'}
        one = {(r['item'], r['attr']) for r in red if r['attr'] != '*'}

        def kept(lg):
            return [r for r in lg if r['item'] not in whole and (r['item'], r['attr']) not in one]
        base_log, log_cmp = kept(base_log), kept(log)
    else:
        log_cmp = log
    if base_log is not None:
        for i, (a, b) in enumerate(zip(base_log, log_cmp)):
            if a != b:
                bad.append(('H1', f'log row {i + 2} changed or moved'))
                break
        if len(log_cmp) < len(base_log):
            bad.append(('H1', 'log.csv lost rows'))
    items, rules, sources, names = fold(log), rd('screen', rows), rd('sources', rows), rd('names', rows)
    fields = rd('fields', rows)
    PUBLIC_ATTRS = {f['attr'] for f in fields if f['public'] == 'yes'}
    PRIVATE_ATTRS = {f['attr'] for f in fields if f['public'] != 'yes'}
    for item, d in items.items():
        if d.get('state') == 'held':
            texty = [a for a in d['_hist'] if a not in ('state', 'held_by')]
            if texty:
                bad.append(('H2', f'{item} is held but has {", ".join(texty)} in the public log'))
            continue
        for a, hist in d['_hist'].items():
            for _, _, v in hist:
                if screen([v], rules):
                    bad.append(('H2', f'{item}.{a} matches the screen but is not held'))
        if item.startswith('reg:') and not d.get('source_type'):
            bad.append(('H4', f'{item} has no source type'))
        for a, hist in d['_hist'].items():
            if a in PUBLIC_ATTRS and named([hist[-1][2]], names):
                bad.append(('H8', f'{item}.{a} says who it came from'))
            if a in PRIVATE_ATTRS:
                bad.append(('H8', f'{item}.{a} is a private column in the public log'))
        if d.get('state') in ('checked', 'approved') and not d.get('approved_by'):
            proposer = family_of(d['_hist'].get('title', [('', 'chatgpt/astra', '')])[0][1], sources)
            fams = {c['family'] for c in d['checks'] if c['verdict'] == 'ok'}
            if not fams or proposer in fams:
                bad.append(('H5', f'{item} is {d["state"]} without a check from another family'))
    if not rd('guide', rows):
        bad.append(('H4', "the reader's caveats (rows/guide.csv) are missing"))
    for name in ('families', 'links', 'guide', 'asks', 'prs'):
        for r in rd(name, rows):
            if named([v for k, v in r.items() if k in ('title', 'what', 'why', 'next_demo', 'text', 'family')],
                     names):
                bad.append(('H8', f'{name}.csv names a contributor: {list(r.values())[:2]}'))
    for l in rd('links', rows):
        for end in ('from', 'to'):
            if 'reg:' + l[end] not in items:
                bad.append(('H6', f'link {l["from"]}->{l["to"]}: {l[end]} unknown'))
    for f in rd('families', rows):
        for rid in re.findall(r'(?:KI|EX)-\d+', f['records']):
            if 'reg:' + rid not in items:
                bad.append(('H6', f'family {f["rank"]} names {rid}, unknown'))
    for a in action_rows(rows):
        if (a['hours_to_first_pr'] != '' or a['hours_to_first_merge'] != '') and not a['rigor']:
            bad.append(('H3', f'{a["thread"]} shows speed with no rigor column'))
    bad += public_leaks(rows, items)
    for item, d in items.items():
        for c in d['corrections']:
            if not (c.get('source') and c.get('date') and c.get('changes')):
                bad.append(('H7', f'{item} has a correction without source, date or changes'))
    return bad


def strings(x):
    """Every string inside a value built of dicts and lists."""
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from strings(v)


def leaks_in(where, texts, rules, names, held):
    """(H9, problem) for each text that matches the screen, names someone, or mentions a held record."""
    bad = []
    for t in texts:
        hit = screen([t], rules) + named([t], names) + \
            [h for h in held if re.search(r'(?<![0-9])' + re.escape(h) + r'(?![0-9])', t, re.I)]
        if hit:
            bad.append(('H9', f'{where}: {" ".join(hit)} in "{t[:70]}"'))
    return bad


def public_leaks(rows=ROWS, items=None):
    """H9: every public row file, cell by cell, carries nothing screened, no names and no held record. Only the
    provenance columns rows/public.csv lists (which tool wrote a row; the family a check came from) are exempt,
    and the screen and names files themselves."""
    rules, names = rd('screen', rows), rd('names', rows)
    items = items if items is not None else fold(rd('log', rows))
    held = {k.split(':', 1)[1] for k, d in items.items() if d.get('state') == 'held'}
    exempt = {(r['file'], r['column']): set((r.get('skips') or '').split()) for r in rd('public', rows)}
    # an exempt column skips only the names rows public.csv says (a tool's own name); the screen, every other
    # names row and held ids still apply
    def names_for(key):
        skip = exempt.get(key, set())
        return [n for n in names if n['id'] not in skip]
    bad = []
    for fn in sorted(os.listdir(rows)):
        if not fn.endswith('.csv') or (fn, '*') in exempt:
            continue
        table = rd(fn[:-4], rows)
        if table:
            bad += leaks_in(f'rows/{fn} header', list(table[0].keys()), rules, names, held)
        for i, r in enumerate(table, 2):
            for k, v in r.items():
                if not v:
                    continue
                if fn == 'log.csv' and k == 'value' and r['attr'] in ('check', 'correction'):
                    def walk(x, key=''):
                        if isinstance(x, dict):
                            for kk, vv in x.items():
                                bad.extend(leaks_in(f'rows/{fn} line {i} value key', [str(kk)], rules, names, held))
                                walk(vv, kk)
                        elif isinstance(x, list):
                            for vv in x:
                                walk(vv, key)
                        elif isinstance(x, str):
                            nm = names_for(('log.csv', 'by')) if key in ('by', 'family') else names
                            bad.extend(leaks_in(f'rows/{fn} line {i} value.{key}', [x], rules, nm, held))
                    walk(json.loads(v))
                    continue
                hid = held if not (fn == 'log.csv' and k == 'item') else set()  # a held item's own stub rows name it
                bad += leaks_in(f'rows/{fn} line {i} {k}', [v], rules, names_for((fn, k)), hid)
    return bad


def recover_rows(rows=ROWS, acts=None):
    """Why speed is safe: each safety net with a live count from the rows it names (rows/recover.csv)."""
    prs = rd('prs', rows)
    acts = acts if acts is not None else action_rows(rows)
    out = []
    for r in rd('recover', rows):
        c, n = r['count'], ''
        if c == 'prs:merged':
            n = sum(1 for p in prs if p['merged'])
            reverts = sum(1 for p in prs if re.match(r'\s*revert\b', p['title'], re.I))
            r = dict(r, evidence=f"merged pull requests; {reverts} revert pull requests")
        elif c == 'prs:unmerged':
            n = sum(1 for p in prs if not p['merged'])
        elif c == 'opts:saved':
            n = next((x['more'] for x in friction_rows(rows) if x['what'] == 'fork options weighed'), '')
            n = int(re.search(r'(\d+) saved', n).group(1)) if n else 0
        elif c == 'ci:passed':
            n = sum(int(p.get('ci_passed') or 0) for p in prs)
        elif c.startswith('logs:'):
            n = 0
            for rel in c[5:].split():
                p = os.path.normpath(os.path.join(HERE, rel))
                if os.path.exists(p):
                    with open(p, newline='', encoding='utf-8') as f:
                        n += sum(1 for _ in csv.DictReader(f))
        out.append({'id': r['id'], 'net': r['net'], 'undoes': r['undoes'], 'n': n, 'evidence': r['evidence'],
                    'receipt': r['receipt']})
    return out


def friction_rows(rows=ROWS):
    """Disagreement behind the scenes, counted: fork verdicts, reviews that changed a PR, challenge rounds,
    disputed register records."""
    prs = rd('prs', rows)
    p = os.path.join(REPO, 'modules', 'forks', 'rows', 'log.csv')
    verdicts = {}
    if os.path.exists(p):
        with open(p, newline='', encoding='utf-8') as f:
            for v in latest_verdicts(list(csv.DictReader(f))).values():
                verdicts[v] = verdicts.get(v, 0) + 1
    reviewed = [x for x in prs if int(x.get('reviews') or 0)]
    return [
        {'n': sum(verdicts.values()), 'what': 'fork options weighed',
         'more': f"{verdicts.get('chosen', 0)} chosen, {verdicts.get('saved', 0)} saved, {verdicts.get('dropped', 0)} dropped, {verdicts.get('data', 0)} kept as data"},
        {'n': sum(int(x['reviews']) for x in reviewed), 'what': 'written reviews on pull requests',
         'more': f"on {len(reviewed)} pull requests; {sum(1 for x in reviewed if int(x['commits_after_review'] or 0))} of those changed after a review"},
        {'n': sum(1 for x in prs if re.match(r'Challenge C\d+', x['title'])), 'what': 'challenge pull requests',
         'more': 'finished work reopened to poke holes in it (started 12 December)'},
        {'n': sum(1 for x in prs if x['closed'] and not x['merged']), 'what': 'pull requests closed without merging',
         'more': 'superseded, folded into another, or set aside'}]


def summary(acts):
    sp = [a['hours_to_first_pr'] for a in acts if a['hours_to_first_pr'] != '']
    sm = [a['hours_to_first_merge'] for a in acts if a['hours_to_first_merge'] != '']
    with_rigor = [a for a in acts if a['rigor'] != 'none cited']
    return {'asks': len(acts), 'with_pr': len(sp), 'median_h_first_pr': round(statistics.median(sp), 1) if sp else None,
            'median_h_first_merge': round(statistics.median(sm), 1) if sm else None,
            'with_merge': len(sm), 'with_rigor': len(with_rigor),
            'median_tests': statistics.median([a['tests_cited'] for a in with_rigor if a['tests_cited']] or [0]),
            'with_breaks': sum(1 for a in acts if a['breaks_planted']),
            'decisions': sum(a['fork_decisions'] for a in acts),
            'prs': sum(a['prs'] for a in acts), 'merged': sum(a['merged'] for a in acts),
            'unmerged': sum(a['unmerged'] for a in acts), 'options': sum(a['fork_options'] for a in acts),
            'saved_options': sum(a['saved_options'] for a in acts),
            'with_ci': sum(1 for a in acts if a['ci_passed'] or a['ci_failed']),
            'ci_passed': sum(a['ci_passed'] for a in acts), 'ci_failed': sum(a['ci_failed'] for a in acts),
            'red_then_green': sum(1 for a in acts if a['ci_failed']),
            'median_h_longest_wait': round(statistics.median(w), 1) if (w := [a['longest_pr_wait'] for a in acts if a['longest_pr_wait'] != '']) else None,
            'slow_asks': sum(1 for a in acts if a['longest_pr_wait'] != '' and a['longest_pr_wait'] > 24)}


def build(rows=ROWS, views=VIEWS):
    bad = run_checks(rows)
    for cid, why in bad:
        print(f'{cid}: {why}', file=sys.stderr)
    if bad:
        raise Refused(f'{len(bad)} checks failed; nothing written')
    items = fold(rd('log', rows))
    ideas, acts, origins = idea_rows(items), action_rows(rows), origin_rows(rows)
    s = summary(acts)
    held = sum(1 for d in items.values() if d.get('state') == 'held')
    states = {}
    for i in ideas:
        states[i['state']] = states.get(i['state'], 0) + 1
    held_ids = {k[4:] for k, d in items.items() if d.get('state') == 'held'}
    links = [l for l in rd('links', rows) if l['from'] not in held_ids and l['to'] not in held_ids]
    data = {'ideas': ideas, 'actions': acts, 'links': links, 'families': rd('families', rows),
            'guide': rd('guide', rows), 'visits': rd('visits', rows), 'rules': rd('rules', rows),
            'origins': origins, 'recover': recover_rows(rows, acts), 'example': rd('example', rows), 'nope': rd('nope', rows), 'friction': friction_rows(rows), 'summary': s, 'as_of': as_of(rows), 'held': held, 'states': states, 'checks': rd('checks', rows)}
    items_held = {k.split(':', 1)[1] for k, d in items.items() if d.get('state') == 'held'}
    with open(os.path.join(HERE, 'page.html'), encoding='utf-8') as f:
        page = f.read()
    rules_, names_ = rd('screen', rows), rd('names', rows)
    leaks = leaks_in('page data', list(strings(data)), rules_, names_, items_held) + \
        leaks_in('page.html', page.split('\n'), rules_, names_, items_held)
    feel = os.path.join(REPO, 'semantic-layer', 'ux', 'feel')
    def read(n):
        with open(os.path.join(feel, n), encoding='utf-8') as fh:
            return fh.read()
    page = pagekit.fill(page, {'/*FEEL_CSS*/': read('feel.css'), '/*DATA*/null': pagekit.js(data, ensure_ascii=False, separators=(',', ':')),
                               '/*FEEL_JS*/': pagekit.script(read('feel.js'))}, 'history.html')
    md = ['# History (generated from modules/history/rows; change the rows, not this file)', '',
          f'{len(ideas)} register records shown ({", ".join(f"{v} {k}" for k, v in sorted(states.items()))}), '
          f'{held} held by the public-safety screen. {len(origins)} origin rows derived from asks, pull requests, '
          'the process log, decision forks and terrain.', '',
          f'Asks and pull requests as of {as_of(rows)[:10]}. Pull request numbering restarted on 28 December 2026: '
          'old-N names a pull request from before then, N one from after.', '',
          '## Our process is our hardening', '',
          'Very fast iterative prototyping, while hammering the foundation from practical angles that normal development '
          'processes miss. Everything is data, so nearly any change can be rolled back, and review effort goes to the '
          'running product and to checks that execute.', '',
          '### One miss, worked through', '']
    md += [f"{e['step']}. **{e['at'][:16].replace('T', ' ')} UTC, {e['phase']}.** {e['what']} (PR {', '.join(e['receipt'].split())})" for e in rd('example', rows)]
    md += ['', '### Friction behind the scenes', '']
    md += [f"- **{x['n']}** {x['what']}: {x['more']}" for x in friction_rows(rows)]
    md += ['', '### Nope, with receipts', '']
    md += [f"- **PR {', '.join(x['pr'].split())}, {x['at'][:10]}.** {x['claimed_by'][0].upper() + x['claimed_by'][1:]}: {x['claim']} "
           f"{x['answered_by'][0].upper() + x['answered_by'][1:]}: {x['nope']} Receipts: {x['receipts']} Outcome: {x['outcome']} Time to fix: {x.get('time_to_fix', '')}"
           for x in rd('nope', rows)]
    md += ['', '### Every change can be rolled back', '',
          '| Safety net | What it undoes | Count |', '|---|---|---|']
    md += [f"| {v['net']} | {v['undoes']} | {v['n']} {v['evidence']} |" for v in recover_rows(rows, acts)]
    md += ['',
          '## What slowed things down', '',
          f"{s['slow_asks']} of {s['with_merge']} merged asks had a pull request wait more than a day between opening and "
          f"merge (median longest wait {s['median_h_longest_wait']} h). {s['unmerged']} of {s['prs']} pull requests were "
          f"closed or are still open without merging. {s['saved_options']} of {s['options']} decision-fork options were "
          "saved rather than taken.", '',
          '## Idea to action (speed beside rigor)', '',
          f"{s['asks']} asks; {s['with_pr']} reached a pull request, median **{s['median_h_first_pr']} h** from ask to "
          f"first PR; {s['with_merge']} merged, median **{s['median_h_first_merge']} h** to first merge. Beside that: "
          f"GitHub CI re-ran {s['ci_passed']} checks on the final commits of {s['with_ci']} asks' pull requests "
          f"({s['ci_failed']} red), and {s['with_rigor']} of {s['asks']} asks cite rigor evidence in their PRs (median "
          f"{s['median_tests']} tests or checks where cited; {s['with_breaks']} name deliberate breaks caught). "
          f"{s['decisions']} decision forks are tied to these PRs.",
          '', '| Ask | Asked (UTC) | h to first PR | h to merge | Longest wait h | PRs (merged) | Forks | Rigor |',
          '|---|---|---|---|---|---|---|---|']
    for a in sorted(acts, key=lambda a: a['asked_at']):
        md.append(f"| {a['title']} | {a['asked_at'][:16].replace('T', ' ')} | {a['hours_to_first_pr']} | "
                  f"{a['hours_to_first_merge']} | {a['longest_pr_wait']} | {a['prs']} ({a['merged']}) | "
                  f"{a['fork_decisions']} | {a['rigor']} |")
    md += ['', '## How to read the register', '']
    md += [f"- **{g['key']}.** {g['text']}" for g in rd('guide', rows)]
    leaks += leaks_in('HISTORY.md', md, rules_, names_, items_held)
    for cid, why in leaks:
        print(f'{cid}: {why}', file=sys.stderr)
    if leaks:
        raise Refused(f'{len(leaks)} public-view leaks; nothing written')
    os.makedirs(views, exist_ok=True)  # every view is written only after all of them passed the leak scan
    wr(os.path.join(views, 'ideas.csv'), IDEA_HEAD, ideas)
    wr(os.path.join(views, 'action.csv'), ACTION_HEAD, acts)
    wr(os.path.join(views, 'origins.csv'), ['at', 'kind', 'ref', 'title'], origins)
    with open(os.path.join(views, 'history.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    with open(os.path.join(views, 'HISTORY.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    print(f'{len(ideas)} ideas, {len(acts)} asks, {len(origins)} origin rows -> views/')


# ---- daily Habitat history gather as rows (W11 / T11) ----

def gather_config(path=GATHER_CFG):
    """Read the W11 declarative source/limit rows from modules/determinism/rows/w11_gather.csv."""
    if not os.path.exists(path):
        return {
            'bus': {'source': 'bus', 'kind': 'bus', 'order': 1, 'enabled': True, 'limit': 0},
            'prs': {'source': 'prs', 'kind': 'pr_merged', 'order': 2, 'enabled': True, 'limit': 0},
            'commits': {'source': 'commits', 'kind': 'commit', 'order': 3, 'enabled': True, 'limit': 0},
            'process': {'source': 'process', 'kind': 'process_tip|process_change', 'order': 4, 'enabled': True, 'limit': 0},
            'behind': {'source': 'behind', 'kind': 'behind_summary|status', 'order': 5, 'enabled': True, 'limit': 0},
            'narrative': {'source': 'narrative', 'kind': 'narrative', 'order': 6, 'enabled': True, 'limit': 3},
        }
    out = {}
    with open(path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            out[r['source']] = {
                'source': r['source'],
                'kind': r['kind'],
                'order': int(r['order']),
                'enabled': r['enabled'].strip().lower() in ('yes', 'true', '1'),
                'limit': int(r['limit'] or 0),
                'owner': r.get('owner', ''),
                'says': r.get('says', ''),
            }
    return out


def _parse_iso_day(day):
    if not isinstance(day, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
        raise Refused(f'invalid date {day!r}; expected YYYY-MM-DD')
    try:
        return datetime.date.fromisoformat(day)
    except ValueError as e:
        raise Refused(f'invalid calendar date {day!r}: {e}')


def _parse_utc_instant(ts):
    """Parse an ISO-8601 date or timestamp into (canonical_utc_str, sort_key) at full fractional-second precision."""
    ts = (ts or '').strip()
    if not ts:
        return '', (1, '')
    m = ISO_TS_RE.match(ts)
    if not m:
        return ts, (1, ts)
    date_part, time_part, frac_part, tz_part = m.groups()
    if not time_part:
        try:
            d = datetime.date.fromisoformat(date_part)
        except ValueError:
            return ts, (1, ts)
        dt_utc = datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc)
        return date_part, (0, dt_utc, decimal.Decimal(0), 0)
    if tz_part:
        tz_norm = '+00:00' if tz_part.upper() == 'Z' else (
            f'{tz_part[:3]}:{tz_part[3:]}' if len(tz_part) == 5 else tz_part
        )
    else:
        tz_norm = '+00:00'
    try:
        dt_obj = datetime.datetime.fromisoformat(f'{date_part}T{time_part}{tz_norm}')
    except ValueError:
        return ts, (1, ts)
    dt_utc = dt_obj.astimezone(datetime.timezone.utc)
    if frac_part:
        canon = f"{dt_utc.strftime('%Y-%m-%dT%H:%M:%S')}.{frac_part}Z"
        frac_val = decimal.Decimal(f'0.{frac_part}')
    else:
        canon = dt_utc.strftime('%Y-%m-%dT%H:%M:%SZ')
        frac_val = decimal.Decimal(0)
    return canon, (0, dt_utc, frac_val, 1)


def _iso_to_utc(ts):
    canon, _ = _parse_utc_instant(ts)
    return canon


def _utc_sort_key(ts):
    _, key = _parse_utc_instant(ts)
    return key


def _require_path(label, path, want_dir=False):
    if not path:
        return
    ok = os.path.isdir(path) if want_dir else os.path.exists(path)
    if not ok:
        raise Refused(f'{label} not found: {path}')


def _source_order_key(r):
    ord_s = r.get('source_ordinal', '')
    if not ord_s:
        return (1, 0)
    n = int(ord_s)
    if r.get('source_direction') == 'newest_first':
        return (0, -n)
    return (0, n)


def _flag_time_ties(rows):
    counts = {}
    keys = [_utc_sort_key(r['at']) for r in rows]
    for k in keys:
        counts[k] = counts.get(k, 0) + 1
    for r, k in zip(rows, keys):
        r['time_tie'] = 'yes' if counts[k] > 1 else 'no'
    return rows


def _gather_bus(day, bus_path):
    rows = []
    if not bus_path:
        return rows
    _require_path('bus path', bus_path)
    if os.path.isdir(bus_path):
        sb_dir = os.path.join(REPO, 'modules', 'switchboard')
        if sb_dir not in sys.path:
            sys.path.insert(0, sb_dir)
        import switchboard as sb  # noqa: E402
        ents = sb.current(sb.fold_bus(sb.FolderBus(bus_path)))
        for e in ents.values():
            if e.get('kind') != 'message':
                continue
            at = _iso_to_utc((e.get('_since') or {}).get('body', ''))
            if at[:10] != day:
                continue
            body = ' '.join((e.get('body') or '').split())
            who = e.get('from') or e.get('writer') or e.get('id', '')
            rows.append({'date': day, 'kind': 'bus', 'at': at, 'ref': 'bus:' + who,
                         'source_ordinal': '', 'source_direction': 'folder_bus', 'time_tie': 'no',
                         'summary': body[:240], 'detail': body[240:] if len(body) > 240 else ''})
        _flag_time_ties(rows)
        return sorted(rows, key=lambda r: (_utc_sort_key(r['at']), _source_order_key(r), r['ref'], r['summary']))

    header_lines = []
    entries = []
    cur = None
    with open(bus_path, encoding='utf-8', errors='replace') as f:
        for raw in f:
            line = raw.rstrip('\r\n')
            m = BUS_LINE_RE.match(line)
            if m:
                if cur is not None:
                    entries.append(cur)
                cur = {'day': m.group(1), 'hhmm': m.group(2), 'who': m.group(3).strip(),
                       'first': m.group(4).strip(), 'rest': []}
            elif cur is not None:
                if line.startswith('#') or line.startswith('More:'):
                    entries.append(cur)
                    cur = None
                elif line.strip():
                    cur['rest'].append(line.strip())
            elif not entries:
                header_lines.append(line)
    if cur is not None:
        entries.append(cur)

    header_text = '\n'.join(header_lines)
    has_newest = bool(BUS_DIR_NEWEST_RE.search(header_text))
    has_oldest = bool(BUS_DIR_OLDEST_RE.search(header_text))
    if has_newest and not has_oldest:
        direction = 'newest_first'
    elif has_oldest and not has_newest:
        direction = 'oldest_first'
    else:
        direction = 'unknown'

    for ordinal, e in enumerate(entries, start=1):
        if e['day'] != day:
            continue
        at = f"{e['day']}T{e['hhmm']}:00Z"
        rows.append({
            'date': day,
            'kind': 'bus',
            'at': at,
            'ref': 'bus:' + e['who'],
            'source_ordinal': str(ordinal),
            'source_direction': direction,
            'time_tie': 'no',
            'summary': e['first'],
            'detail': ' '.join(e['rest']),
        })
    _flag_time_ties(rows)
    return sorted(rows, key=lambda r: (_utc_sort_key(r['at']), _source_order_key(r), r['ref'], r['summary']))


def _gather_prs(day, prs_path, public=False, rows_dir=ROWS):
    out = []
    if not prs_path:
        return out
    _require_path('prs path', prs_path)
    rules = rd('screen', rows_dir) if public else []
    names = rd('names', rows_dir) if public else []
    if prs_path.lower().endswith('.json'):
        with open(prs_path, encoding='utf-8') as f:
            items = json.load(f)
        for p in items:
            merged = _iso_to_utc(p.get('merged_at') or p.get('merged') or '')
            if merged[:10] != day:
                continue
            num = p.get('number') or p.get('pr')
            title = (p.get('title') or '').strip()
            branch = ((p.get('head') or {}).get('ref') if isinstance(p.get('head'), dict) else p.get('branch')) or ''
            if public:
                branch = clean_branch(branch, rules, names)
            out.append({'date': day, 'kind': 'pr_merged', 'at': merged, 'ref': f'pr:{num}',
                        'summary': title, 'detail': branch})
    else:
        with open(prs_path, newline='', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                merged = _iso_to_utc(r.get('merged') or r.get('merged_at') or '')
                if merged[:10] != day:
                    continue
                num = r.get('pr') or r.get('number')
                title = (r.get('title') or '').strip()
                branch = (r.get('branch') or '').strip()
                if public:
                    branch = clean_branch(branch, rules, names)
                out.append({'date': day, 'kind': 'pr_merged', 'at': merged, 'ref': f'pr:{num}',
                            'summary': title, 'detail': branch})
    return sorted(out, key=lambda r: (_utc_sort_key(r['at']), int(r['ref'].split(':')[1]) if r['ref'].split(':')[1].isdigit() else 0, r['ref']))


def _gather_commits(day, repo_path=None, commits_path=None):
    out = []
    if commits_path:
        _require_path('commits path', commits_path)
        if commits_path.lower().endswith('.json'):
            with open(commits_path, encoding='utf-8') as f:
                items = json.load(f)
        else:
            with open(commits_path, newline='', encoding='utf-8') as f:
                items = list(csv.DictReader(f))
        for c in items:
            at = _iso_to_utc(c.get('at') or c.get('date') or '')
            if at[:10] != day:
                continue
            sha = (c.get('sha') or c.get('hash') or '').strip()
            subj = (c.get('subject') or c.get('summary') or '').strip()
            out.append({'date': day, 'kind': 'commit', 'at': at, 'ref': f'commit:{sha[:10]}',
                        'summary': subj, 'detail': sha})
        return sorted(out, key=lambda r: (_utc_sort_key(r['at']), r['ref']))
    if not repo_path:
        return out
    _require_path('git repo', repo_path, want_dir=True)
    d = _parse_iso_day(day)
    since = (d - datetime.timedelta(days=1)).isoformat() + 'T00:00:00Z'
    until = (d + datetime.timedelta(days=1)).isoformat() + 'T23:59:59Z'
    r = subprocess.run(
        ['git', 'log', '--format=%H\x1f%cI\x1f%s', f'--since={since}', f'--until={until}'],
        cwd=repo_path, capture_output=True, text=True, encoding='utf-8', errors='replace',
    )
    if r.returncode != 0:
        raise Refused(f'git log failed in {repo_path}: {(r.stderr or r.stdout).strip()}')
    for line in r.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split('\x1f', 2)
        if len(parts) != 3:
            continue
        sha, raw_at, subj = parts
        at = _iso_to_utc(raw_at)
        if at[:10] != day:
            continue
        out.append({'date': day, 'kind': 'commit', 'at': at, 'ref': f'commit:{sha[:10]}',
                    'summary': subj.strip(), 'detail': sha.strip()})
    return sorted(out, key=lambda r: (_utc_sort_key(r['at']), r['ref']))


def _gather_process(day, changes_path):
    out = []
    if not changes_path:
        return out, []
    _require_path('process changes path', changes_path)
    with open(changes_path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    up_to = [r for r in rows if (r.get('date') or '') <= day]
    on_day = [r for r in rows if (r.get('date') or '') == day]
    tip = max((int(r['n']) for r in up_to), default=0)
    out.append({
        'date': day,
        'kind': 'process_tip',
        'at': day,
        'ref': f'process:#{tip}',
        'summary': f'Process log tip #{tip} as of {day}',
        'detail': f'{len(on_day)} change(s) on {day}; {len(rows)} total in log',
    })
    for r in on_day:
        out.append({
            'date': day,
            'kind': 'process_change',
            'at': day,
            'ref': f"process:#{r['n']}",
            'summary': f"[{r['rule']}] {r['change']}",
            'detail': f"affects={r.get('affects', '')}; source={r.get('source', '')}",
        })
    return out, up_to


def _parse_seen_val(val):
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ('none', 'null', 'unsigned', '-'):
        return None
    if s.startswith('#'):
        s = s[1:].strip()
    return int(s)


def _read_status_observations(path):
    """Read archived dated status observations from CSV, JSON, or JSONL."""
    _require_path('status observations path', path)
    raw_rows = []
    low = path.lower()
    if low.endswith('.jsonl'):
        with open(path, encoding='utf-8') as f:
            for line in f:
                s = line.strip()
                if s:
                    raw_rows.append(json.loads(s))
    elif low.endswith('.json'):
        with open(path, encoding='utf-8') as f:
            raw_rows = json.load(f)
    else:
        with open(path, newline='', encoding='utf-8') as f:
            raw_rows = list(csv.DictReader(f))
    out = []
    for r in raw_rows:
        who = (r.get('who') or r.get('agent') or r.get('signer') or '').strip()
        obs_raw = (r.get('observed_at') or r.get('at') or r.get('date') or '').strip()
        if not who:
            continue
        obs_utc = _iso_to_utc(obs_raw) if obs_raw else ''
        seen = _parse_seen_val(r.get('seen') if 'seen' in r else r.get('process_seen'))
        out.append({'who': who, 'observed_at': obs_utc, 'seen': seen})
    return out


def _gather_behind(day, status_dir, up_to_rows, status_observations=None):
    out = []
    if not status_dir and not status_observations:
        return out
    top = max((int(r['n']) for r in up_to_rows), default=0)
    signers = set()
    dated_obs = {}  # who -> list of (obs_utc, idx, seen)
    undated_files = set()
    future_only = {}  # who -> earliest obs_utc > day
    idx = 0

    if status_observations:
        for rec in _read_status_observations(status_observations):
            who, obs_utc, seen = rec['who'], rec['observed_at'], rec['seen']
            signers.add(who)
            obs_key = _utc_sort_key(obs_utc)
            if obs_utc and obs_key[0] == 0 and obs_utc[:10] <= day:
                idx += 1
                dated_obs.setdefault(who, []).append((obs_key, idx, obs_utc, seen))
            elif obs_utc and obs_key[0] == 0 and obs_utc[:10] > day:
                if who not in future_only or obs_key < _utc_sort_key(future_only[who]):
                    future_only[who] = obs_utc

    if status_dir:
        _require_path('status dir', status_dir, want_dir=True)
        for path in sorted(glob.glob(os.path.join(status_dir, 'status-*.md'))):
            who = os.path.basename(path)[len('status-'):-len('.md')]
            signers.add(who)
            with open(path, encoding='utf-8', errors='replace') as fh:
                text = fh.read()
            m_obs = OBSERVED_RE.search(text)
            if not m_obs:
                undated_files.add(who)
                continue
            obs_utc, obs_key = _parse_utc_instant(m_obs.group(1))
            if obs_key[0] != 0:
                undated_files.add(who)
                continue
            m_seen = SEEN_RE.search(text)
            seen = int(m_seen.group(1)) if m_seen else None
            if obs_utc[:10] <= day:
                idx += 1
                dated_obs.setdefault(who, []).append((obs_key, idx, obs_utc, seen))
            else:
                if who not in future_only or obs_key < _utc_sort_key(future_only[who]):
                    future_only[who] = obs_utc

    if not signers:
        out.append({'date': day, 'kind': 'behind_summary', 'at': day, 'ref': 'status:all',
                    'state': '', 'observed_at': '',
                    'summary': 'Process log: no status observations found.', 'detail': '0 signers'})
        return out

    report = []
    for who in sorted(signers):
        obs_list = dated_obs.get(who) or []
        if obs_list:
            _key, _i, obs_utc, seen = max(obs_list, key=lambda x: (x[0], x[1]))
            state = 'unsigned' if seen is None else ('current' if seen >= top else 'behind')
            behind_n = None if seen is None else max(0, top - seen)
            report.append({'who': who, 'seen': seen, 'latest': top, 'behind': behind_n,
                           'state': state, 'observed_at': obs_utc, 'reason': ''})
        else:
            if who in future_only and who not in undated_files:
                reason = f'only observed after cutoff ({future_only[who]})'
            else:
                reason = 'no observation dated on or before cutoff'
            report.append({'who': who, 'seen': None, 'latest': top, 'behind': None,
                           'state': 'unknown', 'observed_at': '', 'reason': reason})

    curr = [r['who'] for r in report if r['state'] == 'current']
    late = [f"{r['who']} (#{r['seen']})" for r in report if r['state'] == 'behind']
    uns = [r['who'] for r in report if r['state'] == 'unsigned']
    unk = [r['who'] for r in report if r['state'] == 'unknown']

    if not late and not uns and not unk:
        line = f'Process log: everyone has read up to #{top}.'
    else:
        bits = []
        if late:
            bits.append('behind: ' + ', '.join(late))
        if uns:
            bits.append('not signed yet: ' + ', '.join(uns))
        if unk:
            bits.append('unknown as of ' + day + ': ' + ', '.join(unk))
        line = f"Process log at #{top}; {'; '.join(bits)}."

    out.append({
        'date': day,
        'kind': 'behind_summary',
        'at': day,
        'ref': 'status:all',
        'state': '',
        'observed_at': '',
        'summary': line,
        'detail': f'current={len(curr)}; behind={len(late)}; unsigned={len(uns)}; unknown={len(unk)}',
    })
    for r in report:
        seen_s = f"#{r['seen']}" if r['seen'] is not None else 'none'
        if r['state'] == 'unknown':
            summary_s = f"{r['who']} status is unknown as of {day} ({r['reason']})"
            detail_s = f"latest=#{top}; reason={r['reason']}"
            at_val = day
        else:
            summary_s = f"{r['who']} is {r['state']} (seen {seen_s}, latest #{top}, observed {r['observed_at']})"
            if r['state'] == 'unsigned':
                detail_s = f"seen=none; latest=#{top}"
            else:
                detail_s = f"seen=#{r['seen']}; latest=#{top}; behind={r['behind']}"
            at_val = r['observed_at']
        out.append({
            'date': day,
            'kind': 'status',
            'at': at_val,
            'ref': 'status:' + r['who'],
            'state': r['state'],
            'observed_at': r['observed_at'],
            'summary': summary_s,
            'detail': detail_s,
        })
    return out


def gather_day(day, bus=None, prs=None, repo=None, commits=None, process_changes=None,
               status_dir=None, status_observations=None, public=False,
               config_path=GATHER_CFG, rows_dir=ROWS):
    """Gather one UTC day's facts from rows (bus, merged PRs, commits, process tip/changes, dated signer status)."""
    _parse_iso_day(day)
    cfg = gather_config(config_path)
    collected = []
    up_to = []
    if cfg.get('bus', {}).get('enabled', True) and bus:
        collected.extend(_gather_bus(day, bus))
    if cfg.get('prs', {}).get('enabled', True) and prs:
        collected.extend(_gather_prs(day, prs, public=public, rows_dir=rows_dir))
    if cfg.get('commits', {}).get('enabled', True) and (repo or commits):
        collected.extend(_gather_commits(day, repo_path=repo, commits_path=commits))
    if cfg.get('process', {}).get('enabled', True) and process_changes:
        proc_rows, up_to = _gather_process(day, process_changes)
        collected.extend(proc_rows)
    if cfg.get('behind', {}).get('enabled', True) and (status_dir or status_observations):
        if not up_to and process_changes and os.path.exists(process_changes):
            _, up_to = _gather_process(day, process_changes)
        collected.extend(_gather_behind(day, status_dir, up_to, status_observations=status_observations))

    for r in collected:
        r.setdefault('state', '')
        r.setdefault('observed_at', '')
        r.setdefault('source_ordinal', '')
        r.setdefault('source_direction', '')
        r.setdefault('time_tie', '')

    if public:
        rules, names = rd('screen', rows_dir), rd('names', rows_dir)
        collected = [
            r for r in collected
            if not screen([r['ref'], r['summary'], r['detail']], rules)
            and not named([r['ref'], r['summary'], r['detail']], names)
        ]

    kind_rank = {}
    for entry in sorted(cfg.values(), key=lambda x: x['order']):
        for k in entry['kind'].split('|'):
            kind_rank[k] = entry['order']
    collected.sort(key=lambda r: (kind_rank.get(r['kind'], 99), _utc_sort_key(r['at']), _source_order_key(r), r['ref'], r['summary']))
    return collected


def _count_sentences(text):
    clean = ' '.join((text or '').split())
    if not clean:
        return 0
    # Mask decimals (0.9861, v0.3.4) and common abbreviations so dots inside them don't split sentences.
    masked = re.sub(r'(?<=\d)\.(?=\d)', '_', clean)
    masked = re.sub(r'\b(?:e\.g|i\.e|vs|etc|Dr|Mr|Ms|Mrs|No|Fig|St)\.', lambda m: m.group(0).replace('.', '_'), masked)
    parts = [p.strip() for p in re.split(r'[.!?]+(?:\s+|$)', masked) if p.strip()]
    return len(parts)


def check_narrative(text, max_sentences=None, public=False, config_path=GATHER_CFG, rows_dir=ROWS):
    """Validate the short narrative AI edge (T11): non-empty, plain prose, at most max_sentences (default 3)."""
    if max_sentences is None:
        max_sentences = gather_config(config_path).get('narrative', {}).get('limit', 3) or 3
    problems = []
    raw = (text or '').strip()
    if not raw:
        return ['narrative is empty']
    for line in raw.splitlines():
        s = line.strip()
        if re.match(r'^#{1,6}\s', s):
            problems.append('narrative must be plain sentences, not markdown headings')
            break
        if s.startswith('|') or re.match(r'^(?:[-*]|\d+\.)\s+', s):
            problems.append('narrative must be plain sentences, not lists or tables')
            break
    n = _count_sentences(raw)
    if n > max_sentences:
        problems.append(f'narrative has {n} sentences; max allowed is {max_sentences}')
    if public:
        hits = screen([raw], rd('screen', rows_dir)) + named([raw], rd('names', rows_dir))
        if hits:
            problems.append('public narrative failed screen/names: ' + ' '.join(hits))
    return problems


def render_gather_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, GATHER_HEAD, lineterminator='\n', extrasaction='ignore')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def render_gather_md(day, rows, narrative=None, max_sentences=None, public=False,
                     config_path=GATHER_CFG, rows_dir=ROWS):
    """Render gathered rows as deterministic Markdown with the bounded 3-sentence narrative slot on top."""
    _parse_iso_day(day)
    limit = max_sentences if max_sentences is not None else (gather_config(config_path).get('narrative', {}).get('limit', 3) or 3)
    if narrative is not None:
        errs = check_narrative(narrative, max_sentences=limit, public=public, config_path=config_path, rows_dir=rows_dir)
        if errs:
            raise Refused('; '.join(errs))

    by_kind = {}
    for r in rows:
        by_kind.setdefault(r['kind'], []).append(r)

    def cell(s):
        return (s or '').replace('|', '\\|').replace('\n', ' ')

    status_rows = by_kind.get('status', [])
    attn_n = sum(1 for r in status_rows if r.get('state') in ('behind', 'unsigned', 'unknown'))
    md = [
        f'# Daily Habitat history · {day}',
        '',
        '_Gathered from rows by `history.py gather`. Change the rows, not the tables; AI writes at most '
        f'{limit} sentences in the narrative slot._',
        '',
        '## Narrative',
        '',
        f'<!-- narrative:start (max {limit} sentences) -->',
        narrative.strip() if narrative is not None else f'_Write at most {limit} plain sentences over the gathered rows below._',
        '<!-- narrative:end -->',
        '',
        '## Counts',
        '',
        f"- Bus lines: **{len(by_kind.get('bus', []))}**",
        f"- Merged PRs: **{len(by_kind.get('pr_merged', []))}**",
        f"- Commits (UTC): **{len(by_kind.get('commit', []))}**",
        f"- Process changes: **{len(by_kind.get('process_change', []))}**"
        + (f" ({by_kind['process_tip'][0]['ref']})" if by_kind.get('process_tip') else ''),
        f"- Signers tracked: **{len(status_rows)}** ({attn_n} behind/unsigned/unknown)"
        + (f" — {by_kind['behind_summary'][0]['summary']}" if by_kind.get('behind_summary') else ''),
        '',
    ]

    sections = [
        ('Merged PRs', ['pr_merged']),
        ('Commits (UTC)', ['commit']),
        ('Process log', ['process_tip', 'process_change']),
        ('Status catch-up', ['behind_summary', 'status']),
        ('Bus lines', ['bus']),
    ]
    for title, kinds in sections:
        sec_rows = [r for k in kinds for r in by_kind.get(k, [])]
        if not sec_rows:
            continue
        if title == 'Status catch-up':
            md += [f'## {title}', '', '| Observed at | Kind | Ref | State | Summary | Detail |', '|---|---|---|---|---|---|']
            for r in sec_rows:
                md.append(f"| {cell(r.get('observed_at') or r['at'])} | {cell(r['kind'])} | {cell(r['ref'])} | {cell(r.get('state', ''))} | {cell(r['summary'])} | {cell(r['detail'])} |")
        elif title == 'Bus lines':
            md += [f'## {title}', '', '| At | Kind | Ref | Ordinal | Direction | Tie | Summary | Detail |', '|---|---|---|---|---|---|---|---|']
            for r in sec_rows:
                md.append(f"| {cell(r['at'])} | {cell(r['kind'])} | {cell(r['ref'])} | {cell(r.get('source_ordinal', ''))} | {cell(r.get('source_direction', ''))} | {cell(r.get('time_tie', ''))} | {cell(r['summary'])} | {cell(r['detail'])} |")
        else:
            md += [f'## {title}', '', '| At | Kind | Ref | Summary | Detail |', '|---|---|---|---|---|']
            for r in sec_rows:
                md.append(f"| {cell(r['at'])} | {cell(r['kind'])} | {cell(r['ref'])} | {cell(r['summary'])} | {cell(r['detail'])} |")
        md.append('')
    return '\n'.join(md).rstrip() + '\n'


def _cli_gather(args):
    ap = argparse.ArgumentParser(prog='history.py gather')
    ap.add_argument('--date', default=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'))
    ap.add_argument('--bus')
    ap.add_argument('--prs')
    ap.add_argument('--repo')
    ap.add_argument('--commits')
    ap.add_argument('--process-changes', dest='process_changes', default=PROCESS_CHANGES)
    ap.add_argument('--status-dir', dest='status_dir')
    ap.add_argument('--status-observations', dest='status_observations')
    ap.add_argument('--narrative')
    ap.add_argument('--narrative-file', dest='narrative_file')
    ap.add_argument('--public', action='store_true')
    ap.add_argument('--out-csv', dest='out_csv')
    ap.add_argument('--out-md', dest='out_md')
    ap.add_argument('--format', choices=('csv', 'md'), default='csv')
    a = ap.parse_args(args)
    narrative = a.narrative
    if a.narrative_file:
        with open(a.narrative_file, encoding='utf-8') as f:
            narrative = f.read()
    gathered = gather_day(
        a.date,
        bus=a.bus,
        prs=a.prs,
        repo=a.repo,
        commits=a.commits,
        process_changes=a.process_changes,
        status_dir=a.status_dir,
        status_observations=a.status_observations,
        public=a.public,
    )
    csv_text = render_gather_csv(gathered)
    md_text = render_gather_md(a.date, gathered, narrative=narrative, public=a.public)
    if a.out_csv:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_csv)), exist_ok=True)
        with open(a.out_csv, 'w', encoding='utf-8', newline='\n') as f:
            f.write(csv_text)
    if a.out_md:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_md)), exist_ok=True)
        with open(a.out_md, 'w', encoding='utf-8', newline='\n') as f:
            f.write(md_text)
    if not a.out_csv and not a.out_md:
        sys.stdout.write(csv_text if a.format == 'csv' else md_text)
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]

    def opt(name, default=None):
        if name in args:
            return args[args.index(name) + 1]
        return default
    try:
        if cmd == 'import':
            import_register(args[0], private=opt('--private'))
        elif cmd == 'asks':
            import_asks(args[0])
        elif cmd == 'fetch':
            # series 1 is frozen; a team box can still re-read it by naming its repository
            if opt('--series') == '1':
                fetch(repo=opt('--repo') or os.environ.get('DERPY_HISTORY_SERIES1_REPO', ''), series='1')
            else:
                fetch()
        elif cmd == 'fresh':
            a = as_of()
            n = activity_since(a[:10])
            print(f'asks and pull requests as of {a}; {n} process-log and fork rows written since')
            return 1 if n and hours(a, now()) > STALE_DAYS * 24 else 0
        elif cmd == 'check':
            add_check(args[0], opt('--by'), opt('--family'), opt('--verdict'), opt('--note', ''))
        elif cmd == 'approve':
            approve(args[0], opt('--by'), opt('--receipt', ''))
        elif cmd == 'correct':
            correct(args[0], opt('--by'), opt('--source', ''), opt('--date', ''), opt('--claim', ''),
                    opt('--changes', ''), attr=opt('--attr'), to=opt('--to'))
        elif cmd == 'build':
            build()
        elif cmd == 'gather':
            return _cli_gather(args)
        elif cmd == 'append-only':
            with open(args[0], newline='', encoding='utf-8') as f:
                base = list(csv.DictReader(f))
            bad = [b for b in run_checks(base_log=base) if b[0] == 'H1']
            for b in bad:
                print(f'{b[0]}: {b[1]}', file=sys.stderr)
            return 1 if bad else 0
        else:
            print(__doc__)
            return 2
    except Refused as e:
        print(f'Refused: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
