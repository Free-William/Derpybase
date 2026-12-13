#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""How DERPYBase works, in snap pieces: the inner workings and the reshaping people need, as boards you snap and unsnap.

Runs the reference kernel on the stage-A inputs and once per candidate fix, then reads real rows for four boards:

  reshape   one member's claims as the store keeps them (tall rows) and as a person asks for them (one wide row per
            something). The teeth on a column are what its value really varies by, measured on these rows, so a pivot
            that would need two values in one cell is refused before it is drawn, and the fix is one click.
  shape     star or one big table: claim versions as the fact, member, payer and claim lines as the pieces joined in.
            Lines are one-to-many, so joining them raw would repeat a claim's paid total on every line; the board says so.
  gate      real holds and their failed checks. Replay a fix against the exact fact before offering it.
            A reversed coverage span stays held until the source dates are corrected.
  clocks    the two clocks: claim versions known per service month at each cutoff, from the kernel's believed().

Nothing on the page is typed in by hand. This is the reference kernel, not the flagship build. It never opens
data/stage-a/planted/.

Run from this folder:   python explain_bridge.py      (writes explain.html)
Python 3.9+, standard library only.
"""
import json
from contextlib import closing
import os
import re

import pipeline_bridge as pb
from pipeline_rows import ROWS, rows

HERE = os.path.dirname(os.path.abspath(__file__))
LEVELS = ("member", "claim", "version")     # the reshape board's tooth slots, coarse to fine
SHOW = ("payer", "sex", "dob", "zip", "svc_from", "bill_kind", "billing_name", "billed_total", "paid_total", "paid_date")


def gate_rules(path=ROWS / "checks.csv"):
    checks = {}
    for r in rows(path, "code check label", "code"):
        if not r["check"] or not r["label"] or r["check"] in checks:
            raise ValueError(f"{path}: empty or duplicate check {r}")
        checks[r["check"]] = (r["code"], r["label"])
    return {code: key for key, (code, _) in checks.items()}, [[key, label] for key, (_, label) in checks.items()]


def claim_of(entity):
    return entity.split("#")[0]


def pick_member(q, need_lines=1, need_claims=2):
    """A Bluebonnet member with a claim re-sent as a new version (so as-of matters), at least `need_claims` claims and a
    version with at least `need_lines` lines. Chosen by a rule, never by hand."""
    lines = {}
    for (ent,) in q("SELECT DISTINCT entity FROM store WHERE entity LIKE 'line:BB:%'"):
        ver = "clm:" + ":".join(ent.split(":")[1:3])
        lines[ver] = lines.get(ver, 0) + 1
    best = None
    for mid, ents in q("SELECT value, group_concat(DISTINCT entity) FROM store WHERE entity LIKE 'clm:BB:%' "
                       "AND attr='member_id' GROUP BY value ORDER BY value"):
        ents = ents.split(",")
        nc, nv, nl = len({claim_of(e) for e in ents}), len(ents), max(lines.get(e, 0) for e in ents)
        if nc >= need_claims and nv > nc and nl >= need_lines and (best is None or (nc, nv) > best[1:]):
            best = (mid, nc, nv)
    assert best, "the stage-A store should hold such a member"
    return best[0]


def releases(held):
    """Only credit a fix when this exact source fact has a successful outcome in a fresh kernel run."""
    found = {}
    for fix in pb.FIXES:
        with closing(pb.run({fix})[0]) as trial:
            accepted = trial.execute("SELECT batch_id, source_row, entity, attr FROM outcomes "
                                     "WHERE outcome IN ('admitted', 'unchanged', 'corroborated')")
            for key in held.intersection(accepted):
                if key in found:
                    raise ValueError(f"adjustments.csv: both {found[key]} and {fix} resolve {key}")
                found[key] = fix
    return found


def build(conn=None, it=None, log=None):
    if conn is None:
        conn, it, log, manifest = pb.run()
    else:
        manifest = pb.read("load_manifest.csv")
    q = lambda sql, a=(): conn.execute(sql, a).fetchall()  # noqa: E731
    p = pb.export(conn, it, log, manifest)
    terms = {t[0]: {"meaning": t[1], "type": t[2], "grain": t[7]} for t in p["terms"]}

    # ---------------------------------------------------------------- reshape: one member's tall rows
    mid = pick_member(q)
    member = "mbr:BB:" + mid
    versions = [r[0] for r in q("SELECT DISTINCT entity FROM store WHERE entity LIKE 'clm:BB:%' AND attr='member_id' "
                                "AND value=? ORDER BY entity", (mid,))]
    tall = []
    for ent in [member] + versions:
        for a, v, lr, origin, appr, stmt in q("SELECT attr, value, learned_at, origin, approval, stmt_id FROM store "
                                              "WHERE entity=? ORDER BY attr", (ent,)):
            if a in SHOW:
                tall.append({"entity": ent, "attr": a, "value": v, "learned_at": lr, "origin": origin, "approval": appr,
                             "stmt": stmt})
    # The teeth on a column: the coarsest level at which its value is single-valued, measured over the whole store
    # (every claim version), not declared and not just this member. Member attributes ride along on every claim.
    claim_rows = [r for r in tall if r["entity"] != member]
    teeth = {}
    for a in SHOW:
        if any(r["attr"] == a for r in claim_rows):
            by_version = q("SELECT count(*) FROM (SELECT substr(entity, 1, instr(entity, '#') - 1) AS c FROM store "
                           "WHERE entity LIKE 'clm:%' AND attr=? GROUP BY c HAVING count(DISTINCT coalesce(value, '')) > 1)", (a,))[0][0]
            by_claim = q("SELECT count(*) FROM (SELECT m.value FROM store s JOIN store m ON m.entity=s.entity AND m.attr='member_id' "
                         "WHERE s.entity LIKE 'clm:%' AND s.attr=? GROUP BY m.value HAVING count(DISTINCT coalesce(s.value, '')) > 1)", (a,))[0][0]
            teeth[a] = list(LEVELS) if by_version else ["member", "claim"] if by_claim else ["member"]
        elif any(r["attr"] == a for r in tall):
            teeth[a] = ["member"]
    replaces = [list(r) for r in q("SELECT e1.value, e2.value FROM store e1 JOIN store e2 ON e1.entity=e2.entity "
                                   "WHERE e1.attr='from' AND e2.attr='to' AND e1.entity LIKE 'edge:ver-BB:%' "
                                   "AND e1.value IN (" + ",".join("?" * len(versions)) + ") ORDER BY e1.value", versions)]
    learned = sorted({r["learned_at"] for r in claim_rows})

    # ---------------------------------------------------------------- shape: claim versions joined to their pieces
    # Its own sample: a member with a re-sent claim whose versions have two or more lines each, so a raw join fans out.
    smid = pick_member(q, need_lines=2, need_claims=1)
    s_member = "mbr:BB:" + smid
    s_versions = [r[0] for r in q("SELECT DISTINCT entity FROM store WHERE entity LIKE 'clm:BB:%' AND attr='member_id' "
                                  "AND value=? ORDER BY entity", (smid,))]
    s_rows = [{"entity": e2, "attr": a, "value": v, "learned_at": lr} for e2 in [s_member] + s_versions
              for a, v, lr in q("SELECT attr, value, learned_at FROM store WHERE entity=? ORDER BY attr", (e2,))
              if a in ("payer", "sex", "dob", "zip", "coverage", "svc_from", "billing_name", "billed_total", "paid_total")]
    lines = []
    for ent, a, v in q("SELECT entity, attr, value FROM store WHERE entity LIKE 'line:BB:%' AND attr IN "
                       "('line_code', 'line_paid_total') ORDER BY entity, attr"):
        hdr = "clm:" + ":".join(ent.split(":")[1:3])     # line:BB:BB002400447#v1:2 belongs to clm:BB:BB002400447#v1
        if hdr in s_versions:
            lines.append({"entity": ent, "version": hdr, "attr": a, "value": v})

    # ---------------------------------------------------------------- gate: real holds and admitted neighbours
    check_of, checks = gate_rules()
    resolved = releases(set(q("SELECT batch_id, source_row, entity, attr FROM holds")))

    def held(batch, source_row, entity, attr, value, code, reason):
        if code not in check_of:
            raise ValueError(f"checks.csv: no check for {code} on {attr} in {batch}")
        release = resolved.get((batch, source_row, entity, attr))
        return dict(batch=batch, source_row=source_row, entity=entity, attr=attr, value=value, code=code,
                    reason=reason, check=check_of[code], release=release,
                    release_title=pb.ADJUSTMENTS[release]["title"] if release else None)

    holds = [held(*r) for r in q("SELECT batch_id, source_row, entity, attr, value, code, reason FROM holds ORDER BY hold_id")]
    pre = [held(**h) for h in it.pre_holds]
    # one admitted value per held key, from the same batch, so each refused piece has a neighbour that fits
    admitted = []
    for h in holds:
        r = q("SELECT o.batch_id, o.source_row, o.entity, o.attr, o.value FROM outcomes o WHERE o.batch_id=? AND "
              "o.attr=? AND o.outcome='admitted' AND o.value IS NOT NULL AND o.value <> '' ORDER BY o.source_row LIMIT 1",
              (h["batch"], h["attr"]))
        if r and not any(a["attr"] == h["attr"] for a in admitted):
            admitted.append({"batch": r[0][0], "source_row": r[0][1], "entity": r[0][2], "attr": r[0][3],
                             "value": r[0][4]})
    gate_terms = {k: p["gate_terms"][k] for k in sorted({h["attr"] for h in holds + pre}) if k in p["gate_terms"]}

    return {
        "made_by": "semantic-layer/ux/explain_bridge.py",
        "kernel": p["generated"]["kernel"], "store_rows": p["generated"]["store_rows"],
        "payers": p["payers"],
        "reshape": {"member": member, "member_id": mid, "versions": versions, "rows": tall, "teeth": teeth,
                    "replaces": replaces, "learned": learned,
                    "names": {a: terms[a]["meaning"] for a in teeth}, "types": {a: terms[a]["type"] for a in teeth}},
        "shape": {"member": s_member, "member_id": smid, "versions": s_versions, "rows": s_rows, "lines": lines,
                  "replaces": [list(r) for r in q("SELECT e1.value, e2.value FROM store e1 JOIN store e2 ON e1.entity=e2.entity "
                                                  "WHERE e1.attr='from' AND e2.attr='to' AND e1.entity LIKE 'edge:ver-BB:%' AND e1.value IN ("
                                                  + ",".join("?" * len(s_versions)) + ") ORDER BY e1.value", s_versions)]},
        "gate": {"checks": checks, "holds": holds, "pre": pre, "admitted": admitted, "terms": gate_terms,
                 "patches": pb.PATCHES, "adjustments": {k: v["title"] for k, v in pb.ADJUSTMENTS.items()}},
        "clocks": {"cutoffs": p["cutoffs"], "known": p["known"]},
    }


def build_page(data):
    """explain.html = Studio's stylesheet (read from app.html, not copied) + snap.css + the snap kit + the page."""
    app = open(os.path.join(HERE, "app.html"), encoding="utf-8").read()
    css = app[app.index("<style>") + 7: app.index("</style>")]
    css = re.sub(r"/\*[A-Z]+CSS\*/\n?", "", css)  # Studio's module-sheet placeholders are filled by studio_bridge only
    rd = lambda *p: open(os.path.join(HERE, *p), encoding="utf-8").read()  # noqa: E731
    page = rd("explain_app.html")
    for marker in ("/*STUDIO_CSS*/", "/*SNAPCSS*/", "/*KITCSS*/", "<script>/*KITJS*/</script>", "/*DATA*/null"):
        assert page.count(marker) == 1, marker
    page = (page.replace("/*STUDIO_CSS*/", css).replace("/*SNAPCSS*/", rd("snap", "snap.css"))
            .replace("/*KITCSS*/", rd("snap", "kit.css"))
            .replace("<script>/*KITJS*/</script>", "<script>" + rd("snap", "kit.js").replace("</script", "<\\/script") + "</script>")
            .replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")))
    with open(os.path.join(HERE, "explain.html"), "w", encoding="utf-8") as f:
        f.write(page)


def main():
    data = build()
    build_page(data)
    r = data["reshape"]
    print("wrote explain.html: member %s, %d claim versions, %d tall rows; %d holds + %d intake holds"
          % (r["member_id"], len(r["versions"]), len(r["rows"]), len(data["gate"]["holds"]), len(data["gate"]["pre"])))
    return data


if __name__ == "__main__":
    main()
