#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run DERPYBase Studio on a semantic model that lives in the store (DRAFT).

The studio's dictionary is drafted by make_dictionary.py, and its fact rows are computed by build_store.py. This
bridge puts the drafted dictionary through the kernel's gate as ordinary rows: term:, field:, note:, kind: and edge:
entities, using the local.sem.* meta-keys from kernel/semantic_layer.py. Origins are kept as drafted; approvals are
recorded as decisions, never as a person's. It then generates the studio's sem_* shapes back FROM THE STORE, checks
the round trip matches the draft, and rebuilds studio.html on the generated model.

Run from this folder:   python studio_bridge.py      (writes dictionary.json, store.json and studio.html)
Then open studio.html in a browser. Python 3.9+, standard library only.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402
import semantic_layer as sl  # noqa: E402

AT = "2025-10-06T00:00:00Z"
TYPES = type_map("studio.to.kernel")
CARD = {"1:N": "one_to_many", "N:1": "many_to_one", "1:1": "one_to_one", "N:N": "many_to_many"}
import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("additivity_code()", "code/fork/semantic-layer/ux/studio_bridge")
def additivity_code(words):
    """The planner needs a code; the draft wrote words. Keep both: the code for checks, the words for people."""
    w = (words or "").lower()
    if not w:
        return None
    if "non-additive" in w or w.startswith("do not add"):
        return "non_additive"
    if "semi" in w:
        return "semi_additive"
    return "additive"


DRAFT_POLICY = {"name": "studio-draft-v1 (approves nothing)", "auto_approve": ()}
APPROVER = "the UX thread's drafted dictionary (inherits approved rules; a person still needs to review it)"


def load_into_store(d):
    """Admit the drafted dictionary through the gate, keeping each row's origin, then record its approvals."""
    conn = k.connect()
    sl.install(conn, "2024-01-01T00:00:00Z")
    by_origin, approve, reject = {}, [], []

    def add(origin, ent, attr, value):
        if value in (None, "", []):
            return
        by_origin.setdefault(origin, []).append((ent, attr, value))

    for f in d["sem_fields"]:
        o, t, e = f["origin"], "term:" + f["id"], "field:" + f["id"]
        add(o, t, "meaning", f["meaning"])
        add(o, t, "type", TYPES[f["datatype"]])
        add(o, t, "unit", f["unit"])
        add(o, t, "grain", f["grain"])
        add(o, t, "period_anchor", f["period_anchor"])
        add(o, t, "owner", f["owner"])
        for key, val in (("label", f["name"]), ("role", f["role"]), ("entity_kind", f["entity"]), ("additivity", additivity_code(f["additivity"])),
                         ("additivity_note", f["additivity"] if f["additivity"] not in ("", additivity_code(f["additivity"])) else None),
                         ("sensitivity", f["sensitivity"]), ("source_family", "|".join(f["source_family"])), ("status", f["status"]),
                         ("formula", f["formula"]), ("deprecated_by", f["deprecated_by"]), ("came_from", f["came_from"]),
                         ("display_type", f["datatype"] or "(blank)"), ("hierarchy_parent", f.get("hierarchy_parent"))):
            add(o, e, sl.P + key, val)
        if f["approval"] == "approved":
            approve += [t, e]
        elif f["approval"] == "rejected":
            reject.append(e)
    for i, p in enumerate(d["sem_display_paths"]):
        g = "edge:path-%d" % i
        for a, v in (("from", "field:" + p["field"]), ("kind", sl.P + "in_folder"), ("to", "folder:" + "/".join(p["path"])),
                     ("rule", "display path")):
            add("supplied", g, a, v)
        approve.append(g)
    for i, c in enumerate(d["sem_context"]):
        n = "note:ctx-%03d" % i
        for a, v in (("subject", "field:" + c["target"]), ("note_kind", c["kind"]), ("note_text", c["text"]),
                     ("note_link", c["link"]), ("came_from", c["came_from"])):
            add(c["origin"], n, sl.P + a, v)
        if c["approval"] == "approved":
            approve.append(n)
    for i, p in enumerate(d["sem_pairings"]):
        g = "edge:pair-%02d" % i
        for a, v in (("from", "field:" + p["from"]), ("kind", sl.P + p["kind"]), ("to", "field:" + p["to"]), ("rule", p["reason"])):
            add("inferred", g, a, v)
    for r in d["sem_relationships"]:
        g = "edge:rel-" + r["id"]
        for a, v in (("from", "kind:" + r["from"]), ("kind", sl.P + ("joins" if r["kind"] == "join" else r["kind"])),
                     ("to", "kind:" + r["to"]), ("rule", r["kind"])):
            add("supplied", g, a, v)
        for a, v in (("rel_keys", "|".join(r["keys"])), ("rel_cardinality", r["cardinality"]), ("rel_role", r.get("role")),
                     ("rel_inactive", "yes" if r.get("inactive") else None), ("cardinality", CARD.get(r["cardinality"])),
                     ("join_from", "|".join(r["keys"]) if r["kind"] == "join" else None)):
            add("supplied", g, sl.P + a, v)
        if r["approval"] == "approved":
            approve.append(g)
    for i, h in enumerate(d["sem_hierarchies"]):
        g = "edge:hier-%d" % i
        for a, v in (("from", "field:" + h["child"]), ("kind", sl.P + h["kind"]), ("to", "field:" + h["parent"]), ("rule", h["came_from"])):
            add("supplied", g, a, v)
        if h["approval"] == "approved":
            approve.append(g)
    for name, e in d["entities"].items():
        g = "kind:" + name
        for a, v in (("label", e["name"]), ("layer", e["layer"]), ("source_family", e["family"]), ("entity_grain", e["grain"]),
                     ("entity_form", e.get("form"))):
            add("supplied", g, sl.P + a, v)
        approve.append(g)
    # Terms first (data rows need them), then everything else, each origin as its own admission unit.
    for o, rows in sorted(by_origin.items()):
        terms = [r for r in rows if r[0].startswith("term:")]
        if terms:
            sl.admit_rows(conn, "studio-terms-" + o, terms, AT, origin=o, source="make_dictionary.py", policy=DRAFT_POLICY)
    for o, rows in sorted(by_origin.items()):
        rest = [r for r in rows if not r[0].startswith("term:")]
        if rest:
            sl.admit_rows(conn, "studio-rows-" + o, rest, AT, origin=o, source="make_dictionary.py", policy=DRAFT_POLICY)
    held = conn.execute("SELECT COUNT(*) FROM holds").fetchone()[0]
    if held:
        raise SystemExit("the gate held %d drafted rows: %s" % (held, conn.execute(
            "SELECT entity, attr, value, code FROM holds LIMIT 5").fetchall()))
    for i, ent in enumerate(sorted(set(approve))):
        k.approve(conn, ent, APPROVER, "D-STUDIO-%04d" % i, AT)
    if reject:
        sl.admit_rows(conn, "studio-review", [(e, sl.P + "review", "rejected") for e in reject], AT, origin="supplied",
                      source="make_dictionary.py")
    return conn


