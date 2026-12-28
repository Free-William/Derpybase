# SPDX-License-Identifier: Apache-2.0
"""Round F of the complete-layer challenge: follow relationships, trees and networks on the tall side.

Will (2026-12-24): find people who were recently added, who have a relative who was recently hospitalized, and who
themselves have a recent diagnosis that would make them qualify for a measure. Every answer here is checked against a
plain-Python reading of the same raw rows (the witness), and every rule has a known-bad case that must fail without it.

Credits: hop receipts (CL-F9) from Codex on DERPY (PR 1117), first_seen windows (CL-F1) from Codex on BEAST (PR 1120),
the Gearwell household register and its kinship busters from Codex on DERPY (PR 1118); hop filters, pairwise paths,
'within', date-aware value sets, under() trees and network() by Claude in the round F synthesis."""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derpybase_mini as k  # noqa: E402
import semantic_layer as sl  # noqa: E402

FAILED = []
T_OLD, T_NEW, T_MODEL = "2025-01-01T00:00:00Z", "2026-05-15T00:00:00Z", "2024-12-01T00:00:00Z"
T_LATER, T_LATER2 = "2026-06-01T00:00:00Z", "2026-06-02T00:00:00Z"
AS_OF = "2026-06-30"


def check(name, ok):
    print(("  ok   " if ok else "  FAIL ") + name)
    if not ok:
        FAILED.append(name)


# member, recently added?, birth_year
MEMBERS = [("M1", True), ("M2", False), ("M3", True), ("M4", False), ("M5", True), ("M6", True), ("M7", False),
           ("M8", False), ("M9", True), ("M10", False), ("M11", True), ("M12", False)]
# link, from, to, relation, valid_from, valid_to (one direction only, as the household register reports them)
KIN = [("K1", "M1", "M2", "sibling", "2020-01-01", None),
       ("K2", "M3", "M4", "sibling", "2020-01-01", None),
       ("K3", "M5", "M5", "sibling", "2020-01-01", None),          # bad data: a person linked to themself
       ("K4", "M6", "M7", "former spouse", "2018-01-01", "2026-04-30"),   # ended before the as-of date
       ("K5", "M8", "M2", "cousin", "2020-01-01", None),
       ("K6", "M9", "M10", "sibling", "2020-01-01", None),
       ("K7", "M12", "M11", "sibling", "2020-01-01", None)]       # one-sided: only M12 -> M11 is on file
STAYS = [("S1", "M2", "2026-06-20"), ("S2", "M4", "2026-06-20"), ("S3", "M5", "2026-06-25"), ("S4", "M7", "2026-06-10"),
         ("S5", "M10", "2026-01-10"), ("S6", "M12", "2026-06-28")]
CLAIMS = [("C1", "M1", "E11.9", "2026-03-01"), ("C3", "M3", "E13.1", "2026-02-01"), ("C5", "M5", "E11.9", "2026-03-01"),
          ("C6", "M6", "E11.9", "2026-03-01"), ("C8", "M8", "E11.9", "2026-03-01"), ("C9", "M9", "E11.9", "2026-03-01"),
          ("C11", "M11", "E11.9", "2026-05-01"), ("C12", "M2", "J45.0", "2026-03-01")]
# value set members: (row, code, valid_from) -- E13.1 joined the set only on 2026-06-01
VALUESET = [("DM1", "E11.9", "2020-01-01"), ("DM2", "E13.1", "2026-06-01")]
TREE = [("E11.9", "E11"), ("E11", "E08-E13"), ("E13.1", "E13"), ("E13", "E08-E13"), ("J45.0", "J45")]

ATTRS = [  # attr, kind, type, sensitivity
    ("plan_code", "member", "text", "internal"), ("birth_year", "member", "integer", "restricted"),
    ("kin_member", "kin", "text", "internal"), ("relative_key", "kin", "text", "internal"), ("relation", "kin", "text", "internal"),
    ("stay_member", "stay", "text", "internal"), ("admit_date", "stay", "date", "internal"),
    ("claim_member", "clm", "text", "internal"), ("dx_code", "clm", "text", "internal"), ("service_date", "clm", "date", "internal")]
