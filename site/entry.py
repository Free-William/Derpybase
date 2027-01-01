#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The entry page's content, drawn from rows (site/entry/*.csv). Will, 2026-12-30: rebuild the entry page from scratch,
with a demo for each of the five parts that shows what's inside it, and walkthroughs any AI can guide, a small one too.

  parts.csv   the five parts: name, the line under it, what its demo shows inside, where it stands, colour
  demos.csv   every live window: where it sits (hero or a part), its order, title, page or Studio state, what it shows
  guide.csv   walkthrough stops: the question each answers, a short answer, what to show, the rows behind it, and the
              likely next questions (ids). A guide (a person, Claude, or a small model such as Qwen) walks this graph.

`python3 site/entry.py --check` checks the rows (every next id and every show resolves, every part has a demo, every
demo source is staged by the site or is one of its pages). build_site.py calls html() and files()."""
import csv
import html as H
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'semantic-layer', 'ux', 'pagekit'))
import pagekit  # noqa: E402  one way to fill a page

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, 'entry')
RELAY = os.path.join(os.path.dirname(HERE), 'semantic-layer', 'ux', 'relay')   # the AI chats a visitor may already use


def rows(name):
    with open(os.path.join(ROWS, name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load():
    parts = sorted(rows('parts.csv'), key=lambda p: int(p['order']))
    demos = sorted(rows('demos.csv'), key=lambda d: (d['where'], int(d['order'])))
    return parts, demos, rows('guide.csv')


def check(pages=None):
    """Problems with the rows, as sentences. pages: the site's own page names and staged folders, when known."""
    parts, demos, guide = load()
    bad, ids, dids = [], {g['id'] for g in guide}, {d['id'] for d in demos}
    wheres = {'hero'} | {p['id'] for p in parts}
    for p in parts:
        if p.get('look', '') not in ('', 'desk', 'arcade'):
            bad.append('part %s pins look %r; use desk, arcade or leave it blank' % (p['id'], p['look']))
    for d in demos:
        if d['where'] not in wheres:
            bad.append('demo %s sits in %s, which is neither the hero nor a part' % (d['id'], d['where']))
        if d.get('compare') and (d['compare'] != 'gpu' or not d['src'].startswith('suite/')):
            bad.append('demo %s compares %r; only a Studio view (suite/) can compare plain and gpu' % (d['id'], d['compare']))
        if pages is not None and d['src'].split('?')[0].split('/')[0] not in pages and d['src'].split('?')[0] not in pages:
            bad.append('demo %s opens %s, which the site does not ship' % (d['id'], d['src']))
    for p in parts:
        if not any(d['where'] == p['id'] for d in demos):
            bad.append('part %s has no demo' % p['id'])
    if not any(d['where'] == 'hero' for d in demos):
        bad.append('the hero has no demo')
    for g in guide:
        for n in filter(None, g['next'].split('|')):
            if n not in ids:
                bad.append('stop %s points to %s, which is not a stop' % (g['id'], n))
        if g['show'] not in dids and '/' not in g['show'] and not g['show'].endswith('.html'):
            bad.append('stop %s shows %s, which is neither a demo nor a page' % (g['id'], g['show']))
        if g['part'] and g['part'] not in wheres:
            bad.append('stop %s names part %s' % (g['id'], g['part']))
        for r in filter(None, g['rows'].split('|')):
            if not os.path.exists(os.path.join(os.path.dirname(HERE), r.rstrip('/'))):
                bad.append('stop %s cites %s, which is not in the repository' % (g['id'], r))
    if 'start' not in ids:
        bad.append('the guide has no start stop')
    bad.extend(check_relay())
    return bad


