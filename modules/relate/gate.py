"""Send relate.py's proposals through the reference kernel's gate (kernel/derpybase_mini.py).

Each proposal becomes an entity `relate:<id>` whose attributes are the proposal's columns, staged with origin
`inferred`, so under the default policy every one is admitted as *proposed* and waits for a person. A same_as link
is also staged as an edge (`edge:relate-<id>` with from, kind, to and rule), so it shows up in the kernel's
relationships view, proposed until someone approves it. The dictionary terms the gate needs are rows
(rows/terms.csv).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
sys.path.insert(0, HERE)
import derpybase_mini as db  # noqa: E402
import relate  # noqa: E402

COLUMNS = [c for c in relate.PROPOSAL_COLUMNS if c not in ("proposal", "origin", "approval")]


def define_terms(conn, at):
    staged = []
    for i, t in enumerate(relate.rows("terms.csv")):
        for k in ("meaning", "type"):
            staged.append({"source_row": "t%d%s" % (i, k[0]), "entity": "term:" + t["attr"], "attr": k,
                           "value": t[k], "source": "modules/relate/rows/terms.csv", "origin": "supplied"})
    db.stage(conn, "relate-terms", staged)
    return db.admit(conn, "relate-terms", at)


def stage_decisions(conn, decisions, members, domains, batch, at):
    """Stage decide.py's groups: each decision as `relate-decision:<id>`, each link domain as `relate-domain:<id>`, and
    on each member proposal its `decision` and `role`. One approve() or reject() on a decision entity then answers its
    rule and every case; standing() reads where each proposal stands."""
    staged = []
    for kind, rows_, key in (("relate-decision:", decisions, "decision"), ("relate-domain:", domains, "domain")):
        for d in rows_:
            for c, v in d.items():
                if c not in (key, "origin", "approval") and str(v).strip():
                    staged.append({"source_row": d[key], "entity": kind + d[key], "attr": c, "value": str(v),
                                   "source": "modules/relate/decide.py", "origin": "inferred"})
    for m in members:
        for c in ("decision", "role"):
            staged.append({"source_row": m["proposal"], "entity": "relate:" + m["proposal"], "attr": c, "value": m[c],
                           "source": "modules/relate/decide.py", "origin": "inferred"})
    db.stage(conn, batch, staged)
    return db.admit(conn, batch, at)


def standing(conn):
    """Where each proposal stands (rows/standing.csv): its own answer, else its decision's, else its domain's."""
    cur = conn.execute(relate.rows("standing.csv")[0]["sql"])
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def stage_proposals(conn, proposals, batch, at):
    staged = []
    for p in proposals:
        ent = "relate:" + p["proposal"]
        for c in COLUMNS:
            v = str(p.get(c, ""))
            if v.strip():
                staged.append({"source_row": p["proposal"], "entity": ent, "attr": c, "value": v,
                               "source": "modules/relate", "origin": "inferred"})
        if p["relation"] == "same_as" and p["action"] == "link":
            edge = "edge:relate-" + p["proposal"]
            for attr, v in (("from", "%s.%s" % (p["feed"], p["column"])), ("kind", "same_as"),
                            ("to", "%s.%s" % (p["other_feed"], p["other_column"])), ("rule", p["normalizer"])):
                staged.append({"source_row": p["proposal"], "entity": edge, "attr": attr, "value": v,
                               "source": "modules/relate", "origin": "inferred"})
    db.stage(conn, batch, staged)
    return db.admit(conn, batch, at)
