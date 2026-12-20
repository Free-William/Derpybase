# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The features gallery, drawn from rows.

features.csv has one row per feature. This script, using only the standard library and ffmpeg:
  1. makes a small looping thumbnail per feature in thumbs/ (192x120),
  2. writes the gallery here: README.md, a light index of every feature (thumbnail, what it shows, which of our tools
     builds it), and one page per area (studio.md, pipeline.md, ...) with each feature's full clip and explanation, so
     opening the gallery from GitHub loads thumbnails, not every clip at once,
  3. rewrites the front README's block between <!-- gallery:start --> and <!-- gallery:end -->: a dense grid of
     thumbnails with no captions, sized so the whole grid stays under half a desktop screen. Up to README_MAX features
     it shows every one; past that it shows only the rows marked best, and the gallery page keeps them all.

    python3 docs/gallery/build_gallery.py            # make missing thumbnails, write both pages
    python3 docs/gallery/build_gallery.py --thumbs   # remake every thumbnail too (or --thumbs ID ...)
    python3 docs/gallery/build_gallery.py --check    # change nothing; exit 1 if anything is missing or stale

Adding a feature is one CSV row and a rerun. Every feature is an animation: a still is refused. built_with says which
tool builds the picture (a Studio tab, the Flows tab, the hybrids bench, a page drawn from rows), so a reader can see it
comes from the product, and an illustration is named as one. thumb_focus is "x,y,zoom": the point to centre on, as fractions of the
frame, and how far to zoom in from the largest 16:10 crop. thumb_start and thumb_seconds pick the loop.
"""
import csv, os, re, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CSV = os.path.join(HERE, 'features.csv')
PAGE = os.path.join(HERE, 'README.md')
FRONT = os.path.join(ROOT, 'README.md')
REPO = 'https://github.com/Free-William/Derpybase'

AREAS = [
    ('Studio', 'The semantic layer and the dashboards, charts and views drawn on it.'),
    ('BI tools', 'Power BI and Tableau: what Studio exports, and modules that work on the Tableau you already run.'),
    ('Pipeline', 'From a dropped file to the gate, and the decisions that release what it held.'),
    ('Architecture', 'One tall table, told several ways, and the shapes it turns into.'),
    ('Modules', 'Starters and modules: doorways in, and where DERPYBase runs.'),
    ('Team & AI', 'How the assistants work, remember and check each other.'),
]
FIELDS = ['id', 'title', 'caption', 'area', 'shows', 'explanation', 'animation', 'kind', 'built_with', 'read_next', 'status',
          'added', 'best', 'thumb_start', 'thumb_seconds', 'thumb_focus']
TW, TH, PER_ROW, SHOW_W = 192, 120, 6, 124      # the gallery page's captioned table
MAX_THUMB = 150_000
AREA_FILE = {'Studio': 'studio.md', 'BI tools': 'bi-tools.md', 'Pipeline': 'pipeline.md', 'Architecture': 'architecture.md',
             'Modules': 'modules.md', 'Team & AI': 'team-and-ai.md'}
# The front page's grid. GitHub draws a README 800 to 830 px wide on a desktop, so 128 px thumbnails with a 4 px gap
# run exactly 6 to a line (788 px, so the lines fill the width and leave no ragged edge) and each line is 86 px
# tall: README_MAX of 24 is 4 full lines, about 345 px, well under half of a 900 px screen. More features than that
# and the front page shows only the rows marked best, so mark 24 (a multiple of 6 keeps the last line full).
FRONT_W, FRONT_H, FRONT_PER_LINE, FRONT_LINE_PX, README_MAX, HALF_SCREEN_PX = 128, 80, 6, 86, 24, 450
START, END = '<!-- gallery:start -->', '<!-- gallery:end -->'


# ---------- rows

def load(path=CSV):
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    problems = validate(rows)
    if problems:
        raise SystemExit('features.csv: ' + '; '.join(problems))
    order = {a: i for i, (a, _) in enumerate(AREAS)}
    return sorted(rows, key=lambda r: order[r['area']])  # stable: CSV order within an area


def validate(rows):
    out, seen, titles = [], set(), set()
    areas = {a for a, _ in AREAS}
    for i, r in enumerate(rows, 2):
        miss = [k for k in FIELDS if k not in r or r[k] is None]
        if miss:
            out.append(f'line {i}: missing {", ".join(miss)}'); continue
        for k in ('id', 'title', 'caption', 'shows', 'explanation', 'animation', 'built_with', 'read_next', 'added'):
            if not r[k].strip():
                out.append(f'line {i} ({r["id"]}): {k} is empty')
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', r['id']):
            out.append(f'line {i}: id {r["id"]!r} is not lowercase-with-hyphens')
        if r['id'] in seen: out.append(f'line {i}: id {r["id"]} is used twice')
        if slug(r['title']) in titles: out.append(f'line {i}: title {r["title"]!r} gives the same anchor as another')
        seen.add(r['id']); titles.add(slug(r['title']))
        if r['area'] not in areas: out.append(f'line {i} ({r["id"]}): unknown area {r["area"]!r}')
        if r['kind'] != 'animation' or not r['animation'].endswith('.gif'):
            out.append(f'line {i} ({r["id"]}): every feature is an animated GIF; a still is not accepted')
        if r['best'] not in ('y', ''): out.append(f'line {i} ({r["id"]}): best must be y or empty')
        if r['status'] != 'on master' and not re.fullmatch(r'in review, PR \d+', r['status']):
            out.append(f'line {i} ({r["id"]}): status must be "on master" or "in review, PR N"')
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', r['added']): out.append(f'line {i} ({r["id"]}): added is not a date')
        if len(r['caption']) > 24: out.append(f'line {i} ({r["id"]}): caption is over 24 characters, so it would wrap')
        if not re.fullmatch(r'[0-9.]+,[0-9.]+,[0-9.]+', r['thumb_focus']):
            out.append(f'line {i} ({r["id"]}): thumb_focus must be x,y,zoom')
    return out


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("slug()", "code/fork/docs/gallery/build_gallery")
def slug(title):
    """GitHub's heading anchor: lowercase, punctuation dropped, spaces to hyphens."""
    return re.sub(r'[^\w\- ]', '', title.strip().lower()).replace(' ', '-')


