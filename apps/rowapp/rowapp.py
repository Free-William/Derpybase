# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""rowapp: one generic engine that turns a pack of rows into an app.

A pack is a folder of CSVs and nothing else:
  app.csv         key,value        title, subtitle, accent colour, today's date for the demo
  dictionary.csv  attr,meaning,type,unit,allowed,blank_meaning,owner   (the gate: kernel rule C3)
  rows.csv        batch,learned_at,entity,attr,value,source,origin,valid_from
                  every fact, link (edge:* entities, kernel rule C5) and change, in the order it was learned
  rules.csv       attr,from,to,requires,message   allowed state changes; '*' matches any state
  computed.csv    kind,name,label,expr            derived fields, in the small expression language below
  views.csv       id,label,kind,entity_kind,group_by,columns,filter,sort,extra
  docs.csv        doc,label,subject_kind,id,under,block,kind,filter,rank,limit,text   (optional) documents written
                  from approved rows for one chosen entity, the subject: a resume for one posting, say
  app.csv may carry `extends`, the folder of a pack this one stacks on (relative to this pack). The lower pack's
                  files are read first and this pack's are laid over them under the depth rule below: it may add
                  fields, widen a field's allowed values, add rules, computed fields and documents, and add or replace
                  views. It can never change what a field means. So a profile is a few CSVs on a general pack.
  *.depth.csv     (optional) app.depth.csv, dictionary.depth.csv, computed.depth.csv, views.depth.csv: the fields
                  and views that go with a pack's synthetic sample depth (invented extra fields and rows that make the
                  sample worth exploring). Kept apart from the app definition, like make_sample.py and rows.csv, and
                  used only with the pack's own sample rows. A depth view with an existing id replaces that view.

The engine stages every batch through the reference kernel's gate (kernel/derpybase_mini.py: one door,
dictionary as gate, holds, replace and archive, two clocks), adds one gate of its own (state changes must follow
rules.csv, or they are held as HOLD-TRANSITION), and writes one self-contained HTML page: shell.html plus the
store as JSON. The page renders every view from rows, time-travels on recorded time, and runs the same gate on a
proposed change. Nothing in this file knows what a ticket, a customer or an invoice is.