def _approval(conn, ent):
    rows = conn.execute("SELECT approval FROM current WHERE entity = ? AND attr NOT LIKE ?", (ent, sl.P + "review")).fetchall()
    if conn.execute("SELECT 1 FROM current WHERE entity = ? AND attr = ? AND value = 'rejected'", (ent, sl.P + "review")).fetchone():
        return "rejected"
    return "approved" if rows and all(r[0] == "approved" for r in rows) else "proposed"


def to_studio(conn, d):
    """Generate the studio's sem_* shapes from the store's rows."""
    q = lambda sql, a=(): sl._rows(conn, sql, a)  # noqa: E731
    fields, paths, ctx, pairs, rels, hier, ents = [], [], [], [], [], [], {}
    edges = q("SELECT * FROM sem_edges ORDER BY edge")
    had_role = {r["id"] for r in d["sem_relationships"] if "role" in r}   # layout only: '' and absent draw the same
    quals = {}
    for r in q("SELECT entity, attr, value FROM current WHERE entity LIKE 'edge:%' OR entity LIKE 'kind:%'"):
        quals.setdefault(r["entity"], {})[r["attr"].replace(sl.P, "")] = r["value"]
    for f in q("SELECT * FROM sem_field_rows ORDER BY entity"):
        fid = f["entity"][6:]
        t = k._term(conn, fid) or {}
        extra = {r["attr"].replace(sl.P, ""): r["value"] for r in q("SELECT attr, value FROM current WHERE entity = ?", (f["entity"],))}
        origin = conn.execute("SELECT origin FROM current WHERE entity = ? LIMIT 1", (f["entity"],)).fetchone()[0]
        appr = _approval(conn, f["entity"])
        if appr == "approved" and t.get("approval") != "approved":
            appr = "proposed"
        fields.append(dict(id=fid, name=f["label"], role=f["role"], entity=f["entity_kind"], grain=t.get("grain") or "",
                           additivity=extra.get("additivity_note") or f["additivity"] or "", period_anchor=t.get("period_anchor") or "",
                           datatype="" if extra.get("display_type") == "(blank)" else extra.get("display_type", ""),
                           unit=t.get("unit") or "", origin=origin, approval=appr, sensitivity=f["sensitivity"],
                           owner=t.get("owner") or "", source_family=f["source_family"].split("|") if f["source_family"] else [],
                           status=extra.get("status"), meaning=t.get("meaning") or "", formula=extra.get("formula", ""),
                           deprecated_by=extra.get("deprecated_by"), came_from=extra.get("came_from", ""),
                           hierarchy_parent=f["hierarchy_parent"]))
    for e in edges:
        kind, qual = e["kind"].replace(sl.P, ""), quals.get(e["edge"], {})
        if kind == "in_folder":
            paths.append((int(e["edge"].split("-")[-1]), dict(field=e["from_entity"][6:], path=e["to_entity"][7:].split("/"))))
        elif kind in ("use_with", "avoid_with", "needs"):
            pairs.append((e["edge"], {"from": e["from_entity"][6:], "kind": kind, "to": e["to_entity"][6:], "reason": e["rule"]}))
        elif e["edge"].startswith("edge:hier-"):
            hier.append((int(e["edge"].split("-")[-1]), dict(child=e["from_entity"][6:], parent=e["to_entity"][6:], kind=kind,
                                                          approval=e["approval"], came_from=e["rule"])))
        elif e["edge"].startswith("edge:rel-"):
            r = {"id": e["edge"][9:], "from": e["from_entity"][5:], "to": e["to_entity"][5:], "keys": qual["rel_keys"].split("|"),
                 "cardinality": qual["rel_cardinality"], "approval": e["approval"], "kind": e["rule"]}
            if "rel_role" in qual or e["edge"][9:] in had_role:
                r["role"] = qual.get("rel_role", "")
            if qual.get("rel_inactive") == "yes":
                r["inactive"] = True
            rels.append(r)
    for n in q("SELECT * FROM sem_notes ORDER BY entity"):
        cf = conn.execute("SELECT value FROM current WHERE entity = ? AND attr = ?", (n["entity"], sl.P + "came_from")).fetchone()
        origin = conn.execute("SELECT origin FROM current WHERE entity = ? LIMIT 1", (n["entity"],)).fetchone()[0]
        ctx.append(dict(target=n["subject"][6:], kind=n["note_kind"], text=n["note_text"], link=n["note_link"],
                        came_from=cf[0] if cf else "", origin=origin, approval=n["approval"]))
    for ent, qual in sorted(quals.items()):
        if ent.startswith("kind:"):
            e = dict(name=qual["label"], layer=qual["layer"], family=qual["source_family"], grain=qual["entity_grain"])
            if "entity_form" in qual:
                e["form"] = qual["entity_form"]
            ents[ent[5:]] = e
    for f in fields:
        f["hierarchy_capable"] = 1 if (f["hierarchy_parent"] or any(h["parent"] == f["id"] for _, h in hier)) else 0
    order = {f["id"]: i for i, f in enumerate(d["sem_fields"])}
    rel_order = {r["id"]: i for i, r in enumerate(d["sem_relationships"])}
    return dict(sem_hierarchies=[h for _, h in sorted(hier, key=lambda x: x[0])],
                sem_fields=sorted(fields, key=lambda f: order.get(f["id"], 1e9)),
                sem_display_paths=[p for _, p in sorted(paths, key=lambda x: x[0])],
                sem_context=ctx, sem_pairings=[p for _, p in sorted(pairs)],
                sem_relationships=sorted(rels, key=lambda r: rel_order.get(r["id"], 1e9)), entities=ents,
                sources=d["sources"],   # source system names: passed through as drafted (not semantic rows)
                generated_from_store={"data_revision": sl.data_revision(conn), "by": "semantic-layer/ux/studio_bridge.py",
                                      "note": "Generated from store rows. Never edit by hand."})


