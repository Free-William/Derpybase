# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Draw the approach diagrams from rows: pages/diagrams/rows/*.csv -> pages/diagrams/<id>.svg.

Each diagram is four kinds of row: diagrams.csv (title and the full text description), nodes.csv (a box on a grid:
col, row and span in grid units, an optional group, a kind and the step it appears at), groups.csv (a labelled
container drawn around its nodes) and edges.csv (from, to, an optional label, a step, and a route: down, up or loop). A node's optional link names a part in
pages/rows/things.csv; the box then links to it (links fire where the SVG is opened itself or inlined, not inside a
README's <img>).
A label's "|" starts a second, quieter line. Nothing is laid out by hand: change the rows and run pages/build.py.

The pictures are flowcharts in one quiet style: rounded boxes, thin arrows, light and dark from the reader's own
setting. They build in step order, then dots run along the arrows; with reduced motion they are simply drawn.
Standard library only. Called by pages/build.py, so `pages/build.py --check` also checks these.
"""
import csv
import os
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
CW, RH, NH, PAD, TOP = 100, 110, 60, 24, 64
STEP = 0.45  # seconds between build steps


def _read(root, name):
    with open(os.path.join(root, 'pages', 'diagrams', 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load(root):
    return {n: _read(root, n + '.csv') for n in ('diagrams', 'nodes', 'groups', 'edges', 'tiles')}


def problems(rows):
    out = []
    ids = {d['id'] for d in rows['diagrams']}
    nodes = {(n['diagram'], n['id']) for n in rows['nodes']}
    groups = {(g['diagram'], g['id']) for g in rows['groups']}
    for n in rows['nodes']:
        if n['diagram'] not in ids: out.append(f'node {n["id"]}: unknown diagram {n["diagram"]}')
        if n['group'] and (n['diagram'], n['group']) not in groups: out.append(f'node {n["id"]}: unknown group {n["group"]}')
        if n['kind'] not in ('node', 'value', 'gate', 'store'): out.append(f'node {n["id"]}: unknown kind {n["kind"]}')
    for e in rows['edges']:
        for end in ('from', 'to'):
            if (e['diagram'], e[end]) not in nodes: out.append(f'edge {e["from"]}->{e["to"]}: unknown node {e[end]}')
        if e['route'] not in ('down', 'up', 'loop'): out.append(f'edge {e["from"]}->{e["to"]}: unknown route {e["route"]}')
    for d in ids:
        if not any(n['diagram'] == d for n in rows['nodes']): out.append(f'diagram {d} has no nodes')
    occupied, placed = {}, {}
    tiled = {'map'}
    for line, tile in enumerate(rows['tiles'], 2):
        d, node = tile['diagram'], tile['node']
        tiled.add(d)
        label = f'tiles.csv row {line} ({d}/{node})'
        if (d, node) not in nodes:
            out.append(f'{label}: unknown node')
        if (d, node) in placed:
            out.append(f'{label}: repeats {placed[d, node]}')
        placed[d, node] = label
        try:
            y, x = int(tile['line']), int(tile['slot'])
        except (TypeError, ValueError):
            y = x = -1
        if min(y, x) < 0:
            out.append(f'{label}: line and slot must be nonnegative integers')
            continue
        if (d, y, x) in occupied:
            out.append(f'{label}: shares ({y}, {x}) with {occupied[d, y, x]}')
        occupied[d, y, x] = label
    for n in rows['nodes']:
        key = n['diagram'], n['id']
        if key[0] in tiled and n.get('link') and key not in placed:
            out.append(f'tiles.csv: missing placement for {key[0]}/{key[1]}')
    return out


STYLE = '''<style>
:root{--bg:#ffffff;--ink:#191919;--ink2:#5f5f5f;--box:#f4f4f4;--edge:#c9c9c9;--grp:#fafafa;--grpline:#e2e2e2;--line:#8a8a8a;--blue:#257de0;--amber:#b77900}
@media (prefers-color-scheme: dark){:root{--bg:#141414;--ink:#efefef;--ink2:#a3a3a3;--box:#1f1f1f;--edge:#3a3a3a;--grp:#262626;--grpline:#363636;--line:#b5b5b5;--blue:#4d9bf0;--amber:#e0a52a}}
.bg{fill:var(--bg)} .t{fill:var(--ink);font-weight:600} .s{fill:var(--ink2)} .title{fill:var(--ink);font-weight:650}
.box{fill:var(--box);stroke:var(--edge);stroke-width:1.2} .value{stroke:var(--blue);stroke-width:1.6} .store{stroke:var(--blue);stroke-width:2.4}
.gate{stroke:var(--amber);stroke-width:1.8;stroke-dasharray:6 4} .grp{fill:var(--grp);stroke:var(--grpline);stroke-width:1} .gl{fill:var(--ink2);font-weight:600}
.wire{fill:none;stroke:var(--line);stroke-width:1.4} .head{fill:var(--line)} .pill{fill:var(--box);stroke:var(--edge)} .pt{fill:var(--ink);font-weight:600}
.dot{fill:var(--blue)}
.in{opacity:0;animation:pop .5s cubic-bezier(.2,.8,.2,1) forwards}
.draw{stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:draw .7s ease-out forwards}
.dot{offset-rotate:0deg;opacity:0;animation:run 2.4s ease-in-out infinite}
@keyframes pop{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes run{0%{offset-distance:0%;opacity:0}12%{opacity:1}88%{opacity:1}100%{offset-distance:100%;opacity:0}}
@media (prefers-reduced-motion: reduce){.in,.draw{animation:none;opacity:1;stroke-dashoffset:0}.dot{display:none}}
</style>'''


def _box(n, top=TOP):
    x = PAD + float(n['col']) * CW
    y = top + float(n['row']) * RH
    return x, y, float(n['span']) * CW - 16, NH


def _path_len(pts):
    return sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:]))


def _d(pts, r=8):
    """An orthogonal polyline with rounded corners."""
    out = [f'M{pts[0][0]:.1f},{pts[0][1]:.1f}']
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        k = min(r, (abs(x1 - x0) + abs(y1 - y0)) / 2, (abs(x2 - x1) + abs(y2 - y1)) / 2)
        ax = x1 - k * ((x1 > x0) - (x1 < x0)); ay = y1 - k * ((y1 > y0) - (y1 < y0))
        bx = x1 + k * ((x2 > x1) - (x2 < x1)); by = y1 + k * ((y2 > y1) - (y2 < y1))
        out.append(f'L{ax:.1f},{ay:.1f} Q{x1:.1f},{y1:.1f} {bx:.1f},{by:.1f}')
    out.append(f'L{pts[-1][0]:.1f},{pts[-1][1]:.1f}')
    return ' '.join(out)


REPO = 'https://github.com/Free-William/Derpybase/'


def part_links(root):
    """Each part's address, from pages/rows/things.csv, as an absolute link (it must work from the Pages site too)."""
    with open(os.path.join(root, 'pages', 'rows', 'things.csv'), newline='', encoding='utf-8') as f:
        links = {}
        for part in csv.DictReader(f):
            path = part['path'].partition('#')[0]
            route = 'tree' if os.path.isdir(os.path.join(root, path)) else 'blob'
            links[part['id']] = REPO + route + '/master/' + part['path']
        return links


def draw(d, rows, links=None):
    links = links or {}
    nodes = [n for n in rows['nodes'] if n['diagram'] == d['id']]
    edges = [e for e in rows['edges'] if e['diagram'] == d['id']]
    groups = [g for g in rows['groups'] if g['diagram'] == d['id']]
    top = TOP + (34 if groups else 0)  # room for the title above a group's label
    box = {n['id']: _box(n, top) for n in nodes}
    # spread several arrows across one side of a box, ordered by where their other end sits
    outs, ins = {}, {}
    for e in edges:
        if e['route'] != 'loop':
            outs.setdefault((e['route'], e['from']), []).append(e); ins.setdefault((e['route'], e['to']), []).append(e)
    cx = lambda i: box[i][0] + box[i][2] / 2
    port = {}
    for side, table, other in (('out', outs, 'to'), ('in', ins, 'from')):
        for (_, nid), es in table.items():
            es.sort(key=lambda e: cx(e[other]))
            x, _, w, _ = box[nid]
            for k, e in enumerate(es):
                port[(side, id(e))] = x + w * (k + 1) / (len(es) + 1) if len(es) > 1 else x + w / 2
    right = max(x + w for x, y, w, h in box.values())
    loops = any(e['route'] == 'loop' for e in edges)
    loop_w = max([8 + 7.2 * len(e['label']) for e in edges if e['route'] == 'loop'] + [0])
    W = int(right + PAD + (20 + loop_w + 8 if loops else 0))
    gpad = 14
    gbox = {}
    for g in groups:
        mem = [box[n['id']] for n in nodes if n['group'] == g['id']]
        x0 = min(b[0] for b in mem) - gpad; y0 = min(b[1] for b in mem) - gpad - 24
        x1 = max(b[0] + b[2] for b in mem) + gpad; y1 = max(b[1] + b[3] for b in mem) + gpad
        gbox[g['id']] = (x0, y0, x1 - x0, y1 - y0)
    H = int(max([y + h for x, y, w, h in box.values()] + [b[1] + b[3] for b in gbox.values()]) + PAD + 6)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           'aria-labelledby="t d" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
           f'<title id="t">{escape(d["title"])}</title>', f'<desc id="d">{escape(d["desc"])}</desc>', STYLE,
           f'<rect class="bg" width="{W}" height="{H}" rx="12"/>',
           f'<text class="title" x="{PAD}" y="34" font-size="16">{escape(d["title"])}</text>']
    for g in groups:
        x, y, w, h = gbox[g['id']]
        out.append(f'<g class="in" style="animation-delay:0s"><rect class="grp" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10"/>'
                   f'<text class="gl" x="{x + 12:.1f}" y="{y + 18:.1f}" font-size="12">{escape(g["label"])}</text></g>')
    wires, pills, dots = [], [], []
    for e in edges:
        sx, sy, sw, sh = box[e['from']]
        tx, ty, tw, th = box[e['to']]
        if e['route'] == 'loop':
            xr = right + 20 + loop_w / 2
            pts = [(sx + sw, sy + sh / 2), (xr, sy + sh / 2), (xr, ty + th / 2), (tx + tw + 9, ty + th / 2)]
            head = (tx + tw, ty + th / 2, 'left')
            lab = (xr, (sy + ty + th) / 2)
        else:
            up = e['route'] == 'up'
            x0 = port[('out', id(e))]; x1 = port[('in', id(e))]
            sgn = -1 if up else 1
            y0 = sy if up else sy + sh
            yt = ty + th if up else ty
            y1 = yt - 9 * sgn
            gap = abs(yt - y0)
            if e['label']:
                same = [o for o in outs[(e['route'], e['from'])] if o['label']]
                ly = y0 + sgn * (gap * 0.30 + same.index(e) * 30)
                turn = ly + sgn * min(24, abs(y1 - ly) - 10)
                lab = (x0, ly)
            else:
                turn = y0 + sgn * min(24, gap / 2)
                lab = None
            pts = [(x0, y0), (x1, y1)] if abs(x0 - x1) < 1 else [(x0, y0), (x0, turn), (x1, turn), (x1, y1)]
            head = (x1, yt, 'up' if up else 'down')
        L = _path_len(pts)
        delay = float(e['step']) * STEP - 0.15
        dpath = _d(pts)
        hx, hy, way = head
        tri = {'down': f'{hx - 5},{hy - 9} {hx + 5},{hy - 9} {hx},{hy}', 'up': f'{hx - 5},{hy + 9} {hx + 5},{hy + 9} {hx},{hy}',
               'left': f'{hx + 9},{hy - 5} {hx + 9},{hy + 5} {hx},{hy}'}[way]
        wires.append(f'<path class="wire draw" d="{dpath}" style="--len:{L:.0f};animation-delay:{delay:.2f}s"/>'
                     f'<polygon class="head in" points="{tri}" style="animation-delay:{delay + .55:.2f}s"/>')
        last = max(float(x['step']) for x in edges) * STEP + 1.2
        dots.append(f'<circle class="dot" r="3.2" style="offset-path:path(\'{dpath}\');animation-delay:{last + len(dots) * .22:.2f}s"/>')
        if e['label'] and lab:
            tw_ = 8 + 7.2 * len(e['label'])
            pills.append(f'<g class="in" style="animation-delay:{delay + .3:.2f}s"><rect class="pill" x="{lab[0] - tw_ / 2:.1f}" y="{lab[1] - 12:.1f}" '
                         f'width="{tw_:.1f}" height="24" rx="12"/><text class="pt" x="{lab[0]:.1f}" y="{lab[1] + 4.5:.1f}" '
                         f'font-size="12" text-anchor="middle">{escape(e["label"])}</text></g>')
    out += wires
    for n in nodes:
        x, y, w, h = box[n['id']]
        kind = '' if n['kind'] == 'node' else ' ' + n['kind']
        lines = n['label'].split('|')
        txt = (f'<text class="t" x="{x + w / 2:.1f}" y="{y + h / 2 + 5:.1f}" font-size="14" text-anchor="middle">{escape(lines[0])}</text>'
               if len(lines) == 1 else
               f'<text class="t" x="{x + w / 2:.1f}" y="{y + 25:.1f}" font-size="14" text-anchor="middle">{escape(lines[0])}</text>'
               f'<text class="s" x="{x + w / 2:.1f}" y="{y + 44:.1f}" font-size="12" text-anchor="middle">{escape(lines[1])}</text>')
        g = (f'<g class="in" style="animation-delay:{float(n["step"]) * STEP:.2f}s"><rect class="box{kind}" x="{x:.1f}" y="{y:.1f}" '
             f'width="{w:.1f}" height="{h}" rx="12"/>{txt}</g>')
        url = links.get(n.get('link') or '')
        out.append(f'<a href="{escape(url)}" target="_top"><title>{escape(lines[0])}: open it</title>{g}</a>' if url else g)
    out += pills + dots
    out.append(f'<text class="s" x="{W - PAD}" y="{H - 8}" font-size="10" text-anchor="end">Drawn from pages/diagrams/rows</text>')
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def render(root):
    rows = load(root)
    links = part_links(root)
    bad = problems(rows) + [f'node {n["id"]}: link {n["link"]} is not a part in pages/rows/things.csv'
                            for n in rows['nodes'] if n.get('link') and n['link'] not in links]
    return {f'pages/diagrams/{d["id"]}.svg': draw(d, rows, links) for d in rows['diagrams']}, bad


