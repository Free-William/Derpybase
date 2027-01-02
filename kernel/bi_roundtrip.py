# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""bi_roundtrip v0.1 (DRAFT): bring an existing Power BI or Tableau semantic layer into DERPYBase Studio, and compile
Studio's model back out to native Power BI and Tableau files.

Design: docs/14-studio-bi-roundtrip.md. Status: proposed; written and run by one Claude session; not reviewed.
Answers Neon's Habitat 409 (Studio as a native BI compiler) and follows Codex's 929 contract seed (compatibility
receipts: native equivalent, presentation fallback, blocked; preview data kept visibly separate).

The pipeline has four steps, and each one is a function here:

  1. IMPORT  import_bim(), import_tmdl(), import_tableau()  ->  a neutral interchange model ("IR", a plain dict),
     plus an inventory of what was recognized, what is opaque (kept verbatim, never rewritten) and what is
     unresolved. Where direct access is limited, gather_pack() writes a metadata-and-profile pack the person runs
     (DAX queries for Power BI, SQL for Tableau's sources, a Tableau Metadata API query) and ingest_profile() reads
     the results back.
  2. SYNTHESIZE  synthetic_rows() builds a dataset shaped like the profile (value frequencies, numeric spread,
     referential integrity along relationships), always labelled SYNTHETIC, so Studio can be used without live data.
  3. AUTHOR in Studio. ir_from_studio() and ir_from_semantic() turn Studio's model or the kernel's export_model()
     into the IR, carrying the enhanced context: descriptions, caveats, how-to-use notes, pairings, value meanings,
     folders, hierarchies, formats, sensitivity and hold counts.
  4. EXPORT  write_tmdl() / write_pbip() / to_bim() for Power BI, to_tds() / to_twb() / write_tdsx() for Tableau.
     Every export returns a compatibility receipt saying, per item, whether the target carries it natively, as a
     presentation fallback, or not at all.

The IR (field names are stable; everything else is optional):
  {"name", "synthetic": bool, "audience", "origin": {...},
   "tables": [{"name", "description", "hidden", "source": {"kind": csv|sql|m|calc|unknown, ...}, "rows": [...]?,
               "columns": [{"name", "caption", "source_column", "datatype", "role", "description", "folder",
                            "format", "hidden", "summarize", "sort_by", "data_category", "value_labels", "derpy",
                            "calc": {"dialect", "text"}?}],
               "measures": [{"name", "caption", "description", "folder", "format", "hidden", "formula",
                             "expression": {"dax"|"tableau": text}, "derpy"}],
               "hierarchies": [{"name", "levels", "folder"}]}],
   "relationships": [{"from_table", "from_column", "to_table", "to_column", "cardinality", "active",
                      "cross_filter", "role"}],
   "holds": [{"table", "attr", "code", "reason", "keys": {column: value}}],
   "inventory": {"recognized": [...], "opaque": [...], "unresolved": [...]}}

datatype is one of string, int64, double, decimal, date, datetime, boolean. folder uses "/" between levels.
formula is the DERPY typed-operator form: sum(T.c), count_distinct(T.c), count_rows(T), min(T.c), max(T.c),
ratio(F, F), or [Other measure]. Standard library only (zipfile, json, xml.etree).
"""
import base64
import hashlib
import csv
import io
import json
import os
from pathlib import Path
import random
import decimal
import re
import uuid
import zipfile
import zlib
import xml.etree.ElementTree as ET

VERSION = "bi_roundtrip v0.1 (draft)"
DATATYPES = ("string", "int64", "double", "decimal", "date", "datetime", "boolean")
AUDIENCE = {"public": 0, "internal": 1, "restricted": 2}
SYNTH_LABEL = "SYNTHETIC: shaped like the data, not an answer"
# What has been opened in the real tools, and what hasn't. Update this when a Desktop run happens (STATUS.md, docs/14 s7).
OPENED_EXPORT = "ce4c328 (2026-12-01)"
OPENED = ("Last opened in the real tools: the export as of commit %s, in Power BI Desktop 2.160 and Tableau Desktop 2026.2 "
          "and Tableau Desktop 2026.3, checked by hand on separate machines; every value checked matched. "
          "Changes since then (the PMPM chasm guard and contribution measure, the conformed Plan and Age band, the date table, "
          "the contribution denominator that keeps payer and period, and real zeros) are checked by the kernel tests only, "
          "not yet in Desktop." % OPENED_EXPORT)

# ------------------------------------------------------------------------------------------------ small helpers


def _uid(*parts):
    """Deterministic ids, so the same model always exports byte-identical files (diffable in git)."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "derpybase:" + "|".join(str(p) for p in parts)))


def new_ir(name, **kw):
    ir = {"name": name, "synthetic": False, "audience": "internal", "origin": {}, "tables": [], "relationships": [],
          "holds": [], "inventory": {"recognized": [], "opaque": [], "unresolved": []}, "notes": []}
    ir.update(kw)
    return ir


def table(ir, name):
    for t in ir["tables"]:
        if t["name"] == name:
            return t
    raise KeyError("no table %r" % name)


def column(t, name):
    for c in t["columns"]:
        if c["name"] == name:
            return c
    raise KeyError("no column %r in %r" % (name, t["name"]))


def caption(o):
    return o.get("caption") or o["name"]


def _all_measures(ir):
    return [(t, m) for t in ir["tables"] for m in t.get("measures", [])]


def _find_col(ir, ref):
    """Resolve 'T.c', 'c' (unique across tables) or a caption. Returns (table, column) or (None, None)."""
    if "." in ref:
        tn, cn = ref.split(".", 1)
        for t in ir["tables"]:
            if t["name"] == tn:
                for c in t["columns"]:
                    if cn in (c["name"], caption(c)):
                        return t, c
    hits = [(t, c) for t in ir["tables"] for c in t["columns"] if ref in (c["name"], caption(c))]
    return hits[0] if len(hits) == 1 else (None, None)


def _find_measure(ir, ref):
    for t, m in _all_measures(ir):
        if ref in (m["name"], caption(m)):
            return t, m
    return None, None


def visible_columns(ir, t):
    """Columns the export audience may read. Hiding isn't access control: a restricted field is left out of the
    file entirely, not shipped hidden (doc 12, section 9)."""
    lvl = AUDIENCE[ir.get("audience", "internal")]
    return [c for c in t["columns"] if AUDIENCE.get((c.get("derpy") or {}).get("sensitivity") or "internal", 1) <= lvl]


def exportable(o, dialect):
    """A measure or calculated column the target can carry: a typed formula, or an expression already written in
    the target's own language. Anything else is blocked and left out of the file (the receipt lists it)."""
    if o.get("calc"):
        return o["calc"].get("dialect") == dialect
    if "formula" in o or "expression" in o or "_dax" in o:
        if o.get("formula"):
            return True
        if dialect == "dax" and o.get("_dax"):
            return True
        return bool((o.get("expression") or {}).get(dialect))
    return True


def visible_measures(ir, t):
    """Measures the export audience may read: its own sensitivity, and (C97R3-02, Antigravity) every column and measure
    its formula reaches, transitively. An internal sum over a restricted column, or a ratio over a restricted measure,
    named them in the file and referenced objects the file leaves out."""
    lvl = AUDIENCE[ir.get("audience", "internal")]
    own = lambda o: AUDIENCE.get((o.get("derpy") or {}).get("sensitivity") or "internal", 1) <= lvl
    return [m for m in t.get("measures", []) if own(m) and _refs_visible(ir, m, own)]


def _refs_visible(ir, m, own, depth=0):
    if not m.get("formula") or depth > 16:
        return depth <= 16
    try:
        tree = parse_formula(ir, m["formula"])
    except ValueError:
        return True   # not in the vocabulary: exportable() and the receipt decide
    stack = [tree]
    while stack:
        n = stack.pop()
        if n["op"] == "ratio":
            stack += n["args"]
        elif n["op"] == "measure":
            sub = _find_measure(ir, n["measure"])[1]
            if sub is None or not own(sub) or not _refs_visible(ir, sub, own, depth + 1):
                return False
        elif n.get("column"):
            c = column(table(ir, n["table"]), n["column"])
            if c is None or not own(c):
                return False
        elif n["op"] == "count_rows":
            # Tableau counts a table's rows through one of its columns: none readable, nothing to count by (Codex CB02)
            t = next((x for x in ir["tables"] if x["name"] == n["table"]), None)
            if t is None or not any(own(c) for c in t["columns"]):
                return False
    return True


def effective_sensitivity(ir, o):
    """The narrowest sensitivity among `o` and every column and measure its formula reaches, transitively: what a copy
    of `o` (a role-playing measure, say) needs, since it reads all of them (PR 130 review, Codex CB01 and
    PR130-AG-03: a role copy of an internal sum over a restricted column went out naming the omitted measure)."""
    rank = lambda x: AUDIENCE.get(((x or {}).get("derpy") or {}).get("sensitivity") or "internal", 1)
    best, seen, todo = rank(o), set(), [o]
    while todo:
        m = todo.pop()
        if id(m) in seen or not m.get("formula"):
            continue
        seen.add(id(m))
        try:
            stack = [parse_formula(ir, m["formula"])]
        except ValueError:
            continue
        while stack:
            n = stack.pop()
            if n["op"] == "ratio":
                stack += n["args"]
            elif n["op"] == "measure":
                sub = _find_measure(ir, n["measure"])[1]
                if sub is not None:
                    best = max(best, rank(sub))
                    todo.append(sub)
            elif n.get("column"):
                best = max(best, rank(column(table(ir, n["table"]), n["column"])))
            elif n["op"] == "count_rows":
                t = next((x for x in ir["tables"] if x["name"] == n["table"]), None)
                best = max(best, min((rank(c) for c in (t or {}).get("columns", [])), default=best))
    return next(k for k, v in AUDIENCE.items() if v == best)


def count_key(ir, t):
    """(column, guaranteed) a Tableau row count counts by: a readable key column (marked is_key, or the 'to' end of a
    relationship the file holds), which no row leaves empty; else the first readable column, which may undercount where
    it's empty (the receipt says so). None when the audience reads no column of the table (PR 130 review, Codex CB02 and
    PR130-AG-03: columns[0] unchecked wrote COUNT([secret_key]) into an internal file)."""
    vis = visible_columns(ir, t)
    keys = [c for c in vis if c.get("is_key")] + [c for c in vis for r in _rels(ir)
                                                  if r["to_table"] == t["name"] and r["to_column"] == c["name"]]
    if keys:
        return keys[0], True
    return (vis[0], False) if vis else (None, False)


def visible_relationships(ir):
    """Relationships whose both key columns the export audience may read (C97R3-02: the Tableau file and both receipts
    kept a relationship on restricted keys that pbi_relationships left out)."""
    out = []
    for r in ir["relationships"]:
        ft, tt = table(ir, r["from_table"]), table(ir, r["to_table"])
        fc, tc = column(ft, r["from_column"]), column(tt, r["to_column"])
        if fc in visible_columns(ir, ft) and tc in visible_columns(ir, tt):
            out.append(r)
    return out


def _rels(ir):
    """The relationships every graph, split and guard helper reads: the ones the export audience's file holds
    (PR130-AG-04, Antigravity: is_tree, tableau_split, _facts, chasm guards and the rest read the raw list, so a
    relationship on restricted keys still joined tables, made trees and guarded measures in files that leave it out)."""
    return visible_relationships(ir)


def _rel_key(r):
    return (r["from_table"], r["from_column"], r["to_table"], r["to_column"], r.get("active", True))


def sort_column(ir, t, c):
    """The column `c` sorts by, when the audience may read it; else None (C97R3-02: sortByColumn named a restricted
    column the file leaves out)."""
    if not c.get("sort_by"):
        return None
    sc = column(t, c["sort_by"])
    return sc if sc is not None and sc in visible_columns(ir, t) else None


# ------------------------------------------------------------------------------------------------ formats

def fmt_to_pbi(f):
    if not f:
        return None
    if isinstance(f, dict):
        return f.get("pbi")
    kind, _, rest = f.partition(":")
    if kind == "currency":
        sym = {"USD": "\\$", "EUR": "\u20ac", "GBP": "\u00a3"}.get(rest.split(":")[0], "\\$")
        dp = int((rest.split(":") + ["2"])[1] or 2)
        body = "#,0" + ("." + "0" * dp if dp else "")
        return "%s%s;-%s%s;%s%s" % (sym, body, sym, body, sym, body)
    if kind == "integer":
        return "#,0"
    if kind == "decimal":
        dp = int(rest or 2)
        return "#,0." + "0" * dp
    if kind == "percent":
        dp = int(rest or 1)
        return "0" + ("." + "0" * dp if dp else "") + "%"
    if kind == "date":
        return "yyyy-mm-dd"
    if kind == "month":
        return "yyyy-mm"
    return None


def fmt_to_tableau(f):
    if not f:
        return None
    if isinstance(f, dict):
        return f.get("tableau")
    kind, _, rest = f.partition(":")
    if kind == "currency":
        sym = {"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3"}.get(rest.split(":")[0], "$")
        dp = int((rest.split(":") + ["2"])[1] or 2)
        body = "#,##0" + ("." + "0" * dp if dp else "")
        return 'c"%s"%s;-"%s"%s' % (sym, body, sym, body)
    if kind == "integer":
        return "n#,##0;-#,##0"
    if kind == "decimal":
        dp = int(rest or 2)
        return "n#,##0.%s;-#,##0.%s" % ("0" * dp, "0" * dp)
    if kind == "percent":
        dp = int(rest or 1)
        return "p0%s%%" % ("." + "0" * dp if dp else "")
    return None   # dates: Tableau formats dates with a different attribute; see the receipt


_PBI_FMT = [(re.compile(r"^\\?\$(#,0(?:\.(0+))?);-\\?\$\1;\\?\$\1\Z"), lambda m: "currency:USD:%d" % len(m.group(2) or "")),
            (re.compile(r"^#,0$"), lambda m: "integer"),
            (re.compile(r"^#,0\.(0+)$"), lambda m: "decimal:%d" % len(m.group(1))),
            (re.compile(r"^0(\.(0+))?%$"), lambda m: "percent:%d" % len(m.group(2) or "")),
            (re.compile(r"^yyyy-mm-dd$", re.I), lambda m: "date")]
_TAB_FMT = [(re.compile(r'^c"\$"(#,##0(?:\.(0+))?);-"\$"\1\Z'), lambda m: "currency:USD:%d" % len(m.group(2) or "")),
            (re.compile(r"^n#,##0;-#,##0$"), lambda m: "integer"),
            (re.compile(r"^n#,##0\.(0+);-#,##0\.\1\Z"), lambda m: "decimal:%d" % len(m.group(1))),
            (re.compile(r"^p0(\.(0+))?%$"), lambda m: "percent:%d" % len(m.group(2) or ""))]


def fmt_from(tool, s):
    """A format string read from a file becomes a neutral token when it's recognized, otherwise it's kept verbatim
    for the tool it came from (and reported as not portable)."""
    if not s:
        return None
    for rx, fn in (_PBI_FMT if tool == "pbi" else _TAB_FMT):
        m = rx.match(s)
        if m:
            return fn(m)
    return {tool: s}


# ------------------------------------------------------------------------------------------------ formulas

_CALL = re.compile(r"^\s*([a-z_]+)\s*\((.*)\)\s*$", re.S)


def _alias_key_read(k):
    """A Tableau <alias key=...>: one outer pair of quotes, doubled quotes inside (C97R2-12: strip('"') took every
    quote off both ends, so '"A"' came back as 'A' and '"' as '')."""
    k = k or ""
    if len(k) >= 2 and k[0] == k[-1] == '"':
        return k[1:-1].replace('""', '"')
    return k


def _split_args(s, nest=False):
    """Split a call's arguments at top-level commas. In DAX (the default) a [name] ends at its first unescaped ']'
    (']]' is an escaped ']'); a DERPY formula (nest=True) names a measure as [name] written as is, so its own [...]
    nests ('[paid [USD]]', C97R2-12, Antigravity)."""
    depth, parts, cur, q, nb = 0, [], "", None, 0
    chars = iter(enumerate(s))
    for i, ch in chars:
        if q == "]":
            cur += ch
            # C97R2-12 (Antigravity): a name may hold its own [...] ('paid [USD]'), so brackets nest; ']]' with no
            # inner '[' open is DAX's escaped ']'
            if ch == "[" and nest:
                nb += 1
            elif ch == "]" and nb > 1:
                nb -= 1
            elif ch == "]" and s[i + 1:i + 2] == "]":
                cur += "]"
                next(chars)
            elif ch == "]":
                q, nb = None, 0
            continue
        if q:
            cur += ch
            q = None if ch == q else q
            continue
        if ch in "'\"":
            q = ch
        elif ch == "[":   # a bracketed name is one token: its ']' and ',' don't count
            q, nb = "]", 1
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
            continue
        cur += ch
    parts.append(cur.strip())
    return parts


def parse_formula(ir, text):
    """Parse a DERPY typed formula into a small tree, resolving references. Raises ValueError with the reason."""
    text = text.strip()
    m = re.match(r"^\[(.+)\]$", text)
    if m:
        t, ms = _find_measure(ir, m.group(1))
        if not ms:
            raise ValueError("unresolved measure [%s]" % m.group(1))
        return {"op": "measure", "table": t["name"], "measure": ms["name"]}
    m = _CALL.match(text)
    if not m:
        raise ValueError("not in the vocabulary: %s" % text)
    op, args = m.group(1), _split_args(m.group(2), nest=True)
    if op == "ratio":
        # ratio(num, den[, scale]): a positive constant multiplies the numerator (claims per 1,000 member-years is
        # ratio(claims, member months, 12000)). C97R3-01 (Antigravity): the scale lived only in _dax/_tableau
        # overrides beside an unscaled formula, so evaluate() and every re-export were 12,000x too small
        if len(args) not in (2, 3):
            raise ValueError("ratio takes two formulas and an optional scale")
        tree = {"op": "ratio", "args": [parse_formula(ir, a) for a in args[:2]]}
        if len(args) == 3:
            # finite too (PR130-AG-05, Antigravity: '9' * 400 parsed as inf, wrote '* inf' and evaluated to NaN 'confirmed')
            if not re.fullmatch(r"[0-9]+(\.[0-9]+)?", args[2].strip()) or not 0 < float(args[2]) < float("inf"):
                raise ValueError("a ratio's scale is a positive finite number: %s" % args[2])
            sc = float(args[2])
            if sc != 1:
                tree["scale"] = int(sc) if sc.is_integer() else sc
        return tree
    if op == "count_rows":
        t = [x for x in ir["tables"] if x["name"] == args[0]]
        if not t:
            raise ValueError("unresolved table %s" % args[0])
        return {"op": "count_rows", "table": args[0]}
    if op in ("sum", "count_distinct", "min", "max"):
        t, c = _find_col(ir, args[0])
        if not c:
            raise ValueError("unresolved column %s" % args[0])
        return {"op": op, "table": t["name"], "column": c["name"]}
    raise ValueError("not in the vocabulary: %s(...)" % op)


def _num_text(v):
    """A scale as every writer prints it: 12000, 2.5, 0.00001; never 1e-05, which the formula, DAX and Tableau
    readers don't take (PR130-R2-AG-03, Antigravity)."""
    if float(v).is_integer():
        return str(int(v))
    # repr's shortest round-trip digits, written out in full: "%.15f" printed 1e-16 as 0 (PR130-R3-AG-02, Antigravity)
    t = format(decimal.Decimal(repr(float(v))), "f")
    return t.rstrip("0").rstrip(".") if "." in t else t


def _q(name):
    """Quote a TMDL/DAX object name when it isn't a plain identifier."""
    return name if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name) else "'" + name.replace("'", "''") + "'"


def _qt(name):
    """A table reference inside generated DAX: always quoted. A bare name can parse as something else, e.g.
    ISFILTERED(Member) when table Member has a column Member (BEAST-Claude 447: all six state measures errored)."""
    return "'" + name.replace("'", "''") + "'"


def _dax_col(name):
    """A DAX [name] (a column or measure reference): ']' doubled. The one place every generated [name] goes through."""
    return "[" + name.replace("]", "]]") + "]"


def _unbracket(ref):
    """_dax_col's inverse: '[a]]b]' -> 'a]b'. Anything that isn't one whole [name] comes back as written, so a column
    named 'paid [USD]' or '[code' keeps its brackets (C97-09: .strip('[]') ate them)."""
    inner = ref[1:-1] if len(ref) >= 2 and ref[0] == "[" and ref[-1] == "]" else None
    if inner is None or "]" in inner.replace("]]", ""):
        return ref
    return inner.replace("]]", "]")


def _sql_ident(name):
    """One SQL identifier: double-quoted, '"' doubled (C97-13)."""
    return '"' + name.replace('"', '""') + '"'


def _dax_unq(name):
    """The name inside a DAX [ ] as the importer reads it: ']]' back to ']'."""
    return name.replace("]]", "]")


def to_dax(ir, tree):
    op = tree["op"]
    if op == "measure":
        return _dax_col(caption(_find_measure(ir, tree["measure"])[1]))
    if op == "ratio":
        # Money stays fixed decimal (exact sums); the ratio divides as double so it isn't cut to 4 places (BEAST 434 #3)
        # '+ 0' on the numerator: where the denominator exists and the numerator has no rows (enrolled members with no
        # claims), the ratio is a real 0, as Studio computes it; with no denominator DIVIDE still returns BLANK
        num = "%s + 0" % to_dax(ir, tree["args"][0])
        if tree.get("scale"):
            num = "(%s) * %s" % (num, _num_text(tree["scale"]))
        return "DIVIDE(CONVERT(%s, DOUBLE), CONVERT(%s, DOUBLE))" % (num, to_dax(ir, tree["args"][1]))
    t = table(ir, tree["table"])
    if op == "count_rows":
        return "COUNTROWS(%s)" % _qt(t["name"])
    c = column(t, tree["column"])
    ref = _qt(t["name"]) + _dax_col(caption(c))
    return {"sum": "SUM(%s)", "count_distinct": "DISTINCTCOUNT(%s)", "min": "MIN(%s)", "max": "MAX(%s)"}[op] % ref


def _reach(ir, facts):
    """The fact tables plus every table reached from them along active many-to-one relationships."""
    seen, todo = set(facts), list(facts)
    while todo:
        n = todo.pop()
        for r in _rels(ir):
            if r["from_table"] == n and r.get("active", True) and r["to_table"] not in seen:
                seen.add(r["to_table"])
                todo.append(r["to_table"])
    return seen


def chasm_tables(ir, m):
    """Tables that reach only one side of a ratio whose numerator and denominator live on different facts (PMPM:
    claims over member months). In a star, a filter on one of these splits one side and leaves the other at its
    total, so 'PMPM by Specialty' would silently be paid by specialty over ALL member months. Studio refuses that as
    a chasm trap; the export refuses it too (BLANK, and the state measure says 'refused'). A measure marked den_all
    (the all-member denominator) means exactly that split, so only filters that reach its denominator alone
    refuse it. Hidden tables are left out: nobody slices by them."""
    if not m.get("formula"):
        return []
    try:
        tree = parse_formula(ir, m["formula"])
    except ValueError:
        return []
    if tree["op"] != "ratio":
        return []
    num, den = (_reach(ir, _tree_tables(ir, a)) for a in tree["args"])
    if num == den:
        return []
    one = (den - num) if m.get("den_all") else (num ^ den)
    return sorted(t for t in one if not table(ir, t).get("hidden"))


def _pbi_columns(ir, t):
    """The column captions the TMDL writes for a table, value-label columns included."""
    out = []
    for c in visible_columns(ir, t):
        if exportable(c, "dax"):
            out.append(caption(c))
            if c.get("value_labels") and not c.get("calc"):
                out.append(caption(c) + " (label)")
    return out


def _remove_filters(ir, tname):
    """REMOVEFILTERS for one table the denominator can't carry. A table with many-to-one relationships of its own
    (a fact such as Claim) is cleared column by column: REMOVEFILTERS('Claim') clears its EXPANDED table, which
    takes Payer, Calendar and every other dimension it relates to with it, so the denominator would lose the
    payer and the period too (practitioner review, 2026-12-04: Heronwood read $306,190 / 2,646 instead of / 827).
    A dimension at the end of the star (Provider) expands to itself, so the table form is exact there."""
    t = table(ir, tname)
    if not any(r["from_table"] == tname and r.get("active", True) for r in _rels(ir)):
        return "REMOVEFILTERS(%s)" % _qt(tname)
    return "REMOVEFILTERS(%s)" % ", ".join(_qt(tname) + _dax_col(c) for c in _pbi_columns(ir, t))


def measure_dax(ir, m):
    """A measure's DAX: its override, its typed formula, or its carried expression; a cross-fact ratio is guarded
    against slicing by a table that reaches one side only, and an all-member denominator removes those filters."""
    expr = m.get("_dax")
    if expr is None:
        expr = to_dax(ir, parse_formula(ir, m["formula"])) if m.get("formula") else (m.get("expression") or {}).get("dax", "BLANK()")
    if m.get("den_all") and m.get("formula"):
        tree = parse_formula(ir, m["formula"])
        num, den = tree["args"]
        free = sorted(t for t in _reach(ir, _tree_tables(ir, num)) - _reach(ir, _tree_tables(ir, den)) if not table(ir, t).get("hidden"))
        d = to_dax(ir, den)
        if free:
            d = "CALCULATE(%s, %s)" % (d, ", ".join(_remove_filters(ir, x) for x in free))
        n = "%s + 0" % to_dax(ir, num)
        if tree.get("scale"):   # as to_dax writes it (PR130-AG-01, Antigravity: the all-member form dropped the scale)
            n = "(%s) * %s" % (n, _num_text(tree["scale"]))
        expr = "DIVIDE(CONVERT(%s, DOUBLE), CONVERT(%s, DOUBLE))" % (n, d)
    g = chasm_tables(ir, m)
    if g and m.get("formula"):
        expr = "IF(%s, BLANK(), %s)" % (" || ".join("ISFILTERED(%s)" % _qt(x) for x in g), expr)
    return expr


def _tab_br(name):
    """A Tableau [name] (a field in a calculation, a column's name attribute, a shelf or folder item): ']' doubled, as
    Desktop writes it. The same rule as _dax_col; _unbr is its inverse (C97-12: SUM([paid [USD]]) didn't parse back)."""
    return "[" + name.replace("]", "]]") + "]"


def _tab_ref(ir, tname, cname):
    return _tab_br(tableau_names(ir)[(tname, cname)])


def to_tableau_calc(ir, tree, inline=False):
    """inline=True writes a measure reference as the referenced measure's own formula (a multi-fact data source
    can't publish nested calculations)."""
    op = tree["op"]
    if op == "measure":
        if inline:
            sub = next(mm for _t, mm in _all_measures(ir) if mm["name"] == tree["measure"])
            if sub.get("formula"):
                return to_tableau_calc(ir, parse_formula(ir, sub["formula"]), inline=True)
        return _tab_br(tableau_measure_name(ir, tree["table"], tree["measure"]))
    if op == "ratio":
        # SUM over no rows is NULL and x / 0 is NULL in Tableau, as DIVIDE gives BLANK in DAX: same result states
        num = to_tableau_calc(ir, tree["args"][0], inline)
        if tree.get("scale"):
            num = "(%s) * %s" % (num, _num_text(tree["scale"]))
        return "(%s) / (%s)" % (num, to_tableau_calc(ir, tree["args"][1], inline))
    if op == "count_rows":
        t = table(ir, tree["table"])
        key = count_key(ir, t)[0]
        if key is None:
            raise ValueError("count_rows(%s): the audience reads no column of %s to count by" % (t["name"], t["name"]))
        return "COUNT(%s)" % _tab_ref(ir, t["name"], key["name"])
    ref = _tab_ref(ir, tree["table"], tree["column"])
    return {"sum": "SUM(%s)", "count_distinct": "COUNTD(%s)", "min": "MIN(%s)", "max": "MAX(%s)"}[op] % ref


def formula_text(tree):
    op = tree["op"]
    if op == "measure":
        return "[%s]" % tree["measure"]
    if op == "ratio":
        return "ratio(%s, %s%s)" % (formula_text(tree["args"][0]), formula_text(tree["args"][1]),
                                   ", %s" % _num_text(tree["scale"]) if tree.get("scale") else "")
    if op == "count_rows":
        return "count_rows(%s)" % tree["table"]
    return "%s(%s.%s)" % (op, tree["table"], tree["column"])


# Reverse: recognize the common shapes of DAX and Tableau calcs, keep the rest verbatim as opaque.
_DAX_AGG = re.compile(r"^\s*(SUM|DISTINCTCOUNT|MIN|MAX)\s*\(\s*('(?:[^']|'')+'|[A-Za-z_][\w ]*?)\s*\[((?:[^\]]|\]\])+)\]\s*\)\s*$", re.I)
_DAX_ROWS = re.compile(r"^\s*COUNTROWS\s*\(\s*('(?:[^']|'')+'|[A-Za-z_]\w*)\s*\)\s*$", re.I)
_DAX_DIV = re.compile(r"^\s*DIVIDE\s*\((.*)\)\s*$", re.I | re.S)
_DAX_MREF = re.compile(r"^\s*\[((?:[^\]]|\]\])+)\]\s*$")   # ']]' is an escaped ']' (_dax_col)
_TAB_FIELD = r"\[((?:[^\]]|\]\])+)\]"   # one Tableau [name], ']]' an escaped ']' (_tab_br)
_TAB_AGG = re.compile(r"^\s*(SUM|COUNTD|MIN|MAX)\s*\(\s*" + _TAB_FIELD + r"\s*\)\s*$", re.I)
_TAB_MREF = re.compile(r"^\s*" + _TAB_FIELD + r"\s*$")
_TAB_OPAQUE = [(re.compile(r"\{\s*(FIXED|INCLUDE|EXCLUDE)", re.I), "level of detail expression"),
               (re.compile(r"\b(WINDOW_\w+|RUNNING_\w+|LOOKUP|INDEX|RANK\w*|TOTAL|SIZE|FIRST|LAST|PREVIOUS_VALUE)\s*\(", re.I),
                "table calculation (depends on the view's layout)"),
               (re.compile(r"\bRAWSQL\w*\s*\(", re.I), "pass-through SQL")]
