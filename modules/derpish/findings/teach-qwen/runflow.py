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
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402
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
    return pagekit.fill(pagekit.read(PAGE), {"{{title}}": html.escape(title), "{{heading}}": html.escape(title), "{{lede}}": html.escape(lede),
                                             "{{data}}": pagekit.js(data)}, "runflow")


PAGE = os.path.join(HERE, "runflow.html")   # the page is a template file, filled by pagekit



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