@_dfork.said("thumb_rel()", "code/fork/docs/gallery/build_gallery")
def thumb_rel(r):
    return f'thumbs/{r["id"]}.gif'


@_dfork.said("clip_href()", "code/fork/docs/gallery/build_gallery")
def clip_href(r):
    """Where a feature's full clip lives, from inside docs/gallery/: its area's page, at its heading."""
    return f'{AREA_FILE[r["area"]]}#{slug(r["title"])}'


def pr_of(r):
    m = re.search(r'PR (\d+)', r['status']); return m and m.group(1)


# ---------- thumbnails

def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                          '-of', 'csv=p=0', path], capture_output=True, text=True, check=True).stdout
    w, h = out.strip().splitlines()[0].split(',')[:2]
    return int(w), int(h)


def crop_box(w, h, focus):
    fx, fy, z = (float(x) for x in focus.split(','))
    if w / h > TW / TH: ch = h; cw = ch * TW / TH
    else: cw = w; ch = cw * TH / TW
    cw, ch = cw / max(z, 1), ch / max(z, 1)
    x = min(max(fx * w - cw / 2, 0), w - cw); y = min(max(fy * h - ch / 2, 0), h - ch)
    return int(cw) & ~1, int(ch) & ~1, int(x), int(y)


def make_thumb(r):
    src = os.path.join(ROOT, r['animation']); dst = os.path.join(HERE, thumb_rel(r))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cw, ch, x, y = crop_box(*probe(src), r['thumb_focus'])
    vf = f'crop={cw}:{ch}:{x}:{y},scale={TW}:{TH}:flags=lanczos'
    start, secs = r['thumb_start'] or '0', r['thumb_seconds'] or '4'
    for fps, colours in ((10, 128), (8, 96), (8, 64), (6, 48), (5, 32)):  # step down until it fits the budget
        pal = (f'fps={fps},{vf},split[a][b];[a]palettegen=max_colors={colours}:stats_mode=diff[p];'
               f'[b][p]paletteuse=dither=none:diff_mode=rectangle')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', start, '-t', secs, '-i', src, '-vf', pal, '-loop', '0', dst],
                       check=True)
        if os.path.getsize(dst) <= MAX_THUMB: break
    return os.path.getsize(dst)


def image_size(path):
    """Width and height from a GIF or PNG header, without decoding."""
    with open(path, 'rb') as f:
        b = f.read(24)
    if b[:6] in (b'GIF87a', b'GIF89a'): return struct.unpack('<HH', b[6:10])
    if b[:8] == b'\x89PNG\r\n\x1a\n': return struct.unpack('>II', b[16:24])
    return None


# ---------- pages

