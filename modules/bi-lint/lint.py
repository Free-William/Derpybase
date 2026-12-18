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
  L2  pct-of-distinct     percent of total over a distinct count (COUNTD) drawn as parts of a whole (pie, stack):
                          the parts overlap, so the slices add to more than 100%
  L3  truncated-bar       a bar or area chart (Automatic counts when it draws bars) whose value axis is fixed above
                          zero or logarithmic: bar length stops meaning size
  L4  missing-as-zero     a field drawn on the sheet reads ZN() or IFNULL(x, 0): a missing or held value is drawn as
                          a true zero (DERPYBase keeps "no eligible result" apart from zero)

  python lint.py FILE.twb|.twbx [...] [--out DIR]       writes lint.md and lint.json; exit 1 when anything is flagged
"""
import argparse
import csv
import datetime as dt
import fnmatch
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

VERSION = "bi-lint v0.2 (row-catalog + Power BI + waivers)"
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS_DIR = os.path.join(HERE, "rows")


def _read_rows(name, rows_dir=ROWS_DIR):
    with open(os.path.join(rows_dir, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_rules(rows_dir=ROWS_DIR):
    return [{"id": r["id"], "name": r["name"], "severity": r["severity"], "why": r["why"], "fix": r["fix"]}
            for r in _read_rows("rules.csv", rows_dir)]


def load_conversions(rows_dir=ROWS_DIR):
    tokens = [r["token"] for r in _read_rows("conversions.csv", rows_dir) if r.get("token")]
    return re.compile("(" + "|".join(tokens) + ")", re.I)


def load_pbi_patterns(rows_dir=ROWS_DIR):
    return {r["kind"]: r["pattern"] for r in _read_rows("pbi_patterns.csv", rows_dir)}


RULES = load_rules()
AGG = re.compile(r"\b(SUM|AVG|MIN|MAX|COUNT|COUNTD|ATTR|MEDIAN|PERCENTILE|STDEV|STDEVP|VAR|VARP|TOTAL|WINDOW_\w+|RUNNING_\w+|"
                 r"CORR|COVAR|COVARP|LOOKUP|PREVIOUS_VALUE|RANK\w*|INDEX|SIZE|FIRST|LAST)\s*\(", re.I)
LOD = re.compile(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b", re.I)
ZERO_FILL = re.compile(r"\bZN\s*\(|\bIFNULL\s*\([^()]*(?:\([^()]*\)[^()]*)*,\s*0(?:\.0+)?\s*\)", re.I)
PBI_PATTERNS = load_pbi_patterns()
DAX_ITER_RATIO = re.compile(PBI_PATTERNS["dax_iter_ratio"], re.I | re.S)
DAX_ZERO_FILL = re.compile(PBI_PATTERNS["dax_zero_fill"], re.I | re.S)
PBI_BAR_VISUALS = set(PBI_PATTERNS["pbi_bar_visual"].split("|"))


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


# a divisor that converts each row rather than dividing two amounts (loaded from rows/conversions.csv)
CONVERT = load_conversions()
NUM = r"(?:-?\(?\s*-?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?\s*\)?)"


def _divisor(rest):
    """The operand right of a '/': a bracketed field, a parenthesised group, a number, or a word."""
    rest = rest.lstrip()
    if rest[:1] in "-+" and rest[:1]:
        return _divisor(rest[1:])
    if rest.startswith("["):
        m = re.match(r"(\[[^\]]+\](?:\.\[[^\]]+\])?)", rest)
        return m.group(1) if m else rest
    if rest.startswith("("):
        d = 0
        for i, ch in enumerate(rest):
            d += ch == "("
            d -= ch == ")"
            if d == 0:
                return rest[:i + 1]
        return rest
    m = re.match(r"[\w.]+", rest)
    return m.group(0) if m else rest[:1]


def _constant(op):
    o = op.strip()
    if re.fullmatch(NUM, o, re.I):
        return True
    if o.lower().startswith("[parameters]."):
        return True                                       # a parameter is one value for every row
    if o.startswith("(") and o.endswith(")"):
        inner = o[1:-1]
        return not re.search(r"\[(?!Parameters\])", inner) and not re.search(r"\[lod\]", inner)
    return False


def row_ratio(formula, dims=(), names=None):
    """True for a row-level division of one amount by another, outside any aggregate: a '/' whose divisor isn't a
    constant, a parameter, a dimension, or a per-row conversion (an exchange rate, units per case, days in a period),
    because converting each row and then summing is right. A level-of-detail expression ({FIXED ...: SUM(...)})
    returns a value per row, so it counts as a row-level field here. names maps a field to its caption."""
    f = _strip(formula)
    while LOD.search(f):
        f = re.sub(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b[^{}]*\}", "[lod]", f, flags=re.I)
        if not re.search(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b[^{}]*\}", f, re.I) and LOD.search(f):
            break                                           # an unbalanced brace: leave it to the aggregate check
    if AGG.search(f):
        return False
    for m in re.finditer(r"/", f):
        op = _divisor(f[m.end():])
        if _constant(op):
            continue
        fields = re.findall(r"\[[^\]]+\]", op)
        if fields and all(x in dims or x.lower() == "[parameters]" for x in fields):
            continue
        label = " ".join([op] + [(names or {}).get(x, "") for x in fields])
        if fields and CONVERT.search(label) and "[lod]" not in op:
            continue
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


DATE_PART = re.compile(r"[\[:](yr|qr|mn|wk|dy|tdy|tmn|tyr|tqr|twk|hr|mi|sc|md|my|wd|iyr|iwk|tiyr|tiwk):", re.I)
TABLE_CALC = re.compile(r"\b(LOOKUP|PREVIOUS_VALUE|WINDOW_\w+|RUNNING_\w+)\s*\(", re.I)


def drawn_marks(ws):
    """The marks a sheet draws. Automatic draws bars for a measure against a discrete field that isn't a date part
    (Tableau's own Show Me rule); a date on the other shelf draws a line."""
    marks = {m.get("class") for m in _iter(ws, "mark")}
    if "Automatic" in marks:
        rows = " ".join((x.text or "") for x in ws.iter() if _base(x.tag) == "rows")
        cols = " ".join((x.text or "") for x in ws.iter() if _base(x.tag) == "cols")
        for a, b_ in ((rows, cols), (cols, rows)):
            if re.search(r":qk\]", a) and re.search(r":(nk|ok)\]", b_) and not DATE_PART.search(b_):
                marks.add("Bar")
    return marks


def dims_of(root):
    return {(ds.get("name"), c.get("name")) for ds in _iter(root, "datasource") for c in ds
            if _base(c.tag) == "column" and c.get("role") == "dimension"}


def lint_sheet(root, ws, cs, dims=frozenset()):
    out = []
    name = ws.get("name")
    marks = drawn_marks(ws)
    stacked = bool(marks & {"Bar", "Area"}) and any(_base(e.tag) == "color" for e in ws.iter())
    part_whole = "Pie" in marks or stacked
    shelves = " ".join((x.text or "") for x in ws.iter() if _base(x.tag) in ("rows", "cols"))
    used = set()
    for dep in _iter(ws, "datasource-dependencies"):
        dsn = dep.get("datasource")
        for ci in dep:
            if _base(ci.tag) != "column-instance":
                continue
            inst, col, der = ci.get("name"), ci.get("column"), ci.get("derivation")
            on_view = "[%s].%s" % (dsn, inst) in shelves or any(
                (e.get("column") or "") == "[%s].%s" % (dsn, inst) for e in ws.iter() if _base(e.tag) in ("encoding", "lod", "color", "size", "text", "wedge-size"))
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
            ex = _expand(c["formula"], dsn, cs) if c else ""
            if c and der in ("Sum", "Avg") and row_ratio(ex, {f for d, f in dims if d == dsn},
                                                       {f: caption_of(root, dsn, f) for f in re.findall(r"\[[^\]]+\]", ex)}):
                out.append(("L1" if der == "Sum" else "L1a", name, cap, "%s(%s) where %s = %s" % (der.upper(), cap, cap, c["formula"].strip())))
            if der == "CountD" and tc is not None and tc.get("type") == "PctTotal" and part_whole:
                out.append(("L2", name, cap, "percent of total of COUNTD(%s), drawn as %s" % (cap, "a pie" if "Pie" in marks else "a stack")))
            if c and der not in ("None",) and ZERO_FILL.search(_strip(ex)) and not TABLE_CALC.search(_strip(ex)):
                out.append(("L4", name, cap, "%s reads %s" % (cap, c["formula"].strip())))
    if marks & {"Bar", "Area"}:
        for e in _iter(ws, "encoding"):
            f = e.get("field") or ""
            if e.get("attr") != "space" or not f or f not in shelves:
                continue
            dsn, inst = f[1:].split("].", 1) if f.startswith("[") else ("", f)
            cap = caption_of(root, dsn, "[%s]" % re.sub(r"^\[\w+:|:\w+\]$", "", inst).strip("[]"))
            if e.get("scale") in ("log", "symlog"):
                out.append(("L3", name, cap, "value axis on a %s scale" % e.get("scale")))
            if e.get("range-type") not in ("fixed", "fixedmin", "fixedminindependentmax", "fixedminuniformmax"):
                continue
            try:
                lo = float(e.get("min"))
            except (TypeError, ValueError):
                continue
            if lo > 0:
                out.append(("L3", name, cap, "value axis fixed from %s" % e.get("min")))
    seen, keep = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            keep.append(x)
    return keep


def load_waivers(path):
    """Read declarative rule waivers from CSV (rule,workbook,sheet,field,owner,reason,expires_on)."""
    if not path:
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _apply_waivers(findings, waivers, today=None):
    """Split findings into (active, waived). An expired waiver never suppresses a finding; it tags it."""
    if not waivers:
        return findings, []
    ref_day = today or dt.date.today().isoformat()
    active, waived = [], []
    for f in findings:
        matched, expired = None, None
        for w in waivers:
            if (fnmatch.fnmatchcase(f["rule"], w.get("rule") or "*")
                    and fnmatch.fnmatchcase(f["workbook"], w.get("workbook") or "*")
                    and fnmatch.fnmatchcase(f["sheet"], w.get("sheet") or "*")
                    and fnmatch.fnmatchcase(f["field"], w.get("field") or "*")):
                exp = (w.get("expires_on") or "").strip()
                if exp and exp < ref_day:
                    expired = w
                else:
                    matched = w
                    break
        if matched:
            wf = dict(f, waiver={"owner": matched.get("owner", ""), "reason": matched.get("reason", ""),
                                 "expires_on": matched.get("expires_on", "")})
            waived.append(wf)
        else:
            if expired:
                f = dict(f, waiver_expired={"owner": expired.get("owner", ""), "expires_on": expired.get("expires_on", ""),
                                            "reason": expired.get("reason", "")})
            active.append(f)
    return active, waived


_TMDL_MEASURE = re.compile(r"^\s*measure\s+'?([^'=\n]+?)'?\s*=\s*(.+)$", re.M)


def _strip_dax(expr):
    s = re.sub(r"//[^\n]*|--[^\n]*", "", expr or "")
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r'"(?:[^"]|"")*"', '""', s)