Expressions (rules.csv requires, computed.csv expr, views.csv filter) are a tiny, safe subset: names are the
entity's fields, literals, + - * /, comparisons, and/or/not, and these functions: today(), days(a, b),
coalesce(a, b, ...), iff(cond, a, b), num(x), incoming(kind), count_in(kind[, attr, value]),
sum_in(kind, attr[, fattr, fvalue]), out(kind) (the target of this entity's link of that kind), hours(a, b),
get(entity, attr), concat(a, b, ...), since(attr) (when the current value of attr was learned: the store's clock),
count_out(kind[, attr, value]) (this entity's links of that kind, optionally only to targets whose attr is value),
month(date) ('2023-03-13' -> 'Mar 2023'),
found(quote, text) (the quote stands in the text word for word, so a rule can refuse a paraphrase).
shell.html implements the same language for the browser; test_rowapp.py checks that both agree.
Documents add three functions that only mean something beside a subject: wanted(kind) (the subject links to this
entity), overlap(mine, theirs) (how many of this entity's `mine` targets the subject links to by `theirs`) and
parent() (the entity of the docs.csv row this one sits under).
"""
import ast
import csv
import datetime as dt
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402

POLICY = {"name": "rowapp-pack-v1", "auto_approve": ("observed", "supplied")}


def read_csv(path, required=True):
    if not os.path.exists(path):
        if required:
            raise SystemExit("missing pack file: %s" % path)
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [{kk: (v if v is not None else "") for kk, v in r.items()} for r in csv.DictReader(f)]


# ---------------------------------------------------------------- expressions
class Expr:
    """Parse once with Python's ast, allow only a whitelist of node types, evaluate against an entity."""
    OK = (ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub, ast.BinOp, ast.Add, ast.Sub,
          ast.Mult, ast.Div, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Name, ast.Load,
          ast.Constant, ast.Call)
    FUNCS = {"today", "days", "hours", "coalesce", "iff", "num", "incoming", "count_in", "sum_in", "out", "get", "concat", "since", "count_out", "month",
             "wanted", "overlap", "parent", "abs", "param", "me", "found"}

    def __init__(self, src):
        self.src = src
        self.tree = ast.parse(src, mode="eval")
        for node in ast.walk(self.tree):
            if not isinstance(node, self.OK):
                raise ValueError("expression %r uses %s, which is not allowed" % (src, type(node).__name__))
            if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Name) or node.func.id not in self.FUNCS):
                raise ValueError("expression %r calls an unknown function" % src)

    def __call__(self, ent, ctx):
        return self._ev(self.tree.body, ent, ctx)

    def _ev(self, n, e, c):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return e.get(n.id, "")
        if isinstance(n, ast.BoolOp):
            vals = [self._ev(v, e, c) for v in n.values]
            return all(vals) if isinstance(n.op, ast.And) else any(vals)
        if isinstance(n, ast.UnaryOp):
            v = self._ev(n.operand, e, c)
            return (not v) if isinstance(n.op, ast.Not) else -num(v)
        if isinstance(n, ast.BinOp):
            a, b = num(self._ev(n.left, e, c)), num(self._ev(n.right, e, c))
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            return a / b if b else 0
        if isinstance(n, ast.Compare):
            left = self._ev(n.left, e, c)
            for op, rn in zip(n.ops, n.comparators):
                right = self._ev(rn, e, c)
                if not cmp(op.__class__.__name__, left, right):
                    return False
                left = right
            return True
        if isinstance(n, ast.Call):
            a = [self._ev(x, e, c) for x in n.args]
            return call(n.func.id, a, e, c)
        raise ValueError(self.src)


def num(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    try:
        return float(v) if "." in str(v) else int(v)
    except (TypeError, ValueError):
        return 0


def cmp(op, a, b):
    if a == "" or b == "":   # a blank equals only a blank; it is never zero
        a, b = str(a), str(b)
    elif isinstance(a, (int, float)) or isinstance(b, (int, float)):
        a, b = num(a), num(b)
    else:
        a, b = str(a), str(b)
    return {"Eq": a == b, "NotEq": a != b, "Lt": a < b, "LtE": a <= b, "Gt": a > b, "GtE": a >= b}[op]


def days(a, b):
    try:
        return (dt.date.fromisoformat(str(b)[:10]) - dt.date.fromisoformat(str(a)[:10])).days
    except ValueError:
        return ""


def hours(a, b):
    try:
        x, y = (dt.datetime.fromisoformat(str(v)[:16] if "T" in str(v) else str(v)[:10] + "T00:00") for v in (a, b))
        return math.floor((y - x).total_seconds() / 360 + 0.5) / 10   # half up, as the browser rounds
    except ValueError:
        return ""


def call(f, a, e, c):
    if f == "today":
        return c["today"]
    if f == "days":
        return days(a[0], a[1])
    if f == "hours":
        return hours(a[0], a[1])
    if f == "concat":   # formatted as the browser does: 2.0 -> "2", True -> "true"
        return "".join("true" if x is True else "false" if x is False else
                       str(int(x)) if isinstance(x, float) and x.is_integer() else str(x) for x in a)
    if f == "get":
        return c["ents"].get(a[0], {}).get(a[1], "")
    if f == "month":   # '2023-03-13' -> 'Mar 2023'
        try:
            d = dt.date.fromisoformat(str(a[0])[:10])
            return "%s %d" % ("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[d.month - 1], d.year)
        except ValueError:
            return ""
    if f == "me":   # the person acting (the page's user switcher); blank in a build
        return c.get("me", "")
    if f == "abs":   # BLEND
        return abs(num(a[0]))
    if f == "param":   # a tunable from app.csv (tolerances, thresholds), so rules keep numbers out of code
        return num(c.get("app", {}).get(a[0], ""))
    if f == "since":
        return e.get("_since", {}).get(a[0], "")
    if f == "found":   # is the quote in the text, word for word? Runs of spaces, tabs and line ends count as one space
        q, text = (" ".join(x for x in re.split(r"[ \t\r\n]+", str(v)) if x) for v in a[:2])
        return bool(q) and q in text
    if f == "coalesce":
        return next((x for x in a if x not in ("", None)), "")
    if f == "iff":
        return a[1] if a[0] else a[2]
    if f == "num":
        return num(a[0])
    if f in ("count_out", "wanted", "overlap", "parent"):
        outs = lambda x, kind: [ed.get("to") for ed in c["outgoing"].get(x, []) if ed.get("kind") == kind]  # noqa: E731
        if f == "count_out":   # compared as the browser formats values, as concat() does
            return len([t for t in outs(e["id"], a[0])
                        if len(a) < 3 or call("concat", [c["ents"].get(t, {}).get(a[1], "")], e, c) == call("concat", [a[2]], e, c)])
        if f == "parent":
            return c.get("parent", "")
        theirs = outs(c.get("subject", ""), a[-1])
        return int(e["id"] in theirs) if f == "wanted" else len(set(outs(e["id"], a[0])) & set(theirs))
    if f == "out":
        return next((ed.get("to") for ed in c["outgoing"].get(e["id"], []) if ed.get("kind") == a[0]), "")
    kids = [c["ents"][s] for s in c["incoming"].get((e["id"], a[0]), []) if s in c["ents"]]
    if f == "incoming":
        return len(kids)
    if f == "count_in":
        return len([x for x in kids if len(a) < 3 or str(x.get(a[1], "")) == str(a[2])])
    if f == "sum_in":
        return sum(num(x.get(a[1], 0)) for x in kids if len(a) < 4 or str(x.get(a[2], "")) == str(a[3]))
    raise ValueError(f)


# ---------------------------------------------------------------- state
def state(conn, at=None, approved=False):
    """Entities as dicts of current values (or as believed at recorded time `at`), plus incoming link index.
    approved=True keeps only approved values: a proposed value is left out, and the approved value it displaced
    (if any) still stands."""
    q = "SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at FROM "
    if at:
        rows = k.believed(conn, at)
    elif approved:   # per key, the newest approved row that only proposals have replaced since (any number of them)
        rows, chain = [], {}
        for r in conn.execute(q + "store ORDER BY stmt_id"):
            chain.setdefault((r[0], r[1], r[5]), []).append(r)
        for versions in chain.values():
            for r in reversed(versions):
                if r[3] == "approved":
                    rows.append(r)
                if r[3] != "proposed":
                    break
    else:
        rows = conn.execute(q + "current").fetchall()
    ents, edges = {}, {}
    for ent, attr, value, _ap, _or, _vf, _vt, learned in rows:
        if ent.startswith("term:"):
            continue
        if ent.startswith("edge:"):
            if _ap == "approved":   # a proposed link is a suggestion: it counts for nothing until someone approves it
                edges.setdefault(ent, {})[attr] = value
        else:
            e = ents.setdefault(ent, {"id": ent, "_since": {}})
            e[attr] = value if value is not None else ""
            e["_since"][attr] = learned
    incoming, outgoing = {}, {}
    for ed in [ed for ed in edges.values() if ed.get("from") and ed.get("kind") and ed.get("to")]:
        incoming.setdefault((ed.get("to"), ed.get("kind")), []).append(ed.get("from"))
        outgoing.setdefault(ed.get("from"), []).append(ed)
    return ents, incoming, outgoing


def compute(ents, ctx, computed):
    """Fill every computed field, in computed.csv order, so a later field can use an earlier one."""
    out = {}
    for cf in computed:
        ex = Expr(cf["expr"])
        for e in ents.values():
            if e.get("kind") == cf["kind"]:
                out[(e["id"], cf["name"])] = e[cf["name"]] = ex(e, ctx)
    return out


def show(v):
    return str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)


def write_docs(conn, docs, computed, today):
    """Documents from approved rows only. Returns {doc: {label, subject_kind, subjects: {entity: [line, ...]}}}; a
    line is {block, text, src}, where src is the entity the line was written from, so a reader can ask it why."""
    ents, incoming, outgoing = state(conn, approved=True)
    ctx = {"today": today, "ents": ents, "incoming": incoming, "outgoing": outgoing}
    compute(ents, ctx, computed)

    def fill(text, e, c):
        """None when the line has placeholders and every one of them is blank: an empty line is never written."""
        parts = text.split("{")
        vals = [show(Expr(p.split("}", 1)[0])(e, c)) for p in parts[1:]]
        if vals and not any(v.strip() for v in vals):
            return None
        return parts[0] + "".join(v + p.split("}", 1)[1] for v, p in zip(vals, parts[1:]))

    def prune(out):
        """A heading with nothing written under it before the next heading of its level or higher is dropped."""
        lvl = {"h1": 1, "h2": 2, "h3": 3}
        return [x for i, x in enumerate(out) if x["block"] not in lvl or any(
            y["block"] not in lvl for y in next(([out[i + 1:j]] for j in range(i + 1, len(out))
                                                  if out[j]["block"] in lvl and lvl[out[j]["block"]] <= lvl[x["block"]]),
                                                 [out[i + 1:]])[0]) or x["block"] == "h1"]

    def lines(rows, under, c):
        out = []
        for r in [r for r in rows if r["under"] == under]:
            if r["kind"]:
                es = [e for e in ents.values() if e.get("kind") == r["kind"] and (not r["filter"] or Expr(r["filter"])(e, c))]
                if r["rank"]:
                    es.sort(key=lambda e: (-num(Expr(r["rank"])(e, c)), e["id"]))
                es = es[:int(r["limit"])] if r["limit"] else es
            else:
                es = [ents[c["subject"]]] if not r["filter"] or Expr(r["filter"])(ents[c["subject"]], c) else []
            for e in es:
                text = fill(r["text"], e, c)
                if text is None:
                    continue
                out.append({"block": r["block"], "text": text, "src": e["id"]})
                out += lines(rows, r["id"], dict(c, parent=e["id"])) if r["id"] else []
        return out

    out = {}
    for name in dict.fromkeys(r["doc"] for r in docs):
        rows = [r for r in docs if r["doc"] == name]
        subjects = sorted(e["id"] for e in ents.values() if e.get("kind") == rows[0]["subject_kind"])
        out[name] = {"label": rows[0]["label"], "subject_kind": rows[0]["subject_kind"],
                     "subjects": {s: prune(lines(rows, "", dict(ctx, subject=s))) for s in subjects}}
    return out


def kernel_would_hold(staged, terms):
    """Predict which staged rows the kernel's gate will hold (blank with no meaning, code outside its domain, sources
    disagreeing about one key in the batch), so the transition gate never relies on a value that won't be stored."""
    vals = {}
    for r in staged:
        vals.setdefault((r["entity"], r["attr"], r["valid_from"]), set()).add(r["value"])
    out = set()
    for r in staged:
        t = terms.get(r["attr"], {})
        v = r["value"]
        if r["entity"].startswith("edge:"):
            continue
        if len(vals[(r["entity"], r["attr"], r["valid_from"])]) > 1:
            out.add(r["source_row"])
        elif (v is None or v.strip() == "") and not t.get("blank_meaning"):
            out.add(r["source_row"])
        elif v and v.strip() and t.get("type") == "code" and t.get("allowed") and \
                v not in [a.strip() for a in t["allowed"].split("|")]:
            out.add(r["source_row"])
    return out


def apply_computed(ents, ctx, computed):
    """computed fields, in computed.csv order, so rules can lean on them."""
    for cf in computed:
        ex = Expr(cf["expr"])
        for e in ents.values():
            if e.get("kind") == cf["kind"]:
                try:
                    e[cf["name"]] = ex(e, ctx)
                except Exception:
                    e[cf["name"]] = ""


def transition_gate(conn, staged, rules, today, terms=None, computed=None, app=None):
    """The engine's own gate: a change to a ruled attribute must match a rules.csv row, and that row's `requires`
    must hold on the entity as it would be after the batch, counting only rows that will actually be stored.
    One source's change to one entity is one unit: if any part of it is held (here or by the kernel), the rest waits.
    Returns (rows to stage, holds)."""
    terms = terms or {}
    ruled = {r["attr"] for r in rules}
    kheld = kernel_would_hold(staged, terms)
    ents, incoming, outgoing = state(conn)
    after, new_edges = {}, {}
    for r in staged:
        if r["source_row"] in kheld:
            continue
        if r["entity"].startswith("edge:"):   # links in this batch count in the after state
            new_edges.setdefault(r["entity"], {})[r["attr"]] = r["value"]
            continue
        e = after.setdefault(r["entity"], dict(ents.get(r["entity"], {"id": r["entity"], "_since": {}})))
        e[r["attr"]] = r["value"]
        e["_since"] = dict(e.get("_since", {}), **{r["attr"]: r["learned_at"]})
    inc2 = {k2: list(v) for k2, v in incoming.items()}
    out2 = {k2: list(v) for k2, v in outgoing.items()}
    for ed in new_edges.values():
        inc2.setdefault((ed.get("to"), ed.get("kind")), []).append(ed.get("from"))
        out2.setdefault(ed.get("from"), []).append(ed)
    allents = {i: dict(e) for i, e in {**ents, **after}.items()}
    ctx = {"today": today, "ents": allents, "incoming": inc2, "outgoing": out2, "app": app or {}}
    apply_computed(allents, ctx, computed or [])   # rules may use computed fields of the after state
    after = {i: allents[i] for i in after}
    keep, held = [], []
    for r in staged:
        first = r["entity"] not in ents or r["attr"] not in ents[r["entity"]]
        if r["source_row"] not in kheld and r["attr"] in ruled and first:
            # a first value of a ruled attr must match a '(new)' rule, if the pack has any, and pass every '(new)'
            # guard. "First" is per attribute, not per entity: a record made in one batch without its status, then
            # given status in the next, starts there too (it used to skip both the start rules and the transitions).
            starts = [x for x in rules if x["attr"] == r["attr"] and x["from"] == "(new)" and x.get("mode") != "guard"]
            if starts and not any(x["to"] in (r["value"], "*") and (not x["requires"] or
                                  Expr(x["requires"])(after.get(r["entity"], {}), ctx)) for x in starts):
                why = next((x["message"] for x in starts if x["to"] in (r["value"], "*") and x.get("message")), "")
                held.append((r, why or "a record can't start with %s %r" % (r["attr"], r["value"])))
                continue
            bad = next((x for x in rules if x["attr"] == r["attr"] and x["from"] == "(new)" and x.get("mode") == "guard"
                        and x["to"] in (r["value"], "*") and not Expr(x["requires"])(after.get(r["entity"], {}), ctx)), None)
            if bad:
                held.append((r, bad["message"] or "requires %s" % bad["requires"]))
                continue
        if r["source_row"] in kheld or r["attr"] not in ruled or r["entity"] not in ents \
                or r["attr"] not in ents[r["entity"]]:
            keep.append(r)   # the kernel holds it with its own code, or it isn't a transition (first values aren't)
            continue
        old = ents[r["entity"]][r["attr"]]
        if old == r["value"]:
            keep.append(r)
            continue
        match = [x for x in rules if x["attr"] == r["attr"] and x["from"] in (old, "*") and x["from"] != "(new)" and x["to"] in (r["value"], "*")]
        guards = [x for x in match if x.get("mode") == "guard"]   # guards must all hold, each with its own message
        match = [x for x in match if x.get("mode") != "guard"]
        bad_guard = next((x for x in guards if not Expr(x["requires"])(after.get(r["entity"], {}), ctx)), None)
        if match and bad_guard:
            held.append((r, bad_guard["message"] or "requires %s" % bad_guard["requires"]))
            continue
        if not match:
            held.append((r, "no rule allows %s from %r to %r" % (r["attr"], old, r["value"])))
            continue
        failing = [x for x in match if x["requires"] and not Expr(x["requires"])(after.get(r["entity"], {}), ctx)]
        if len(failing) == len(match):
            held.append((r, failing[0]["message"] or "requires %s" % failing[0]["requires"]))
            continue
        keep.append(r)
    blocked = {(r["entity"], r["source"]): why for r, why in held}
    for r in staged:
        if r["source_row"] in kheld:
            blocked.setdefault((r["entity"], r["source"]), "part of this change is held at the gate (%s)" % r["attr"])
    for r in [r for r in keep if (r["entity"], r["source"]) in blocked and r["source_row"] not in kheld]:
        keep.remove(r)
        held.append((r, "waits with this entity's held change: " + blocked[(r["entity"], r["source"])]))
    return keep, held


def lay_dictionary(base, over, name, what):
    """Lay one dictionary over another: a layer may add fields or widen a field's allowed values, nothing else."""
    out = list(base)
    for d in over:
        b = next((x for x in out if x["attr"] == d["attr"]), None)
        if b is None:
            out.append(d)
            continue
        same = all(b[k2] == d[k2] for k2 in b if k2 != "allowed")
        if not (same and b["allowed"] and set(b["allowed"].split("|")) <= set(d["allowed"].split("|"))):
            raise SystemExit("%s changes %s; %s may only add fields or widen allowed values" % (name, d["attr"], what))
        out = [d if x is b else x for x in out]
    return out


def lay_views(base, over):
    """A view with an existing id replaces that view where it stands; new ones follow."""
    dv = {v["id"]: v for v in over}
    return [dv.pop(v["id"], v) for v in base] + list(dv.values())


def load_pack(pack, seen=()):
    """A pack's definition, with every pack it extends (app.csv `extends`) read first and this one laid over it."""
    pack = os.path.abspath(pack)
    if pack in seen:
        raise SystemExit("packs extend each other in a circle: %s" % " -> ".join(seen + (pack,)))
    app = {r["key"]: r["value"] for r in read_csv(os.path.join(pack, "app.csv"))}
    mine = [read_csv(os.path.join(pack, n + ".csv"), required=False) for n in ("dictionary", "rules", "computed", "views", "docs")]
    if not app.get("extends"):
        if not mine[0] or not mine[3]:
            raise SystemExit("missing pack file: %s" % os.path.join(pack, "dictionary.csv" if not mine[0] else "views.csv"))
        return (app,) + tuple(mine)
    below = load_pack(os.path.join(pack, app.pop("extends")), seen + (pack,))
    return (dict(below[0], **app), lay_dictionary(below[1], mine[0], os.path.join(pack, "dictionary.csv"), "a pack that extends another"),
            below[2] + mine[1], below[3] + mine[2], lay_views(below[4], mine[3]), below[5] + mine[4])


def build(pack, rows_dir=None):
    """rows_dir: a folder holding someone's own rows.csv (and, optionally, an app.csv whose keys win over the
    pack's), so one app definition serves many stores. Default: the pack's own sample rows."""
    rows_dir = rows_dir or pack
    app, dictionary, rules, computed, views, docs = load_pack(pack)
    if rows_dir != pack:
        app.update({r["key"]: r["value"] for r in read_csv(os.path.join(rows_dir, "app.csv"), required=False)})
    rows = read_csv(os.path.join(rows_dir, "rows.csv"))
    for r in rows:   # the kernel keeps one UTC shape (YYYY-MM-DDTHH:MMZ); packs may leave the Z implied
        if r["learned_at"] and not r["learned_at"].endswith("Z"):
            r["learned_at"] += "Z"
    if rows_dir == pack:   # the sample's depth layer: its own fields and views, never mixed into someone's own rows
        dpath = lambda n: os.path.join(pack, n + ".depth.csv")
        app.update({r["key"]: r["value"] for r in read_csv(dpath("app"), required=False)})
        dictionary = lay_dictionary(dictionary, read_csv(dpath("dictionary"), required=False), "dictionary.depth.csv",
                                    "depth")
        computed = computed + read_csv(dpath("computed"), required=False)
        views = lay_views(views, read_csv(dpath("views"), required=False))
    today = app.get("today") or dt.datetime.now(dt.timezone.utc).date().isoformat()   # UTC, as batches are stamped
    for r in computed:
        Expr(r["expr"])
    for r in rules:
        if r["requires"]:
            Expr(r["requires"])
    for v in views:
        if v["filter"]:
            Expr(v["filter"])

    conn = k.connect()
    first = min(r["learned_at"] for r in rows)
    terms = []
    for i, d in enumerate(dictionary):
        for a in ("meaning", "type", "unit", "allowed", "blank_meaning", "owner"):
            if d.get(a):
                terms.append({"source_row": "dictionary.csv:%d" % (i + 2), "entity": "term:" + d["attr"], "attr": a,
                              "value": d[a], "source": "dictionary.csv", "origin": "supplied"})
    k.stage(conn, "dictionary", terms)
    k.admit(conn, "dictionary", first, POLICY)

    terms_by_attr = {d["attr"]: d for d in dictionary}
    batches, order = {}, []
    for i, r in enumerate(rows):
        if r["batch"] not in batches:
            batches[r["batch"]] = []
            order.append(r["batch"])
        batches[r["batch"]].append(dict(r, source_row="rows.csv:%d" % (i + 2), valid_from=r["valid_from"] or None))
    engine_holds, results = [], []
    for b in order:
        staged = batches[b]
        learned = staged[0]["learned_at"]
        if len({r["learned_at"] for r in staged}) > 1:
            raise SystemExit("batch %s has more than one learned_at; one batch is one recorded moment" % b)
        # a rule that asks about today() means the day of the batch, so a replay next month decides the same way
        keep, held = transition_gate(conn, staged, rules, learned[:10], terms_by_attr, computed, app)
        for r, why in held:
            k._hold(conn, b, r["source_row"], r["entity"], r["attr"], r["value"],
                    (r["source"], r["origin"], r["valid_from"], None), "HOLD-TRANSITION", why, learned)
            engine_holds.append(r["source_row"])
        if keep:
            k.stage(conn, b, keep)
            res = k.admit(conn, b, learned, POLICY)
            results.append({"batch": b, "learned_at": learned, "admitted": res["admitted"],
                            "held": res["held"] + len(held)})

    store = [dict(zip(("id", "entity", "attr", "value", "source", "origin", "approval", "learned_at", "superseded_at",
                       "valid_from"), r)) for r in conn.execute(
        "SELECT stmt_id, entity, attr, value, source, origin, approval, learned_at, superseded_at, valid_from"
        " FROM store WHERE entity NOT LIKE 'term:%' ORDER BY stmt_id")]
    holds = [dict(zip(("batch", "source_row", "entity", "attr", "value", "code", "reason", "held_at"), r))
             for r in conn.execute("SELECT batch_id, source_row, entity, attr, value, code, reason, held_at FROM holds")]
    dic = [dict(zip(("attr", "meaning", "type", "unit", "allowed", "blank_meaning", "owner", "approval"), r))
           for r in conn.execute("SELECT attr, meaning, type, unit, allowed, blank_meaning, owner, approval FROM dictionary")]
    receipts = [dict(zip(("run", "step", "name", "check", "result", "detail"), r)) for r in conn.execute(
        "SELECT run_id, step, name, check_name, result, detail FROM receipts ORDER BY run_id, attempt, step")]
    data = {"app": app, "today": today, "dictionary": dic, "store": store, "holds": holds, "rules": rules,
            "computed": computed, "views": views, "batches": results, "receipts": receipts,
            "docs": write_docs(conn, docs, computed, today)}
    return conn, data


def write_page(pack, data, out=None):
    with open(os.path.join(HERE, "shell.html"), encoding="utf-8") as f:
        shell = f.read()
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")   # no data can open or close a tag
    page = shell.replace("/*DATA*/null", blob).replace("<title>rowapp</title>",
                                                       "<title>%s</title>" % data["app"].get("title", "rowapp")
                                                       .replace("&", "&amp;").replace("<", "&lt;"))
    out = out or os.path.join(pack, "out")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "app.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    with open(os.path.join(out, "store.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
    return os.path.join(out, "app.html")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python rowapp.py <pack folder>")
    _, d = build(sys.argv[1])
    path = write_page(sys.argv[1], d)
    print("%s: %d store rows, %d holds, %d batches -> %s" % (sys.argv[1], len(d["store"]), len(d["holds"]),
                                                              len(d["batches"]), path))
