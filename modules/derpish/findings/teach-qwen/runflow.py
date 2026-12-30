# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A flowchart that runs: a Derpish row program drawn as boxes, then run on every row of a real table, with each
row's path through the boxes kept as rows.

Will (2026-12-30): "I wish this was in Visio decades ago". A drawn flowchart says what should happen; this one is
the program, so it also shows what DID happen to each row: which value every box gave it, which boxes it never
reached (Derpish steps are lazy), and which rows took a lane nobody drew, such as a blank day that comes out
"before" every due day (gap Q03).

Rows out, in the shape the process-flows module uses (PR 170, modules/process-log/flows: flow/step/kind/label/doer/
freedom/level/enforced_by/evidence and flow/src/dst/cond), so one drawing approach serves both: a process chart
coloured by what holds each box, and a program chart coloured by what each row did there. Plus one row per
(row, box) in passes.csv, the part no drawing tool keeps.

    python runflow.py --set <set folder> --item lib1 [--program "came back late"] --out <folder>
    python runflow.py --set dev --bundle early.txt --family library --out <folder>   # any bundle, e.g. a model's
"""
import argparse
import csv
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qa1  # noqa: E402
dl = qa1.dl


def show(v):
    if isinstance(v, dl.Held):
        return "held"
    if v is True or v is False:
        return "yes" if v else "no"
    if v == "":
        return "blank"
    return str(qa1.norm(v))


def row_program(programs):
    """The program the answer runs once per row: the first helper the answer program hands a list to."""
    main = programs[0]
    names = {p["program"] for p in programs[1:]}
    T = dl.Language()
    qa1.load(T, programs)
    for st in T.steps[(main["program"], qa1.SCOPE)]:
        for a in st["args"].split("|"):
            if a in names:
                return a
    return programs[1]["program"] if len(programs) > 1 else None


def trace_rows(programs, prog, table, key):
    """{row id: {step name: shown value}} for `prog` run on each row alone, plus the step rows in order."""
    T = dl.Language()
    probs = qa1.load(T, programs)
    if probs:
        raise SystemExit("; ".join(probs))
    steps = T.steps[(prog, qa1.SCOPE)]
    take = T.programs[(prog, qa1.SCOPE)]["takes"]
    out = {}
    for r in table:
        tr = []
        try:
            dl.run(T, prog, qa1.SCOPE, {take: r}, trace=tr)
        except Exception as e:  # a crash is a lane too
            tr.append((prog, "answer", dl.Held("crashed: %s" % type(e).__name__)))
        out[r.get(key, "?")] = {n: show(v) for p, n, v in tr if p == prog}
    return steps, out


def flow_rows(flow, programs, prog, steps, passes):
    """steps.csv / edges.csv rows in the process-flows shape."""
    T = dl.Language()
    qa1.load(T, programs)
    names = {s["name"] for s in steps}
    take = T.programs[(prog, qa1.SCOPE)]["takes"]
    lines = dict(zip([s["name"] for s in steps], next(p for p in programs if p["program"] == prog)["lines"]))
    srows, erows = [dict(flow=flow, step="S0", kind="start", label="each row of the table, one at a time (%s)" % take,
                         doer="derpish", freedom="fixed", level="checked", enforced_by="file:qa1.py",
                         evidence="%d rows" % len(passes))], []
    ids = {take: "S0"}
    for i, s in enumerate(steps, 1):
        ids[s["name"]] = "S%d" % i
        vals = [p.get(s["name"], "not reached") for p in passes.values()]
        kinds = sorted(set(vals))
        kind = "end" if s["name"] == "answer" else ("decide" if set(vals) <= {"yes", "no", "held", "not reached"} else "act")
        tally = ", ".join("%s %d" % (k, vals.count(k)) for k in kinds) if len(kinds) <= 6 else "%d values" % len(kinds)
        srows.append(dict(flow=flow, step=ids[s["name"]], kind=kind,
                          label=re.sub(r"^\d+\. ", "", lines.get(s["name"], s["name"])), doer="derpish", freedom="fixed",
                          level="checked", enforced_by="run:runflow.py", evidence=tally))
        for a in s["args"].split("|"):
            if a in ids:
                erows.append(dict(flow=flow, src=ids[a], dst=ids[s["name"]], cond=""))
    for s in steps:   # an unused name never reaches answer: Pip already refuses those
        pass
    return srows, erows


def mermaid(srows, erows, passes, lane=None):
    """The chart; with lane (a row id), that row's value is printed in every box and its boxes are lit."""
    out = ["flowchart TD"]
    p = passes.get(lane, {}) if lane else {}
    for s in srows:
        label = html.escape(s["label"]).replace('"', "'")
        extra = s["evidence"] if not lane else "row %s: %s" % (lane, p.get(_name(s), "not reached") if s["step"] != "S0" else "in")
        text = '"%s<br/><i>%s</i>"' % (label, html.escape(extra))
        out.append("    %s%s" % (s["step"], ("{%s}" if s["kind"] == "decide" else "[%s]") % text))
    for e in erows:
        out.append("    %s --> %s" % (e["src"], e["dst"]))
    if lane:
        lit = [s["step"] for s in srows if s["step"] == "S0" or p.get(_name(s), "not reached") != "not reached"]
        out.append("    classDef lit fill:#fff4c2,stroke:#b8860b,stroke-width:3px")
        out.append("    class %s lit" % ",".join(lit))
    return "\n".join(out)