JOINS = [("kin-from", "kin", "kin_member"), ("kin-to", "kin", "relative_key"), ("stay", "stay", "stay_member"), ("clm", "clm", "claim_member")]


def world():
    conn = k.connect()
    sl.install(conn, T_MODEL)
    rows = []
    for a, kind, typ, sens in ATTRS:
        rows += [("term:" + a, "meaning", a.replace("_", " ")), ("term:" + a, "type", typ), ("term:" + a, "owner", "round F test")]
    for a, meaning in (("parent", "the node a tree node rolls up to"), ("valueset", "the value set a member row belongs to"),
                       ("code", "a code in a value set")):   # metadata attributes: rows about codes, not about people
        rows += [("term:" + a, "meaning", meaning), ("term:" + a, "type", "text"), ("term:" + a, "owner", "round F test")]
    sl.admit_rows(conn, "dict", rows, T_MODEL)
    sem = []
    for a, kind, typ, sens in ATTRS:
        e = "field:" + a
        sem += [(e, "label", a.replace("_", " ")), (e, "role", "dimension"), (e, "entity_kind", kind), (e, "source_attr", a),
                (e, "transform", "none"), (e, "sensitivity", sens)]
    for name, frm, key in JOINS:
        e = "edge:join-" + name
        sem += [(e, "from", "kind:" + frm), (e, "kind", sl.P + "joins"), (e, "to", "kind:member"), (e, "rule", key + " names a member"),
                (e, "join_from", key), (e, "cardinality", "many_to_one")]
    sl.admit_rows(conn, "model", sem, T_MODEL)
    old = [("member:" + m, a, v) for m, new in MEMBERS if not new for a, v in (("plan_code", "A"), ("birth_year", "1950"))]
    new = [("member:" + m, a, v) for m, new in MEMBERS if new for a, v in (("plan_code", "A"), ("birth_year", "1980"))]
    sl.admit_rows(conn, "members-old", old, T_OLD, origin="observed")
    facts = []
    for kid, a, b, rel, vf, vt in KIN:
        facts += [("kin:" + kid, at, v, vf, vt) for at, v in (("kin_member", "member:" + a), ("relative_key", "member:" + b), ("relation", rel))]
    facts += [("stay:" + s, at, v) for s, m, d in STAYS for at, v in (("stay_member", "member:" + m), ("admit_date", d))]
    facts += [("clm:" + c, at, v) for c, m, dx, d in CLAIMS for at, v in (("claim_member", "member:" + m), ("dx_code", dx), ("service_date", d))]
    facts += [("vsm:" + r, at, v, vf, None) for r, code, vf in VALUESET for at, v in (("valueset", "diabetes_care"), ("code", code))]
    facts += [("icd10:" + c, "parent", "icd10:" + p) for c, p in TREE]
    sl.admit_rows(conn, "facts", facts, T_OLD, origin="observed")
    sl.admit_rows(conn, "members-new", new, T_NEW, origin="observed")
    return conn


# ------------------------------------------------------------------ the witness: plain Python over the raw tuples
def day(s):
    return datetime.date.fromisoformat(s)


def witness(symmetric):
    asof = day(AS_OF)
    recent = {m for m, new in MEMBERS if new}                         # learned within 90 days of the as-of date
    active = [(a, b) for _, a, b, _, vf, vt in KIN if day(vf) <= asof and (vt is None or asof <= day(vt))]
    pairs = set(active) | ({(b, a) for a, b in active} if symmetric else set())
    stayed = {m for _, m, d in STAYS if asof - datetime.timedelta(days=29) <= day(d) <= asof}
    members = {"E11.9": day("2020-01-01"), "E13.1": day("2026-06-01")}
    qualify = {m for _, m, dx, d in CLAIMS if dx in members and members[dx] <= day(d)
               and asof - datetime.timedelta(days=364) <= day(d) <= asof}
    return sorted("member:" + a for a, b in pairs if a != b and a in recent and b in stayed and a in qualify)


