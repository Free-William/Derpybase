# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Hojak: DERPYBase's marks drawn from rows, after the Joseon folk tiger-and-magpie (hojakdo) tradition.

Every shape, colour, placement, size cut-off and contrast check is a row in rows/. This file only turns
rows into SVG and checks them; change the drawing by changing rows.

  python modules/hojak/hojak.py build    # writes out/<mark>-<theme>.svg, out/favicon.svg, preview.html
  python modules/hojak/hojak.py check    # contrast rows (via Swatch) and row sanity; non-zero exit on failure
"""
import csv
import html
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
OUT = os.path.join(HERE, "out")
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "swatch"))
import swatch  # noqa: E402  (the existing palette checker; no second contrast maths here)

THEMES = ("light", "dark")
KINDS = {"circle": 3, "ellipse": 5, "rect": 5, "fan": 6, "path": None}


def rows(name):
    with open(os.path.join(ROWS, name + ".csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def palette():
    return {r["token"]: r for r in rows("palette")}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("colour()", "code/fork/modules/hojak/hojak")
def colour(token, theme, pal):
    if not token:
        return "none"
    return pal[token][theme] if theme in THEMES else "var(--%s)" % token


@_dfork.said("nums()", "code/fork/modules/hojak/hojak")
def nums(geom):
    return [float(v) for v in geom.split()]


def shape(p, theme, pal, flip=False):
    """One part row -> SVG element string."""
    fill = colour(p["fill"], theme, pal)
    stroke = colour(p["stroke"], theme, pal)
    attrs = 'fill="%s"' % fill
    if p["stroke"]:
        attrs += ' stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"' % (stroke, p["sw"])
    tf = ' transform="translate(100 0) scale(-1 1)"' if flip else ""
    k, g = p["kind"], p["geom"]
    if k == "path":
        return '<path d="%s" %s%s/>' % (g, attrs, tf)
    n = nums(g)
    if k == "circle":
        return '<circle cx="%g" cy="%g" r="%g" %s%s/>' % (*n, attrs, tf)
    if k == "ellipse":
        cx, cy, rx, ry, rot = n
        inner = ' transform="rotate(%g %g %g)"' % (rot, cx, cy) if rot else ""
        el = '<ellipse cx="%g" cy="%g" rx="%g" ry="%g" %s%s/>' % (cx, cy, rx, ry, attrs, inner)
        return '<g%s>%s</g>' % (tf, el) if flip else el
    if k == "rect":
        x, y, w, h, r = n
        return '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" %s%s/>' % (x, y, w, h, r, attrs, tf)
    if k == "fan":  # a brushed pine-needle cluster: count strokes from a centre across an arc
        cx, cy, ln, count, a0, a1 = n
        segs = []
        for i in range(int(count)):
            a = math.radians(a0 + (a1 - a0) * i / max(1, count - 1))
            segs.append("M%g %g L%.2f %.2f" % (cx, cy, cx + ln * math.cos(a), cy + ln * math.sin(a)))
        return '<path d="%s" %s%s/>' % (" ".join(segs), attrs, tf)
    raise ValueError("unknown kind %s" % k)


def group_svg(group, parts, theme, pal, group_px, anims=None):
    out = []
    for p in parts:
        if p["group"] != group or group_px < float(p["min_px"] or 0):
            continue
        el = shape(p, theme, pal) + (shape(p, theme, pal, flip=True) if p["mirror"] == "yes" else "")
        a = (anims or {}).get((group, p["part"]))
        out.append('<g class="a-%s" style="transform-origin:%s">%s</g>' % (a["name"], a["origin"], el) if a else el)
    return "".join(out)


def motion_css(anims):
    """Animation rows -> CSS. Motion is off for anyone who asks for reduced motion."""
    seen, css = set(), []
    for a in anims.values():
        if a["keyframes"] and a["name"] not in seen:
            seen.add(a["name"])
            css.append("@keyframes %s{%s}.a-%s{animation:%s %s %s infinite}"
                       % (a["name"], a["keyframes"], a["name"], a["name"], a["duration"], a["timing"]))
    return "<style>%s@media (prefers-reduced-motion:reduce){g[class^=a-]{animation:none}}</style>" % "".join(css)


def render(mark, theme, pal=None, parts=None, px=None):
    pal = pal or palette()
    parts = parts or rows("parts")
    w, h = float(mark["w"]), float(mark["h"])
    px = px or float(mark["px"])
    body = []
    anims = {(a["group"], a["part"]): a for a in rows("anims")} if mark.get("animate") == "yes" else {}
    if mark["ground"]:
        body.append('<rect width="%g" height="%g" fill="%s"/>' % (w, h, colour(mark["ground"], theme, pal)))
    for pl in rows("placements"):
        if pl["mark"] != mark["mark"]:
            continue
        s = float(pl["scale"])
        gpx = s * 100 * px / max(w, h)
        tf = "translate(%s %s) scale(%g)" % (pl["x"], pl["y"], s)
        if pl.get("rotate"):
            tf += " rotate(%s 50 50)" % pl["rotate"]
        if pl["flip"] == "yes":
            tf += " translate(100 0) scale(-1 1)"
        body.append('<g transform="%s">%s</g>' % (tf, group_svg(pl["group"], parts, theme, pal, gpx, anims)))
    for t in rows("texts"):
        if t["mark"] == mark["mark"]:
            body.append('<text x="%s" y="%s" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s" '
                        'font-family="\'Nunito\',\'Segoe UI\',\'Helvetica Neue\',Arial,sans-serif">%s</text>'
                        % (t["x"], t["y"], t["size"], t["weight"], colour(t["fill"], theme, pal), t["anchor"],
                           html.escape(t["text"])))
    style = ""
    if theme == "auto":  # one file that follows the viewer's colour scheme (used for the favicon)
        light = ";".join("--%s:%s" % (k, v["light"]) for k, v in pal.items())
        dark = ";".join("--%s:%s" % (k, v["dark"]) for k, v in pal.items())
        style = "<style>svg{%s}@media (prefers-color-scheme:dark){svg{%s}}</style>" % (light, dark)
    if anims:
        style += motion_css(anims)
    clip = ""
    if any(pl["mark"] == mark["mark"] and pl["group"] == "tile" for pl in rows("placements")):
        clip = '<clipPath id="c"><rect width="100" height="100" rx="22"/></clipPath>'
        body = ['<g clip-path="url(#c)">%s</g>' % "".join(body)]
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" role="img" aria-label="%s">'
            '<title>%s</title>%s%s%s</svg>\n' % (w, h, html.escape(mark["title"]), html.escape(mark["title"]),
                                                 style, clip, "".join(body)))


def check():
    pal = palette()
    fails = []
    lines = []
    for c in rows("checks"):
        for theme in THEMES:
            if c["theme"] not in ("both", theme):
                continue
            ratio = swatch.contrast(swatch.parse(pal[c["fg"]][theme]), swatch.parse(pal[c["bg"]][theme]))
            ok = ratio >= float(c["min"])
            lines.append((c["check"], theme, c["fg"], c["bg"], ratio, float(c["min"]), ok, c["why"]))
            if not ok:
                fails.append(lines[-1])
    tokens = set(pal)
    for p in rows("parts"):
        for t in (p["fill"], p["stroke"]):
            if t and t not in tokens:
                fails.append(("rows", p["group"], p["part"], "unknown colour token " + t))
        want = KINDS.get(p["kind"], -1)
        if want == -1 or (want and len(p["geom"].split()) != want):
            fails.append(("rows", p["group"], p["part"], "bad geometry for kind " + p["kind"]))
    groups = {p["group"] for p in rows("parts")}
    marks = {m["mark"] for m in rows("marks")}
    for pl in rows("placements"):
        if pl["group"] not in groups or pl["mark"] not in marks:
            fails.append(("rows", pl["mark"], pl["group"], "placement names a missing mark or group"))
    return lines, fails


SIZES = {"favicon": (16, 24, 32, 64), "social preview": (640,), "README banner drop-in": (640,)}


def preview(marks, lines):
    """A page that shows every mark at real sizes on both grounds, with the contrast rows under it."""
    pal = palette()
    cards = []
    for m in marks:
        sizes = SIZES.get(m["use"], (16, 32, 64, 128))
        cells = []
        for theme in THEMES:
            imgs = "".join('<img src="out/%s-%s.svg" width="%d" alt="">' % (m["mark"], theme, s) for s in sizes)
            cells.append('<div class="ground %s">%s</div>' % (theme, imgs))
        cards.append('<section class="card"><h2>%s <small>%s</small></h2><p>%s</p>%s</section>'
                     % (html.escape(m["use"]), html.escape(m["direction"]), html.escape(m["note"]), "".join(cells)))
    rowsh = "".join('<tr class="%s"><td>%s</td><td>%s</td><td>%s on %s</td><td>%.2f</td><td>%.1f</td><td>%s</td></tr>'
                    % ("ok" if ok else "bad", c, t, fg, bg, r, mn, html.escape(why))
                    for c, t, fg, bg, r, mn, ok, why in lines)
    src = "".join('<li><a href="%s">%s</a> (%s). %s</li>' % (html.escape(s["url"]), html.escape(s["title"]),
                                                             html.escape(s["holder"]), html.escape(s["use_here"]))
                  for s in rows("sources"))
    return """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>DERPYBase marks: tiger and magpie</title>