_NAMES = {}


def _name(s):
    return _NAMES.get((s["flow"], s["step"]), "")


def page(title, table, key, charts, lede=""):
    """One self-contained HTML page: the table on the left, each chart's boxes on the right; pick a row and its path
    lights up in every chart at once, with the value each box gave it. charts: [(heading, srows, erows, passes)]"""
    read = []   # the columns the programs read come first, so the ones that matter stay in sight on a narrow screen
    for _h, srows, _e, _p in charts:
        for st in srows:
            read += [c for c in re.findall(r'"([^"]+)"', st["label"]) if c in table[0] and c not in read]
    cols = [key] + read + [c for c in table[0] if c != key and c not in read]
    data = {"key": key, "cols": cols, "rows": table, "charts": []}
    for head, srows, erows, passes in charts:
        head, _, short = head.partition(" || ")
        data["charts"].append({"head": head, "short": short or head, "steps": [dict(s, name=_name(s)) for s in srows], "edges": erows,
                               "passes": passes})
    js = json.dumps(data).replace("</", "<\\/")
    return PAGE.replace("{{title}}", html.escape(title)).replace("{{lede}}", html.escape(lede)).replace("{{data}}", js)


PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{{title}}</title>
<meta name="claude:search" content="A flowchart that runs: each chart is a small plain-English program drawn as boxes, run on every row of a table. Pick a row and its path lights up, with the value each box gave it. Like a Visio process diagram that also shows what really happened to each record.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=Inter:wght@400;600&display=swap">
<style>
:root{color-scheme:light dark;--bg:light-dark(#dff1f7,#06222e);--ink:light-dark(#06222e,#dff1f7);--mute:light-dark(#3d5b67,#9fc3d0);--line:light-dark(#a9cfdc,#24505f);--card:light-dark(#ffffff,#0c3242);--lit:#ff2e7e;--litbg:light-dark(#ffe3ee,#4a1430);--yes:light-dark(#0b6b43,#62e0a6);--no:light-dark(#9a2b1b,#ff9a86);--blank:light-dark(#c4005a,#ff7fb0);--held:light-dark(#7a5a00,#ffd36a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}body{margin:0;font:16px/1.5 Inter,system-ui,sans-serif;background:var(--bg);color:var(--ink);overflow-x:clip}
header{padding:26px 22px 8px;max-width:1240px;margin:auto}h1{font:600 clamp(28px,4.4vw,46px)/1.05 "Space Grotesk",system-ui,sans-serif;margin:0 0 10px}
header p{margin:0;color:var(--mute);max-width:70ch}.figs{display:flex;flex-wrap:wrap;gap:22px;margin:16px 0 0}.figs b{display:block;font:600 34px/1 "Space Grotesk",sans-serif}.figs b.hot{color:var(--lit)}.figs span{font-size:13px;color:var(--mute)}
main{display:grid;grid-template-columns:minmax(0,34%) minmax(0,1fr);gap:22px;padding:16px 22px 32px;max-width:1240px;margin:auto}main>div:first-child{overflow-x:auto}
@media (max-width:820px){main{grid-template-columns:minmax(0,1fr)}}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:7px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}th{font-weight:600}
tbody tr{cursor:pointer;transition:background .15s}tbody tr:hover{background:var(--litbg)}tbody tr.on{background:var(--litbg);box-shadow:inset 4px 0 var(--lit)}
tbody tr:focus-visible{outline:2px solid var(--lit);outline-offset:-2px}td.blank{color:var(--blank);font-style:italic;font-weight:600}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:22px;align-content:start}
.chart h2{font:600 17px/1.25 "Space Grotesk",sans-serif;margin:0 0 10px}.box{background:var(--card);border:1.5px solid var(--line);border-radius:10px;padding:9px 12px;transition:border-color .2s,background .2s,transform .2s,opacity .2s}
.box.decide{border-radius:22px}.box .lab{font-size:14px}.box .tally{font-size:13px;color:var(--mute);margin-top:3px}
.box .val{font-weight:600;font-size:14px;margin-top:3px;display:none}.picked .box .val{display:block}.picked .box .tally{display:none}
.box.lit{border-color:var(--lit);transform:translateX(5px)}.box.skip{opacity:.4}
.arrow{height:12px;margin-left:22px;border-left:2px solid var(--line);transition:border-color .2s}.box.lit+.arrow{border-color:var(--lit)}
.v-yes{color:var(--yes)}.v-no{color:var(--no)}.v-blank{color:var(--blank)}.v-held{color:var(--held)}
.lane{font-size:13px;margin-top:4px;color:var(--blank);font-weight:600}.note{font-size:13px;color:var(--mute);margin-top:10px}
@media (prefers-reduced-motion:reduce){*{transition:none!important}.box.lit{transform:none}}
</style></head><body>
<header><h1>{{title}}</h1><p>{{lede}}</p><div class="figs" id="figs"></div></header>
<main><div><table id="t"><thead></thead><tbody></tbody></table></div><div class="charts" id="c"></div></main>
<script>
const D={{data}};
const cls=v=>v==="yes"?"v-yes":v==="no"?"v-no":v==="blank"?"v-blank":v==="held"||String(v).startsWith("held")?"v-held":"";
const th=document.querySelector("#t thead"),tb=document.querySelector("#t tbody"),C=document.getElementById("c");
th.innerHTML="<tr>"+D.cols.map(c=>"<th></th>").join("")+"</tr>";[...th.querySelectorAll("th")].forEach((e,i)=>e.textContent=D.cols[i]);
D.rows.forEach(r=>{const tr=document.createElement("tr");tr.tabIndex=0;D.cols.forEach(c=>{const td=document.createElement("td");const v=r[c];td.textContent=v===""?"blank":v;if(v==="")td.className="blank";tr.appendChild(td)});
 tr.addEventListener("click",()=>pick(r[D.key],tr));tr.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();pick(r[D.key],tr)}});tb.appendChild(tr)});
