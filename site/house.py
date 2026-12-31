#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The front page as one house (Will 12-31): attic = Brain Carnival; ground floor = Core, Derpish, Studio;
garage = Enterprise and other projects. One screen, usefully interactive like a viz.

Everything the page says comes from rows: site/house/{rooms,garage,looks}.csv for the house, and the entry page's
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


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tiger():
    """The hojak tiger head from the favicon the build already draws (modules/hojak/out/favicon.svg)."""
    svg = open(os.path.join(ROOT, "modules", "hojak", "out", "favicon.svg"), encoding="utf-8").read()
    m = re.search(r'<g transform="translate\(13 11\) scale\(0\.74\)">(.*?)</g>', svg, re.S)
    assert m, "the hojak favicon has no tiger group; run python3 modules/hojak/hojak.py build"
    return m.group(1)


def check(pages=None):
    """Problems as sentences. pages: names the site ships (first path segment), when known."""
    parts, demos, _ = entry.load()
    pids = {p["id"] for p in parts}
    rooms, bad = rows("rooms.csv"), []
    for r in rooms:
        if r["part"] not in pids:
            bad.append("room %s holds part %r, which is not in site/entry/parts.csv" % (r["room"], r["part"]))
        if r["place"] not in PLACES:
            bad.append("room %s sits in %r; use attic, ground or garage" % (r["room"], r["place"]))
        if not SHAPES.match(r["shape"]):
            bad.append("room %s has shape %r; use 'rect x y w h' or 'poly x,y x,y ...'" % (r["room"], r["shape"]))
    for p in pids - {r["part"] for r in rooms}:
        bad.append("part %s has no room in the house" % p)
    for place in ("attic", "garage"):
        if sum(r["place"] == place for r in rooms) != 1:
            bad.append("the house needs exactly one %s" % place)
    if pages is not None:
        for g in rows("garage.csv"):
            if g["href"].split("#")[0].split("?")[0].split("/")[0] not in pages:
                bad.append("garage shelf item %r opens %s, which the site does not ship" % (g["label"], g["href"]))
    if {l["look"] for l in rows("looks.csv")} != {"paper", "night", "pixel"}:
        bad.append("looks.csv must hold the three takes: paper, night and pixel")
    bad += ["looks.csv %s: a short name (for phones) of at most 8 characters" % l["look"] for l in rows("looks.csv") if not 0 < len(l.get("short") or "") <= 8]
    bad += ["looks.csv %s: a tribute needs an https link to where its story is told" % l["look"] for l in rows("looks.csv")
            if (l.get("tribute") or "").strip() and not (l.get("tribute_href") or "").startswith("https://")]
    sp = rows("sprite.csv")
    if len({len(r["pixels"]) for r in sp}) != 1 or any(set(r["pixels"]) - set(PALETTE) for r in sp):
        bad.append("sprite.csv rows must be equal widths of the letters %s" % "".join(PALETTE))
    return bad


def data():
    parts, demos, _ = entry.load()
    rooms = []
    for r in rows("rooms.csv"):
        p = next(x for x in parts if x["id"] == r["part"])
        rooms.append({**r, "name": p["name"], "aside": p["aside"], "line": p["line"], "inside": p["inside"], "stand": p["stand"],
                      "more": p["more"], "colour": p["colour"],
                      "demos": [{"title": d["title"], "src": d["src"], "about": d["about"]} for d in demos if d["where"] == r["part"]]})
    return {"rooms": rooms, "garage": rows("garage.csv"), "looks": rows("looks.csv"), "tiger": tiger(), "sprite": [r["pixels"] for r in rows("sprite.csv")], "palette": PALETTE,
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
