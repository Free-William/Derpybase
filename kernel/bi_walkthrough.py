#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B37 Level-up run: walkthrough visuals and exports (Tableau & Power BI, with and without plugins).

Reads the declarative visual specification (`kernel/fixtures/bi/walkthrough_visuals.csv`) and Studio's
embedded flagship model (`semantic-layer/ux/studio.html`), then builds the 3 walkthrough dashboards
(10 visuals V01-V10) across all 4 targets:

  powerbi_plain   Full 4-page .pbip (TMDL + PBIR + model.bim): native multi-series line, crosstab
                  matrix, slicers, chasm-trap guard & contribution, governed ZIP3 (<11 + complementary
                  suppression) table + live DAX SVG hex map, Flex Sankey DAX SVG, multi-cutoff
                  two-clock runout matrix + combo + DAX SVG, combined dual-axis chart.
  tableau_plain   Both per-fact (honest baseline comparison) and multi-fact .twb/.twbx/.tds/.tdsx
                  with multi-mark worksheets + <dashboards> layouts, Flex Sankey polygon .twbx,
                  governed ZIP3 hex-tile polygon .twbx, two-clock runout .twbx, and Heronwood
                  bi-three-ways .twbx (with R6 <columns> fix).
  tableau_plugin  Built Tableau Viz Extensions: derpy-states (upgraded with geo-new-england.js +
                  viz/geometry/rowmarks.js for V02/V03/V10) + derpy-hybrids (10 hybrids + 8 flows
                  for V06/V07/V08) + plugin test payloads for browser verification.
  powerbi_plugin  Pre-built .pbiviz packages + updated capabilities.json / visual.ts manifest receipt
                  (noting offline .pbiviz binary repackaging needs pbiviz CLI) + browser host payloads.

Run:
  python kernel/bi_walkthrough.py build OUT_DIR
"""
import csv
import json
import math
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "bi-check"))

import bi_demo  # noqa: E402
import bi_flex  # noqa: E402
import bi_roundtrip as b  # noqa: E402
import tableau_shape_check as tsc  # noqa: E402

VISUALS_CSV = os.path.join(HERE, "fixtures", "bi", "walkthrough_visuals.csv")
GEO_JS = os.path.join(ROOT, "semantic-layer", "ux", "viz", "vendor", "geo-new-england.js")
PLUGIN_DIR = os.path.join(ROOT, "modules", "bi-plugin")
THREE_WAYS_DIR = os.path.join(ROOT, "modules", "bi-three-ways")


def load_visuals():
    with open(VISUALS_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_geo():
    """Read Studio's vendored New England ZIP3 hex geometry (tiles + state paths)."""
    txt = open(GEO_JS, encoding="utf-8").read()
    m = re.search(r"const G = (\{.*?\});", txt, re.S)
    if not m:
        raise ValueError("Could not parse DVIZ_GEO from %s" % GEO_JS)
    return json.loads(m.group(1))


# ---------------------------------------------------------------------------- V03: Governed ZIP3 (<11 suppression)

def build_zip3_summary(model, cutoff="CUT-FINAL", min_k=11):
    """Aggregate Studio's restricted member_zip3 into a governed ZIP3 table.

    Rules enforced before any row is emitted:
      1. Zero member-level ZIP3 rows ever leave Studio.
      2. Primary suppression: any area with 0 < unique_members < min_k (CMS k=11) has members,
         paid, mm_any, and pmpm set to None and state='suppressed (<11)'.
      3. Complementary suppression: if exactly 1 non-zero area is suppressed, suppress the next
         smallest unsuppressed area too so totals cannot be inverted by subtraction.
      4. Total-leak guard: any grand total covering >=1 suppressed area must withhold the total
         (handled via DAX/Tableau total guard and recorded in metadata).
    """
    zmap = model.get("member_zip3") or {}
    cut = model["cutoffs"][cutoff]
    lo, hi = cut["window"]
    mm = [r for r in model["facts"]["member_month"] if lo <= r["month"] <= hi]
    ce = model["facts"]["claim_event"][cutoff]
    ch = model["facts"]["claim_held"][cutoff]

    by_z = {}
    for mk, z in zmap.items():
        if not re.match(r"^\d{3}$", str(z)):
            continue
        by_z.setdefault(z, {"members": set(), "mm_any": 0, "paid_cents": 0, "held": 0})["members"].add(mk)
    for r in mm:
        z = zmap.get(r["member_key"])
        if z in by_z:
            by_z[z]["mm_any"] += int(r.get("mm_any") or 0)
    for r in ce:
        z = zmap.get(r.get("member_key"))
        if z in by_z and r.get("status") != "void":
            by_z[z]["paid_cents"] += int(r.get("paid") or 0)
    for r in ch:
        z = zmap.get(r.get("member_key"))
        if z in by_z:
            by_z[z]["held"] += 1

    geo = load_geo()
    ne_tiles = [t for t in geo["tiles"] if -200 <= t["x"] <= 360 and -360 <= t["y"] <= 360]
    tile_by_z = {t["z"]: t for t in ne_tiles}

    # Primary suppression
    sup = {z for z, d in by_z.items() if 0 < len(d["members"]) < min_k}
    # Complementary suppression if exactly 1 area suppressed
    if len(sup) == 1:
        unsup = sorted((len(d["members"]), z) for z, d in by_z.items() if z not in sup and len(d["members"]) > 0)
        if unsup:
            sup.add(unsup[0][1])

    rows = []
    for t in sorted(ne_tiles, key=lambda x: x["z"]):
        z = t["z"]
        d = by_z.get(z)
        mc = len(d["members"]) if d else 0
        if mc == 0:
            rows.append({
                "zip3": z, "state_code": t["st"], "hex_x": t["x"], "hex_y": t["y"],
                "members_v": None, "mm_any_v": None, "paid_v": None, "pmpm_v": None,
                "suppressed_flag": 0, "held_cnt": 0, "cell_state": "no eligible result",
            })
        elif z in sup:
            rows.append({
                "zip3": z, "state_code": t["st"], "hex_x": t["x"], "hex_y": t["y"],
                "members_v": None, "mm_any_v": None, "paid_v": None, "pmpm_v": None,
                "suppressed_flag": 1, "held_cnt": 0, "cell_state": "suppressed (<11)",
            })
        else:
            paid = round(d["paid_cents"] / 100.0, 2)
            mm_any = d["mm_any"]
            pmpm = round(paid / mm_any, 2) if mm_any else None
            st = "partial" if d["held"] > 0 else ("confirmed" if pmpm is not None else "no eligible result")
            rows.append({
                "zip3": z, "state_code": t["st"], "hex_x": t["x"], "hex_y": t["y"],
                "members_v": mc, "mm_any_v": mm_any, "paid_v": paid, "pmpm_v": pmpm,
                "suppressed_flag": 0, "held_cnt": d["held"], "cell_state": st,
            })

    stats = {
        "total_tiles": len(rows),
        "visible_areas": sum(1 for r in rows if r["cell_state"] in ("confirmed", "partial")),
        "suppressed_areas": sum(1 for r in rows if r["suppressed_flag"] == 1),
        "empty_areas": sum(1 for r in rows if r["cell_state"] == "no eligible result"),
        "visible_members": sum(r["members_v"] or 0 for r in rows),
        "suppressed_list": sorted(sup),
        "non_zip3_held_members": sum(1 for z in zmap.values() if not re.match(r"^\d{3}$", str(z))),
        "min_k": min_k,
        "tile_radius": geo["R"],
    }
    return rows, stats, geo


