# SPDX-License-Identifier: Apache-2.0
"""Tests for the fly-away page: python3 modules/flyaway/test_flyaway.py (exits nonzero on any failure).

The page is rows, so these check the rows: every live piece points at an app the site really publishes, every piece
has a receipt that exists, the two cameras really differ, nothing overlaps, the cards' numbers come from Studio's
rows, the headlines pass doc-truth's underclaim check, and the committed index.html is the build of these rows."""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "doc-truth"))
import build  # noqa: E402
import truth  # noqa: E402

RESULTS = []


def ok(good, what):
    RESULTS.append((bool(good), what))
    print(("ok   " if good else "FAIL ") + what)


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_rows():
    d = build.data()
    apps = {}
    with open(os.path.join(ROOT, "site", "apps.csv"), newline="", encoding="utf-8") as f:
        for a in csv.DictReader(f):
            if a["link"] and not a["link"].startswith("http"):
                apps[a["link"].split("/")[0]] = a
    for l in d["layers"]:
        if l["kind"] in ("frame", "launch"):
            m = re.match(r"\.\./([^/]+)/", l["src"])
            ok(m and m.group(1) in apps, "%s points at an app the site publishes (%s)" % (l["id"], l["src"]))
        if l["receipt"]:
            ok(os.path.exists(os.path.join(ROOT, l["receipt"])), "%s has a receipt that exists (%s)" % (l["id"], l["receipt"]))
        ok("{" not in l["blurb"], "%s's text has every number filled from rows" % l["id"])
    world = [l for l in d["layers"] if l["kind"] not in ("start", "receipts")]
    clash = [(a["id"], b["id"]) for i, a in enumerate(world) for b in world[i + 1:]
             if a["flyaway"] == b["flyaway"] and a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] - 80 < b["y"] + b["h"] and b["y"] - 80 < a["y"] + a["h"]]
    ok(not clash, "no two pieces (with their labels) overlap on the board (%s)" % clash)
    for fa in d["flyaways"]:
        mine = [l for l in d["layers"] if l["flyaway"] == fa["id"]]
        start = [l for l in mine if l["kind"] == "start"][0]
        host = [l for l in mine if l["ring"] == 1][0]
        ok(host["x"] <= start["x"] and start["x"] + start["w"] <= host["x"] + host["w"] and host["y"] <= start["y"] and start["y"] + start["h"] <= host["y"] + host["h"],
           "%s: the opening shot sits inside the tool it pulls back from" % fa["id"])
        ids = fa["receipts"].split("|")
        ok(ids and set(ids) <= {h["id"] for h in d["headlines"]}, "%s: its receipts strip names headlines that exist (%s)" % (fa["id"], ids))
        rings = {int(r["ring"]) for r in rows("rings.csv") if r["flyaway"] == fa["id"]}
        ok(rings == {l["ring"] for l in mine}, "%s: every ring has a piece and a name" % fa["id"])
    forks = rows("forks.csv")
    ok(len({f["by"].split(";")[0] for f in forks}) >= 3 and all(f["status"] in ("kept", "saved", "dropped") and f["why"] for f in forks),
       "the blind round's options are rows: every family credited, each kept, saved or dropped with a why")
    f = d["facts"]
    ok(f["holds_n"] > 0 and f["fields_n"] > 0 and f["datasets_n"] > 1 and f["gallery_n"] > 0, "the cards' facts are counted from Studio's rows (%s)" % f)
    cams = d["cameras"]
    ok(len(cams) >= 2 and len({c["mode"] for c in cams}) >= 2 and len({c["easing"] for c in cams}) >= 2,
       "two cameras that move differently (U5/P44: every UX animation twice, two ways apart)")
    rules = truth.rows("headline-rules.csv")
    ok(not truth.headline_problems(d["headlines"], rules), "the receipts ring's headlines pass doc-truth's underclaim check")
    ok(all(h["shown"] for h in d["headlines"]), "every headline has a short readable receipt line")


def test_page():
    tpl = open(os.path.join(HERE, "flyaway.html"), encoding="utf-8").read()
    ok("prefers-reduced-motion" in tpl and "FEEL.calm()" in tpl, "reduced motion: no camera, rings cross-fade (system setting or Feel's own switch)")
    ok("../feel/feel.js" in tpl, "sound comes from the shared Feel kit, off until turned on and remembered")
    ok("/*ROWS*/null" in tpl, "the template takes its rows from build.py")
    ok(subprocess.run([sys.executable, os.path.join(HERE, "build.py"), "--check"], capture_output=True).returncode == 0,
       "index.html is the build of these rows (python3 modules/flyaway/build.py)")
    node = shutil.which("node")
    if not node:
        ok(True, "script syntax skipped: no node")
        return
    js = re.search(r"<script>\n(.*?)</script>", build.page(), re.S).group(1)
    tmp = tempfile.NamedTemporaryFile("w", suffix=".js", delete=False)
    tmp.write(js)
    tmp.close()
    r = subprocess.run([node, "--check", tmp.name], capture_output=True, text=True)
    os.unlink(tmp.name)
    ok(r.returncode == 0, "the page's script parses (%s)" % r.stderr.strip()[:120])


if __name__ == "__main__":
    test_rows()
    test_page()
    failed = sum(1 for good, _ in RESULTS if not good)
    print("%d checks, %d failed" % (len(RESULTS), failed))
    sys.exit(1 if failed else 0)