def diff(a, b):
    """Where the store-generated model differs from the draft (ignoring list order of context rows)."""
    out = []
    for key in ("sem_fields", "sem_display_paths", "sem_pairings", "sem_relationships", "sem_hierarchies"):
        if a[key] != b[key]:
            for x, y in zip(a[key], b[key]):
                if x != y:
                    out.append((key, {kk: (x.get(kk), y.get(kk)) for kk in set(x) | set(y) if x.get(kk) != y.get(kk)}))
            if len(a[key]) != len(b[key]):
                out.append((key, "length %d vs %d" % (len(a[key]), len(b[key]))))
    norm = lambda rows: sorted(json.dumps(r, sort_keys=True) for r in rows)  # noqa: E731
    if norm(a["sem_context"]) != norm(b["sem_context"]):
        out.append(("sem_context", "differs"))
    if a["entities"] != b["entities"]:
        out.append(("entities", "differs"))
    return out


def main():
    os.chdir(HERE)
    subprocess.run([sys.executable, "make_dictionary.py"], check=True)
    draft = json.load(open("dictionary.json"))
    conn = load_into_store(draft)
    model = to_studio(conn, draft)
    problems = diff(draft, model)
    print("round trip through the store:", "matches the draft" if not problems else "DIFFERS")
    for p in problems[:20]:
        print("  ", p)
    if problems:
        sys.exit(1)
    with open("dictionary.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(model, f, indent=1)   # build_store.py now reads the store-generated model
    subprocess.run([sys.executable, "build_store.py", os.path.join(HERE, "..", "..", "data", "stage-a", "inputs"), "store.json"],
                   check=True)
    subprocess.run([sys.executable, "embed.py"], check=True)
    print("wrote studio.html from the store-generated model (revision %d)" % model["generated_from_store"]["data_revision"])


if __name__ == "__main__":
    main()
