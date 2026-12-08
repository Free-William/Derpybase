# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tasks' gate, without a browser: the shipped log folds with nothing held, and each rule in moves.csv holds what it
should with its reason. Run: python3 modules/tasks/test_tasks.py  (mutate.py breaks tasks.py on purpose and expects
this to fail each time)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasks

T = tasks.load()
fails = 0


def ok(c, name, detail=''):
    global fails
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
print('tasks gate: %d failed' % fails)
sys.exit(1 if fails else 0)
