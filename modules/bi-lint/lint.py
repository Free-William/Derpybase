#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""T7 · Lint your Tableau workbooks (DRAFT).

A blend module: it reads a team's own .twb or .twbx files and flags the sheets that would mislead a reader, with the
reason and the fix. It never edits a workbook. The rules are rows (RULES below, also written to lint.json), so a
Power BI version (P5 in doc 19) adds rows, not a new design.

Every rule reads what Tableau's own file says, checked against Tableau's published schema (tableau-document-schemas,
2026.3): column-instance derivations, table-calc types, mark classes, axis encodings.

  L1  summed-ratio        a row-level division (a calculated field like [paid]/[claims]) added up with SUM or
                          averaged with AVG on a sheet: big and small rows weigh the same; a ratio of sums is meant
  L2  pct-of-distinct     percent of total over a distinct count (COUNTD): the parts overlap, so they don't add to the
                          whole the percentages claim
  L3  truncated-bar       a bar or area chart whose value axis is fixed to start above zero: bar length stops
                          meaning size
  L4  missing-as-zero     a field drawn on the sheet reads ZN() or IFNULL(x, 0): a missing or held value is drawn as
                          a true zero (DERPYBase keeps "no eligible result" apart from zero)

  python lint.py FILE.twb|.twbx [...] [--out DIR]       writes lint.md and lint.json; exit 1 when anything is flagged
"""
import argparse
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

VERSION = "bi-lint v0.1 (draft)"
RULES = [
    {"id": "L1", "name": "summed-ratio", "severity": "misleading",
     "why": "a ratio computed row by row, then added up or averaged: big and small rows weigh the same, so the total isn't the ratio of the totals",
     "fix": "compute the ratio of sums: SUM([a]) / SUM([b]) in the calculation, and drag it on as AGG()"},
    {"id": "L2", "name": "pct-of-distinct", "severity": "misleading",
     "why": "percent of total over a distinct count: one member can sit in several parts, so the parts add to more than the whole",
     "fix": "divide by the distinct count of the whole, {FIXED : COUNTD([x])}, or show the counts without a percentage"},
    {"id": "L3", "name": "truncated-bar", "severity": "misleading",
     "why": "a bar or area chart whose value axis starts above zero: bar length no longer shows size",
     "fix": "let the axis include zero (Edit Axis > Automatic, Include zero), or draw dots or a line instead of bars"},
    {"id": "L4", "name": "missing-as-zero", "severity": "check",
     "why": "ZN() or IFNULL(x, 0) draws a missing or held value as a true zero",
     "fix": "leave missing values empty, or show them as a separate state; keep zero for a confirmed zero"},
]
AGG = re.compile(r"\b(SUM|AVG|MIN|MAX|COUNT|COUNTD|ATTR|MEDIAN|PERCENTILE|STDEV|STDEVP|VAR|VARP|TOTAL|WINDOW_\w+|RUNNING_\w+|"
                 r"CORR|COVAR|COVARP|LOOKUP|PREVIOUS_VALUE|RANK\w*|INDEX|SIZE|FIRST|LAST)\s*\(", re.I)
LOD = re.compile(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b", re.I)
ZERO_FILL = re.compile(r"\bZN\s*\(|\bIFNULL\s*\([^()]*(?:\([^()]*\)[^()]*)*,\s*0(?:\.0+)?\s*\)", re.I)


def _base(tag):
    """Feature-flag variants (Desktop 2020.2+ writes '_.fcp.Flag.true...tag') count as the tag they stand for."""
    return tag.rsplit("...", 1)[-1] if tag.startswith("_.fcp.") else tag


def _iter(el, name):
    return (x for x in el.iter() if _base(x.tag) == name)


def _strip(formula):
    """A formula without comments and string literals, so a '/' or ZN inside text doesn't count."""
    f = re.sub(r"//[^\n]*", "", formula or "")
    f = re.sub(r'"(?:[^"]|"")*"', '""', f)
    return re.sub(r"'(?:[^']|'')*'", "''", f)


def row_ratio(formula):
    """True for a row-level division: a '/' whose divisor isn't a constant, outside any aggregate. A level-of-detail
    expression ({FIXED ...: SUM(...)}) returns a value per row, so it counts as a row-level field here."""
    f = _strip(formula)
    while LOD.search(f):
        f = re.sub(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b[^{}]*\}", "[lod]", f, flags=re.I)
        if not re.search(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b[^{}]*\}", f, re.I) and LOD.search(f):
            break                                           # an unbalanced brace: leave it to the aggregate check
    if AGG.search(f):
        return False
    for m in re.finditer(r"/\s*(\S)", f):
        rest = f[m.start(1):]
        if not re.match(r"(\d+(\.\d+)?|\.\d+)\s*($|[)+\-*/,\s])", rest):
            return True
    return False


