#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Layout from metadata: the column metadata key drives indexing, partitioning, load order and load priority.

Everything it decides is a row in rows/: roles.csv (what a column's metadata makes it: key, grouped code, code,
number, date, text), actions.csv (what each role gets on each engine), priority.csv (approval -> load tier: every
column is at least a view; only approved ones are indexed or laid out) and parents.csv (a hierarchy transform's
parent expression per engine). This file only interprets them.

It is the front half of the layout advisor named in spec 18.5 and doc 12: it PROPOSES. Nothing changes a store until
`apply` runs the proposals a person accepted (here: every 'ready' SQLite row, on a scratch copy).

  python layout.py propose examples/cedar-claims.csv [--engine sqlite|postgres|snowflake|duckdb] [--out proposals.csv]
  python layout.py apply STORE.db examples/cedar-claims.csv      # SQLite: views for all, indexes for approved
  python layout.py where examples/cedar-claims.csv dx1           # the predicate a compiled query adds for a column
"""
import csv
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINES = ("sqlite", "postgres", "snowflake", "duckdb")


def rows(name):
    with open(os.path.join(os.environ.get("LAYOUT_ROWS") or os.path.join(HERE, "rows"), name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_columns(path):
    with open(path, newline="", encoding="utf-8") as f:
        cols = list(csv.DictReader(f))
    for c in cols:
        for k in ("code_set", "transform", "key_of", "approval"):
            c[k] = (c.get(k) or "").strip()
        c["approval"] = c["approval"] or "unvalidated"
    return cols


def flags(col, cols):
    """Metadata flags a role rule can ask for. 'grouped': the column's code set is shared by another column, or the
    column has a parent through a hierarchy transform (nested metadata adds the context)."""
    out = set()
    if col["key_of"]:
        out.add("key")
    shared = col["code_set"] and sum(1 for c in cols if c["code_set"] == col["code_set"]) > 1
    if shared or col["transform"]:
        out.add("grouped")
    return out


def classify(cols):
    """attr -> (role, rule id). First matching rule by order wins."""
    rules = sorted(rows("roles.csv"), key=lambda r: int(r["order"]))
    out = {}
    for c in cols:
        f = flags(c, cols)
        for r in rules:
            types = [t for t in r["when_type"].split("|") if t]
            if types and c["type"] not in types:
                continue
            if r["when_flag"] and r["when_flag"] not in f:
                continue
            out[c["attr"]] = (r["role"], r["rule"])
            break
        else:
            raise ValueError("no role rule matches column %s (type %s)" % (c["attr"], c["type"]))
    return out


def groups(cols, roles):
    """Columns that are indexed and laid out together: same role, and the same code set or key target when there is
    one. Returns {group_id: {"role", "attrs", "transform", "approval"}}; a group is as approved as its least approved
    column, so a proposed column never rides into an index on an approved neighbour's back."""
    rank = {"approved": 1, "proposed": 2, "unvalidated": 3}
    out = {}
    for c in cols:
        role = roles[c["attr"]][0]
        gid = role + ("_" + (c["code_set"] or c["key_of"]) if (c["code_set"] or c["key_of"]) else "")
        if c["approval"] != "approved":
            gid += "_" + c["approval"]
        g = out.setdefault(gid, {"role": role, "attrs": [], "transform": c["transform"], "approval": c["approval"]})
        g["attrs"].append(c["attr"])
        if rank[c["approval"]] > rank[g["approval"]]:
            g["approval"] = c["approval"]
    return out


def _q(a):
    return "'%s'" % a.replace("'", "''")


def _attr_id(a):
    return "".join(ch if ch.isalnum() else "_" for ch in a)


def choose_sort_key(engine, measured=None, workload=None, profile=None, margin=0.10):
    """(option row, why) from rows/sort_keys.csv. With measured rows (the chooser shape shared with the Derpish chooser:
    chooser=layout), the option with the lowest total time over the workload's subjects on this profile wins, among
    options measured for every subject with witnessed_equal answers; a witnessed_different row bars its option.
    It replaces the default only when at least `margin` faster (timings within noise shouldn't change a layout).
    Otherwise the default row. An option nobody has measured (the staging-side keys) is never picked by guess."""
    opts = [o for o in rows("sort_keys.csv") if o["engine"] == engine]
    if not opts:
        return None, ""
    default = next(o for o in opts if o["default"] == "yes")
    mine = [m for m in (measured or []) if m["chooser"] == "layout" and (profile is None or m["profile"] == profile)
            and (not workload or m["subject"] in workload)]
    subjects = set(m["subject"] for m in mine)
    barred = {m["option"] for m in mine if m["answers"] == "witnessed_different"}
    total = {}
    for o in opts:
        t = {m["subject"]: float(m["ms"]) for m in mine if m["option"] == o["option"] and m["answers"] == "witnessed_equal"}
        if subjects and set(t) == subjects and o["option"] not in barred:
            total[o["option"]] = sum(t.values())
    if not total:
        return default, "default sort key (no complete measurement)"
    best = min(total, key=total.get)
    if best == default["option"]:
        return default, "default sort key, also the fastest measured over %d questions (%.1f ms in all)" % (len(subjects), total[best])
    if default["option"] in total and total[best] > total[default["option"]] * (1 - margin):
        return default, "default sort key (the fastest measured, %s, is within %d%% of it)" % (best, round(margin * 100))
    return next(o for o in opts if o["option"] == best), "fastest measured over %d questions (%.1f ms in all, default %s)" % (
        len(subjects), total[best], "%.1f ms" % total[default["option"]] if default["option"] in total else "not measured")


