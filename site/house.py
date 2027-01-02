#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The front page as one house (Will 12-31): attic = Brain Carnival; ground floor = Core, Derpish, Studio;
garage = Enterprise and other projects. One screen, usefully interactive like a viz.

Everything the page says comes from rows: site/house/{rooms,garage,looks,scenery,shapes}.csv for the house, and the entry page's
site/entry/{parts,demos}.csv for what each room holds. The mascot is the hojak tiger head (modules/hojak, our own
mark) on a small striped body. This file only joins the rows and fills house.html.

  python3 site/house.py --check          # rows hold together
  python3 site/house.py --out /tmp/h.html # write the page (the site build writes it as index.html)
"""
import argparse
import base64
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ROWS = os.path.join(HERE, "house")
sys.path.insert(0, HERE)
import entry  # noqa: E402  parts and demos, shared with the long page (all.html)

PLACES = ("attic", "ground", "garage")
PALETTE = {".": "", "O": "#d99a3a", "S": "#2a211c", "E": "#f6c400", "P": "#14100e", "N": "#c4392b", "C": "#f6ecd6", "R": "#ef8f86"}
SHAPES = re.compile(r"^(rect \d+ \d+ \d+ \d+|poly \d+,\d+( \d+,\d+)+)$")
COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")   # the night motes read the colour as three hex pairs
SHELL_RIGHT = 920                           # the house's right wall (house.html draws the shell 200..920)
LADDER = (535, 585)                         # the ladder to the attic stands in whichever ground room spans these x


def props_drawn():
    """The prop names house.html can draw (its PROPS table), so a row can't name one that isn't there."""
    src = open(os.path.join(HERE, "house.html"), encoding="utf-8").read()
    block = src[src.index("const PROPS = {"):src.index("\n  };", src.index("const PROPS = {"))]
    return set(re.findall(r"^    (\w+): ", block, re.M))


def scenery_drawn():
    """The scenery kinds house.html can draw (its SCENERY table)."""
    src = open(os.path.join(HERE, "house.html"), encoding="utf-8").read()
    block = src[src.index("const SCENERY = {"):src.index("\n  };", src.index("const SCENERY = {"))]
    return set(re.findall(r"^    (\w+): ", block, re.M))


def box(shape):
    """(x, y, w, h) of a rect or a polygon's bounds."""
    p = shape.split(" ")
    if p[0] == "rect":
        return tuple(int(v) for v in p[1:])
    pts = [tuple(int(v) for v in q.split(",")) for q in p[1:]]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tiger():
    """The hojak tiger head from the favicon the build already draws (modules/hojak/out/favicon.svg)."""
    svg = open(os.path.join(ROOT, "modules", "hojak", "out", "favicon.svg"), encoding="utf-8").read()
    m = re.search(r'<g transform="translate\(13 11\) scale\(0\.74\)">(.*?)</g>', svg, re.S)
    assert m, "the hojak favicon has no tiger group; run python3 modules/hojak/hojak.py build"
    return m.group(1)


def _overlaps(a, b):
    """True when two (x, y, w, h) boxes share positive area (touching edges are fine)."""
    return max(a[0], b[0]) < min(a[0] + a[2], b[0] + b[2]) and max(a[1], b[1]) < min(a[1] + a[3], b[1] + b[3])


def _scenery_looks(spec):
    """Expand a scenery row's pipe-separated look list (e.g. 'paper|castle') without losing empty tokens."""
    return (spec or "").split("|")


SHAPE_OVERRIDES = ("shape", "floor", "props", "where")


def shape_rows():
    """shapes.csv with override fields normalized once for both check() and data()."""
    return [{**o, **{k: (o.get(k) or "").strip() for k in SHAPE_OVERRIDES}} for o in rows("shapes.csv")]


