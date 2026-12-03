# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run a level-up through the reference kernel's real gate (DRAFT).

The Studio page keeps its store in the browser. This bridge shows the same write path on the kernel in kernel/:
Tamsin's level-3 sheet is admitted through derpybase_mini's gate with dictionary terms; the level-up becomes
semantic_layer.propose() rows (proposed, the sheet untouched); the GM's decision is accept_proposal(), which admits
the new values through the gate and archives the old ones (C6). Nothing is overwritten.

    python kernel_bridge.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
sys.path.insert(0, HERE)
import derpybase_mini as k   # noqa: E402
import semantic_layer as sl  # noqa: E402
import campaign as c         # noqa: E402

T0, T1, T2 = "2026-10-03T22:00:00Z", "2026-11-28T23:00:00Z", "2026-11-29T10:00:00Z"   # level 3; proposal; GM decision
TERMS = [  # attr, meaning, type
    ("level", "character level", "integer"), ("str", "Strength score", "integer"), ("dex", "Dexterity score", "integer"),
    ("con", "Constitution score", "integer"), ("int", "Intelligence score", "integer"), ("wis", "Wisdom score", "integer"),
    ("cha", "Charisma score", "integer"), ("hp_max", "hit point maximum", "integer"), ("feat", "a feat the character has (one row per feat entity)", "text"),
    ("spell", "SRD 5.2.1 spell key", "text"), ("how", "how the character gained it", "text"), ("session", "session the row is dated to", "integer"),
]


def build():
    conn = k.connect()
    sl.install(conn, T0)
    rows = []
    for attr, meaning, typ in TERMS:
        rows += [("term:" + attr, "meaning", meaning), ("term:" + attr, "type", typ), ("term:" + attr, "owner", "campaign wiki (invented)")]
    sl.admit_rows(conn, "dict-campaign", rows, T0)
    sheet = [("char:tamsin", a, str(v)) for a, v, _ in c.SHEET if a in dict((t[0], 1) for t in TERMS) and a != "feat"]
    sheet += [("feat:tamsin:%s" % v, "how", "Sage background") for a, v, _ in c.SHEET if a == "feat"]
    for kk, how, s in c.SPELLBOOK + c.CANTRIPS:
        sheet += [("spell:tamsin:" + kk, "spell", kk), ("spell:tamsin:" + kk, "how", how), ("spell:tamsin:" + kk, "session", str(s))]
    sl.admit_rows(conn, "sheet-L3", sheet, T0, source="character sheet")
    return conn


def current(conn, entity, attr):
    r = conn.execute("SELECT value, approval FROM current WHERE entity=? AND attr=?", (entity, attr)).fetchone()
    return tuple(r) if r else None


def propose_level_up(conn, proposal):
    """Each level-up row becomes a proposal entity. Returns the proposal ids. The sheet is unchanged."""
    pids = []
    for r in c.apply(proposal):
        a, v = r["attr"], str(r["value"])
        if a in ("spellbook", "cantrip"):
            subj, attr, v2 = "spell:tamsin:" + v, "spell", v
        elif a == "feat":
            subj, attr, v2 = "feat:tamsin:" + v, "how", "level 4"
        else:
            subj, attr, v2 = "char:tamsin", a, v
        pids.append(sl.propose(conn, subj, attr, v2, "Tamsin (player)", T1))
    return pids


def accept_all(conn, pids, gm="GM"):
    return [sl.accept_proposal(conn, p, gm, T2) for p in pids]


if __name__ == "__main__":
    conn = build()
    good = {"feat": ("ability-score-improvement", "int+1/con+1"), "spellbook": ["hold-person", "see-invisibility"], "cantrip": "ray-of-frost"}
    assert all(x["ok"] for x in c.gate(dict(good, evidence=[])))
    pids = propose_level_up(conn, good)
    print("proposed:", len(pids), "rows; level is still", current(conn, "char:tamsin", "level"))
    accept_all(conn, pids)
    print("after the GM's decision: level", current(conn, "char:tamsin", "level"), "int", current(conn, "char:tamsin", "int"),
          "hp_max", current(conn, "char:tamsin", "hp_max"))
    print("archived level rows:", conn.execute("SELECT value, superseded_at FROM store WHERE entity='char:tamsin' AND attr='level'"
                                               " AND superseded_at IS NOT NULL").fetchall())
