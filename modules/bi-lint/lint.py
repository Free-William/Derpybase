#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""T7 · Lint your Tableau workbooks (DRAFT).

A blend module: it reads a team's own .twb or .twbx files and flags the sheets that would mislead a reader, with the
reason and the fix. It never edits a workbook. Every rule lives as a row in modules/bi-lint/rules.csv (copied into
lint.json) and is shared with bi-improve (T1b) and pbi-improve (P1b), so Power BI's workbook linter (P5 in doc 19)
adds rows, not a new design.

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

  python lint.py FILE.twb|.twbx [...] [--out DIR] [--rules CSV]  writes lint.md and lint.json; exit 1 when flagged
  python lint.py --check-rules [--rules CSV]                     validates the shared rules.csv table
"""
import argparse
import csv
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.csv")
VERSION = "bi-lint v0.2 (draft)"
RULE_FIELDS = ("id", "tool", "variant", "name", "severity", "pattern", "why", "fix", "caveat", "source")
REQUIRED_RULE_FIELDS = ("id", "tool", "variant", "name", "severity", "why", "fix")
SEVERITIES = ("misleading", "check")
TOOLS = ("tableau", "powerbi")


def check_rules(rows):
    """Validate rows from rules.csv. Returns a list of error strings (empty means clean)."""
    errs = []
    if not rows:
        return ["rules table is empty"]
    seen = set()
    names_by_id = {}
    for idx, r in enumerate(rows, start=2):
        rid = (r.get("id") or "").strip()
        tool = (r.get("tool") or "").strip()
        variant = (r.get("variant") or "").strip()
        label = "row %d (%s/%s/%s)" % (idx, rid or "?", tool or "?", variant or "?")
        for k in REQUIRED_RULE_FIELDS:
            if not (r.get(k) or "").strip():
                errs.append("%s: missing required field %r" % (label, k))
        if tool and tool not in TOOLS:
            errs.append("%s: unknown tool %r (expected one of %s)" % (label, tool, ", ".join(TOOLS)))
        sev = (r.get("severity") or "").strip()
        if sev and sev not in SEVERITIES:
            errs.append("%s: unknown severity %r (expected one of %s)" % (label, sev, ", ".join(SEVERITIES)))
        key = (rid, tool, variant)
        if rid and tool and variant:
            if key in seen:
                errs.append("%s: duplicate rule key %r" % (label, key))
            seen.add(key)
        name = (r.get("name") or "").strip()
        if rid and name:
            prev = names_by_id.setdefault(rid, name)
            if prev != name:
                errs.append("%s: rule %s name %r disagrees with %r" % (label, rid, name, prev))
        pat = (r.get("pattern") or "").strip()
        if pat:
            try:
                re.compile(pat, re.I)
            except re.error as e:
                errs.append("%s: invalid regex pattern: %s" % (label, e))
    return errs


def load_rules(path=RULES_PATH, tool=None, variant=None):
    """Read and validate the shared rule rows from rules.csv, optionally filtered by tool and/or variant."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        missing = [c for c in RULE_FIELDS if c not in header]
        if missing:
            raise ValueError("%s: missing required column(s): %s" % (path, ", ".join(missing)))
        raw = [{k: (r.get(k) or "").strip() for k in RULE_FIELDS} for r in reader]
    errs = check_rules(raw)
    if errs:
        raise ValueError("; ".join(errs))
    return [r for r in raw if (tool is None or r["tool"] == tool) and (variant is None or r["variant"] == variant)]


def rule(rule_id, tool="tableau", variant="base", path=RULES_PATH):
    """Return one validated rule row by (id, tool, variant)."""
    hits = [r for r in load_rules(path, tool=tool, variant=variant) if r["id"] == rule_id]
    if not hits:
        raise KeyError("no rule row for (%s, %s, %s) in %s" % (rule_id, tool, variant, path))
    return hits[0]


def public_rules(path=RULES_PATH, tool="tableau", variant="base"):
    """Rule rows in lint.json's five-key shape (id, name, severity, why, fix)."""
    return [{"id": r["id"], "name": r["name"], "severity": r["severity"], "why": r["why"], "fix": r["fix"]}
            for r in load_rules(path, tool=tool, variant=variant)]


RULES = public_rules()
AGG = re.compile(r"\b(SUM|AVG|MIN|MAX|COUNT|COUNTD|ATTR|MEDIAN|PERCENTILE|STDEV|STDEVP|VAR|VARP|TOTAL|WINDOW_\w+|RUNNING_\w+|"
                 r"CORR|COVAR|COVARP|LOOKUP|PREVIOUS_VALUE|RANK\w*|INDEX|SIZE|FIRST|LAST)\s*\(", re.I)
LOD = re.compile(r"\{\s*(FIXED|INCLUDE|EXCLUDE)\b", re.I)
ZERO_FILL = re.compile(rule("L4", "tableau", "base")["pattern"], re.I)


def _base(tag):
    """Feature-flag variants (Desktop 2020.2+ writes '_.fcp.Flag.true...tag') count as the tag they stand for."""
    return tag.rsplit("...", 1)[-1] if tag.startswith("_.fcp.") else tag