def lint_powerbi(path, waivers=None, today=None):
    """Lint a Power BI TMDL file, PBIP directory, or visual JSON using the same row-driven rules."""
    rules = {r["id"]: r for r in RULES}
    wb = os.path.basename(os.path.normpath(path))
    findings, sheets = [], 0
    files = []
    if os.path.isdir(path):
        for root_dir, _, fnames in os.walk(path):
            for fn in sorted(fnames):
                if fn.lower().endswith((".tmdl", ".json")):
                    files.append(os.path.join(root_dir, fn))
    else:
        files = [path]
    for fp in files:
        text = open(fp, encoding="utf-8", errors="replace").read()
        sheet = os.path.relpath(fp, path) if os.path.isdir(path) else os.path.basename(fp)
        if fp.lower().endswith(".tmdl"):
            sheets += 1
            for m in _TMDL_MEASURE.finditer(text):
                name, expr = m.group(1).strip(), m.group(2).strip()
                clean = _strip_dax(expr)
                it = DAX_ITER_RATIO.search(clean)
                if it:
                    fn_name, inner = it.group(1).upper(), it.group(2)
                    norm = re.sub(r"\bDIVIDE\s*\(\s*([^,]+),\s*([^,)]+)(?:,[^)]*)?\)", r"(\1) / (\2)", inner, flags=re.I)
                    if row_ratio(norm):
                        r = {**rules["L1"], "severity": "check", "why": "an average of a ratio computed row by row: every row weighs the same"} if fn_name == "AVERAGEX" else rules["L1"]
                        findings.append({"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb,
                                         "sheet": sheet, "field": name, "detail": "%s in DAX: %s" % (fn_name, expr),
                                         "why": r["why"], "fix": "use DIVIDE(SUM(...), SUM(...)) instead of %s over a row division" % fn_name})
                if DAX_ZERO_FILL.search(clean):
                    r = rules["L4"]
                    findings.append({"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb,
                                     "sheet": sheet, "field": name, "detail": "%s replaces BLANK() with 0: %s" % (name, expr),
                                     "why": r["why"], "fix": r["fix"]})
        elif fp.lower().endswith(".json"):
            try:
                doc = json.loads(text)
            except ValueError:
                continue
            visuals = doc.get("visuals") if isinstance(doc, dict) and isinstance(doc.get("visuals"), list) else ([doc] if isinstance(doc, dict) and "visualType" in doc else [])
            for vis in visuals:
                if not isinstance(vis, dict):
                    continue
                sheets += 1
                vtype = vis.get("visualType") or ""
                vname = vis.get("name") or sheet
                axis = vis.get("valueAxis") or {}
                if vtype in PBI_BAR_VISUALS:
                    r = rules["L3"]
                    if str(axis.get("axisScale", "")).lower() in ("log", "symlog"):
                        findings.append({"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb,
                                         "sheet": vname, "field": axis.get("field") or vtype,
                                         "detail": "Power BI %s valueAxis on a %s scale" % (vtype, axis.get("axisScale")),
                                         "why": r["why"], "fix": r["fix"]})
                    try:
                        lo = float(axis["start"]) if axis.get("start") is not None else None
                    except (TypeError, ValueError):
                        lo = None
                    if lo is not None and lo > 0:
                        findings.append({"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb,
                                         "sheet": vname, "field": axis.get("field") or vtype,
                                         "detail": "Power BI %s valueAxis fixed from %s" % (vtype, axis["start"]),
                                         "why": r["why"], "fix": r["fix"]})
    active, waived = _apply_waivers(findings, waivers, today)
    out = {"workbook": wb, "sheets": sheets, "findings": active}
    if waived:
        out["waived"] = waived
    return out


