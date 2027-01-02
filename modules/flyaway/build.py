#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build the fly-away page from rows: python3 modules/flyaway/build.py [--out PATH] [--check]

Reads rows/flyaways.csv, rows/rings.csv, rows/layers.csv and rows/cameras.csv here, the underclaim headlines in
tools/doc-truth/rows/headlines.csv, and the facts its cards quote from Studio's own rows (holds, fields, datasets,
demos). Writes index.html beside this file (or --out). --check exits 1 if the committed index.html is stale.
Standard library only."""
import csv
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SUITE = os.path.join(ROOT, "semantic-layer", "ux", "suite", "rows")
REPO = "https://github.com/Free-William/Derpybase/blob/master/"
sys.path.insert(0, os.path.join(ROOT, "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def facts(dataset="gb-attendance"):
    """Numbers the cards quote, counted from the rows Studio itself reads, so a card can't drift from the tool."""
    holds = [r for r in rows(os.path.join(SUITE, "holds-examples.csv")) if r["dataset"] == dataset]
    fields = [r for r in rows(os.path.join(SUITE, "fields-examples.csv")) if r["dataset"] == dataset]
    sets = set()
    for p in glob.glob(os.path.join(SUITE, "datasets-*.csv")):
        sets.update(r["id"] for r in rows(p))
    return {"holds_n": len(holds), "hold_reason": holds[0]["reason"] if holds else "",
            "fields_n": len(fields), "datasets_n": len(sets),
            "gallery_n": len(rows(os.path.join(SUITE, "gallery.csv"))),
            "world_rows": "{:,}".format(len(rows(os.path.join(os.path.dirname(SUITE), "data", "world.csv"))))}


def data():
    f = facts()
    layers = rows(os.path.join(HERE, "rows", "layers.csv"))
    for l in layers:
        for k in ("ring", "x", "y", "w", "h"):
            l[k] = int(l[k])
        l["blurb"] = l["blurb"].format(**f)
        l["receipt_url"] = REPO + l["receipt"] if l["receipt"] else ""
    heads = rows(os.path.join(ROOT, "tools", "doc-truth", "rows", "headlines.csv"))
    for h in heads:
        path, _, frag = h["receipt"].partition("#")
        h["receipt_url"] = REPO + path + ("#" + frag if frag else "")
        fl, got = float(h["floor"]), float(h["measured"])
        h["gap"] = round(got / fl if h["direction"] == "higher" else fl / got, 1)
    return {"flyaways": rows(os.path.join(HERE, "rows", "flyaways.csv")), "forks": rows(os.path.join(HERE, "rows", "forks.csv")),
            "rings": rows(os.path.join(HERE, "rows", "rings.csv")), "live": rows(os.path.join(HERE, "rows", "live.csv")),
            "cameras": rows(os.path.join(HERE, "rows", "cameras.csv")),
            "layers": layers, "headlines": heads, "facts": f}


def look_css(look):
    """The page's colours and type are a Feel look (semantic-layer/ux/feel/looks.csv), written as its --f-* values."""
    vals = [r for r in rows(os.path.join(ROOT, "semantic-layer", "ux", "feel", "looks.csv")) if r["look"] == look]
    if not vals:
        raise SystemExit("flyaway: no look %r in feel/looks.csv" % look)
    return ":root { %s }" % " ".join("--%s: %s;" % (r["var"], r["value"]) for r in vals)


def page():
    d = data()
    return pagekit.fill(pagekit.read(os.path.join(HERE, "flyaway.html")),
                        {"/*LOOK*/": look_css(d["flyaways"][0]["look"]), "/*ROWS*/null": pagekit.js(d, ensure_ascii=False, separators=(",", ":"))},
                        "flyaway.html")


def main(argv):
    out = os.path.join(HERE, "index.html")
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    text = page()
    if "--check" in argv:
        with open(out, encoding="utf-8") as f:
            same = f.read() == text
        print("index.html is %s" % ("current" if same else "stale: run python3 modules/flyaway/build.py"))
        return 0 if same else 1
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
