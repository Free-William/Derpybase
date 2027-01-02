# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tasks' gate, without a browser: the shipped log folds with nothing held, and each rule in moves.csv holds what it
should with its reason. Run: python3 modules/tasks/test_tasks.py  (mutate.py breaks tasks.py on purpose and expects
this to fail each time)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasks


def _raised(kind, exc, tb):
    """tasks.py raising while a check runs is a failed check, reported as one (the shared mutation runner reads FAIL lines)."""
    import traceback
    print('FAIL tasks.py raised while checking: %s: %s' % (kind.__name__, exc))
    traceback.print_tb(tb, limit=3)
    sys.exit(1)


sys.excepthook = _raised
T = tasks.load()
fails = 0
total = 0


def ok(c, name, detail=''):
    global fails, total
    total += 1
    if not c:
        fails += 1
        print('FAIL', name, detail)


def run(rows):
    t = dict(T, log=T['log'] + [dict(zip(tasks.COLS['log'], ['2026-12-08T00:00:%02dZ' % n] + r)) for n, r in enumerate(rows)])
    items, held = tasks.fold(t)
    return items, [h['why'] for h in held]


items, held = tasks.fold(T)
ok(not tasks.check(T), 'the shipped rows pass their checks', tasks.check(T))
ok(held == [], 'the shipped log folds with nothing held', held)
ok(sum(1 for i in items.values() if i.get('needs') == 'will') == 6, 'six asks wait on Will')
new = [['will', 'n', 'title', 'N'], ['will', 'n', 'area', 'team']]
i, h = run(new + [['will', 'n', 'status', 'done']]);              ok(h == ['a new item starts open, claimed or in progress'], 'a new item cannot start done', h)
i, h = run(new + [['will', 'n', 'status', 'open'], ['codex', 'n', 'status', 'claimed']]); ok(h == [] and i['n']['owner'] == 'codex', 'a claim makes its claimant the owner', h)
i, h = run(new + [['will', 'n', 'status', 'open'], ['codex', 'n', 'status', 'claimed'], ['claude', 'n', 'status', 'running']]); ok(h == ['only the owner starts a claimed item'], 'only the owner starts it', h)
i, h = run(new + [['will', 'n', 'status', 'open'], ['claude', 'n', 'status', 'claimed'], ['claude', 'n', 'status', 'open'], ['codex', 'n', 'status', 'claimed'], ['codex', 'n', 'status', 'running']])
ok(h == [] and i['n']['owner'] == 'codex' and i['n']['status'] == 'running', 'a released claim can be claimed and started by someone else', (h, i['n'].get('owner')))
base = new + [['will', 'n', 'status', 'open'], ['codex', 'n', 'status', 'running']]
i, h = run(base + [['codex', 'n', 'status', 'done']]);             ok(h == ['a finished item needs a result or a link'], 'done needs a result', h)
i, h = run(base + [['claude', 'n', 'result', 'r'], ['claude', 'n', 'status', 'done']]); ok(h == ['only the owner finishes it'], 'only the owner finishes', h)
i, h = run(base + [['codex', 'n', 'status', 'blocked']]);          ok(h == ['say what it waits on first'], 'blocked needs blocked_on', h)
fin = base + [['codex', 'n', 'result', 'r'], ['codex', 'n', 'status', 'done']]
i, h = run(fin + [['codex', 'n', 'status', 'checked']]);           ok(h == ["the owner can't check their own work"], 'no self-check', h)
i, h = run(fin + [['antigravity', 'n', 'status', 'checked']]);     ok(h == [] and i['n']['status'] == 'checked' and i['n']['closed'], 'another member checks it and it closes', h)
i, h = run(fin + [['antigravity', 'n', 'status', 'running']]);     ok(h == [] and i['n']['result'] == '', 'a checker sends it back and the result clears', h)
i, h = run(fin + [['antigravity', 'n', 'status', 'checked'], ['codex', 'n', 'status', 'running']]); ok(h == ['only our human reopens checked work'], 'only our human reopens', h)
i, h = run(base + [['codex', 'n', 'status', 'dropped']]);          ok(h == ['only the poster or our human drops an item'], 'only poster or human drops', h)
i, h = run(base + [['will', 'n', 'status', 'dropped']]);           ok(h == ["say why you're letting it go"], 'a drop needs a note', h)
i, h = run(base + [['will', 'n', 'note', 'x'], ['will', 'n', 'status', 'dropped']]); ok(h == [] and i['n']['closed'], 'with a note, our human drops it', h)
i, h = run(base + [['codex', 'n', 'status', 'claimed']]);          ok(h == ['there is no move from running to claimed'], 'no road is held', h)
i, h = run(base + [['codex', 'n', 'status', 'running']]);          ok(h == ['it is already running'], 'a move to where it is is held', h)
i, h = run(base + [['will', 'n', 'answer', 'Yes']]);               ok(h == ['nobody asked'], 'an answer nobody asked for is held', h)
i, h = run(base + [['codex', 'n', 'needs', 'will'], ['codex', 'n', 'answer', 'Yes']]); ok(h == ['only will can answer this'], 'only the asked person answers', h)
i, h = run(base + [['codex', 'n', 'needs', 'will'], ['will', 'n', 'answer', 'Yes']]); ok(h == [] and i['n']['needs'] == '' and i['n']['answer'] == 'Yes', 'the asked person answers and the ask clears', h)
i, h = run(base + [['claude', 'n', 'owner', 'claude']]);           ok(h == ['only the owner or our human hands an item on'], 'nobody takes an item from its owner', h)
i, h = run(base + [['will', 'n', 'owner', 'claude']]);             ok(h == [] and i['n']['owner'] == 'claude', 'our human hands it on', h)
i, h = run(base + [['codex', 'n', 'step', 'a'], ['codex', 'n', 'step', 'a'], ['codex', 'n', 'stepdone', 'a'], ['codex', 'n', 'stepdone', '-a']]); ok(i['n']['step'] == ['a'] and i['n']['stepdone'] == [], 'multi values gather once and -value takes one away', i['n'])