# ---- The clickable form: a README can't follow links inside an <img>, so each box of a diagram becomes its own
# small linked image, laid on the grid that rows/tiles.csv gives (line, slot), with a strip image between lines that
# carries the arrows. GitHub keeps <a><img></a>, so every tile opens its part. Same style as the big picture.
SW, TH, STRIP = 132, 66, 54


def _tile(n, group):
    lines = n['label'].split('|')
    sub = (f'<text class="s" x="{SW / 2}" y="{TH - 13}" font-size="10" text-anchor="middle">{escape(lines[1])}</text>'
           if len(lines) > 1 else '')
    kind = '' if n['kind'] == 'node' else ' ' + n['kind']
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SW} {TH}" width="{SW}" height="{TH}" role="img" '
            f'aria-label="{escape(lines[0])}" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<title>{escape(group)}: {escape(" — ".join(lines))}</title>{STYLE}'
            f'<rect class="box{kind}" x="3" y="3" width="{SW - 6}" height="{TH - 6}" rx="10"/>'
            f'<text class="gl" x="{SW / 2}" y="17" font-size="9" text-anchor="middle">{escape(group.upper())}</text>'
            f'<text class="t" x="{SW / 2}" y="{TH / 2 + 5}" font-size="12.5" text-anchor="middle">{escape(lines[0])}</text>{sub}</svg>\n')


