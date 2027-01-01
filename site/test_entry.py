#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The entry page's rows hold together, and each check catches the break it is for (site/entry.py).
Run: python3 site/test_entry.py"""
import csv
import io
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entry  # noqa: E402

PASS = FAIL = 0


def ok(name, cond):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)
    print(('PASS ' if cond else 'FAIL ') + name)


def broken(name, edit, expect):
    """Copy the rows, break one, and the check must name it."""
    tmp = tempfile.mkdtemp()
    shutil.copytree(entry.ROWS, os.path.join(tmp, 'entry'))
    keep = entry.ROWS
    entry.ROWS = os.path.join(tmp, 'entry')
    try:
        edit(entry.ROWS)
        ok('break caught: ' + name, any(expect in p for p in entry.check()))
    finally:
        entry.ROWS = keep
        shutil.rmtree(tmp)


def rewrite(folder, file, fn):
    path = os.path.join(folder, file)
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    rows = fn(rows)
    out = io.StringIO()
    w = csv.DictWriter(out, cols, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    open(path, 'w', encoding='utf-8', newline='').write(out.getvalue())


def set_field(file, rid, col, val):
    return lambda d: rewrite(d, file, lambda rs: [dict(r, **{col: val}) if r['id'] == rid else r for r in rs])


ok('the shipped rows pass', entry.check() == [])
parts, demos, guide = entry.load()
ok('five parts, in order', [p['id'] for p in parts] == ['core', 'carnival', 'derpish', 'studio', 'enterprise'])
ok('every part has at least two demos', all(sum(d['where'] == p['id'] for d in demos) >= 2 for p in parts))
ok('the hero leads with at least three scenes', sum(d['where'] == 'hero' for d in demos) >= 3)
seen, todo = set(), ['start']
while todo:
    s = todo.pop()
    if s not in seen:
        seen.add(s)
        todo += [n for n in next(g for g in guide if g['id'] == s)['next'].split('|') if n]
ok('every stop can be reached from start', seen == {g['id'] for g in guide})
ok('every part has a stop', all(any(g['part'] == p['id'] for g in guide) for p in parts))
h = entry.html()
ok('the page gets every block', set(h) == {'<!--ENTRY:NAV-->', '<!--ENTRY:HERO-->', '<!--ENTRY:PARTS-->', '<!--ENTRY:GUIDE-->', '<!--ENTRY:RELAY-->'})
ok('the guide data cannot close its script tag', '</script' not in h['<!--ENTRY:GUIDE-->'][len('<script'):-len('</script>')])
txt = entry.files()['guide.txt']
ok('guide.txt has every stop', all('## %s:' % g['id'] in txt for g in guide))
ok('guide.txt tells the guide not to guess', 'not covered here' in txt)
page = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
ok('index.html holds every entry marker', all(m in page for m in h))
sites, task = entry.relay_rows()
ok('the guide offers every AI chat row as a button', all(('data-ai="%s"' % x['id']) in h['<!--ENTRY:RELAY-->'] for x in sites))
ok('the relay rows cannot close their script tag', '</script' not in h['<!--ENTRY:RELAY-->'].split('<script', 1)[1][len(' id="relay-data" type="application/json">'):-len('</script>')])
ok('the guide task has its opening words', bool(task['lead']))
ok('index.html links synthetic data to how it is made', 'docs/33-how-we-make-synthetic-data.md' in page)
ok('index.html respects reduced motion', 'prefers-reduced-motion' in page)

broken('a next stop that does not exist', set_field('guide.csv', 'start', 'next', 'gw-feeds|nowhere'), 'nowhere')
broken('a stop that shows nothing known', set_field('guide.csv', 'start', 'show', 'no-such-demo'), 'no-such-demo')
broken('a curtain on a page that is not a Studio view', set_field('demos.csv', 'enterprise-wreck', 'compare', 'gpu'), 'enterprise-wreck')
broken('a part pinned to a look that does not exist', set_field('parts.csv', 'enterprise', 'look', 'boardroom'), 'boardroom')
ok('Enterprise windows stay on the Desk look whatever the switch says', 'data-where="enterprise" data-look="desk"' in entry.html()['<!--ENTRY:PARTS-->'])
broken('a demo in no part', set_field('demos.csv', 'core-tall', 'where', 'attic'), 'attic')
broken('a part with no demo', lambda d: rewrite(d, 'demos.csv', lambda rs: [r for r in rs if r['where'] != 'derpish']), 'part derpish has no demo')
broken('a cited row file that is gone', set_field('guide.csv', 'start', 'rows', 'no/such/file.csv'), 'no/such/file.csv')
broken('no start stop', set_field('guide.csv', 'start', 'id', 'begin'), 'no start stop')


def broken_relay(name, edit, expect):
    tmp = tempfile.mkdtemp()
    shutil.copytree(entry.RELAY, os.path.join(tmp, 'relay'))
    keep = entry.RELAY
    entry.RELAY = os.path.join(tmp, 'relay')
    try:
        edit(entry.RELAY)
        ok('relay break caught: ' + name, any(expect in p for p in entry.check()))
    finally:
        entry.RELAY = keep
        shutil.rmtree(tmp)


broken_relay('non-https site open_url', set_field('sites.csv', 'chatgpt', 'open_url', 'javascript:alert(1)'), 'must be https://')
broken_relay('prefill_url missing {q}', set_field('sites.csv', 'chatgpt', 'prefill_url', 'https://chatgpt.com/'), 'with {q}')
broken_relay('missing guide task', lambda d: rewrite(d, 'tasks.csv', lambda rs: [r for r in rs if r['id'] != 'guide']), 'no guide task')
broken_relay('missing guide copy-fail message', lambda d: rewrite(d, 'messages.csv', lambda rs: [r for r in rs if r['id'] != 'guide_copy_fail']), 'guide_copy_fail')
ok('index.html falls back to execCommand when clipboard.writeText rejects', 'fallbackCopy(text)' in page and 'isPublicHttp()' in page)
ok('relay-data embeds row-driven guide messages', '"guide_opened_no_copy"' in h['<!--ENTRY:RELAY-->'])
print('%d passed, %d failed' % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