RELATIVE_STAYED = "{via(~stay_member{admit_date within 30 days})}"
FORWARD = "via(~kin_member/relative_key%s)" % RELATIVE_STAYED
BACKWARD = "via(~relative_key/kin_member%s)" % RELATIVE_STAYED
QUALIFIES = "via(~claim_member{dx_code in valueset(diabetes_care, service_date) and service_date within 12 months})"
NEW = "first_seen(plan_code, recent)"


def keys(conn, ks):
    return [r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity" % ks["table"])] if ks["status"] == "ok" else ks["status"]


def t1_wills_question():
    conn = world()
    q1 = "%s and %s and %s" % (NEW, FORWARD, QUALIFIES)
    r1 = sl.keyset(conn, q1, "member", valid_on=AS_OF)
    check("Will's question, one direction: status ok", r1["status"] == "ok")
    check("one direction matches the plain-Python witness (%s)" % witness(False), keys(conn, r1) == witness(False))
    q2 = "%s and (%s or %s) and %s" % (NEW, FORWARD, BACKWARD, QUALIFIES)
    r2 = sl.keyset(conn, q2, "member", valid_on=AS_OF)
    check("both directions match the witness (%s)" % witness(True), keys(conn, r2) == witness(True))
    check("the one-sided link counts only when both directions are asked", "member:M11" in keys(conn, r2)
          and "member:M11" not in keys(conn, r1))
    check("every hop filter is named in the result", {h["hop"] for h in r1["hop_filters"]} >= {"relative_key", "~stay_member", "~claim_member"})
    hop_atoms = [a for a in r1["atoms"] if a.get("hops")]
    check("each via atom carries a hop receipt whose last step equals the atom count (PR 1117)",
          hop_atoms and all(a["hops"][-1]["out"] == a["count"] for a in hop_atoms))


def t2_known_bad_cases():
    conn = world()
    def has(expr, m):
        return "member:" + m in keys(conn, sl.keyset(conn, expr, "member", valid_on=AS_OF))
    check("a self-link never makes a person their own relative (M5)", not has(FORWARD, "M5"))
    check("an ended relationship is not followed after it ends (M6)", not has(FORWARD, "M6"))
    check("...but it is followed on a date inside its span", "member:M6" in keys(conn, sl.keyset(
        conn, "via(~kin_member/relative_key)", "member", valid_on="2026-03-01")))
    check("a stay outside the window doesn't count (M9)", not has(FORWARD, "M9"))
    check("the hop condition is on the relative, not the person (M2 had the stay, M1 qualifies through it)",
          has(FORWARD, "M1") and not has(FORWARD, "M2"))
    check("a code added to the value set later never qualifies an earlier claim (M3)", not has(QUALIFIES, "M3"))
    check("...though the set as of today would have let it in (the known-bad reading)", has(
        "via(~claim_member{dx_code in valueset(diabetes_care)})", "M3"))
    r = sl.keyset(conn, "admit_date within 30 days", "stay")
    check("'within' with no as-of date refuses instead of reading today's clock", r["status"].startswith("can't read")
          and "as-of" in r["status"])
    check("a window is measured from the question's own date", keys(conn, sl.keyset(
        conn, "admit_date within 30 days", "stay", valid_on="2026-01-31")) == ["stay:S5"])


def t3_rights_on_every_hop():
    conn = world()
    r = sl.keyset(conn, "via(~kin_member/relative_key{birth_year < 1960})", "member", audience="internal", valid_on=AS_OF)
    check("a restricted attribute read inside a hop filter is refused for internal (%s)" % r["status"], r["status"].startswith("hop relative_key:")
          and "(an attribute not readable by 'internal')" in r["status"])   # NB63 round 8: the one placeholder, no level
    r = sl.keyset(conn, "via(~kin_member/relative_key{birth_year < 1960})", "member", audience="restricted", valid_on=AS_OF)
    check("...and allowed for restricted", r["status"] == "ok")
    r = sl.keyset(conn, FORWARD, "member", valid_on=AS_OF)
    check("hop-filter attributes are reported as data reads, so the mart boundary sees them (CL16)",
          ("stay", "admit_date") in [tuple(x) for x in r["data_pairs"]])


def t4_trees():
    conn = world()
    r = sl.keyset(conn, "under(dx_code, icd10:E11)", "clm")
    check("under() keeps the node and everything below it", keys(conn, r) == sorted(
        "clm:" + c for c, _, dx, _ in CLAIMS if dx == "E11.9"))
    r = sl.keyset(conn, "under(dx_code, icd10:E08-E13)", "clm")
    check("a higher node keeps both branches", keys(conn, r) == sorted("clm:" + c for c, _, dx, _ in CLAIMS if dx[0] == "E"))
    check("a tree reads inside a hop too", keys(conn, sl.keyset(conn, "via(~claim_member{under(dx_code, icd10:J45)})", "member"))
          == ["member:M2"])
    sl.admit_rows(conn, "bad-tree", [("bad:A", "parent", "bad:B"), ("bad:B", "parent", "bad:A"), ("bad:C", "parent", "bad:A")], T_LATER)
    check("a cycle is refused, not walked forever", "cycle" in sl.keyset(conn, "under(dx_code, bad:A)", "clm")["status"])
    # a second source (since kernel v0.3.9 a source's own later period trims its earlier one; two sources disagreeing stay)
    sl.admit_rows(conn, "two-parents", [("icd10:E11.9", "parent", "icd10:J45", "2026-01-01", None)], T_LATER2,
                  source="second-coder")
    parents = conn.execute("SELECT COUNT(*) FROM current WHERE entity = 'icd10:E11.9' AND attr = 'parent'").fetchone()[0]
    r = sl.keyset(conn, "under(dx_code, icd10:E11)", "clm", valid_on=AS_OF)
    check("(the store now holds %d current parent rows for E11.9)" % parents, parents == 2)
    check("a node with two parents on one date is refused", "two parents" in r["status"])


def t5_network_and_flip():
    conn = world()
    q = "%s and (%s or %s) and %s" % (NEW, FORWARD, BACKWARD, QUALIFIES)
    net = sl.network(conn, q, "member", "kin", "kin_member", "relative_key", "relation", valid_on=AS_OF)
    matched = [n["id"] for n in net["nodes"] if n["matched"]]
    check("network: the matched nodes are exactly the key set (same total when flipped)", matched == witness(True)
          and net["count"] == len(matched))
    check("network: each matched person is drawn with their relative and the relation", {
        (e["source"], e["target"], e.get("label")) for e in net["edges"]} >= {("member:M1", "member:M2", "sibling"),
                                                                             ("member:M12", "member:M11", "sibling")})
    net_all = sl.network(conn, "plan_code = A", "member", "kin", "kin_member", "relative_key", "relation", valid_on=AS_OF)
    check("network: a self-link is reported, never drawn", net_all["self_links"] == ["kin:K3"]
          and not any(e["source"] == e["target"] for e in net_all["edges"]))
    check("network: an ended link isn't drawn", not any(e["id"] == "kin:K4" for e in net_all["edges"]))
    conn.execute("UPDATE store SET value = 'restricted' WHERE entity = 'field:relation' AND attr = ?", (sl.P + "sensitivity",))
    net_hidden = sl.network(conn, "plan_code = A", "member", "kin", "kin_member", "relative_key", "relation", valid_on=AS_OF)
    check("network: a label the viewer can't read is left off, and says so by the one placeholder (%s)" % net_hidden.get("label_hidden"),
          net_hidden.get("label_hidden") == "(an attribute not readable by 'internal')"
          and not any("label" in e for e in net_hidden["edges"]) and net_hidden["edges"])
    net_none = sl.network(conn, "plan_code = A", "member", "kin", "kin_member", "relative_key", "nonexistent_lbl_xyz", valid_on=AS_OF)
    check("network: ... and a label attribute that doesn't exist reads exactly the same (NB63 round 8, R7-B1)",
          net_none.get("label_hidden") == net_hidden.get("label_hidden") and net_none["edges"] == net_hidden["edges"])


def t6_break_it():
    """Antigravity's break-it pass on PR 1113 (F01-F07, Discussions 2026-12-25-pr1113-round-f-breakit-antigravity-derpy)
    and Codex on BEAST's self-link and false-cycle finds (PR 1204): each case failed before its fix."""
    net = lambda c, lk, **kw: sl.network(c, "plan_code = A", "member", lk, "kin_member", "relative_key", "relation", valid_on=AS_OF, **kw)
    conn = world()
    check("F01 a wildcard or undeclared link kind is refused, never read", all(
        net(conn, lk)["status"] != "ok" and not net(conn, lk)["edges"] for lk in ("*", "ki*", "nope", "kin:K1")))
    sl.admit_rows(conn, "secret", [("member:MS", "birth_year", "1940"), ("kin:K8", "kin_member", "member:M1", "2020-01-01", None),
                                   ("kin:K8", "relative_key", "member:MS", "2020-01-01", None),
                                   ("kin:K8", "relation", "sibling", "2020-01-01", None)], T_LATER, origin="observed")
    n = net(conn, "kin")
    check("F06 a neighbour the viewer can read nothing about is neither drawn nor linked, only counted", n["status"] == "ok"
          and "member:MS" not in {x["id"] for x in n["nodes"]} and not any("member:MS" in (e["source"], e["target"]) for e in n["edges"])
          and n["hidden"] >= 1 and "table" not in n)
    n_r = net(conn, "kin", audience="restricted")
    check("F06 ...and the audience that may read it sees it", "member:MS" in {x["id"] for x in n_r["nodes"]})

    conn = world()
    temp = lambda: conn.execute("SELECT COUNT(*) FROM sqlite_temp_master WHERE type = 'table'").fetchone()[0]
    before = temp()
    r = sl.keyset(conn, "via(~stay_member{admit_date within 30 days}) and birth_year > 1900", "member", valid_on=AS_OF)
    check("F02 a refused question leaves no hop tables behind", r["status"] != "ok" and temp() == before)
    r = sl.keyset(conn, "via(~stay_member{approval(admit_date) = proposed})", "member", valid_on=AS_OF)
    check("F02 a hop that reads proposed rows makes the whole answer exploration", r["status"] == "ok" and r["exploration"]
          and r["label"].startswith("exploration"))

    conn = world()
    r = sl.keyset(conn, "via(~kin_member/relative_key/~stay_member{admit_date within 30 days})", "member", valid_on=AS_OF)
    check("F03 a path that passes back through the starting kind never reaches the start's own facts",
          r["status"] == "ok" and "member:M5" not in keys(conn, r))
    r = sl.keyset(conn, "via(~kin_member/relative_key/~stay_member/admit_date) >= 2026-06-01", "member", valid_on=AS_OF)
    check("F03 ...also with a comparison on the leaf", r["status"] == "ok" and "member:M5" not in keys(conn, r))

    check("F04 a wildcard tree is refused", sl.keyset(conn, "under(dx_code, *:x)", "clm", valid_on=AS_OF)["status"] != "ok"
          and sl.keyset(conn, "under(dx_code, icd*:E11)", "clm", valid_on=AS_OF)["status"] != "ok")
    sl.admit_rows(conn, "dict2", [("term:clinic", "meaning", "the clinic a member is attributed to"), ("term:clinic", "type", "text"),
                                  ("term:clinic", "owner", "round F test")], T_LATER)
    sl.admit_rows(conn, "model2", [("field:clinic", a, v) for a, v in (("label", "clinic"), ("role", "dimension"), ("entity_kind", "member"),
                  ("source_attr", "clinic"), ("transform", "none"), ("sensitivity", "internal"))], T_LATER)
    sl.admit_rows(conn, "orgs", [("member:M1", "clinic", "org:clinic1"), ("org:clinic1", "parent", "org:net")], T_LATER, origin="observed")
    r = sl.keyset(conn, "under(clinic, org:net)", "member", valid_on=AS_OF)
    check("F04 a value that is already a tree key is not prefixed twice", keys(conn, r) == ["member:M1"])
    sl.admit_rows(conn, "cycle", [("icd10:E08-E13", "parent", "icd10:E11")], T_LATER2, origin="observed")
    r = sl.keyset(conn, "under(birth_year, icd10:E08-E13)", "member", valid_on=AS_OF)
    check("F04 a refused attribute is refused for the audience before the tree is checked (no shape oracle)",
          r["status"] != "ok" and "cycle" not in r["status"] and "parent" not in r["status"])

    conn = world()
    r = sl.keyset(conn, "dx_code in valueset(diabetes_care, dx_code)", "clm", valid_on=AS_OF)
    check("F05 a text attribute is not a fact date", r["status"] == "ok" and keys(conn, r) == [])
    sl.admit_rows(conn, "vs-old", [("vsm:DM3", "valueset", "diabetes_care", "2019-01-01", "2025-12-31"),
                                   ("vsm:DM3", "code", "J45.0", "2019-01-01", None)], T_LATER, origin="observed")
    r = sl.keyset(conn, "dx_code in valueset(diabetes_care, service_date)", "clm", valid_on=AS_OF)
    check("F05 a member whose valueset row ended doesn't qualify a later claim", r["status"] == "ok" and "clm:C12" not in keys(conn, r))
    r = sl.keyset(conn, "dx_code in valueset(diabetes_care)", "clm")
    check("F05 valueset with no fact date and no as-of date refuses instead of using every span", r["status"] != "ok")

    conn = world()
    check("F07 'daysss' is not a unit", sl.keyset(conn, "admit_date within 3 daysss", "stay", valid_on=AS_OF)["status"] != "ok")
    r = sl.keyset(conn, FORWARD, "member", valid_on=AS_OF)
    rules = [h["rule"] for a in r["atoms"] for h in a.get("hops", [])] + [a["atom"] for a in r["atoms"]]
    check("F07 the receipt shows each hop filter, not a placeholder", rules and not any("{#" in x for x in rules)
          and any("admit_date within 30 days" in x for x in rules))
    r = sl.keyset(conn, NEW, "member", known_at=AS_OF + "T23:59:59Z")
    check("F07 first_seen accepts known_at alone as the as-of date", r["status"] == "ok" and r["count"] == 6)

    conn = world()   # second pass at d8d0cc1: B4 and B5
    r = sl.keyset(conn, "via(~kin_member/relative_key{via(~stay_member)})", "member", valid_on=AS_OF)
    sl.admit_rows(conn, "dict3", [("term:nickname", "meaning", "a restricted free-text name"), ("term:nickname", "type", "text"),
                                  ("term:nickname", "owner", "round F test")], T_LATER)
    sl.admit_rows(conn, "model3", [("field:nickname", a, v) for a, v in (("label", "nickname"), ("role", "dimension"),
                  ("entity_kind", "member"), ("source_attr", "nickname"), ("transform", "none"), ("sensitivity", "restricted"))], T_LATER)
    st = [sl.keyset(conn, "sum_via(~kin_member/relative_key/%s) > 0" % a, "member", valid_on=AS_OF)["status"] for a in ("birth_year", "nickname")]
    check("B1 a restricted measure is refused the same way whatever its type (no type oracle before the gate)",
          all(x != "ok" and "numer" not in x for x in st))
    check("B4 the kinds a hop filter reaches go to the mart check like any other path", "stay" in r["via_targets"])
    n = sl.network(conn, "via(~stay_member{approval(admit_date) = proposed})", "member", "kin", "kin_member", "relative_key",
                   valid_on=AS_OF)
    check("B5 a network built on an exploration key set says so", n["status"] == "ok" and n["exploration"]
          and n["label"].startswith("exploration"))


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("t") and name[1:2].isdigit() and callable(fn):
            print(name)
            fn()
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromNames(["test_path_aggregates", "test_tree_closure"])
    check("fact grain and dated closure", unittest.TextTestRunner().run(suite).wasSuccessful())
    print("%d failed" % len(FAILED))
    sys.exit(1 if FAILED else 0)