def check_relay():
    """Validate the shared relay rows (sites.csv, tasks.csv, messages.csv) used by both Studio and the entry page."""
    bad, seen = [], set()
    try:
        sites, task, msgs = relay_rows(with_messages=True)
    except StopIteration:
        return ['relay/tasks.csv has no guide task']
    except (OSError, KeyError, ValueError) as e:
        return ['relay rows invalid: %s' % e]
    if not sites:
        bad.append('relay/sites.csv has no rows')
    for s in sites:
        sid = (s.get('id') or '').strip()
        if not sid or sid in seen:
            bad.append('relay/sites.csv has empty or duplicate id %r' % (sid,))
        seen.add(sid)
        ou, pu = (s.get('open_url') or '').strip(), (s.get('prefill_url') or '').strip()
        if ou and not ou.startswith('https://'):
            bad.append('relay site %s open_url must be https:// (%r)' % (sid, ou))
        if pu:
            try:
                pmax = int(s.get('prefill_max') or 0)
            except ValueError:
                pmax = -1
            if not pu.startswith('https://') or '{q}' not in pu or pmax <= 0:
                bad.append('relay site %s prefill_url must be https:// with {q} and positive prefill_max' % sid)
    if not (task.get('lead') or '').strip():
        bad.append('relay/tasks.csv guide task has no lead')
    for req in ('guide_copy_fail', 'guide_opened_no_copy', 'guide_opened_typed', 'guide_opened_paste', 'guide_copied_only'):
        if not (msgs.get(req) or '').strip():
            bad.append('relay/messages.csv missing %s' % req)
    return bad


def esc(s):
    return H.escape(s or '', quote=True)


def window(where, demos, label, look=''):
    """A live window: tabs, one per demo, over one frame that loads when it scrolls into view (or at once for the hero)."""
    ds = [d for d in demos if d['where'] == where]
    tabs = ''.join('<button role="tab" class="wtab%s" aria-selected="%s" data-demo="%s" data-src="%s" data-about="%s" data-compare="%s">%s</button>'
                   % (' on' if i == 0 else '', 'true' if i == 0 else 'false', esc(d['id']), esc(d['src']), esc(d['about']), esc(d.get('compare', '')), esc(d['title']))
                   for i, d in enumerate(ds))
    first = ds[0]
    pin = ' data-look="%s"' % esc(look) if look else ''
    return ('<div class="win" data-where="%s"%s><div class="wbar" role="tablist" aria-label="%s">%s'
            '<button class="wcmp" type="button" aria-pressed="false" title="Drag a curtain across the view: plain SVG on the left, the GPU tier on the right (idea: Antigravity)">Plain | GPU</button>'
            '<a class="wopen" href="%s" target="_blank" rel="noopener" title="Open it full size in a new tab">Open full size &#8599;</a></div>'
            '<div class="wframe"><iframe title="%s" data-src="%s" loading="lazy" allow="fullscreen"></iframe>'
            '<button class="wrun" type="button"><b>%s</b><span>%s</span><i>Run it here</i></button></div>'
            '<p class="wabout">%s</p></div>'
            % (esc(where), pin, esc(label), tabs, esc(first['src']), esc(first['title']), esc(first['src']), esc(first['title']),
               esc(first['about']), esc(first['about'])))


def html():
    """{marker: html} for index.html: the hero window, the part tabs in the top bar, and one band per part."""
    parts, demos, guide = load()
    nav = ''.join('<a href="#%s" style="--pc:%s">%s</a>' % (esc(p['id']), esc(p['colour']), esc(p['name'])) for p in parts)
    bands = []
    for i, p in enumerate(parts):
        stops = [g for g in guide if g['part'] == p['id']]
        asks = ''.join('<button class="ask" type="button" data-stop="%s">%s</button>' % (esc(g['id']), esc(g['question'])) for g in stops[:4])
        bands.append(
            '<section class="part%s" id="%s" style="--pc:%s" aria-labelledby="h-%s"><div class="wrap">'
            '<div class="ptext"><p class="pnum">Part %d of %d</p><h2 id="h-%s">%s%s</h2><p class="pline">%s</p>'
            '<h3>What the demo shows inside</h3><p>%s</p><h3>Where it stands</h3><p class="stand">%s</p>'
            '<div class="asks"><span>Ask the guide</span>%s</div>'
            '<a class="more" href="https://github.com/Free-William/Derpybase/blob/master/%s">More about %s &#8594;</a></div>%s</div></section>'
            % (' flip' if i % 2 else '', esc(p['id']), esc(p['colour']), esc(p['id']), i + 1, len(parts), esc(p['id']), esc(p['name']),
               (' <small>%s</small>' % esc(p['aside'])) if p['aside'] else '', esc(p['line']), esc(p['inside']), esc(p['stand']), asks,
               esc(p['more']), esc(p['name']), window(p['id'], demos, p['name'] + ' demos', p.get('look', ''))))
    return {'<!--ENTRY:NAV-->': nav, '<!--ENTRY:HERO-->': window('hero', demos, 'Best of DERPYBase, live'),
            '<!--ENTRY:PARTS-->': '\n'.join(bands),
            '<!--ENTRY:GUIDE-->': '<script id="guide-data" type="application/json">%s</script>' % pagekit.js(guide_json(), ensure_ascii=False),
            '<!--ENTRY:RELAY-->': relay_html()}