D.charts.forEach((ch,ci)=>{const d=document.createElement("section");d.className="chart";const h=document.createElement("h2");h.textContent=ch.head;d.appendChild(h);
 ch.steps.forEach((s,i)=>{const b=document.createElement("div");b.className="box "+s.kind;b.dataset.name=s.name;
  const l=document.createElement("div");l.className="lab";l.textContent=s.label;const t=document.createElement("div");t.className="tally";t.textContent=s.evidence;
  const v=document.createElement("div");v.className="val";b.append(l,t,v);
  const blanks=Object.values(ch.passes).filter(p=>p[s.name]==="blank").length;
  if(blanks&&s.kind!=="start"){const ln=document.createElement("div");ln.className="lane";ln.textContent="blank lane: "+blanks+" rows";b.appendChild(ln)}
  if(s.kind==="end"){const ps=Object.values(ch.passes);const yes=ps.filter(p=>p[s.name]==="yes");const fromBlank=yes.filter(p=>Object.values(p).includes("blank")).length;
   if(fromBlank){const ln=document.createElement("div");ln.className="lane";ln.textContent=fromBlank+" of "+yes.length+" yes answers came down the blank lane";b.appendChild(ln)}}
  d.appendChild(b);if(i<ch.steps.length-1){const a=document.createElement("div");a.className="arrow";d.appendChild(a)}});C.appendChild(d)});
{const F=document.getElementById("figs");D.charts.forEach((ch,ci)=>{const end=ch.steps.find(s=>s.kind==="end");const ps=Object.values(ch.passes);const y=ps.filter(p=>p[end.name]==="yes").length;
 const d=document.createElement("div");const b=document.createElement("b");b.textContent=y;if(ci===0)b.className="hot";const sp=document.createElement("span");sp.textContent=ch.short||ch.head;d.append(b,sp);F.appendChild(d)})}