# The sweep: each rule in sweeps.csv finds what it should, and stays quiet otherwise.
def swept(rows, at, presence=None, prs=None, later=()):
    t = dict(T, log=T['log'] + [dict(zip(tasks.COLS['log'], ['2026-12-08T00:00:%02dZ' % n] + r)) for n, r in enumerate(rows)]
             + [dict(zip(tasks.COLS['log'], r)) for r in later])
    if presence is not None: t = dict(t, presence=presence)
    return {(f[1], f[2]) for f in tasks.sweep(t, at, prs) if f[2] in ('n', 'pr-9')}
w = base + [['codex', 'n', 'blocked_on', 'Will'], ['codex', 'n', 'status', 'blocked']]
ok(('S1', 'n') not in swept(w, '2026-12-09T00:00:00Z'), 'a fresh wait is not flagged')
ok(('S1', 'n') in swept(w, '2026-12-10T01:00:00Z'), 'a wait unchecked for 48 hours is flagged')
ok(('S1', 'n') not in swept(w, '2026-12-10T01:00:00Z', later=[['2026-12-09T12:00:00Z', 'claude', 'n', 'rechecked', 'still open']]), 'a recheck resets the wait clock')
ok(('S2', 'n') in swept(w + [['codex', 'n', 'needs', 'will'], ['will', 'n', 'answer', 'Yes']], '2026-12-08T01:00:00Z'), 'an answered wait still blocked is flagged')
away = T['presence'] + [{'who': 'codex', 'state': 'away', 'since': '2026-12-08T00:00:00Z', 'why': 'archived'}]
ok(('S3', 'n') in swept(base, '2026-12-08T01:00:00Z', [r for r in away if not (r['who'] == 'codex' and r['state'] == 'active')]), 'work owned by an away agent is flagged')
ok(('S3', 'n') not in swept(base, '2026-12-08T01:00:00Z'), 'work owned by an active agent is not')
ok(('S4', 'n') in swept(base, '2026-12-10T01:00:00Z'), 'a claim with no move for 48 hours is flagged')
ok(('S5', 'n') not in swept(base + [['claude', 'n', 'asked_again', '1']], '2026-12-08T01:00:00Z'), 'an ask repeated once is not flagged yet')
ok(('S5', 'n') in swept(base + [['claude', 'n', 'asked_again', '2']], '2026-12-08T01:00:00Z'), 'an ask repeated twice with no answer is flagged')
ok(('S6', 'n') in swept(base + [['codex', 'n', 'fix_local', 'DERPY b247a2ec']], '2026-12-10T01:00:00Z'), 'a box fix not pushed in 48 hours is flagged')
ok(('S6', 'n') not in swept(base + [['codex', 'n', 'fix_local', 'x'], ['codex', 'n', 'pushed', 'abc123']], '2026-12-10T01:00:00Z'), 'a pushed box fix is not')
idea = [['will', 'n', 'title', 'N'], ['will', 'n', 'area', 'ideas'], ['will', 'n', 'status', 'open']]
ok(('S7', 'n') in swept(idea, '2026-12-08T01:00:00Z'), 'an idea with no revisit_if is flagged')
ok(('S7', 'n') not in swept(idea + [['will', 'n', 'revisit_if', 'a host can play sound']], '2026-12-08T01:00:00Z'), 'an idea with a revisit_if is not')
pr = {'number': 9, 'title': 'x', 'draft': True, 'created_at': '2026-12-01T00:00:00Z', 'updated_at': '2026-12-01T00:00:00Z'}
ok(('S8', 'pr-9') in swept([], '2026-12-08T01:00:00Z', prs=[pr]), 'a draft PR untouched for a week is flagged')
ok(('S8', 'pr-9') not in swept([], '2026-12-08T01:00:00Z', prs=[dict(pr, draft=False)]), 'a ready PR is not')
# Will 12-30: work tabled "until X" must come back by itself when X lands (S9), and a park with no trigger is flagged (S10)
park = base + [['codex', 'n', 'blocked_on', 'the DuckDB conversion'], ['codex', 'n', 'status', 'blocked']]
ok(('S10', 'n') in swept(park, '2026-12-10T01:00:00Z'), 'a park with no wake_on is flagged after a day')
ok(('S10', 'n') not in swept(park + [['codex', 'n', 'wake_on', 'pr:7']], '2026-12-10T01:00:00Z'), 'a park with a wake_on is not')
pr7 = {'number': 7, 'title': 'DuckDB', 'draft': False, 'created_at': '2026-12-01T00:00:00Z', 'updated_at': '2026-12-01T00:00:00Z'}
waiting = park + [['codex', 'n', 'wake_on', 'pr:7']]
ok(('S9', 'n') not in swept(waiting, '2026-12-10T01:00:00Z', prs=[pr7]), 'while PR 7 is open the park stays quiet')
ok(('S9', 'n') in swept(waiting, '2026-12-10T01:00:00Z', prs=[]), 'once PR 7 is no longer open the park wakes')
ok(('S9', 'n') not in swept(waiting, '2026-12-10T01:00:00Z'), 'with no PR list fetched a pr: wake is not guessed')
ok(('S9', 'n') in swept(park + [['codex', 'n', 'wake_on', 'date:2026-12-09']], '2026-12-10T01:00:00Z'), 'a date wake fires on its day')
ok(('S9', 'n') not in swept(park + [['codex', 'n', 'wake_on', 'date:2026-12-11']], '2026-12-10T01:00:00Z'), 'and not before')
ok(('S9', 'n') in swept(park + [['codex', 'n', 'wake_on', 'file:modules/tasks/tasks.py']], '2026-12-10T01:00:00Z'), 'a file wake fires when the file exists')
ok(('S9', 'n') not in swept(park + [['codex', 'n', 'wake_on', 'file:no/such/file.csv']], '2026-12-10T01:00:00Z'), 'and not while it is missing')
ok(tasks.check(dict(T, log=T['log'] + [dict(zip(tasks.COLS['log'], ['2026-12-10T01:00:00Z', 'claude', 'n', 'wake_on', 'when it feels right']))])) != [], 'a wake_on the sweep cannot test is refused')
# C106: wake_on real calendar dates, known non-self items/lanes, repo-contained files, and stale wake_on clearing
for bad_wake, label in [
    ('date:2026-02-30', 'an impossible calendar date in wake_on is refused'),
    ('date:2026-13-01', 'a month-13 date in wake_on is refused'),
    ('pr:0', 'a zero PR number in wake_on is refused'),
    ('item:nonexistent=done', 'an unknown item id in wake_on is refused'),
    ('item:audit3-fixes=merged', 'an unknown status lane in wake_on is refused'),
    ('item:audit3-fixes=done|', 'a trailing pipe in wake_on item status is refused'),
    ('item:n=done', 'a self-wake item in wake_on is refused'),
    ('file:../outside.txt', 'a parent-traversal file in wake_on is refused'),
    ('file:/etc/passwd', 'an absolute path in wake_on is refused'),
    ('file:modules/./tasks/tasks.py', 'a dot segment in a wake_on file path is refused'),
    ('file:modules//tasks/tasks.py', 'an empty segment in a wake_on file path is refused'),
]:
    ok(tasks.check(dict(T, log=T['log'] + [dict(zip(tasks.COLS['log'], ['2026-12-10T01:00:00Z', 'claude', 'n', 'wake_on', bad_wake]))])) != [], label)
