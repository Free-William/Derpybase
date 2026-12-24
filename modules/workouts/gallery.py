#!/usr/bin/env python3
"""Gallery of the workouts: every picked challenge, who builds it, its page if built, and the hack-vs-fix table.
Reads rows/workouts.csv, rows/hacks.csv and every fixes.csv under entries/. Writes index.html.

    python modules/workouts/gallery.py
"""
import csv, glob, html, os

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILY = {'claude': 'Claude', 'chatgpt': 'ChatGPT / Codex', 'codex': 'ChatGPT / Codex', 'gemini': 'Gemini / Antigravity'}


def rows(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def main():
    ws = rows(os.path.join(HERE, 'rows', 'workouts.csv'))
    hacks = {h['id']: h for h in rows(os.path.join(HERE, 'rows', 'hacks.csv'))}
    fixes = []
    for p in sorted(glob.glob(os.path.join(HERE, 'entries', '*', '*', 'rows', 'fixes.csv')) + glob.glob(os.path.join(HERE, 'entries', '*', 'fixes.csv')) + [os.path.join(HERE, 'rows', 'fixes.csv')]):
        fixes += rows(p)
    e = html.escape
    cards = []
    for w in ws:
        page = None
        for fam in os.listdir(os.path.join(HERE, 'entries')):
            p = os.path.join('entries', fam, w['id'], 'index.html')
            if os.path.exists(os.path.join(HERE, p)):
                page = p
        thumb = os.path.join(os.path.dirname(page), 'thumb-a.jpg') if page else ''
        if page and not os.path.exists(os.path.join(HERE, thumb)):
            alt_thumb = os.path.join(os.path.dirname(page), 'thumb-a.svg')
            if os.path.exists(os.path.join(HERE, alt_thumb)):
                thumb = alt_thumb
        mine = [f for f in fixes if f['workout'] == w['id']]
        hk = ''.join('<li><b>%s</b> %s</li>' % (e(hacks[h]['hack']), '<span class="ok">fixed as %s</span>' % e(f[0]['fix_kind']) if (f := [x for x in mine if x['hack'] == h]) else '<span class="open">open</span>') for h in w['tableau_hacks'].split('|') if h in hacks)
        cards.append(
            '<article class="card">' +
            ('<a href="%s"><img src="%s" alt="%s" loading="lazy"></a>' % (e(page), e(thumb), e(w['title'])) if page and os.path.exists(os.path.join(HERE, thumb)) else '<div class="ph">%s building</div>' % e(FAMILY.get(w['family'], w['family']))) +
            '<div class="meta"><span class="wk">%s %s W%s</span><span class="fam f-%s">%s</span></div>' % (e(w['id']), e(w['year']), e(w['week']), e(w['family']), e(FAMILY.get(w['family'], w['family']))) +
            '<h2>%s</h2><p class="by">Challenge by %s · <a href="%s">challenge page</a>%s</p>' % (e(w['title']), e(w['author']), e(w['challenge_url']), (' · <a href="%s">open the Studio version</a>' % e(page)) if page else '') +
            '<p class="why">%s</p><ul class="hacks">%s</ul></article>' % (e(w['why_picked']), hk))
    trs = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><code>%s</code></td></tr>' % (
        e(f['workout']), e(hacks.get(f['hack'], {}).get('hack', f['hack'])), e(hacks.get(f['hack'], {}).get('in_tableau', '')), e(f['studio_fix']), e(f['fix_kind'] + ' · ' + f['where'])) for f in fixes)
    n_fixed = len({(f['workout'], f['hack']) for f in fixes})
    n_all = sum(len(w['tableau_hacks'].split('|')) for w in ws)
    out = (TEMPLATE.replace('{{CARDS}}', ''.join(cards)).replace('{{ROWS}}', trs)
           .replace('{{N}}', str(n_fixed)).replace('{{ALL}}', str(n_all)).replace('{{WCOUNT}}', str(len(ws))))
    with open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(out)
    print('gallery: %d workouts, %d of %d hacks answered' % (len(ws), n_fixed, n_all))


TEMPLATE = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Workouts: Tableau challenges in DERPYBase Studio</title>
<meta name="claude:search" content="A gallery of Workout Wednesday Tableau challenges rebuilt in DERPYBase Studio, one card per challenge with its author, its page and the Tableau workarounds it needed. A table below compares how Tableau did each workaround with how Studio does it as layer rows.">
<style>
body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#f7f7f5;color:#1d2025}
header{padding:22px 28px 10px;background:#fff;border-bottom:1px solid #dfe1e5}
h1{margin:0 0 4px;font-size:22px} header p{margin:4px 0;max-width:900px}
main{padding:18px 28px 40px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}
.card{background:#fff;border:1px solid #e3e5e8;border-radius:10px;overflow:hidden;transition:transform .18s,box-shadow .18s}
.card:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(0,0,0,.08)}
.card img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;object-position:top left;border-bottom:1px solid #eee}
.ph{aspect-ratio:16/10;display:grid;place-items:center;background:repeating-linear-gradient(45deg,#f3f4f6,#f3f4f6 10px,#eceef1 10px,#eceef1 20px);color:#5b6068;font-size:13px}
.meta{display:flex;justify-content:space-between;padding:10px 14px 0;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#5b6068}
.fam{padding:1px 7px;border-radius:4px;background:#eef0f3}.f-claude{background:#f3e9e2}.f-chatgpt{background:#e3f1ea}.f-gemini{background:#e5ecfa}
.card h2{font-size:15px;margin:6px 14px 2px}.by,.why{margin:2px 14px 6px;font-size:12px;color:#3d4249}
.hacks{margin:4px 14px 14px;padding-left:16px;font-size:12px}.ok{color:#2a7a3f}.open{color:#9a6b00}
table{border-collapse:collapse;width:100%;background:#fff;font-size:12px;margin-top:10px}
th,td{border-bottom:1px solid #eceef1;padding:7px 8px;text-align:left;vertical-align:top}th{background:#f3f4f6}
code{font-size:11px;color:#5b6068}
@media (prefers-reduced-motion:reduce){.card{transition:none}}
</style></head><body>
<header><h1>Workouts: Tableau challenges, rebuilt in DERPYBase Studio</h1>
<p>{{WCOUNT}} public <a href="https://workout-wednesday.com/">Workout Wednesday</a> Tableau challenges, each rebuilt from its own data by one of three AI families. Many of these challenges exist because Tableau needs a workaround (level-of-detail gymnastics, dual axes, densification tables, sort hacks). Each workaround here gets a fix in Studio's layer, written as rows where possible.</p>
<p><b>{{N}} of {{ALL}}</b> listed workarounds have a fix row so far. Every challenge author is credited on their card and on the page.</p></header>
<main><div class="grid">{{CARDS}}</div>
<h2 style="margin-top:28px">How Tableau did it, how Studio does it</h2>
<table><tr><th>Workout</th><th>Workaround</th><th>In Tableau</th><th>In Studio</th><th>Where</th></tr>{{ROWS}}</table></main>
</body></html>
'''

if __name__ == '__main__':
    main()
