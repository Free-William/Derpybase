#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Check the files the page saved, as a second reader (no browser code here): what test_your_layer.js downloaded.

  python check_saved.py SAVED_DIR BASE_DIR

SAVED_DIR holds the four downloads plus run.json (the approved rows per tool and the dashboard the person laid out).
Prints one line per check and exits 1 if any fails. The checks:

Tableau, the data source (.tds): the same file T1b writes for the same rows (canonical XML), T1b's untouched() (no name,
  calculation, type, connection or relationship moved), every column name kept, and the shape check passes.
Tableau, the workbook (.twbx): a zip with the .twb and the five CSVs; its data source equals T1b's write-back of the base
  workbook for the same rows; exactly one dashboard, named as laid out, whose zones are the chosen sheets in their
  slots, inside the dashboard and not overlapping; only the chosen worksheets remain, each still reading fields the
  data source has; the shape check passes but for R6 on the packaged CSVs, the round trip writer's choice since
  BEAST-Claude's Habitat 534 (it fails the same way on the base workbook); the XSD finds nothing the base doesn't.
Power BI, your model (zip): the semantic model is byte for byte what P1b writes for the same rows; P1b reads it back
  with the same names, expressions, partitions and relationships; the dashboard page holds exactly the chosen visuals
  inside the page, not overlapping; every report JSON passes Microsoft's schemas (DERPY_PBIR_SCHEMAS); TOM loads it
  (DERPY_TOMCHECK).
Power BI, the demo copy (zip): the same edits on the copy that carries the rows (every table file equal to your model's
  but for its partition), and TOM loads it.