def doc_title(path):
    """The text a 'read more' link shows: a pull request's number, or the first heading of the doc."""
    m = re.match(r'https://github\.com/[^/]+/[^/]+/pull/(\d+)', path)
    if m: return f'PR {m.group(1)}'
    file, _, anchor = path.partition('#')
    title = os.path.basename(file)
    for line in read(os.path.join(ROOT, file)).splitlines():
        if line.startswith('# '): title = line[2:].strip(); break
    if anchor:
        for h in headings(os.path.join(ROOT, file)):
            if slug(h) == anchor: return f'{title}: {h}'
    return title


def headings(path):
    out, fence = [], False
    for line in read(path).splitlines():
        if line.startswith('```'): fence = not fence
        m = not fence and re.match(r'#{1,6} (.+?)\s*#*$', line)
        if m: out.append(re.sub(r'[`*_]|\[([^\]]*)\]\([^)]*\)', lambda x: x.group(1) or '', m.group(1)))
    return out


def anchors(text):
    """Every anchor GitHub makes for a page's headings (a repeated heading gets -1, -2...)."""
    seen, out, fence = {}, set(), False
    for line in text.splitlines():
        if line.startswith('```'): fence = not fence
        m = not fence and re.match(r'#{1,6} (.+?)\s*#*$', line)
        if not m: continue
        s = slug(re.sub(r'[`*_]|\[([^\]]*)\]\([^)]*\)', lambda x: x.group(1) or '', m.group(1)))
        n = seen.get(s, 0); seen[s] = n + 1
        out.add(s if n == 0 else f'{s}-{n}')
    return out


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def link(path, base):
    return path if path.startswith('http') else os.path.relpath(os.path.join(ROOT, path), base).replace(os.sep, '/')


def grid(rows, href, img):
    """The thumbnail table: PER_ROW to a row, every cell the same size, a two-line caption under each."""
    cells = []
    for r in rows:
        under = f'{r["area"]}, preview' if pr_of(r) else r['area']
        cells.append(f'<td align="center" valign="top" width="{100 // PER_ROW}%"><a href="{href(r)}">'
                     f'<img src="{img(r)}" width="{SHOW_W}" height="{SHOW_W * TH // TW}" alt="{esc(r["title"])}"></a>'
                     f'<br><sub><b>{esc(r["caption"])}</b><br>{esc(under)}</sub></td>')
    while len(cells) % PER_ROW: cells.append(f'<td width="{100 // PER_ROW}%"></td>')
    out = ['<table>']
    for i in range(0, len(cells), PER_ROW):
        out += ['<tr>'] + cells[i:i + PER_ROW] + ['</tr>']
    return '\n'.join(out + ['</table>'])


def front_rows(rows):
    """What the front page shows: every feature while they fit in half a screen, then only the best."""
    return rows if len(rows) <= README_MAX else [r for r in rows if r['best'] == 'y'][:README_MAX]


def front_title(r):
    """What a thumbnail says on hover: the feature, and that it is still in review when it is."""
    return f'{r["title"]} (in review, PR {pr_of(r)})' if pr_of(r) else r['title']