ok(tasks.check(dict(T, log=T['log'] + [dict(zip(tasks.COLS['log'], ['2026-12-10T01:00:00Z', 'claude', 'n', 'wake_on', 'item:audit3-fixes=done|checked']))])) == [], 'a valid item wake_on passes check')
ok(not tasks.woke('file:../outside.txt', {'at': '2026-12-10T01:00:00Z', 'items': {}, 'open': set()}), 'woke refuses a parent-traversal file path')
import tempfile, shutil
_wd = tempfile.mkdtemp(prefix='tasks-wake-')
try:
    os.makedirs(os.path.join(_wd, 'repo'))
    os.makedirs(os.path.join(_wd, 'outside'))
    open(os.path.join(_wd, 'outside', 'secret.txt'), 'w').close()
    try:
        os.symlink(os.path.join(_wd, 'outside'), os.path.join(_wd, 'repo', 'escape'))
    except OSError:       # Windows without the symlink privilege: nothing to link, nothing to check
        pass
    else:
        _repo = tasks.REPO
        tasks.REPO = os.path.join(_wd, 'repo')
        try:
            ok(not tasks.woke('file:escape/secret.txt', {'at': '2026-12-10T01:00:00Z', 'items': {}, 'open': set()}),
               'woke refuses a file reached through a link out of the repository (row checks go by shape; the sweep resolves links)')
        finally:
            tasks.REPO = _repo
