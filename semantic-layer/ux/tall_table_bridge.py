#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""How it works: the tall table as the hero, in three visual metaphors (DRAFT).

Runs the reference kernel once on the stage-A inputs (pipeline_bridge.run), then reads real rows out of its intake and
store tables for the page to animate: one Bluebonnet claim row as it tips over into tall rows, the tags each row
carries or gains, the holds, the one inferred link, what the store is made of, and what the tags let later steps do
(two clocks, approval, lineage, pivots, the dictionary as rows). Nothing on the page is typed in by hand.

This is the reference kernel, not the flagship build: it doesn't fold claim chains, settle amounts or apply
precedence. It never opens data/stage-a/planted/.

Run from this folder:   python tall_table_bridge.py      (writes tall_table.html)
Python 3.9+, standard library only.
"""
import json
import os
import sys

import pipeline_bridge as pb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pagekit"))
import pagekit  # noqa: E402
HERO_ROW = "BBH-000001"          # the first data row of Bluebonnet's first claim file
EDGE = "edge:ver-BB:BB002400447#v2"
HELD_SHOW = ("sex", "zip", "bb_line_status")


def build(conn=None, it=None, log=None):
    if conn is None:
        conn, it, log, _ = pb.run()
    q = lambda sql, a=(): conn.execute(sql, a).fetchall()  # noqa: E731
    with open(os.path.join(HERE, "pipeline.json"), encoding="utf-8") as f:
        p = json.load(f)
    terms = {t[0]: t for t in p["terms"]}

    # the hero: one wide source row, its tall intake rows and the store rows they became
    raw = it.raw[HERO_ROW]
    batch, srow, ent = q("SELECT batch_id, source_row, entity FROM intake WHERE source_row=? LIMIT 1", (HERO_ROW,))[0]
    fi = next(f for f in p["files"] if f.get("batch") == batch and f["kind"] == "claims" and any(c["key"] for c in f["cols"])
              and f["file"].startswith("bb_claims_header"))
    col_of = {c["key"]: c["name"] for c in fi["cols"] if c["key"]}
    intake = q("SELECT attr, value, source, origin, valid_from, valid_to FROM intake WHERE source_row=? AND entity=? ORDER BY row_id",
               (HERO_ROW, ent))
    store = {r[0]: r for r in q("SELECT attr, value, origin, approval, approved_by, learned_at, came_from, admitted_in, stmt_id "
                                "FROM store WHERE entity=?", (ent,))}
    cells = []
    for attr, value, source, origin, vf, vt in intake:
        s = store[attr]
        t = terms[attr]
        cells.append({"col": col_of.get(attr), "raw": raw.get(col_of.get(attr), value), "attr": attr, "value": value,
                      "stored": s[1], "stmt": s[8], "type": t[2], "unit": t[3], "blank": t[5], "meaning": t[1]})
    s0 = next(iter(store.values()))
    hero = {"file": fi["file"], "payer": p["payers"]["BB"], "batch": batch, "source_row": srow, "entity": ent,
            "source": intake[0][2], "origin": intake[0][3], "valid_from": intake[0][4],
            "approval": s0[3], "approved_by": s0[4].split(" (")[0], "learned_at": s0[5], "receipt": s0[6],
            "wide_cols": len(fi["cols"]), "cells": cells}

    # every row has the same columns; the store's extra columns are the tags a row gains at the gate
    cols = lambda t: [r[1] for r in q("PRAGMA table_info(%s)" % t)]  # noqa: E731
    intake_cols, store_cols = cols("intake"), cols("store")

    holds = [{"entity": r[0], "attr": r[1], "value": r[2], "code": r[3], "reason": r[4], "batch": r[5], "source_row": r[6]}
             for r in q("SELECT entity, attr, value, code, reason, batch_id, source_row FROM holds ORDER BY hold_id")]
    held_show = []
    for a in HELD_SHOW:
        h = next(x for x in holds if x["attr"] == a)
        held_show.append(h)

    inferred = q("SELECT entity, attr, value, approval, learned_at FROM store WHERE origin='inferred' ORDER BY stmt_id")
    edge = q("SELECT attr, value, origin, approval FROM store WHERE entity=? ORDER BY attr", (EDGE,))
    term = q("SELECT attr, value FROM store WHERE entity='term:paid_total' ORDER BY attr")

    kinds = {"clm": "claim versions", "line": "claim lines", "mbr": "members", "edge": "links", "term": "dictionary"}
    comp = q("SELECT substr(entity, 1, instr(entity, ':') - 1) AS k, count(*), count(DISTINCT entity) FROM store GROUP BY k")
    composition = [{"kind": k, "name": kinds.get(k, k), "rows": n, "things": e} for k, n, e in
                   sorted(comp, key=lambda r: -r[1])]

    known = [{"cutoff": c["cutoff_id"], "as_of": c["as_of_utc"][:10], "meaning": c["meaning"],
              "claims": sum(p["known"][c["cutoff_id"]].values())} for c in p["cutoffs"]]
    approvals = dict(q("SELECT approval, count(*) FROM store GROUP BY approval"))
    n_intake = q("SELECT count(*) FROM intake")[0][0]
    # what became of every intake row: the gate's outcome per row, or no outcome at all (a refused unit)
    intake_fate = dict(q("SELECT coalesce(o.outcome, 'refused unit'), count(*) FROM intake i LEFT JOIN outcomes o "
                         "USING (batch_id, source_row, entity, attr) GROUP BY 1"))
    assert sum(intake_fate.values()) == n_intake
    intake_kinds = dict(q("SELECT CASE WHEN entity LIKE 'term:%' THEN 'dictionary' WHEN entity LIKE 'edge:%' THEN 'links' "
                          "ELSE 'facts' END, count(*) FROM intake GROUP BY 1"))
    refused = next(((x["batch"], x["rows"]) for x in log if not x["ok"]), None)
    n_store = q("SELECT count(*) FROM store")[0][0]
    # rows the gate wrote that no intake row maps to: when a later period trims an earlier one, the kernel archives the
    # earlier row whole and writes back what's left of it (derpybase_mini._trim_days, outcome 'trimmed')
    n_trimmed = q("SELECT count(*) FROM outcomes WHERE outcome = 'trimmed'")[0][0]
    assert n_store == p["generated"]["store_rows"], "the kernel run must match pipeline.json"
    files = [f for f in p["files"] if f.get("batch") in set(p["intake_batches"])]

    return {
        "made_by": "semantic-layer/ux/tall_table_bridge.py",
        "kernel": p["generated"]["kernel"], "policy": p["generated"]["policy"],
        "files": len(files), "rows_in": sum(f["rows"] for f in files),
        "intake_rows": n_intake, "store_rows": n_store, "intake_cols": intake_cols, "store_cols": store_cols,
        "gained": [c for c in store_cols if c not in intake_cols and c not in ("stmt_id",)],
        "hero": hero, "holds": len(holds), "held_show": held_show, "hold_codes": sorted({h["code"] for h in holds}),
        "inferred": {"rows": len(inferred), "entity": inferred[0][0] if inferred else None,
                     "kind": next((v for e, a, v, *_ in inferred if a == "kind"), None),
                     "rule": next((v for e, a, v, *_ in inferred if a == "rule"), None)},
        "edge": {"entity": EDGE, "rows": [list(r) for r in edge]},
        "term": [list(r) for r in term],
        "composition": composition, "known": known, "approvals": approvals,
        "dictionary_keys": len(p["terms"]), "wiki_pages": len(p["wiki"]),
        "intake_fate": intake_fate, "trimmed": n_trimmed, "intake_kinds": intake_kinds, "holds_intake": len(p["pre_holds"]),
        "refused": {"batch": refused[0], "rows": refused[1]} if refused else None,
        "null_values": q("SELECT count(*) FROM store WHERE value IS NULL")[0][0],
    }


def main():
    data = build()
    pagekit.write_data(os.path.join(HERE, "tall_table_app.html"), os.path.join(HERE, "tall_table.html"),
                       data, ensure_ascii=False)
    print("wrote tall_table.html:", data["intake_rows"], "intake rows,", data["store_rows"], "store rows,",
          len(data["hero"]["cells"]), "hero cells")
    return data


if __name__ == "__main__":
    main()