def _iter(el, name):
    return (x for x in el.iter() if _base(x.tag) == name)


def _strip(formula):
    """A Tableau formula without comments and string literals, so a '/' or ZN inside text doesn't count."""
    f = re.sub(r"//[^\n]*|/\*.*?\*/", "", formula or "", flags=re.S)
    f = re.sub(r'"(?:[^"]|"")*"', '""', f)
    return re.sub(r"'(?:[^']|'')*'", "''", f)


def _strip_dax(expr):
    """A DAX expression without comments and double-quoted strings (single-quoted 'Table' names stay intact)."""
    f = re.sub(r"//[^\n]*|--[^\n]*|/\*.*?\*/", "", expr or "", flags=re.S)
    return re.sub(r'"(?:[^"]|"")*"', '""', f)


def dax_row_ratio(expr, path=RULES_PATH):
    """True when a Power BI DAX measure matches the shared L1 powerbi/dax rule row from rules.csv."""
    if not expr:
        return False
    pat = rule("L1", "powerbi", "dax", path=path)["pattern"]
    return bool(pat and re.search(pat, _strip_dax(expr), re.I))


# a divisor that converts each row rather than dividing two amounts: summing the converted rows is right
CONVERT = re.compile(r"(rate|fx|factor|conversion|multiplier|scale|per_|_per\b|units|days_in|hours_in|weight|"
                     r"exchange|currency|uom|divisor|denominator_const)", re.I)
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


def lint_sheet(root, ws, cs, dims=frozenset(), zero_fill=ZERO_FILL):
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
            if c and der not in ("None",) and zero_fill.search(_strip(ex)) and not TABLE_CALC.search(_strip(ex)):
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


def lint(path, rules_path=RULES_PATH):
    wb, root = load(path)
    cs = calcs(root)
    by_key = {(r["id"], r["variant"]): r for r in load_rules(rules_path, tool="tableau")}
    l4_pat = by_key[("L4", "base")]["pattern"]
    zero_fill = re.compile(l4_pat, re.I) if l4_pat else ZERO_FILL
    findings = []
    sheets = [ws for ws in _iter(root, "worksheet")]
    dims = dims_of(root)
    zero_seen = {}
    for ws in sheets:
        for rid, sheet, field, detail in lint_sheet(root, ws, cs, dims, zero_fill=zero_fill):
            r = by_key[("L1", "avg")] if rid == "L1a" else by_key[(rid, "base")]
            if rid == "L4" and field in zero_seen:       # once per field: the same calculation on ten sheets is one finding
                zero_seen[field]["also_on"].append(sheet)
                continue
            f = {"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb, "sheet": sheet,
                 "field": field, "detail": detail, "why": r["why"], "fix": r["fix"]}
            if rid == "L4":
                f["also_on"] = []
                zero_seen[field] = f
            findings.append(f)
    return {"workbook": wb, "sheets": len(sheets), "findings": findings}


def lint_md(results):
    out = ["# Workbook lint", "", "Read-only: nothing in these workbooks was changed. %s." % VERSION, ""]
    for res in results:
        out += ["## %s (%d sheets, %d findings)" % (res["workbook"], res["sheets"], len(res["findings"])), ""]
        if not res["findings"]:
            out += ["Nothing flagged.", ""]
        for f in res["findings"]:
            also = " (also on %d more sheet(s): %s)" % (len(f["also_on"]), ", ".join(f["also_on"])) if f.get("also_on") else ""
            out += ["- **%s %s** (%s) on sheet *%s*%s, field *%s*: %s. %s. Fix: %s." % (
                f["rule"], f["name"], f["severity"], f["sheet"], also, f["field"], f["detail"], f["why"][0].upper() + f["why"][1:], f["fix"])]
        out.append("")
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*")
    p.add_argument("--out", default=".")
    p.add_argument("--rules", default=RULES_PATH, help="path to shared rules.csv (default: modules/bi-lint/rules.csv)")
    p.add_argument("--check-rules", action="store_true", help="validate rules.csv and exit")
    a = p.parse_args(argv)
    if a.check_rules:
        try:
            rows = load_rules(a.rules)
        except (OSError, ValueError) as e:
            print("FAIL: %s" % e, file=sys.stderr)
            return 1
        tools = sorted({r["tool"] for r in rows})
        ids = sorted({r["id"] for r in rows})
        print("ok: %d rule rows (%s) across %s in %s" % (len(rows), ", ".join(ids), ", ".join(tools), a.rules))
        return 0
    if not a.files:
        p.error("the following arguments are required: files (or pass --check-rules)")
    results = [lint(f, rules_path=a.rules) for f in a.files]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "lint.json"), "w", encoding="utf-8") as f:
        json.dump({"by": VERSION, "rules": public_rules(a.rules), "results": results}, f, indent=1)
    with open(os.path.join(a.out, "lint.md"), "w", encoding="utf-8") as f:
        f.write(lint_md(results))
    n = sum(len(r["findings"]) for r in results)
    print("%d workbook(s), %d finding(s); lint.md and lint.json in %s" % (len(results), n, a.out))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