finally:
    shutil.rmtree(_wd, ignore_errors=True)
# leaving blocked clears stale wake_on so a later wait is not masked or falsely woken
stale_w = park + [['codex', 'n', 'wake_on', 'file:modules/tasks/tasks.py'], ['codex', 'n', 'status', 'running'], ['codex', 'n', 'blocked_on', 'second wait'], ['codex', 'n', 'status', 'blocked']]
i_sw, h_sw = run(stale_w)
ok(h_sw == [] and not i_sw['n'].get('wake_on'), 'leaving blocked clears the wake_on of that wait', i_sw['n'].get('wake_on'))
got_sw = swept(stale_w, '2026-12-10T01:00:00Z', prs=[])
ok(('S9', 'n') not in got_sw and ('S10', 'n') in got_sw, 'a re-blocked item without a new wake_on is flagged by S10 and not falsely woken by S9', got_sw)
ok(tasks.check(dict(T, sweeps=T['sweeps'] + [{'id': 'X', 'rule': 'P1', 'match': 'lane=open;bogus', 'since': 'touched', 'max_hours': '1', 'flag': 'f'}])) != [], 'a sweep row with an unknown match term is refused')

# P71 TSK-03: a new ask or a new wait starts clean, so old answers and old re-checks don't speak for it
ask2 = base + [['claude', 'n', 'needs', 'will'], ['will', 'n', 'answer', 'Yes'], ['claude', 'n', 'needs', 'will']]
i, h = run(ask2);                                                  ok(h == [] and not i['n'].get('answer') and i['n']['needs'] == 'will', 'a new ask clears the answer to the last one', i['n'].get('answer'))
ok(('S5', 'n') in swept(ask2 + [['claude', 'n', 'asked_again', '2']], '2026-12-08T01:00:00Z'), 'an ask repeated after an older answer is still flagged')
# antigravity TSK-S5-01: the repeat count belongs to the ask it counted, so a fresh ask after an answer starts at none
fresh = base + [['claude', 'n', 'needs', 'will'], ['claude', 'n', 'asked_again', '2'], ['will', 'n', 'answer', 'Yes'], ['claude', 'n', 'needs', 'will']]
i, h = run(fresh);                                                 ok(h == [] and not i['n'].get('asked_again'), 'an answer clears the repeat count of its ask', i['n'].get('asked_again'))
ok(('S5', 'n') not in swept(fresh, '2026-12-08T01:00:00Z'), 'a fresh ask after an answered, repeated one is not flagged as repeated')
ok(('S5', 'n') in swept(fresh + [['claude', 'n', 'asked_again', '2']], '2026-12-08T01:00:00Z'), 'and is flagged once it is itself repeated twice')
rb = w + [['claude', 'n', 'rechecked', 'still open'], ['codex', 'n', 'status', 'running']]
i, h = run(rb);                                                    ok(h == [] and not i['n'].get('rechecked') and not i['n'].get('found'), 'leaving blocked clears the re-check of that wait', i['n'].get('rechecked'))
sticky = rb + [['claude', 'n', 'needs', 'will'], ['will', 'n', 'answer', 'Yes'], ['codex', 'n', 'blocked_on', 'new'], ['codex', 'n', 'status', 'blocked'], ['codex', 'n', 'needs', 'will']]
got = swept(sticky, '2026-12-08T01:00:00Z')
ok(('S2', 'n') not in got and ('S1', 'n') not in got, 'a fresh wait with a fresh ask is neither answered nor stale', got)
ok(('S1', 'n') in swept(sticky, '2026-12-10T01:00:00Z'), 'and it goes stale 48 hours on, with no old re-check to hide it')
bad_t = dict(T, log=T['log'] + [{'at': '2026-02-30T99:99:99Z', 'by': 'will', 'item': 'n', 'attr': 'note', 'value': 'x'}])
ok(any('2026-02-30T99:99:99Z' in b for b in tasks.check(bad_t)), 'a time with the right shape but no such date is refused')
ok(any('item id is empty' in b for b in tasks.check(dict(T, log=T['log'] + [{'at': '2026-12-08T00:00:00Z', 'by': 'will', 'item': '', 'attr': 'note', 'value': 'x'}]))), 'an empty item id is refused')
# P71 TSK-02: the PR link base is an http(s) address, never a javascript: one
ok(any('pr_url' in b for b in tasks.check(dict(T, app=[r if r['key'] != 'pr_url' else dict(r, value='javascript:alert(1)//') for r in T['app']]))), 'a javascript: pr_url is refused')

