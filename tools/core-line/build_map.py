#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Draw the core line from the same rows check.py reads: parts.csv, the module manifests, the
imports it finds and the findings in baseline.csv. Writes tools/core-line/map.html.

    python tools/core-line/build_map.py
Standard library only. The page needs no network.
"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import check  # noqa: E402

# Display words for each part. The side, needs, paths and links come from the rows.
SHOW = {
    "kernel": ("Gate, store and planner", "Admission with origin and approval, holds, history, relationships, transposing, result states"),
    "viewer": ("The default viewer", "Studio's fields, Build, charts and dashboards; the road, the architecture, the tower, every row"),
    "io-basics": ("I/O basics", "The licence rule; CSV, JSON lines and SQLite in and out"),
    "rowapp": ("Row-app engine", "Apps drawn from rows: rules, computed fields, views"),
    "installer": ("Derpy Home", "Install, open, drop a file, load it through the gate"),
    "dossier": ("Dossier", "Your working life as sourced rows, a resume per posting"),
    "switchboard": ("Switchboard", "The team's talk, work and memory as rows; any folder carries the bus"),
    "rowapp-packs": ("Six row apps", "Work tracking, CRM, catalog, finance close, service desk, equipment loans"),
    "campaign": ("Campaign Studio", "The viewer on a tabletop world"),
    "starters": ("Starters", "Doorways people hand to their AI"),
    "project": ("The team's own store", "Status, briefs and the coordination ledger, drawn from rows"),
    "bi-roundtrip": ("BI round trip", "Writes Power BI .pbip and Tableau .twb files"),
    "bi-blend": ("Tableau T1 · tidy data pane", "Folders, order, meanings and drill paths on your database"),
    "bi-improve": ("Tableau T1b · improve", "Your Tableau source in, filled in, one file back"),
    "connect": ("Database connections", "Postgres and friends"),
    "data-io": ("Data in and out", "Parquet, Excel, dlt, Singer and Postgres, each copy read back"),
    "pbi": ("Power BI P1, P1b · lint · publish", "Draft PR 49"),
    "bi-plugin": ("BI plugin", "DERPYBase charts inside Tableau and Power BI (draft PR 51)"),
    "fleet": ("Fleet", "Linux VMs as rows"),
    "ai": ("Live AI models", "Drafting live needs an account; what they propose lands as rows"),
}
WHERE = {"bi-roundtrip": "kernel/bi_*.py", "project": "team/project/, team/coordination/, team/"}
CORE = ["kernel", "viewer", "io-basics", "rowapp", "installer"]
PACKS = ["dossier", "switchboard", "rowapp-packs", "campaign", "starters"]
ADAPTERS = ["bi-roundtrip", "bi-blend", "bi-improve", "connect", "data-io", "pbi", "bi-plugin", "fleet", "ai"]
WORKSHOP = ["The team's own store (project, ledger, team page)", "Recorders (Node, Chrome, ffmpeg)", "BI file validators (jsonschema, lxml)", "Pinwheel Bench",
            "Plain-prompt baseline", "SRD extractor (PyYAML, npm)", "Cold-start kit", "This checker"]
STUDIO_CORE = ["Fields", "Build", "Charts", "Dashboards", "Network views", "Pipeline", "Architecture", "Every row"]
STUDIO_MOD = ["Tableau", "Power BI", "Data in and out", "…"]
STUDIO_PACK = ["Dossier", "Switchboard", "Row apps", "…"]


def part_lines(parts):
    """Lines of Python and JavaScript per part, placing every file the way check.py does (vendored code excluded)."""
    n = {}
    for f in check.code_files(ROOT):
        if not f.endswith((".py", ".js")):
            continue
        r = check.place(parts, f)
        if r:
            with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
                n[r["part"]] = n.get(r["part"], 0) + sum(1 for _ in fh)
    return n


