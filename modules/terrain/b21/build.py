"""Rebuild the offline B21 replay from terrain receipts."""
import csv
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE.parent / 'rows'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def coverage(clips):
    by_track = {}
    for c in clips:
        if c['mute'] == '0':
            start = int(c['bar'])
            by_track.setdefault(c['track'], set()).update(range(start, start + int(c['bars'])))
    return by_track


def panel(name, bars, tracks):
    groups = []
    for bar in sorted(bars):
        active = tuple(t for t in tracks if bar in tracks[t])
        if groups and groups[-1][1] == bar - 1 and groups[-1][2] == active:
            groups[-1][1] = bar
        else:
            groups.append([bar, bar, active])
    body = ''.join(f'<tr><th>{a if a == b else f"{a}–{b}"}</th><td>{escape(", ".join(ts))}</td></tr>'
                   for a, b, ts in groups)
    return (f'<h3>{escape(name)} · {len(bars)} bars</h3>'
            f'<table><tr><th>Bars</th><th>Tracks with clips</th></tr>{body}</table>')


def build():
    nodes = {r['id']: r for r in read(ROWS/'nodes.csv')}
    walks = {r['node']: r for r in read(ROWS/'walks.csv')}
    finds = read(ROWS/'finds.csv')
    gem, = [r for r in read(ROWS/'gems.csv') if r['node'] == 'g.13']
    costs = [['Route', 'Walks', 'Finds', 'Late', 'Crossings']]
    trails = ''
    for route in read(HERE/'routes.csv'):
        ids = [route[k] for k in ('first', 'second', 'third')]
        assert len(set(ids)) == 3
        hits = [f for f in finds if f['node'] in ids]
        costs.append([route['route'], len(ids), len(hits), sum(f['late']=='yes' for f in hits),
                      sum(nodes[i]['move']=='cross' for i in ids)])
        trails += f"<details><summary>{escape(route['route'])} · {' → '.join(ids)}</summary>"
        for i in ids:
            n, w = nodes[i], walks[i]
            trails += (f"<p><b>{n['parent']} → {i} · {escape(n['move'])} · seal {w['seal_rows']}</b>"
                       f"<br>{escape(n['ask'])}</p><ul>")
            for f in hits:
                if f['node'] == i:
                    trails += f"<li>{escape(f['kind'])} · {escape(f['said'])}</li>"
            trails += '</ul>'
        trails += '</details>'
    with (HERE/'cost.csv').open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(costs)
    table = ''.join('<tr>'+''.join(f'<{tag}>{escape(str(x))}</{tag}>' for x in row)+'</tr>'
                    for j, row in enumerate(costs) for tag in ['td' if j else 'th'])
    tracks = coverage(read(HERE.parent/'runs/g.13/state/clips.csv'))
    all_bars = set.union(*tracks.values())
    choices = rules = panels = ''
    for j, (name, bars) in enumerate([('All', all_bars), *tracks.items()]):
        checked = 'checked' if j == 0 else ''
        choices += (f'<input type="radio" name="track" id="t{j}" {checked}>'
                    f'<label for="t{j}">{escape(name)}</label> ')
        rules += f'#t{j}:checked ~ #p{j}{{display:block}}\n'
        gaps = all_bars - bars
        extra = ('<details><summary>Where does this track drop out?</summary>'+
                 panel('Without '+name, gaps, tracks)+'</details>') if gaps else ''
        panels += f'<section id="p{j}">{panel(name, bars, tracks)}{extra}</section>'
    page = (HERE/'template.html').read_text().format(
        ask=escape(nodes['g.13']['ask']), crossing=escape(gem['from']), reuse=escape(gem['reuses']),
        table=table, trails=trails, choices=choices, panels=panels, rules=rules)
    (HERE/'replay.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    build()
