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
def swept(rows, at, presence=None, prs=(), later=()):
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
ok(tasks.check(dict(T, sweeps=T['sweeps'] + [{'id': 'X', 'rule': 'P1', 'match': 'lane=open;bogus', 'since': 'touched', 'max_hours': '1', 'flag': 'f'}])) != [], 'a sweep row with an unknown match term is refused')

# Challenge C13: 20-ask realistic daily triage benchmark (rows/bench_day_asks.csv)
import csv
with open(os.path.join(tasks.ROWS, 'bench_day_asks.csv'), newline='', encoding='utf-8') as _bf:
    bench_asks = list(csv.DictReader(_bf))
bench_rows = []
for idx, b in enumerate(bench_asks):
    ts = '2026-12-12T12:%02d:00Z' % idx
    bench_rows += [
        {'at': ts, 'by': b['by'], 'item': b['id'], 'attr': 'title', 'value': b['title']},
        {'at': ts, 'by': b['by'], 'item': b['id'], 'attr': 'area', 'value': b['area']},
        {'at': ts, 'by': b['by'], 'item': b['id'], 'attr': 'status', 'value': 'open'},
        {'at': ts, 'by': b['by'], 'item': b['id'], 'attr': 'needs', 'value': 'will'},
        {'at': ts, 'by': b['by'], 'item': b['id'], 'attr': 'ask', 'value': b['ask']},
        {'at': ts, 'by': b['by'], 'item': b['id'], 'attr': 'options', 'value': b['options']},
    ]
    if b['extra_attr']:
        bench_rows.append({'at': ts, 'by': b['by'], 'item': b['id'], 'attr': b['extra_attr'], 'value': b['extra_val']})
Tb = dict(T, log=bench_rows)
ok(not tasks.check(Tb), '20-ask daily benchmark rows pass tasks.check', tasks.check(Tb))
plan = tasks.triage_plan(Tb, who='will')
ok(plan['total_asks'] == 20, '20 daily asks loaded for Will', plan['total_asks'])
ok(len(plan['collapsed']) == 5, '5 P30 answered/superseded/duplicate waits auto-collapsed', len(plan['collapsed']))
ok(len(plan['shielded']) == 3, '3 U2 busy-work asks shielded for 1-click agent routing', len(plan['shielded']))
ok(plan['challenger_actions'] == 7 and plan['incumbent_clicks'] == 20 and plan['incumbent_actions'] == 40,
   '20 daily asks clear in 7 actions vs 20 clicks / 40 actions (-65% clicks, -82.5% keystrokes)', plan)
ok(tasks.check(dict(T, triage=T['triage'] + [{'id': 'bad', 'kind': 'shield', 'rule': 'U2', 'label': 'x', 'match': 'kw=x', 'action': 'route', 'target': 'nobody', 'cue': 'shield', 'about': 'x'}])) != [],
   'triage row targeting unknown person is refused')

print('tasks gate: %d checks, %d failed' % (total, fails))
sys.exit(1 if fails else 0)