<link rel="icon" href="out/favicon.svg"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--paper:%s;--ink:%s;--dark:%s;--darkink:%s;--red:%s}
body{margin:0;font:16px/1.5 'Segoe UI',system-ui,sans-serif;background:var(--paper);color:var(--ink)}
main{max-width:1100px;margin:auto;padding:24px}
.card{border:1px solid #0002;border-radius:14px;padding:12px 16px;margin:16px 0;background:#fff6}
.card h2{margin:4px 0;font-size:20px}.card small{color:var(--red);font-weight:600}
.ground{display:flex;gap:18px;align-items:end;padding:14px;border-radius:10px;margin:8px 0;flex-wrap:wrap}
.ground.light{background:var(--paper);outline:1px dashed #0003}.ground.dark{background:var(--dark)}
.ground img{transition:transform .18s cubic-bezier(.3,1.6,.5,1)}
.ground img:hover{transform:translateY(-3px) scale(1.04)}
@media (prefers-reduced-motion:reduce){.ground img{transition:none}.ground img:hover{transform:none}}
table{border-collapse:collapse;width:100%%;font-size:14px}td{padding:3px 8px;border-bottom:1px solid #0001}
tr.bad td{background:#c4392b22;font-weight:700}
</style></head><body><main>
<h1>DERPYBase marks, after the folk tiger and magpie</h1>
<p>Drawn from rows in <code>modules/hojak/rows</code>, after Joseon-era <em>hojakdo</em> (호작도, tiger and magpie) folk
painting. Every mark is new artwork: no historical painting was traced, and nothing comes from the film.
Each mark is shown at real pixel sizes on the light (paper) and dark (ink) grounds; small sizes drop the fine parts
by the <code>min_px</code> column.</p>
%s
<h2>Contrast rows (checked with Swatch)</h2><table><tr><th>check</th><th>theme</th><th>pair</th><th>ratio</th><th>floor</th><th>why</th></tr>%s</table>
<h2>Thank you to the tradition</h2><p>Minhwa were painted mostly by anonymous, unnamed folk artists for ordinary homes.
These are the public works we looked at for the style (shapes only, nothing traced):</p><ul>%s</ul>
</main></body></html>
""" % (pal["paper"]["light"], pal["ink"]["light"], pal["paper"]["dark"], pal["ink"]["dark"], pal["cinnabar"]["light"],
       "".join(cards), rowsh, src)


def icon_link(mark, rel, pal=None, parts=None):
    """The <link> a page carries for a wired mark: the auto-theme SVG inline, so a single-file page needs nothing beside it."""
    from urllib.parse import quote
    m = next(x for x in rows("marks") if x["mark"] == mark)
    svg = render(m, "auto", pal or palette(), parts or rows("parts"))
    return '<link rel="%s" type="image/svg+xml" href="data:image/svg+xml,%s">' % (rel, quote(svg, safe=" =:/;,'()-.")
                                                                             .replace(" ", "%20"))


WIRE_MARK = "<!-- hojak:%s -->"


def wire(write=True):
    """Put each wired.csv mark into its page, on one line after <title>, between a marker comment. Returns stale files."""
    stale = []
    for w in rows("wired"):
        path = os.path.join(ROOT, w["file"])
        with open(path, encoding="utf-8") as f:
            text = f.read()
        line = WIRE_MARK % w["rel"] + icon_link(w["mark"], w["rel"])
        lines = text.split("\n")
        at = [i for i, ln in enumerate(lines) if ln.startswith(WIRE_MARK % w["rel"])]
        if at:
            if lines[at[0]] == line:
                continue
            lines[at[0]] = line
        else:
            t = next(i for i, ln in enumerate(lines) if "<title>" in ln)
            lines.insert(t + 1, line)
        stale.append(w["file"])
        if write:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
    return stale


def build():
    os.makedirs(OUT, exist_ok=True)
    pal, parts, marks = palette(), rows("parts"), rows("marks")
    for m in marks:
        for theme in THEMES:
            with open(os.path.join(OUT, "%s-%s.svg" % (m["mark"], theme)), "w", encoding="utf-8") as f:
                f.write(render(m, theme, pal, parts))
    fav = next(m for m in marks if m["mark"] == "seal-favicon")
    with open(os.path.join(OUT, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(render(fav, "auto", pal, parts))
    lines, _ = check()
    with open(os.path.join(HERE, "preview.html"), "w", encoding="utf-8") as f:
        f.write(preview(marks, lines))
    wired = wire()
    print("built %d marks x %d themes + favicon.svg + preview.html; wired into %d page(s)%s"
          % (len(marks), len(THEMES), len(rows("wired")), (" (updated: %s)" % ", ".join(wired)) if wired else ""))


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "build"
    if cmd == "build":
        build()
        return 0
    if cmd == "check":
        lines, fails = check()
        for ln in lines:
            print("%-4s %-5s %-13s on %-12s %5.2f >= %.1f  %s" % (ln[0], ln[1], ln[2], ln[3], ln[4], ln[5],
                                                                 "ok" if ln[6] else "FAIL"))
        for f in fails:
            if f[0] == "rows":
                print("FAIL", *f[1:])
        print("%d checks, %d failing" % (len(lines), len(fails)))
        return 1 if fails else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