def _blank():
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SW} {TH}" width="{SW}" height="{TH}" role="presentation"></svg>\n')


def _strip(slots, links_between):
    """Arrows between two lines of tiles: (from_slot, to_slot, label, up)."""
    W = SW * slots
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {STRIP}" width="{W}" height="{STRIP}" role="presentation" '
           'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">', STYLE]
    for a, b, label, up in links_between:
        xa, xb = SW * a + SW / 2 + (6 if a == b and not up else 0), SW * b + SW / 2
        if up:
            pts = [(xa, STRIP), (xa, STRIP / 2), (xb, STRIP / 2), (xb, 9)]
            tri = f'{xb - 5},9 {xb + 5},9 {xb},0'
        else:
            pts = [(xa, 0), (xa, STRIP / 2), (xb, STRIP / 2), (xb, STRIP - 9)]
            tri = f'{xb - 5},{STRIP - 9} {xb + 5},{STRIP - 9} {xb},{STRIP}'
        if abs(xa - xb) < 1:
            pts = [pts[0], pts[-1]]
        L = _path_len(pts)
        out.append(f'<path class="wire draw" d="{_d(pts)}" style="--len:{L:.0f}"/><polygon class="head" points="{tri}"/>')
        if label:
            tw = 8 + 6.4 * len(label)
            ly = STRIP / 2 + (10 if up else -10)
            out.append(f'<rect class="pill" x="{xa - tw / 2:.1f}" y="{ly - 10:.1f}" width="{tw:.1f}" height="20" rx="10"/>'
                       f'<text class="pt" x="{xa:.1f}" y="{ly + 4:.1f}" font-size="10.5" text-anchor="middle">{escape(label)}</text>')
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def tiles(root, diagram='map', base=''):
    """Return ({path: svg}, html) for the clickable tile form of one diagram. base prefixes image paths in the html."""
    rows = load(root)
    bad = problems(rows)
    if bad:
        raise ValueError('\n'.join(bad))
    place = [t for t in rows['tiles'] if t['diagram'] == diagram]
    with open(os.path.join(root, 'pages', 'rows', 'things.csv'), newline='', encoding='utf-8') as f:
        paths = {t['id']: t['path'] for t in csv.DictReader(f)}
    nodes = {n['id']: n for n in rows['nodes'] if n['diagram'] == diagram}
    gname = {g['id']: g['label'].split(':')[0] for g in rows['groups'] if g['diagram'] == diagram}
    at = {t['node']: (int(t['line']), int(t['slot'])) for t in place}
    nlines = max(l for l, s in at.values()) + 1
    slots = max(s for l, s in at.values()) + 1
    files = {f'pages/diagrams/tiles/{diagram}-blank.svg': _blank()}
    html = []
    for line in range(nlines):
        cells = []
        for slot in range(slots):
            nid = next((k for k, v in at.items() if v == (line, slot)), None)
            if nid is None:
                cells.append(f'<img src="{base}pages/diagrams/tiles/{diagram}-blank.svg" width="{SW}" height="{TH}" alt="">')
                continue
            n = nodes[nid]
            files[f'pages/diagrams/tiles/{diagram}-{nid}.svg'] = _tile(n, gname.get(n['group'], ''))
            alt = n['label'].replace('|', ': ')
            img = f'<img src="{base}pages/diagrams/tiles/{diagram}-{nid}.svg" width="{SW}" height="{TH}" alt="{escape(alt)}" title="{escape(alt)}">'
            cells.append(f'<a href="{base}{paths[n["link"]]}">{img}</a>' if n.get('link') in paths else img)
        html.append(''.join(cells))
        if line < nlines - 1:
            between = []
            for e in rows['edges']:
                if e['diagram'] != diagram or e['from'] not in at or e['to'] not in at: continue
                (lf, sf), (lt, st) = at[e['from']], at[e['to']]
                if {lf, lt} == {line, line + 1}:
                    between.append((sf, st, e['label'], lf > lt))
            name = f'pages/diagrams/tiles/{diagram}-strip-{line}.svg'
            files[name] = _strip(slots, between)
            html.append(f'<img src="{base}{name}" width="{SW * slots}" height="{STRIP}" alt="">')
    return files, '<p align="center">\n' + '<br>\n'.join(html) + '\n</p>'