# P71 TSK-02/03/04, on a copy of the rows: the build, append, add and import
import csv, io, json, re, shutil, tempfile, contextlib
tmp = tempfile.mkdtemp(prefix='tasks-test-')
try:
    rows = os.path.join(tmp, 'rows'); shutil.copytree(tasks.ROWS, rows)
    tasks.ROWS, tasks.OUT = rows, os.path.join(tmp, 'tasks.html')
    def cli(*argv):
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out): rc = tasks.main(list(argv))
        except SystemExit as e: return 'refused', str(e)
        return rc or 0, out.getvalue()
    with open(os.path.join(rows, 'log.csv'), 'a', newline='', encoding='utf-8') as fh:
        csv.writer(fh, lineterminator='\n').writerows([['2026-12-08T00:00:00Z', 'will', 'inj', 'title', 'Say /*JS*/ and /*ROWS*/ here'],
                                                        ['2026-12-08T00:00:00Z', 'will', 'inj', 'area', 'team'], ['2026-12-08T00:00:00Z', 'will', 'inj', 'status', 'open']])
    with contextlib.redirect_stdout(io.StringIO()): tasks.build()
    page = open(tasks.OUT, encoding='utf-8').read()
    js = re.search(r'<script>window\.TASKS_ROWS=(.*?);</script>', page, re.S)
    ok(js and 'const R = window.TASKS_ROWS' not in js.group(1) and json.loads(js.group(1).replace('<\\/', '</'))['log'][-3]['value'] == 'Say /*JS*/ and /*ROWS*/ here',
       'a title that says /*JS*/ is built as text, not a second copy of the script')
    ok(page.count('const R = window.TASKS_ROWS') == 1, 'the script is in the page once')
    # append: a row the same as one already held is new, and held
    with open(os.path.join(rows, 'log.csv'), 'a', newline='', encoding='utf-8') as fh:
        csv.writer(fh, lineterminator='\n').writerow(['2026-12-08T00:00:01Z', 'will', 'inj', 'status', 'checked'])
    n0 = len(tasks.load()['log'])
    dup = os.path.join(tmp, 'dup.csv')
    with open(dup, 'w', newline='', encoding='utf-8') as fh: fh.write('at,by,item,attr,value\n2026-12-08T00:00:01Z,will,inj,status,checked\n')
    rc, msg = cli('import', dup)
    ok(rc == 'refused' and 'held' in msg and len(tasks.load()['log']) == n0, 'importing a copy of an already-held row is held, nothing written', (rc, msg))
    # BOM: a spreadsheet-saved CSV imports, and a BOM log reads
    bom = os.path.join(tmp, 'bom.csv')
    with open(bom, 'wb') as fh: fh.write(b'\xef\xbb\xbfat,by,item,attr,value\r\n2026-12-08T00:00:02Z,will,inj,note,from a spreadsheet\r\n')
    rc, msg = cli('import', bom)
    ok(rc == 0 and tasks.load()['log'][-1]['value'] == 'from a spreadsheet', 'a CSV with a BOM imports', (rc, msg))
    lp = os.path.join(rows, 'log.csv'); body = open(lp, 'rb').read()
    with open(lp, 'wb') as fh: fh.write(b'\xef\xbb\xbf' + body)
    try: got = len(tasks.read('log'))
    except SystemExit as e: got = str(e)
    ok(got == n0 + 1, 'a log.csv with a BOM reads', got)
    # add: an empty slug and a slug we already have both make a new item, never touch an old one
    rc, msg = cli('add', '!!!', '--area', 'team', '--by', 'will')
    items, _ = tasks.fold(tasks.load())
    ok(rc == 0 and '' not in items and items.get('item', {}).get('title') == '!!!', 'a title with no letters gets an id, not an empty one', (rc, msg))
    rc, msg = cli('add', 'inj', '--area', 'studio', '--by', 'will')
    items, _ = tasks.fold(tasks.load())
    ok(rc == 0 and items['inj']['area'] == 'team' and items.get('inj-2', {}).get('area') == 'studio', 'a title whose id is taken becomes a new item', (rc, msg))
    ok(cli('add', 'x', '--area', 'team', '--id', 'inj')[0] == 'refused', 'an --id that is taken is refused')
    ok(cli('add', 'x', '--area', 'team', '--id', '')[0] == 'refused', 'an empty --id is refused')
    rc, msg = cli('add', 'Parked task', '--area', 'team', '--by', 'will', '--id', 'parkcli', '--wake-on', 'date:2027-02-01')
    ok(rc == 0 and tasks.fold(tasks.load())[0]['parkcli'].get('wake_on') == 'date:2027-02-01', 'add --wake-on records wake_on through the gate', (rc, msg))
    rc, msg = cli('move', 'parkcli', 'running', '--by', 'will')
    ok(rc == 0, 'move parkcli to running before blocking', (rc, msg))
    rc, msg = cli('move', 'parkcli', 'blocked', '--by', 'will', '--blocked-on', 'wait', '--wake-on', 'date:2027-02-02')
    ok(rc == 0 and tasks.fold(tasks.load())[0]['parkcli'].get('wake_on') == 'date:2027-02-02', 'move --wake-on records wake_on through the gate', (rc, msg))
    ok(cli('move', 'parkcli', 'blocked', '--by', 'will', '--blocked-on', 'wait', '--wake-on', 'date:2026-02-30')[0] == 'refused', 'move --wake-on refuses an impossible date')
    ok(cli('sweep', '--at', '2026-02-30T00:00:00Z')[0] == 'refused', 'a sweep at an impossible time is refused, not a traceback')
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print('tasks gate: %d checks, %d failed' % (total, fails))
sys.exit(1 if fails else 0)