def load(path):
    """(name, root) for a .twb, or the .twb inside a .twbx."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".twb") and "/" not in n.strip("/")] or \
                    [n for n in z.namelist() if n.lower().endswith(".twb")]
            if not names:
                raise ValueError("%s holds no .twb" % path)
            return names[0], ET.fromstring(z.read(names[0]))
    return os.path.basename(path), ET.parse(path).getroot()


def calcs(root):
    """{(datasource name, '[field]'): {'formula', 'caption'}} for every calculated field in the workbook, worksheet
    copies included (a sheet's datasource-dependencies repeat the calculation)."""
    out = {}
    for ds in _iter(root, "datasource"):
        dsn = ds.get("name")
        for c in ds:
            if _base(c.tag) != "column":
                continue
            calc = next((x for x in c if _base(x.tag) == "calculation"), None)
            if calc is not None and calc.get("formula") is not None:
                out[(dsn, c.get("name"))] = {"formula": calc.get("formula"), "caption": c.get("caption") or c.get("name").strip("[]")}
    for dep in _iter(root, "datasource-dependencies"):
        dsn = dep.get("datasource")
        for c in dep:
            calc = next((x for x in c if _base(x.tag) == "calculation"), None) if _base(c.tag) == "column" else None
            if calc is not None and calc.get("formula") is not None:
                out.setdefault((dsn, c.get("name")), {"formula": calc.get("formula"), "caption": c.get("caption") or c.get("name").strip("[]")})
    return out


def _expand(formula, dsn, cs, depth=0):
    """The formula with every calculated field it reads written out, so a ZN or division one level down counts."""
    if depth > 8:
        return formula
    def sub(m):
        c = cs.get((dsn, m.group(0)))
        return "(%s)" % _expand(c["formula"], dsn, cs, depth + 1) if c else m.group(0)
    return re.sub(r"\[[^\]]+\]", sub, formula or "")


def caption_of(root, dsn, field):
    for ds in _iter(root, "datasource"):
        if ds.get("name") == dsn:
            for c in ds:
                if _base(c.tag) == "column" and c.get("name") == field:
                    return c.get("caption") or field.strip("[]")
    return field.strip("[]")


def lint_sheet(root, ws, cs):
    out = []
    name = ws.get("name")
    marks = {m.get("class") for m in _iter(ws, "mark")}
    shelves = " ".join((x.text or "") for x in ws.iter() if _base(x.tag) in ("rows", "cols"))
    used = set()
    for dep in _iter(ws, "datasource-dependencies"):
        dsn = dep.get("datasource")
        for ci in dep:
            if _base(ci.tag) != "column-instance":
                continue
            inst, col, der = ci.get("name"), ci.get("column"), ci.get("derivation")
            on_view = "[%s].%s" % (dsn, inst) in shelves or any(
                (e.get("column") or "") == "[%s].%s" % (dsn, inst) for e in ws.iter() if _base(e.tag) in ("encoding", "lod", "color", "size", "text"))
            if not on_view:
                # an instance listed only as a dependency (a filter, a sort) isn't drawn
                on_view = any(("[%s].%s" % (dsn, inst)) in (v or "") for e in ws.iter() for v in e.attrib.values()
                              if _base(e.tag) not in ("column-instance", "filter"))
            if not on_view:
                continue
            used.add((dsn, col))
            c = cs.get((dsn, col))
            cap = c["caption"] if c else caption_of(root, dsn, col)
            tc = next((x for x in ci if _base(x.tag) == "table-calc"), None)
            if c and der in ("Sum", "Avg") and row_ratio(_expand(c["formula"], dsn, cs)):
                out.append(("L1", name, cap, "%s(%s) where %s = %s" % (der.upper(), cap, cap, c["formula"].strip())))
            if der == "CountD" and tc is not None and tc.get("type") == "PctTotal":
                out.append(("L2", name, cap, "percent of total of COUNTD(%s)" % cap))
            if c and der not in ("None",) and ZERO_FILL.search(_strip(_expand(c["formula"], dsn, cs))):
                out.append(("L4", name, cap, "%s reads %s" % (cap, c["formula"].strip())))
    if marks & {"Bar", "Area"}:
        for e in _iter(ws, "encoding"):
            if e.get("attr") != "space" or e.get("range-type") not in ("fixed", "fixedmin", "fixedminindependentmax"):
                continue
            try:
                lo = float(e.get("min"))
            except (TypeError, ValueError):
                continue
            f = e.get("field") or ""
            if lo > 0 and f and f in shelves:
                dsn, inst = f[1:].split("].", 1) if f.startswith("[") else ("", f)
                cap = re.sub(r"^\[\w+:|:\w+\]$", "", inst).strip("[]")
                out.append(("L3", name, caption_of(root, dsn, "[%s]" % cap), "value axis fixed from %s" % e.get("min")))
    seen, keep = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            keep.append(x)
    return keep


def lint(path):
    wb, root = load(path)
    cs = calcs(root)
    rules = {r["id"]: r for r in RULES}
    findings = []
    sheets = [ws for ws in _iter(root, "worksheet")]
    for ws in sheets:
        for rid, sheet, field, detail in lint_sheet(root, ws, cs):
            r = rules[rid]
            findings.append({"rule": rid, "name": r["name"], "severity": r["severity"], "workbook": wb, "sheet": sheet,
                             "field": field, "detail": detail, "why": r["why"], "fix": r["fix"]})
    return {"workbook": wb, "sheets": len(sheets), "findings": findings}


def lint_md(results):
    out = ["# Workbook lint", "", "Read-only: nothing in these workbooks was changed. %s." % VERSION, ""]
    for res in results:
        out += ["## %s (%d sheets, %d findings)" % (res["workbook"], res["sheets"], len(res["findings"])), ""]
        if not res["findings"]:
            out += ["Nothing flagged.", ""]
        for f in res["findings"]:
            out += ["- **%s %s** on sheet *%s*, field *%s*: %s. %s. Fix: %s." % (f["rule"], f["name"], f["sheet"], f["field"],
                                                                                  f["detail"], f["why"].capitalize(), f["fix"])]
        out.append("")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--out", default=".")
    a = p.parse_args(argv)
    results = [lint(f) for f in a.files]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "lint.json"), "w") as f:
        json.dump({"by": VERSION, "rules": RULES, "results": results}, f, indent=1)
    with open(os.path.join(a.out, "lint.md"), "w") as f:
        f.write(lint_md(results))
    n = sum(len(r["findings"]) for r in results)
    print("%d workbook(s), %d finding(s); lint.md and lint.json in %s" % (len(results), n, a.out))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
