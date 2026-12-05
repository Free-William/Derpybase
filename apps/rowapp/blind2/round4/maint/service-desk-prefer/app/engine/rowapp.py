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

The engine stages every batch through the reference kernel's gate (kernel/derpybase_mini.py: one door,
dictionary as gate, holds, replace and archive, two clocks), adds one gate of its own (state changes must follow
rules.csv, or they are held as HOLD-TRANSITION), and writes one self-contained HTML page: shell.html plus the
store as JSON. The page renders every view from rows, time-travels on recorded time, and runs the same gate on a
proposed change. Nothing in this file knows what a ticket, a customer or an invoice is.

Expressions (rules.csv requires, computed.csv expr, views.csv filter) are a tiny, safe subset: names are the
entity's fields, literals, + - * /, comparisons, and/or/not, and these functions: today(), days(a, b),
coalesce(a, b, ...), iff(cond, a, b), num(x), incoming(kind), count_in(kind[, attr, value]),
sum_in(kind, attr[, fattr, fvalue]), out(kind) (the target of this entity's link of that kind), hours(a, b),
get(entity, attr), concat(a, b, ...), since(attr) (when the current value of attr was learned: the store's clock). shell.html implements the same language for the browser; test_rowapp.py
checks that both agree.
"""
import ast
import csv
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # kernel copy beside this file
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
    FUNCS = {"today", "days", "hours", "coalesce", "iff", "num", "incoming", "count_in", "sum_in", "out", "get", "concat", "since", "abs", "param", "me", "cfg", "addhours", "bhours", "baddhours"}   # BLEND: abs, param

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


def _cal(app, cal):
    """A business calendar from app.csv: cal_<X> = 'HH:MM-HH:MM', hol_<X> = 'YYYY-MM-DD|...', tz_<X> = hours ahead of the stored clock."""
    span = str(app.get("cal_" + cal, ""))
    if not cal or cal == "24x7" or "-" not in span:
        return None
    s, e = span.split("-")
    mins = lambda x: int(x[:2]) * 60 + int(x[3:5])
    return mins(s), mins(e), set(h for h in str(app.get("hol_" + cal, "")).split("|") if h), int(num(app.get("tz_" + cal, 0)) * 60)


def _t(v):
    v = str(v)
    return dt.datetime.fromisoformat(v[:16] if "T" in v else v[:10] + "T00:00")


def bhours(a, b, app, cal):
    """Working hours between two stored times on a calendar (24x7 or unknown: wall-clock hours)."""
    c = _cal(app, cal)
    if c is None:
        return hours(a, b)
    try:
        x, y = _t(a) + dt.timedelta(minutes=c[3]), _t(b) + dt.timedelta(minutes=c[3])
    except ValueError:
        return ""
    m, d = 0, x.date()
    while d <= y.date():
        if d.weekday() < 5 and d.isoformat() not in c[2]:
            ws = dt.datetime.combine(d, dt.time()) + dt.timedelta(minutes=c[0])
            we = dt.datetime.combine(d, dt.time()) + dt.timedelta(minutes=c[1])
            lo, hi = max(ws, x), min(we, y)
            if hi > lo:
                m += int((hi - lo).total_seconds() // 60)
        d += dt.timedelta(days=1)
    return math.floor(m / 6 + 0.5) / 10


def baddhours(a, h, app, cal):
    """The stored time that is h working hours after a, on a calendar (24x7 or unknown: wall-clock)."""
    c = _cal(app, cal)
    if c is None:
        return call("addhours", [a, h], {}, {})
    try:
        cur = _t(a) + dt.timedelta(minutes=c[3])
    except ValueError:
        return ""
    left = round(num(h) * 60)
    for _ in range(4000):
        d = cur.date()
        if d.weekday() < 5 and d.isoformat() not in c[2]:
            ws = dt.datetime.combine(d, dt.time()) + dt.timedelta(minutes=c[0])
            we = dt.datetime.combine(d, dt.time()) + dt.timedelta(minutes=c[1])
            st = max(cur, ws)
            if st < we:
                if left <= (we - st).total_seconds() // 60:
                    return (st + dt.timedelta(minutes=left) - dt.timedelta(minutes=c[3])).strftime("%Y-%m-%dT%H:%M")
                left -= int((we - st).total_seconds() // 60)
        cur = dt.datetime.combine(d + dt.timedelta(days=1), dt.time())
    return ""


def call(f, a, e, c):
    if f == "bhours":
        return bhours(a[0], a[1], c.get("app", {}), a[2])
    if f == "baddhours":
        return baddhours(a[0], a[1], c.get("app", {}), a[2])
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
    if f == "me":   # BLEND: the person acting (the page's user switcher); blank in a build
        return c.get("me", "")
    if f == "abs":   # BLEND
        return abs(num(a[0]))
    if f == "param":   # BLEND: a tunable from app.csv (tolerances, thresholds), so rules keep numbers out of code
        return num(c.get("app", {}).get(a[0], ""))
    if f == "addhours":   # a time plus h hours, as YYYY-MM-DDTHH:MM (blank if the time is blank or bad)
        try:
            t = dt.datetime.fromisoformat(str(a[0])[:16]) + dt.timedelta(minutes=round(num(a[1]) * 60))
            return t.strftime("%Y-%m-%dT%H:%M")
        except ValueError:
            return ""
    if f == "cfg":   # a text setting from app.csv (dates, names), where param() is numeric
        return str(c.get("app", {}).get(a[0], ""))
    if f == "since":
        return e.get("_since", {}).get(a[0], "")
    if f == "coalesce":
        return next((x for x in a if x not in ("", None)), "")
    if f == "iff":
        return a[1] if a[0] else a[2]
    if f == "num":
        return num(a[0])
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
def state(conn, at=None):
    """Entities as dicts of current values (or as believed at recorded time `at`), plus incoming link index."""
    rows = k.believed(conn, at) if at else conn.execute(
        "SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at FROM current").fetchall()
    ents, edges = {}, {}
    for ent, attr, value, _ap, _or, _vf, _vt, learned in rows:
        if ent.startswith("term:"):
            continue
        if ent.startswith("edge:"):
            edges.setdefault(ent, {})[attr] = value
        else:
            e = ents.setdefault(ent, {"id": ent, "_since": {}})
            e[attr] = value if value is not None else ""
            e["_since"][attr] = learned
    incoming, outgoing = {}, {}
    for ed in edges.values():
        incoming.setdefault((ed.get("to"), ed.get("kind")), []).append(ed.get("from"))
        outgoing.setdefault(ed.get("from"), []).append(ed)
    return ents, incoming, outgoing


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


def in_force(rule, at):
    """A rule applies to a change learned at `at` only between its optional effective_from and effective_to (UTC, same
    YYYY-MM-DDTHH:MMZ shape as learned_at). Without this, a rule added later would re-judge (and hold) old history on rebuild."""
    ef, et = (rule.get("effective_from") or "").strip(), (rule.get("effective_to") or "").strip()
    return (not ef or at >= ef) and (not et or at < et)


def apply_computed(ents, ctx, computed):
    """BLEND: computed fields, in computed.csv order, so rules can lean on them."""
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
        if r["entity"].startswith("edge:"):   # BLEND: links in this batch count in the after state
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
    apply_computed(allents, ctx, computed or [])   # BLEND: rules may use computed fields of the after state
    after = {i: allents[i] for i in after}
    keep, held = [], []
    all_rules = rules
    for r in staged:
        rules = [x for x in all_rules if in_force(x, r["learned_at"])]   # rules carry effective dates: history isn't re-judged
        ruled = {x["attr"] for x in rules}
        if r["source_row"] not in kheld and r["attr"] in ruled and r["entity"] not in ents:
            # BLEND: a new entity's first value of a ruled attr must match a '(new)' rule, if the pack has any
            starts = [x for x in rules if x["attr"] == r["attr"] and x["from"] == "(new)" and x.get("mode") != "guard"]
            if starts and not any(x["to"] in (r["value"], "*") and (not x["requires"] or
                                  Expr(x["requires"])(after.get(r["entity"], {}), ctx)) for x in starts):
                held.append((r, "a new record can't start with %s %r" % (r["attr"], r["value"])))
                continue
        if r["source_row"] not in kheld and r["attr"] in ruled and r["entity"] in ents and r["attr"] not in ents[r["entity"]]:
            # a first value on an existing record: no path is needed, but '*' guards still hold (closes the old gap)
            bad = next((x for x in rules if x["attr"] == r["attr"] and x.get("mode") == "guard" and x["from"] == "*" and
                        x["to"] in (r["value"], "*") and not Expr(x["requires"])(after.get(r["entity"], {}), ctx)), None)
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
        guards = [x for x in match if x.get("mode") == "guard"]   # BLEND: guards must all hold, each with its own message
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


def build(pack):
    app = {r["key"]: r["value"] for r in read_csv(os.path.join(pack, "app.csv"))}
    dictionary = read_csv(os.path.join(pack, "dictionary.csv"))
    rows = read_csv(os.path.join(pack, "rows.csv"))
    for r in rows:   # the kernel keeps one UTC shape (YYYY-MM-DDTHH:MMZ); packs may leave the Z implied
        if r["learned_at"] and not r["learned_at"].endswith("Z"):
            r["learned_at"] += "Z"
    rules = read_csv(os.path.join(pack, "rules.csv"), required=False)
    computed = read_csv(os.path.join(pack, "computed.csv"), required=False)
    views = read_csv(os.path.join(pack, "views.csv"))
    today = app.get("today") or dt.date.today().isoformat()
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
        keep, held = transition_gate(conn, staged, rules, today, terms_by_attr, computed, app)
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
            "computed": computed, "views": views, "batches": results, "receipts": receipts}
    return conn, data


def write_page(pack, data):
    with open(os.path.join(HERE, "shell.html"), encoding="utf-8") as f:
        shell = f.read()
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")   # no data can open or close a tag
    page = shell.replace("/*DATA*/null", blob).replace("<title>rowapp</title>",
                                                       "<title>%s</title>" % data["app"].get("title", "rowapp")
                                                       .replace("&", "&amp;").replace("<", "&lt;"))
    out = os.path.join(pack, "out")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "app.html"), "w", encoding="utf-8") as f:
        f.write(page)
    with open(os.path.join(out, "store.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    return os.path.join(out, "app.html")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python rowapp.py <pack folder>")
    _, d = build(sys.argv[1])
    path = write_page(sys.argv[1], d)
    print("%s: %d store rows, %d holds, %d batches -> %s" % (sys.argv[1], len(d["store"]), len(d["holds"]),
                                                              len(d["batches"]), path))
