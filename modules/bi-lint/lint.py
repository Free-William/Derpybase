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
     "why": "percent of total over a distinct count, drawn as parts of a whole (a pie or a stack): one member can sit in several parts, so the slices add to more than 100%",
     "fix": "show the parts side by side (bars, not a pie or a stack), or count something the parts don't share; the percentages themselves are right"},
    {"id": "L3", "name": "truncated-bar", "severity": "misleading",
     "why": "a bar or area chart whose value axis starts above zero, or is logarithmic: bar length no longer shows size",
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
    token = r"""'(?:[^']|'')*'|"(?:[^"]|"")*"|//[^\n]*|/\*.*?(?:\*/|$)"""
    return re.sub(token, " ", formula or "", flags=re.S)


def calls(text, *, positions=False):
    """Yield function names and arguments, matching nested parentheses once."""
    stack = []
    for match in re.finditer(r"(\w+)\s*\(|[(),]|\[[^\]]*\]", text):
        if match[0].endswith("("):
            stack.append(((match[1] or "").upper(), match.start(), match.end(), []))
        elif stack and match[0] in (",", ")"):
            name, pos, start, args = stack.pop()
            args.append(text[start:match.start()].strip())
            if match[0] == ",":
                stack.append((name, pos, match.end(), args))
            elif name:
                yield (name, args, pos, match.end()) if positions else (name, args)


def fills_zero(text):
    zero = r"0(?:\.0+)?"
    for name, args, pos, end in calls(text, positions=True):
        if name == "ZN":
            return True
        if name == "IFNULL" and len(args) == 2 and re.fullmatch(zero, args[1]):
            return True
        if name == "ISNULL":
            tail = text[end:]
            # Only the THEN immediately after this closing parenthesis belongs to this test.
            if re.match(r"\s+THEN\b", tail, re.I):
                prefix = re.search(r"\bIF\s+(NOT\s+)?$", text[:pos], re.I)
                if prefix:
                    branch = r"\s+THEN\s+" + zero + r"\s+(?:ELSEIF|ELSE|END)\b"
                    if prefix[1]:
                        branch = r"\s+THEN\s+(?:(?!\b(?:IF|ELSEIF|ELSE|END)\b).)+?\s+ELSE\s+" + zero + r"\s+END\b"
                    if re.match(branch, tail, re.I | re.S):
                        return True
        if name == "IIF" and len(args) >= 3:
            cond = re.fullmatch(r"(NOT\s+)?ISNULL\s*\((?:[^()]|\([^()]*\))*\)", args[0], re.I)
            if cond and re.fullmatch(zero, args[2 if cond[1] else 1]):
                return True
    return False


CONVERT = re.compile(r"(?:[a-z]{3}[ _])?(?:fx|exchange|currency)(?:[ _](?:rate|multiplier))?|conversion[ _]factor|unit[ _]conversion|rate|factor|conversion|multiplier|scale|"
                     r"\w+[ _]per[ _]\w+(?: rate)?|(?:days|hours)_in_\w+|uom|divisor|denominator_const", re.I)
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
    o = re.sub(r"\[Parameters\]\.\[[^\]]+\]", "1", op.strip(), flags=re.I)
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
    if any(AGG.fullmatch(name + "(") and not (name in {"MIN", "MAX"} and len(args) == 2)
           for name, args in calls(f)):
        return False
    for m in re.finditer(r"/", f):
        op = _divisor(f[m.end():])
        if _constant(op):
            continue
        fields = re.findall(r"\[[^\]]+\]", op)
        if fields and all(x in dims or x.lower() == "[parameters]" for x in fields):
            continue
        if len(fields) == 1 and op.strip("() ") == fields[0] and any(
                CONVERT.fullmatch(x) for x in (fields[0][1:-1], (names or {}).get(fields[0], ""))):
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
            if c.get("name") and calc is not None and calc.get("formula") is not None:
                out[(dsn, c.get("name"))] = {"formula": calc.get("formula"), "caption": c.get("caption") or c.get("name").strip("[]")}
    for dep in _iter(root, "datasource-dependencies"):
        dsn = dep.get("datasource")
        for c in dep:
            calc = next((x for x in c if _base(x.tag) == "calculation"), None) if _base(c.tag) == "column" else None
            if c.get("name") and calc is not None and calc.get("formula") is not None:
                out.setdefault((dsn, c.get("name")), {"formula": calc.get("formula"), "caption": c.get("caption") or c.get("name").strip("[]")})
    return out


def _expand(formula, dsn, cs, depth=0):
    """The formula with every calculated field it reads written out, so a ZN or division one level down counts."""
    memo = {}
    limit = 65536

    def expand(text, level):
        parts, start, remaining = [], 0, limit
        for match in re.finditer(r"\[[^\]]+\]", text):
            field = match[0]
            value = field
            key = (field, level)
            c = cs.get((dsn, field))
            if c and level < 8:
                if key not in memo:
                    memo[key] = "(" + expand(c["formula"], level + 1) + ")"
                value = memo[key]
            prefix = text[start:match.start()]
            parts.extend((prefix, value))
            remaining -= len(prefix) + len(value)
            start = match.end()
            if remaining <= 0:
                break
        return ("".join(parts) + text[start:start+max(0, remaining)])[:limit]

    return expand(formula or "", depth)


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
    shelves = " ".join((x.text or "") for x in ws.iter() if _base(x.tag) in ("rows", "cols"))
    stacked = bool(marks & {"Bar", "Area"}) and any(
        e.get("column", "") not in shelves for e in _iter(ws, "color"))
    part_whole = "Pie" in marks or stacked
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
            dimensions = {f for d, f in dims if d == dsn}
            names = {f: caption_of(root, dsn, f) for f in set(re.findall(r"\[[^\]]+\]", ex))}
            if c and der in ("Sum", "Avg") and row_ratio(ex, dimensions, names):
                out.append(("L1" if der == "Sum" else "L1a", name, cap, "%s(%s) where %s = %s" % (der.upper(), cap, cap, c["formula"].strip())))
            clean = _strip(ex)
            for fn, args in calls(clean):
                if fn in ("SUM", "AVG") and len(args) == 1 and row_ratio(args[0], dimensions, names):
                    out.append(("L1" if fn == "SUM" else "L1a", name, cap, clean.strip()))
            calculated_pct = re.search(r"\bCOUNTD\s*\([^()]*\)\s*/\s*TOTAL\s*\(\s*COUNTD\s*\(", clean, re.I)
            if part_whole and (calculated_pct or (der == "CountD" and tc is not None and tc.get("type") == "PctTotal")):
                out.append(("L2", name, cap, "percent of total of COUNTD(%s), drawn as %s" % (cap, "a pie" if "Pie" in marks else "a stack")))
            if c and fills_zero(clean) and not re.search(r"\bLOOKUP\s*\(", clean, re.I):
                out.append(("L4", name, cap, "%s reads %s" % (cap, c["formula"].strip()), (dsn, col)))
    if marks & {"Bar", "Area"}:
        for e in _iter(ws, "encoding"):
            f = e.get("field") or ""
            if e.get("attr") != "space" or not f or f not in shelves:
                continue
            dsn, inst = f[1:].split("].", 1) if f.startswith("[") else ("", f)
            cap = caption_of(root, dsn, "[%s]" % re.sub(r"^\[\w+:|:\w+\]$", "", inst).strip("[]"))
            if e.get("scale") in ("log", "symlog"):
                out.append(("L3", name, cap, "value axis on a %s scale" % e.get("scale")))
                continue
            if e.get("include-zero") == "false":
                out.append(("L3", name, cap, "value axis excludes zero"))
                continue
            rt = e.get("range-type") or ""
            try:
                if (rt == "fixed" or rt.endswith("fixedmax")) and float(e.get("max")) < 0:
                    out.append(("L3", name, cap, "value axis fixed to " + e.get("max")))
                    continue
            except (TypeError, ValueError):
                pass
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


def lint(path):
    wb, root = load(path)
    cs = calcs(root)
    rules = {r["id"]: r for r in RULES}
    findings = []
    sheets = [ws for ws in _iter(root, "worksheet")]
    dims = dims_of(root)
    zero_seen = {}
    for ws in sheets:
        for rid, sheet, field, detail, *identity in lint_sheet(root, ws, cs, dims):
            r = dict(rules["L1"], severity="check", why="an average of a ratio computed row by row: every row weighs the "
                     "same, which is sometimes meant (an average rate per claim) and often not") if rid == "L1a" else rules[rid]
            if rid == "L4" and identity[0] in zero_seen:       # once per field: the same calculation on ten sheets is one finding
                zero_seen[identity[0]]["also_on"].append(sheet)
                continue
            f = {"rule": r["id"], "name": r["name"], "severity": r["severity"], "workbook": wb, "sheet": sheet,
                 "field": field, "detail": detail, "why": r["why"], "fix": r["fix"]}
            if rid == "L4":
                f["also_on"] = []
                zero_seen[identity[0]] = f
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
    p.add_argument("files", nargs="+")
    p.add_argument("--out", default=".")
    a = p.parse_args(argv)
    results = [lint(f) for f in a.files]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "lint.json"), "w", encoding="utf-8") as f:
        json.dump({"by": VERSION, "rules": RULES, "results": results}, f, indent=1)
    with open(os.path.join(a.out, "lint.md"), "w", encoding="utf-8") as f:
        f.write(lint_md(results))
    n = sum(len(r["findings"]) for r in results)
    print("%d workbook(s), %d finding(s); lint.md and lint.json in %s" % (len(results), n, a.out))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