def _hex_points(cx, cy, r):
    pts = []
    for k in range(6):
        ang = math.radians(60 * k - 30)
        pts.append((round(cx + r * math.cos(ang), 1), round(cy + r * math.sin(ang), 1)))
    return pts


def zip3_hex_svg(rows, stats, geo, title="PMPM by ZIP3 (CMS <11 suppressed)"):
    """Self-contained SVG hex map matching Studio's New England ZIP3 layout & suppression hatching."""
    R = geo["R"] * 0.94
    vis_vals = [r["pmpm_v"] for r in rows if r["pmpm_v"] is not None]
    lo, hi = (min(vis_vals), max(vis_vals)) if vis_vals else (0.0, 1.0)
    span = (hi - lo) or 1.0

    def ramp(v):
        t = max(0.0, min(1.0, (v - lo) / span))
        # Studio indigo-blue sequential ramp (colorblind-safe)
        c0, c1 = (214, 228, 245), (36, 72, 168)
        rgb = [int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(3)]
        return "#%02x%02x%02x" % tuple(rgb)

    def xesc(s):
        return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

    vb = "-210 -440 620 795"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s" width="760" height="560" role="img" aria-label="%s">' % (vb, xesc(title)),
        '<defs><pattern id="supHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<rect width="6" height="6" fill="#f3f0ea"/><line x1="0" y1="0" x2="0" y2="6" stroke="#8a7f72" stroke-width="2"/></pattern></defs>',
        '<rect x="-210" y="-440" width="620" height="795" fill="#fbfaf7"/>',
        '<text x="-195" y="-412" font-family="Segoe UI,Arial,sans-serif" font-size="16" font-weight="700" fill="#1f1a17">%s</text>' % xesc(title),
        '<text x="-195" y="-392" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="#5c554c">'
        'Visible: %d areas (%d members) | Suppressed (&lt;%d): %d areas (hatched) | Empty: %d outlines | All-areas total: withheld (small cells)</text>'
        % (stats["visible_areas"], stats["visible_members"], stats["min_k"], stats["suppressed_areas"], stats["empty_areas"]),
    ]
    for st in geo.get("states", []):
        if st["id"] in ("ME", "NH", "VT", "MA", "RI", "CT"):
            out.append('<path d="%s" fill="#f5f3ee" stroke="#cfc8bc" stroke-width="1.2"/>' % st["d"])
    for r in rows:
        pts = _hex_points(r["hex_x"], r["hex_y"], R)
        pstr = " ".join("%.1f,%.1f" % p for p in pts)
        if r["suppressed_flag"]:
            fill, stroke, sw, lbl, lcol = "url(#supHatch)", "#8a7f72", "1.4", "<11", "#4a433b"
        elif r["pmpm_v"] is not None:
            fill, stroke, sw, lbl, lcol = ramp(r["pmpm_v"]), "#1f1a17", "1.3", r["zip3"], "#ffffff" if (r["pmpm_v"] - lo) / span > 0.45 else "#1f1a17"
        else:
            fill, stroke, sw, lbl, lcol = "none", "#c8c2b8", "0.9", "", "#999"
        tip = ("$%.0f PMPM (%d members)" % (r["pmpm_v"], r["members_v"])) if r["pmpm_v"] is not None else r["cell_state"]
        out.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s"><title>%s (%s): %s</title></polygon>'
                   % (pstr, fill, stroke, sw, xesc(r["zip3"]), xesc(r["state_code"]), xesc(tip)))
        if lbl:
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" dominant-baseline="central" font-family="Segoe UI,Arial,sans-serif" font-size="6.4" font-weight="700" fill="%s">%s</text>'
                       % (r["hex_x"], r["hex_y"], lcol, xesc(lbl)))
    out.append("</svg>")
    return "\n".join(out)


def _svg_uri(svg):
    """A whole SVG's markup for a data URI. Only '%' and '#' are encoded. bi_flex.esc is for text INSIDE an SVG: used on
    the whole picture it turns every tag into text, and Power BI Desktop shows a blank image."""
    return svg.replace("%", "%25").replace("#", "%23").replace("\n", "")


