#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Studio <-> Power BI and Tableau, end to end (DRAFT). Standard library only.

  python bi_demo.py export-studio OUT [--model studio-model.json] [--cutoff CUT-FINAL] [--audience internal]
                    [--tableau-target 2025.1|2026.1|2026.3] [--tableau-flavor modern|flagged] [--data-folder DIR]
                    [--tableau-split per-fact|multi-fact]
      Studio's model -> OUT/powerbi (a .pbip project with a report page, plus model.bim) and OUT/tableau (.twb, one
      .tds and .tdsx per fact), compatibility receipts (receipt-*.md/json) and witness.json (reference results to
      compare once the files are opened). --model takes the studio-model.json Studio's export tab downloads, so
      edits made in the browser (names, folders) are compiled too. --tableau-split multi-fact (opt-in, Tableau
      2024.2.1+) writes ONE Tableau data source with every fact, so PMPM and claims per 1,000 travel, guarded.
  python bi_demo.py import FILE OUT
      A .bim, TMDL folder, .tds, .twb or .tdsx -> OUT/inventory.md (recognized / opaque / unresolved), OUT/ir.json,
      the gathering pack (OUT/gather/), and the model compiled to the OTHER tool with its receipt.
  python bi_demo.py synthesize IR.json PROFILE.csv OUT [--effort 1]
      Gathered results -> a SYNTHETIC dataset shaped like them, exported to both tools (labelled SYNTHETIC).
  python bi_demo.py fixture OUT
      Codex 929's three-state fixture, exported to both tools, with its witness.
  python bi_demo.py studio-payload STUDIO_HTML
      Rebuild the Power BI / Tableau tab's embedded downloads inside studio.html (embed.py runs this).