def propose(cols, engine="sqlite", measured=None, workload=None, profile=None):
    """Proposal rows: one per (object, step). status is 'ready' when the approval tier allows the step, otherwise
    'waits' with what it waits on. measured/workload/profile choose the sort key (choose_sort_key)."""
    if engine not in ENGINES:
        raise ValueError("engine must be one of %s" % (ENGINES,))
    roles = classify(cols)
    grp = groups(cols, roles)
    tiers = {p["approval"]: p for p in rows("priority.csv")}
    parents = {p["transform"]: p for p in rows("parents.csv")}
    acts = [a for a in rows("actions.csv") if a["engine"] == engine]
    group_case = "CASE " + " ".join("WHEN attr IN (%s) THEN '%s'" % (", ".join(_q(a) for a in g["attrs"]), gid)
                                     for gid, g in sorted(grp.items())) + " END"
    key_row, key_why = choose_sort_key(engine, measured, workload, profile)
    sort_key = key_row["order_by"].format(group_case=group_case) if key_row else ""
    out = []

    def add(obj, role, gid, members, approval, a, **fmt):
        t = tiers[approval]
        ok = a["step"] in t["may"].split("|")
        sql = a["template"].format(group_case=group_case, sort_key=sort_key, **fmt) if a["template"] else ""
        why = a["why"]
        if "{sort_key}" in a["template"]:
            sql = sql.replace(" ORDER BY ", "") if not sort_key and sql.endswith(" ORDER BY ") else sql
            why = "%s. Sort key %s: %s" % (why, key_row["option"], key_why)
        out.append({"object": obj, "role": role, "group": gid, "attrs": "|".join(members), "approval": approval,
                    "tier": t["tier"], "step": a["step"], "status": "ready" if ok else "waits",
                    "waits_on": "" if ok else t["waits_on"], "engine": engine, "runs_here": a["run_here"],
                    "sql": sql, "rule": roles[members[0]][1] if role != "(all)" else "", "why": why})

    for c in cols:   # per-column steps (views)
        role = roles[c["attr"]][0]
        typed = "CAST(value AS REAL)" if role == "number" else "value"
        for a in acts:
            if a["role"] in ("any", role) and a["step"] == "view":
                add("v_" + _attr_id(c["attr"]), role, "", [c["attr"]], c["approval"], a,
                    attr=c["attr"].replace("'", "''"), attr_id=_attr_id(c["attr"]), typed_value=typed)
    done_any = set()
    for gid, g in sorted(grp.items(), key=lambda kv: (tiers[kv[1]["approval"]]["tier"], kv[0])):
        attrs = ", ".join(_q(a) for a in g["attrs"])
        pexpr = parents[g["transform"]][engine] if g["transform"] in parents else ""
        for a in acts:
            if a["step"] == "view":
                continue
            if a["role"] == "any" and a["step"] in done_any and a["template"] and "{group_id}" not in a["template"]:
                continue   # one table-wide step (cluster key, load order), not one per group
            if a["role"] not in ("any", g["role"]):
                continue
            if a["step"] == "parent_index" and not pexpr:
                continue
            if a["step"] == "skip":
                add("(none)", g["role"], gid, g["attrs"], g["approval"], a)
                continue
            table_wide = a["role"] == "any" and "{group_id}" not in a["template"]
            if a["role"] == "any":
                done_any.add(a["step"])
            obj = ("store" if table_wide else "store_" + gid if a["step"] == "partition"
                   else "lx_%s_up" % gid if a["step"] == "parent_index" else "lx_" + gid)
            add(obj, "(all)" if table_wide else g["role"], "(all)" if table_wide else gid,
                [x for gg in grp.values() for x in gg["attrs"]] if table_wide else g["attrs"],
                "approved" if table_wide else g["approval"], a, group_id=gid, attrs=attrs, parent_expr=pexpr)
    return out


def where(cols, attr, alias=""):
    """The predicate a compiled query adds when it reads `attr`, so the engine can use the group's partial index
    (SQLite uses a partial index only when the query repeats its WHERE). Unapproved columns get the view only."""
    roles = classify(cols)
    for gid, g in groups(cols, roles).items():
        if attr in g["attrs"]:
            pre = alias + "." if alias else ""
            return "%sattr IN (%s) AND %ssuperseded_at IS NULL" % (pre, ", ".join(_q(a) for a in g["attrs"]), pre)
    raise KeyError(attr)


def apply(conn, proposals):
    """Run the ready SQLite proposals. Returns the objects made."""
    made = []
    for p in proposals:
        if p["engine"] == "sqlite" and p["status"] == "ready" and p["sql"]:
            conn.execute(p["sql"])
            made.append(p["object"])
    conn.commit()
    return made


def load_order(cols):
    """The order to bulk-load attributes in: approved groups first (tier), then group, then attribute, so a group's
    rows sit together on disk (what a cluster key or a sorted load gives a warehouse)."""
    roles = classify(cols)
    tiers = {p["approval"]: int(p["tier"]) for p in rows("priority.csv")}
    order = []
    for gid, g in sorted(groups(cols, roles).items(), key=lambda kv: (tiers[kv[1]["approval"]], kv[0])):
        order += sorted(g["attrs"])
    return order


def _write(out, path):
    f = open(path, "w", newline="", encoding="utf-8") if path else sys.stdout
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)
    if path:
        f.close()


def main(argv):
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    opt = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    if cmd == "propose":
        _write(propose(read_columns(argv[1]), opt.get("--engine", "sqlite")), opt.get("--out"))
    elif cmd == "apply":
        conn = sqlite3.connect(argv[1])
        made = apply(conn, propose(read_columns(argv[2]), "sqlite"))
        print("made %d objects: %s" % (len(made), ", ".join(made)))
    elif cmd == "where":
        print(where(read_columns(argv[1]), argv[2]))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
