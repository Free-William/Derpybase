# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""build_bi: write a Report Workshop design's proved tiles as a Tableau workbook and a Power BI project.

An adapter and nothing more. What is written is decided by rows: only a tile the pack computes as certified (its
mapping clean, its check passed) goes into the files, and every other tile goes into the receipt with its reason.
The files come from writers the repo already has: the kernel's round-trip writers for the data source, the sheets,
the model and the report, and bi-your-layer's dashboard writer for the Tableau zones (run in a browser, where it
lives). Before anything is saved, the kernel's reference evaluator must give, for each tile, exactly what the tile's
check gave: the model in the files is held to the numbers that were proved.

  python modules/workshop-bi/build_bi.py DATA_FOLDER OUT_FOLDER --dir STORE [--design design:a] [--sql FILE.sql] [--name "Report name"]

DATA_FOLDER holds the tables as CSV; --sql names the file whose CREATE VIEW statements define the datasets."""
import json
import os
import re
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
for p in ("paper-trail", "trace"):
    sys.path.insert(0, os.path.join(HERE, "..", p))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import bi_roundtrip as b  # noqa: E402
import prove  # noqa: E402
from paper_trail import rowapp  # noqa: E402

PACK = os.path.join(HERE, "..", "workshop", "pack")
WRITERS = os.path.join(HERE, "..", "bi-your-layer", "writers.js")
PBI_TYPE = {"bar": "column", "table": "table", "number": "card"}   # marks the report writer has a visual for
JS = """const {chromium} = require('playwright');
(async () => { const [writers, twb, dash] = process.argv.slice(1); const fs = require('fs');
  const br = await chromium.launch(); const p = await br.newPage(); await p.addScriptTag({path: writers});
  const out = await p.evaluate(([t, d]) => YLW.tableauDashboard(t, d), [fs.readFileSync(twb, 'utf8'), JSON.parse(dash)]);
  fs.writeFileSync(twb, out); await br.close(); })();"""


def model(ents, tiles, data, sql):
    """The kernel's model for the datasets the tiles read: columns from the store's column rows, rows from the data
    folder through the SQL's own views, measures from the semantic fields' own expressions."""
    db = prove.tables(data)
    if sql:
        db.set_authorizer(None)
        with open(sql, encoding="utf-8") as f:
            for stmt in (s.strip() for s in f.read().split(";")):
                if re.search(r"^\s*CREATE VIEW", re.sub(r"--[^\n]*", "", stmt), re.I | re.M):
                    try:
                        db.execute(stmt)
                    except prove.sqlite3.Error as e:   # a view that can't be made is one no proved tile can read
                        print("view not made: %s" % e)
    ir = b.new_ir(ents[tiles[0]["design"]]["name"])
    for t in tiles:
        target = ents[ents[t["mapping"]]["target"]]
        ds = ents[target["dataset"]]
        if not any(x["name"] == ds["name"] for x in ir["tables"]):
            cols = sorted((e["name"] for e in ents.values() if e.get("kind") == "column" and e.get("dataset") == ds["id"]))
            cur = db.execute('SELECT %s FROM "%s"' % (", ".join('"%s"' % c for c in cols), ds["name"]))
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            ir["tables"].append({"name": ds["name"], "description": ds.get("grain", ""), "source": {"kind": "csv", "file": ds["name"] + ".csv"},
                                 "rows": rows, "measures": [], "columns": [
                                     {"name": c, "datatype": "int64" if rows and all(isinstance(r[c], int) for r in rows) else "string",
                                      "role": "dimension"} for c in cols]})
        table = b.table(ir, ds["name"])
        name = re.sub(r"^.*\[(.*)\]$", r"\1", target["name"])
        if not any(m["name"] == name for m in table["measures"]):
            formula, why = b.dax_to_formula(ir, target["expression"])
            if not formula:
                raise ValueError("%s: its field's expression can't be read as a measure (%s)" % (t["id"], why))
            table["measures"].append({"name": name, "formula": formula,
                                      "description": "%s Requirement: “%s”" % (target["expression"], ents[t["mapping"]]["wording"])})
        t["measure"], t["by_ref"] = name, t.get("by", "")
    return ir


def main(argv):
    argv, opt = list(argv), {"design": "design:a", "pack": PACK}
    for flag in ("dir", "pack", "design", "sql", "name"):
        if "--" + flag in argv:
            i = argv.index("--" + flag)
            opt[flag] = argv[i + 1]
            del argv[i:i + 2]
    if len(argv) != 2 or not opt.get("dir"):
        print(__doc__)
        return 2
    data, out = argv
    conn, built = rowapp.build(opt["pack"], opt["dir"])
    ents, incoming, outgoing = rowapp.state(conn, approved=True)   # a proposed row is never read
    rowapp.compute(ents, {"today": built["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing}, built["computed"])
    mine = sorted((e for e in ents.values() if e.get("kind") == "tile" and e.get("design") == opt["design"]), key=lambda e: e["id"])
    if not mine:
        raise ValueError("no approved tile in %s" % opt["design"])
    receipt, tiles = [], []
    for t in mine:
        if t["certified"] != "yes":
            receipt.append((t, "left out", t["why_held"]))
        elif t.get("mark") not in PBI_TYPE or not t.get("by"):
            receipt.append((t, "left out", "proved, but a %s tile has no sheet to be written as yet" % t.get("mark")))
        elif "|" in t["by"]:
            receipt.append((t, "left out", "proved, but BI export supports one breakdown column per tile"))
        else:
            tiles.append(t)
    if not tiles:
        raise ValueError("no tile of %s may be drawn yet, so no file is written" % opt["design"])
    ir = model(ents, tiles, data, opt.get("sql"))
    ir["name"] = opt.get("name") or ir["name"]
    for t in tiles:   # the files' own model must give what the check gave, or nothing is saved
        got = b.evaluate(ir, t["measure"], t["by_ref"])
        said = "; ".join("%s | %s" % (k, int(v["value"]) if float(v["value"]).is_integer() else v["value"]) for k, v in got.items())
        if said != t["shown"]:
            raise ValueError("%s: the model gives %s but its check proved %s" % (t["id"], said, t["shown"]))
        receipt.append((t, "written", "the model gives %s, as its check proved" % said))
    os.makedirs(out, exist_ok=True)
    name = b._safe_file(ir["name"])
    slots = [[float(x) for x in t["slot"].split()] for t in tiles]
    # Tableau: the kernel's workbook, one sheet per tile; then bi-your-layer's dashboard writer places the zones
    sheets = b.tableau_sheets(ir, [(t["measure"], t["by_ref"]) for t in tiles])
    for s, t in zip(sheets, tiles):
        s["name"] = t["name"]
    twb = os.path.join(out, name + ".twb")
    with open(twb, "w", encoding="utf-8") as f:
        f.write(b.to_twb(ir, sheets=sheets))
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", "-e", JS, WRITERS, twb, json.dumps({"title": ir["name"], "slots": slots, "sheets": [t["name"] for t in tiles]})],
                       capture_output=True, text=True, env=env, timeout=120)
    if r.returncode:
        raise ValueError("the dashboard writer did not run (node with Playwright is needed): %s" % (r.stderr or r.stdout)[-300:])
    with zipfile.ZipFile(os.path.join(out, name + ".twbx"), "w", zipfile.ZIP_DEFLATED) as z:
        with open(twb, encoding="utf-8") as f:
            b._zip_add(z, name + ".twb", f.read())
        for fn, text in sorted(b.tableau_data_files(ir).items()):
            b._zip_add(z, fn, text)
    os.remove(twb)
    # Power BI: the kernel's project, one visual per tile, in the tile's own slot on a 1280 by 720 page
    b.write_pbip(ir, os.path.join(out, "powerbi"), report={"pages": [{"name": "Dashboard", "visuals": [
        {"type": PBI_TYPE[t["mark"]], "title": t["name"], "category": [t["by_ref"]], "values": [t["measure"]], "sort": "category",
         "x": round(20 + s[0] * 1240), "y": round(20 + s[1] * 680), "w": round(s[2] * 1240) - 10, "h": round(s[3] * 680) - 10}
        for t, s in zip(tiles, slots)]}]})
    with open(os.path.join(out, "receipt.md"), "w", encoding="utf-8") as f:
        f.write("# %s: what was written\n\nFrom approved rows only. Not opened in Tableau or Power BI Desktop yet.\n\n| Tile | | Mapping | Check | Why |\n|---|---|---|---|---|\n" % ir["name"])
        for t, what, why in sorted(receipt, key=lambda x: x[0]["id"]):
            f.write("| %s | %s | %s | %s | %s |\n" % (t["name"], what, t.get("mapping") or "none", t.get("check") or "none", why.replace("|", "/")))
            print("%-8s %s: %s" % (what, t["id"], why))
        f.write("\n## What the files connect to\n\nNothing outside themselves. The Tableau workbook reads only the CSV packed inside it (%s). "
                "The Power BI project carries the same rows inside its model, so it reads no file and no server. Neither holds a login, a server name or a live query.\n"
                % ", ".join(sorted(b.tableau_data_files(ir))))
    print("files: %s" % out)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError, KeyError) as e:
        print("not done: %s" % e)
        sys.exit(3)