def lint(path, waivers=None, today=None):
    if os.path.isdir(path) or path.lower().endswith((".tmdl", ".json")):
        return lint_powerbi(path, waivers=waivers, today=today)
    wb, root = load(path)
    cs = calcs(root)
    rules = {r["id"]: r for r in RULES}
    findings = []
    sheets = [ws for ws in _iter(root, "worksheet")]
    dims = dims_of(root)
    zero_seen = {}
    for ws in sheets:
        for rid, sheet, field, detail in lint_sheet(root, ws, cs, dims):
            r = dict(rules["L1"], severity="check", why="an average of a ratio computed row by row: every row weighs the "
                     "same, which is sometimes meant (an average rate per claim) and often not") if rid == "L1a" else rules[rid]
            if rid == "L4" and field in zero_seen:       # once per field: the same calculation on ten sheets is one finding
                zero_seen[field]["also_on"].append(sheet)
                continue
            f = {"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb, "sheet": sheet,
                 "field": field, "detail": detail, "why": r["why"], "fix": r["fix"]}
            if rid == "L4":
                f["also_on"] = []
                zero_seen[field] = f
            findings.append(f)
    active, waived = _apply_waivers(findings, waivers, today)
    out = {"workbook": wb, "sheets": len(sheets), "findings": active}
    if waived:
        out["waived"] = waived
    return out