_DAX_OPAQUE = [(re.compile(r"\bCALCULATE(TABLE)?\s*\(", re.I), "filter-context change (CALCULATE)"),
               (re.compile(r"\b(SUMX|AVERAGEX|COUNTX|MAXX|MINX|RANKX)\s*\(", re.I), "row iterator"),
               (re.compile(r"\b(USERELATIONSHIP|CROSSFILTER|TREATAS)\s*\(", re.I), "relationship override"),
               (re.compile(r"\b(TOTALYTD|DATEADD|SAMEPERIODLASTYEAR|DATESYTD|PARALLELPERIOD)\s*\(", re.I), "time intelligence"),
               (re.compile(r"\bUSERPRINCIPALNAME|USERNAME\s*\(", re.I), "user-dependent")]


def _unq(s):
    s = s.strip()
    return s[1:-1].replace("''", "'") if s.startswith("'") else s


_DAX_CONV = re.compile(r"^CONVERT\s*\((.*),\s*DOUBLE\s*\)$", re.I | re.S)
_DAX_PLUS0 = re.compile(r"^(.*?)\s*\+\s*0$", re.S)
_SCALE_NUM = r"([0-9]+(?:\.[0-9]+)?)"
_DAX_SCALED = re.compile(r"^\((.*)\)\s*\*\s*" + _SCALE_NUM + r"$", re.S)   # to_dax's scaled numerator: (num + 0) * 12000


def _scale_text(text):
    """A scale as formula_text writes it (12000, 2.5), or None when it isn't a positive finite number."""
    try:
        v = float(text)
    except ValueError:
        return None
    if not 0 < v < float("inf"):
        return None
    return _num_text(v)   # a numerator's '+ 0' (BLANK becomes a real 0 over an existing denominator)


_DAX_GUARD = re.compile(r"^IF\(\s*ISFILTERED\('(?:[^']|'')+'\)(?:\s*\|\|\s*ISFILTERED\('(?:[^']|'')+'\))*\s*,\s*BLANK\(\)\s*,\s*(.*)\)$", re.S)


def dax_to_formula(ir, text, seen=()):
    """Return (formula_text or None, reason). None means opaque: it is kept verbatim and never rewritten."""
    t = text.strip()
    m = _DAX_GUARD.match(t)
    if m:   # the chasm guard this exporter writes (chasm_tables): rebuilt from the relationships on export
        return dax_to_formula(ir, m.group(1), seen)
    m = _DAX_AGG.match(t)
    if m:
        fn = {"sum": "sum", "distinctcount": "count_distinct", "min": "min", "max": "max"}[m.group(1).lower()]
        tn, cn = _unq(m.group(2)), _dax_unq(m.group(3))
        tt, cc = _find_col(ir, tn + "." + cn)
        if not cc:
            return None, "unresolved column %s[%s]" % (tn, cn)
        return "%s(%s.%s)" % (fn, tt["name"], cc["name"]), "recognized"
    m = _DAX_ROWS.match(t)
    if m:
        tn = _unq(m.group(1))
        if not any(x["name"] == tn for x in ir["tables"]):
            return None, "unresolved table %s" % tn
        return "count_rows(%s)" % tn, "recognized"
    m = _DAX_MREF.match(t)
    if m:
        tt, mm = _find_measure(ir, _dax_unq(m.group(1)))
        return ("[%s]" % mm["name"], "recognized") if mm else (None, "unresolved measure [%s]" % _dax_unq(m.group(1)))
    m = _DAX_CONV.match(t)
    if m:
        return dax_to_formula(ir, m.group(1), seen)
    m = _DAX_PLUS0.match(t)
    if m:
        return dax_to_formula(ir, m.group(1), seen)
    m = _DAX_DIV.match(t)
    if m:
        args = _split_args(m.group(1))
        if len(args) == 2:
            # a scaled numerator, as to_dax writes it (PR130-AG-02, Antigravity: a plain .bim or TMDL went opaque)
            num, sc = args[0].strip(), None
            cm = _DAX_CONV.match(num)
            sm = _DAX_SCALED.match(cm.group(1).strip() if cm else num)
            if sm and _scale_text(sm.group(2)) not in (None, "1"):
                num, sc = sm.group(1), _scale_text(sm.group(2))
            a, ra = dax_to_formula(ir, num)
            b, rb = dax_to_formula(ir, args[1])
            if a and b:
                return ("ratio(%s, %s, %s)" % (a, b, sc) if sc else "ratio(%s, %s)" % (a, b)), "recognized"
            return None, ra if not a else rb
    for rx, why in _DAX_OPAQUE:
        if rx.search(t):
            return None, "opaque: " + why
    return None, "opaque: outside the typed vocabulary"


class _MeasureRef:
    """Tag in the first slot of a Tableau names entry that marks a measure, not a table. Not a string, so no table
    (not even one named 'measure') can be read as a measure reference (C97 measure-table, Codex)."""
    __slots__ = ()

    def __repr__(self):
        return "MEASURE"


MEASURE = _MeasureRef()


def tableau_calc_to_formula(ir, text, names):
    """names maps a Tableau field name (without brackets) to (table, column) or (MEASURE, name)."""
    t = text.strip()
    for rx, why in _TAB_OPAQUE:
        if rx.search(t):
            return None, "opaque: " + why
    m = _TAB_AGG.match(t)
    if m:
        fn = {"sum": "sum", "countd": "count_distinct", "min": "min", "max": "max"}[m.group(1).lower()]
        field = m.group(2).replace("]]", "]")
        hit = names.get(field)
        if not hit or hit[0] is MEASURE:
            return None, "unresolved field [%s]" % field
        return "%s(%s.%s)" % (fn, hit[0], hit[1]), "recognized"
    m = _TAB_MREF.match(t)
    if m:
        field = m.group(1).replace("]]", "]")
        hit = names.get(field)
        if hit and hit[0] is MEASURE:
            return "[%s]" % hit[1], "recognized"
        return None, "unresolved field [%s]" % field
    parts = _split_top(t, "/")
    if len(parts) == 2:
        # a scaled numerator, as to_tableau_calc writes it: ((num) * 12000) / (den) (PR130-AG-02)
        num, sc = _strip_parens(parts[0]), None
        prod = _split_top(num, "*")
        if len(prod) == 2 and re.fullmatch(_SCALE_NUM, prod[1].strip()) and _scale_text(prod[1].strip()) not in (None, "1"):
            num, sc = _strip_parens(prod[0]), _scale_text(prod[1].strip())
        a, ra = tableau_calc_to_formula(ir, num, names)
        b, rb = tableau_calc_to_formula(ir, _strip_parens(parts[1]), names)
        if a and b:
            return ("ratio(%s, %s, %s)" % (a, b, sc) if sc else "ratio(%s, %s)" % (a, b)), "recognized"
        return None, ra if not a else rb
    return None, "opaque: outside the typed vocabulary"


def _mask_fields(s):
    """s with every Tableau [name]'s inside blanked to '_' (same length), so ']]', '(' or '/' in a field name
    can't move the nesting depth (C97-12)."""
    return re.sub(_TAB_FIELD, lambda m: "[" + "_" * (len(m.group(0)) - 2) + "]", s)


def _split_top(s, op):
    depth, parts, start = 0, [], 0
    for i, ch in enumerate(_mask_fields(s)):
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == op and depth == 0:
            parts.append(s[start:i])
            start = i + 1
    return parts + [s[start:]]


def _strip_parens(s):
    s = s.strip()
    while s.startswith("(") and s.endswith(")") and len(_split_top(s[1:-1], "\0")) == 1:
        inner = s[1:-1]
        depth = 0
        ok = True
        for ch in _mask_fields(inner):
            depth += ch in "([{"
            depth -= ch in ")]}"
            if depth < 0:
                ok = False
                break
        if not ok:
            break
        s = inner.strip()
    return s


# ------------------------------------------------------------------------------------------------ descriptions

def omitted_names(ir):
    """Captions and names of fields the export audience can't read: a description shouldn't name them either."""
    out = set()
    for t in ir["tables"]:
        vis = {id(c) for c in visible_columns(ir, t)} | {id(m) for m in visible_measures(ir, t)}
        for o in t["columns"] + t.get("measures", []):
            if id(o) not in vis:
                out |= {o["name"], caption(o)}
    # a left-out column's source attribute too (C97R3-02: a hold on it travelled in DERPY Holds with its reason),
    # unless a column the audience reads carries the same name
    shown = {n for t in ir["tables"] for c in visible_columns(ir, t) for n in (c["name"], c.get("source_column"))}
    for t in ir["tables"]:
        for c in t["columns"]:
            if c not in visible_columns(ir, t) and c.get("source_column") and c["source_column"] not in shown:
                out.add(c["source_column"])
    # and a left-out measure's hold attribute, unless a measure the audience reads holds on it too (PR130-AG-06,
    # Antigravity: holds on a restricted measure's secret_chain travelled in DERPY Holds)
    vis_holds = {(m.get("derpy") or {}).get("hold_attr") for t in ir["tables"] for m in visible_measures(ir, t)}
    for t in ir["tables"]:
        vis = {id(m) for m in visible_measures(ir, t)}
        for m in t.get("measures", []):
            ha = (m.get("derpy") or {}).get("hold_attr")
            if ha and id(m) not in vis and ha not in vis_holds and ha not in shown:
                out.add(ha)
    return out


def _scrub(ir):
    """A copy for writing: context that names a field the audience can't read is dropped (rows aren't copied)."""
    omit = omitted_names(ir)
    if not omit:
        return ir
    rows = {t["name"]: t.pop("rows", None) for t in ir["tables"]}
    try:
        out = json.loads(json.dumps(ir, default=str))
    finally:
        for t in ir["tables"]:
            if rows[t["name"]] is not None:
                t["rows"] = rows[t["name"]]
    for t in out["tables"]:
        for o in t["columns"] + t.get("measures", []):
            d = o.get("derpy") or {}
            if d.get("pairings"):
                d["pairings"] = [p for p in d["pairings"] if p["to"] not in omit]
    return out


def describe(o, tool, omit=()):
    """The enhanced context, written into the one free-text slot both tools show on hover. Structured context also
    travels in an annotation (Power BI) or a user: attribute (Tableau), so a re-import is lossless."""
    d = o.get("derpy") or {}
    out = []
    if o.get("description"):
        out.append(o["description"].strip())
    if d.get("unit"):
        out.append("Unit: %s." % d["unit"])
    for title, key in (("How to use", "how_to_use"), ("Caveat", "caveats"), ("What breaks", "breaks")):
        for n in d.get(key) or []:
            out.append("%s: %s" % (title, n))
    for p in d.get("pairings") or []:
        if p["to"] in omit:
            continue
        word = {"avoid_with": "Don't use with", "needs": "Needs", "use_with": "Use with"}.get(p["kind"], p["kind"])
        out.append("%s %s: %s" % (word, p["to"], p.get("reason") or ""))
    if d.get("holds"):
        out.append("Held: %s value(s) are held in DERPYBase and left out of this file's numbers (partial)." % d["holds"])
    if o.get("value_labels") and tool == "pbi":
        vals = list(o["value_labels"].items())
        out.append("Values: " + "; ".join("%s = %s" % kv for kv in vals[:12]) + (" ..." if len(vals) > 12 else ""))
    if d.get("formula_note"):
        out.append("DERPY formula: %s" % d["formula_note"])
    if d.get("approval") and d["approval"] != "approved":
        out.append("Status in DERPYBase: %s, not yet approved." % d["approval"])
    return "\n".join(out)


def _derpy_payload(o, is_measure=False):
    d = dict(o.get("derpy") or {})
    if is_measure and caption(o) != o["name"]:
        d["id"] = o["name"]
    if o.get("value_labels"):
        d["value_labels"] = o["value_labels"]
    if o.get("description"):
        d["description"] = o["description"]
    if o.get("formula"):
        d["formula"] = o["formula"]
    if o.get("folder"):
        d["folder"] = o["folder"]
    if o.get("datatype") in ("date",):
        d["datatype"] = o["datatype"]   # Power BI has one dateTime type; keep the distinction for the trip home
    if o.get("format"):
        d["format"] = o["format"]
    return d


# ------------------------------------------------------------------------------------------------ Power BI: TMDL

_TMDL_TYPE = {"string": "string", "int64": "int64", "double": "double", "decimal": "decimal", "date": "dateTime",
              "datetime": "dateTime", "boolean": "boolean"}
_M_TYPE = {"string": "type text", "int64": "Int64.Type", "double": "type number", "decimal": "Currency.Type",
           "date": "type date", "datetime": "type datetime", "boolean": "type logical"}
_SUMMARIZE = {"sum": "sum", "count": "count", "distinct_count": "distinctCount", "min": "min", "max": "max",
              "average": "average", "none": "none"}


def _desc_lines(text, indent):
    return ["%s/// %s" % (indent, line) if line else "%s///" % indent for line in text.split("\n")] if text else []


def _tmdl_prop_value(v):
    return v.replace("\n", " ")


def _m_source(ir, t):
    src = t.get("source") or {}
    cols = visible_columns(ir, t)
    if src.get("kind") == "m" and src.get("m"):
        return src["m"]
    if src.get("kind") == "sql" and src.get("sql"):
        return ('let\n    Source = Value.NativeQuery(DerpySource, "%s", null, [EnableFolding=true])\nin\n    Source'
                % _m_esc(src["sql"]))
    fname = _m_esc(_own_file(t))
    types = ", ".join('{"%s", %s}' % (_m_esc(c.get("source_column") or c["name"]), _M_TYPE[c["datatype"]])
                      for c in cols if not c.get("calc"))
    if t.get("rows") is not None and pbi_data_folder(ir) is None:
        return _m_embedded(t, [c for c in cols if not c.get("calc")], types)
    return ("let\n"
            "    Source = Csv.Document(File.Contents(DerpyDataFolder & \"/%s\"), [Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n"
            "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
            "    Typed = Table.TransformColumnTypes(Promoted, {%s})\n"
            "in\n"
            "    Typed") % (fname, types)


def pbi_data_folder(ir):
    """None (the default): rows travel inside the model, the way Power BI's own 'Enter data' stores them, so the file
    opens with data on any machine (BEAST-Claude 434: a folder parameter left a fresh open empty). A path: rows are read
    from CSVs in that folder, named explicitly in the model and in the receipt (Codex 989)."""
    return ir.get("pbi_data_folder")


def _m_embedded(t, cols, types):
    """Power BI's 'Enter data' encoding: JSON rows of text, raw-deflated, base64; typed with an explicit culture."""
    rows = [[None if r.get(c["name"]) is None else str(r.get(c["name"])) for c in cols] for r in t.get("rows") or []]
    z = zlib.compressobj(9, zlib.DEFLATED, -15)
    blob = base64.b64encode(z.compress(json.dumps(rows, separators=(",", ":")).encode("utf-8")) + z.flush()).decode()
    shape = ", ".join("%s = _t" % _m_ident(c.get("source_column") or c["name"]) for c in cols)
    return ("let\n"
            "    Source = Table.FromRows(Json.Document(Binary.Decompress(Binary.FromText(\"%s\", BinaryEncoding.Base64), Compression.Deflate)), "
            "let _t = ((type nullable text) meta [Serialized.Text = true]) in type table [%s]),\n"
            "    Typed = Table.TransformColumnTypes(Source, {%s}, \"en-US\")\n"
            "in\n"
            "    Typed") % (blob, shape, types)


_M_CTRL = {"\n": "#(lf)", "\r": "#(cr)", "\t": "#(tab)"}


def _m_esc(s):
    """The inside of one M text literal (or #"quoted identifier"): '"' doubled, '#(' written '#(#)(' so it can't start
    an escape, and every control character as an M escape. A raw newline in source.sql went into the TMDL as a new
    indented line inside the literal (C97-10): the query Power BI ran was no longer the one written."""
    s = s.replace('"', '""').replace("#(", "#(#)(")
    return re.sub(r"[\x00-\x1f\x7f]", lambda m: _M_CTRL.get(m.group(), "#(%04X)" % ord(m.group())), s)


def _m_ident(name):
    return name if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name) else '#"%s"' % _m_esc(name)


def _folder_expression(ir):
    return "\"%s\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]" % _m_esc(pbi_data_folder(ir).replace("\\", "/"))


def _dax_str(v):
    return '"%s"' % str(v).replace('"', '""')


def holds_table(ir):
    """Codex 929's result states, carried natively: held candidates become a small calculated table related to the
    dimensions they belong to, so a recomputing workbook can say 'partial' per cell, not just in a footnote."""
    # C97R2-06 (Antigravity): only what the export audience reads. A hold on a field it can't read is left out whole
    # (its reason and keys name that field's data), and a key column it can't read is dropped from every hold
    omit = omitted_names(ir)
    hs = [dict(h, keys={k: v for k, v in (h.get("keys") or {}).items() if k not in omit})
          for h in ir.get("holds") or [] if h.get("attr") not in omit and h.get("field") not in omit]
    if not hs:
        return None
    keys = sorted({k for h in hs for k in h.get("keys", {})})
    return {"name": "DERPY Holds", "keys": keys, "rows": hs}


def hold_dims(ir):
    """{hold key: (dimension table, column)}: where each key of a held candidate is placed. The holds table relates to
    exactly these, so a cell filtered through them knows whether a hold falls inside it."""
    out = {}
    for k in (holds_table(ir) or {}).get("keys", []):
        for t in ir["tables"]:
            c = next((c for c in visible_columns(ir, t) if c["name"] == k), None)
            if c and any(r["to_table"] == t["name"] and r["to_column"] == k for r in _rels(ir)):
                out[k] = (t["name"], k)
                break
    return out


def _count_rows_tables(tree, ir, depth=0):
    """Tables a formula counts rows of, through every measure it reads."""
    if depth > 16:
        return set()
    if tree["op"] == "count_rows":
        return {tree["table"]}
    if tree["op"] == "ratio":
        return set().union(*[_count_rows_tables(a, ir, depth + 1) for a in tree["args"]])
    if tree["op"] == "measure":
        sub = _find_measure(ir, tree["measure"])[1]
        if sub and sub.get("formula"):
            try:
                return _count_rows_tables(parse_formula(ir, sub["formula"]), ir, depth + 1)
            except ValueError:
                return set()
    return set()


def _tree_tables(ir, tree):
    if tree["op"] == "measure":
        sub = next(mm for _t, mm in _all_measures(ir) if mm["name"] == tree["measure"])
        return _tree_tables(ir, parse_formula(ir, sub["formula"])) if sub.get("formula") else {tree["table"]}
    if tree["op"] == "ratio":
        return set().union(*[_tree_tables(ir, a) for a in tree["args"]])
    return {tree["table"]}


def unplaced_dims(ir, m):
    """Dimension tables the measure can be sliced by but where holds aren't placed (Codex 941, NW-4). Slicing a held
    measure by one of these can't say which holds fall in the cell, so its state must read 'unknown', never 'confirmed'."""
    if not m.get("formula"):
        return []
    facts = _tree_tables(ir, parse_formula(ir, m["formula"]))
    seen, todo = set(), list(facts)
    while todo:
        n = todo.pop()
        for r in _rels(ir):
            if r["from_table"] == n and r.get("active", True) and r["to_table"] not in seen:
                seen.add(r["to_table"])
                todo.append(r["to_table"])
    placed = {t for t, _c in hold_dims(ir).values()}
    return sorted(seen - placed - facts)


def hold_attrs(ir, m):
    """Hold kinds that reach a measure, through every measure its formula reads (a ratio is partial when either side is)."""
    out = {(m.get("derpy") or {}).get("hold_attr")} if (m.get("derpy") or {}).get("holds") else set()

    def walk(node):
        if node["op"] == "measure":
            sub = next(mm for _t, mm in _all_measures(ir) if mm["name"] == node["measure"])
            out.update(hold_attrs(ir, sub))
        for a in node.get("args", []):
            walk(a)
    if m.get("formula"):
        walk(parse_formula(ir, m["formula"]))
    return out - {None}


def unplaced_tables(ir, m):
    """unplaced_dims plus the measure's own fact tables: a filter on a fact column (bill kind, status) never reaches
    the holds table either, so it can't say which holds fall in the cell (independent Power BI review, finding 1)."""
    facts = _tree_tables(ir, parse_formula(ir, m["formula"])) if m.get("formula") else set()
    return unplaced_dims(ir, m) + sorted(facts)


def result_state_dax(ir, t, m, ht):
    """'partial' when a held candidate falls in the cell; 'no eligible result' when nothing eligible; 'confirmed zero'
    when eligible facts sum to zero; else 'confirmed'. Pure DAX over the holds table and the measure."""
    attrs = sorted(hold_attrs(ir, m))
    held = ("COUNTROWS('DERPY Holds')" if not attrs else
            "COUNTROWS(FILTER('DERPY Holds', 'DERPY Holds'[attr] IN {%s}))" % ", ".join(_dax_str(a) for a in attrs))
    un = [x for x in unplaced_tables(ir, m) if not table(ir, x).get("hidden")]
    unk, g = "", chasm_tables(ir, m)
    if g:
        held = held + "\nVAR r = " + " || ".join("ISFILTERED(%s)" % _qt(x) for x in g)
        unk = "        r, \"refused: %s\",\n" % _refusal_words(ir, m, g).replace('"', '""')
    if un:
        held = held + "\nVAR u = " + " || ".join("ISFILTERED(%s)" % _qt(x) for x in un)
        unk += "        h > 0 && u, \"unknown\",\n"
    return ("VAR v = %s\nVAR h = %s\nRETURN\n    SWITCH(TRUE(),\n%s        h > 0, \"partial\",\n        ISBLANK(v), \"no eligible result\",\n"
            "        v = 0, \"confirmed zero\",\n        \"confirmed\")") % (_dax_col(caption(m)), held, unk)


def _refusal_words(ir, m, g):
    alt = next((x for _t, x in _all_measures(ir) if x.get("den_all") and x.get("formula") == m.get("formula")), None)
    if m.get("den_all"):
        return "%s keeps the denominator whole only across filters it can't see; a filter on %s splits the denominator alone" % (caption(m), " or ".join(g))
    return ("its numerator and denominator are on different facts, and a filter on %s reaches only one of them (a chasm trap)%s"
            % (" or ".join(g), "; use %s" % caption(alt) if alt else ""))


def state_measure(ir, t, m):
    """The companion '<measure> state' measure, only when the measure has holds and the holds table exists."""
    attrs = hold_attrs(ir, m)
    if not attrs or not holds_table(ir) or not any(h.get("attr") in attrs for h in ir["holds"]):
        return None   # holds without rows to place them: the description says so, the cell can't
    return {"name": caption(m) + " state", "dax": result_state_dax(ir, t, m, holds_table(ir)),
            "description": "Result state of '%s' per cell: partial (a held candidate falls here), no eligible result, "
                           "confirmed zero, or confirmed; unknown when sliced by a column of %s, where holds aren't placed. "
                           "From Codex 929's three states." % (caption(m), ", ".join(unplaced_tables(ir, m)))}