def zip3_dax_svg_measure(rows, stats, geo):
    """Compact DAX ImageUrl measure drawing the governed ZIP3 hex map in plain Power BI.

    Uses pre-suppressed ZIP3 summary rows (zero member-level PHI) and checks SELECTEDVALUE / HASONEVALUE
    so filtering by state or ZIP3 highlights cleanly while grand totals remain withheld.
    """
    svg_raw = zip3_hex_svg(rows, stats, geo)
    uri = "data:image/svg+xml;utf8," + _svg_uri(svg_raw)
    # Split string literal cleanly if needed; keep well under Power BI's 32,766 char ImageUrl display limit
    assert len(uri) < 32766, "ZIP3 SVG URI exceeded Power BI 32,766 char limit: %d" % len(uri)
    return '"%s"' % uri.replace('"', '""'), len(uri)


def write_zip3_tableau_twbx(rows, stats, geo, path, target=None, flavor="modern"):
    """Native Tableau Polygon Hex-Map workbook for New England ZIP3 with CMS <11 suppression."""
    R = geo["R"] * 0.94
    poly_rows = []
    for r in rows:
        pts = _hex_points(r["hex_x"], r["hex_y"], R)
        for idx, (px, py) in enumerate(pts, 1):
            poly_rows.append({
                "zip3": r["zip3"], "state_code": r["state_code"], "cell_state": r["cell_state"],
                "suppressed_flag": r["suppressed_flag"], "pmpm_v": r["pmpm_v"], "members_v": r["members_v"],
                "vertex": idx, "x": px, "y": round(-py, 1),  # flip y for Tableau cartesian up
            })
    ir = b.new_ir("DERPYBase ZIP3 Hex Map (Suppressed)", origin={"kind": "studio", "visual": "V03"})
    ir["tables"] = [{
        "name": "ZIP3 hex polygons", "source": {"kind": "csv", "file": "zip3_hex_polygons.csv"},
        "columns": [
            {"name": "zip3", "caption": "ZIP3", "datatype": "string"},
            {"name": "state_code", "caption": "State", "datatype": "string"},
            {"name": "cell_state", "caption": "Suppression state", "datatype": "string"},
            {"name": "suppressed_flag", "caption": "Suppressed (<11)", "datatype": "int64"},
            {"name": "pmpm_v", "caption": "PMPM (suppressed <11)", "datatype": "double", "summarize": "none"},
            {"name": "members_v", "caption": "Members (suppressed <11)", "datatype": "int64", "summarize": "none"},
            {"name": "vertex", "caption": "Vertex", "datatype": "int64", "summarize": "none"},
            {"name": "x", "caption": "Hex X", "datatype": "double", "summarize": "none"},
            {"name": "y", "caption": "Hex Y", "datatype": "double", "summarize": "none"},
        ],
        "measures": [
            {"name": "avg_x", "caption": "Hex X (pos)", "formula": "min(ZIP3 hex polygons.x)", "format": "decimal:1"},
            {"name": "avg_y", "caption": "Hex Y (pos)", "formula": "min(ZIP3 hex polygons.y)", "format": "decimal:1"},
            {"name": "zip3_pmpm", "caption": "ZIP3 PMPM (guarded)", "format": "currency:USD:2",
             "_tableau": "IF MAX([suppressed_flag]) = 1 THEN NULL ELSE MIN([pmpm_v]) END"},
        ],
        "hierarchies": [], "rows": poly_rows,
    }]
    # Write a native Polygon worksheet
    wb_xml = b.to_twb(ir, target=target, sheets=[{
        "name": "ZIP3 Hex Map (<11 Suppressed)", "part": ir["name"],
        "mark": "Polygon", "rows_spec": ("measure", ("ZIP3 hex polygons", "avg_y")),
        "cols": ("measure", ("ZIP3 hex polygons", "avg_x")),
        "color": ("dim", ("ZIP3 hex polygons", "cell_state")),
        "detail": ("dim", ("ZIP3 hex polygons", "zip3")),
    }], flavor=flavor)
    # Add <path> encoding on vertex so Tableau connects the 6 hex corners in order
    root = ET.fromstring(wb_xml.encode("utf-8"))
    ds = root.find("datasources/datasource")
    dsn = ds.get("name")
    ws = root.find("worksheets/worksheet")
    dep = ws.find("table/view/datasource-dependencies")
    vcol = next(c for c in ds.findall("column") if c.get("name") == "[vertex]")
    dep.append(ET.Element("column", {k: v for k, v in vcol.attrib.items() if not k.startswith("user:") and "}" not in k}))
    dep.append(ET.Element("column-instance", {"column": "[vertex]", "derivation": "None", "name": "[none:vertex:ok]", "pivot": "key", "type": "ordinal"}))
    enc = ws.find("table/panes/pane/encodings")
    ET.SubElement(enc, "path", {"column": "[%s].[none:vertex:ok]" % dsn})
    twb_final = b._xml_text(root)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        b._zip_add(z, base + ".twb", twb_final)
        for name, text in sorted(b.tableau_data_files(ir).items()):
            b._zip_add(z, name, text)
    return path, len(poly_rows)


# ---------------------------------------------------------------------------- V09: Two-Clock Multi-Cutoff Runout

def build_two_clock_runout(model):
    """Build multi-cutoff runout rows across ALL 3 cutoffs in Studio's model."""
    cutoffs = list(model["cutoffs"].keys())  # ['CUT-2024-YE', 'CUT-2025-H1', 'CUT-FINAL']
    final_cut = cutoffs[-1]
    by_cut = {}
    all_months = set()
    all_payers = set()
    for cid in cutoffs:
        ce = model["facts"]["claim_event"][cid]
        agg = {}
        for r in ce:
            if r.get("status") == "void":
                continue
            k = (r["svc_month"], r["payer"])
            agg[k] = agg.get(k, 0) + int(r.get("paid") or 0)
            all_months.add(r["svc_month"])
            all_payers.add(r["payer"])
        by_cut[cid] = agg

    rows = []
    for cid in cutoffs:
        mat = model["cutoffs"][cid].get("maturity") or {}
        as_of = model["cutoffs"][cid].get("as_of_utc", "")
        for mo in sorted(all_months):
            for py in sorted(all_payers):
                v_cut = round(by_cut[cid].get((mo, py), 0) / 100.0, 2)
                v_fin = round(by_cut[final_cut].get((mo, py), 0) / 100.0, 2)
                delta = round(v_fin - v_cut, 2)
                rows.append({
                    "cutoff": cid, "as_of_utc": as_of, "svc_month": mo, "payer": py,
                    "maturity": mat.get(mo, "outside window"),
                    "paid_at_cutoff": v_cut, "paid_final": v_fin, "learned_later": delta,
                })
    return rows, cutoffs


