# SPDX-License-Identifier: Apache-2.0
"""Round F flex: Will's question answered by the semantic layer, drawn as a path of hops, a network, a tree and flips.

Every number on the page comes from kernel/semantic_layer.py run on the round F test world (kernel/test_relationships.py),
so the page can't disagree with the tests. Run: python semantic-layer/ux/relationships/build.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "kernel"))
import semantic_layer as sl  # noqa: E402
import test_relationships as t  # noqa: E402


def keys(conn, ks):
    return [r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity" % ks["table"])]


def main():
    conn = t.world()
    rel = "(%s or %s)" % (t.FORWARD.replace(t.RELATIVE_STAYED, ""), t.BACKWARD.replace(t.RELATIVE_STAYED, ""))
    steps = [  # cumulative: each hop is the one before it AND one more rule
        ("Every member", "plan_code = A", "everyone on file on the as-of date"),
        ("Recently added", t.NEW, "first seen in the store within 90 days (first_seen, Codex on BEAST)"),
        ("With a relative", rel, "an active relative link either way; a self-link never counts"),
        ("Whose relative was hospitalized", "(%s or %s)" % (t.FORWARD, t.BACKWARD), "the relative's stay began within 30 days"),
        ("Who qualify themselves", t.QUALIFIES, "a diabetes-care code on the claim's own date, within 12 months"),
    ]
    funnel, expr, prev = [], None, None
    for label, part, why in steps:
        expr = part if expr is None else "%s and %s" % (expr, part)
        ks = sl.keyset(conn, expr, "member", valid_on=t.AS_OF)
        now = keys(conn, ks)
        funnel.append({"label": label, "rule": part, "why": why, "count": len(now),
                       "dropped": sorted(set(prev) - set(now)) if prev is not None else [], "keys": now})
        prev = now
    reasons = {"member:M2": "not recently added", "member:M4": "not recently added", "member:M7": "not recently added",
               "member:M8": "not recently added", "member:M10": "not recently added", "member:M12": "not recently added",
               "member:M5": "only linked to themself (bad data)", "member:M6": "the link ended on 2026-04-30",
               "member:M9": "relative's stay was in January", "member:M3": "E13.1 joined the value set after the claim"}
    for f in funnel:
        f["dropped"] = [{"key": d, "why": reasons.get(d, "")} for d in f["dropped"]]
    final = funnel[-1]["keys"]
    net = sl.network(conn, "plan_code = A", "member", "kin", "kin_member", "relative_key", "relation", valid_on=t.AS_OF)
    stays = {"member:" + m: d for _, m, d in t.STAYS}
    nodes = [{"id": n["id"], "match": n["id"] in final, "stay": stays.get(n["id"])} for n in net["nodes"]]
    tree_counts = {}
    for code, parent in t.TREE:
        for root in ("icd10:" + code, "icd10:" + parent):
            ks = sl.keyset(conn, "under(dx_code, %s)" % root, "clm")
            tree_counts[root[6:]] = ks["count"]
    for top in ("E08-E13",):
        tree_counts[top] = sl.keyset(conn, "under(dx_code, icd10:%s)" % top, "clm")["count"]
    flip = sl.network(conn, expr, "member", "kin", "kin_member", "relative_key", "relation", valid_on=t.AS_OF)
    data = {"as_of": t.AS_OF, "question": expr, "funnel": funnel, "nodes": nodes,
            "edges": [{"source": e["source"], "target": e["target"], "label": e.get("label", "")} for e in net["edges"]],
            "self_links": net["self_links"], "tree": [{"node": c, "parent": p} for c, p in t.TREE], "tree_counts": tree_counts,
            "flips": [{"shape": "Tall key set", "count": len(final)},
                      {"shape": "Network (matched nodes)", "count": sum(1 for n in flip["nodes"] if n["matched"])},
                      {"shape": "Receipt, last hop", "count": funnel[-1]["count"]}]}
    page = open(os.path.join(HERE, "page.html"), encoding="utf-8").read()
    out = page.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
    open(os.path.join(HERE, "relationships.html"), "w", encoding="utf-8").write(out)
    json.dump(data, open(os.path.join(HERE, "data.json"), "w"), indent=1)
    print("funnel", [f["count"] for f in funnel], "edges", len(data["edges"]), "final", final)


if __name__ == "__main__":
    main()