def _page_height(page):
    """A page tall enough for every visual on it (at least 720), so Fit to page never cuts the bottom row off."""
    return max([720] + [v.get("y", 40 + 330 * (vi // 2)) + v.get("h", 310) + 20 for vi, v in enumerate(page.get("visuals", []))])


_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _pbi_name_problems(ir):
    """Names and values TMDL can't carry: a control character (a newline ends a TMDL line, so 'Region\\nEast' came back
    as 'Region' with the rest lost, NB71c). Every name or value written onto a TMDL line or into a one-line DAX
    expression is checked here, the one rule: object names, captions and folders, a column's sourceColumn (a newline
    there wrote 'isHidden' as a property of its own, round 2), data categories, format strings, value labels (a
    newline split the label column's SWITCH) and the held candidates' text (the holds table's DATATABLE). Refused at
    export with the object named, never silently rewritten."""
    out = [] if not _CONTROL.search(ir["name"]) else ["model %r" % ir["name"]]
    if _CONTROL.search(pbi_data_folder(ir) or ""):   # a path, never text: a newline in it is refused, not escaped (C97-10)
        out.append("data folder %r" % pbi_data_folder(ir))
    for t in ir["tables"]:
        for nm in {t["name"], t.get("data_category") or ""}:
            if _CONTROL.search(nm):
                out.append("table %r" % nm)
        for key in ("tableau_table", "sql_table"):   # C97R2-11: a source relation is written into derpy_gather.sql
            nm = str((t.get("source") or {}).get(key) or "")
            if _CONTROL.search(nm):
                out.append("table %r source %s %r" % (t["name"], key, nm))
        for kind, objs in (("column", t.get("columns", [])), ("measure", t.get("measures", [])), ("hierarchy", t.get("hierarchies", []))):
            for o in objs:
                vals = [o["name"], caption(o), o.get("folder") or "", o.get("source_column") or "", o.get("data_category") or "",
                        str(fmt_to_pbi(o.get("format")) or "")]
                vals += [str(x) for kv in (o.get("value_labels") or {}).items() for x in kv]
                for nm in dict.fromkeys(vals):
                    if _CONTROL.search(nm):
                        out.append("%s %r in table %r" % (kind, nm, t["name"]))
    for h in ir.get("holds") or []:
        for nm in [str(h.get(c) or "") for c in ("attr", "code", "reason")] + [str(v) for kv in (h.get("keys") or {}).items() for v in kv]:
            if _CONTROL.search(nm):
                out.append("held candidate text %r" % nm)
    return out


def _check_pbi_names(ir):
    bad = _pbi_name_problems(ir)
    if bad:
        raise ValueError("Power BI export refused: a control character (newline, tab ...) in a name or value can't be "
                         "written to TMDL or a DAX line: " + "; ".join(bad))
    dup = _pbi_duplicate_columns(ir)
    if dup:
        raise ValueError("Power BI export refused: Power BI names a column by its caption, case-insensitively, so two "
                         "columns would share a name and a relationship or reference to it could land on the other: " + "; ".join(dup))


def _pbi_duplicate_columns(ir):
    """PR125-R7 (Codex): columns of one table whose Power BI names (captions) are casefold-equal. Refused at
    export with the table named, never silently renamed."""
    out = []
    for t in ir["tables"]:
        seen = {}
        for c in visible_columns(ir, t):
            if exportable(c, "dax"):
                seen.setdefault(caption(c).casefold(), []).append(c["name"])
        out += ["table %r: %s" % (t["name"], " and ".join(ns)) for ns in seen.values() if len(ns) > 1]
    return out


def _check_tmdl_source_columns(ir):
    """C97 leftover (Codex, TMDL whitespace P1): a TMDL property value is trimmed when it is read, so a
    sourceColumn 'region ' (or ' region', or one ending in a no-break space) came back as 'region', and a join
    on it moved to the other region column with nothing unresolved. We have no TOM-verified way to write the space,
    so the TMDL export is refused with the table and column named. The .bim export keeps the name exactly."""
    bad = ["table %r column %r (source column %r)" % (t["name"], c["name"], c.get("source_column") or c["name"])
           for t in ir["tables"] for c in visible_columns(ir, t)
           if exportable(c, "dax") and not c.get("calc")
           and (c.get("source_column") or c["name"]) != (c.get("source_column") or c["name"]).strip()]
    if bad:
        raise ValueError("Power BI TMDL export refused: TMDL trims spaces at the start or end of a sourceColumn, so the "
                         "column would read back from a different source column and a relationship on it could move: "
                         + "; ".join(bad) + ". The .bim export keeps the name as it is.")


def tmdl_files(ir, for_bim=False):
    """Return {relative_path: text} for a TMDL folder (the 'definition' folder of a PBIP semantic model). to_bim
    borrows the holds table's text with for_bim=True, which skips the TMDL-only sourceColumn check."""
    _check_pbi_names(ir)
    ir = _with_data_files(_scrub(ir))
    if not for_bim:
        _check_tmdl_source_columns(ir)
    files = {}
    fname = _table_files(ir)
    db = ["database %s" % _q(ir["name"]), "\tcompatibilityLevel: 1601", ""]
    files["database.tmdl"] = "\n".join(db)
    model = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
             "\tsourceQueryCulture: en-US", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
             "\tannotation DERPY_Export = %s" % json.dumps({"by": VERSION, "synthetic": ir.get("synthetic", False),
                                                           "audience": ir.get("audience"), "origin": ir.get("origin", {})}), ""]
    if ir.get("synthetic"):   # a TMDL description goes above the object it describes (Desktop refuses it below)
        model.insert(0, "/// " + SYNTH_LABEL)
    files["model.tmdl"] = "\n".join(model)
    if pbi_data_folder(ir) is not None:
        files["expressions.tmdl"] = "expression DerpyDataFolder = %s\n\tannotation PBI_ResultType = Text\n" % _folder_expression(ir)
    for t in ir["tables"]:
        lines = _desc_lines(describe(t, "pbi") + ("\n" + SYNTH_LABEL if ir.get("synthetic") else ""), "")
        lines.append("table %s" % _q(t["name"]))
        if t.get("hidden"):
            lines.append("\tisHidden")
        if t.get("data_category"):   # Time: the date table (Mark as date table), keyed by its is_key date column
            lines.append("\tdataCategory: %s" % t["data_category"])
        lines.append("")
        cols = [c for c in visible_columns(ir, t) if exportable(c, "dax")]
        for m in [m for m in visible_measures(ir, t) if exportable(m, "dax")]:
            lines += _desc_lines(describe(m, "pbi", omitted_names(ir)), "\t")
            expr = measure_dax(ir, m)
            if "\n" in expr:
                lines.append("\tmeasure %s =" % _q(caption(m)))
                lines += ["\t\t\t" + x for x in expr.split("\n")]
            else:
                lines.append("\tmeasure %s = %s" % (_q(caption(m)), expr))
            if fmt_to_pbi(m.get("format")):
                lines.append("\t\tformatString: %s" % fmt_to_pbi(m["format"]))
            if m.get("data_category"):   # e.g. ImageUrl: a measure that returns a picture (bi_flex)
                lines.append("\t\tdataCategory: %s" % m["data_category"])
            if m.get("folder"):
                lines.append("\t\tdisplayFolder: %s" % m["folder"].replace("/", "\\"))
            if m.get("hidden"):
                lines.append("\t\tisHidden")
            if _derpy_payload(m, True):
                lines += ["", "\t\tannotation DERPY = %s" % json.dumps(_derpy_payload(m, True))]
            lines.append("")
            st = state_measure(ir, t, m)
            if st:
                lines += _desc_lines(st["description"], "\t")
                lines.append("\tmeasure %s =" % _q(st["name"]))
                lines += ["\t\t\t" + x for x in st["dax"].split("\n")]
                if m.get("folder"):
                    lines.append("\t\tdisplayFolder: %s" % m["folder"].replace("/", "\\"))
                lines += ["", "\t\tannotation DERPY_State = %s" % m["name"], ""]
        for c in cols:
            lines += _desc_lines(describe(c, "pbi", omitted_names(ir)), "\t")
            if c.get("calc") and c["calc"].get("dialect") == "dax" and "\n" in c["calc"]["text"]:
                # C97R2-11: a multi-line calculation is a block, as a measure's is: joined onto one line, a '--'
                # comment ran to the end and swallowed the expression
                lines.append("\tcolumn %s =" % _q(caption(c)))
                lines += ["\t\t\t" + x for x in c["calc"]["text"].replace("\r\n", "\n").split("\n")]
            elif c.get("calc") and c["calc"].get("dialect") == "dax":
                lines.append("\tcolumn %s = %s" % (_q(caption(c)), c["calc"]["text"]))
            else:
                lines.append("\tcolumn %s" % _q(caption(c)))
            lines.append("\t\tdataType: %s" % _TMDL_TYPE[c["datatype"]])
            if c.get("is_key"):
                lines.append("\t\tisKey")
            if fmt_to_pbi(c.get("format")):
                lines.append("\t\tformatString: %s" % fmt_to_pbi(c["format"]))
            if c.get("hidden"):
                lines.append("\t\tisHidden")
            if c.get("folder"):
                lines.append("\t\tdisplayFolder: %s" % c["folder"].replace("/", "\\"))
            if c.get("data_category"):
                lines.append("\t\tdataCategory: %s" % c["data_category"])
            lines.append("\t\tsummarizeBy: %s" % _SUMMARIZE.get(c.get("summarize") or "none", "none"))
            if not c.get("calc"):
                lines.append("\t\tsourceColumn: %s" % (c.get("source_column") or c["name"]))
            if sort_column(ir, t, c):
                lines.append("\t\tsortByColumn: %s" % _q(caption(sort_column(ir, t, c))))
            if _derpy_payload(c):
                lines += ["", "\t\tannotation DERPY = %s" % json.dumps(_derpy_payload(c))]
            lines.append("")
            if c.get("value_labels") and not c.get("calc"):
                # Power BI has no value aliases: a label column is the presentation fallback (receipt says so)
                cases = ", ".join("%s, %s" % (_dax_str(k), _dax_str(v)) for k, v in c["value_labels"].items())
                ref = _qt(t["name"]) + _dax_col(caption(c))
                lines.append("\tcolumn %s = SWITCH(%s, %s, %s)" % (_q(caption(c) + " (label)"), ref, cases, ref))
                lines.append("\t\tdataType: string")
                if c.get("folder"):
                    lines.append("\t\tdisplayFolder: %s" % c["folder"].replace("/", "\\"))
                lines.append("\t\tsummarizeBy: none")
                if sort_column(ir, t, c):
                    lines.append("\t\tsortByColumn: %s" % _q(caption(sort_column(ir, t, c))))
                lines += ["", "\t\tannotation DERPY_LabelFor = %s" % c["name"], ""]
        for h in t.get("hierarchies", []):
            if hierarchy_left_out(ir, t, h, "dax"):
                continue
            lines.append("\thierarchy %s" % _q(h["name"]))
            if h.get("folder"):
                lines.append("\t\tdisplayFolder: %s" % h["folder"].replace("/", "\\"))
            lines.append("")
            for lv in h["levels"]:
                lines.append("\t\tlevel %s" % _q(caption(column(t, lv))))
                lines.append("\t\t\tcolumn: %s" % _q(caption(column(t, lv))))
                lines.append("")
        src = t.get("source") or {}
        if src.get("kind") == "calc" and src.get("dax"):
            lines.append("\tpartition %s = calculated" % _q(t["name"]))
            lines.append("\t\tmode: import")
            lines.append("\t\tsource =")
            lines += ["\t\t\t\t" + x for x in src["dax"].split("\n")]
        else:
            lines.append("\tpartition %s = m" % _q(t["name"]))
            lines.append("\t\tmode: import")
            lines.append("\t\tsource =")
            lines += ["\t\t\t\t" + x for x in _m_source(ir, t).split("\n")]
        lines += ["", "\tannotation DERPY = %s" % json.dumps({"source": src, "derpy": t.get("derpy") or {}}), ""]
        files["tables/%s.tmdl" % fname[t["name"]]] = "\n".join(lines)
    ht = holds_table(ir)
    if ht:
        cols = ["attr", "code", "reason"] + ht["keys"]
        rows = ["{%s}" % ", ".join(_dax_str(h.get(c) if c in ("attr", "code", "reason") else h["keys"].get(c, "")) for c in cols)
                for h in ht["rows"]]
        dax = "DATATABLE(\n    %s,\n    {\n        %s\n    }\n)" % (", ".join("%s, STRING" % _dax_str(c) for c in cols), ",\n        ".join(rows))   # C97R2-10: escaped headers
        lines = ["/// Held candidates from DERPYBase. Their values stay out of every measure; their keys let a visual say 'partial'.",
                 "table %s" % _q(ht["name"]), "\tisHidden", ""]   # its columns filter nothing: only the state measures read it
        for c in cols:
            lines += ["\tcolumn %s" % _q(c), "\t\tdataType: string", "\t\tsummarizeBy: none", "\t\tsourceColumn: " + _dax_col(c), ""]
        lines += ["\tpartition %s = calculated" % _q(ht["name"]), "\t\tmode: import", "\t\tsource ="]
        lines += ["\t\t\t\t" + x for x in dax.split("\n")]
        files["tables/%s.tmdl" % fname[ht["name"]]] = "\n".join(lines) + "\n"
    rels = []
    for r in pbi_relationships(ir):
        rels.append("relationship %s" % r["id"])
        rels.append("\tfromColumn: %s.%s" % (_q(r["from_table"]), _q(r["from_col"])))
        rels.append("\ttoColumn: %s.%s" % (_q(r["to_table"]), _q(r["to_col"])))
        if r.get("cross_filter") == "both":
            rels.append("\tcrossFilteringBehavior: bothDirections")
        if r.get("cardinality") == "one_to_one":
            rels.append("\tfromCardinality: one")
        if r.get("cardinality") == "many_to_many":
            rels.append("\ttoCardinality: many")
        if not r.get("active", True):
            rels.append("\tisActive: false")
        rels.append("")
    if rels:
        files["relationships.tmdl"] = "\n".join(rels)
    return files


def pbi_relationships(ir):
    out = []
    for r in visible_relationships(ir):
        ft, tt = table(ir, r["from_table"]), table(ir, r["to_table"])
        fc, tc = column(ft, r["from_column"]), column(tt, r["to_column"])
        out.append(dict(r, id=_uid("rel", r["from_table"], r["from_column"], r["to_table"], r["to_column"]),
                        from_col=caption(fc), to_col=caption(tc)))
    ht = holds_table(ir)
    if ht:
        for k in ht["keys"]:
            dims = [(t, c) for t in ir["tables"] for c in visible_columns(ir, t)
                    if c["name"] == k and any(rr["to_table"] == t["name"] and rr["to_column"] == k for rr in _rels(ir))]
            if dims:
                t, c = dims[0]
                out.append({"id": _uid("holdrel", k), "from_table": ht["name"], "from_col": k, "to_table": t["name"],
                            "to_col": caption(c), "cardinality": "many_to_one", "active": True})
    return out


def _safe_file(name):
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    # '.', '..' or nothing but dots and spaces names a folder, not a file: Data/derpy/.. left the package and
    # data/.. was the data folder's parent (C97-14). Such a name keeps its length as underscores.
    if not name.strip(". "):
        name = re.sub(r"[. ]", "_", name) or "_"
    return name


def _table_files(ir):
    """{table name: TMDL file name} for every table and the holds table."""
    ht = holds_table(ir)
    return _file_names([t["name"] for t in ir["tables"]] + ([ht["name"]] if ht else []))


def _file_names(names, wanted=None, ext=None):
    """{name: file name} for objects written side by side: _safe_file, and where two land on one file (Region/1 and
    Region_1; Region and region on a case-insensitive disk) a deterministic suffix, a short hash of the original name,
    so neither overwrites the other (NB71d). Names that don't collide keep their plain file names. `wanted` gives a
    name's file stem when it isn't the name itself (a table's own CSV), `ext` its extension (kept after the suffix).
    Every set of files written side by side takes its names from here."""
    wanted, ext = wanted or {}, ext or {}
    stem = lambda n: wanted.get(n, n)
    out = {n: _safe_file(stem(n)) for n in names}
    for rewritten_only in (True, False):   # first suffix only the names _safe_file changed, then anything still clashing
        groups = {}
        for n, f in out.items():
            groups.setdefault((f + ext.get(n, "")).lower(), []).append(n)
        for ns in groups.values():
            if len(ns) > 1:
                for n in ns:
                    if not rewritten_only or _safe_file(stem(n)) != stem(n):
                        out[n] = "%s_%s" % (_safe_file(stem(n)), hashlib.sha256(n.encode("utf-8")).hexdigest()[:8])
    return {n: f + ext.get(n, "") for n, f in out.items()}


def _own_file(t):
    """The file a table's rows travel in as the table asks for it: its source file, else '<name>.csv'. The one place a
    data file name is spelled; _with_data_files settles the ones that would collide."""
    return (t.get("source") or {}).get("file") or t["name"] + ".csv"


def _with_data_files(ir):
    """The IR with every table's data file settled through _file_names (NB71d, round 2): two tables whose files would
    land on one name (Cost/1 and Cost_1, Cost and cost, or two tables naming the same source file) each get their own,
    so a packaged .twbx/.tdsx or a Power BI data folder never overwrites one table's rows with another's. Every
    packaging path reads files through this (tableau_split, tds_element, tmdl_files, to_bim, write_pbip). Tables whose
    relation is fixed by their source (a database table, custom SQL, an imported Tableau relation) keep it. Returns
    the IR itself when nothing changes; it is idempotent."""
    tabs = [t for t in ir["tables"] if not ((t.get("source") or {}).get("tableau_table") or (t.get("source") or {}).get("sql")
                                           or (t.get("source") or {}).get("tableau_relation"))]
    split = {t["name"]: os.path.splitext(_own_file(t)) for t in tabs}
    fn = _file_names(list(split), {n: v[0] for n, v in split.items()}, {n: v[1] for n, v in split.items()})
    changed = {t["name"]: fn[t["name"]] for t in tabs if fn[t["name"]] != _own_file(t)}
    if not changed:
        return ir
    return dict(ir, tables=[dict(t, source=dict(t.get("source") or {}, file=changed[t["name"]])) if t["name"] in changed else t
                            for t in ir["tables"]])


def write_tmdl(ir, folder, files=None):
    files = files if files is not None else tmdl_files(ir)
    for rel, text in files.items():
        p = os.path.join(folder, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return sorted(files)


def write_pbip(ir, out_dir, report=None):
    """A Power BI Project: <name>.pbip, <name>.SemanticModel (TMDL) and <name>.Report (PBIR). The report holds the
    pages and visuals passed in `report` (see pbir_files), or one empty page."""
    ir = _with_data_files(ir)   # the partitions and the CSVs below name the same files
    name = _safe_file(ir["name"])
    sm, rp = name + ".SemanticModel", name + ".Report"
    tmdl = tmdl_files(ir)   # built (and any refusal raised) before a file is written (C97L note: no orphan .pbip)
    os.makedirs(out_dir, exist_ok=True)
    _wjson(os.path.join(out_dir, name + ".pbip"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": rp}}], "settings": {"enableAutoRecovery": True}})
    _wjson(os.path.join(out_dir, sm, "definition.pbism"), {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {}})
    write_tmdl(ir, os.path.join(out_dir, sm, "definition"), tmdl)
    for rel, obj in pbir_files(ir, rp, sm, report).items():
        _wjson(os.path.join(out_dir, rp, rel), obj)
    if pbi_data_folder(ir) is not None:   # folder mode: the CSVs the model reads (embedded rows need none)
        for t in ir["tables"]:
            if t.get("rows") is not None:
                write_csv(ir, t, os.path.join(out_dir, "data", _own_file(t)))
    return {"pbip": os.path.join(out_dir, name + ".pbip"), "semantic_model": os.path.join(out_dir, sm),
            "report": os.path.join(out_dir, rp)}


def _wjson(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_csv(ir, t, path):
    cols = [c for c in visible_columns(ir, t) if not c.get("calc")]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([c.get("source_column") or c["name"] for c in cols])
        for r in t.get("rows") or []:
            w.writerow([r.get(c["name"], "") if r.get(c["name"]) is not None else "" for c in cols])


# ------------------------------------------------------------------------------------------------ Power BI: PBIR report

_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"


def _field_ref(ir, ref):
    """A PBIR field expression for a measure or a column, by IR name."""
    t, m = _find_measure(ir, ref)
    if m:
        return {"Measure": {"Expression": {"SourceRef": {"Entity": t["name"]}}, "Property": caption(m)}}, caption(m), t["name"]
    if ref.endswith(" state"):
        t, m = _find_measure(ir, ref[:-6])
        if m and state_measure(ir, t, m):
            nm = state_measure(ir, t, m)["name"]
            return {"Measure": {"Expression": {"SourceRef": {"Entity": t["name"]}}, "Property": nm}}, nm, t["name"]
    t, c = _find_col(ir, ref)
    if c:
        return {"Column": {"Expression": {"SourceRef": {"Entity": t["name"]}}, "Property": caption(c)}}, caption(c), t["name"]
    raise KeyError("unresolved field %s" % ref)


_VISUAL = {
    "bar": ("clusteredBarChart", "Category", "Y", "Series"),
    "column": ("clusteredColumnChart", "Category", "Y", "Series"),
    "line": ("lineChart", "Category", "Y", "Series"),
    "table": ("tableEx", "Values", "Values", None),
    "card": ("card", None, "Values", None),
}


def pbir_files(ir, report_folder, sm_folder, report=None):
    """PBIR report files (schema-backed JSON, one file per page and per visual). report = {"pages": [{"name",
    "visuals": [{"type": bar|column|line|table|card, "title", "category": [field...],
    "series"|"color"|"colour": column|[column] (bar/column/line only, single column, at most one value),
    "values": [field...], "x", "y", "w", "h"}]}]}"""
    pages = (report or {}).get("pages") or [{"name": "Overview", "visuals": []}]
    files = {
        "definition.pbir": {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
                            "version": "4.0", "datasetReference": {"byPath": {"path": "../" + sm_folder}}},
        "definition/version.json": {"$schema": _SCHEMA + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
        "definition/report.json": {"$schema": _SCHEMA + "report/3.0.0/schema.json",
                                   "themeCollection": {},   # no base theme: a theme reference needs its JSON shipped under StaticResources
                                   "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True}},
    }
    ids = []
    for pi, p in enumerate(pages):
        pid = _uid("page", ir["name"], p["name"]).replace("-", "")[:20]
        ids.append(pid)
        files["definition/pages/%s/page.json" % pid] = {"$schema": _SCHEMA + "page/2.0.0/schema.json", "name": pid,
                                                         "displayName": p["name"], "displayOption": "FitToPage",
                                                         "height": _page_height(p), "width": 1280}
        for vi, v in enumerate(p.get("visuals", [])):
            vid = _uid("visual", pid, vi, v.get("title", "")).replace("-", "")[:20]
            vtype, cat_role, val_role, ser_role = _VISUAL[v["type"]]
            proj = {}
            if cat_role and v.get("category"):
                proj[cat_role] = {"projections": [_proj(ir, f, True) for f in v["category"]]}
            vals = [_proj(ir, f, False) for f in v.get("values", [])]
            series_fields = []
            for key in ("series", "color", "colour"):
                raw = v.get(key)
                if not raw:
                    continue
                items = [raw] if isinstance(raw, str) else list(raw)
                for f in items:
                    if f not in series_fields:
                        series_fields.append(f)
            if series_fields:
                if not ser_role:
                    raise ValueError("visual type %r does not support series/color" % (v["type"],))
                ser_projs = []
                seen_refs = set()
                for f in series_fields:
                    sp = _proj(ir, f, True)
                    if "Column" not in sp["field"]:
                        raise ValueError("series/color requires a column, got measure %r" % (f,))
                    if sp["queryRef"] not in seen_refs:
                        seen_refs.add(sp["queryRef"])
                        ser_projs.append(sp)
                if len(ser_projs) > 1:
                    raise ValueError("visual type %r supports at most one series/color column, got %d" % (v["type"], len(ser_projs)))
                if len(vals) > 1:
                    raise ValueError("visual type %r does not support series/color together with multiple values (%d)" % (v["type"], len(vals)))
                proj[ser_role] = {"projections": ser_projs}
            if val_role == cat_role and cat_role in proj:
                proj[cat_role]["projections"] += vals
            elif vals:
                proj[val_role] = {"projections": vals}
            visual = {"visualType": vtype, "query": {"queryState": proj}, "drillFilterOtherVisuals": True}
            if (v["type"] == "line" or v.get("sort") == "category") and v.get("category"):   # months in order, whatever Desktop's default (review finding 5)
                visual["query"]["sortDefinition"] = {"sort": [{"field": proj[cat_role]["projections"][0]["field"], "direction": "Ascending"}],
                                                     "isDefaultSort": True}
            if v.get("image"):   # a table showing an image measure: the picture's size in the grid
                visual["objects"] = {"grid": [{"properties": {
                    "imageHeight": {"expr": {"Literal": {"Value": "%dD" % v["image"][1]}}},
                    "imageWidth": {"expr": {"Literal": {"Value": "%dD" % v["image"][0]}}}}}]}
            if v.get("title"):
                visual["visualContainerObjects"] = {"title": [{"properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "text": {"expr": {"Literal": {"Value": "'%s'" % v["title"].replace("'", "''")}}}}}]}
            files["definition/pages/%s/visuals/%s/visual.json" % (pid, vid)] = {
                "$schema": _SCHEMA + "visualContainer/2.4.0/schema.json", "name": vid,
                "position": {"x": v.get("x", 40 + 620 * (vi % 2)), "y": v.get("y", 40 + 330 * (vi // 2)), "z": vi * 1000,
                             "width": v.get("w", 600), "height": v.get("h", 310), "tabOrder": vi * 1000},
                "visual": visual}
    files["definition/pages/pages.json"] = {"$schema": _SCHEMA + "pagesMetadata/1.0.0/schema.json", "pageOrder": ids,
                                            "activePageName": ids[0]}
    return files


def _proj(ir, ref, is_cat):
    t, c = _find_col(ir, ref)
    if is_cat and c and c.get("value_labels") and not c.get("calc"):
        # show the meaning, not the code: the label column carries the value meanings in Power BI
        prop = caption(c) + " (label)"
        field = {"Column": {"Expression": {"SourceRef": {"Entity": t["name"]}}, "Property": prop}}
        return {"field": field, "queryRef": "%s.%s" % (t["name"], prop), "nativeQueryRef": prop}
    field, prop, ent = _field_ref(ir, ref)
    # No "active" flag: with it on only some projections, Power BI's table visual draws just those (BEAST-Claude 434)
    return {"field": field, "queryRef": "%s.%s" % (ent, prop), "nativeQueryRef": prop}


# ------------------------------------------------------------------------------------------------ Power BI: .bim (TMSL)

def to_bim(ir):
    """A model.bim (TMSL JSON), for Tabular Editor, SSAS/AAS and XMLA tooling. Built from the same pieces as TMDL."""
    _check_pbi_names(ir)   # the same names as TMDL (and the holds table's text is borrowed from it below)
    ir = _with_data_files(_scrub(ir))
    tables = []
    for t in ir["tables"]:
        tj = {"name": t["name"], "columns": [], "partitions": [], "annotations": [
            {"name": "DERPY", "value": json.dumps({"source": t.get("source") or {}, "derpy": t.get("derpy") or {}})}]}
        d = describe(t, "pbi")
        if d:
            tj["description"] = d
        if t.get("hidden"):
            tj["isHidden"] = True
        if t.get("data_category"):
            tj["dataCategory"] = t["data_category"]
        for c in [c for c in visible_columns(ir, t) if exportable(c, "dax")]:
            cj = {"name": caption(c), "dataType": _TMDL_TYPE[c["datatype"]],
                  "summarizeBy": _SUMMARIZE.get(c.get("summarize") or "none", "none")}
            if c.get("calc") and c["calc"].get("dialect") == "dax":
                cj.update({"type": "calculated", "expression": c["calc"]["text"]})
            else:
                cj["sourceColumn"] = c.get("source_column") or c["name"]
            for key, val in (("description", describe(c, "pbi", omitted_names(ir))), ("displayFolder", (c.get("folder") or "").replace("/", "\\")),
                             ("formatString", fmt_to_pbi(c.get("format"))), ("dataCategory", c.get("data_category")),
                             ("sortByColumn", caption(sort_column(ir, t, c)) if sort_column(ir, t, c) else None)):
                if val:
                    cj[key] = val
            if c.get("hidden"):
                cj["isHidden"] = True
            if c.get("is_key"):
                cj["isKey"] = True
            cj["annotations"] = [{"name": "DERPY", "value": json.dumps(_derpy_payload(c))}]
            tj["columns"].append(cj)
        ms = []
        for m in [m for m in visible_measures(ir, t) if exportable(m, "dax")]:
            expr = measure_dax(ir, m)
            mj = {"name": caption(m), "expression": expr}
            for key, val in (("description", describe(m, "pbi", omitted_names(ir))), ("displayFolder", (m.get("folder") or "").replace("/", "\\")),
                             ("formatString", fmt_to_pbi(m.get("format"))), ("dataCategory", m.get("data_category"))):
                if val:
                    mj[key] = val
            if m.get("hidden"):
                mj["isHidden"] = True
            mj["annotations"] = [{"name": "DERPY", "value": json.dumps(_derpy_payload(m, True))}]
            ms.append(mj)
            st = state_measure(ir, t, m)
            if st:
                sj = {"name": st["name"], "expression": st["dax"], "description": st["description"],
                      "annotations": [{"name": "DERPY_State", "value": m["name"]}]}
                if m.get("folder"):
                    sj["displayFolder"] = m["folder"].replace("/", "\\")
                ms.append(sj)
        if ms:
            tj["measures"] = ms
        hs = []
        for h in t.get("hierarchies", []):
            if not hierarchy_left_out(ir, t, h, "dax"):   # C97L-AG-02b: as TMDL and the receipt decide
                hj = {"name": h["name"], "levels": [{"name": caption(column(t, l)), "ordinal": i, "column": caption(column(t, l))}
                                                    for i, l in enumerate(h["levels"])]}
                if h.get("folder"):
                    hj["displayFolder"] = h["folder"].replace("/", "\\")
                hs.append(hj)
        if hs:
            tj["hierarchies"] = hs
        src = t.get("source") or {}
        if src.get("kind") == "calc" and src.get("dax"):
            tj["partitions"].append({"name": t["name"], "mode": "import", "source": {"type": "calculated", "expression": src["dax"]}})
        else:
            tj["partitions"].append({"name": t["name"], "mode": "import", "source": {"type": "m", "expression": _m_source(ir, t).split("\n")}})
        tables.append(tj)
    ht = holds_table(ir)
    if ht:
        files = tmdl_files(ir, for_bim=True)   # reuse the DATATABLE text (the .bim keeps a spaced sourceColumn)
        dax = files["tables/%s.tmdl" % _table_files(ir)[ht["name"]]].split("source =\n", 1)[1]
        dax = "\n".join(x[4:] if x.startswith("\t\t\t\t") else x for x in dax.rstrip().split("\n"))
        cols = ["attr", "code", "reason"] + ht["keys"]
        tables.append({"name": ht["name"], "description": "Held candidates from DERPYBase.", "isHidden": True,
                       "columns": [{"name": c, "dataType": "string", "summarizeBy": "none", "sourceColumn": _dax_col(c)} for c in cols],
                       "partitions": [{"name": ht["name"], "mode": "import", "source": {"type": "calculated", "expression": dax}}]})
    rels = []
    for r in pbi_relationships(ir):
        rj = {"name": r["id"], "fromTable": r["from_table"], "fromColumn": r["from_col"], "toTable": r["to_table"], "toColumn": r["to_col"]}
        if r.get("cross_filter") == "both":
            rj["crossFilteringBehavior"] = "bothDirections"
        if not r.get("active", True):
            rj["isActive"] = False
        if r.get("cardinality") == "one_to_one":
            rj["fromCardinality"] = "one"
        if r.get("cardinality") == "many_to_many":
            rj["toCardinality"] = "many"
        rels.append(rj)
    model = {"culture": "en-US", "defaultPowerBIDataSourceVersion": "powerBI_V3", "tables": tables, "relationships": rels,
             "expressions": ([{"name": "DerpyDataFolder", "kind": "m", "expression": _folder_expression(ir)}]
                             if pbi_data_folder(ir) is not None else []),
             "annotations": [{"name": "DERPY_Export", "value": json.dumps({"by": VERSION, "synthetic": ir.get("synthetic", False),
                                                                          "audience": ir.get("audience"), "origin": ir.get("origin", {})})}]}
    return {"name": ir["name"], "compatibilityLevel": 1601, "model": model}


# ------------------------------------------------------------------------------------------------ Tableau: .tds / .twb

_TAB_TYPE = {"string": "string", "int64": "integer", "double": "real", "decimal": "real", "date": "date",
             "datetime": "datetime", "boolean": "boolean"}
_TAB_AGG_OUT = {"sum": "Sum", "count": "Count", "distinct_count": "CountD", "min": "Min", "max": "Max", "average": "Avg"}


def tableau_measure_name(ir, tname, mname):
    return "Calculation_" + _uid("m", tname, mname).replace("-", "")[:16]


def _alias_key(c, k):
    if c["datatype"] in ("int64", "double", "decimal"):
        return str(k)
    if c["datatype"] == "boolean":
        return "true" if str(k).lower() in ("1", "true", "yes") else "false"
    return '"%s"' % str(k).replace('"', '""')


def _desc(parent, text):
    if not text:
        return
    d = ET.SubElement(parent, "desc")
    ft = ET.SubElement(d, "formatted-text")
    for i, line in enumerate(text.split("\n")):
        head, sep, rest = line.partition(": ")
        if sep and head in ("How to use", "Caveat", "What breaks", "Held", "Unit", "Use with", "Needs") or head.startswith("Don't use with"):
            r = ET.SubElement(ft, "run", {"bold": "true"})
            r.text = head + ": "
            r2 = ET.SubElement(ft, "run")
            r2.text = rest + ("\n" if i < len(text.split("\n")) - 1 else "")
        else:
            r = ET.SubElement(ft, "run")
            r.text = line + ("\n" if i < len(text.split("\n")) - 1 else "")


def tableau_folder(path):
    """Tableau's data pane has one level of folders (the published schema has no nested <folder>): nested paths are
    flattened, which the receipt reports as a presentation fallback."""
    return " / ".join(p for p in path.split("/") if p)


def _rel_name(t):
    src = t.get("source") or {}
    return src.get("tableau_relation") or _own_file(t)


def _data_file(t):
    """The packaged file a table's rows travel in: its own file name when it has one (a relation named fct_claim whose
    rows ship as fct_claim.csv), else the relation name."""
    return (t.get("source") or {}).get("file") or _rel_name(t)


def _relation_attrs(t, cname):
    src = t.get("source") or {}
    if src.get("kind") == "sql" and src.get("sql"):
        return {"connection": cname, "name": t["name"], "type": "text"}
    if src.get("tableau_table"):
        return {"connection": cname, "name": _rel_name(t), "table": src["tableau_table"], "type": "table"}
    f = _own_file(t)
    return {"connection": cname, "name": f, "table": "[%s]" % f.replace(".", "#"), "type": "table"}


def _xml_text(el):
    ET.indent(el, space="  ")
    return "<?xml version='1.0' encoding='utf-8' ?>\n" + ET.tostring(el, encoding="unicode") + "\n"


def is_tree(ir):
    """Tableau's logical layer needs the related tables to form a tree (no cycles, one connected piece)."""
    names = [t["name"] for t in ir["tables"]]
    edges = [(r["from_table"], r["to_table"]) for r in _rels(ir) if r.get("active", True)]
    if len(edges) != len(names) - 1:
        return False
    adj = {n: set() for n in names}
    for a, b2 in edges:
        adj[a].add(b2)
        adj[b2].add(a)
    seen, todo = set(), [names[0]] if names else []
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo += list(adj[n] - seen)
    return len(seen) == len(names)


def tableau_split(ir):
    """One Tableau data source per fact table when the model isn't a tree (Power BI's star with several facts
    sharing dimensions has cycles in Tableau's terms). Each part holds one fact, the dimensions it reaches, its
    measures, and the measures of other parts it doesn't need. A measure that reads two facts is left out of
    every part (blocked: Tableau would need blending).

    Opt-in: ir["tableau_split"] = "multi-fact" (or with_split(ir, "multi-fact")) writes ONE data source holding every
    fact instead, for Tableau 2024.2.1 and later (multi_fact_part)."""
    ir = _with_data_files(ir)   # every part's data files, settled once across the whole model (NB71d)
    if is_tree(ir):
        return [ir]
    if ir.get("tableau_split", "per-fact") == "multi-fact":
        return [multi_fact_part(ir)]
    if ir.get("tableau_split", "per-fact") != "per-fact":
        raise ValueError("tableau_split must be 'per-fact' or 'multi-fact', not %r" % ir.get("tableau_split"))
    facts = [t["name"] for t in ir["tables"] if t["name"] in set(_facts(ir))]
    shown = {_rel_key(r) for r in _rels(ir)}
    parts = []
    for f in facts:
        keep, todo = {f}, [f]
        while todo:
            n = todo.pop()
            for r in _rels(ir):
                if r["from_table"] == n and r.get("active", True) and r["to_table"] not in keep and r["to_table"] not in facts:
                    keep.add(r["to_table"])
                    todo.append(r["to_table"])
        part = json.loads(json.dumps(ir, default=str))
        part["name"] = "%s - %s" % (ir["name"], f)
        part["tables"] = [t for t in part["tables"] if t["name"] in keep]
        part["relationships"] = [r for r in part["relationships"] if r["from_table"] in keep and r["to_table"] in keep
                                 and _rel_key(r) in shown]
        part["_split_of"] = ir["name"]
        for t in part["tables"]:
            t["measures"] = [m for m in t.get("measures", []) if _reads_only(part, m)]
        parts.append(part)
    return parts


TABLEAU_SPLITS = ("per-fact", "multi-fact")


def with_split(ir, split):
    """The IR with a Tableau split mode set, for the writers that call tableau_split() (to_twb, write_twbx, write_tdsx,
    tableau_sheets, tableau_data_files, receipt). 'per-fact' is the default and the shape Desktop has opened since
    2025.1; 'multi-fact' needs Tableau 2024.2.1 or later."""
    if split not in TABLEAU_SPLITS:
        raise ValueError("split must be one of %s, not %r" % (", ".join(TABLEAU_SPLITS), split))
    return dict(ir, tableau_split=split)


def _facts(ir):
    """The base tables: roots of the active many-to-one graph, the tables no active relationship points to (C97R3-03,
    Antigravity: 'any table with an outgoing relationship' made a snowflake's Provider a fact, cutting Clinic off
    Claim, and a model with no relationships had no fact at all and crashed the workbook). A table no relationship
    touches stays out (the receipt names it), unless no table has one: then each table is its own."""
    act = [r for r in _rels(ir) if r.get("active", True)]
    if not act:
        return sorted(t["name"] for t in ir["tables"])
    into, out = {r["to_table"] for r in act}, {r["from_table"] for r in act}
    roots = {t["name"] for t in ir["tables"] if t["name"] in out and t["name"] not in into}
    # a connected piece with no root (a self-join, a cycle) still needs a base table: its first by name (PR130-AG-06,
    # Antigravity: Emp.mgr_id -> Emp.id left no fact, and the workbook raised StopIteration)
    adj = {}
    for r in act:
        adj.setdefault(r["from_table"], set()).add(r["to_table"])
        adj.setdefault(r["to_table"], set()).add(r["from_table"])
    seen = set()
    for n in sorted(adj):
        if n in seen:
            continue
        piece, todo = set(), [n]
        while todo:
            x = todo.pop()
            if x not in piece:
                piece.add(x)
                todo += list(adj[x] - piece)
        seen |= piece
        if not piece & roots:
            roots.add(min(piece))
    return sorted(roots)


def _fact_reach(ir, fact):
    """The tables a fact reaches along active many-to-one relationships, stopping at other facts: in a multi-fact data
    source the facts are base tables, and a base table doesn't relate to another base table."""
    facts = set(_facts(ir))
    keep, todo = {fact}, [fact]
    while todo:
        n = todo.pop()
        for r in _rels(ir):
            if r["from_table"] == n and r.get("active", True) and r["to_table"] not in keep and r["to_table"] not in facts:
                keep.add(r["to_table"])
                todo.append(r["to_table"])
    return keep


def _side_reach(ir, tree):
    return set().union(*[_fact_reach(ir, f) for f in _tree_tables(ir, tree)])


def _tableau_dim_fields(ir, tables):
    """Tableau names of the fields a person could put on a shelf from these tables: every visible, non-calculated
    column that isn't summed by default (a measure field can't sit in an EXCLUDE list)."""
    names, out = tableau_names(ir), []
    for t in ir["tables"]:
        if t["name"] not in tables:
            continue
        for c in visible_columns(ir, t):
            if c.get("calc") or not exportable(c, "tableau"):
                continue
            if c.get("summarize") not in (None, "none") and c["datatype"] in ("int64", "double", "decimal"):
                continue
            out.append(_tab_br(names[(t["name"], c["name"])]))
    return out


MF_TOLERANCE = "0.0000005"   # SUM against the same SUM summed in another order: equal well inside this; one cent apart isn't


def mf_ratio_sides(ir, m):
    """(numerator tree, denominator tree, fields only the numerator's facts reach, fields only the denominator's facts
    reach, tables neither side reaches) for a ratio whose sides read different facts; None otherwise."""
    if not m.get("formula"):
        return None
    try:
        tree = parse_formula(ir, m["formula"])
    except ValueError:
        return None
    if tree["op"] != "ratio":
        return None
    num, den = tree["args"]
    if _tree_tables(ir, num) == _tree_tables(ir, den):
        return None
    rn, rd = _side_reach(ir, num), _side_reach(ir, den)
    neither = sorted(t["name"] for t in ir["tables"] if t["name"] not in rn | rd and not t.get("hidden"))
    return num, den, _tableau_dim_fields(ir, rn - rd), _tableau_dim_fields(ir, rd - rn), neither


def _same_at_grain(agg, fields, zn=False):
    """True in a view that has none of `fields` on a shelf: EXCLUDE of a field that isn't in the view changes nothing,
    and EXCLUDE of one that is gives the total across it, which differs unless the cell holds all of it. zn=True
    reads a side with no rows as 0, so an enrolled member with no claims passes the guard and shows a real 0."""
    if zn:
        return "ABS(ZN(%s) - ZN(MIN({EXCLUDE %s : %s}))) < %s" % (agg, ", ".join(fields), agg, MF_TOLERANCE)
    return "ABS(%s - MIN({EXCLUDE %s : %s})) < %s" % (agg, ", ".join(fields), agg, MF_TOLERANCE)


def mf_calc(ir, m):
    """A cross-fact ratio's Tableau calculation in a multi-fact data source, written inline (a published multi-fact
    data source can't hold nested calculations, Tableau's docs) and guarded:

    - a plain ratio (PMPM, claims per 1,000) is NULL when a field only one side's facts reach is on a shelf. There,
      Tableau repeats the other side's total on every row, so PMPM by Specialty would be paid by specialty over ALL
      member months: Studio's chasm trap, silently. Tableau has no ISFILTERED, so the guard compares each side with
      itself EXCLUDE-ing those fields; the two differ exactly when one of them splits the view.
    - an all-member-denominator measure (den_all) is the plain ratio: the multi-fact repeat IS its denominator
      (member months not split by claim-only fields, still split by shared ones, as REMOVEFILTERS does in DAX). It
      is guarded only against fields the denominator alone reaches (member-month plan), which split it alone.

    Neither guard sees the Filters shelf: a filter on a claim-only field filters claims and not member months, and an
    EXCLUDE can't tell (the receipt says so). Returns None when the measure isn't a cross-fact ratio."""
    sides = mf_ratio_sides(ir, m)
    if not sides:
        return None
    num, den, num_only, den_only, _neither = sides
    a, d = to_tableau_calc(ir, num, inline=True), to_tableau_calc(ir, den, inline=True)
    # ZN on the numerator: where the denominator exists and the numerator has no rows (enrolled members with no
    # claims) the ratio is a real 0, as Studio computes it and the DAX's '+ 0' does; no denominator stays NULL
    if m.get("_tableau"):
        value = _inline_tableau(ir, m["_tableau"])
        value = value.replace("(%s)" % a, "ZN(%s)" % a, 1) if "(%s)" % a in value else value
    else:
        tree = parse_formula(ir, m["formula"])
        value = "(ZN(%s)%s) / (%s)" % (a, " * %s" % _num_text(tree["scale"]) if tree.get("scale") else "", d)
    conds = []
    if num_only and not m.get("den_all"):
        conds.append(_same_at_grain(a, num_only, zn=True))
    if den_only:
        conds.append(_same_at_grain(d, den_only))
    return "IF %s THEN %s END" % (" AND ".join(conds), value) if conds else value


def _inline_tableau(ir, text, depth=0):
    """[Calculation_x] references replaced by the referenced measure's formula, in parentheses."""
    calcs = {}
    for t, mm in _all_measures(ir):
        calcs[_tab_br(tableau_measure_name(ir, t["name"], mm["name"]))] = mm

    def sub(mt):
        mm = calcs.get(mt.group(0))
        if mm is None or depth > 8:
            return mt.group(0)
        inner = mm.get("_tableau") or to_tableau_calc(ir, parse_formula(ir, mm["formula"]), inline=True)
        return "(%s)" % _inline_tableau(ir, inner, depth + 1)
    return re.sub(r"\[Calculation_[0-9a-f]+\]", sub, text)


def multi_fact_part(ir):
    """Every fact and the dimensions they reach as ONE Tableau data source (Tableau 2024.2.1 and later: multi-fact
    relationships, several base tables related through the dimensions they share). The XML is the same shape the
    T1c module (modules/bi-blend, --several-facts) wrote and Tableau Desktop 2026.2 opened on Postgres (Habitat 480);
    here it reads the CSV files. Inactive relationships stay out (Tableau has no inactive state). A cross-fact ratio
    gets mf_calc(); a measure that refers to another is written inline; each cross-fact ratio's description says
    which fields it can be split by."""
    part = json.loads(json.dumps(ir, default=str))
    part.pop("tableau_split", None)
    # the file's relationships (PR130-R2-AG-01, Antigravity: the raw list kept one on restricted keys to a table _facts
    # had dropped, and to_twb raised KeyError 'no table Member')
    part["relationships"] = [r for r in _rels(part) if r.get("active", True)]
    facts = _facts(part)
    keep = set().union(*(_fact_reach(part, f) for f in facts)) if facts else set()
    part["tables"] = [t for t in part["tables"] if t["name"] in keep]
    part["relationships"] = [r for r in part["relationships"] if r["from_table"] in keep and r["to_table"] in keep]
    part["_multi_fact"] = True
    for t in part["tables"]:
        for m in t.get("measures", []):
            calc = mf_calc(part, m)
            if calc is None and m.get("formula"):
                try:
                    tree = parse_formula(part, m["formula"])
                except ValueError:
                    continue
                if m.get("_tableau"):
                    calc = _inline_tableau(part, m["_tableau"])
                elif tree["op"] in ("measure", "ratio"):
                    calc = to_tableau_calc(part, tree, inline=True)
            if calc is not None:
                m["_tableau"] = calc
            sides = mf_ratio_sides(part, m)
            if sides:
                num, den = sides[0], sides[1]
                shared = sorted((_side_reach(part, num) & _side_reach(part, den)) - set(facts))
                d = m.setdefault("derpy", {})
                d["how_to_use"] = []      # advice written for the split model doesn't hold here; the caveat says what does
                note = ("In this Tableau data source it reads %s, so split or filter it only by fields from %s. A field "
                        "from one side only makes it NULL (Tableau would repeat the other side's total). A filter on such a "
                        "field isn't caught: it filters one side and not the other." if not m.get("den_all") else
                        "In this Tableau data source the denominator isn't split by claim-only fields (Tableau repeats it), "
                        "which is what this measure means; it is still split by fields from %s. A member-month-only field "
                        "on a shelf makes it NULL.")
                d["caveats"] = [note % ((" and ".join(sorted(_tree_tables(part, num) | _tree_tables(part, den))), ", ".join(shared) or "none")
                                        if not m.get("den_all") else ", ".join(shared) or "none")] + list(d.get("caveats") or [])
    return part


def _reads_only(part, m):
    if not m.get("formula"):
        return bool((m.get("expression") or {}).get("tableau"))
    try:
        tree = parse_formula(part, m["formula"])
    except ValueError:
        return False
    if m.get("_tableau") is None and "_tableau" in m:
        return False
    return True


def to_tableau_sources(ir, flavor="modern"):
    """{file name: .tds text} for every part of tableau_split(); two parts never share a file name (NB71d)."""
    parts = tableau_split(ir)
    fname = _file_names([p["name"] for p in parts])
    return {fname[p["name"]] + ".tds": to_tds(p, flavor=flavor) for p in parts}



def tableau_order(ir):
    """Tables in the order Desktop saves the relation collection: the root (the first fact, a table with outgoing
    relationships) first, then every other table sorted by relation name, which is also the order of the objects.
    Desktop pairs the non-root relations with the objects by position, not by object-id: with them in model order,
    Calendar, Member and Payer each took another table's fields (BEAST-Claude 447). Desktop's own saves (Habitat 442,
    444) always list the non-root relations sorted."""
    facts = [t for t in ir["tables"] if any(r["from_table"] == t["name"] for r in _rels(ir))]
    root = facts[:1] or ir["tables"][:1]
    return root + sorted([t for t in ir["tables"] if t not in root], key=lambda t: _rel_name(t).lower())


def tableau_names(ir):
    """Field names follow Desktop's own rule, so Desktop re-deriving them from the CSV headers gets the same names:
    in collection order, the first column with a given name keeps it, and a later one becomes 'name (relation)',
    where relation is the relation's name (the file name for a CSV). Habitat 442 layer 3: writing '(Table caption)'
    instead made Desktop look for a field that didn't exist."""
    seen, out, given = set(), {}, {}
    for t in tableau_order(ir):
        vis = {c["name"] for c in visible_columns(ir, t)}
        for c in t["columns"]:
            if c.get("calc") or c["name"] not in vis:
                out[(t["name"], c["name"])] = c["name"]
                continue
            key = (c.get("source_column") or c["name"]).lower()
            out[(t["name"], c["name"])] = (c.get("source_column") or c["name"]) if key not in seen \
                else "%s (%s)" % (c.get("source_column") or c["name"], _rel_name(t))
            seen.add(key)
            given.setdefault(out[(t["name"], c["name"])].casefold(), []).append(("%s.%s" % (t["name"], c["name"]), out[(t["name"], c["name"])]))
    # C97 leftover (Codex, calc-id P2): a measure is written as a calculation field named by its generated
    # ID, and a tableau calculated column by its own name. A physical column with that same name made two fields of
    # one name; the reader then put the measure's settings on the column and lost the measure. Checked with the rest.
    for t in tableau_order(ir):
        for c in visible_columns(ir, t):
            if c.get("calc") and exportable(c, "tableau"):
                given.setdefault(c["name"].casefold(), []).append(("%s.%s (calculated)" % (t["name"], c["name"]), c["name"]))
        for m in visible_measures(ir, t):
            if not (m.get("_tableau") or m.get("formula") or (m.get("expression") or {}).get("tableau")):
                continue   # C97L-AG-04b: tds_element writes no field for it, so its ID can't collide
            nm = tableau_measure_name(ir, t["name"], m["name"])
            given.setdefault(nm.casefold(), []).append(("%s measure [%s]" % (t["name"], caption(m)), nm))
    # PR125-R7 (Codex): a column whose own name is 'entity (member.csv)' and Member's entity, renamed by the
    # rule above, would share one field name, and the relationship would land on whichever Desktop read last. We don't
    # know Desktop's rule for that, so the export is refused with both columns named, never written ambiguous.
    dup = ["%s as %r" % (" and ".join(k for k, _f in v), v[0][1]) for v in given.values() if len(v) > 1]
    if dup:
        raise ValueError("Tableau export refused: two columns would get the same Tableau field name, so a relationship or "
                         "reference to one could land on the other: " + "; ".join(dup))
    return out


TABLEAU_TARGETS = {   # source-build strings copied from files Desktop saved (Habitat 442, 444; a public 2025.1 save)
    "2025.1": "2025.1.10 (20251.25.1121.1650)",
    "2026.1": "2026.1.1 (20261.26.0410.0924)",
    "2026.3": "2026.3.0 (20263.26.1022.1645)"}
TABLEAU_DEFAULT_TARGET = "2025.1"   # the oldest build we have a Desktop-saved reference for (BEAST-Claude 434: target the oldest)
_WB_FEATURES = ["AnimationOnByDefault", "MarkAnimation", "ObjectModelEncapsulateLegacy", "ObjectModelTableType",
                "SchemaViewerObjectModel", "SheetIdentifierTracking", "WindowsPersistSimpleIdentifiers"]
_DS_FEATURES = ["ObjectModelEncapsulateLegacy", "ObjectModelTableType", "SchemaViewerObjectModel"]
_FLAGGED = {"object-graph": "ObjectModelEncapsulateLegacy", "folders-common": "SchemaViewerObjectModel"}
_REMOTE_TYPE = {"string": "129", "int64": "20", "double": "5", "decimal": "5", "date": "133", "datetime": "135", "boolean": "11"}


def _tag(name, flavor):
    """'modern' writes graduated features bare (as Desktop 2025.1 saves); 'flagged' writes them behind their
    feature-flag prefix (as the older samples Tableau 2026.3 ships, which Habitat 442 v2 loaded)."""
    return "_.fcp.%s.true...%s" % (_FLAGGED[name], name) if flavor == "flagged" and name in _FLAGGED else name


def _manifest(parent, features, flavor):
    man = ET.SubElement(parent, "document-format-change-manifest")
    for f in features:
        flagged = flavor == "flagged" and f in _FLAGGED.values()
        ET.SubElement(man, "_.fcp.%s.true...%s" % (f, f) if flagged else f)
    return man


def _csv_columns(ir, t):
    cols = ET.Element("columns", {"character-set": "UTF-8", "header": "yes", "locale": "en_US", "separator": ","})
    for i, c in enumerate([c for c in visible_columns(ir, t) if not c.get("calc")]):
        ET.SubElement(cols, "column", {"datatype": _TAB_TYPE[c["datatype"]], "name": c.get("source_column") or c["name"], "ordinal": str(i)})
    return cols


def _relation(ir, t, cname, with_columns=True):
    rel = ET.Element("relation", _relation_attrs(t, cname))
    if with_columns and rel.get("type") == "table" and not (t.get("source") or {}).get("tableau_table"):
        rel.append(_csv_columns(ir, t))
    return rel


def _calc_type(ir, m):
    """The type Desktop infers for the calculation: integer for counts and sums of integers, real otherwise."""
    if m.get("_tableau") or not m.get("formula"):
        return "real"
    try:
        tree = parse_formula(ir, m["formula"])
    except ValueError:
        return "real"
    while tree["op"] == "measure":
        sub = next(mm for _t, mm in _all_measures(ir) if mm["name"] == tree["measure"])
        if not sub.get("formula"):
            return "real"
        tree = parse_formula(ir, sub["formula"])
    if tree["op"] in ("count_rows", "count_distinct"):
        return "integer"
    if tree["op"] in ("sum", "min", "max") and column(table(ir, tree["table"]), tree["column"])["datatype"] == "int64":
        return "integer"
    return "real"


def hierarchy_left_out(ir, t, h, dialect):
    """Why hierarchy h of table t can't be written for the target ('dax' or 'tableau'), or None. The one rule the
    writers (TMDL, .bim, .tds) and the receipt share (C97L-AG-02, Antigravity: the receipt called a hierarchy native
    while the writer left it out, or wrote it through a column the file didn't carry)."""
    kind = "hierarchy" if dialect == "dax" else "drill path"
    cols = {c["name"]: c for c in t["columns"]}
    vis = {c["name"] for c in visible_columns(ir, t)}
    if not h.get("levels"):
        return "the %s has no levels; left out of the file" % kind
    missing = [l for l in h["levels"] if l not in cols]
    if missing:
        return "level %s is not a column of this table, so the %s is left out of the file" % (", ".join(missing), kind)
    hidden = [l for l in h["levels"] if l not in vis]
    if hidden:
        return "level %s is left out of the file for this audience, so the %s is too" % (", ".join(hidden), kind)
    foreign = [l for l in h["levels"] if not exportable(cols[l], dialect)]
    if foreign:
        return ("level %s is calculated in a language %s can't carry, so it is left out of the file and the %s is too"
                % (", ".join(foreign), "Power BI" if dialect == "dax" else "Tableau", kind))
    calc = [l for l in h["levels"] if cols[l].get("calc")] if dialect == "tableau" else []
    if calc:   # C97L-AG-04c: a calculation isn't owned by a table in a .tds, so the path couldn't be read back here
        return ("level %s is a Tableau calculation, which no table owns in the file, so the drill path couldn't be read "
                "back onto this table; left out of the file" % ", ".join(calc))
    return None


def tableau_drill_paths(ir):
    """The one choice of which hierarchies become Tableau drill paths, shared by the writer and the receipt (C97
    leftover, Codex's shared-level P2: the writer skipped a second path through a field already used while
    the receipt called every hierarchy native). A field sits in one drill path only, so in table order the first
    hierarchy through a field keeps it; a later one is left out. Returns (kept, left_out): kept is [(table, hierarchy)];
    left_out is [(table, hierarchy, why)], each why naming the reason (and the field and the path that kept it)."""
    kept, left_out, used = [], [], {}
    for t in tableau_order(ir):
        for h in t.get("hierarchies", []):
            why = hierarchy_left_out(ir, t, h, "tableau")   # before `used`, so a path left out claims no field (C97L-AG-02)
            clash = [] if why else [l for l in h["levels"] if (t["name"], l) in used]
            if why:
                left_out.append((t["name"], h, why))
            elif clash:   # C97L-AG-04a: each field names the path that kept it
                left_out.append((t["name"], h, "a Tableau field sits in one drill path only, and %s; left out of the file"
                                 % "; ".join("%s is already in drill path %r" % (l, used[(t["name"], l)]) for l in clash)))
            else:
                used.update({(t["name"], l): h["name"] for l in h["levels"]})
                kept.append((t["name"], h))
    return kept, left_out


def tds_element(ir, ds_name=None, flavor="modern"):
    """The <datasource> element shared by .tds, .tdsx and .twb, written in the shape Tableau Desktop saves: the
    relation collection with typed CSV column lists, a <cols> map, capability and column metadata records each naming
    its relation and its object, the object-graph with the same relations, and graduated features declared in the
    manifest (Habitat 441, 442, 444). Logical tables are related with relationships, so a fact never fans out."""
    ir = _with_data_files(ir)
    ir = _scrub(ir)
    names = tableau_names(ir)
    order = tableau_order(ir)
    ds_name = ds_name or "federated." + _uid("ds", ir["name"]).replace("-", "")[:28]
    ds = ET.Element("datasource", {"formatted-name": ds_name, "inline": "true", "source-platform": "win", "version": "18.1",
                                   "caption": ir["name"] + (" [SYNTHETIC]" if ir.get("synthetic") else "")})
    ds.set("xmlns:user", "http://www.tableausoftware.com/xml/user")
    conn = ET.SubElement(ds, "connection", {"class": "federated"})
    nc = ET.SubElement(conn, "named-connections")
    cname = "textscan." + _uid("conn", ir["name"]).replace("-", "")[:28]
    passthrough = (ir.get("origin") or {}).get("tableau_connection")
    if passthrough:   # an imported connection is carried verbatim (credentials are never in a .tds)
        n = ET.fromstring(passthrough)
        nc.append(n)
        cname = n.get("name")
    else:
        first = _data_file(order[0]) if order else ""
        n = ET.SubElement(nc, "named-connection", {"caption": os.path.splitext(first)[0] or "data", "name": cname})
        ET.SubElement(n, "connection", {"class": "textscan", "directory": "Data/derpy", "filename": first, "password": "", "server": ""})
    coll = ET.SubElement(conn, "relation", {"type": "collection"})
    objs = {}
    for t in order:
        objs[t["name"]] = "%s_%s" % (_rel_name(t), _uid("obj", t["name"]).replace("-", "")[:32].upper())
        coll.append(_relation(ir, t, cname))
    cm = ET.SubElement(conn, "cols")
    maps = []
    for t in order:
        for c in visible_columns(ir, t):
            if not c.get("calc"):
                maps.append((_tab_br(names[(t["name"], c["name"])]), "[%s].%s" % (_rel_name(t), _tab_br(c.get("source_column") or c["name"]))))
    for k, v in sorted(maps):
        ET.SubElement(cm, "map", {"key": k, "value": v})
    mr = ET.SubElement(conn, "metadata-records")
    for t in order:
        cap = ET.SubElement(mr, "metadata-record", {"class": "capability"})
        for tag, val in (("remote-name", None), ("remote-type", "0"), ("parent-name", "[%s]" % _rel_name(t)), ("remote-alias", None),
                         ("aggregation", "Count"), ("contains-null", "true")):
            ET.SubElement(cap, tag).text = val
        at = ET.SubElement(cap, "attributes")
        for k, v in (("character-set", "UTF-8"), ("collation", "en_US"), ("field-delimiter", ","), ("header-row", "true"),
                     ("locale", "en_US"), ("single-char", "")):
            ET.SubElement(at, "attribute", {"datatype": "string", "name": k}).text = '"%s"' % v
    for t in order:
        for i, c in enumerate([c for c in visible_columns(ir, t) if not c.get("calc")]):
            rec = ET.SubElement(mr, "metadata-record", {"class": "column"})
            numeric = c["datatype"] in ("int64", "double", "decimal")
            for tag, val in (("remote-name", c.get("source_column") or c["name"]), ("remote-type", _REMOTE_TYPE[c["datatype"]]),
                             ("local-name", _tab_br(names[(t["name"], c["name"])])),("parent-name", "[%s]" % _rel_name(t)),
                             ("remote-alias", c.get("source_column") or c["name"]), ("ordinal", str(i)),
                             ("local-type", _TAB_TYPE[c["datatype"]]),
                             ("aggregation", "Sum" if numeric else "Year" if c["datatype"] in ("date", "datetime") else "Count"),
                             ("contains-null", "true")):
                ET.SubElement(rec, tag).text = val
            if c["datatype"] == "string":
                ET.SubElement(rec, "collation", {"flag": "0", "name": "LEN_RUS"})
            ET.SubElement(rec, "object-id").text = _tab_br(objs[t["name"]])   # C97 (Codex): 'east]].csv'
    ET.SubElement(ds, "aliases", {"enabled": "yes"})
    for t in sorted(order, key=lambda x: _rel_name(x).lower()):
        tc = {"caption": t["name"], "datatype": "table", "name": "[__tableau_internal_object_id__].[%s]" % objs[t["name"]],
              "role": "measure", "type": "quantitative"}
        if t.get("description"):   # carried here, not in <table-description>, which is still behind a flag (review finding 1)
            tc["user:derpy"] = json.dumps({"table_description": t["description"]}, separators=(",", ":"))
        ET.SubElement(ds, "column", tc)
    folders = {}
    for t in order:
        for c in [c for c in visible_columns(ir, t) if exportable(c, "tableau")]:
            nm = names[(t["name"], c["name"])]
            measure_like = c.get("summarize") not in (None, "none") and c["datatype"] in ("int64", "double", "decimal")
            attrs = {"caption": caption(c), "datatype": _TAB_TYPE[c["datatype"]], "name": _tab_br(nm),
                     "role": "measure" if measure_like else "dimension",
                     "type": "quantitative" if measure_like or c["datatype"] in ("date", "datetime") else "nominal"}
            if c["datatype"] in ("date", "datetime") and not measure_like:
                attrs["type"] = "ordinal"
            if measure_like:
                attrs["aggregation"] = _TAB_AGG_OUT.get(c.get("summarize"), "Sum")
            if fmt_to_tableau(c.get("format")):
                attrs["default-format"] = fmt_to_tableau(c["format"])
            if c.get("hidden"):
                attrs["hidden"] = "true"
            pay = _derpy_payload(c)
            if c.get("calc"):   # C97R3-05: a calculated column says whose it is, or import moved it to the first table
                pay.update(_calc_column={"table": t["name"], "name": c["name"], "summarize": c.get("summarize"),
                                         "hidden": bool(c.get("hidden"))})
            attrs["user:derpy"] = json.dumps(pay, separators=(",", ":"))
            col = ET.SubElement(ds, "column", attrs)
            if c.get("calc") and c["calc"].get("dialect") == "tableau":
                ET.SubElement(col, "calculation", {"class": "tableau", "formula": c["calc"]["text"]})
            if c.get("value_labels"):
                al = ET.SubElement(col, "aliases")
                for k, v in c["value_labels"].items():
                    ET.SubElement(al, "alias", {"key": _alias_key(c, k), "value": str(v)})
            _desc(col, describe(c, "tableau", omitted_names(ir)))
            if c.get("folder"):
                folders.setdefault(tableau_folder(c["folder"]), []).append(nm)
        for m in visible_measures(ir, t):
            nm = tableau_measure_name(ir, t["name"], m["name"])
            calc = (m.get("_tableau") or (to_tableau_calc(ir, parse_formula(ir, m["formula"])) if m.get("formula")
                                          else (m.get("expression") or {}).get("tableau")))
            if not calc:
                continue
            attrs = {"caption": caption(m), "datatype": _calc_type(ir, m), "name": _tab_br(nm), "role": "measure", "type": "quantitative"}
            if fmt_to_tableau(m.get("format")):
                attrs["default-format"] = fmt_to_tableau(m["format"])
            if m.get("hidden"):
                attrs["hidden"] = "true"
            attrs["user:derpy"] = json.dumps(_derpy_payload(m, True), separators=(",", ":"))
            col = ET.SubElement(ds, "column", attrs)
            ET.SubElement(col, "calculation", {"class": "tableau", "formula": calc})
            _desc(col, describe(m, "tableau", omitted_names(ir)))
            if m.get("folder"):
                folders.setdefault(tableau_folder(m["folder"]), []).append(nm)
    paths = [(h["name"], [names[(tn, l)] for l in h["levels"]]) for tn, h in tableau_drill_paths(ir)[0]]
    used = {l for _n, levels in paths for l in levels}
    if paths:
        dp = ET.SubElement(ds, "drill-paths")
        for name, levels in paths:
            p = ET.SubElement(dp, "drill-path", {"name": name})
            for l in levels:
                ET.SubElement(p, "field").text = _tab_br(l)
    if folders:
        fc = ET.SubElement(ds, _tag("folders-common", flavor))
        for fname in sorted(folders):
            items = [nm for nm in folders[fname] if nm not in used]   # a drill-path field shows under its drill path
            if items:
                f = ET.SubElement(fc, "folder", {"name": fname})
                for nm in items:
                    ET.SubElement(f, "folder-item", {"name": _tab_br(nm), "type": "field"})
    ET.SubElement(ds, "layout", {"dim-ordering": "alphabetic", "measure-ordering": "alphabetic", "show-structure": "true"})
    og = ET.SubElement(ds, _tag("object-graph", flavor))
    objects = ET.SubElement(og, "objects")
    for t in sorted(order, key=lambda x: _rel_name(x).lower()):
        o = ET.SubElement(objects, "object", {"caption": t["name"], "id": objs[t["name"]]})
        pr = ET.SubElement(o, "properties", {"context": ""})
        pr.append(_relation(ir, t, cname))
    rels = ET.SubElement(og, "relationships")
    for r in visible_relationships(ir):
        if not r.get("active", True):
            continue   # Tableau relationships have no inactive state: reported as blocked in the receipt
        rel = ET.SubElement(rels, "relationship")
        ex = ET.SubElement(rel, "expression", {"op": "="})
        ET.SubElement(ex, "expression", {"op": _tab_br(names[(r["from_table"], r["from_column"])])})
        ET.SubElement(ex, "expression", {"op": _tab_br(names[(r["to_table"], r["to_column"])])})
        ET.SubElement(rel, "first-end-point", {"object-id": objs[r["from_table"]]})
        ET.SubElement(rel, "second-end-point", {"object-id": objs[r["to_table"]]})
    return ds


def to_tds(ir, flavor="modern"):
    ds = tds_element(ir, flavor=flavor)
    man = ET.Element("document-format-change-manifest")
    for f in _manifest(ET.Element("x"), _DS_FEATURES, flavor):
        man.append(f)
    ds.insert(0, man)
    for rel in ds.iter("relation"):
        if rel.get("type") == "text" and rel.text is None:
            src = table(ir, rel.get("name")).get("source") or {}
            rel.text = src.get("sql")
    return _xml_text(ds)


def tableau_sheets(ir, checks):
    """Sheets for the value witness (NW-2 in Tableau, Codex 979): one text table per (measure, 'Table.column') check
    whose measure and grouping both live in the same Tableau data source part."""
    out = []
    for measure, by in checks:
        for part in tableau_split(ir):
            t, m = _find_measure(part, measure)
            bt, bc = _find_col(part, by) if by else (None, None)
            if m and bc and (m.get("formula") or m.get("_tableau")) and _reads_only(part, m):
                out.append({"name": ("%s by %s" % (caption(m), caption(bc)))[:100], "part": part["name"],
                            "measure": (t["name"], m["name"]), "by": (bt["name"], bc["name"])})
                break
    return out


def _instance(col, kind):
    name = _unbr(col.get("name"))
    if kind == "measure":
        return {"column": _tab_br(name), "derivation": "User", "name": _tab_br("usr:%s:qk" % name), "pivot": "key", "type": "quantitative"}
    t = "ordinal" if col.get("type") == "ordinal" else "nominal"
    return {"column": _tab_br(name), "derivation": "None", "name": _tab_br("none:%s:%s" % (name, "ok" if t == "ordinal" else "nk")),
            "pivot": "key", "type": t}


def to_twb(ir, target=None, sheets=None, flavor="modern"):
    """A workbook in the shape Desktop saves (file format 18.1; the product version only in source-build), with the
    data sources inline and one text-table sheet per entry of `sheets` (see tableau_sheets), or one blank sheet."""
    target = target or TABLEAU_DEFAULT_TARGET
    wb = ET.Element("workbook", {"original-version": "18.1", "source-build": TABLEAU_TARGETS.get(target, TABLEAU_TARGETS[TABLEAU_DEFAULT_TARGET]),
                                 "source-platform": "win", "version": "18.1"})
    wb.set("xmlns:user", "http://www.tableausoftware.com/xml/user")
    _manifest(wb, _WB_FEATURES, flavor)
    prefs = ET.SubElement(wb, "preferences")
    ET.SubElement(prefs, "preference", {"name": "ui.encoding.shelf.height", "value": "24"})
    ET.SubElement(prefs, "preference", {"name": "ui.shelf.height", "value": "26"})
    dss = ET.SubElement(wb, "datasources")
    by_part = {}
    for part in tableau_split(ir):
        ds = tds_element(part, flavor=flavor)
        ds.attrib.pop("xmlns:user", None)
        ds.set("name", ds.get("formatted-name"))
        del ds.attrib["formatted-name"]
        ds.attrib.pop("source-platform", None)
        dss.append(ds)
        by_part[part["name"]] = (part, ds)
    sheets = sheets or [{"name": "Sheet 1"}]
    wss = ET.SubElement(wb, "worksheets")
    first_ds = next(iter(by_part.values()))[1]
    for s in sheets:
        part, ds = by_part.get(s.get("part"), (None, first_ds))
        ws = ET.SubElement(wss, "worksheet", {"name": s["name"]})
        tl = ET.SubElement(ws, "table")
        view = ET.SubElement(tl, "view")
        dsr = ET.SubElement(view, "datasources")
        ET.SubElement(dsr, "datasource", {"caption": ds.get("caption"), "name": ds.get("name")})
        rows_expr, text_expr = "", None
        if part is not None:
            names = tableau_names(part)
            dim = next(c for c in ds.findall("column") if c.get("name") == _tab_br(names[s["by"]]))
            mea = next(c for c in ds.findall("column") if c.get("name") == _tab_br(tableau_measure_name(part, *s["measure"])))
            dep = ET.SubElement(view, "datasource-dependencies", {"datasource": ds.get("name")})
            bycol = {c.get("name"): c for c in ds.findall("column")}
            need, todo = [], [dim, mea]
            while todo:   # every column a calculation reads is listed too, as Desktop does (review finding 2)
                col = todo.pop(0)
                if col in need:
                    continue
                need.append(col)
                calc_el = col.find("calculation")
                if calc_el is not None:
                    todo += [bycol[r.group(0)] for r in re.finditer(_TAB_FIELD, calc_el.get("formula") or "") if r.group(0) in bycol]
            for col in need:
                copy = ET.SubElement(dep, "column", {k: v for k, v in col.attrib.items() if not k.startswith("user:") and "}" not in k})
                for child in col:
                    if child.tag in ("calculation", "aliases"):
                        copy.append(child)
            for col, kind in ((dim, "dim"), (mea, "measure")):
                inst = _instance(col, kind)
                ET.SubElement(dep, "column-instance", inst)
                if kind == "dim":
                    rows_expr = "[%s].%s" % (ds.get("name"), inst["name"])
                else:
                    text_expr = "[%s].%s" % (ds.get("name"), inst["name"])
        ET.SubElement(view, "aggregation", {"value": "true"})
        ET.SubElement(tl, "style")
        panes = ET.SubElement(tl, "panes")
        pane = ET.SubElement(panes, "pane", {"selection-relaxation-option": "selection-relaxation-allow"})
        pv = ET.SubElement(pane, "view")
        ET.SubElement(pv, "breakdown", {"value": "auto"})
        ET.SubElement(pane, "mark", {"class": "Automatic"})
        if text_expr:
            enc = ET.SubElement(pane, "encodings")
            ET.SubElement(enc, "text", {"column": text_expr})
        ET.SubElement(tl, "rows").text = rows_expr or None
        ET.SubElement(tl, "cols")
        ET.SubElement(ws, "simple-id", {"uuid": "{%s}" % _uid("ws", ir["name"], s["name"]).upper()})
    win = ET.SubElement(wb, "windows", {"source-height": "30"})
    for i, s in enumerate(sheets):
        w = ET.SubElement(win, "window", dict({"class": "worksheet", "name": s["name"]}, **({"maximized": "true"} if i == 0 else {})))
        cards = ET.SubElement(w, "cards")
        left = ET.SubElement(ET.SubElement(cards, "edge", {"name": "left"}), "strip", {"size": "160"})
        for ct in ("pages", "filters", "marks"):
            ET.SubElement(left, "card", {"type": ct})
        top = ET.SubElement(cards, "edge", {"name": "top"})
        for size, ct in (("2147483647", "columns"), ("2147483647", "rows"), ("31", "title")):
            ET.SubElement(ET.SubElement(top, "strip", {"size": size}), "card", {"type": ct})
        ET.SubElement(w, "simple-id", {"uuid": "{%s}" % _uid("win", ir["name"], s["name"]).upper()})
    return _xml_text(wb)


_ZIP_DATE = (2026, 1, 1, 0, 0, 0)   # a declared entry date, so the same export packs to the same bytes (BEAST-Claude 434, 418)


def _zip_add(z, name, data):
    zi = zipfile.ZipInfo(name, _ZIP_DATE)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o644 << 16
    z.writestr(zi, data)


def _csv_text(ir, t):
    buf = io.StringIO()
    cols = [c for c in visible_columns(ir, t) if not c.get("calc")]
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow([c.get("source_column") or c["name"] for c in cols])
    for r in t["rows"]:
        w.writerow(["" if r.get(c["name"]) is None else r.get(c["name"]) for c in cols])
    return buf.getvalue()


def tableau_data_files(ir):
    """{'Data/derpy/<file>': csv text} for every table with rows, across all parts."""
    out = {}
    for part in tableau_split(ir):
        for t in part["tables"]:
            if t.get("rows") is not None:
                out["Data/derpy/" + _data_file(t)] = _csv_text(part, t)
    return out


def write_tdsx(ir, path, flavor="modern"):
    """Packaged data sources: each .tds plus its CSV files under Data/derpy (the folder the connection names).
    One file per part when the model has to be split for Tableau. Returns the paths written."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    parts = tableau_split(ir)
    fact = {p["name"]: p["name"][len(p["_split_of"]) + 3:] if p.get("_split_of") else p["name"] for p in parts}
    fname = _file_names(list(fact.values()), ext={f: ".tdsx" for f in fact.values()})   # never two parts on one file (NB71d)
    out = []
    for part in parts:
        p = path if len(parts) == 1 else "%s - %s" % (os.path.splitext(path)[0], fname[fact[part["name"]]])
        base = os.path.splitext(os.path.basename(p))[0]
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            _zip_add(z, base + ".tds", to_tds(part, flavor=flavor))
            for name, text in sorted(tableau_data_files(part).items()):
                _zip_add(z, name, text)
        out.append(p)
    return out


def write_twbx(ir, path, target=None, sheets=None, flavor="modern"):
    """A packaged workbook: the .twb plus every CSV under Data/derpy, so it opens with data anywhere."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        _zip_add(z, base + ".twb", to_twb(ir, target=target, sheets=sheets, flavor=flavor))
        for name, text in sorted(tableau_data_files(ir).items()):
            _zip_add(z, name, text)
    return path


# ------------------------------------------------------------------------------------------------ compatibility receipt

def receipt(ir, target):
    """Codex 929: per item, native equivalent / presentation fallback / blocked, before anything is written. The
    receipt is the honest list; it is computed from the IR and the target's known capabilities, not from opening the
    file in the tool (nothing here has been opened in Power BI Desktop or Tableau Desktop)."""
    items = []

    def add(item, status, why):
        items.append({"item": item, "status": status, "why": why})

    pbi = target == "powerbi"
    lvl = AUDIENCE[ir.get("audience", "internal")]
    drill_left_out = [] if pbi else tableau_drill_paths(ir)[1]   # Power BI asks hierarchy_left_out per hierarchy below
    for t in ir["tables"]:
        for c in t["columns"]:
            name = "%s.%s" % (t["name"], c["name"])
            sens = (c.get("derpy") or {}).get("sensitivity") or "internal"
            if AUDIENCE.get(sens, 1) > lvl:
                add(name, "blocked", "needs the %s audience; left out of the file (hiding isn't access control)" % sens)
                continue
            if c.get("folder") and "/" in c["folder"] and not pbi:
                add(name + " folder", "fallback", "Tableau folders are one level: '%s' becomes '%s'" % (c["folder"], tableau_folder(c["folder"])))
            if c.get("value_labels"):
                add(name + " value meanings", "fallback" if pbi else "native",
                    "Power BI has no value aliases: a '(label)' column carries them" if pbi else "Tableau aliases")
            if isinstance(c.get("format"), dict) and ("pbi" if pbi else "tableau") not in c["format"]:
                add(name + " format", "fallback", "format string from the other tool isn't portable; the target's default is used")
            if c.get("format") == "date" and not pbi:
                add(name + " format", "fallback", "date display format left to Tableau's default")
            d = c.get("derpy") or {}
            if d.get("caveats") or d.get("how_to_use") or d.get("pairings"):
                add(name + " context", "fallback", "caveats, how-to-use notes and pairings are written into the description; "
                    "the target shows them as text, not as live cues")
            if c.get("calc") and c["calc"].get("dialect") != ("dax" if pbi else "tableau"):
                add(name, "blocked", "calculated column written in %s; no translation" % c["calc"]["dialect"])
        vis_m = {id(x) for x in visible_measures(ir, t)}
        for m in t.get("measures", []):
            name = "%s.[%s]" % (t["name"], caption(m))
            sens = (m.get("derpy") or {}).get("sensitivity") or "internal"
            if AUDIENCE.get(sens, 1) > lvl:
                add(name, "blocked", "needs the %s audience; left out" % sens)
            elif id(m) not in vis_m:   # PR130-AG-03 (Antigravity): reported native while every file left it out
                add(name, "blocked", "reads a column or measure that needs the %s audience; left out" % effective_sensitivity(ir, m))
            elif m.get("formula"):
                try:
                    tree = parse_formula(ir, m["formula"])
                    add(name, "native", "typed formula compiles to %s" % ("DAX" if pbi else "a Tableau calculation"))
                    if not pbi:
                        for tn in sorted(_count_rows_tables(tree, ir)):
                            key, sure = count_key(ir, table(ir, tn))
                            if key is not None and not sure:
                                add(name + " row count", "fallback", "Tableau counts %s's rows as COUNT(%s), which skips a row where "
                                    "%s is empty: %s has no key column the file carries" % (tn, _tab_br(caption(key)), caption(key), tn))
                    g = chasm_tables(ir, m)
                    if pbi and m.get("den_all"):
                        add(name + " denominator", "native", "all-member denominator: CALCULATE(..., REMOVEFILTERS) on the tables only the "
                            "numerator reaches, as Studio computes it%s" % ("; refused (BLANK) by %s, which split the denominator alone" % ", ".join(g) if g else ""))
                    elif pbi and g:
                        add(name + " chasm guard", "native", "BLANK, and the state measure says refused, when sliced by %s: that reaches only one "
                            "side of the ratio (a chasm trap), as Studio refuses it" % ", ".join(g))
                except ValueError as e:
                    add(name, "blocked", str(e))
            elif (m.get("expression") or {}).get("dax" if pbi else "tableau"):
                if m.get("_unresolved"):
                    add(name, "fallback", "carried verbatim (same tool), but it referred to something missing in the source: %s" % m["_unresolved"])
                else:
                    add(name, "native", "carried verbatim from the source file (same tool)")
            else:
                why = m.get("_unresolved") or m.get("_opaque") or "outside the typed vocabulary"
                add(name, "blocked", "written in %s and not translatable (%s); left out of the file" % ("Tableau" if pbi else "DAX", why))
            if (m.get("derpy") or {}).get("holds"):
                if pbi:
                    st = state_measure(ir, t, m)
                    add(name + " result states", "native" if st else "fallback",
                        "a held-candidates table and a '<measure> state' measure say partial / confirmed zero / no eligible result"
                        if st else "held count written into the description only (no held rows with keys to place them)")
                else:
                    add(name + " result states", "fallback", "Tableau shows NULL vs 0 natively; 'partial' is in the description only")
        vis_c = {c["name"] for c in visible_columns(ir, t)}
        for h in t.get("hierarchies", []):
            why = hierarchy_left_out(ir, t, h, "dax") if pbi else \
                next((w for tn, hh, w in drill_left_out if tn == t["name"] and hh is h), None)
            add("%s hierarchy %s" % (t["name"], h["name"]), "blocked" if why else "native",
                why or ("Power BI hierarchy" if pbi else "Tableau drill path"))
    if not pbi and not is_tree(ir):   # per-fact or multi-fact (PR130-R2-AG-04): whatever the split leaves out is named
        held = {t["name"] for p in tableau_split(ir) for t in p["tables"]}
        for t in ir["tables"]:
            if t["name"] not in held:   # PR130-AG-06 (Antigravity): dropped from every data source with no mention
                add(t["name"], "blocked", "relates to no other table the file carries, so no Tableau data source holds it; "
                    "left out (relate it to a fact, or export it on its own)")
    shown = visible_relationships(ir)
    for r in ir["relationships"]:
        name = "%s.%s -> %s.%s" % (r["from_table"], r["from_column"], r["to_table"], r["to_column"])
        if r not in shown:
            add(name, "blocked", "a key column is above the export audience; left out")
        elif not r.get("active", True) and not pbi:
            add(name, "blocked", "Tableau relationships have no inactive (role-playing) state; left out")
        elif r.get("cross_filter") == "both" and not pbi:
            add(name, "fallback", "Tableau relationships filter both ways by default; the direction setting has no equivalent")
        else:
            add(name, "native", "relationship")
    if not pbi and not is_tree(ir) and ir.get("tableau_split") == "multi-fact":
        _multi_fact_receipt(ir, add)
    elif not pbi and not is_tree(ir):
        parts = tableau_split(ir)
        add("model shape", "fallback", "Tableau relationships must form a tree; the model is split into %d data sources, one per fact: %s"
            % (len(parts), ", ".join(p["name"] for p in parts)))
        kept = {m["name"] for p in parts for t in p["tables"] for m in t.get("measures", [])}
        for t in ir["tables"]:
            for m in t.get("measures", []):
                if m["name"] not in kept and (m.get("formula") or (m.get("expression") or {}).get("tableau")):
                    add("%s.[%s]" % (t["name"], caption(m)), "blocked", "reads more than one fact table, and this plain export writes one "
                        "Tableau data source per fact, so it is left out (no ratio across facts is in the file). It needs the T1c module "
                        "(modules/bi-blend, --several-facts), which puts the facts in one data source (Tableau 2024.2.1 and later); "
                        "the plain export doesn't include that")
    if ir.get("synthetic"):
        add("data", "native", "file is labelled SYNTHETIC in its caption/description and model annotation")
    blocked = {i["item"] for i in items if i["status"] == "blocked"}
    items = [i for i in items if i["status"] == "blocked" or i["item"] not in blocked]
    counts = {s: sum(1 for i in items if i["status"] == s) for s in ("native", "fallback", "blocked")}
    return {"target": target, "by": VERSION, "audience": ir.get("audience"), "synthetic": ir.get("synthetic", False),
            "counts": counts, "items": items,
            "tested": "static checks only: see docs/14-studio-bi-roundtrip.md section 7 for what was and wasn't run",
            # BEAST-Claude 413's evidence ladder: each rung is only claimed once someone has climbed it in the real tool.
            "evidence": [{"rung": r, "status": st} for r, st in (
                ("valid against the vendor's published schema", "checked"),
                ("opens with no dialog", "not yet"),
                ("every page draws correctly, numbers match witness.json", "not yet"),
                ("the published web view draws correctly", "not yet"))]}


def _multi_fact_receipt(ir, add):
    """Receipt lines for split='multi-fact': what the one data source does, what each cross-fact ratio's guard
    catches, and what it can't."""
    part = multi_fact_part(ir)
    facts = _facts(part)
    add("model shape", "fallback", "one Tableau data source with %d base tables (%s) related through the dimensions they "
        "share: multi-fact relationships, Tableau 2024.2.1 or later. Earlier versions can't open it (export with "
        "split='per-fact' for them). Not yet opened in Tableau Desktop from CSV files; the same XML shape opened on "
        "Postgres (modules/bi-blend T1c, Habitat 480)" % (len(facts), ", ".join(facts)))
    for t in part["tables"]:
        for m in t.get("measures", []):
            sides = mf_ratio_sides(part, m)
            if not sides:
                continue
            name = "%s.[%s]" % (t["name"], caption(m))
            num, den, num_only, den_only, neither = sides
            one = sorted((_side_reach(part, num) ^ _side_reach(part, den)) - set(facts))
            if m.get("den_all"):
                add(name + " denominator", "fallback", "all-member denominator from the multi-fact relationships themselves: "
                    "Tableau repeats member months on fields only claims reach (%s and the claim columns), as the DAX "
                    "denominator's REMOVEFILTERS on those columns does, and still splits them by shared fields. A FIXED LOD isn't used: it would ignore the shared "
                    "fields and filters too, and differ from Studio by payer" % ", ".join(t2 for t2 in one if t2 in _side_reach(part, num)))
            else:
                add(name + " chasm guard", "fallback", "NULL when a field from %s or a column of one fact only is on a shelf "
                    "(EXCLUDE comparison; Tableau has no ISFILTERED). Studio refuses the same cells. Unverified in Desktop: "
                    "Tableau's docs say EXCLUDE may be wrongly marked invalid in multi-fact data sources" % (", ".join(one) or "no table"))
            if m.get("den_all"):
                add(name + " filters", "fallback", "a filter on a claim-only field filters paid and not member months, which is "
                    "this measure's meaning; a filter on one of Member month's own columns (%s) splits the denominator alone and no "
                    "calculation can see it" % ", ".join(_unbr(f) for f in den_only))
            else:
                add(name + " filters", "fallback", "a filter on a field only one side reaches filters that side and not the other, "
                    "and no calculation can see it: the description says to filter only by shared fields")
            if neither:
                add(name + " unrelated tables", "fallback", "neither side reaches %s: Tableau repeats the whole ratio on every "
                    "row of it (shown, not refused)" % ", ".join(neither))


# ------------------------------------------------------------------------------------------------ import: Power BI

def import_bim(text, path=None):
    j = json.loads(text) if isinstance(text, str) else text
    m = j.get("model", j)
    ir = new_ir(j.get("name") or (m.get("name") if isinstance(m.get("name"), str) else None) or "Imported model",
                origin={"kind": "bim", "path": path})
    return _import_tom_like(ir, m)


_FROM_TOM_TYPE = {"string": "string", "int64": "int64", "double": "double", "decimal": "decimal", "dateTime": "datetime",
                  "boolean": "boolean", "datetime": "datetime"}


def _annot(o):
    a = o.get("annotations") or []
    if isinstance(a, dict):
        return a
    return {x["name"]: x.get("value") for x in a}


def _tom_format(ir, field, pay, item):
    """Keep the richer token only while its native rendering still matches."""
    native = field.get("formatString") or None
    parsed = fmt_from("pbi", native)
    if pay and "format" in pay:
        try:
            # Compare complete parsed formats so Desktop spelling changes are harmless.
            rendered = fmt_from("pbi", fmt_to_pbi(pay["format"]))
        except (AttributeError, TypeError, ValueError):
            rendered = object()  # malformed hint cannot establish a match
        if rendered != parsed:
            pay.pop("format")
            ir["inventory"]["unresolved"].append({
                "item": item, "why": "DERPY format conflicts with Power BI formatString, kept native format"})
    return parsed


def _import_tom_like(ir, m):
    """Shared by .bim and TMDL (TMDL is parsed into the same dict shape first)."""
    for tj in m.get("tables", []):
        if tj.get("name") == "DERPY Holds":
            continue
        an = _annot(tj)
        d0 = json.loads(an["DERPY"]) if "DERPY" in an else {}
        t = {"name": tj["name"], "description": tj.get("description"), "hidden": bool(tj.get("isHidden")),
             "source": d0.get("source") or _tom_source(tj), "columns": [], "measures": [], "hierarchies": [],
             "derpy": d0.get("derpy") or {}}
        if tj.get("dataCategory"):
            t["data_category"] = tj["dataCategory"]
        if "DERPY" in an and t["description"]:
            t["description"] = _strip_generated(t["description"], d0.get("derpy", {}).get("description"))
        label_cols = {}
        for cj in tj.get("columns", []):
            if cj.get("type") == "rowNumber":
                continue
            ca = _annot(cj)
            if "DERPY_LabelFor" in ca:
                label_cols[cj["name"]] = ca["DERPY_LabelFor"]
                continue
            pay = json.loads(ca["DERPY"]) if "DERPY" in ca else None
            # Power BI writes a calculated table's sourceColumn as [Name]; a column whose own name is '[code]' has
            # sourceColumn == name, so only a sourceColumn that differs from the name is unbracketed (C97-09).
            src_col = cj.get("sourceColumn") or cj["name"]
            if src_col != cj["name"]:
                src_col = _unbracket(src_col)
            c = {"name": src_col if cj.get("type") != "calculated" else cj["name"],
                 "caption": cj["name"], "source_column": cj.get("sourceColumn"),
                 "datatype": _FROM_TOM_TYPE.get(cj.get("dataType", "string"), "string"),
                 "folder": (cj.get("displayFolder") or "").replace("\\", "/") or None,
                 "format": _tom_format(ir, cj, pay, "column %s.%s" % (t["name"], cj["name"])), "hidden": bool(cj.get("isHidden")),
                 "summarize": {v: k for k, v in _SUMMARIZE.items()}.get(cj.get("summarizeBy") or "default", None),
                 "sort_by": cj.get("sortByColumn"), "data_category": cj.get("dataCategory")}
            if cj.get("type") == "calculated" or cj.get("expression"):
                c["calc"] = {"dialect": "dax", "text": _join(cj.get("expression"))}
                c.pop("source_column")
            # A date hint disambiguates Power BI dateTime only. A later native type edit wins.
            if pay and pay.get("datatype") == "date" and cj.get("dataType") in _FROM_TOM_TYPE and c["datatype"] != "datetime":
                pay.pop("datatype")
                ir["inventory"]["unresolved"].append({
                    "item": "column %s.%s" % (t["name"], c["name"]),
                    "why": "DERPY date hint conflicts with Power BI type %s, kept native type" % cj["dataType"]})
            if cj.get("isKey") in (True, "true"):
                c["is_key"] = True
            _restore(c, pay, cj.get("description"))
            if c["caption"] == c["name"]:
                c.pop("caption")
            t["columns"].append(c)
            ir["inventory"]["recognized"].append("column %s.%s" % (t["name"], c["name"]))
        by_cap = {caption(c): c["name"] for c in t["columns"]}
        for c in t["columns"]:
            if c.get("sort_by"):
                c["sort_by"] = by_cap.get(c["sort_by"], c["sort_by"])
        for hj in tj.get("hierarchies", []):
            lv = sorted(hj.get("levels", []), key=lambda l: l.get("ordinal", 0))
            t["hierarchies"].append({"name": hj["name"], "levels": [by_cap.get(l["column"], l["column"]) for l in lv],
                                     "folder": (hj.get("displayFolder") or "").replace("\\", "/") or None})
        t["_measures_raw"] = tj.get("measures", [])
        ir["tables"].append(t)
    for t in ir["tables"]:
        for mj in t.pop("_measures_raw"):
            ma = _annot(mj)
            pay = json.loads(ma["DERPY"]) if "DERPY" in ma else None
            if mj["name"].endswith(" state") and "DERPY_State" in ma:
                continue
            expr = _join(mj.get("expression"))
            ms = {"name": mj["name"], "folder": (mj.get("displayFolder") or "").replace("\\", "/") or None,
                  "format": _tom_format(ir, mj, pay, "measure %s.%s" % (t["name"], mj["name"])), "hidden": bool(mj.get("isHidden")),
                  "expression": {"dax": expr}}
            if mj.get("dataCategory"):
                ms["data_category"] = mj["dataCategory"]
            _restore(ms, pay, mj.get("description"))
            t["measures"].append(ms)
        for ms in t["measures"]:
            if ms.get("formula"):
                continue
            f, why = dax_to_formula(ir, ms["expression"]["dax"])
            if f:
                ms["formula"] = f
                ir["inventory"]["recognized"].append("measure %s.[%s] = %s" % (t["name"], ms["name"], f))
            elif why.startswith("unresolved"):
                ms["_unresolved"] = why
                ir["inventory"]["unresolved"].append({"item": "measure %s.[%s]" % (t["name"], ms["name"]), "why": why,
                                                      "kept": ms["expression"]["dax"]})
            else:
                ms["_opaque"] = why
                ir["inventory"]["opaque"].append({"item": "measure %s.[%s]" % (t["name"], ms["name"]), "why": why,
                                                  "kept": ms["expression"]["dax"]})
    caps = {(t["name"], caption(c)): c["name"] for t in ir["tables"] for c in t["columns"]}
    # PR125-R7 (Codex): Power BI names are case-insensitive, so an endpoint two columns answer to is held as
    # unresolved, never resolved to whichever column came last.
    twins = {}
    for t in ir["tables"]:
        for c in t["columns"]:
            twins[(t["name"], caption(c).casefold())] = twins.get((t["name"], caption(c).casefold()), 0) + 1
    for rj in m.get("relationships", []):
        if rj.get("fromTable") == "DERPY Holds":
            continue
        ft, fc, tt, tc = rj["fromTable"], rj["fromColumn"], rj["toTable"], rj["toColumn"]
        if twins.get((ft, fc.casefold()), 0) > 1 or twins.get((tt, tc.casefold()), 0) > 1:
            ir["inventory"]["unresolved"].append({"item": "relationship %s.%s -> %s.%s" % (ft, fc, tt, tc),
                                                  "why": "more than one column has that name; the relationship is not guessed"})
            continue
        if (ft, fc) not in caps or (tt, tc) not in caps:
            ir["inventory"]["unresolved"].append({"item": "relationship %s.%s -> %s.%s" % (ft, fc, tt, tc), "why": "column not found"})
            continue
        card = "many_to_one"
        if rj.get("fromCardinality") == "one":
            card = "one_to_one"
        if rj.get("toCardinality") == "many":
            card = "many_to_many"
        ir["relationships"].append({"from_table": ft, "from_column": caps[(ft, fc)], "to_table": tt, "to_column": caps[(tt, tc)],
                                    "cardinality": card, "active": rj.get("isActive", True) not in (False, "false"),
                                    "cross_filter": "both" if rj.get("crossFilteringBehavior") == "bothDirections" else "single"})
    an = _annot(m)
    if "DERPY_Export" in an:
        meta = json.loads(an["DERPY_Export"])
        ir["synthetic"] = bool(meta.get("synthetic"))
        ir["audience"] = meta.get("audience") or ir["audience"]
    _restore_holds(ir, m)
    return ir


def _datatable(dax):
    """The column names and rows of a DATATABLE(...) of strings, read token by token (C97R2-10, Antigravity): a regex over
    {...} dropped any row whose text held a brace, and a header read up to the next quote split one holding a quote."""
    cols, rows, depth, row = [], [], 0, None
    for m in re.finditer(r'"((?:[^"]|"")*)"|([{}])|([A-Za-z_]+)', dax):
        if m.group(2) == "{":
            depth += 1
            row = [] if depth == 2 else row
        elif m.group(2) == "}":
            if depth == 2 and row is not None:
                rows.append(row)
                row = None
            depth -= 1
        elif m.group(1) is not None:
            v = m.group(1).replace('""', '"')
            if depth == 0:
                cols.append(v)
            elif depth == 2 and row is not None:
                row.append(v)
    return cols, rows


def _restore_holds(ir, m):
    for tj in m.get("tables", []):
        if tj.get("name") != "DERPY Holds":
            continue
        for p in tj.get("partitions", []):
            src = p.get("source") or {}
            cols, rows = _datatable(_join(src.get("expression")))
            for vals in rows:
                if len(vals) != len(cols):
                    continue
                row = dict(zip(cols, vals))
                ir["holds"].append({"attr": row.pop("attr"), "code": row.pop("code"), "reason": row.pop("reason"),
                                    "keys": {k: v for k, v in row.items()}})


def _join(e):
    if isinstance(e, list):
        return "\n".join(e)
    return e or ""


def _tom_source(tj):
    for p in tj.get("partitions", []):
        s = p.get("source") or {}
        if s.get("type") == "calculated":
            return {"kind": "calc", "dax": _join(s.get("expression"))}
        if s.get("type") == "m":
            return {"kind": "m", "m": _join(s.get("expression"))}
        if s.get("query"):
            return {"kind": "sql", "sql": _join(s.get("query"))}
    return {"kind": "unknown"}


def _strip_generated(text, original):
    return original if original is not None else text


def _restore(o, pay, desc):
    """Prefer the structured DERPY payload (lossless) over the generated description text."""
    if pay:
        o["description"] = pay.pop("description", None)
        if "value_labels" in pay:
            o["value_labels"] = pay.pop("value_labels")
        if "formula" in pay:
            o["formula"] = pay.pop("formula")
        pay.pop("folder", None)
        if "datatype" in pay:
            o["datatype"] = pay.pop("datatype")
        if "format" in pay:
            o["format"] = pay.pop("format")
        if "id" in pay:
            o["caption"], o["name"] = o["name"], pay.pop("id")
        o["derpy"] = pay
    else:
        o["description"] = desc


# ---- TMDL parser (the subset Power BI writes for tables, columns, measures, hierarchies, partitions, relationships)

def _tmdl_name(s):
    s = s.strip()
    if s.startswith("'"):
        i, out = 1, ""
        while i < len(s):
            if s[i] == "'" and s[i + 1:i + 2] == "'":
                out += "'"
                i += 2
            elif s[i] == "'":
                return out, s[i + 1:]
            else:
                out += s[i]
                i += 1
        return out, ""
    m = re.match(r"^([^\s=:]+)(.*)$", s)
    return (m.group(1), m.group(2)) if m else (s, "")


def parse_tmdl_folder(folder):
    texts = []
    for root, _dirs, files in os.walk(folder):
        for f in sorted(files):
            if f.endswith(".tmdl"):
                texts.append(Path(os.path.join(root, f)).read_text(encoding="utf-8-sig"))
    return parse_tmdl("\n".join(texts))


_TMDL_BOOL_FLAGS = frozenset({
    "isHidden", "isPrivate", "isKey", "isNullable", "isUnique",
    "isNameInferred", "isDataTypeInferred", "isAvailableInMdx",
    "isDefaultLabel", "isDefaultImage", "isSimpleMeasure",
    "keepUniqueRows", "showAsVariationsOnly", "isActive",
    "relyOnReferentialIntegrity", "isDefault",
})


def _dax_scan(text):
    """Scan DAX text outside quoted strings, bracketed identifiers, and comments; return (has_open_context, stripped_code)."""
    par = brc = 0
    in_brk = False
    in_block = False
    out = []
    i, n = 0, len(text)
    quote = None
    while i < n:
        ch = text[i]
        if quote:
            if ch == quote:
                if i + 1 < n and text[i + 1] == quote:
                    i += 2
                    continue
                out.append(ch)
                quote = None
            i += 1
            continue
        if in_brk:
            if ch == "]":
                if i + 1 < n and text[i + 1] == "]":
                    i += 2
                    continue
                out.append(ch)
                in_brk = False
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "[":
            in_brk = True
            out.append(ch)
            i += 1
            continue
        if (ch == "/" and i + 1 < n and text[i + 1] == "/") or (ch == "-" and i + 1 < n and text[i + 1] == "-"):
            nl = text.find("\n", i + 2)
            if nl < 0:
                break
            out.append("\n")
            i = nl + 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            out.append(" ")
            if end < 0:
                in_block = True
                break
            i = end + 2
            continue
        if ch == "(":
            par += 1
        elif ch == ")" and par > 0:
            par -= 1
        elif ch == "{":
            brc += 1
        elif ch == "}" and brc > 0:
            brc -= 1
        out.append(ch)
        i += 1
    return (par > 0 or in_brk or brc > 0 or in_block or quote is not None), "".join(out)


def _tmdl_bare_flag_continues_dax(expr_so_far):
    """True when a bare TMDL boolean flag word at depth d+1 continues an incomplete DAX expression
    (unclosed parens/brackets/braces/comments/strings, immediately after RETURN, or after a trailing
    DAX operator) rather than starting a TMDL property."""
    if not expr_so_far:
        return False
    open_ctx, cleaned = _dax_scan(expr_so_far)
    if open_ctx:
        return True
    tail = cleaned.rstrip()
    if re.search(r"\bRETURN\s*$", tail, re.I):
        return True
    if re.search(r"(?:&&|\|\||[+\-*/^&=<>!,]|\b(?:IN|NOT))\s*$", tail, re.I):
        return True
    return False


def _tmdl_is_prop_line(ld, ll, d, obj_kinds, expr_so_far=""):
    if ld != d + 1:
        return False
    if ll.startswith("///"):
        return True
    if ll.partition(" ")[0] in obj_kinds and not ll.startswith(ll.partition(" ")[0] + ":"):
        return True
    if re.match(r"^[A-Za-z][A-Za-z0-9_]*:(?!=)", ll):
        return True
    m = re.match(r"^([A-Za-z][A-Za-z0-9_]*)[ \t]*$", ll)
    if not (m and m.group(1) in _TMDL_BOOL_FLAGS):
        return False
    return not _tmdl_bare_flag_continues_dax(expr_so_far)


def parse_tmdl(text):
    """Parse TMDL text into the TOM-like dict import_bim() reads. Indentation is tabs (or 4 spaces) per level."""
    lines = text.replace("\r\n", "\n").split("\n")

    def depth(l):
        n = 0
        while l.startswith("\t") or l.startswith("    "):
            l = l[1:] if l.startswith("\t") else l[4:]
            n += 1
        return n, l

    model = {"tables": [], "relationships": [], "annotations": []}
    db_name = None
    stack = []   # (depth, kind, obj)
    pending_desc = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        if not raw.strip():
            i += 1
            continue
        d, l = depth(raw)
        if l.startswith("///"):
            pending_desc.append(l[3:].lstrip(" ") if l[3:4] == " " else l[3:])
            i += 1
            continue
        while stack and stack[-1][0] >= d:
            stack.pop()
        parent = stack[-1] if stack else None
        word, _, rest = l.partition(" ")
        obj_kinds = ("table", "column", "measure", "hierarchy", "level", "partition", "relationship", "database", "model",
                     "expression", "role", "culture", "perspective", "annotation", "changedProperty", "ref", "calculationGroup",
                     "calculationItem", "dataAccessOptions", "queryGroup", "variation")
        if word in obj_kinds and not l.startswith(word + ":"):
            name, after = _tmdl_name(rest) if rest else ("", "")
            expr = None
            m = re.match(r"^\s*=\s*(.*)$", after)
            if m:
                expr = m.group(1)
                if expr.strip() in ("", "```"):
                    expr, i = _read_block(lines, i + 1, d, fenced=expr.strip() == "```")
                    i -= 1
                elif word in ("measure", "column", "expression", "calculationItem"):
                    # C118-F01: multi-line DAX starting on the '=' line (incl. bare DAX words like RETURN/Total
                    # and blank lines inside the expression, while stopping at genuine TMDL properties/flags).
                    k_next = i + 1
                    while k_next < len(lines) and not lines[k_next].strip():
                        k_next += 1
                    if k_next < len(lines):
                        nd, nl = depth(lines[k_next])
                        starts_cont = (
                            nd >= d + 2
                            or (nd == d + 1 and not _tmdl_is_prop_line(nd, nl, d, obj_kinds, expr))
                            or (nd == d and nl[0] in ")]}" and nl.partition(" ")[0] not in obj_kinds)
                        )
                        if starts_cont:
                            cont = [expr]
                            j = i + 1
                            while j < len(lines):
                                if not lines[j].strip():
                                    cont.append(lines[j])
                                    j += 1
                                    continue
                                ld, ll = depth(lines[j])
                                if ld >= d + 2:
                                    cont.append(lines[j])
                                    j += 1
                                    continue
                                if ld == d + 1 and not _tmdl_is_prop_line(ld, ll, d, obj_kinds, "\n".join(cont)):
                                    cont.append(lines[j])
                                    j += 1
                                    continue
                                if ld == d and ll[0] in ")]}" and ll.partition(" ")[0] not in obj_kinds:
                                    cont.append(lines[j])
                                    j += 1
                                    continue
                                break
                            while cont and not cont[-1].strip():
                                cont.pop()
                                j -= 1
                            expr = "\n".join([cont[0].strip()] + _dedent(cont[1:]).split("\n")) if len(cont) > 1 else cont[0].strip()
                            i = j - 1
            o = {"name": name}
            if pending_desc:
                o["description"] = "\n".join(pending_desc)
            pending_desc = []
            if word == "database":
                db_name = name
            elif word == "table":
                model["tables"].append(o)
            elif word == "column" and parent and parent[1] == "table":
                if expr is not None:
                    o["type"], o["expression"] = "calculated", expr
                parent[2].setdefault("columns", []).append(o)
            elif word == "measure" and parent and parent[1] == "table":
                o["expression"] = expr or ""
                parent[2].setdefault("measures", []).append(o)
            elif word == "hierarchy" and parent and parent[1] == "table":
                o["levels"] = []
                parent[2].setdefault("hierarchies", []).append(o)
            elif word == "level" and parent and parent[1] == "hierarchy":
                o["ordinal"] = len(parent[2]["levels"])
                parent[2]["levels"].append(o)
            elif word == "partition" and parent and parent[1] == "table":
                o["source"] = {"type": (expr or "m").strip()}
                parent[2].setdefault("partitions", []).append(o)
            elif word == "relationship":
                model["relationships"].append(o)
            elif word == "annotation":
                tgt = parent[2] if parent else model
                tgt.setdefault("annotations", []).append({"name": name, "value": (expr or "").strip()})
            elif word == "model":
                o = model
            stack.append((d, word, o))
            i += 1
            continue
        # a property line of the current object
        if parent:
            key, sep, val = l.partition(":")
            em = re.match(r"^(\w+)\s*=\s*(.*)$", l)
            if em and (not sep or len(em.group(1)) < len(key)):
                key, sep, val = em.group(1), "=", em.group(2).strip()
            if not sep:
                key, val = l.strip(), True       # flag property, e.g. isHidden
            else:
                val = val.strip()
            key = key.strip()
            o = parent[2]
            if key == "source" and parent[1] == "partition":
                if not val or val == "```":
                    block, i = _read_block(lines, i + 1, d, fenced=val == "```")
                    o["source"]["expression"] = block
                else:
                    # C118-F01: same-line `source = let` followed by deeper M lines (and `in` at depth d)
                    cont = [val]
                    j = i + 1
                    while j < len(lines):
                        if not lines[j].strip():
                            cont.append(lines[j])
                            j += 1
                            continue
                        ld, ll = depth(lines[j])
                        if ld > d or (ld == d and ll.strip() == "in"):
                            cont.append(lines[j])
                            j += 1
                            continue
                        break
                    while cont and not cont[-1].strip():
                        cont.pop()
                        j -= 1
                    o["source"]["expression"] = "\n".join([cont[0]] + _dedent(cont[1:]).split("\n")) if len(cont) > 1 else cont[0]
                    i = j
                continue
            if key in ("expression",) and val in ("", "```"):
                block, i = _read_block(lines, i + 1, d, fenced=val == "```")
                o[key] = block
                continue
            if parent[1] == "relationship" and key in ("fromColumn", "toColumn"):
                tname, after = _tmdl_name(val)
                if not val.startswith("'") and "." in tname:
                    tname, after = tname.split(".", 1)[0], "." + val.split(".", 1)[1]
                cname, _ = _tmdl_name(after.lstrip("."))
                o["fromTable" if key == "fromColumn" else "toTable"] = tname
                o[key] = cname
            elif parent[1] == "level" and key == "column":
                o["column"] = _tmdl_name(val)[0]
            elif key == "sortByColumn":
                o[key] = _tmdl_name(val)[0]
            elif key == "isActive":
                o[key] = val not in ("false", False)
            else:
                o[key] = val
        i += 1
    return {"name": db_name, "model": model}


def _read_block(lines, i, d, fenced=False):
    out = []
    while i < len(lines):
        l = lines[i]
        if fenced:
            if l.strip() == "```":
                return _dedent(out), i + 1
            out.append(l)
            i += 1
            continue
        if l.strip() and not l.startswith("\t" * (d + 2)) and not l.startswith("    " * (d + 2)):
            break   # TMDL indents a multi-line expression two levels past the line that opens it
        out.append(l)
        i += 1
    while out and not out[-1].strip():
        out.pop()
    return _dedent(out), i


def _dedent(ls):
    ls = [l.replace("    ", "\t") if l.startswith("    ") else l for l in ls]
    nz = [len(l) - len(l.lstrip("\t")) for l in ls if l.strip()]
    k = min(nz) if nz else 0
    return "\n".join(l[k:] for l in ls)


def import_tmdl(folder):
    j = parse_tmdl_folder(folder)
    ir = new_ir(j.get("name") or os.path.basename(os.path.normpath(folder)), origin={"kind": "tmdl", "path": folder})
    return _import_tom_like(ir, j["model"])


# ------------------------------------------------------------------------------------------------ import: Tableau

_FROM_TAB = {"string": "string", "integer": "int64", "real": "double", "date": "date", "datetime": "datetime", "boolean": "boolean"}


def _unbr(s):
    """_tab_br's inverse: '[a]]b]' -> 'a]b'. A compound '[x].[y]', or a file an older DERPY wrote with ']' left
    single ('[paid [USD]]'), keeps the old reading: the outer brackets dropped, nothing else (C97-12)."""
    if not (s and s.startswith("[") and s.endswith("]")):
        return s
    inner = s[1:-1]
    return inner if "]" in inner.replace("]]", "") else inner.replace("]]", "]")


def _unflag(root):
    """Desktop writes features still behind a flag as '_.fcp.<Feature>.true...<tag>' (and a legacy twin as
    '.false...'). Read the true form as the plain tag and drop the legacy twin."""
    for parent in list(root.iter()):
        for el in list(parent):
            if el.tag.startswith("_.fcp."):
                if ".true..." in el.tag:
                    el.tag = el.tag.split("...", 1)[1]
                else:
                    parent.remove(el)
    return root


def _tableau_format(ir, col, pay, name):
    native = col.get("default-format") or None
    if pay and "format" in pay:
        try:
            rendered = fmt_to_tableau(pay["format"])
        except (AttributeError, TypeError, ValueError):
            rendered = object()
        # A date hint has no Tableau rendering. Keep it when the attribute is absent.
        if rendered != native:
            pay.pop("format")
            ir["inventory"]["unresolved"].append({
                "item": "column [%s]" % name,
                "why": "DERPY format conflicts with Tableau default-format, kept native format"})
    return fmt_from("tableau", native)


def import_tableau(path_or_text, path=None):
    """Read a .tds, .twb or .tdsx. A workbook may hold several data sources: each is imported; the first that isn't
    Parameters is the model (others go into the inventory)."""
    if isinstance(path_or_text, str) and os.path.exists(path_or_text):
        path = path_or_text
        if path.endswith((".tdsx", ".twbx")):
            with zipfile.ZipFile(path) as z:
                inner = [n for n in z.namelist() if n.endswith((".tds", ".twb"))][0]
                text = z.read(inner).decode("utf-8")
        else:
            text = Path(path).read_text(encoding="utf-8")
    else:
        text = path_or_text
    root = _unflag(ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text))
    sources = [root] if root.tag == "datasource" else [d for d in root.iter("datasource") if d.find("connection") is not None]
    sources = [s for s in sources if s.get("name") != "Parameters"]
    ds = sources[0]
    name = ds.get("caption") or ds.get("formatted-name") or ds.get("name") or "Tableau data source"
    ir = new_ir(name.replace(" [SYNTHETIC]", ""), origin={"kind": "tableau", "path": path})
    ir["synthetic"] = name.endswith("[SYNTHETIC]")
    for extra in sources[1:]:
        ir["inventory"]["opaque"].append({"item": "data source %s" % (extra.get("caption") or extra.get("name")),
                                          "why": "a workbook's second data source isn't merged; import it on its own"})
    conn = ds.find("connection")
    nc = conn.find("named-connections/named-connection") if conn is not None else None
    if nc is not None:
        safe = ET.fromstring(ET.tostring(nc))
        for c in safe.iter("connection"):
            for secret in ("password", "username", "oauth-config-id"):
                if secret in c.attrib:
                    c.set(secret, "")
        ir["origin"]["tableau_connection"] = ET.tostring(safe, encoding="unicode")
    # logical tables: object-graph objects, else the relation tree's leaves
    objects = {}
    og = ds.find("object-graph")
    if og is not None:
        for o in og.findall("objects/object"):
            rel = o.find("properties/relation")
            objects[o.get("id")] = {"caption": o.get("caption"), "rel": rel,
                                    "desc": "".join(r.text or "" for r in o.iter("run")) or None}
    tables, by_parent = {}, {}
    if conn is not None:
        rels = [r for r in conn.iter("relation") if r.get("type") in ("table", "text")]
        for r in rels:
            by_parent["[%s]" % r.get("name")] = r
    for oid, o in objects.items():
        r = o["rel"]
        t = {"name": o["caption"], "description": o["desc"], "columns": [], "measures": [], "hierarchies": [],
             "source": _tab_source(r)}
        tables[oid] = t
        ir["tables"].append(t)
    names, twin_locals, seen_locals = {}, set(), set()   # PR125-R7: a field name two records carry is never a join's end
    local_types = {}
    mr = conn.findall("metadata-records/metadata-record") if conn is not None else []
    for rec in mr:
        if rec.get("class") != "column":
            continue
        g = lambda tag: (rec.find(tag).text if rec.find(tag) is not None else None)
        # C97 (Codex): an object named 'east]].csv' went out as '[east]].csv_X]', decoded to 'east].csv_X',
        # missed the graph and became a third table. Read the decoded ID, and the literal interior (files written
        # before ']' was doubled); when both name different objects, the record is held, not guessed.
        raw_oid = g("object-id") or ""
        cands = {x for x in (_unbr(raw_oid), raw_oid[1:-1] if raw_oid.startswith("[") and raw_oid.endswith("]") else None)
                 if x is not None and x in objects}
        if len(cands) > 1:
            ir["inventory"]["unresolved"].append({"item": "column %s" % (g("local-name") or g("remote-name")),
                                                  "why": "its object-id names two objects; the column is not guessed"})
            continue
        oid = cands.pop() if cands else _unbr(raw_oid)
        parent = g("parent-name")
        t = tables.get(oid)
        if t is None:
            tname = _unbr(parent or "") or "Table"
            t = next((x for x in ir["tables"] if x["name"] == tname), None)
            if t is None:
                t = {"name": tname, "columns": [], "measures": [], "hierarchies": [], "source": _tab_source(by_parent.get(parent))}
                ir["tables"].append(t)
                tables[tname] = t
        local = _unbr(g("local-name"))
        local_types[local] = g("local-type")
        c = {"name": g("remote-name") or local, "source_column": g("remote-name"),
             "datatype": _FROM_TAB.get(local_types[local], "string")}
        t["columns"].append(c)
        if local.casefold() in seen_locals:   # PR125-R9-AG-01 (antigravity): casefold, as the export and BIM import do
            twin_locals.add(local.casefold())
        seen_locals.add(local.casefold())
        names[local] = (t["name"], c["name"])
        ir["inventory"]["recognized"].append("column %s.%s" % (t["name"], c["name"]))
    if not ir["tables"]:
        ir["tables"].append({"name": name, "columns": [], "measures": [], "hierarchies": [], "source": {"kind": "unknown"}})
    calcs = []
    # C97 leftover (Codex, calc-id P2): two <column> fields of one name (a physical column and a calculation
    # whose generated ID it matches) put the calculation's settings on the column, lost the measure and crashed the
    # folder step. Both are held before either's settings apply; the name is dropped, so nothing refers to it by guess.
    # C97L-AG-01 (Antigravity): Desktop writes no <column> for a physical column nobody edited, only its metadata
    # record, so a calculation of that name is a twin too. C97L-AG-03: names are compared casefolded, as the export and
    # the metadata-record twins are, and a <column> without a name is held on its own, never compared.
    fields = [col for col in ds.findall("column") if col.get("datatype") != "table"]
    spelled, twin_fields = {}, set()
    for col in fields:
        if col.get("name"):
            spelled.setdefault(_unbr(col.get("name")).casefold(), []).append(_unbr(col.get("name")))
    for col in fields:
        if col.get("name") and col.find("calculation") is not None:
            key = _unbr(col.get("name")).casefold()
            local = [k for k in names if k.casefold() == key]
            if local:   # a calculation and a physical column (with or without its own <column>)
                twin_fields.add(key)
                spelled[key] += local
    twin_fields |= {key for key, v in spelled.items() if len(v) > 1}
    for key in sorted(twin_fields):
        for k in [k for k in names if k.casefold() == key]:
            names.pop(k)
        ir["inventory"]["unresolved"].append({"item": "field [%s]" % " / ".join(sorted(set(spelled[key]))),
                                              "why": "two fields in the file share this name (a column and a calculation, or "
                                              "two of either; case doesn't count); neither one's settings are applied and "
                                              "references to it are not guessed"})
    pay_folder = {}   # the folder each column's DERPY payload remembers (C97R3-05: _restore dropped it)
    for col in ds.findall("column"):
        if not col.get("name"):
            ir["inventory"]["unresolved"].append({"item": "column without a name", "why": "a <column> in the file has no "
                                                  "name, so nothing can refer to it; left out"})
            continue
        nm = _unbr(col.get("name"))
        if nm.casefold() in twin_fields:
            continue
        pay = json.loads(col.get("{http://www.tableausoftware.com/xml/user}derpy")) if col.get("{http://www.tableausoftware.com/xml/user}derpy") else None
        desc = "".join(r.text or "" for r in col.iter("run")) if col.find("desc") is not None else None
        calc = col.find("calculation")
        if col.get("datatype") == "table":   # Desktop's per-object '[__tableau_internal_object_id__]' fields
            oid = nm.split("].[", 1)[-1] if "].[" in nm else nm
            if pay and pay.get("table_description") and oid in tables:
                tables[oid]["description"] = pay["table_description"]
            continue
        if nm in names:
            t = next(x for x in ir["tables"] if x["name"] == names[nm][0])
            c = column(t, names[nm][1])
            c["caption"] = col.get("caption") or None
            if col.get("role") == "measure":
                c["summarize"] = {v.lower(): k for k, v in _TAB_AGG_OUT.items()}.get((col.get("aggregation") or "sum").lower(), "sum")
            else:
                c["summarize"] = "none"
            c["format"] = _tableau_format(ir, col, pay, nm)
            c["hidden"] = col.get("hidden") == "true"
            al = col.find("aliases")
            if al is not None:
                c["value_labels"] = {_alias_key_read(a.get("key")): a.get("value") for a in al.findall("alias")}
            # Desktop can override the source metadata on the field itself.
            native = local_types[nm]
            declared = col.get("datatype")
            if declared in _FROM_TAB:
                if native in _FROM_TAB and native != declared:
                    ir["inventory"]["unresolved"].append({
                        "item": "column %s.%s" % (t["name"], c["name"]),
                        "why": "Tableau column datatype %s conflicts with local-type %s, kept column datatype"
                               % (declared, native)})
                native = declared
                c["datatype"] = _FROM_TAB[native]
            if pay and pay.get("datatype") == "date" and native in _FROM_TAB and c["datatype"] != "date":
                pay.pop("datatype")
                ir["inventory"]["unresolved"].append({
                    "item": "column %s.%s" % (t["name"], c["name"]),
                    "why": "DERPY date hint conflicts with Tableau type %s, kept native type" % native})
            if (pay or {}).get("folder"):
                pay_folder[(t["name"], c["name"])] = pay["folder"]
            _restore(c, pay, desc)
            if not c.get("caption") or c["caption"] == c["name"]:
                c.pop("caption", None)
        elif calc is not None and calc.get("formula") is not None:
            calcs.append((col, nm, pay, desc, calc.get("formula")))
        elif nm.startswith(":") or nm in ("Number of Records",):
            continue
        else:
            ir["inventory"]["unresolved"].append({"item": "column [%s]" % nm, "why": "declared but not in the metadata records"})
    home = ir["tables"][0]
    for col, nm, pay, desc, formula in calcs:
        own = (pay or {}).pop("_calc_column", None)
        if own and isinstance(own, dict) and any(x["name"] == own.get("table") for x in ir["tables"]):
            # a calculated column goes back to its own table as a column, with its metadata (C97R3-05, Antigravity: a
            # numeric one came back as a measure on the first table, a dimension one lost folder, hidden and labels)
            ot = table(ir, own["table"])
            cc = {"name": own.get("name") or col.get("caption") or nm, "caption": col.get("caption") or None,
                  "datatype": _FROM_TAB.get(col.get("datatype"), "string"), "calc": {"dialect": "tableau", "text": formula},
                  "format": _tableau_format(ir, col, pay, nm), "hidden": col.get("hidden") == "true" or bool(own.get("hidden")),
                  "summarize": own.get("summarize")}
            pf = (pay or {}).get("folder")
            _restore(cc, pay, desc)
            if pay and pay.get("datatype") is None and cc.get("datatype") is None:
                cc["datatype"] = "string"
            if pf:
                pay_folder[(ot["name"], cc["name"])] = pf
            if not cc.get("caption") or cc["caption"] == cc["name"]:
                cc.pop("caption", None)
            ot["columns"].append(cc)
            names[nm] = (ot["name"], cc["name"])
            continue
        ms = {"name": col.get("caption") or nm, "expression": {"tableau": formula},
              "format": _tableau_format(ir, col, pay, nm), "hidden": col.get("hidden") == "true"}
        _restore(ms, pay, desc)
        names[nm] = (MEASURE, ms["name"])
        if col.get("role") == "measure":
            home["measures"].append(ms)
        else:
            home["columns"].append({"name": ms["name"], "datatype": _FROM_TAB.get(col.get("datatype"), "string"),
                                    "calc": {"dialect": "tableau", "text": formula}, "description": ms.get("description"),
                                    "derpy": ms.get("derpy") or {}})
            ir["inventory"]["opaque"].append({"item": "calculated dimension [%s]" % ms["name"], "why": "row-level Tableau calculation, kept verbatim", "kept": formula})
    for t in ir["tables"]:
        for ms in t["measures"]:
            if ms.get("formula"):
                continue
            f, why = tableau_calc_to_formula(ir, ms["expression"]["tableau"], names)
            if f:
                ms["formula"] = f
                ir["inventory"]["recognized"].append("measure [%s] = %s" % (ms["name"], f))
            elif why.startswith("unresolved"):
                ms["_unresolved"] = why
                ir["inventory"]["unresolved"].append({"item": "measure [%s]" % ms["name"], "why": why, "kept": ms["expression"]["tableau"]})
            else:
                ms["_opaque"] = why
                ir["inventory"]["opaque"].append({"item": "measure [%s]" % ms["name"], "why": why, "kept": ms["expression"]["tableau"]})
    _home_measures(ir)
    folder_of = {}
    for f in list(ds.findall("folders-common/folder")) + list(ds.findall("folder")):
        for it in f.findall("folder-item"):
            folder_of[_unbr(it.get("name"))] = f.get("name").replace(" / ", "/")
    for nm, fname in folder_of.items():
        hit = names.get(nm)
        if not hit:
            continue
        if hit[0] is MEASURE:
            for t in ir["tables"]:
                for ms in t["measures"]:
                    if ms["name"] == hit[1]:
                        ms["folder"] = fname
        else:
            c = column(table(ir, hit[0]), hit[1])
            pf = pay_folder.get(hit)
            # the remembered path where Tableau shows its one-level form of it; Tableau's own folder where moved there
            c["folder"] = (c.get("derpy") or {}).get("_folder") or (pf if pf and tableau_folder(pf) == fname else fname)
    for (tn, cn), pf in pay_folder.items():   # a drill-path field isn't in folders-common: its folder is the payload's
        if (tn, cn) not in {names.get(n) for n in folder_of}:
            c = column(table(ir, tn), cn)
            if c is not None and not c.get("folder"):
                c["folder"] = pf
    for dp in ds.findall("drill-paths/drill-path"):
        levels = [names.get(_unbr(f.text)) for f in dp.findall("field")]
        if levels and all(l and l[0] is not MEASURE for l in levels) and len({l[0] for l in levels}) == 1:
            table(ir, levels[0][0])["hierarchies"].append({"name": dp.get("name"), "levels": [l[1] for l in levels], "folder": None})
        else:
            ir["inventory"]["unresolved"].append({"item": "drill path %s" % dp.get("name"), "why": "levels span tables or are unresolved"})
    # restore nested folder paths that Tableau had to flatten, when the DERPY payload remembers them
    for t in ir["tables"]:
        for o in t["columns"] + t["measures"]:
            pass
    if og is not None:
        for r in og.findall("relationships/relationship"):
            ex = r.find("expression")
            ends = [e.get("op") for e in ex.findall("expression")] if ex is not None else []
            fp, sp = r.find("first-end-point"), r.find("second-end-point")
            if ex is None or ex.get("op") != "=" or len(ends) != 2:
                ir["inventory"]["opaque"].append({"item": "relationship", "why": "not a single equality; kept out"})
                continue
            if twin_locals & {_unbr(e).casefold() for e in ends}:
                ir["inventory"]["unresolved"].append({"item": "relationship %s = %s" % tuple(ends),
                                                      "why": "more than one field has that name; the relationship is not guessed"})
                continue
            a, b = names.get(_unbr(ends[0])), names.get(_unbr(ends[1]))
            if not a or not b:
                ir["inventory"]["unresolved"].append({"item": "relationship %s = %s" % tuple(ends), "why": "field not found"})
                continue
            if a[0] is MEASURE or b[0] is MEASURE:
                ir["inventory"]["unresolved"].append({"item": "relationship %s = %s" % tuple(ends),
                                                      "why": "an end is a calculated field, not a column"})
                continue
            ir["relationships"].append({"from_table": a[0], "from_column": a[1], "to_table": b[0], "to_column": b[1],
                                        "cardinality": "many_to_one", "active": True, "cross_filter": "single"})
            ir["inventory"]["recognized"].append("relationship %s.%s = %s.%s (cardinality assumed many_to_one: Tableau "
                                                 "stores it as a performance option only)" % (a + b))
    return ir


def _home_measures(ir):
    """Tableau calculations aren't owned by a table: put each recognized measure on the table its first column
    reference reads (a ratio follows its numerator)."""
    for t in list(ir["tables"]):
        for ms in list(t["measures"]):
            f = ms.get("formula") or ""
            m = re.search(r"\(([^().\[\]]+)\.", f) or re.search(r"count_rows\(([^)]+)\)", f)
            if not m and f.startswith("ratio(["):
                ref = _unbr(_split_args(f[len("ratio("):-1], nest=True)[0])   # C97R2-12: a name holding ']' ('paid [USD]')
                home = next((x for x in ir["tables"] for y in x["measures"] if y["name"] == ref), None)
                m = home and type("M", (), {"group": lambda self, i, n=home["name"]: n})()
            if m and m.group(1) != t["name"] and any(x["name"] == m.group(1) for x in ir["tables"]):
                t["measures"].remove(ms)
                table(ir, m.group(1))["measures"].append(ms)


def _tab_source(r):
    if r is None:
        return {"kind": "unknown"}
    if r.get("type") == "text":
        return {"kind": "sql", "sql": (r.text or "").strip(), "tableau_relation": r.get("name")}
    return {"kind": "table", "tableau_relation": r.get("name"), "tableau_table": r.get("table"),
            "file": r.get("name") if (r.get("name") or "").endswith(".csv") else None}


# ------------------------------------------------------------------------------------------------ inventory report

def inventory_markdown(ir):
    inv = ir["inventory"]
    out = ["# Import inventory: %s" % ir["name"], "",
           "Source: %s `%s`. Nothing in the source file was rewritten; opaque items are kept verbatim." % (
               (ir.get("origin") or {}).get("kind"), (ir.get("origin") or {}).get("path")), "",
           "| Recognized | Opaque (kept verbatim) | Unresolved |", "|---|---|---|",
           "| %d | %d | %d |" % (len(inv["recognized"]), len(inv["opaque"]), len(inv["unresolved"])), ""]
    if inv["opaque"]:
        out += ["## Opaque", ""] + ["- **%s**: %s\n  `%s`" % (o["item"], o["why"], (o.get("kept") or "").replace("\n", " ")[:160]) for o in inv["opaque"]] + [""]
    if inv["unresolved"]:
        out += ["## Unresolved", ""] + ["- **%s**: %s" % (o["item"], o["why"]) for o in inv["unresolved"]] + [""]
    out += ["## Recognized", ""] + ["- " + r for r in inv["recognized"]]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------------ comparison (round trip)

def canonical(ir):
    """The parts of an IR a round trip must preserve, in a comparable form."""
    out = {"tables": {}, "relationships": sorted(
        (r["from_table"], r["from_column"], r["to_table"], r["to_column"], r.get("active", True)) for r in ir["relationships"])}
    for t in ir["tables"]:
        cols = {}
        for c in t["columns"]:
            cols[c["name"]] = {k: c.get(k) for k in ("caption", "datatype", "folder", "format", "hidden", "value_labels")}
            cols[c["name"]]["caption"] = caption(c)
            cols[c["name"]]["hidden"] = bool(c.get("hidden"))
            cols[c["name"]]["description"] = c.get("description")
            cols[c["name"]]["derpy"] = {k: v for k, v in (c.get("derpy") or {}).items() if v not in (None, [], "", {})}
        ms = {caption(m): {"formula": m.get("formula"), "folder": m.get("folder"), "format": m.get("format"),
                           "description": m.get("description")} for m in t.get("measures", [])}
        hs = sorted((h["name"], tuple(h["levels"])) for h in t.get("hierarchies", []))
        out["tables"][t["name"]] = {"columns": cols, "measures": ms, "hierarchies": hs}
    return out


def diff(a, b, path=""):
    """List the differences between two canonical forms (empty list = lossless)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                out.append("%s/%s: only after" % (path, k))
            elif k not in b:
                out.append("%s/%s: lost" % (path, k))
            else:
                out += diff(a[k], b[k], "%s/%s" % (path, k))
    elif a != b:
        out.append("%s: %r -> %r" % (path, a, b))
    return out


# ------------------------------------------------------------------------------------------------ gathering packs

def gather_pack(ir, out_dir, top=12, sql_dialect="ansi"):
    """Write the metadata-and-profile pack a person runs where the data lives, when DERPYBase can't connect itself.
    Every query returns the same five columns (tbl, col, metric, v, n) so one reader handles all of them.

    Power BI: derpy_gather.dax (DAX query view or DAX Studio), plus derpy_gather.ps1 to run it against an open
      Power BI Desktop file and write one CSV.
    Tableau / any SQL source: derpy_gather.sql (one UNION ALL query per column, ANSI SQL), and
      tableau_metadata_api.graphql for published data sources (field descriptions, folders, upstream tables).
    """
    _check_pbi_names(ir)   # a newline in a name would end a // comment line and run the rest as a query
    os.makedirs(out_dir, exist_ok=True)
    dax, sql = [], []
    # C97R2-06 (Antigravity): the pack reads what the export audience reads, like every other output: restricted columns
    # and relationships through them are left out, never queried
    rels = [r for r in ir["relationships"]
            if column(table(ir, r["from_table"]), r["from_column"]) in visible_columns(ir, table(ir, r["from_table"]))
            and column(table(ir, r["to_table"]), r["to_column"]) in visible_columns(ir, table(ir, r["to_table"]))]
    for t in ir["tables"]:
        for c in visible_columns(ir, t):
            if c.get("calc"):
                continue
            tq = _qt(t["name"])
            is_key = any(r["to_table"] == t["name"] and r["to_column"] == c["name"] for r in rels)
            ctop = max(top, 500) if is_key else top   # a dimension's keys: gather them all, so synthetic facts can use them
            ref = tq + _dax_col(caption(c))
            head = '"tbl", "%s", "col", "%s"' % (t["name"].replace('"', '""'), c["name"].replace('"', '""'))
            parts = ['ROW(%s, "metric", "rows", "v", "", "n", COUNTROWS(%s))' % (head, tq),
                     'ROW(%s, "metric", "distinct", "v", "", "n", DISTINCTCOUNT(%s))' % (head, ref),
                     'ROW(%s, "metric", "blank", "v", "", "n", COUNTBLANK(%s))' % (head, ref)]
            if c["datatype"] in ("int64", "double", "decimal"):
                for q in ("0", "0.25", "0.5", "0.75", "1"):
                    parts.append('ROW(%s, "metric", "p%s", "v", FORMAT(PERCENTILE.INC(%s, %s), "0.########"), "n", 0)' % (head, q, ref, q))
                parts.append('ROW(%s, "metric", "mean", "v", FORMAT(AVERAGE(%s), "0.########"), "n", 0)' % (head, ref))
                parts.append('ROW(%s, "metric", "negative", "v", "", "n", COUNTROWS(FILTER(%s, %s < 0)))' % (head, tq, ref))
            else:
                parts.append('SELECTCOLUMNS(TOPN(%d, SUMMARIZECOLUMNS(%s, "__n", COUNTROWS(%s)), [__n], DESC), '
                             '"tbl", "%s", "col", "%s", "metric", "value", "v", FORMAT(%s, ""), "n", [__n])'
                             % (ctop, ref, tq, t["name"].replace('"', '""'), c["name"].replace('"', '""'), ref))
            dax.append("// %s.%s\nEVALUATE\nUNION(\n    %s\n)\n" % (t["name"], c["name"], ",\n    ".join(parts)))
            src = (t.get("source") or {})
            # Only explicit source relations can carry SQL delimiters. Model names are literal.
            relation = src.get("tableau_table") or src.get("sql_table")
            part = r'(?:"(?:[^"]|"")*"|\[(?:[^\]]|\]\])*\])'
            quoted = relation and re.fullmatch(part + r'(?:\s*\.\s*' + part + r')*', relation)
            tbl = relation if quoted else _sql_ident(relation or t["name"])
            src_col = c.get("source_column") or c["name"]
            col = _sql_ident(_unbracket(src_col) if src_col != c["name"] else src_col)
            lit = lambda s: "'%s'" % s.replace("'", "''")
            q = ["SELECT %s AS tbl, %s AS col, 'rows' AS metric, '' AS v, COUNT(*) AS n FROM %s" % (lit(t["name"]), lit(c["name"]), tbl),
                 "SELECT %s, %s, 'distinct', '', COUNT(DISTINCT %s) FROM %s" % (lit(t["name"]), lit(c["name"]), col, tbl),
                 "SELECT %s, %s, 'blank', '', SUM(CASE WHEN %s IS NULL THEN 1 ELSE 0 END) FROM %s" % (lit(t["name"]), lit(c["name"]), col, tbl)]
            if c["datatype"] in ("int64", "double", "decimal"):
                q += ["SELECT %s, %s, 'p0', CAST(MIN(%s) AS VARCHAR(40)), 0 FROM %s" % (lit(t["name"]), lit(c["name"]), col, tbl),
                      "SELECT %s, %s, 'p1', CAST(MAX(%s) AS VARCHAR(40)), 0 FROM %s" % (lit(t["name"]), lit(c["name"]), col, tbl),
                      "SELECT %s, %s, 'mean', CAST(AVG(CAST(%s AS DOUBLE PRECISION)) AS VARCHAR(40)), 0 FROM %s" % (lit(t["name"]), lit(c["name"]), col, tbl),
                      "SELECT %s, %s, 'negative', '', SUM(CASE WHEN %s < 0 THEN 1 ELSE 0 END) FROM %s" % (lit(t["name"]), lit(c["name"]), col, tbl)]
            else:
                lim = {"ansi": "FETCH FIRST %d ROWS ONLY", "sqlite": "LIMIT %d", "postgres": "LIMIT %d"}.get(sql_dialect, "FETCH FIRST %d ROWS ONLY") % ctop
                q.append("SELECT * FROM (SELECT %s AS tbl, %s AS col, 'value' AS metric, CAST(%s AS VARCHAR(400)) AS v, COUNT(*) AS n "
                         "FROM %s GROUP BY %s ORDER BY COUNT(*) DESC %s) AS top_values"
                         % (lit(t["name"]), lit(c["name"]), col, tbl, col, lim))
            sql.append("-- %s.%s\n%s;\n" % (t["name"], c["name"], "\nUNION ALL\n".join(q)))
    for r in rels:
        ft, fc = table(ir, r["from_table"]), column(table(ir, r["from_table"]), r["from_column"])
        tt, tc = table(ir, r["to_table"]), column(table(ir, r["to_table"]), r["to_column"])
        head = '"tbl", %s, "col", %s' % (_dax_str(ft["name"]), _dax_str(fc["name"]))
        key = _qt(tt["name"]) + _dax_col(caption(tc))   # NB71b: through _dax_col, like every other [name]
        dax.append("// relationship %s.%s -> %s.%s: orphans and duplicate keys\nEVALUATE\nUNION(\n"
                   '    ROW(%s, "metric", %s, "v", "", "n", COUNTROWS(FILTER(%s, ISBLANK(RELATED(%s))))),\n'
                   '    ROW(%s, "metric", %s, "v", "", "n", COUNTROWS(%s) - DISTINCTCOUNT(%s))\n)\n'
                   % (ft["name"], fc["name"], tt["name"], tc["name"], head, _dax_str("orphans->%s.%s" % (tt["name"], tc["name"])),
                      _qt(ft["name"]), key, head, _dax_str("dupkeys@%s.%s" % (tt["name"], tc["name"])), _qt(tt["name"]), key))
    header = ("// DERPYBase gathering pack for %s (%s). Read-only queries: they count and summarize, they change nothing.\n"
              "// Run in Power BI Desktop's DAX query view or DAX Studio, or with derpy_gather.ps1. Every query returns\n"
              "// tbl, col, metric, v, n. Save all results as one CSV with those headers and give it back to DERPYBase\n"
              "// (bi_demo.py ingest). Value lists are capped at the top %d per column. If a column is sensitive, delete its\n"
              "// block before running: what you send back is what DERPYBase will know.\n\n") % (ir["name"], VERSION, top)
    meta = ("// Model metadata (Power BI 2023+ INFO functions; no admin rights needed in Desktop)\n"
            "EVALUATE INFO.VIEW.TABLES()\nEVALUATE INFO.VIEW.COLUMNS()\nEVALUATE INFO.VIEW.MEASURES()\nEVALUATE INFO.VIEW.RELATIONSHIPS()\n\n")
    with open(os.path.join(out_dir, "derpy_gather.dax"), "w", encoding="utf-8") as f:
        f.write(header + meta + "\n".join(dax))
    with open(os.path.join(out_dir, "derpy_gather.sql"), "w", encoding="utf-8") as f:
        f.write("-- DERPYBase gathering pack for %s (%s). Read-only. Each statement returns tbl, col, metric, v, n.\n"
                "-- Written in ANSI SQL; FETCH FIRST may need TOP or LIMIT on your database. Table names come from the\n"
                "-- imported Tableau relations; check them before running. Save all results as one CSV.\n\n" % (ir["name"], VERSION)
                + "\n".join(sql))
    with open(os.path.join(out_dir, "derpy_gather.ps1"), "w", encoding="utf-8") as f:
        f.write(PS1)
    with open(os.path.join(out_dir, "tableau_metadata_api.graphql"), "w", encoding="utf-8") as f:
        f.write(GRAPHQL)
    return sorted(os.listdir(out_dir))


PS1 = r"""# DERPYBase gathering pack runner for Power BI Desktop (DRAFT, untested on a real machine).
# Runs derpy_gather.dax against the model of an open Power BI Desktop file and writes derpy_profile.csv.
# Read-only: every query is an EVALUATE. Needs Windows, Power BI Desktop open, and the ADOMD.NET client
# (installed with SSMS or DAX Studio). Usage:  powershell -ExecutionPolicy Bypass -File derpy_gather.ps1
$port = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces\*\Data\msmdsrv.port.txt" |
         Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Get-Content -Encoding Unicode).Trim()
Add-Type -AssemblyName "Microsoft.AnalysisServices.AdomdClient"
$conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection "Data Source=localhost:$port"
$conn.Open()
$out = New-Object System.Collections.Generic.List[string]
$out.Add("tbl,col,metric,v,n")
$blocks = (Get-Content -Raw "$PSScriptRoot\derpy_gather.dax") -split "(?m)^// " | Where-Object { $_ -match "EVALUATE\s*\r?\nUNION" }
foreach ($b in $blocks) {
  $q = $b.Substring($b.IndexOf("EVALUATE"))
  $cmd = $conn.CreateCommand(); $cmd.CommandText = $q
  $r = $cmd.ExecuteReader()
  while ($r.Read()) { $out.Add((0..4 | ForEach-Object { '"' + ([string]$r.GetValue($_)).Replace('"','""') + '"' }) -join ",") }
  $r.Close()
}
$conn.Close()
$out | Set-Content -Encoding UTF8 "$PSScriptRoot\derpy_profile.csv"
Write-Host "Wrote derpy_profile.csv ($($out.Count - 1) rows). Review it before sharing."
"""

GRAPHQL = """# DERPYBase: Tableau Metadata API query for published data sources (DRAFT, untested against a real site).
# Run in GraphiQL at https://<your-server>/metadata/graphiql or via the API with a personal access token.
# Returns field names, descriptions, folders, data types, roles, calculation formulas and upstream tables:
# the metadata half of the pack. Data profiles still come from derpy_gather.sql or VizQL Data Service.
query DerpyGather($name: String!) {
  publishedDatasources(filter: {name: $name}) {
    name
    description
    fields {
      name
      description
      folderName
      isHidden
      __typename
      ... on ColumnField { dataType role aggregation upstreamColumns { name table { name } } }
      ... on CalculatedField { formula dataType role }
      ... on HierarchyField { fields { name } }
    }
    upstreamTables { name schema fullName database { name connectionType } }
  }
}
"""


def ingest_profile(path_or_rows):
    """Read gathered results (tbl, col, metric, v, n) into a profile: per column rows, distinct, blank, top values
    with shares, quantiles; per relationship orphan and duplicate-key counts. The same shape as
    semantic_layer.profile(), keyed 'Table.column'."""
    rows = path_or_rows
    if isinstance(path_or_rows, str):
        with open(path_or_rows, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    prof = {"fields": {}, "relationships": {}, "source": "gathered"}
    for r in rows:
        key = "%s.%s" % (r["tbl"], r["col"])
        metric, v = r["metric"], r.get("v", "")
        n = float(r["n"]) if r.get("n") not in (None, "") else 0
        if metric.startswith(("orphans->", "dupkeys@")):
            prof["relationships"].setdefault(key, {})[metric] = int(n)
            continue
        p = prof["fields"].setdefault(key, {"values": []})
        if metric in ("rows", "distinct", "blank", "negative"):
            p[metric] = int(n)
        elif metric == "value":
            p["values"].append({"value": v, "count": int(n)})
        elif metric.startswith("p") or metric == "mean":
            try:
                p[{"p0": "min", "p0.25": "p25", "p0.5": "median", "p0.75": "p75", "p1": "max"}.get(metric, metric)] = float(v)
            except ValueError:
                pass
    for p in prof["fields"].values():
        tot = p.get("rows") or sum(x["count"] for x in p["values"]) or 1
        for x in p["values"]:
            x["share"] = round(x["count"] / tot, 4)
        if not p["values"]:
            p.pop("values")
    return prof


# ------------------------------------------------------------------------------------------------ synthetic dataset

def synthetic_rows(ir, prof=None, rows_per_fact=500, seed=7, effort=1):
    """Fill every table with SYNTHETIC rows shaped like the profile, so Studio works without live data.
    effort 0: structure only (invented values, value labels used when known); 1: real value frequencies and numeric
    spread from the gathered profile; foreign keys always point at existing dimension keys (no orphans), unless the
    profile says orphans exist, in which case the same share of orphans is reproduced (shape, not fixed).
    Returns a new IR with synthetic=True. The input IR is not changed."""
    rnd = random.Random(seed)
    out = json.loads(json.dumps(ir))
    out["synthetic"] = True
    out["notes"] = (out.get("notes") or []) + [SYNTH_LABEL]
    prof = prof or {"fields": {}, "relationships": {}}
    fk = {(r["from_table"], r["from_column"]): (r["to_table"], r["to_column"]) for r in out["relationships"]}
    dims = {r["to_table"] for r in out["relationships"]}
    order = sorted(out["tables"], key=lambda t: 0 if t["name"] in dims and t["name"] not in {r["from_table"] for r in out["relationships"]} else 1)
    made = {}
    synth_files = _file_names([t["name"] for t in out["tables"]])   # two facts never share a CSV (NB71d)
    for t in order:
        p0 = next((prof["fields"].get("%s.%s" % (t["name"], c["name"]), {}) for c in t["columns"]), {})
        n = p0.get("rows") or (max(3, min(50, max((len(c.get("value_labels") or {}) for c in t["columns"]), default=0) or 8))
                                if t["name"] in dims else rows_per_fact)
        n = min(n, 5000)
        rows = []
        for i in range(n):
            r = {}
            for c in t["columns"]:
                if c.get("calc"):
                    continue
                key = "%s.%s" % (t["name"], c["name"])
                p = prof["fields"].get(key, {})
                if (t["name"], c["name"]) in fk and made.get(fk[(t["name"], c["name"])][0]):
                    tt, tc = fk[(t["name"], c["name"])]
                    pool = [x[tc] for x in made[tt]]
                    orph = (prof["relationships"].get(key) or {}).get("orphans->%s.%s" % (tt, tc), 0)
                    share = orph / max(1, p.get("rows") or n)
                    r[c["name"]] = ("SYNTH-ORPHAN-%d" % i) if rnd.random() < share else rnd.choice(pool)
                    continue
                r[c["name"]] = _synth_value(c, p, i, n, rnd, effort, unique=(t["name"] in dims and c is t["columns"][0]))
            rows.append(r)
        t["rows"] = rows
        made[t["name"]] = rows
        t["source"] = {"kind": "csv", "file": "SYNTHETIC_%s.csv" % synth_files[t["name"]]}
    return out


def _synth_value(c, p, i, n, rnd, effort, unique=False):
    if unique:
        vals = list((c.get("value_labels") or {}).keys())
        if effort >= 1 and p.get("values") and len(p["values"]) >= n:
            return p["values"][i]["value"]
        return vals[i] if i < len(vals) else "SYNTH-%s-%03d" % (re.sub(r"\W", "", c["name"])[:6].upper(), i + 1)
    if p.get("blank") and p.get("rows") and rnd.random() < p["blank"] / p["rows"]:
        return None
    if c["datatype"] in ("int64", "double", "decimal"):
        lo, hi = p.get("min"), p.get("max")
        if effort >= 1 and lo is not None and hi is not None and "median" in p:
            # piecewise-uniform between the gathered quantiles: keeps skew and range, invents every value
            qs = [lo, p.get("p25", lo), p["median"], p.get("p75", hi), hi]
            k = rnd.randrange(4)
            v = qs[k] + (qs[k + 1] - qs[k]) * rnd.random()
        elif effort >= 1 and lo is not None and hi is not None and p.get("mean") is not None:
            # only min, max and mean gathered (the SQL pack): a skewed draw with that mean, clipped to the range
            v = min(hi, lo + rnd.expovariate(1.0 / max(1e-9, p["mean"] - lo))) if p["mean"] > lo else lo
        else:
            v = rnd.randint(0, 1000)
        return int(round(v)) if c["datatype"] == "int64" else round(v, 2)
    if c["datatype"] in ("date", "datetime"):
        return "2024-%02d-%02d" % (rnd.randint(1, 12), rnd.randint(1, 28))
    if c["datatype"] == "boolean":
        return rnd.random() < 0.5
    if effort >= 1 and p.get("values"):
        vals = p["values"]
        x, acc = rnd.random() * sum(v["count"] for v in vals), 0
        for v in vals:
            acc += v["count"]
            if x <= acc:
                return v["value"]
    labels = list((c.get("value_labels") or {}).keys())
    if labels:
        return rnd.choice(labels)
    return "SYNTH-%s-%d" % (re.sub(r"\W", "", c["name"])[:6].upper(), rnd.randint(1, max(3, min(12, n // 10 or 3))))


# ------------------------------------------------------------------------------------------------ Studio and kernel -> IR

_STUDIO_TYPE = {"key": "string", "code": "string", "date": "date", "integer": "int64", "money": "decimal",
                "ratio": "double", "month": "string", "": "string", None: "string"}


def ir_from_studio(model, cutoff="CUT-FINAL", audience="internal", include_rows=True):
    """DERPYBase Studio's model (the JSON embedded in studio.html) -> IR, as a star schema for one report cutoff.

    Studio answers questions in the browser from fact rows plus its DIM/MEAS mapping (a dimension reaches a fact
    natively, via a conformed key, or as a role-playing date). This adapter mirrors that mapping in tables:
      facts: Member month, Claim (settled), Held chain; dimensions: Payer, Calendar, Member, Provider, Plan, Age band.
      Plan and Age band are conformed, as Studio conforms them: member months relate by their own plan and age band,
      claims by the plan and age band on the service date (Studio's anchor-date lookup, precomputed), so a claim
      isn't counted under a plan it wasn't in and PMPM by Plan divides like with like. Dual status lives on Member
      month only (Studio refuses PMPM by it too). Paid month is a role-playing (inactive) relationship to Calendar.
      Calendar carries a Month start date and is marked as the date table.
    Money is converted from integer cents to dollars. Every field's meaning, folder, notes, pairings, value
    meanings, sensitivity and hold count travel. The four held chains at the cutoff become the holds table, so
    'Paid amount state' says partial for the payer and month a held chain falls in."""
    by_id = {f["id"]: f for f in model["sem_fields"]}
    paths, ctx, pairs, meanings, holds = {}, {}, {}, {}, {}
    for p in model.get("sem_display_paths", []):
        paths.setdefault(p["field"], "/".join(p["path"]))
    for n in model.get("sem_context", []):
        ctx.setdefault(n["target"], []).append(n)
    for p in model.get("sem_pairings", []):
        pairs.setdefault(p["from"], []).append({"kind": p["kind"], "to": (by_id.get(p["to"]) or {}).get("name", p["to"]), "reason": p.get("reason")})
    for s_ in model.get("status_domains", []):
        meanings.setdefault(s_["field"], {})[s_["value"]] = s_.get("meaning") or s_["value"]
    for h in model.get("hold_counts", []):
        if h.get("recorded_cutoff") == cutoff:
            holds[h["field"]] = h.get("count") or 0
    cut = model["cutoffs"][cutoff]
    lo, hi = cut["window"]
    mm = [r for r in model["facts"]["member_month"] if lo <= r["month"] <= hi]
    ce = model["facts"]["claim_event"][cutoff]
    ch = model["facts"]["claim_held"][cutoff]
    mm_index = {}
    for r in model["facts"]["member_month"]:
        mm_index.setdefault(r["member_key"] + "|" + r["month"], r)
        mm_index[r["member_key"] + "|" + r["payer"] + "|" + r["month"]] = r
    ir = new_ir("DERPYBase Studio (%s)" % cutoff, audience=audience,
                origin={"kind": "studio", "cutoff": cutoff, "as_of": cut.get("as_of_utc"),
                        "data_revision": (model.get("generated_from_store") or {}).get("data_revision")})
    ir["notes"].append("Snapshot export at report cutoff %s (known as of %s): a fixed result. Recomputing it needs "
                       "the store, not the file." % (cutoff, cut.get("as_of_utc")))

    def fld(fid, **kw):
        f = by_id.get(fid) or {"id": fid, "name": kw.get("caption", fid), "role": "attribute"}
        c = {"name": kw.pop("name", fid), "datatype": kw.pop("datatype", "string")}
        _studio_ctx(c, f, paths, ctx, pairs, meanings, holds)
        c.update(kw)
        return c

    def meas(fid, formula, fmt, **kw):
        f = by_id[fid]
        m = {"name": fid, "caption": f["name"], "formula": formula, "format": fmt}
        _studio_ctx(m, f, paths, ctx, pairs, meanings, holds)
        m["derpy"]["formula_note"] = f.get("formula")
        m.update(kw)
        return m

    usd = lambda v: None if v is None else round(v / 100.0, 2)
    months = sorted({r["month"] for r in mm} | {r["svc_month"] for r in ce} | {r["paid_month"] for r in ce if r.get("paid_month")}
                    | {r["svc_month"] for r in ch})
    payers = sorted({r["payer"] for r in mm} | {r["payer"] for r in ce} | {r["payer"] for r in ch})
    members = {}
    for r in model["facts"]["member_month"]:
        members.setdefault(r["member_key"], r.get("sex"))
    plan_of = lambda r: (mm_index.get("%s|%s|%s" % (r.get("member_key"), r["payer"], r["svc_month"])) or {}).get("plan") or "(none on anchor date)"
    band_of = lambda r: (mm_index.get("%s|%s" % (r.get("member_key"), r["svc_month"])) or {}).get("age_band") or "(none on anchor date)"
    plans = sorted({r.get("plan") for r in mm if r.get("plan")} | {plan_of(r) for r in ce})
    bands = sorted({r.get("age_band") for r in mm if r.get("age_band")} | {band_of(r) for r in ce})
    provs = {}
    for r in ce + ch:
        if r.get("provider"):
            provs.setdefault(r["provider"], r.get("specialty"))
    ir["tables"] = [
        {"name": "Payer", "description": "One row per payer (source system).", "source": {"kind": "csv", "file": "payer.csv"},
         "columns": [fld("payer"), fld("payer_name", caption="Payer name", datatype="string", folder=paths.get("payer"),
                                       description="The payer's name, from the source register.")],
         "measures": [], "hierarchies": [],
         "rows": [{"payer": p, "payer_name": (model.get("sources", {}).get(p) or {}).get("name", p)} for p in payers]},
        {"name": "Calendar", "description": "One row per month in the window. Maturity is as of cutoff %s." % cutoff,
         "source": {"kind": "csv", "file": "calendar.csv"},
         "data_category": "Time", "date_key": "date",   # marked as the date table, so YTD, SPLY and rolling 12 work on it
         "columns": [fld("month"), fld("year", datatype="int64"), fld("maturity"),
                     {"name": "date", "caption": "Month start", "datatype": "date", "format": "date", "is_key": True, "folder": paths.get("month"),
                      "description": "The first day of the month, as a date: the date table's key, so time intelligence (year to "
                                     "date, same period last year, rolling 12 months) works on the exported model. One row per month, "
                                     "so DAX time intelligence works at month grain."}],
         "measures": [], "hierarchies": [{"name": "Year > Month", "levels": ["year", "month"], "folder": paths.get("month")}],
         "rows": [{"month": m, "year": int(m[:4]), "maturity": cut["maturity"].get(m, "incomplete"), "date": m + "-01"} for m in months]},
        {"name": "Member", "description": "One row per person (Pinwheel's own key).", "source": {"kind": "csv", "file": "member.csv"},
         "columns": [fld("member_key"), fld("sex")], "measures": [], "hierarchies": [],
         "rows": [{"member_key": k, "sex": v} for k, v in sorted(members.items())]},
        {"name": "Provider", "description": "One row per rendering provider.", "source": {"kind": "csv", "file": "provider.csv"},
         "columns": [fld("provider"), fld("specialty")], "measures": [],
         "hierarchies": [{"name": "Specialty > Provider", "levels": ["specialty", "provider"], "folder": paths.get("provider")}],
         "rows": [{"provider": k, "specialty": v} for k, v in sorted(provs.items())]},
        {"name": "Plan", "description": "One row per plan. Conformed: member months relate by the plan they cover, claims by the "
                                     "plan the member held on the service date (Studio's anchor-date lookup), so PMPM by Plan "
                                     "divides each plan's paid by that plan's own member months.",
         "source": {"kind": "csv", "file": "plan.csv"}, "columns": [fld("plan")], "measures": [], "hierarchies": [],
         "rows": [{"plan": v} for v in plans]},
        {"name": "Age band", "description": "One row per age band. Conformed: member months relate by the member's age band that "
                                        "month, claims by the age band on the service date, so PMPM by Age band divides like with like.",
         "source": {"kind": "csv", "file": "age_band.csv"}, "columns": [fld("age_band")], "measures": [], "hierarchies": [],
         "rows": [{"age_band": v} for v in bands]},
        {"name": "Member month", "description": "One row per member, payer and month of coverage.", "source": {"kind": "csv", "file": "member_month.csv"},
         "columns": [fld("member_key", hidden=True), fld("payer", hidden=True), fld("month", hidden=True),
                     fld("plan", hidden=True), fld("age_band", hidden=True), fld("dual"),
                     {"name": "mm_any_v", "caption": "Member months, any day (row)", "datatype": "int64", "hidden": True, "summarize": "sum"},
                     {"name": "mm_mid_v", "caption": "Member months, mid-month (row)", "datatype": "int64", "hidden": True, "summarize": "sum"},
                     {"name": "member_days_v", "caption": "Member days (row)", "datatype": "int64", "hidden": True, "summarize": "sum"}],
         "measures": [meas("mm_any", "sum(Member month.mm_any_v)", "integer"), meas("mm_mid", "sum(Member month.mm_mid_v)", "integer"),
                      meas("member_days", "sum(Member month.member_days_v)", "integer")],
         "hierarchies": [],
         "rows": [{"member_key": r["member_key"], "payer": r["payer"], "month": r["month"], "plan": r.get("plan"), "age_band": r.get("age_band"),
                   "dual": r.get("dual"), "mm_any_v": r.get("mm_any"), "mm_mid_v": r.get("mm_mid"), "member_days_v": r.get("member_days")} for r in mm]},
        {"name": "Claim", "description": "One row per settled claim chain at cutoff %s." % cutoff, "source": {"kind": "csv", "file": "claim.csv"},
         "columns": [{"name": "chain", "caption": "Claim chain", "datatype": "string", "hidden": True},
                     fld("member_key", hidden=True), fld("payer", hidden=True), fld("provider", hidden=True),
                     {"name": "svc_month", "caption": "Service month", "datatype": "string", "hidden": True},
                     {"name": "paid_month", "caption": "Paid month (key)", "datatype": "string", "hidden": True},
                     fld("bill_kind"), fld("claim_status", name="status"), fld("settle_rule", name="rule"), fld("dx"),
                     fld("plan", name="plan_on_svc", caption="Plan on service date", hidden=True),
                     fld("age_band", name="age_band_on_svc", caption="Age band on service date", hidden=True),
                     {"name": "paid_v", "caption": "Paid (row, USD)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
                     {"name": "allowed_v", "caption": "Allowed (row, USD)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
                     {"name": "billed_v", "caption": "Billed (row, USD)", "datatype": "decimal", "hidden": True, "summarize": "sum"},
                     {"name": "counts_v", "caption": "Counts as a claim (row)", "datatype": "int64", "hidden": True, "summarize": "sum",
                      "description": "1 unless the chain settled to void (Studio's claim count rule)."}],
         "measures": [meas("paid", "sum(Claim.paid_v)", "currency:USD:2", ), meas("allowed", "sum(Claim.allowed_v)", "currency:USD:2"),
                      meas("billed", "sum(Claim.billed_v)", "currency:USD:2"), meas("claim_events", "sum(Claim.counts_v)", "integer"),
                      meas("pmpm", "ratio([paid], [mm_any])", "currency:USD:2"),
                      meas("per_1000", "ratio([claim_events], [mm_any], 12000)", "decimal:1")],
         "hierarchies": [],
         "rows": [{"chain": r["chain"], "member_key": r.get("member_key"), "payer": r["payer"], "provider": r.get("provider"),
                   "svc_month": r["svc_month"], "paid_month": r.get("paid_month"), "bill_kind": r.get("bill_kind"), "status": r.get("status"),
                   "rule": r.get("rule"), "dx": r.get("dx"),
                   "plan_on_svc": plan_of(r), "age_band_on_svc": band_of(r),
                   "paid_v": usd(r.get("paid")), "allowed_v": usd(r.get("allowed")), "billed_v": usd(r.get("billed")),
                   "counts_v": 0 if r.get("status") == "void" else 1} for r in ce]},
        {"name": "Held chain", "description": "One row per claim chain held at cutoff %s, with the reason. Held values are never in the paid totals." % cutoff,
         "source": {"kind": "csv", "file": "held_chain.csv"},
         "columns": [{"name": "chain", "caption": "Held chain", "datatype": "string"},
                     fld("payer", hidden=True), {"name": "svc_month", "caption": "Service month", "datatype": "string", "hidden": True},
                     fld("provider", hidden=True), {"name": "hold", "caption": "Hold code", "datatype": "string",
                                                     "value_labels": {k: v for k, v in (model.get("hold_code_meanings") or {}).items()}},
                     {"name": "held_v", "caption": "Held source amount (row, USD)", "datatype": "decimal", "hidden": True, "summarize": "sum"}],
         "measures": [meas("held_chains", "count_rows(Held chain)", "integer"), meas("held_amount", "sum(Held chain.held_v)", "currency:USD:2")],
         "hierarchies": [],
         "rows": [{"chain": r["chain"], "payer": r["payer"], "svc_month": r["svc_month"], "provider": r.get("provider"), "hold": r.get("hold"),
                   "held_v": usd(r.get("held_source_amount"))} for r in ch]},
    ]
    claim = table(ir, "Claim")
    # The all-member denominator, explicit and separately named, as Studio offers it when PMPM is refused by a
    # claim-only dimension (Specialty, Provider, Bill kind): each group's numerator over every member's member months.
    for base, fid, cap in (("pmpm", "pmpm_allmm", "PMPM contribution (all-member denominator)"),):
        b0 = next(m for m in claim["measures"] if m["name"] == base)
        mc = json.loads(json.dumps(b0))
        mc.update(name=fid, caption=cap, den_all=True)
        mc["description"] = ("Paid in each group divided by ALL member months in scope for the same period, payer and filters. The "
                             "denominator is not split by Provider, Specialty or any claim column (REMOVEFILTERS), so this is the "
                             "group's contribution to the overall PMPM, not a rate for that group's own members. The contributions "
                             "add up to the overall PMPM. Studio computes the same measure.")
        mc["derpy"].update(unit="USD per member month, all members in scope", approval="proposed", origin="derived",
                           formula_note="SUM([Paid amount (settled)]) / CALCULATE(SUM([Member months (any day)]), REMOVEFILTERS(claim-only tables))",
                           pairings=[], how_to_use=[], breaks=[],
                           caveats=["Not a per-specialty-member rate: the denominator is every member in scope."])
        claim["measures"].insert(claim["measures"].index(b0) + 1, mc)
    for m in claim["measures"]:
        if m["name"] in ("paid", "allowed", "billed", "claim_events", "pmpm", "pmpm_allmm") and m["derpy"].get("holds"):
            m["derpy"]["hold_attr"] = "claim chain"
    ir["holds"] = [{"attr": "claim chain", "code": r.get("hold"), "reason": (model.get("hold_code_meanings") or {}).get(r.get("hold"), ""),
                    "keys": {"payer": r["payer"], "month": r["svc_month"]}} for r in ch]
    R = lambda ft, fc, tt, tc, active=True, role=None: {"from_table": ft, "from_column": fc, "to_table": tt, "to_column": tc,
                                                        "cardinality": "many_to_one", "active": active, "cross_filter": "single", "role": role}
    ir["relationships"] = [R("Member month", "member_key", "Member", "member_key"), R("Member month", "payer", "Payer", "payer"),
                           R("Member month", "month", "Calendar", "month", role="coverage month"),
                           R("Member month", "plan", "Plan", "plan"), R("Member month", "age_band", "Age band", "age_band"),
                           R("Claim", "member_key", "Member", "member_key"), R("Claim", "payer", "Payer", "payer"),
                           R("Claim", "provider", "Provider", "provider"),
                           R("Claim", "plan_on_svc", "Plan", "plan", role="plan on service date"),
                           R("Claim", "age_band_on_svc", "Age band", "age_band", role="age band on service date"),
                           R("Claim", "svc_month", "Calendar", "month", role="service month (period anchor)"),
                           R("Claim", "paid_month", "Calendar", "month", active=False, role="paid month (role-playing)"),
                           R("Held chain", "payer", "Payer", "payer"), R("Held chain", "svc_month", "Calendar", "month"),
                           R("Held chain", "provider", "Provider", "provider")]
    for f in model["sem_fields"]:
        if f.get("status") != "built" or f["role"] == "filter":
            if f["role"] == "filter":
                ir["inventory"]["opaque"].append({"item": "filter %s" % f["id"], "why": "saved filters aren't model objects in either tool; "
                                                  "apply it as a report or data source filter", "kept": f.get("formula")})
            elif f.get("status") in ("exploration", "deprecated", "not_built"):
                ir["inventory"]["opaque"].append({"item": "field %s (%s)" % (f["id"], f["status"]), "why": "not a built field; not exported"})
    if not include_rows:
        for t in ir["tables"]:
            t.pop("rows", None)
    return ir


def _col(t, n):
    return next(c for c in t["columns"] if c["name"] == n)


def _studio_fmt(f):
    if f.get("datatype") == "money":
        return "currency:USD:0" if "cents" in (f.get("unit") or "") else "currency:USD:2"
    if f.get("datatype") == "integer":
        return "integer"
    if f.get("datatype") == "ratio":
        return "decimal:2"
    if f.get("datatype") == "date":
        return "date"
    return None


def _studio_ctx(o, f, paths, ctx, pairs, meanings, holds):
    notes = ctx.get(f["id"], [])
    o.setdefault("caption", f["name"])
    o["description"] = f.get("meaning")
    if paths.get(f["id"]):
        o["folder"] = paths[f["id"]]
    unit = f.get("unit") or None
    if unit and "integer cents" in unit:   # the export converts cents to dollars (usd() above), so its unit says dollars
        unit = unit.replace("USD (integer cents)", "USD").replace("integer cents", "USD")
    o["derpy"] = {"unit": unit, "sensitivity": f.get("sensitivity"), "origin": f.get("origin"),
                  "approval": f.get("approval"), "owner": f.get("owner"), "grain": f.get("grain") or None,
                  "how_to_use": [n["text"] for n in notes if n["kind"] == "how_to_use"],
                  "caveats": [n["text"] for n in notes if n["kind"] == "caveat"],
                  "breaks": [n["text"] for n in notes if n["kind"] == "breaks"],
                  "pairings": pairs.get(f["id"], []), "holds": holds.get(f["id"]) or None}
    if meanings.get(f["id"]) and f["role"] != "measure":
        o["value_labels"] = meanings[f["id"]]


def _semantic_holds(export, kind=None):
    """{attribute: open holds} from export_model's hold_counts, summed over codes (C97R2-05, Antigravity: rows carry n;
    reading count dropped every hold, and one code per attribute overwrote the others). Given `kind`, only that kind's
    rows count (C97R3-04: member's holds on stage_code aren't claim's); a row with no kind, from an older export, counts
    for every kind."""
    out = {}
    for h in export.get("hold_counts", []):
        if kind is not None and isinstance(h, dict) and h.get("kind") not in (None, "", kind):
            continue
        if isinstance(h, dict) and (h.get("attr") or h.get("field")):
            a = h.get("attr") or h.get("field")
            out[a] = out.get(a, 0) + int(h.get("n", h.get("count")) or 0)
    return out


def ir_from_semantic(export, audience="internal"):
    """kernel/semantic_layer.export_model() -> IR (one table per entity kind, measures from local.sem.aggregation)."""
    ir = new_ir("DERPYBase semantic model", audience=audience, origin={"kind": "derpy", "generated_from": export.get("generated_from")})
    kinds = {}
    for f in export["fields"]:
        kinds.setdefault(f["entity_kind"], []).append(f)
    paths = {p["field"]: p["path"] for p in export.get("display_paths", [])}
    ctx = {}
    for n in export.get("context", []):
        ctx.setdefault(n["subject"], []).append(n)
    vals = {}
    for v in export.get("dimension_values", []):
        vals.setdefault(v["dim_field"], {})[v["dim_value"]] = v.get("value_meaning") or v.get("label")
    pairs = {}
    for p in export.get("pairings", []):
        pairs.setdefault(p["from_field"], []).append({"kind": p["kind"], "to": p["to_field"], "reason": p["reason"]})
    for kind, fs in sorted(kinds.items()):
        holds = _semantic_holds(export, kind)
        t = {"name": kind, "columns": [{"name": "entity", "datatype": "string", "caption": "%s key" % kind, "hidden": True}],
             "measures": [], "hierarchies": [], "source": {"kind": "csv", "file": "%s.csv" % kind}}
        # C97R3-04: one column per stored attribute (the kind's CSV and the M query name columns by attribute), named
        # casefold-uniquely. Dimensions claim their attribute first, so a measure over the same attribute sums the
        # dimension's column whichever sorts first; a field that can't have a column of its own is listed, never dropped.
        taken, col_of, cname, skipped = {"entity"}, {"entity": "entity"}, {}, {}
        # A hidden column several measures sum takes the narrowest of their sensitivities, settled before any of them
        # makes it (PR 130 review, Codex CB03: public and restricted sums of one attribute gave the column the first
        # one's, so the list order decided whether the public file showed the attribute)
        msens, dim_of = {}, {}
        for f in fs:
            if f["role"] == "measure":
                msens.setdefault(f["source_attr"], set()).add(f.get("sensitivity") or "internal")
            elif f["source_attr"].casefold() != "entity":
                dim_of.setdefault(f["source_attr"], f)   # the dimension that claims the column (first, as below)
        for src, ss in sorted(msens.items()):
            if len(ss) > 1:
                order = ", ".join(sorted(ss, key=lambda x: AUDIENCE.get(x, 1)))
                d = dim_of.get(src)
                # PR130-R2-AG-04 (Antigravity): with a dimension on the attribute, the measures sum ITS column
                why = ("the measures that sum it carry different sensitivities (%s); they sum dimension %s's column, which "
                       "keeps that dimension's sensitivity (%s)" % (order, d["field"], d.get("sensitivity") or "internal")) if d else \
                      ("the measures that sum it carry different sensitivities (%s); the column takes the narrowest until "
                       "they agree" % order)
                ir["inventory"]["unresolved"].append({"item": "column %s.%s sensitivity" % (kind, src), "why": why})
        # PR125-R7 (Codex): Power BI names a column by its caption, so captions are casefold-unique too, and a
        # hidden column (whose caption is its name) takes a name no caption holds: two 'Ref' labels, or a label
        # 'member_id_2' beside a join column member_id_2, wrote two same-named columns and reimport joined the wrong one.
        caps, cap_of = {("%s key" % kind).casefold()}, {}

        def free(name, also=()):
            n, i = name, 2
            while n.casefold() in taken or n.casefold() in also:
                n, i = "%s_%d" % (name, i), i + 1
            taken.add(n.casefold())
            return n

        def free_cap(label):
            n, i = label, 2
            while n.casefold() in caps:
                n, i = "%s_%d" % (label, i), i + 1
            caps.add(n.casefold())
            return n
        for f in fs:
            src = f["source_attr"]
            if f["role"] == "measure":
                continue
            if src.casefold() == "entity":
                skipped[f["field"]] = "it reads a stored attribute named entity, which the %s key column already carries" % kind
            elif src in col_of:
                skipped[f["field"]] = "it reads %s, which column %s already carries" % (src, col_of[src])
            else:
                col_of[src] = cname[f["field"]] = free(f["field"])
                cap_of[f["field"]] = free_cap(f["label"] or f["field"])
        for f in fs:
            src = f["source_attr"]
            if f["field"] in skipped:
                ir["inventory"]["unresolved"].append({"item": "field %s.%s" % (kind, f["field"]), "why": skipped[f["field"]]})
                continue
            notes = ctx.get("field:" + f["field"], [])
            derpy = {"unit": f.get("unit"), "sensitivity": f.get("sensitivity"), "origin": f.get("origin"), "approval": f.get("approval"),
                     "how_to_use": [n["text"] for n in notes if n["kind"] == "how_to_use"],
                     "caveats": [n["text"] for n in notes if n["kind"] == "caveat"],
                     "breaks": [n["text"] for n in notes if n["kind"] == "breaks"],
                     "pairings": pairs.get(f["field"], []), "holds": holds.get(src) or None,
                     "hold_attr": src}
            if f["role"] == "measure":
                if src.casefold() == "entity":
                    ir["inventory"]["unresolved"].append({"item": "field %s.%s" % (kind, f["field"]), "why":
                                                          "it reads a stored attribute named %s, which the %s key column already carries" % (src, kind)})
                    continue
                if src not in col_of:
                    col_of[src] = free(src, caps)
                    caps.add(col_of[src].casefold())
                    c = {"name": col_of[src], "datatype": "decimal" if f["aggregation"] == "sum" else "string", "hidden": True,
                         "summarize": "sum" if f["aggregation"] == "sum" else "none",
                         # as readable as its measure: with no sensitivity it read as internal, so a public file kept the
                         # measure and left out the column it sums (C97R3-02's broken reference; now the measure is refused)
                         "derpy": {"sensitivity": max(msens[src], key=lambda x: AUDIENCE.get(x, 1))}}
                    if col_of[src] != src:
                        c["source_column"] = src
                    t["columns"].append(c)
                agg = {"sum": "sum", "count_distinct": "count_distinct"}.get(f["aggregation"])
                t["measures"].append({"name": f["field"], "caption": f["label"] or f["field"], "description": f.get("meaning"),
                                      "folder": paths.get(f["field"]), "formula": "%s(%s.%s)" % (agg, kind, col_of[src]) if agg else None,
                                      "format": "currency:USD:2" if f.get("unit") == "USD" else "integer", "derpy": derpy})
            else:
                if cname[f["field"]] != f["field"]:
                    derpy["field"] = f["field"]     # the field's own name, where a key or another field held it
                t["columns"].append({"name": cname[f["field"]], "source_column": src, "caption": cap_of[f["field"]],
                                     "datatype": {"date": "date", "decimal": "decimal", "integer": "int64"}.get(f.get("datatype"), "string"),
                                     "description": f.get("meaning"), "folder": paths.get(f["field"]),
                                     "value_labels": vals.get(f["field"]), "derpy": derpy})
        ups = {cname[f["field"]]: [cname[p] for p in (f.get("hierarchy_parent") or "").split("|") if p in cname]
               for f in fs if f["field"] in cname}

        def chains(leaf, seen=()):   # every root-to-leaf path through the hierarchy_parent rows (a day has a week and a month path)
            ps = [p for p in ups.get(leaf, []) if p not in seen]
            return [c + [leaf] for p in ps for c in chains(p, seen + (leaf,))] or [[leaf]]
        has_child = {p for v in ups.values() for p in v}
        for f in fs:
            leaf = cname.get(f["field"])
            if ups.get(leaf) and leaf not in has_child:
                for levels in chains(leaf):
                    t["hierarchies"].append({"name": " > ".join(levels), "levels": levels})
        ir["tables"].append(t)
    for r in export.get("relationships", []):
        if r.get("role") or r["from_kind"] not in kinds or r["to_kind"] not in kinds:
            continue
        ft = table(ir, r["from_kind"])
        # PR125-R5-AG-01: join on the column that reads the join attribute (a column's own name only counts when it has
        # no source_column). A new join column gets a name casefold-unique among the names and captions (its caption is its
        # name, and Power BI names a column by caption: PR125-R7), so it never doubles a field's column.
        fc = next((c for c in ft["columns"] if (c.get("source_column") or c["name"]) == r["join_from"]), None)
        if fc is None:
            have, n, i = {x.casefold() for c in ft["columns"] for x in (c["name"], caption(c))}, r["join_from"], 2
            while n.casefold() in have:
                n, i = "%s_%d" % (r["join_from"], i), i + 1
            fc = {"name": n, "datatype": "string", "hidden": True}
            if n != r["join_from"]:
                fc["source_column"] = r["join_from"]
            ft["columns"].append(fc)
        ir["relationships"].append({"from_table": r["from_kind"], "from_column": fc["name"], "to_table": r["to_kind"],
                                    "to_column": "entity", "cardinality": "many_to_one", "active": True, "cross_filter": "single"})
    return ir


# ------------------------------------------------------------------------------------------------ reference results (witness)

def _hkey(v):
    """A value as a dictionary key with the scan's '==': unhashable values (a list) compare by their repr."""
    try:
        hash(v)
        return v
    except TypeError:
        return ("unhashable", repr(v))


def evaluate(ir, measure, by=None):
    """Reference evaluator for the typed vocabulary over the IR's rows: the numbers a correct native workbook must
    show, grouped by one dimension column ('Table.column') reached along active many-to-one relationships. Returns
    {group value: {"value", "state"}} with Codex 929's states. Every row of the dimension table appears, so a group
    with no eligible facts shows as 'no eligible result' rather than vanishing."""
    t, m = _find_measure(ir, measure)
    tree = parse_formula(ir, m["formula"])
    groups = None
    if by:
        bt, bc = _find_col(ir, by)
        groups = sorted({r.get(bc["name"]) for r in bt.get("rows") or []}, key=str)
        if bt["name"] in chasm_tables(ir, m):   # the workbook returns BLANK here and the state measure says refused
            return {g: {"value": None, "state": "refused"} for g in groups}
    den_all = by and m.get("den_all") and tree["op"] == "ratio" and bt["name"] not in _reach(ir, _tree_tables(ir, tree["args"][1]))

    # Dictionaries built once (NB70: each group re-filtered every fact row, and each row scanned the dimension: O(N^3)).
    by_key, by_group = {}, {}

    def dim_index(col):   # the first dimension row for each key, as the scan's next() found it
        if col not in by_key:
            idx = by_key[col] = {}
            for x in bt.get("rows") or []:
                idx.setdefault(_hkey(x.get(col)), x)
        return by_key[col]

    hop_index, paths = {}, {}

    def path_to(fact):
        """The active many-to-one hops from `fact` to the dimension table, shortest first (C97R3-03, Antigravity: one
        hop only, so Claim -> Provider -> Clinic raised 'Claim doesn't reach Clinic.region')."""
        if fact not in paths:
            prev, todo = {fact: None}, [fact]
            while todo and bt["name"] not in prev:
                nxt = []
                for n in todo:
                    for r in _rels(ir):
                        if r["from_table"] == n and r.get("active", True) and r["to_table"] not in prev:
                            prev[r["to_table"]] = r
                            nxt.append(r["to_table"])
                todo = nxt
            if bt["name"] not in prev:
                raise ValueError("%s doesn't reach %s" % (fact, by))
            hops, n = [], bt["name"]
            while prev[n] is not None:
                hops.insert(0, prev[n])
                n = prev[n]["from_table"]
            paths[fact] = hops
        return paths[fact]

    def hop_rows(tname, col):
        if (tname, col) not in hop_index:
            idx = hop_index[(tname, col)] = {}
            for x in table(ir, tname).get("rows") or []:
                idx.setdefault(_hkey(x.get(col)), x)
        return hop_index[(tname, col)]

    def path_value(fact, row):
        if not by:
            return None
        if fact["name"] == bt["name"]:
            return row.get(bc["name"])
        hops = path_to(fact["name"])
        for i, r in enumerate(hops):
            idx = dim_index(r["to_column"]) if i == len(hops) - 1 else hop_rows(r["to_table"], r["to_column"])
            row = idx.get(_hkey(row.get(r["from_column"])))
            if row is None:
                return None
        return row.get(bc["name"])

    def group_rows(fact, g):
        if fact["name"] not in by_group:
            idx = by_group[fact["name"]] = {}
            for r in fact.get("rows") or []:
                idx.setdefault(_hkey(path_value(fact, r)), []).append(r)
        return by_group[fact["name"]].get(_hkey(g), [])

    def calc(node, g):
        op = node["op"]
        if op == "measure":
            sub = next(mm for _t, mm in _all_measures(ir) if mm["name"] == node["measure"])
            return calc(parse_formula(ir, sub["formula"]), g)
        if op == "ratio":
            a, b2 = calc(node["args"][0], g), calc(node["args"][1], None if node is tree and den_all else g)
            return None if not b2 else (a or 0) * node.get("scale", 1) / b2   # a denominator with no numerator rows is a real 0 (DAX: '+ 0')
        fact = table(ir, node["table"])
        rows = list(fact.get("rows") or []) if g is None or not by else group_rows(fact, g)
        if op == "count_rows":
            return len(rows) or None
        vals = [r.get(node["column"]) for r in rows if r.get(node["column"]) is not None]
        if not vals:
            return None
        return {"sum": lambda v: sum(v), "count_distinct": lambda v: len(set(v)), "min": min, "max": max}[op](vals)

    def attrs(node, mm):
        out_ = {(mm.get("derpy") or {}).get("hold_attr")}
        if node["op"] == "measure":
            sub = next(x for _t, x in _all_measures(ir) if x["name"] == node["measure"])
            out_ |= attrs(parse_formula(ir, sub["formula"]), sub)
        for a in node.get("args", []):
            out_ |= attrs(a, {})
        return out_
    mine_attrs = attrs(tree, m) - {None}   # a ratio is partial when either side is
    placed = hold_dims(ir)
    unplaced = by and bt["name"] in unplaced_tables(ir, m)

    rolled = {}   # (placed column, its value) -> the set of group values on those dimension rows

    def in_group(h, g):
        # roll the hold's key up through the dimension it's placed on (month -> that month's year), as the
        # holds table's relationship does in DAX (BEAST-Claude 434 #4: the DAX was right, the witness wasn't)
        if not by:
            return True
        for k, v in h["keys"].items():
            if placed.get(k, (None,))[0] == bt["name"]:
                col = placed[k][1]
                if col not in rolled:
                    rolled[col] = {}
                    for r in bt.get("rows") or []:
                        rolled[col].setdefault(_hkey(r.get(col)), set()).add(_hkey(r.get(bc["name"])))
                return _hkey(g) in rolled[col].get(_hkey(v), ())
        return h["keys"].get(bc["name"]) == g
    out = {}
    for g in (groups if by else [None]):
        v = calc(tree, g)
        mine = [h for h in ir.get("holds") or [] if h.get("attr") in mine_attrs]
        held = [h for h in mine if in_group(h, g)] if not unplaced else []
        state = ("unknown" if unplaced and mine else "partial" if held else "no eligible result" if v is None
                 else "confirmed zero" if v == 0 else "confirmed")
        out["(all)" if g is None else g] = {"value": v, "state": state}
    return out


def witness(ir, requests):
    """Expected results to check a target against once it's opened: [{"measure", "by", "results"}]. Compare on
    canonical values and states before formatted text (Codex 929)."""
    return {"by": VERSION, "synthetic": ir.get("synthetic", False), "model": ir["name"],
            "note": "Reference results from the DERPY typed formulas over the exported rows. Open the file in the target, "
                    "build the same grouping, and compare values and states. " + OPENED,
            "checks": [{"measure": m, "by": by, "precision": _precision(ir, m), "results": evaluate(ir, m, by)} for m, by in requests]}


def _precision(ir, measure):
    """What 'equal' means per target (Codex 979, BEAST-Claude 444): compare at this precision, then at the display format."""
    _t, m = _find_measure(ir, measure)
    tree = parse_formula(ir, m["formula"]) if m.get("formula") else None
    if tree and tree["op"] == "ratio":
        return {"powerbi": "double (both sides converted to DOUBLE before DIVIDE)", "tableau": "double (real)",
                "compare": "relative difference under 1e-9"}
    types = {column(table(ir, tn), cn)["datatype"] for tn, cn in _tree_cols(ir, tree)} if tree else set()
    if "decimal" in types:
        return {"powerbi": "fixed decimal (4 places; exact for cents)", "tableau": "real", "compare": "exact to the cent"}
    return {"powerbi": "exact", "tableau": "exact", "compare": "exact"}


def _tree_cols(ir, tree):
    if tree["op"] == "measure":
        sub = next(mm for _t, mm in _all_measures(ir) if mm["name"] == tree["measure"])
        return _tree_cols(ir, parse_formula(ir, sub["formula"])) if sub.get("formula") else []
    if tree["op"] == "ratio":
        return [x for a in tree["args"] for x in _tree_cols(ir, a)]
    return [(tree["table"], tree["column"])] if tree.get("column") else []