def main(out=None):
    """Write the map to out (default tools/core-line/map.html; the tests pass a temp path, audit3 AG-P2-2)."""
    parts, manifests, graph, findings = check.run(ROOT)
    base = check.load_baseline(ROOT)
    rows = {}
    for r in sorted(parts, key=lambda r: r["path"]):
        d = rows.setdefault(r["part"], {"side": r["side"], "needs": r["needs"], "paths": [], "notes": []})
        d["paths"].append(r["path"])
        if r["note"]:
            d["notes"].append(r["note"])
    for k in ("pbi-blend", "pbi-improve", "bi-lint", "bi-publish"):
        if k in rows:
            rows.setdefault("pbi", {"side": "adapter", "needs": "power-bi tableau tableau-server", "paths": [], "notes": []})
    rows["ai"] = {"side": "adapter", "needs": "an account or a local model", "paths": [], "notes": []}

    sizes = part_lines(parts)
    misplaced = {b["from"]: b for b in base if b["rule"] == "R4"}
    wrong = [b for b in base if b["rule"] in ("R1", "R2")]

    def card(pid, side):
        r = rows.get(pid, {"needs": "", "paths": [], "notes": []})
        title, blurb = SHOW[pid]
        on_master = [p for p in r["paths"] if os.path.exists(os.path.join(ROOT, p))]
        n = sizes.get(pid, 0) if on_master else 0
        dirs = [p for p in on_master if p.endswith("/")] or on_master
        where = WHERE.get(pid) or min(dirs, key=len) if dirs else ("not on master yet" if pid != "ai" else "none yet")
        words = [r["needs"]] if pid == "ai" else r["needs"].split()
        needs = "".join('<span class="need">%s</span>' % html.escape(x) for x in words if x) if side == "adapter" else ""
        m = manifests.get(pid)
        badge = '<span class="tag man" title="modules/%s/module.csv">manifest</span>' % pid if m else ""
        mis = ""
        if pid in misplaced:
            mis = '<div class="mis">lives in <code>%s</code> today; belongs %s</div>' % (
                html.escape(misplaced[pid]["to"]), "in the core" if side == "core" else "in <code>modules/</code>")
        size = '<span class="size">%s lines</span>' % format(n, ",") if n else ""
        return ('<div class="card %s%s" id="p-%s"><div class="t">%s %s</div><div class="b">%s</div>'
                '<div class="w"><code>%s</code> %s</div><div class="needs">%s</div>%s</div>') % (
            side, " flag" if pid in misplaced else "", pid, html.escape(title), badge, html.escape(blurb),
            html.escape(where), size, needs, mis)

    arrows = [{"from": b["from"] if b["from"] != "viewer" else "viewer", "to": b["to"], "rule": b["rule"],
               "why": b["reason"]} for b in wrong]
    arrows = [a for a in arrows if a["from"] in SHOW and a["to"] in SHOW]
    finding_rows = "".join(
        '<li><b>%s</b> %s <span class="fix">Fix: %s</span></li>' % (
            {"R4": "Misplaced", "R1": "Core reaches out", "R2": "Undeclared", "R6": "Pack leans on adapter"}[b["rule"]],
            html.escape(b["reason"]), html.escape(b["fix"])) for b in base)

    page = TEMPLATE
    subs = {
        "STUDIO_CORE": "".join('<span class="chip">%s</span>' % c for c in STUDIO_CORE),
        "STUDIO_MOD": "".join('<span class="chip mod">%s</span>' % c for c in STUDIO_MOD),
        "STUDIO_PACK": "".join('<span class="chip pk">%s</span>' % c for c in STUDIO_PACK),
        "PACKS": "".join(card(p, "pack") for p in PACKS),
        "CORE": "".join(card(p, "core") for p in CORE),
        "ADAPTERS": "".join(card(p, "adapter") for p in ADAPTERS),
        "WORKSHOP": "".join('<span class="chip ws">%s</span>' % html.escape(w) for w in WORKSHOP),
        "FINDINGS": finding_rows,
        "ARROWS": json.dumps(arrows),
        "COUNTS": "%d parts · %d manifests · %d cross-part links read · %d known crossings, 0 new" % (
            len(rows), len(manifests), len(graph), len(findings)),
    }
    for k, v in subs.items():
        page = page.replace("{{%s}}" % k, v)
    out = out or os.path.join(HERE, "map.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", os.path.relpath(out, ROOT))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DERPYBase · the core line</title>