"""
import base64
import io
import json
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bi_roundtrip as b  # noqa: E402
import bi_flex  # noqa: E402


def _read(path, encoding=None):
    """The whole file, closed at once (audit3 CX-16: a bare open().read() left ResourceWarnings in the evidence log)."""
    with open(path, encoding=encoding) as f:
        return f.read()

STUDIO = os.path.join(HERE, "..", "semantic-layer", "ux", "studio.html")
FIX = os.path.join(HERE, "fixtures", "bi")
DASH = {"pages": [{"name": "Studio dashboard", "visuals": [
    {"type": "column", "title": "Paid amount by payer", "category": ["Payer.payer"], "values": ["paid"]},
    {"type": "line", "title": "Member months by month", "category": ["Calendar.month"], "values": ["mm_any"]},
    {"type": "table", "title": "Paid, its result state and PMPM by payer", "category": ["Payer.payer"], "values": ["paid", "paid state", "pmpm"]},
    {"type": "card", "title": "Held claim chains", "values": ["held_chains"]}]}]}
WITNESS = [("paid", "Payer.payer"), ("pmpm", "Payer.payer"), ("mm_any", "Payer.payer"), ("claim_events", "Calendar.year"), ("held_chains", "Payer.payer"),
           ("paid", "Provider.provider"),   # NW-4: holds aren't placed by provider, so the state must read "unknown"
           ("pmpm_allmm", "Payer.payer"),   # the contribution keeps payer: by Payer it equals PMPM (Heronwood /827, not /2,646)
           ("pmpm", "Plan.plan"), ("pmpm", "Age band.age_band")]   # conformed: PMPM splits by plan and age band, never BLANK


def studio_model(path=STUDIO):
    text = _read(path, encoding="utf-8")
    if path.endswith(".json"):
        return json.loads(text)
    return json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>', text, re.S).group(1))


def receipt_md(r):
    out = ["# Compatibility receipt: %s" % {"powerbi": "Power BI", "tableau": "Tableau"}[r["target"]], "",
           "%s · audience %s%s" % (r["by"], r["audience"], " · SYNTHETIC data" if r["synthetic"] else ""), "",
           ("Target: Tableau %s (file format 18.1, %s features)" % (r["tableau_target"], r["tableau_flavor"]) if r.get("tableau_target")
            else "Data: %s" % r["pbi_data"] if r.get("pbi_data") else ""), "",
           "| Native | Presentation fallback | Blocked |", "|---|---|---|",
           "| %(native)d | %(fallback)d | %(blocked)d |" % r["counts"], "", r["tested"], "",
           "Evidence ladder: " + " → ".join("%s (%s)" % (e["rung"], e["status"]) for e in r.get("evidence", [])), ""]
    for status, title in (("blocked", "Blocked (left out of the file)"), ("fallback", "Presentation fallback"), ("native", "Native")):
        rows = [i for i in r["items"] if i["status"] == status]
        if rows:
            out += ["## " + title, ""] + ["- **%s**: %s" % (i["item"], i["why"]) for i in rows] + [""]
    return "\n".join(out)


def export_all(ir, out, report=None, witness_requests=(), tableau_target=None, flavor="modern", data_folder=None, flex=False):
    """Both targets, receipts and witness, into OUT. Returns the receipts. Power BI rows travel inside the model unless
    data_folder names a folder; Tableau gets a packaged .twbx (opens with data anywhere) beside the loose files."""
    shutil.rmtree(out, ignore_errors=True)
    if data_folder:
        ir = dict(ir, pbi_data_folder=os.path.abspath(data_folder))
    pbi, tab = os.path.join(out, "powerbi"), os.path.join(out, "tableau")
    pbi_ir = ir
    if flex:   # Studio's time-layered Sankey: a live SVG measure and its page in Power BI, a polygon workbook in Tableau
        pbi_ir = bi_flex.add_powerbi(ir)
        report = {"pages": list((report or {}).get("pages") or []) + [bi_flex.powerbi_page(ir)]}
    b.write_pbip(pbi_ir, pbi, report=report)
    with open(os.path.join(pbi, "model.bim"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(b.to_bim(pbi_ir), f, indent=1, ensure_ascii=False)
    os.makedirs(tab, exist_ok=True)
    sheets = b.tableau_sheets(ir, witness_requests) or None
    base = os.path.join(tab, b._safe_file(ir["name"]))
    with open(base + ".twb", "w", encoding="utf-8", newline="\n") as f:
        f.write(b.to_twb(ir, target=tableau_target, sheets=sheets, flavor=flavor))
    b.write_twbx(ir, base + ".twbx", target=tableau_target, sheets=sheets, flavor=flavor)
    for name, text in b.to_tableau_sources(ir, flavor=flavor).items():
        with open(os.path.join(tab, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    b.write_tdsx(ir, base + ".tdsx", flavor=flavor)
    for rel, text in b.tableau_data_files(ir).items():   # loose copies, so the .twb and .tds find Data/derpy beside them
        p = os.path.join(tab, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    recs = {}
    for target in ("powerbi", "tableau"):
        r = b.receipt(ir, target)
        if target == "tableau":
            r["tableau_target"] = tableau_target or b.TABLEAU_DEFAULT_TARGET
            r["tableau_flavor"] = flavor
        else:
            r["pbi_data"] = ("rows read from CSVs in " + ir["pbi_data_folder"]) if ir.get("pbi_data_folder") else "rows embedded in the model (Enter data encoding)"
        recs[target] = r
        b._wjson(os.path.join(out, "receipt-%s.json" % target), r)
        with open(os.path.join(out, "receipt-%s.md" % target), "w", encoding="utf-8", newline="\n") as f:
            f.write(receipt_md(r))
    if witness_requests:
        b._wjson(os.path.join(out, "witness.json"), b.witness(ir, witness_requests))
    if flex:
        bi_flex.export_flex(ir, out, tableau_target, flavor)
    return recs


def contents(folder):
    """What an export folder actually holds, counted from the files written (the BI tab's sentence reads this)."""
    pages, visuals, csvs, sheets, sources = 0, 0, 0, 0, 0
    for root, _dirs, files in os.walk(folder):
        for fn in files:
            if fn == "page.json":
                pages += 1
            elif fn == "visual.json":
                visuals += 1
            elif fn.endswith(".csv"):
                csvs += 1
            elif fn.endswith(".tds"):
                sources += 1
            elif fn.endswith(".twb"):
                sheets += len(re.findall(r"<worksheet ", open(os.path.join(root, fn), encoding="utf-8").read()))
    return {"pages": pages, "visuals": visuals, "csv": csvs, "sheets": sheets, "data_sources": sources}


def _zip_dir(folder):
    buf = io.BytesIO()
    # Entries carry the declared zip date and a fixed order, so the same export packs to the same bytes
    # and rebuilding studio.html leaves the tree clean.
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            for fn in sorted(files):
                p = os.path.join(root, fn)
                with open(p, "rb") as fh:
                    b._zip_add(z, os.path.relpath(p, folder).replace(os.sep, "/"), fh.read())
    return buf.getvalue()


def studio_payload(model, tmp):
    """What Studio's Power BI / Tableau tab shows and offers for download, built from the same model the page
    embeds. Files are zipped and base64-encoded into the page, so the tab works offline like the rest of Studio."""
    ir = b.ir_from_studio(model, cutoff="CUT-FINAL")
    recs = export_all(ir, os.path.join(tmp, "studio"), report=DASH, witness_requests=WITNESS, flex=True)
    sk = bi_flex.Sankey(ir)
    month = bi_flex.witness(sk)["default_month"]
    flex = {"month": month, "survival": bi_flex.SURVIVAL,
            "powerbi_svg": bi_flex.readable_svg(bi_flex.svg(sk, month)),
            "tableau_svg": bi_flex.tableau_look_svg(bi_flex.tableau_geometry(sk), month),
            "measure": bi_flex.FLEX_MEASURE, "steps": [b.caption(c) for _t, c in sk.steps], "of": b.caption(sk.m)}
    pbi = _zip_dir(os.path.join(tmp, "studio", "powerbi"))
    tab = _zip_dir(os.path.join(tmp, "studio", "tableau"))
    imports = []
    for fn in ("foreign_orchard.bim", "foreign_orchard.tds"):
        p = os.path.join(FIX, fn)
        imp = b.import_bim(open(p).read(), fn) if fn.endswith(".bim") else b.import_tableau(p)
        imp["origin"]["path"] = fn
        other = "tableau" if fn.endswith(".bim") else "powerbi"
        b.gather_pack(imp, os.path.join(tmp, "gather-" + fn))
        imports.append({"file": fn, "tool": "Power BI" if fn.endswith(".bim") else "Tableau",
                        "inventory": {k: v for k, v in imp["inventory"].items()},
                        "receipt": b.receipt(imp, other)["counts"], "to": other,
                        "tables": [{"name": t["name"], "columns": len(t["columns"]), "measures": len(t["measures"])} for t in imp["tables"]]})
    gather = _zip_dir(os.path.join(tmp, "gather-foreign_orchard.bim"))
    tables = [{"name": t["name"], "rows": len(t.get("rows") or []), "columns": len(b.visible_columns(ir, t)),
               "measures": [b.caption(m) for m in t.get("measures", [])]} for t in ir["tables"]]
    return {"by": b.VERSION, "cutoff": "CUT-FINAL", "receipts": recs, "tables": tables,
            "contents": {"powerbi": contents(os.path.join(tmp, "studio", "powerbi")), "tableau": contents(os.path.join(tmp, "studio", "tableau"))},
            "opened": b.OPENED, "opened_export": b.OPENED_EXPORT,
            "relationships": len(ir["relationships"]), "holds": len(ir["holds"]),
            "tableau_parts": [p["name"] for p in b.tableau_split(ir)],
            "witness": b.witness(ir, WITNESS), "imports": imports, "flex": flex,
            "files": {"powerbi.zip": base64.b64encode(pbi).decode(), "tableau.zip": base64.b64encode(tab).decode(),
                      "gathering-pack.zip": base64.b64encode(gather).decode()},
            "sizes": {"powerbi.zip": len(pbi), "tableau.zip": len(tab), "gathering-pack.zip": len(gather)},
            "validated": ["Power BI Desktop 2.160, checked by hand on a separate Windows machine (the export as of commit " + b.OPENED_EXPORT + "): the fixture and the Studio model open; every value matches the witness; "
                          "all six state measures read as expected, including 21 of 21 providers 'unknown'",
                          "Tableau Desktop 2026.2 and 2026.3, checked by hand on two separate machines, the same export: the fixture and Studio workbooks open with no "
                          "error, each table shows its own fields, and all five sheets match the witness",
                          "TMDL and .bim loaded and validated by Microsoft's Tabular Object Model (19.84.1); PBIP and PBIR valid against Microsoft's schemas"],
            "not_tested": ["Everything changed in the export since commit " + b.OPENED_EXPORT + " is checked by the kernel tests only, not in "
                           "Desktop: the PMPM chasm guard and contribution measure (2026-12-04), and the launch fixes of 2026-12-04 (the "
                           "contribution denominator that keeps payer and period, conformed Plan and Age band, the Calendar date table, real zeros)",
                           "The Sankey flex: in Desktop, Power BI's picture drew and Tableau's sheet stayed blank; both fixed in "
                           "code on 2026-12-03, not yet re-opened",
                           "Power BI's first refresh of a fresh copy failed once with a Calendar cyclic-reference error, then refreshed cleanly; not yet explained",
                           "Audience, interaction and edits-come-home checks not run in either tool"]}


def embed(studio_html):
    import tempfile
    tmp = tempfile.mkdtemp()
    try:
        text = open(studio_html, encoding="utf-8").read()
        payload = json.dumps(studio_payload(studio_model(studio_html), tmp), separators=(",", ":")).replace("</", "<\\/")
        text2 = re.sub(r'(<script id="bi-export" type="application/json">)(.*?)(</script>)', lambda m: m.group(1) + payload + m.group(3), text, count=1, flags=re.S)
        if text2 == text and "/*BIEXPORT*/" not in text:
            raise SystemExit("studio.html has no bi-export block; rebuild it from app.html")
        with open(studio_html, "w", encoding="utf-8", newline="\n") as f:
            f.write(text2)
        print("embedded the Power BI / Tableau tab payload (%d KB)" % (len(payload) // 1024))
    finally:
        shutil.rmtree(tmp)


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd, args = argv[0], argv[1:]
    opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
    if cmd == "export-studio":
        model = studio_model(opt("--model", STUDIO))
        ir = b.ir_from_studio(model, cutoff=opt("--cutoff", "CUT-FINAL"), audience=opt("--audience", "internal"))
        if opt("--tableau-split"):
            ir = b.with_split(ir, opt("--tableau-split"))
        recs = export_all(ir, args[0], report=DASH, witness_requests=WITNESS, tableau_target=opt("--tableau-target"),
                          flavor=opt("--tableau-flavor", "modern"), data_folder=opt("--data-folder"), flex="--no-flex" not in args)
    elif cmd == "import":
        src, out = args[0], args[1]
        if os.path.isdir(src):
            ir = b.import_tmdl(src)
        elif src.endswith(".bim"):
            ir = b.import_bim(open(src, encoding="utf-8").read(), src)
        else:
            ir = b.import_tableau(src)
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "inventory.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(b.inventory_markdown(ir))
        b._wjson(os.path.join(out, "ir.json"), ir)
        b.gather_pack(ir, os.path.join(out, "gather"))
        recs = export_all(ir, os.path.join(out, "compiled"))
        shutil.copy(os.path.join(out, "inventory.md"), os.path.join(out, "compiled", "inventory.md"))
    elif cmd == "synthesize":
        ir = json.load(open(args[0], encoding="utf-8"))
        syn = b.synthetic_rows(ir, b.ingest_profile(args[1]), effort=int(opt("--effort", "1")))
        recs = export_all(syn, args[2])
    elif cmd == "fixture":
        sys.path.insert(0, FIX)
        import make_fixtures
        ir = make_fixtures.three_state()
        recs = export_all(ir, args[0], report={"pages": [{"name": "Three states", "visuals": [
            {"type": "table", "title": "Approved cost and its state by region", "category": ["Region.region"],
             "values": ["approved_cost", "approved_cost state"]}]}]}, witness_requests=[("approved_cost", "Region.region")],
            tableau_target=opt("--tableau-target"), flavor=opt("--tableau-flavor", "modern"), data_folder=opt("--data-folder"))
    elif cmd == "studio-payload":
        embed(args[0])
        return 0
    else:
        print(__doc__)
        return 1
    for t, r in recs.items():
        print("%-8s native %3d · fallback %3d · blocked %3d" % (t, r["counts"]["native"], r["counts"]["fallback"], r["counts"]["blocked"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
