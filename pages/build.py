"""Draw the short pages' shared parts from rows.

Reads pages/rows/pages.csv (the menu), things.csv (every part, listed once) and
members.csv (which page shows which part; a part may sit on several pages). Writes:

- the top-bar menu between <!-- menu:start --> and <!-- menu:end --> in README.md and every page;
- each page's parts table between <!-- parts:start --> and <!-- parts:end -->;
- pages/diagrams/*.svg: the approach diagrams, from pages/diagrams/rows (see draw.py);
- pages/module-map.svg: the core and the parts built on it as columns, every part as a row,
  and a line through each part that sits in more than one, so the overlap is the picture.

  python pages/build.py           # rewrite the blocks and the map
  python pages/build.py --check   # exit 1 if anything is stale or a row is wrong

Standard library only. Text between the markers is generated: change the rows, not the page.
"""
import csv
import os
import posixpath
import re
import sys
from html import escape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'diagrams'))
import draw as diagrams  # noqa: E402  the approach diagrams, drawn from pages/diagrams/rows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROWS = os.path.join(ROOT, 'pages', 'rows')
MAP = 'pages/module-map.svg'
MAP_COLUMNS = ('core', 'offering')


def read(name, root=ROOT):
    with open(os.path.join(root, 'pages', 'rows', name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def load(root=ROOT):
    pages = sorted(read('pages.csv', root), key=lambda r: int(r['order']))
    things = read('things.csv', root)
    members = read('members.csv', root)
    return pages, things, members


def rel(src, dst):
    """Link from the file at src to the path dst, both relative to the repository root."""
    trail = '/' if dst.endswith('/') else ''
    out = posixpath.relpath(dst.split('#')[0].rstrip('/') or '.', posixpath.dirname(src) or '.')
    anchor = '#' + dst.split('#', 1)[1] if '#' in dst else ''
    return out + trail + anchor


def menu(pages, here):
    """A header-only table: GitHub draws it as a bar of tabs. The page you're on is bold, not a link."""
    cells = []
    for p in pages:
        if p['path'] == here:
            cells.append(f"**{p['label']}**")
        else:
            cells.append(f"[{p['label']}]({rel(here, p['path'])})")
    return '| ' + ' | '.join(cells) + ' |\n|' + '|'.join(':-:' for _ in cells) + '|'


def parts_table(pages, things, members, page):
    by_id = {t['id']: t for t in things}
    label = {p['id']: p for p in pages}
    homes = {}
    for m in members:
        homes.setdefault(m['thing'], []).append(m['page'])
    lines = ['| Part | What it does | Also in |', '|---|---|---|']
    for m in members:
        if m['page'] != page['id']:
            continue
        t = by_id[m['thing']]
        also = [label[o] for o in homes[t['id']] if o != page['id'] and label[o]['kind'] in MAP_COLUMNS]
        also_txt = ', '.join(f"[{o['label']}]({rel(page['path'], o['path'])})" for o in also)
        lines.append(f"| [{t['title']}]({rel(page['path'], t['path'])}) | {t['one_line']} | {also_txt} |")
    return '\n'.join(lines)


def replace_block(text, name, body):
    pat = re.compile(rf'(<!-- {name}:start -->\n)(.*?)(<!-- {name}:end -->)', re.S)
    if not pat.search(text):
        raise ValueError(f'no {name} block')
    note = '<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don\'t edit this block. -->\n'
    return pat.sub(lambda m: m.group(1) + note + body + '\n' + m.group(3), text, count=1)


def module_map(pages, things, members):
    cols = [p for p in pages if p['kind'] in MAP_COLUMNS]
    col_ids = [c['id'] for c in cols]
    homes = {}
    for m in members:
        if m['page'] in col_ids:
            homes.setdefault(m['thing'], set()).add(m['page'])
    # rows: grouped by the first column they appear in, then by how many columns they span
    order = [t for t in things if t['id'] in homes]
    order.sort(key=lambda t: (min(col_ids.index(c) for c in homes[t['id']]), -len(homes[t['id']])))
    left, top, cw, rh = 250, 92, 92, 22
    w = left + cw * len(cols) + 24
    h = top + rh * len(order) + 36
    shared = sum(1 for t in order if len(homes[t['id']]) > 1)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
           f'aria-labelledby="t d" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
           '<title id="t">DERPYBase: the core, Brain Carnival, Derpish, Studio and Enterprise, drawn from rows</title>',
           f'<desc id="d">{len(order)} parts as rows, {len(cols)} columns. {shared} parts sit in more than one '
           'column; a line joins their dots. Drawn from pages/rows by pages/build.py.</desc>',
           '<style>',
           ':root{--bg:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e6e6e6;--dot:#191919;--shared:#257de0}',
           '@media (prefers-color-scheme: dark){:root{--bg:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#333333;--dot:#efefef;--shared:#338ced}}',
           '.bg{fill:var(--bg)} .ink{fill:var(--ink)} .ink2{fill:var(--ink2)} .grid{stroke:var(--grid);stroke-width:1}',
           '.dot{fill:var(--dot)} .sh{fill:var(--shared)} .link{stroke:var(--shared);stroke-width:2;stroke-linecap:round}',
           '.col{opacity:0;animation:pop .5s cubic-bezier(.2,.8,.2,1) forwards}',
           '.link{stroke-dasharray:1000;stroke-dashoffset:1000;animation:draw 1.2s ease-out forwards}',
           '@keyframes pop{to{opacity:1}} @keyframes draw{to{stroke-dashoffset:0}}',
           '@media (prefers-reduced-motion: reduce){.col,.link{animation:none;opacity:1;stroke-dashoffset:0}}',
           '</style>',
           f'<rect class="bg" width="{w}" height="{h}" rx="10"/>',
           f'<text class="ink" x="16" y="28" font-size="17" font-weight="600">One store, many doorways</text>',
           f'<text class="ink2" x="16" y="48" font-size="12">Each part lives once. Blue: a part that sits in more than one part ({shared} of {len(order)}).</text>']
    for i, c in enumerate(cols):
        x = left + cw * i + cw / 2
        out.append(f'<text class="ink" x="{x}" y="{top - 14}" font-size="12" font-weight="600" text-anchor="middle">{escape(c["label"])}</text>')
        out.append(f'<line class="grid" x1="{x}" y1="{top - 6}" x2="{x}" y2="{top + rh * len(order) - 6}"/>')
    for j, t in enumerate(order):
        y = top + rh * j + 6
        out.append(f'<line class="grid" x1="16" y1="{y + 11}" x2="{w - 16}" y2="{y + 11}"/>')
        out.append(f'<text class="ink" x="16" y="{y + 4}" font-size="12">{escape(t["title"])}</text>')
        hs = sorted(col_ids.index(c) for c in homes[t['id']])
        many = len(hs) > 1
        if many:
            x1, x2 = left + cw * hs[0] + cw / 2, left + cw * hs[-1] + cw / 2
            out.append(f'<line class="link" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" style="animation-delay:{1.4 + j * .03:.2f}s"/>')
        for i in hs:
            x = left + cw * i + cw / 2
            names = ', '.join(cols[k]['label'] for k in hs)
            out.append(f'<circle class="col {"sh" if many else "dot"}" cx="{x}" cy="{y}" r="5" '
                       f'style="animation-delay:{i * .2 + j * .015:.2f}s"><title>{escape(t["title"])}: {escape(names)}</title></circle>')
    out.append(f'<text class="ink2" x="16" y="{h - 18}" font-size="11">Drawn from pages/rows/members.csv by pages/build.py. Lines: pieces shared across parts.</text>')
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def problems(pages, things, members, root=ROOT):
    """Row checks: every name resolves, every part is placed, every module is a part."""
    out = []
    page_ids = {p['id'] for p in pages}
    thing_ids = [t['id'] for t in things]
    if len(set(thing_ids)) != len(thing_ids):
        out.append('a part is listed twice in things.csv (each part lives once)')
    seen = set()
    for m in members:
        key = (m['page'], m['thing'])
        if key in seen:
            out.append(f'members.csv repeats {key}')
        seen.add(key)
        if m['page'] not in page_ids:
            out.append(f'members.csv names an unknown page: {m["page"]}')
        if m['thing'] not in thing_ids:
            out.append(f'members.csv names an unknown part: {m["thing"]}')
    placed = {m['thing'] for m in members if m['page'] in {p['id'] for p in pages if p['kind'] in MAP_COLUMNS}}
    for t in things:
        path = t['path'].partition('#')[0]
        if not path.strip():
            out.append(f'{t["id"]}: empty path')
        elif not os.path.exists(os.path.join(root, path)):
            out.append(f'{t["id"]}: path not found: {t["path"]}')
        if t['id'] not in placed and t['id'] not in {m['thing'] for m in members}:
            out.append(f'{t["id"]} sits on no page')
    for p in pages:
        if not os.path.exists(os.path.join(root, p['path'])):
            out.append(f'page not found: {p["path"]}')
    mods = os.path.join(root, 'modules')
    paths = {t['path'].split('#')[0].rstrip('/') for t in things}
    for d in sorted(os.listdir(mods)) if os.path.isdir(mods) else []:
        if os.path.isfile(os.path.join(mods, d, 'module.csv')):
            if not any(p == f'modules/{d}' or p.startswith(f'modules/{d}/') for p in paths):
                out.append(f'module {d} has no row in pages/rows/things.csv: place it on a page')
    return out


def render(root=ROOT):
    """Return {path: new text} for every generated file."""
    pages, things, members = load(root)
    files = {}
    files.update(diagrams.tiles(root)[0])
    for p in pages:
        path = os.path.join(root, p['path'])
        with open(path, encoding='utf-8') as f:
            text = f.read()
        text = replace_block(text, 'menu', menu(pages, p['path']))
        if p['kind'] != 'home':
            text = replace_block(text, 'parts', parts_table(pages, things, members, p))
        if '<!-- map:start -->' in text:
            base = '../' * p['path'].count('/')
            text = replace_block(text, 'map', diagrams.tiles(root, base=base)[1])
        files[p['path']] = text
    files[MAP] = module_map(pages, things, members)
    files.update(diagrams.render(root)[0])
    return files


def main(argv):
    pages, things, members = load()
    bad = problems(pages, things, members) + diagrams.render(ROOT)[1]
    if bad:
        for b in bad:
            print('ROW:', b)
        return 1
    files = render()
    stale = []
    for path, text in files.items():
        full = os.path.join(ROOT, path)
        old = open(full, encoding='utf-8').read() if os.path.exists(full) else None
        if old != text:
            stale.append(path)
            if '--check' not in argv:
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(text)
    if '--check' in argv:
        for s in stale:
            print('STALE:', s, '(run python pages/build.py)')
        return 1 if bad or stale else 0
    print(f'{len(files)} files drawn, {len(stale)} changed; {len(bad)} row problems')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