def check(pages=None):
    """Problems as sentences. pages: names the site ships (first path segment), when known."""
    parts, demos, _ = entry.load()
    pids = {p["id"] for p in parts}
    rooms, bad = rows("rooms.csv"), []
    card = rows("card.csv")
    if (len(card) != 1 or not (card[0].get("return_label") or "").strip()
            or not re.fullmatch(r"[1-9][0-9]{1,2}", card[0].get("switch_ms") or "")):
        bad.append("card.csv needs one return label and a switch delay of 10 to 999 ms")
    for r in rooms:
        if r["part"] not in pids:
            bad.append("room %s holds part %r, which is not in site/entry/parts.csv" % (r["room"], r["part"]))
        if r["place"] not in PLACES:
            bad.append("room %s sits in %r; use attic, ground or garage" % (r["room"], r["place"]))
        if not SHAPES.match(r["shape"]):
            bad.append("room %s has shape %r; use 'rect x y w h' or 'poly x,y x,y ...'" % (r["room"], r["shape"]))
    known, colour = props_drawn(), {p["id"]: p["colour"] for p in parts}
    for k in ("room", "part"):
        for v in sorted({r[k] for r in rooms if [x[k] for x in rooms].count(r[k]) > 1}):
            bad.append("two rooms share %s %r; each room and each part appears once" % (k, v))
    base_boxes = {}
    for r in rooms:
        if not SHAPES.match(r["shape"]):
            continue
        x, y, w, h = box(r["shape"])
        base_boxes[r["room"]] = (x, y, w, h)
        if w <= 0 or h <= 0:
            bad.append("room %s has no area (%s)" % (r["room"], r["shape"]))
        if not re.fullmatch(r"\d+", r["floor"] or "") or not y + h - 12 <= int(r["floor"]) <= y + h:
            bad.append("room %s: floor %r must be the y the tiger stands on, within 12 of the room's bottom edge %d" % (r["room"], r["floor"], y + h))
        for k in (r["props"] or "").split():
            if k not in known:
                bad.append("room %s names prop %r; house.html draws only %s" % (r["room"], k, ", ".join(sorted(known))))
        if r["part"] in colour and not COLOUR.match(colour[r["part"]] or ""):
            bad.append("part %s has colour %r; the house needs #rrggbb" % (r["part"], colour[r["part"]]))
    if not any(r["place"] == "ground" and SHAPES.match(r["shape"]) and box(r["shape"])[0] <= LADDER[0] and box(r["shape"])[0] + box(r["shape"])[2] >= LADDER[1]
               for r in rooms):
        bad.append("no ground-floor room spans x %d..%d, where the ladder to the attic stands" % LADDER)
    for i, a in enumerate(rooms):
        if a["room"] not in base_boxes:
            continue
        for b in rooms[i + 1:]:
            if b["room"] in base_boxes and _overlaps(base_boxes[a["room"]], base_boxes[b["room"]]):
                bad.append("rooms %s and %s overlap (%s vs %s)" % (a["room"], b["room"], a["shape"], b["shape"]))
    for r in rooms:   # the workshop is made from the other four parts, so it stands apart with room for their feed
        if r["place"] == "garage" and SHAPES.match(r["shape"]) and box(r["shape"])[0] < SHELL_RIGHT + 24:
            bad.append("the workshop must stand apart: start it at x %d or more (the house ends at %d)" % (SHELL_RIGHT + 24, SHELL_RIGHT))
    seen_href = set()
    for g in rows("garage.csv"):
        label, href, line = (g.get("label") or "").strip(), (g.get("href") or "").strip(), (g.get("line") or "").strip()
        if not label or not href or not line:
            bad.append("garage shelf row %r has a blank label, href or line" % (label or href or "(empty)"))
            continue
        if href in seen_href:
            bad.append("garage shelf item %r uses duplicate href %r" % (label, href))
        seen_href.add(href)
        if href.startswith("//") or (re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", href) and not href.startswith("https://")):
            bad.append("garage shelf item %r links %r; use a path on this site or an https:// address" % (label, href))
    for p in pids - {r["part"] for r in rooms}:
        bad.append("part %s has no room in the house" % p)
    for place in ("attic", "garage"):
        if sum(r["place"] == place for r in rooms) != 1:
            bad.append("the house needs exactly one %s" % place)
    if pages is not None:
        for g in rows("garage.csv"):
            href = (g.get("href") or "").strip()
            if href and not href.startswith("https://") and href.split("#")[0].split("?")[0].split("/")[0] not in pages:
                bad.append("garage shelf item %r opens %s, which the site does not ship" % (g["label"], href))
    # two heavily varied ways to explain a room (UX rule: every demo twice): a card beside, or a zoom into the room
    if [t["take"] for t in rows("takes.csv")] != ["card", "zoom"]:
        bad.append("takes.csv must hold the two takes, card then zoom (the first is the default)")
    bad += ["takes.csv %s: a short name (for phones) of at most 8 characters" % t["take"] for t in rows("takes.csv") if not 0 < len(t.get("short") or "") <= 8]
    look_rows = rows("looks.csv")
    if len(look_rows) != len({l["look"] for l in look_rows}):
        bad.append("looks.csv has a duplicate look row")
    if {l["look"] for l in look_rows} != {"paper", "night", "pixel", "castle"}:
        bad.append("looks.csv must hold the four looks: paper, night, pixel and castle")
    bad += ["looks.csv %s: a short name (for phones) of at most 8 characters" % l["look"] for l in look_rows if not 0 < len(l.get("short") or "") <= 8]
    bad += ["looks.csv %s: a tribute needs an https link to where its story is told" % l["look"] for l in look_rows
            if (l.get("tribute") or "").strip() and not (l.get("tribute_href") or "").startswith("https://")]
    looks, kinds = {l["look"] for l in look_rows}, scenery_drawn()
    for r in rows("scenery.csv"):
        rlooks = _scenery_looks(r["look"])
        if not rlooks or any(lk not in looks for lk in rlooks) or len(rlooks) != len(set(rlooks)) or r["layer"] not in ("back", "front") or r["kind"] not in kinds:
            bad.append("scenery row %s/%s/%s: needs a look from looks.csv, layer back or front, and a kind house.html draws (%s)"
                       % (r["look"], r["layer"], r["kind"], ", ".join(sorted(kinds))))
        elif not all(re.fullmatch(r"-?\d+(\.\d+)?", r[k] or "") for k in ("x", "y", "s")):
            bad.append("scenery row %s/%s: x, y and s must be numbers" % (r["look"], r["kind"]))
    by_room = {r["room"]: r for r in rooms}
    seen_shape = set()
    by_look_shapes = {lk: {} for lk in looks}
    for o in shape_rows():   # a look may redraw or rename a room (the castle's wizard's tower); blank fields inherit from rooms.csv
        r = by_room.get(o["room"])
        if o["look"] not in looks or not r:
            bad.append("shapes.csv %s/%s: needs a look from looks.csv and a room from rooms.csv" % (o["look"], o["room"]))
            continue
        key = (o["look"], o["room"])
        if key in seen_shape:
            bad.append("shapes.csv %s/%s: duplicate look/room override" % key)
            continue
        seen_shape.add(key)
        eff_shape = o["shape"] or r["shape"]
        eff_floor = o["floor"] or r["floor"]
        eff_props = o["props"] or r["props"]
        if not SHAPES.match(eff_shape):
            bad.append("shapes.csv %s/%s: shape %r; use 'rect x y w h' or 'poly x,y x,y ...'" % (o["look"], o["room"], eff_shape))
            continue
        x, y, w, h = box(eff_shape)
        if w <= 0 or h <= 0:
            bad.append("shapes.csv %s/%s has no area (%s)" % (o["look"], o["room"], eff_shape))
        if not re.fullmatch(r"\d+", eff_floor or "") or not y + h - 12 <= int(eff_floor) <= y + h:
            bad.append("shapes.csv %s/%s: floor %r must be within 12 of the room's bottom edge %d" % (o["look"], o["room"], eff_floor, y + h))
        for k in (eff_props or "").split():
            if k not in known:
                bad.append("shapes.csv %s/%s names prop %r; house.html draws only %s" % (o["look"], o["room"], k, ", ".join(sorted(known))))
        if r["place"] == "garage" and x < SHELL_RIGHT + 24:
            bad.append("shapes.csv %s: the workshop must stand apart (x %d or more)" % (o["look"], SHELL_RIGHT + 24))
        by_look_shapes[o["look"]][o["room"]] = (x, y, w, h)
    for lk, ov in by_look_shapes.items():
        if not ov:
            continue
        eff = {r["room"]: ov.get(r["room"], base_boxes.get(r["room"])) for r in rooms if r["room"] in ov or r["room"] in base_boxes}
        if not any(r["place"] == "ground" and r["room"] in eff and eff[r["room"]][0] <= LADDER[0] and eff[r["room"]][0] + eff[r["room"]][2] >= LADDER[1]
                   for r in rooms):
            bad.append("shapes.csv %s: no ground-floor room spans x %d..%d, where the ladder to the attic stands" % (lk, LADDER[0], LADDER[1]))
        for i, a in enumerate(rooms):
            if a["room"] not in eff:
                continue
            for b in rooms[i + 1:]:
                if b["room"] in eff and _overlaps(eff[a["room"]], eff[b["room"]]):
                    bad.append("shapes.csv %s: rooms %s and %s overlap" % (lk, a["room"], b["room"]))
    sp = rows("sprite.csv")
    if not sp or any(not r["pixels"] for r in sp) or len({len(r["pixels"]) for r in sp}) != 1 or any(set(r["pixels"]) - set(PALETTE) for r in sp):
        bad.append("sprite.csv rows must be equal widths of the letters %s" % "".join(PALETTE))
    return bad


def data():
    parts, demos, _ = entry.load()
    rooms = []
    for r in rows("rooms.csv"):
        p = next(x for x in parts if x["id"] == r["part"])
        rooms.append({**r, "name": p["name"], "aside": p["aside"], "line": p["line"], "inside": p["inside"], "stand": p["stand"],
                      "more": p["more"], "colour": p["colour"], "look": p.get("look", ""),
                      "demos": [{"title": d["title"], "src": d["src"], "about": d["about"]} for d in demos if d["where"] == r["part"]]})
    scenery = [dict(r, look=lk) for r in rows("scenery.csv") for lk in _scenery_looks(r["look"])]
    return {"card": rows("card.csv")[0], "rooms": rooms, "garage": rows("garage.csv"), "looks": rows("looks.csv"), "takes": rows("takes.csv"), "scenery": scenery, "shapes": shape_rows(), "tiger": tiger(), "sprite": [r["pixels"] for r in rows("sprite.csv")], "palette": PALETTE,
            "hero": [{"title": d["title"], "src": d["src"]} for d in demos if d["where"] == "hero"]}


def page():
    tpl = open(os.path.join(HERE, "house.html"), encoding="utf-8").read()
    assert "/*DATA*/null" in tpl
    # the tab icon is the hojak tiger itself, inlined so the page needs no images/ folder (the Space has none)
    ico = open(os.path.join(ROOT, "modules", "hojak", "out", "favicon.svg"), "rb").read()
    tpl = tpl.replace('href="images/favicon.svg"', 'href="data:image/svg+xml;base64,%s"' % base64.b64encode(ico).decode(), 1)
    return tpl.replace("/*DATA*/null", entry.pagekit.js(data(), ensure_ascii=False), 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    problems = check()
    if problems:
        sys.exit("\n".join(problems))
    if a.check:
        print("house rows ok: %d rooms, %d shelf items, %d looks" % (len(rows("rooms.csv")), len(rows("garage.csv")), len(rows("looks.csv"))))
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, "w", encoding="utf-8").write(page())
        print("wrote", a.out)