function pick(id,tr){[...tb.children].forEach(x=>x.classList.toggle("on",x===tr));
 [...C.children].forEach((sec,ci)=>{sec.classList.add("picked");const p=D.charts[ci].passes[id]||{};
  [...sec.querySelectorAll(".box")].forEach(b=>{const n=b.dataset.name;const v=n?(p[n]??"not reached"):"row "+id;
   b.classList.toggle("lit",v!=="not reached");b.classList.toggle("skip",v==="not reached");const e=b.querySelector(".val");e.textContent=v;e.className="val "+cls(v)})})}
</script><p class="note" style="max-width:1240px;margin:0 auto;padding:0 22px 28px">Sample data: twelve made-up library loans. The charts are drawn from the program rows, and every value comes from running them.</p></body></html>"""


def chart(S, family, programs, flow, head, prog=None):
    table = S.table(family)
    key = next(c["column"] for c in S.columns if c["family"] == family)
    prog = prog or row_program(programs)
    steps, passes = trace_rows(programs, prog, table, key)
    for i, s in enumerate(steps, 1):
        _NAMES[(flow, "S%d" % i)] = s["name"]
    srows, erows = flow_rows(flow, programs, prog, steps, passes)
    return table, key, (head, srows, erows, passes)


def write(out, name, rows):
    if not rows:
        return
    with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "cloud-trials", "conditions"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--item", action="append", default=[], help="gold bundle of an item (repeat to compare)")
    ap.add_argument("--bundle", action="append", default=[], help="a bundle file: heading|path (repeat to compare)")
    ap.add_argument("--family")
    ap.add_argument("--title", default="A flowchart that runs")
    ap.add_argument("--lede", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    S = qa1.Set(a.set)
    os.makedirs(a.out, exist_ok=True)
    charts, steps_all, edges_all, passes_all = [], [], [], []
    todo = [("F%d" % (i + 1), S.items[it]["family"], S.gold[it], "%s (gold %s)" % (S.gold[it][0]["program"], it))
            for i, it in enumerate(a.item)]
    for j, b in enumerate(a.bundle):
        head, path = b.rsplit("|", 1)
        todo.append(("F%d" % (len(todo) + 1), a.family, qa1.parse_reply(open(path, encoding="utf-8").read())["programs"], head))
    for flow, family, programs, head in todo:
        table, key, ch = chart(S, family, programs, flow, head)
        charts.append(ch)
        steps_all += ch[1]
        edges_all += ch[2]
        passes_all += [dict(flow=flow, row=rid, step=n, value=v) for rid, p in ch[3].items() for n, v in p.items()]
        with open(os.path.join(a.out, flow + ".mmd"), "w", encoding="utf-8") as f:
            f.write(mermaid(ch[1], ch[2], ch[3]) + "\n")
    write(a.out, "steps.csv", steps_all)
    write(a.out, "edges.csv", edges_all)
    write(a.out, "passes.csv", passes_all)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page(a.title, table, key, charts, a.lede))
    print("wrote", a.out, len(charts), "charts", len(passes_all), "passes")


if __name__ == "__main__":
    main()