def lint_md(results):
    out = ["# Workbook lint", "", "Read-only: nothing in these workbooks was changed. %s." % VERSION, ""]
    for res in results:
        waived = res.get("waived") or []
        w_note = (", %d waived" % len(waived)) if waived else ""
        out += ["## %s (%d sheets, %d findings%s)" % (res["workbook"], res["sheets"], len(res["findings"]), w_note), ""]
        if not res["findings"]:
            out += ["Nothing flagged.", ""]
        for f in res["findings"]:
            also = " (also on %d more sheet(s): %s)" % (len(f["also_on"]), ", ".join(f["also_on"])) if f.get("also_on") else ""
            exp = (" [EXPIRED WAIVER %s by %s]" % (f["waiver_expired"]["expires_on"], f["waiver_expired"]["owner"])) if f.get("waiver_expired") else ""
            out += ["- **%s %s** (%s) on sheet *%s*%s, field *%s*: %s.%s %s. Fix: %s." % (
                f["rule"], f["name"], f["severity"], f["sheet"], also, f["field"], f["detail"], exp, f["why"][0].upper() + f["why"][1:], f["fix"])]
        if waived:
            out += ["", "### Waived findings", ""]
            for f in waived:
                w = f["waiver"]
                out += ["- ~~%s %s~~ on *%s* (*%s*) — waived by %s until %s: %s" % (
                    f["rule"], f["name"], f["sheet"], f["field"], w["owner"] or "?", w["expires_on"] or "no expiry", w["reason"])]
        out.append("")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--out", default=".")
    p.add_argument("--waivers", default=None, help="CSV file of approved waivers (rule,workbook,sheet,field,owner,reason,expires_on)")
    p.add_argument("--today", default=None, help="ISO date YYYY-MM-DD for checking waiver expiry")
    a = p.parse_args(argv)
    waivers = load_waivers(a.waivers)
    results = [lint(f, waivers=waivers, today=a.today) for f in a.files]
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