def relay_rows(with_messages=False):
    """The AI chats from semantic-layer/ux/relay/sites.csv and the guide task's words from its tasks.csv: the same rows
    Studio's ask box reads, so a new AI site is one row for both."""
    def read(name):
        with open(os.path.join(RELAY, name), newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))
    sites = sorted(read('sites.csv'), key=lambda r: int(r['order']))
    task = next(t for t in read('tasks.csv') if t['id'] == 'guide')
    if with_messages:
        msgs = {m['id']: m['say'] for m in read('messages.csv')}
        return sites, task, msgs
    return sites, task


def relay_html():
    """One button per AI chat in the guide's footer, and the rows its script reads to copy and open."""
    sites, task, msgs = relay_rows(with_messages=True)
    btns = ''.join('<button type="button" class="gai" data-ai="%s" title="%s"><span aria-hidden="true">%s</span>%s</button>'
                   % (esc(s['id']), esc(s['about']), esc(s['mark']), esc(s['name'])) for s in sites)
    guide_msgs = {k: msgs[k] for k in ('guide_copy_fail', 'guide_opened_no_copy', 'guide_opened_typed', 'guide_opened_paste', 'guide_copied_only') if k in msgs}
    data = {'sites': [{k: s[k] for k in ('id', 'name', 'open_url', 'prefill_url', 'prefill_max')} for s in sites],
            'lead': task['lead'], 'tail': task['tail'], 'messages': guide_msgs}
    return ('<div class="gais" role="group" aria-label="Open the guide in your own AI">%s</div>'
            '<script id="relay-data" type="application/json">%s</script>' % (btns, pagekit.js(data, ensure_ascii=False)))


def guide_json():
    parts, demos, guide = load()
    src = {d['id']: d['src'] for d in demos}
    return {'parts': {p['id']: {'name': p['name'], 'colour': p['colour']} for p in parts},
            'stops': [dict(g, src=src.get(g['show'], g['show']), next=[n for n in g['next'].split('|') if n],
                           rows=[r for r in g['rows'].split('|') if r]) for g in guide]}


def guide_text():
    """The walkthrough as plain text for any AI guide, a small one included: one short block per stop, nothing else to read."""
    parts, demos, guide = load()
    src, name = {d['id']: d['src'] for d in demos}, {p['id']: p['name'] for p in parts}
    out = ['# DERPYBase walkthrough stops',
           'You are guiding a person through DERPYBase. Start at the stop "start". At each stop: answer its question in your own words from ANSWER,',
           'open SHOW for them (a page on this site), offer two or three of its NEXT questions, and go where they choose.',
           'Cite ROWS when they ask how you know. Say "not covered here" rather than guess past these stops.', '']
    for g in guide:
        out += ['## %s: %s' % (g['id'], g['title']),
                'PART: %s' % (name.get(g['part']) or 'all'),
                'QUESTION: %s' % g['question'], 'ANSWER: %s' % g['answer'],
                'SHOW: %s' % src.get(g['show'], g['show']), 'ROWS: %s' % ', '.join(g['rows'].split('|')),
                'NEXT: %s' % ', '.join(g['next'].split('|')), '']
    return '\n'.join(out)


def files():
    """Extra files the site ships beside index.html: the walkthrough for AI guides, as JSON and as plain text."""
    return {'guide.json': json.dumps(guide_json(), ensure_ascii=False, indent=1) + '\n', 'guide.txt': guide_text()}


if __name__ == '__main__':
    problems = check()
    if problems:
        sys.exit('\n'.join(problems))
    if '--check' not in sys.argv:
        print(guide_text())
    else:
        p, d, g = load()
        print('entry rows ok: %d parts, %d demos, %d walkthrough stops' % (len(p), len(d), len(g)))