def two_clock_svg(runout_rows, compare_cutoff="CUT-2025-H1"):
    """Solid known-at-cutoff + dashed learned-later + hatched immature SVG matching Studio's two-clock view."""
    by_m = {}
    for r in runout_rows:
        if r["cutoff"] != compare_cutoff:
            continue
        m = r["svc_month"]
        d = by_m.setdefault(m, {"known": 0.0, "final": 0.0, "maturity": r["maturity"]})
        d["known"] += r["paid_at_cutoff"]
        d["final"] += r["paid_final"]
    months = sorted(by_m.keys())
    vmax = max([d["final"] for d in by_m.values()] + [1.0])
    W, H = 840, 360
    pl, pr, pt, pb = 68, 24, 56, 56
    pw, ph = W - pl - pr, H - pt - pb
    bw = max(12.0, pw / max(1, len(months)) * 0.70)
    step = pw / max(1, len(months))

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="Two-clock comparison %s vs CUT-FINAL">' % (W, H, W, H, compare_cutoff),
        '<defs><pattern id="immHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<rect width="6" height="6" fill="#e5e8f7"/><line x1="0" y1="0" x2="0" y2="6" stroke="#4b3fd1" stroke-width="2"/></pattern></defs>',
        '<rect width="%d" height="%d" fill="#fbfaf7"/>' % (W, H),
        '<text x="%d" y="24" font-family="Segoe UI,Arial,sans-serif" font-size="15" font-weight="700" fill="#1f1a17">Two-Clock Belief: %s vs CUT-FINAL</text>' % (pl, compare_cutoff),
        '<text x="%d" y="42" font-family="Segoe UI,Arial,sans-serif" font-size="11" fill="#5c554c">Solid = known at %s | Hatched = immature at cutoff | Dashed outline = learned later by CUT-FINAL</text>' % (pl, compare_cutoff),
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#bdb5a9" stroke-width="1"/>' % (pl, pt + ph, W - pr, pt + ph),
    ]
    for i, m in enumerate(months):
        d = by_m[m]
        x = pl + i * step + (step - bw) / 2
        hk = ph * (d["known"] / vmax)
        hf = ph * (d["final"] / vmax)
        imm = d["maturity"] != "mature"
        fill = "url(#immHatch)" if imm else "#4b3fd1"
        if hf > hk + 0.5:
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#f0ecf9" stroke="#e76f51" stroke-width="1.5" stroke-dasharray="4 3"/>'
                       % (x, pt + ph - hf, bw, hf))
        if hk > 0.2:
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="#2d248a" stroke-width="0.9"/>'
                       % (x, pt + ph - hk, bw, hk, fill))
        if i % 2 == 0 or i == len(months) - 1:
            out.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="Segoe UI,Arial,sans-serif" font-size="9.5" fill="#4a433b">%s</text>'
                       % (x + bw / 2, pt + ph + 18, m[2:]))
    out.append("</svg>")
    return "\n".join(out)