def front_height(n):
    return -(-n // FRONT_PER_LINE) * FRONT_LINE_PX


def readme_block(rows):
    shown = front_rows(rows)
    imgs = '\n'.join(f'<a href="docs/gallery/{clip_href(r)}"><img src="docs/gallery/{thumb_rel(r)}" '
                     f'width="{FRONT_W}" height="{FRONT_H}" alt="{esc(front_title(r))}" title="{esc(front_title(r))}"></a>'
                     for r in shown)
    link = '<a href="docs/gallery/README.md">'
    more = (f'{link}Browse the whole gallery: all {len(rows)} features, each with its clip and what it shows &rarr;</a>' if len(shown) == len(rows) else
            f'The best {len(shown)} of {len(rows)}. {link}Browse the whole gallery: all {len(rows)} features, each with its clip and what it shows &rarr;</a>')
    return '\n'.join([
        START,
        '<!-- Drawn from docs/gallery/features.csv by docs/gallery/build_gallery.py. Edit the CSV and rerun; don\'t edit this block. -->',
        '<p align="center">', imgs, '</p>', '',
        f'<p align="center"><b>{more}</b></p>',
        END])


def gallery_page(rows):
    """The index: every feature with its thumbnail, what it shows and which tool builds it. Light enough to open anywhere."""
    by = {a: [r for r in rows if r['area'] == a] for a, _ in AREAS}
    review = [r for r in rows if pr_of(r)]
    L = ['# DERPYBase features gallery', '',
         f'{len(rows)} features, each in a short clip. This page is the index: a thumbnail of every feature, what it shows '
         'and which of our tools builds it. Click a thumbnail or a title for the full clip and the explanation.'
         + ((' 1 of them is in review: its pull request is open, so it is marked here and is on its branch, not `master`.'
             if len(review) == 1 else
             f' {len(review)} of them are in review: their pull requests are open, so they are marked here and are on '
             'their branches, not `master`.') if review else ''), '',
         ' · '.join(f'[{a}](#{slug(a)}) ({len(by[a])})' for a, _ in AREAS if by[a]), '']
    for area, blurb in AREAS:
        if not by[area]: continue
        L += [f'## {area}', '', f'{blurb} [All {len(by[area])} full clips on one page]({AREA_FILE[area]}).', '', '<table>']
        for r in by[area]:
            mark = f' <sub>(in review, <a href="{REPO}/pull/{pr_of(r)}">PR {pr_of(r)}</a>)</sub>' if pr_of(r) else ''
            L.append(f'<tr><td width="{TW + 16}" valign="top"><a href="{clip_href(r)}"><img src="{thumb_rel(r)}" width="{TW}" '
                     f'height="{TH}" alt="{esc(r["title"])}"></a></td><td valign="top"><b><a href="{clip_href(r)}">'
                     f'{esc(r["title"])}</a></b>{mark}<br>{esc(r["shows"])}<br><sub>Built with: {esc(r["built_with"])}.</sub></td></tr>')
        L += ['</table>', '']
    L += ['---', '',
          '*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). To add a feature, add a row '
          'and run `python3 docs/gallery/build_gallery.py`; `test_gallery.py` checks that every clip, thumbnail and link '
          'is there and that these pages and the front page\'s grid are up to date.*', '']
    return '\n'.join(L)


def area_pages(rows):
    """One page per area, {file name: text}, with every feature's full clip, what it shows and where to read more."""
    out = {}
    for area, blurb in AREAS:
        mine = [r for r in rows if r['area'] == area]
        if not mine: continue
        L = [f'# DERPYBase features: {area}', '', f'{blurb} {len(mine)} features, each with its full clip. '
             f'[Back to the whole gallery](README.md#{slug(area)}).', '',
             ' · '.join(f'[{r["caption"]}](#{slug(r["title"])})' for r in mine), '']
        for r in mine:
            src = link(r['animation'], HERE)
            w, h = probe(os.path.join(ROOT, r['animation']))
            width = 320 if h > w else 720
            L += [f'## {r["title"]}', '']
            if pr_of(r):
                L += [f'> **In review, [PR {pr_of(r)}]({REPO}/pull/{pr_of(r)}).** Not on `master` yet: the clip comes '
                      'from the pull request\'s branch.', '']
            L += [f'<img src="{src}" width="{width}" alt="{esc(r["shows"])}">', '',
                  f'**{r["shows"]}**', '',
                  r['explanation'], '',
                  f'Built with: {r["built_with"]}.', '',
                  f'Read more: [{doc_title(r["read_next"])}]({link(r["read_next"], HERE)}) · added {r["added"]}', '']
        L += ['---', '', f'*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). '
              f'[Back to the whole gallery](README.md).*', '']
        out[AREA_FILE[area]] = '\n'.join(L)
    return out


def pages(rows):
    """Every generated page of the gallery, {file name in docs/gallery/: text}."""
    return {'README.md': gallery_page(rows), **area_pages(rows)}


def read_pages():
    return {f: read(os.path.join(HERE, f)) for f in ['README.md'] + list(AREA_FILE.values())}


def splice(text, block):
    i, j = text.find(START), text.find(END)
    if i < 0 or j < i: return text  # the front page has no gallery block right now; nothing to draw there
    return text[:i] + block + text[j + len(END):]


# ---------- checks (each returns a list of problems; empty means fine)

def check_files(rows, root=ROOT, gal=HERE):
    out = []
    for r in rows:
        if not os.path.isfile(os.path.join(root, r['animation'])): out.append(f'{r["id"]}: no file {r["animation"]}')
        t = os.path.join(gal, thumb_rel(r))
        if not os.path.isfile(t): out.append(f'{r["id"]}: no thumbnail {thumb_rel(r)}'); continue
        if os.path.getsize(t) > MAX_THUMB: out.append(f'{r["id"]}: thumbnail is {os.path.getsize(t)} bytes, over {MAX_THUMB}')
        if image_size(t) != (TW, TH): out.append(f'{r["id"]}: thumbnail is {image_size(t)}, not {TW}x{TH}')
    return out


def check_links(readme_text, page_texts):
    """Every thumbnail and title link, on the front page and in the gallery's own pages, lands on a heading that exists."""
    have, out = {f: anchors(t) for f, t in page_texts.items()}, []
    for f, a in re.findall(r'href="docs/gallery/([\w-]+\.md)#([^"]+)"', readme_text):
        if a not in have.get(f, ()): out.append(f'README links to {f}#{a}, which has no such heading')
    for name, text in page_texts.items():
        for m in re.finditer(r'\]\(([\w-]+\.md)?#([^)]+)\)|href="([\w-]+\.md)?#([^"]+)"', text):
            f, a = (m.group(1) or m.group(3) or name), (m.group(2) or m.group(4))
            if a not in have.get(f, ()): out.append(f'{name} links to {f}#{a}, which has no such heading')
    return out


def check_read_next(rows, root=ROOT):
    out = []
    for r in rows:
        p = r['read_next']
        if p.startswith('http'):
            if not p.startswith(REPO + '/pull/'): out.append(f'{r["id"]}: read_next {p} is not one of this repository\'s pull requests')
            continue
        file, _, a = p.partition('#')
        if not os.path.isfile(os.path.join(root, file)): out.append(f'{r["id"]}: read_next {file} doesn\'t exist'); continue
        if a and a not in anchors(read(os.path.join(root, file))):
            out.append(f'{r["id"]}: {file} has no heading for #{a}')
    return out


def check_front_fits(rows):
    """The front page's grid stays under half a desktop screen, and shows only animations."""
    h = front_height(len(front_rows(rows)))
    return [f'the README grid would be {h} px tall, over half a screen ({HALF_SCREEN_PX} px): mark fewer rows best'] if h > HALF_SCREEN_PX else []


def check_no_stills(readme_text, keep=('derpy-tiger.png', 'always-has-been-meme.png', 'i-know-kung-fu.gif')):
    """Every image on the front page moves, except the memes."""
    out = []
    for src in re.findall(r'!\[[^\]]*\]\(([^)\s]+)\)|<img[^>]*\ssrc="([^"]+)"', readme_text):
        src = src[0] or src[1]
        if os.path.basename(src) in keep: continue
        if src == 'pages/module-map.svg': continue  # animated SVG drawn from pages/rows (pages/build.py)
        if src.startswith('pages/diagrams/') and src.endswith('.svg'): continue  # diagrams drawn from pages/diagrams/rows
        if not src.endswith('.gif'): out.append(f'README shows a still image: {src}')
    return out


def check_fresh(rows, readme_text, page_texts):
    out = []
    try:
        if splice(readme_text, readme_block(rows)) != readme_text: out.append('the README gallery block is out of date')
    except ValueError as e:
        out.append(str(e))
    for f, text in pages(rows).items():
        if page_texts.get(f) != text: out.append(f'docs/gallery/{f} is out of date')
    return out


def read(p):
    if not os.path.exists(p): return ''
    with open(p, encoding='utf-8') as f: return f.read()


def main(argv):
    rows = load()
    if '--check' in argv:
        front, page = read(FRONT), read_pages()
        probs = (check_files(rows) + check_read_next(rows) + check_links(front, page) + check_front_fits(rows)
                 + check_no_stills(front) + check_fresh(rows, front, page))
        print('\n'.join(probs) or f'gallery: {len(rows)} features, all present and up to date')
        return 1 if probs else 0
    redo = None
    if '--thumbs' in argv:
        ids = argv[argv.index('--thumbs') + 1:]
        redo = set(ids) if ids else {r['id'] for r in rows}
    for r in rows:
        if (redo is not None and r['id'] in redo) or not os.path.exists(os.path.join(HERE, thumb_rel(r))):
            print(f'thumbnail {thumb_rel(r)}: {make_thumb(r):,} bytes')
    built, front = pages(rows), splice(read(FRONT), readme_block(rows))  # all built before any is written
    for name, text in built.items():
        with open(os.path.join(HERE, name), 'w', encoding='utf-8', newline='\n') as f: f.write(text)
    with open(FRONT, 'w', encoding='utf-8', newline='\n') as f: f.write(front)
    print(f'wrote docs/gallery/README.md, {len(built) - 1} area pages and the README block: {len(rows)} features')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