"""
import csv
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
import your_layer as YL  # noqa: E402
import twin  # noqa: E402

ROOT = YL.ROOT
I, P = YL.I, YL.P
CHECK = os.path.join(ROOT, "tools", "bi-check")
RESULTS = []
SKIPS = []
# read layouts.csv here, not through the page or the builder: a second reader of where each space is
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layouts.csv"), newline="", encoding="utf-8") as _f:
    LAYOUTS = {r["id"]: [[float(v) for v in sl.split()] for sl in r["slots"].split("|")] for r in csv.DictReader(_f)}


def skip(what):
    SKIPS.append(what)
    print("skip " + what)


def near(got, want, tol):
    return all(abs(g - w) <= tol for g, w in zip(got, want))


def ok(name, cond, why=""):
    RESULTS.append(bool(cond))
    print("%s %s%s" % ("ok  " if cond else "FAIL", name, "" if cond else "  (%s)" % why))
    return cond


def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def shape_errors(path):
    _c, out = run(sys.executable, os.path.join(CHECK, "tableau_shape_check.py"), path)
    return [l.strip() for l in out.splitlines() if l.startswith("    ")]


def zones_overlap(rects):
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]:
                return True
    return False


def tableau(saved, base, runj):
    ap = runj["tableau"]["approved"]
    dash = runj["tableau"]["dash"]
    tds_path = os.path.join(saved, YL.TDS)
    tds = open(tds_path, encoding="utf-8").read()
    py, _rep = twin.tableau_twin(os.path.join(base, YL.TDS), ap)
    ok("tds: same file T1b writes for the same rows", twin.canon(tds) == twin.canon(py))
    orig = open(os.path.join(base, YL.TDS), encoding="utf-8").read()
    u = I.untouched(orig, tds)
    ok("tds: no name, calculation, type, connection or relationship moved", not u, "; ".join(u[:3]))
    names = lambda t: {c.get("name") for c in ET.fromstring(t.encode("utf-8")).iter("column")}
    ok("tds: every column name kept", names(orig) <= names(tds))
    errs = shape_errors(tds_path)
    ok("tds: shape check", not errs, "; ".join(errs[:3]))
    caps = {f["name"]: f["caption"] for f in I.inventory(I.load(tds_path)["ds"])["fields"]}
    want = {r["subject"][6:]: r["value"] for r in ap if r["attr"] == "caption" and r["origin"] == "person"}
    ok("tds: the person's own captions are in the file", all(caps.get(k) == v for k, v in want.items()), str({k: (caps.get(k), v) for k, v in want.items()}))

    twbx = os.path.join(saved, YL.WORKBOOK + ".twbx")
    z = zipfile.ZipFile(twbx)
    ok("twbx: a valid zip, local headers and directory agreeing", zip_sound(twbx))
    nm = sorted(z.namelist())
    ok("twbx: the workbook and its five CSVs", nm == sorted([YL.WORKBOOK + ".twb"] + ["Data/derpy/%s.csv" % t for t in ("dim_member", "dim_month", "dim_payer", "dim_provider", "fct_claim")]), str(nm))
    twb = z.read(YL.WORKBOOK + ".twb").decode("utf-8")
    tmp = tempfile.mkdtemp(prefix="yl-saved-")
    try:
        tp = os.path.join(tmp, YL.WORKBOOK + ".twb")
        open(tp, "w", encoding="utf-8").write(twb)
        root = ET.fromstring(twb.encode("utf-8"))
        pyw, _r = twin.tableau_twin(os.path.join(base, YL.WORKBOOK + ".twb"), ap)
        ds_js = root.find("datasources/datasource")
        ds_py = ET.fromstring(pyw.encode("utf-8")).find("datasources/datasource")
        ok("twbx: its data source is T1b's write-back for the same rows", twin.canon(ET.tostring(ds_js, encoding="unicode")) == twin.canon(ET.tostring(ds_py, encoding="unicode")))
        dbs = root.findall("dashboards/dashboard")
        ok("twbx: exactly one dashboard", len(dbs) == 1, str(len(dbs)))
        db = dbs[0]
        wsn = [w.get("name") for w in root.findall("worksheets/worksheet")]
        ok("twbx: dashboard named as laid out", db.get("name") == dash["title_written"], "%r vs %r" % (db.get("name"), dash["title_written"]))
        ok("twbx: only the chosen worksheets remain, in order", wsn == [s for s in dash["all_sheets"] if s in dash["sheets"]], str(wsn))
        zs = [zz for zz in db.iter("zone") if zz.get("name")]
        ok("twbx: the dashboard's zones are the chosen sheets, slot by slot", [zz.get("name") for zz in zs] == dash["sheets"], str([zz.get("name") for zz in zs]))
        rects = [tuple(int(zz.get(k)) for k in ("x", "y", "w", "h")) for zz in zs]
        ok("twbx: zones inside the dashboard, none overlapping", all(0 <= x and 0 <= y and x + w <= 100000 and y + h <= 100000 and w > 0 and h > 0 for x, y, w, h in rects) and not zones_overlap(rects), str(rects))
        # where you put each sheet: its zone sits where layouts.csv puts that space (below the title band)
        want = [LAYOUTS[dash["layout"]][i] for i in dash["slots"]]
        got = [(x / 1e5, (y / 1e5 - 0.08) / 0.92, w / 1e5, h / 1e5 / 0.92) for x, y, w, h in rects]
        ok("twbx: each zone sits in the space it was put in (layouts.csv)", len(got) == len(want) and all(near(g, wt, 0.04) for g, wt in zip(got, want)), "%s vs %s" % ([tuple(round(v, 3) for v in g) for g in got], want))
        # Tableau 2026.3 refuses a dashboard attribute its schema doesn't declare (BEAST 559: enable-sort-zone-taborder, bare)
        ok("twbx: the dashboard carries only attributes Desktop declares", set(db.attrib) <= {"name"}, str(sorted(db.attrib)))
        ids = [zz.get("id") for zz in db.iter("zone")]
        ok("twbx: zone ids unique", len(ids) == len(set(ids)))
        wins = [(w.get("class"), w.get("name")) for w in root.findall("windows/window")]
        ok("twbx: a window per sheet and one for the dashboard, which opens first",
           sorted(n for c, n in wins if c == "worksheet") == sorted(dash["sheets"]) and [n for c, n in wins if c == "dashboard"] == [db.get("name")]
           and [w.get("name") for w in root.findall("windows/window") if w.get("maximized") == "true"] == [db.get("name")], str(wins))
        have = {c.get("name") for c in ds_js.findall("column")}
        missing = [c.get("name") for w in root.findall("worksheets/worksheet") for c in w.iter("column") if c.get("name") not in have and not c.get("name", "").startswith("[__tableau")]
        ok("twbx: every field a sheet reads is in the data source", not missing, str(missing[:5]))
        base_errs = set(e.split(": ", 1)[-1] for e in shape_errors(os.path.join(base, YL.WORKBOOK + ".twb")))
        errs = [e for e in shape_errors(twbx) if e.split(": ", 1)[-1] not in base_errs]
        ok("twbx: shape check (nothing beyond the base workbook's known R6)", not errs, "; ".join(errs[:3]))
        xsd = os.environ.get("DERPY_TWB_XSD")
        if xsd:
            def xerrs(p):
                _c, out = run(sys.executable, os.path.join(CHECK, "twb_xsd_check.py"), xsd, p)
                return {re.sub(r"^.*?:\d+:\d+:", "", l.strip()) for l in out.splitlines() if "ERROR" in l}
            new = xerrs(tp) - xerrs(os.path.join(base, YL.WORKBOOK + ".twb"))
            ok("twbx: Tableau's XSD finds nothing the base workbook doesn't (advisory)", not new, "; ".join(sorted(new)[:3]))
        else:
            skip("twbx XSD (set DERPY_TWB_XSD to the schemas folder)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def zip_sound(path):
    """testzip() reads the central directory; an unzipper may trust the local headers instead, so both must agree."""
    import struct
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            return False
        raw = open(path, "rb").read()
        for i in z.infolist():
            sig, crc, csize, usize = struct.unpack("<I10xIII", raw[i.header_offset:i.header_offset + 26])
            if sig != 0x04034b50 or crc != i.CRC or usize != i.file_size:
                return False
    return True


def unzip(path, dest):
    ok("%s: a valid zip, local headers and directory agreeing" % os.path.basename(path), zip_sound(path))
    with zipfile.ZipFile(path) as z:
        z.extractall(dest)


def tom(defn):
    exe = os.environ.get("DERPY_TOMCHECK")
    if not exe:
        return None
    p = subprocess.run(["dotnet", exe, defn] if exe.endswith(".dll") else [exe, defn], capture_output=True, text=True)
    if not p.stdout.strip().startswith("{"):
        return {"errors": [(p.stderr.strip().splitlines() or ["?"])[0]]}
    return json.loads(p.stdout)


def powerbi(saved, base, runj):
    ap = runj["powerbi"]["approved"]
    dash = runj["powerbi"]["dash"]
    name = YL.TM.NAME
    tmp = tempfile.mkdtemp(prefix="yl-saved-pbi-")
    try:
        mine = os.path.join(tmp, "mine")
        unzip(os.path.join(saved, name + " - your model, edited in place.zip"), mine)
        demo = os.path.join(tmp, "demo")
        unzip(os.path.join(saved, name + " - dashboard (rows inside).zip"), demo)
        out = os.path.join(tmp, "py")
        twin.pbi_twin(os.path.join(base, "pbi-team"), ap, out)
        sm = name + ".SemanticModel"
        diffs = []
        for f in sorted(glob.glob(os.path.join(out, sm, "**", "*"), recursive=True)):
            if os.path.isfile(f):
                rel = os.path.relpath(f, out)
                if not os.path.exists(os.path.join(mine, rel)) or open(f, "rb").read() != open(os.path.join(mine, rel), "rb").read():
                    diffs.append(rel)
        ok("your model: the semantic model is byte for byte what P1b writes", not diffs, str(diffs[:3]))
        inv0, inv1 = P.load(os.path.join(base, "pbi-team", name + ".pbip")), P.load(os.path.join(mine, name + ".pbip"))
        ok("your model: names, expressions, partitions and relationships unchanged", P._sig(inv0) == P._sig(inv1))
        for tag, root in (("your model", mine), ("demo copy", demo)):
            pdir = os.path.join(root, name + ".Report", "definition", "pages")
            pages = json.load(open(os.path.join(pdir, "pages.json")))
            ok("%s: the dashboard page opens first" % tag, pages["activePageName"] == YL.PBI_PAGE and YL.PBI_PAGE in pages["pageOrder"])
            pj = json.load(open(os.path.join(pdir, YL.PBI_PAGE, "page.json")))
            ok("%s: the page is named as laid out" % tag, pj["displayName"] == ((dash["title"] or "").strip() or "Dashboard"), pj["displayName"])
            vis = sorted(glob.glob(os.path.join(pdir, YL.PBI_PAGE, "visuals", "*", "visual.json")))
            got = sorted(os.path.basename(os.path.dirname(v)) for v in vis)
            ok("%s: exactly the chosen visuals" % tag, got == sorted(dash["visuals"]), str(got))
            rects, at = [], {}
            for v in vis:
                pos = json.load(open(v))["position"]
                rects.append((pos["x"], pos["y"], pos["width"], pos["height"]))
                at[os.path.basename(os.path.dirname(v))] = (pos["x"] / pj["width"], pos["y"] / pj["height"], pos["width"] / pj["width"], pos["height"] / pj["height"])
            want = {vid: LAYOUTS[dash["layout"]][i] for vid, i in zip(dash["visuals"], dash["slots"])}
            ok("%s: each visual sits in the space it was put in (layouts.csv)" % tag, set(at) == set(want) and all(near(at[k], want[k], 0.05) for k in want),
               "%s vs %s" % ({k: tuple(round(x, 3) for x in v) for k, v in at.items()}, want))
            ok("%s: visuals inside the page, none overlapping" % tag, all(x >= 0 and y >= 0 and x + w <= pj["width"] and y + h <= pj["height"] for x, y, w, h in rects) and not zones_overlap(rects), str(rects))
            ok("%s: the team's own page is still there" % tag, os.path.exists(os.path.join(pdir, "overview", "visuals", "paid", "visual.json")))
            sch = os.environ.get("DERPY_PBIR_SCHEMAS")
            if sch:
                c, outp = run(sys.executable, os.path.join(CHECK, "pbir_schema_check.py"), sch, root)
                ok("%s: every report JSON passes Microsoft's schemas" % tag, c == 0 and "FAIL" not in outp, "\n".join(l for l in outp.splitlines() if "FAIL" in l)[:300])
            else:
                skip("%s PBIR schemas (set DERPY_PBIR_SCHEMAS)" % tag)
            t = tom(os.path.join(root, sm, "definition"))
            if t is None:
                skip("%s TOM (set DERPY_TOMCHECK)" % tag)
            else:
                ok("%s: Microsoft's TOM loads the model" % tag, not t.get("errors"), str(t.get("errors"))[:300])
        # the demo copy carries the same edits: every table file equal to yours once its partition is set aside
        def no_part(text):
            lines, objs = text.split("\n"), P.parse_objects(text.split("\n"))
            for o in sorted([o for o in objs if o["kind"] == "partition"], key=lambda o: -o["decl"]):
                del lines[o["decl"]:o["end"]]
            return "\n".join(lines)
        same = all(no_part(open(f, encoding="utf-8").read()) == no_part(open(f.replace(mine, demo), encoding="utf-8").read())
                   for f in glob.glob(os.path.join(mine, sm, "definition", "tables", "*.tmdl")))
        ok("demo copy: the same edits as your model, partitions aside", same)
        inv2 = P.load(os.path.join(demo, name + ".pbip"))
        ok("demo copy: rows inside every team table", all("Binary.Decompress" in open(os.path.join(demo, sm, "definition", t["file"]), encoding="utf-8").read()
                                                            for t in inv2["tables"] if not t["auto_date"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(saved, base):
    runj = json.load(open(os.path.join(saved, "run.json"), encoding="utf-8"))
    tableau(saved, base, runj)
    powerbi(saved, base, runj)
    print("%d of %d checks pass%s" % (sum(RESULTS), len(RESULTS), "; %d skipped: %s" % (len(SKIPS), ", ".join(SKIPS)) if SKIPS else ""))
    # YL_STRICT=1: a skipped validator is a failure (what the README's counts assume)
    return all(RESULTS) and not (SKIPS and os.environ.get("YL_STRICT") == "1")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 2:
        sys.exit(__doc__)
    sys.exit(0 if main(*a) else 1)