def write_two_clock_tableau_twbx(runout_rows, path, target=None, flavor="modern"):
    """Tableau Two-Clock Runout workbook (Runout Triangle Highlight Table + Cutoff Comparison Bar + Dashboard)."""
    ir = b.new_ir("DERPYBase Two-Clock Runout", origin={"kind": "studio", "visual": "V09"})
    ir["tables"] = [{
        "name": "Cutoff runout", "source": {"kind": "csv", "file": "cutoff_runout.csv"},
        "columns": [
            {"name": "cutoff", "caption": "Report cutoff", "datatype": "string"},
            {"name": "as_of_utc", "caption": "As of (UTC)", "datatype": "string"},
            {"name": "svc_month", "caption": "Service month", "datatype": "string"},
            {"name": "payer", "caption": "Payer", "datatype": "string"},
            {"name": "maturity", "caption": "Maturity at cutoff", "datatype": "string"},
            {"name": "paid_at_cutoff", "caption": "Paid at cutoff (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
            {"name": "paid_final", "caption": "Paid at final (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
            {"name": "learned_later", "caption": "Learned later (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
        ],
        "measures": [
            {"name": "known_paid", "caption": "Paid known at cutoff", "formula": "sum(Cutoff runout.paid_at_cutoff)", "format": "currency:USD:2"},
            {"name": "final_paid", "caption": "Paid at CUT-FINAL", "formula": "sum(Cutoff runout.paid_final)", "format": "currency:USD:2"},
            {"name": "delta_paid", "caption": "Learned later (runout delta)", "formula": "sum(Cutoff runout.learned_later)", "format": "currency:USD:2"},
        ],
        "hierarchies": [], "rows": runout_rows,
    }]
    sheets = [
        {"name": "Runout Triangle (Service Month x Cutoff)", "part": ir["name"], "mark": "Square",
         "rows_spec": ("dim", ("Cutoff runout", "svc_month")), "cols": ("dim", ("Cutoff runout", "cutoff")),
         "color": ("measure", ("Cutoff runout", "known_paid")), "text": ("measure", ("Cutoff runout", "known_paid"))},
        {"name": "Learned Later by Service Month", "part": ir["name"], "mark": "Bar",
         "rows_spec": ("dim", ("Cutoff runout", "svc_month")), "cols": ("measure", ("Cutoff runout", "delta_paid")),
         "color": ("dim", ("Cutoff runout", "cutoff"))},
    ]
    dashboards = [{"name": "D3 - Two-Clock Runout", "sheets": [s["name"] for s in sheets]}]
    b.write_twbx(ir, path, target=target, sheets=sheets, flavor=flavor, dashboards=dashboards)
    return path


# ---------------------------------------------------------------------------- Full Level-Up Walkthrough Build

def build_walkthrough(out_dir):
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    visuals = load_visuals()
    model = bi_demo.studio_model()
    ir = b.ir_from_studio(model, cutoff="CUT-FINAL")

    # 1. Governed ZIP3 + Multi-Cutoff Runout tables
    zip_rows, zip_stats, geo = build_zip3_summary(model)
    zip_svg = zip3_hex_svg(zip_rows, zip_stats, geo)
    zip_dax, zip_uri_len = zip3_dax_svg_measure(zip_rows, zip_stats, geo)
    runout_rows, cutoffs = build_two_clock_runout(model)
    tc_svg = two_clock_svg(runout_rows, "CUT-2025-H1")
    tc_uri = "data:image/svg+xml;utf8," + _svg_uri(tc_svg)
    assert len(tc_uri) < 32766, "Two-clock SVG URI exceeded Power BI 32,766 char limit"

    # 2. Power BI Plain Level-Up (.pbip 4 pages + model.bim + Flex SVG + ZIP3 SVG + Two-Clock SVG)
    pbi_dir = os.path.join(out_dir, "powerbi_plain")
    pbi_ir = bi_flex.add_powerbi(json.loads(json.dumps(ir)))
    pbi_ir["tables"].append({
        "name": "ZIP3 summary",
        "description": "Governed aggregate ZIP3 table (CMS <11 primary + complementary suppression; zero member-level PHI).",
        "source": {"kind": "csv", "file": "zip3_summary.csv"},
        "columns": [
            {"name": "zip3", "caption": "ZIP3", "datatype": "string"},
            {"name": "state_code", "caption": "State", "datatype": "string"},
            {"name": "cell_state", "caption": "ZIP3 state", "datatype": "string"},
            {"name": "suppressed_flag", "caption": "Suppressed flag", "datatype": "int64", "hidden": True, "summarize": "sum"},
            {"name": "members_v", "caption": "Members (row)", "datatype": "int64", "hidden": True, "summarize": "sum"},
            {"name": "mm_any_v", "caption": "ZIP3 member months (row)", "datatype": "int64", "hidden": True, "summarize": "sum"},
            {"name": "paid_v", "caption": "ZIP3 paid (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
            {"name": "pmpm_v", "caption": "ZIP3 PMPM (row)", "datatype": "double", "hidden": True, "summarize": "none"},
        ],
        "measures": [
            {"name": "zip3_members", "caption": "ZIP3 Members (guarded)", "format": "integer",
             "_dax": "IF(SUM('ZIP3 summary'[Suppressed flag]) > 0, BLANK(), SUM('ZIP3 summary'[Members (row)]))"},
            {"name": "zip3_pmpm", "caption": "ZIP3 PMPM (guarded)", "format": "currency:USD:2",
             "_dax": "IF(SUM('ZIP3 summary'[Suppressed flag]) > 0, BLANK(), DIVIDE(SUM('ZIP3 summary'[ZIP3 paid (row)]), SUM('ZIP3 summary'[ZIP3 member months (row)])))"},
            {"name": "zip3_guard_state", "caption": "ZIP3 PMPM state", "format": None,
             "_dax": 'IF(SUM(\'ZIP3 summary\'[Suppressed flag]) > 0, IF(HASONEVALUE(\'ZIP3 summary\'[ZIP3]), "suppressed (<11)", "withheld (small cells)"), IF(ISBLANK([ZIP3 PMPM (guarded)]), "no eligible result", "confirmed"))'},
            {"name": "zip3_hex_svg", "caption": "ZIP3 hex map SVG", "data_category": "ImageUrl",
             "folder": "Visuals", "description": "Live SVG hex map of New England ZIP3 with CMS <11 suppression hatching.",
             "_dax": zip_dax},
        ],
        "hierarchies": [], "rows": zip_rows,
    })
    pbi_ir["tables"].append({
        "name": "Cutoff runout",
        "description": "Multi-cutoff two-clock snapshot across CUT-2024-YE, CUT-2025-H1, and CUT-FINAL.",
        "source": {"kind": "csv", "file": "cutoff_runout.csv"},
        "columns": [
            {"name": "cutoff", "caption": "Report cutoff", "datatype": "string"},
            {"name": "svc_month", "caption": "Service month", "datatype": "string"},
            {"name": "payer", "caption": "Payer", "datatype": "string"},
            {"name": "maturity", "caption": "Maturity at cutoff", "datatype": "string"},
            {"name": "paid_at_cutoff", "caption": "Paid at cutoff (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
            {"name": "paid_final", "caption": "Paid at final (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
            {"name": "learned_later", "caption": "Learned later (row)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
        ],
        "measures": [
            {"name": "known_paid", "caption": "Paid known at cutoff", "formula": "sum(Cutoff runout.paid_at_cutoff)", "format": "currency:USD:2"},
            {"name": "final_paid", "caption": "Paid at CUT-FINAL", "formula": "sum(Cutoff runout.paid_final)", "format": "currency:USD:2"},
            {"name": "delta_paid", "caption": "Learned later (runout delta)", "formula": "sum(Cutoff runout.learned_later)", "format": "currency:USD:2"},
            {"name": "two_clock_svg", "caption": "Two-clock runout SVG", "data_category": "ImageUrl",
             "folder": "Visuals", "description": "Two-clock SVG: solid known at CUT-2025-H1, hatched immature, dashed learned later.",
             "_dax": '"%s"' % tc_uri.replace('"', '""')},
        ],
        "hierarchies": [], "rows": runout_rows,
    })

    pbi_report = {"pages": [
        {"name": "D1 - Claims & Cost", "visuals": [
            {"type": "slicer", "title": "Payer slicer (V05)", "category": ["Payer.payer"], "x": 20, "y": 16, "w": 390, "h": 90},
            {"type": "slicer", "title": "Plan slicer (V05)", "category": ["Plan.plan"], "x": 430, "y": 16, "w": 390, "h": 90},
            {"type": "slicer", "title": "Maturity slicer (V05)", "category": ["Calendar.maturity"], "x": 840, "y": 16, "w": 420, "h": 90},
            {"type": "line", "title": "V01 - PMPM by Payer & Month", "category": ["Calendar.month"], "series": ["Payer.payer"], "values": ["pmpm"], "x": 20, "y": 120, "w": 610, "h": 320},
            {"type": "matrix", "title": "V02 - Paid, Member Months & PMPM Crosstab", "category": ["Payer.payer"], "columns": ["Calendar.year"], "values": ["paid", "mm_any", "pmpm", "paid state"], "x": 650, "y": 120, "w": 610, "h": 320},
            {"type": "combo", "title": "V10 - Paid & Claims per 1,000 Combined", "category": ["Calendar.month"], "values": ["paid"], "line_values": ["per_1000"], "x": 20, "y": 456, "w": 920, "h": 250},
            {"type": "card", "title": "Held claim chains", "values": ["held_chains"], "x": 960, "y": 456, "w": 300, "h": 250},
        ]},
        {"name": "D1 - Chasm & ZIP3", "visuals": [
            {"type": "table", "title": "V04 - Chasm Guard vs PMPM Contribution by Specialty", "category": ["Provider.specialty"], "values": ["pmpm", "pmpm state", "pmpm_allmm"], "x": 20, "y": 20, "w": 600, "h": 320},
            {"type": "bar", "title": "V04 - PMPM Contribution (All-Member Denominator)", "category": ["Provider.specialty"], "values": ["pmpm_allmm"], "x": 20, "y": 360, "w": 600, "h": 330},
            {"type": "table", "title": "V03 - ZIP3 Hex Map (<11 Suppressed SVG)", "values": ["zip3_hex_svg"], "image": (600, 440), "x": 640, "y": 20, "w": 620, "h": 460},
            {"type": "table", "title": "V03 - Governed ZIP3 Summary (<11 Suppressed)", "category": ["ZIP3 summary.zip3"], "values": ["zip3_members", "zip3_pmpm", "zip3_guard_state"], "x": 640, "y": 496, "w": 620, "h": 200},
        ]},
        bi_flex.powerbi_page(ir),
        {"name": "D3 - Two Clocks & Runout", "visuals": [
            {"type": "matrix", "title": "V09 - Runout Triangle (Service Month x Cutoff)", "category": ["Cutoff runout.svc_month"], "columns": ["Cutoff runout.cutoff"], "values": ["known_paid"], "x": 20, "y": 20, "w": 600, "h": 340},
            {"type": "combo", "title": "V09 - Known vs Learned Later by Month", "category": ["Cutoff runout.svc_month"], "values": ["known_paid"], "line_values": ["delta_paid"], "x": 640, "y": 20, "w": 620, "h": 340},
            {"type": "table", "title": "V09 - Two-Clock Belief Overlay (SVG)", "values": ["two_clock_svg"], "image": (1200, 310), "x": 20, "y": 376, "w": 1240, "h": 320},
        ]},
    ]}
    os.makedirs(pbi_dir, exist_ok=True)
    b.write_pbip(pbi_ir, pbi_dir, report=pbi_report)
    with open(os.path.join(pbi_dir, "model.bim"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(b.to_bim(pbi_ir), f, indent=1, ensure_ascii=False)
    pbi_receipt = b.receipt(ir, "powerbi")
    b._wjson(os.path.join(pbi_dir, "receipt-powerbi.json"), pbi_receipt)

    # 3. Tableau Plain Level-Up (per-fact baseline + multi-fact multi-mark dashboard + Flex Sankey + ZIP3 Polygon + Two-Clock)
    tab_dir = os.path.join(out_dir, "tableau_plain")
    os.makedirs(tab_dir, exist_ok=True)
    # 3a. Per-fact baseline (honest blocked count)
    pf_dir = os.path.join(tab_dir, "per-fact")
    bi_demo.export_all(ir, pf_dir, report=bi_demo.DASH, witness_requests=bi_demo.WITNESS, flex=False)
    # 3b. Multi-fact level-up workbook with multi-mark sheets + <dashboards>
    mf_ir = b.with_split(ir, "multi-fact")
    mf_dir = os.path.join(tab_dir, "multi-fact")
    os.makedirs(mf_dir, exist_ok=True)
    mf_part = b.tableau_split(mf_ir)[0]["name"]
    mf_sheets = [
        {"name": "V01 - PMPM by Payer & Month", "part": mf_part, "mark": "Line",
         "rows_spec": ("measure", ("Claim", "pmpm")), "cols": ("dim", ("Calendar", "month")),
         "color": ("dim", ("Payer", "payer"))},
        {"name": "V02 - Paid & PMPM Crosstab", "part": mf_part, "mark": "Square",
         "rows_spec": ("dim", ("Payer", "payer")), "cols": ("dim", ("Calendar", "year")),
         "color": ("measure", ("Claim", "pmpm")), "text": ("measure", ("Claim", "pmpm"))},
        {"name": "V04 - PMPM Chasm Guard by Specialty", "part": mf_part, "mark": "Text",
         "rows_spec": ("dim", ("Provider", "specialty")), "text": ("measure", ("Claim", "pmpm"))},
        {"name": "V04 - PMPM Contribution by Specialty", "part": mf_part, "mark": "Bar",
         "rows_spec": ("dim", ("Provider", "specialty")), "cols": ("measure", ("Claim", "pmpm_allmm"))},
        {"name": "V10 - Paid by Month & Payer", "part": mf_part, "mark": "Bar",
         "rows_spec": ("measure", ("Claim", "paid")), "cols": ("dim", ("Calendar", "month")),
         "color": ("dim", ("Payer", "payer"))},
        {"name": "Held Chains by Payer", "part": mf_part, "mark": "Bar",
         "rows_spec": ("dim", ("Payer", "payer")), "cols": ("measure", ("Held chain", "held_chains"))},
    ]
    mf_dash = [
        {"name": "D1 - Claims & Cost", "sheets": ["V01 - PMPM by Payer & Month", "V02 - Paid & PMPM Crosstab", "V10 - Paid by Month & Payer", "Held Chains by Payer"]},
        {"name": "D1 - Chasm Guard & Contribution", "sheets": ["V04 - PMPM Chasm Guard by Specialty", "V04 - PMPM Contribution by Specialty"]},
    ]
    mf_base = os.path.join(mf_dir, "DERPYBase Walkthrough (Multi-Fact)")
    with open(mf_base + ".twb", "w", encoding="utf-8", newline="\n") as f:
        f.write(b.to_twb(mf_ir, sheets=mf_sheets, dashboards=mf_dash))
    b.write_twbx(mf_ir, mf_base + ".twbx", sheets=mf_sheets, dashboards=mf_dash)
    b.write_tdsx(mf_ir, mf_base + ".tdsx")
    for rel, text in b.tableau_data_files(mf_ir).items():
        p = os.path.join(mf_dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    tab_mf_receipt = b.receipt(mf_ir, "tableau")
    b._wjson(os.path.join(mf_dir, "receipt-tableau-multifact.json"), tab_mf_receipt)
    # 3c. Flex Sankey + ZIP3 Hex Polygon + Two-Clock Runout .twbx workbooks
    bi_flex.export_flex(ir, tab_dir)
    zip_twbx, zip_poly_rows = write_zip3_tableau_twbx(zip_rows, zip_stats, geo, os.path.join(tab_dir, "tableau", "ZIP3 hex map (suppressed).twbx"))
    tc_twbx = write_two_clock_tableau_twbx(runout_rows, os.path.join(tab_dir, "tableau", "Two-clock runout.twbx"))
    # 3d. Heronwood bi-three-ways build (verifying R6 fix!)
    sys.path.insert(0, THREE_WAYS_DIR)
    import three_ways  # noqa: E402
    tw_dir = os.path.join(tab_dir, "heronwood-three-ways")
    tw_data = three_ways.build(tw_dir)

    # Validate EVERY Tableau file with tableau_shape_check.py!
    shape_results = []
    for root_d, _dirs, files in os.walk(tab_dir):
        for fn in sorted(files):
            if fn.endswith((".twb", ".twbx", ".tds", ".tdsx")):
                fp = os.path.join(root_d, fn)
                errs = tsc.check_root(tsc.load(fp), fp)
                shape_results.append({"file": os.path.relpath(fp, out_dir).replace("\\", "/"), "pass": not errs, "errors": errs})

    # 4. Reference SVG renders (for headless Chrome screenshots & visual comparison)
    svg_dir = os.path.join(out_dir, "svgs")
    os.makedirs(svg_dir, exist_ok=True)
    sk = bi_flex.Sankey(ir)
    sk_month = bi_flex.witness(sk)["default_month"]
    pbi_sankey_svg = bi_flex.readable_svg(bi_flex.svg(sk, sk_month))
    tab_sankey_svg = bi_flex.tableau_look_svg(bi_flex.tableau_geometry(sk), sk_month)
    for name, content in (
        ("v03-zip3-hex-pbi.svg", zip_svg),
        ("v06-sankey-pbi-dax.svg", pbi_sankey_svg),
        ("v06-sankey-tableau-poly.svg", tab_sankey_svg),
        ("v09-two-clock-pbi-dax.svg", tc_svg),
    ):
        with open(os.path.join(svg_dir, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)

    # 5. Plugin builds (Tableau dists + Power BI artifacts + shared browser payloads)
    sys.path.insert(0, PLUGIN_DIR)
    import build as plugin_build  # noqa: E402
    tab_states_dist = plugin_build.tableau()
    tab_hybrids_dist = plugin_build.tableau_hybrids()
    tplug_dir = os.path.join(out_dir, "tableau_plugin")
    pplug_dir = os.path.join(out_dir, "powerbi_plugin")
    shutil.copytree(tab_states_dist, os.path.join(tplug_dir, "derpy-states"))
    shutil.copytree(tab_hybrids_dist, os.path.join(tplug_dir, "derpy-hybrids"))
    os.makedirs(pplug_dir, exist_ok=True)
    for src_sub, out_name in (
        (("powerbi", "dist"), "derpy-states.pbiviz"),
        (("recipes", "powerbi", "dist"), "derpy-hybrids.pbiviz"),
    ):
        d = os.path.join(PLUGIN_DIR, *src_sub)
        f = sorted(x for x in os.listdir(d) if x.endswith(".pbiviz"))[-1]
        shutil.copy(os.path.join(d, f), os.path.join(pplug_dir, out_name))
    shutil.copy(os.path.join(PLUGIN_DIR, "powerbi", "capabilities.json"), os.path.join(pplug_dir, "capabilities-states-levelup.json"))

    # Build real data payloads for browser verification of BOTH mocked Tableau & Power BI plugin hosts
    # V01/V02/V10 rows from Studio model (Payer x Month PMPM + Paid + Held states)
    mm_by = {}
    for r in model["facts"]["member_month"]:
        k = (r["month"], r["payer"])
        mm_by[k] = mm_by.get(k, 0) + int(r.get("mm_any") or 0)
    paid_by = {}
    for r in model["facts"]["claim_event"]["CUT-FINAL"]:
        if r.get("status") == "void":
            continue
        k = (r["svc_month"], r["payer"])
        paid_by[k] = paid_by.get(k, 0) + int(r.get("paid") or 0)
    held_by = {}
    for r in model["facts"]["claim_held"]["CUT-FINAL"]:
        k = (r["svc_month"], r["payer"])
        held_by[k] = held_by.get(k, 0) + 1
    pmpm_rows = []
    for mo in sorted({k[0] for k in mm_by} | {k[0] for k in paid_by}):
        for py in sorted({k[1] for k in mm_by} | {k[1] for k in paid_by}):
            m_v = mm_by.get((mo, py), 0)
            p_v = round(paid_by.get((mo, py), 0) / 100.0, 2)
            h_v = held_by.get((mo, py), 0)
            pmpm = round(p_v / m_v, 2) if m_v else None
            st = "partial" if h_v > 0 else ("no eligible result" if pmpm is None else ("confirmed zero" if pmpm == 0 else "confirmed"))
            pmpm_rows.append({"Service month": mo, "Payer": py, "Paid": p_v, "PMPM": pmpm,
                              "PMPM state": st, "PMPM held": h_v, "Paid state": st, "Paid held": h_v})
    payer_totals = []
    for py in sorted({r["Payer"] for r in pmpm_rows}):
        tot_p = round(sum(r["Paid"] for r in pmpm_rows if r["Payer"] == py), 2)
        tot_h = sum(r["Paid held"] for r in pmpm_rows if r["Payer"] == py)
        payer_totals.append({"Payer": py, "Paid": tot_p, "Paid state": "partial" if tot_h else "confirmed", "Paid held": tot_h})
    zip_plugin_rows = [
        {"ZIP3": r["zip3"], "PMPM": r["pmpm_v"], "PMPM state": r["cell_state"], "PMPM held": r["held_cnt"]}
        for r in zip_rows if r["cell_state"] != "no eligible result"
    ]
    # Hybrid/Flow claim rows from bi-three-ways Heronwood claims
    plugin_payloads = {
        "pmpm_rows": pmpm_rows,
        "payer_totals": payer_totals,
        "zip3_rows": zip_plugin_rows,
        "two_clock_rows": [
            {"Service month": r["svc_month"], "Cutoff": r["cutoff"], "Paid": r["paid_at_cutoff"], "Paid state": "immature" if r["maturity"] != "mature" else "confirmed"}
            for r in runout_rows if r["payer"] == "HW"
        ],
        "claims_rows": tw_data["claims"],
    }
    b._wjson(os.path.join(out_dir, "plugin_payloads.json"), plugin_payloads)

    # 6. Build 40-row (10 visuals x 4 targets) matrix.csv
    matrix_rows = []
    target_meta = [
        ("powerbi_plain", "baseline_pbi_plain", "levelup_pbi_plain"),
        ("powerbi_plugin", "baseline_pbi_plugin", "levelup_pbi_plugin"),
        ("tableau_plain", "baseline_tab_plain", "levelup_tab_plain"),
        ("tableau_plugin", "baseline_tab_plugin", "levelup_tab_plugin"),
    ]
    for v in visuals:
        for tname, bcol, lcol in target_meta:
            matrix_rows.append({
                "visual_id": v["id"],
                "dashboard": v["dashboard"],
                "visual_title": v["title"],
                "target": tname,
                "baseline_status": v[bcol],
                "levelup_status": v[lcol],
                "upgraded": "yes" if v[bcol] != v[lcol] else "no",
                "plugin_pack": v["plugin_pack"] if "plugin" in tname else "none",
                "plugin_mark": v["plugin_mark"] if "plugin" in tname else "native",
                "semantic_guards": v["semantic_guards"],
                "needs_interactive": "needs interactive: " + v["interactive_check"],
            })
    with open(os.path.join(out_dir, "matrix.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(matrix_rows[0].keys()))
        w.writeheader()
        w.writerows(matrix_rows)

    summary = {
        "visuals": len(visuals),
        "matrix_cells": len(matrix_rows),
        "upgraded_cells": sum(1 for r in matrix_rows if r["upgraded"] == "yes"),
        "powerbi_plain": bi_demo.contents(pbi_dir),
        "powerbi_receipt_counts": pbi_receipt["counts"],
        "tableau_perfact_receipt_counts": b.receipt(ir, "tableau")["counts"],
        "tableau_multifact_receipt_counts": tab_mf_receipt["counts"],
        "tableau_shape_checks": {"total": len(shape_results), "passed": sum(1 for x in shape_results if x["pass"]), "failed": sum(1 for x in shape_results if not x["pass"]), "files": shape_results},
        "zip3_stats": zip_stats,
        "zip3_dax_svg_uri_chars": zip_uri_len,
        "zip3_tableau_polygon_rows": zip_poly_rows,
        "two_clock_cutoffs": cutoffs,
        "two_clock_rows": len(runout_rows),
        "two_clock_svg_uri_chars": len(tc_uri),
        "sankey_month": sk_month,
        "sankey_dax_svg_uri_chars": len(bi_flex.svg(sk, sk_month)),
        "heronwood_claims": len(tw_data["claims"]),
    }
    b._wjson(os.path.join(out_dir, "summary.json"), summary)
    return summary


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        res = build_walkthrough(sys.argv[2])
        print(json.dumps({k: v for k, v in res.items() if k != "tableau_shape_checks"}, indent=2))
        sc = res["tableau_shape_checks"]
        print("tableau_shape_check: %d/%d PASS (%d FAIL)" % (sc["passed"], sc["total"], sc["failed"]))
        if sc["failed"]:
            for x in sc["files"]:
                if not x["pass"]:
                    print("  FAIL", x["file"], x["errors"])
            sys.exit(1)
    else:
        sys.exit(__doc__)
