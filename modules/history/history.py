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
  python3 modules/history/history.py append-only BASE_LOG              H1 against the base branch's log
Stdlib only, except import, which needs openpyxl.
"""
import csv, datetime, html, json, os, re, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS, VIEWS = os.path.join(HERE, 'rows'), os.path.join(HERE, 'views')
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402  the one way to fill a page
LOG_HEAD = ['at', 'by', 'item', 'attr', 'value']
WITHHELD = '(title awaits a neutral rewrite)'
THREAD_RE = re.compile(r'thread=cmsg_016xNmGAQMb4prbZVRNVYvsL(\w+)')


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
                          '[.check_runs[]|.conclusion]'], capture_output=True, text=True).stdout
    c = json.loads(out or '[]')
    return sum(x == 'success' for x in c), sum(x in ('failure', 'timed_out') for x in c)


def reviews_of(n, repo='Free-William/Derpybase'):
    """Reviews on a PR, and how many commits landed after the first one: a review that changed the work."""
    g = lambda u: json.loads(subprocess.run(['gh', 'api', u], capture_output=True, text=True).stdout or '[]')
    rs = [r for r in g(f'repos/{repo}/pulls/{n}/reviews?per_page=100') if r.get('submitted_at')]
    if not rs:
        return 0, 0
    first = min(r['submitted_at'] for r in rs)
    return len(rs), sum(1 for c in g(f'repos/{repo}/pulls/{n}/commits?per_page=100') if c['commit']['committer']['date'] > first)


def pr_row(p, rules, names=None, ci=(0, 0), rev=(0, 0)):
    m = THREAD_RE.search(p.get('body') or '')
    t, bc, bp = cited(p.get('body'))
    title = p['title'] if not screen([p['title']], rules) else '(held)'
    if named([title], names):
        title = WITHHELD
    return {'pr': p['number'], 'title': title, 'opened': p['created_at'], 'merged': p.get('merged_at') or '',
            'closed': p.get('closed_at') or '', 'branch': clean_branch(p['head']['ref'], rules, names), 'thread': m.group(1) if m else '',
            'tests_cited': t, 'breaks_caught': bc, 'breaks_planted': bp, 'ci_passed': ci[0], 'ci_failed': ci[1],
            'reviews': rev[0], 'commits_after_review': rev[1]}


PR_HEAD = ['pr', 'title', 'opened', 'merged', 'closed', 'branch', 'thread', 'tests_cited',
           'breaks_caught', 'breaks_planted', 'ci_passed', 'ci_failed', 'reviews', 'commits_after_review']


def fetch(rows=ROWS, repo='Free-William/Derpybase'):
    rules, got, page = rd('screen', rows), [], 1
    while True:
        out = subprocess.run(['gh', 'api', f'repos/{repo}/pulls?state=all&per_page=100&page={page}'],
                             capture_output=True, text=True, check=True).stdout
        batch = json.loads(out)
        got += batch
        if len(batch) < 100:
            break
        page += 1
    wr(os.path.join(rows, 'prs.csv'), PR_HEAD, sorted((pr_row(p, rules, rd('names', rows), ci_of(p['head']['sha']), reviews_of(p['number'])) for p in got), key=lambda r: r['pr']))
    print(f'{len(got)} pull requests -> rows/prs.csv')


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
            ds |= where.get('pr:' + str(p['pr']), set()) | where.get('branch:' + p['branch'], set())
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
                    'rigor': '; '.join(parts) or 'none cited', 'pr_list': ' '.join(str(p['pr']) for p in ps)})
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
        out.append({'at': p['opened'], 'kind': 'pr', 'ref': 'pr:' + p['pr'], 'title': p['title']})
        if p['merged']:
            out.append({'at': p['merged'], 'kind': 'merge', 'ref': 'pr:' + p['pr'], 'title': p['title']})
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
        for i, (a, b) in enumerate(zip(base_log, log)):
            if a != b:
                bad.append(('H1', f'log row {i + 2} changed or moved'))
                break
        if len(log) < len(base_log):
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
            'origins': origins, 'recover': recover_rows(rows, acts), 'example': rd('example', rows), 'nope': rd('nope', rows), 'friction': friction_rows(rows), 'summary': s, 'held': held, 'states': states, 'checks': rd('checks', rows)}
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
    md = [f'# History (generated from modules/history/rows; change the rows, not this file)', '',
          f'{len(ideas)} register records shown ({", ".join(f"{v} {k}" for k, v in sorted(states.items()))}), '
          f'{held} held by the public-safety screen. {len(origins)} origin rows derived from asks, pull requests, '
          'the process log, decision forks and terrain.', '',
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
    with open(os.path.join(views, 'history.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    with open(os.path.join(views, 'HISTORY.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md) + '\n')
    print(f'{len(ideas)} ideas, {len(acts)} asks, {len(origins)} origin rows -> views/')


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
            fetch()
        elif cmd == 'check':
            add_check(args[0], opt('--by'), opt('--family'), opt('--verdict'), opt('--note', ''))
        elif cmd == 'approve':
            approve(args[0], opt('--by'), opt('--receipt', ''))
        elif cmd == 'correct':
            correct(args[0], opt('--by'), opt('--source', ''), opt('--date', ''), opt('--claim', ''),
                    opt('--changes', ''), attr=opt('--attr'), to=opt('--to'))
        elif cmd == 'build':
            build()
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