<style>
:root{--bg:#f6f5f2;--panel:#fff;--ink:#1c1c21;--ink2:#45454d;--muted:#76767f;--line:#e4e2dc;--accent:#4b3fd1;
--pack:#1d7a4f;--adapter:#8a5a00;--held:#b4372b;--sans:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 var(--sans)}
.wrap{max-width:1280px;margin:0 auto;padding:28px 28px 40px;position:relative}
h1{font-size:26px;margin:0 0 4px;letter-spacing:-.01em}.lede{color:var(--ink2);margin:0 0 20px;max-width:880px;font-size:15px}
.counts{font:12px var(--mono);color:var(--muted);margin-bottom:18px}
.studio{border:2px solid var(--ink);border-radius:14px;background:var(--panel);padding:12px 16px 14px;margin-bottom:26px;position:relative}
.studio h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;margin:0 0 8px;color:var(--ink2)}
.studio .row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:4px}.studio .lab{font-size:12px;color:var(--muted);width:150px}
.chip{font-size:12px;padding:3px 9px;border-radius:999px;background:#ecebff;color:var(--accent);border:1px solid #d6d3ff}
.chip.mod{background:transparent;border:1px dashed var(--adapter);color:var(--adapter)}
.chip.pk{background:transparent;border:1px dashed var(--pack);color:var(--pack)}
.chip.ws{background:#efeeea;color:var(--muted);border:1px solid var(--line)}
.cols{display:grid;grid-template-columns:1fr 1.25fr 1fr;gap:30px;position:relative;z-index:1}
.col h3{margin:0 0 4px;font-size:15px}.col .sub{font-size:12px;color:var(--muted);margin:0 0 10px;min-height:34px}
.col.core{background:linear-gradient(#efeefe,#f7f7ff);border:2px solid var(--accent);border-radius:16px;padding:14px}
.col.core h3{color:var(--accent)}.col.pack h3{color:var(--pack)}.col.adapter h3{color:var(--adapter)}
.card{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--line);border-radius:10px;padding:9px 11px;margin-bottom:9px;position:relative}
.card.core{border-left-color:var(--accent)}.card.pack{border-left-color:var(--pack)}.card.adapter{border-left-color:var(--adapter)}
.card.flag{box-shadow:0 0 0 2px #f3d2cc}
.card .t{font-weight:600;font-size:13.5px}.card .b{color:var(--ink2);font-size:12.5px;margin-top:1px}
.card .w{font-size:11px;color:var(--muted);margin-top:4px}.card code{font:11px var(--mono)}
.size{font:11px var(--mono);color:var(--muted);margin-left:4px}
.need{display:inline-block;font:11px var(--mono);color:var(--adapter);background:#fbf3e3;border-radius:4px;padding:0 5px;margin:4px 4px 0 0}
.tag.man{font:10px var(--mono);color:var(--pack);border:1px solid #bfe0cf;border-radius:4px;padding:0 4px;margin-left:4px;vertical-align:1px}
.mis{margin-top:6px;font-size:11.5px;color:var(--held)}.mis code{color:var(--held)}
.inward{position:absolute;top:50%;font:600 22px var(--sans);color:var(--muted)}
svg.links{position:absolute;inset:0;pointer-events:none;z-index:2;overflow:visible}
.wsbox{margin-top:24px;border-top:1px dashed var(--line);padding-top:12px}.wsbox .chip{display:inline-block;margin:0 6px 6px 0}.wsbox h3{font-size:13px;margin:0 0 6px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}
.find{margin-top:24px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
.find h3{margin:0 0 6px;font-size:15px}.find ul{margin:0;padding-left:18px}.find li{margin:6px 0;font-size:13px}
.find b{color:var(--held);font-weight:600;margin-right:4px}.fix{display:block;color:var(--ink2);font-size:12.5px}
.key{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--ink2);margin:10px 0 0}
.key i{display:inline-block;width:22px;height:0;border-top:2px dashed var(--held);vertical-align:middle;margin-right:5px}
@media (max-width:900px){.cols{grid-template-columns:1fr}svg.links{display:none}}
</style></head><body><div class="wrap" id="wrap">
<h1>The core line</h1>
<p class="lede">What needs only the rows and the spec is <b>core</b>. What reaches an outside tool, account or heavy runtime is an <b>adapter</b>, added when you want it. <b>Packs</b> are rows on top of the core. Studio is the workbench over all of it. Arrows only point inward; the red ones point the wrong way today.</p>
<div class="counts">Drawn from <code>tools/core-line/parts.csv</code>, the module manifests and <code>check.py</code>: {{COUNTS}}</div>
<div class="studio"><h2>DERPYBase Studio · the workbench</h2>
<div class="row"><span class="lab">Always (core panels)</span>{{STUDIO_CORE}}</div>
<div class="row"><span class="lab">Adapters, when installed</span>{{STUDIO_MOD}}</div>
<div class="row"><span class="lab">Packs, when installed</span>{{STUDIO_PACK}}</div></div>
<div class="cols" id="cols">
<div class="col pack"><h3>Packs</h3><p class="sub">Rows, rules and pages on the core. Nothing outside.</p>{{PACKS}}</div>
<div class="col core"><h3>Core</h3><p class="sub">Rows + spec + a default viewer. Standard library and a browser, nothing else.</p>{{CORE}}</div>
<div class="col adapter"><h3>Adapters</h3><p class="sub">Code only at the boundary with the outside thing it names.</p>{{ADAPTERS}}</div>
</div>
<div class="key"><span><i></i>points the wrong way today (in <code>baseline.csv</code>, fixed after launch)</span><span style="color:var(--held)">pink ring: lives in the wrong folder today</span></div>
<div class="wsbox"><h3>Workshop · never installed</h3>{{WORKSHOP}}</div>
<div class="find"><h3>Known crossings, each with its fix</h3><ul>{{FINDINGS}}</ul></div>
<svg class="links" id="links"></svg>
</div>
<script>
const ARROWS = {{ARROWS}};
function draw(){
  const svg = document.getElementById('links'), wrap = document.getElementById('wrap');
  const W = wrap.getBoundingClientRect();
  svg.setAttribute('width', W.width); svg.setAttribute('height', W.height);
  let s = '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#b4372b"/></marker></defs>';
  ARROWS.forEach((a, i) => {
    const A = document.getElementById('p-' + a.from), B = document.getElementById('p-' + a.to);
    if (!A || !B) return;
    const ra = A.getBoundingClientRect(), rb = B.getBoundingClientRect();
    const right = rb.left > ra.right - 5, left = rb.right < ra.left + 5;
    let x1, y1, x2, y2, c1, c2;
    if (right) { x1 = ra.right - W.left; y1 = ra.top + ra.height / 2 - W.top; x2 = rb.left - W.left; y2 = rb.top + rb.height / 2 - W.top;
      const dx = Math.max(40, (x2 - x1) / 2); c1 = [x1 + dx, y1]; c2 = [x2 - dx, y2]; }
    else if (left) { x1 = ra.left - W.left; y1 = ra.top + ra.height / 2 - W.top; x2 = rb.right - W.left; y2 = rb.top + rb.height / 2 - W.top;
      const dx = Math.max(40, (x1 - x2) / 2); c1 = [x1 - dx, y1]; c2 = [x2 + dx, y2]; }
    else { x1 = ra.right - W.left; y1 = ra.top + ra.height * .35 - W.top; x2 = rb.right - W.left; y2 = rb.top + rb.height * .65 - W.top;
      const bow = 34 + 12 * i; c1 = [x1 + bow, y1]; c2 = [x2 + bow, y2]; }
    s += `<path d="M${x1},${y1} C${c1[0]},${c1[1]} ${c2[0]},${c2[1]} ${x2},${y2}" fill="none" stroke="#b4372b" stroke-width="2" stroke-dasharray="6 4" marker-end="url(#ah)"><title>${a.why.replace(/</g,'&lt;')}</title></path>`;
  });
  svg.innerHTML = s;
}
addEventListener('load', draw); addEventListener('resize', draw);
</script></body></html>
"""

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
