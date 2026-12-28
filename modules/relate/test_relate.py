"""Tests for modules/relate: a small invented delivery with one planted problem per relationship kind.

Each planted problem must be proposed by the relation built to see it, nothing may be changed in the data, the SQL
twin must agree with the engine, and proposals must reach the kernel's gate as proposed rows. Run:
    python -m pytest modules/relate/test_relate.py -q      (or: python modules/relate/test_relate.py)
"""
import csv
import os
import random
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import relate  # noqa: E402
import twin  # noqa: E402

DROPS = ["2025-0%d" % m for m in range(1, 7)]
DX = ["E785", "I10", "N186", "F209", "J449", "E1122"]


def make(folder):
    """Writes the invented drops and returns what was planted where."""
    rnd = random.Random(7)
    members = []
    for i in range(120):
        members.append({"member_id": "M%04d" % i, "mbi": "%dQ%03dXK%04d" % (i % 9 + 1, i, 1000 + i),
                        "name": "Servo%s Unit%d" % ("abcdefghij"[i % 10], i), "dob": "19%02d-0%d-1%d" % (30 + i % 40, 1 + i % 9, i % 10),
                        "sex": "F" if i % 2 else "M", "county": "390%02d" % (i % 4), "address": "%d Sprocket Way" % (100 + i)})
    twin_of = dict(members[5], member_id="M9005", mbi="9Z99ZZ9999", name=members[5]["name"].upper())
    manifest = []

    def put(drop, feed, name, header, rows_, extra=None):
        os.makedirs(os.path.join(folder, drop), exist_ok=True)
        with open(os.path.join(folder, drop, name), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            for r in rows_:
                w.writerow([r.get(c, "") for c in header])
            if extra:
                w.writerow(extra)
        manifest.append({"delivery_month": drop, "feed": feed, "file": name})

    claim = 0
    for d, drop in enumerate(DROPS):
        roster_cols = ["member_id", "mbi", "name", "dob", "sex", "county", "address"] + (["plan"] if d >= 3 else [])
        roster = []
        for m in members + ([twin_of] if d >= 2 else []):
            r = dict(m, plan="GOLD")
            if m["member_id"] == "M0008" and d in (2, 4):
                r["sex"] = "F"                      # flips: a depends conflict
            roster.append(r)
        roster.append(dict(members[10], sex="F"))   # same member twice in one drop with two sexes
        put(drop, "ROSTER", "ROSTER_%s.csv" % drop, roster_cols, roster)
        medicare = [{"mbi": m["mbi"], "sex_cd": ("2" if m["sex"] == "F" else "1") if m["member_id"] != "M0012" else "2",
                     "birth": m["dob"].replace("-", "")} for m in members]
        put(drop, "MEDICARE", "MEDICARE_%s.txt" % drop, ["mbi", "sex_cd", "birth"], medicare)
        claims = []
        for k in range(70):
            claim += 1
            m = members[rnd.randrange(120)]
            day = "%s-%02d" % (drop, 1 + rnd.randrange(20))
            thru = "%s-%02d" % (drop, 21 + rnd.randrange(7))
            paid = "%.2f" % (20 + rnd.random() * 300)
            claims.append({"claim_id": "CL%07d" % claim, "mbi": m["mbi"], "dx": DX[claim % len(DX)], "from_dt": day,
                           "thru_dt": thru, "paid": paid})
        if d == 1:
            claims[3]["dx"] = "e785"               # an alias: lower case
            claims[4]["from_dt"], claims[4]["thru_dt"] = claims[4]["thru_dt"], claims[4]["from_dt"]   # order broken
            claims.append(dict(claims[10]))        # a resend
        if d == 4:
            for c in claims:
                c["paid"] = "%d" % round(float(c["paid"]) * 100)    # a month in cents
        header = ["claim_id", "mbi", "dx", "from_dt", "thru_dt", "paid"]
        put(drop, "CLAIMS", "CLAIMS_%s.csv" % drop, header, claims, extra=header if d == 3 else None)
    with open(os.path.join(folder, "MANIFEST.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["delivery_month", "feed", "file"])
        w.writeheader()
        w.writerows(manifest)


def run_once():
    folder = tempfile.mkdtemp(prefix="relate-test-")
    make(folder)
    feeds = relate.load(folder)
    r = relate.Run(feeds).all()
    r.inherit([{"feed": "ROSTER", "column": "mbi", "meaning": "the member's Medicare id", "type": "code",
                "source": "test"}])
    return folder, feeds, r


FOLDER, FEEDS, RUN = run_once()
P = RUN.proposals


def having(rel, act, **kw):
    return [p for p in P if p["relation"] == rel and p["action"] == act and all(str(p[k]) == str(v) for k, v in kw.items())]


def test_every_relation_row_has_a_step_and_every_step_a_row():
    steps = {"same_as", "crosswalk", "fill", "joined", "depends", "unique", "order", "alias", "drift", "echo", "twin",
             "inherit"}
    assert set(relate.RELATIONS) == steps
    for name in steps - {"fill"}:
        assert callable(getattr(relate.Run, name)), name


def test_every_proposal_is_inferred_and_proposed():
    assert P
    for p in P:
        assert p["approval"] == "proposed", p
        assert p["origin"] in ("inferred", "inherited"), p


def test_the_data_is_never_changed():
    again = relate.load(FOLDER)
    assert again == FEEDS


def test_same_as_links_the_two_member_ids():
    assert having("same_as", "link", feed="MEDICARE", column="mbi", other_feed="ROSTER", other_column="mbi") or \
        having("same_as", "link", feed="ROSTER", column="mbi", other_feed="MEDICARE", other_column="mbi")


def test_counters_are_never_linked():
    # a refusal the rows make: short values (line numbers) share values by counting
    assert relate.SETTINGS["min_link_value_length"] >= 3
    for p in having("same_as", "link"):
        assert p["column"] not in ("sex", "sex_cd")


def test_crosswalk_learns_sex_codes_and_holds_the_conflict():
    rows_ = having("crosswalk", "map row", feed="MEDICARE", column="sex_cd") + \
        having("crosswalk", "map row", feed="ROSTER", column="sex")
    pairs = {(p["value"], p["other_value"]) for p in rows_}
    assert pairs & {("2", "F"), ("F", "2")} and pairs & {("1", "M"), ("M", "1")}, pairs
    held = having("crosswalk", "hold", feed="MEDICARE", column="sex_cd") + having("crosswalk", "hold", feed="ROSTER", column="sex")
    assert held, "member M0012's sex disagrees between the feeds"


def test_crosswalk_reads_the_compact_birth_date_as_the_same_date():
    t = having("crosswalk", "transform", feed="MEDICARE", column="birth") + \
        having("crosswalk", "transform", feed="ROSTER", column="dob")
    assert any(p["normalizer"] == "no_punct" for p in t), t


def test_order_proposes_the_check_and_holds_the_broken_claim():
    assert having("order", "check", feed="CLAIMS", column="from_dt", other_column="thru_dt")
    assert len(having("order", "hold", feed="CLAIMS", column="from_dt", other_column="thru_dt")) == 1


def test_alias_reads_lower_case_as_the_common_code():
    a = having("alias", "alias", feed="CLAIMS", column="dx", value="e785")
    assert a and a[0]["other_value"] == "E785"


def test_lossy_normalizers_never_make_an_alias():
    lossy = [r["normalizer"] for r in relate.NORMALIZERS if "alias" not in r["use_for"]]
    assert "first5" in lossy
    assert not [p for p in having("alias", "alias") if p["normalizer"] in lossy]


def test_drift_holds_the_month_in_cents():
    d = [p for p in having("drift", "hold", feed="CLAIMS", column="paid") if p["drop"] == "2025-05"]
    assert d, [p for p in P if p["relation"] == "drift"]


def test_drift_notes_the_column_added_midstream():
    assert having("drift", "column added", feed="ROSTER", column="plan", drop="2025-04")


def test_echo_holds_the_repeated_header():
    assert len(having("echo", "hold", feed="CLAIMS")) == 1


def test_unique_finds_the_resend():
    assert having("unique", "rule", feed="CLAIMS", column="claim_id")
    assert len(having("unique", "resend", feed="CLAIMS", column="claim_id")) == 1


def test_depends_holds_the_same_drop_conflict_and_the_flip():
    held = {p["value"] for p in having("depends", "hold", feed="ROSTER", column="member_id", other_column="sex")}
    assert {"M0008", "M0010"} <= held, held


def test_twin_finds_the_same_member_under_two_ids():
    t = having("twin", "same entity", feed="ROSTER", column="member_id")
    assert any(set(p["value"].split("|")) == {"M0005", "M9005"} for p in t), t


def test_inherit_carries_documentation_across_the_link():
    m = having("inherit", "meaning", feed="MEDICARE", column="mbi")
    assert m and m[0]["value"] == "the member's Medicare id"


def test_settings_are_rows_not_constants():
    old = relate.SETTINGS["min_alias_ratio"]
    try:
        relate.SETTINGS["min_alias_ratio"] = 10 ** 6
        r = relate.Run(FEEDS)
        r.alias()
        assert not r.proposals
    finally:
        relate.SETTINGS["min_alias_ratio"] = old


def test_sql_twin_agrees_with_the_engine():
    out = os.path.join(FOLDER, "out")
    os.makedirs(out, exist_ok=True)
    relate.write(os.path.join(out, "proposals.csv"), P, relate.PROPOSAL_COLUMNS)
    res = twin.check(FEEDS, os.path.join(out, "proposals.csv"))
    assert len(res) >= 5
    assert twin.disagreements(res) == []


def test_sql_twin_catches_a_wrong_count():
    out = os.path.join(FOLDER, "out2")
    os.makedirs(out, exist_ok=True)
    bad = [dict(p) for p in P]
    for p in bad:
        if p["relation"] == "alias":
            p["count"] = int(p["count"]) + 1       # a known-bad input the twin must reject
    relate.write(os.path.join(out, "proposals.csv"), bad, relate.PROPOSAL_COLUMNS)
    assert twin.disagreements(twin.check(FEEDS, os.path.join(out, "proposals.csv")))


def _twin_rejects(change):
    out = tempfile.mkdtemp(prefix="relate-twin-")
    try:
        bent = change([dict(p) for p in P])
        relate.write(os.path.join(out, "proposals.csv"), bent, relate.PROPOSAL_COLUMNS)
        return bool(twin.disagreements(twin.check(FEEDS, os.path.join(out, "proposals.csv"))))
    finally:
        shutil.rmtree(out, ignore_errors=True)


def test_sql_twin_catches_missing_holds_a_made_up_alias_and_an_extra_dependency_hold():
    # the cross-family review showed each of these passing the twin; none may now
    assert having("order", "hold") and having("alias", "alias") and having("depends", "rule")
    assert _twin_rejects(lambda ps: [p for p in ps if not (p["relation"] == "order" and p["action"] == "hold")])
    def fake_alias(ps):
        a = dict(having("alias", "alias")[0], value="ZZZZ", other_value=having("alias", "alias")[0]["other_value"])
        a["count"] = 0
        return ps + [a]
    assert _twin_rejects(fake_alias)
    def extra_hold(ps):
        r = having("depends", "rule")[0]
        return ps + [dict(r, action="hold", value="nobody", other_value="x|y", count=1)]
    assert _twin_rejects(extra_hold)


def test_blank_means_the_same_in_python_and_in_every_sql_row():
    import re as _re
    assert "\t".strip(relate.WS) == "" and " \r\n".strip(relate.WS) == ""
    import sqlite3
    assert sqlite3.connect(":memory:").execute("SELECT trim(?, char(32, 9, 10, 13))", ("\t x \t",)).fetchone()[0] == "x"
    for name in os.listdir(os.path.join(HERE, "rows")):
        text = open(os.path.join(HERE, "rows", name), encoding="utf-8").read()
        for m in _re.finditer(r"\btrim\(", text):
            depth, i = 1, m.end()
            while depth:
                depth += {"(": 1, ")": -1}.get(text[i], 0)
                i += 1
            assert text[m.start():i].endswith("char(32, 9, 10, 13))"), (name, text[m.start():i])
        assert "\r" not in text, name + " has CRLF line endings"


def test_every_row_file_parses_with_one_field_per_column():
    for name in os.listdir(os.path.join(HERE, "rows")):
        with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
            lines = list(csv.reader(f))
        assert {len(r) for r in lines} == {len(lines[0])}, name


def test_reading_says_what_it_could_not_read_and_keeps_values_past_the_header():
    folder = tempfile.mkdtemp(prefix="relate-read-")
    try:
        os.makedirs(os.path.join(folder, "2025-01"))
        with open(os.path.join(folder, "MANIFEST.csv"), "w", encoding="utf-8-sig", newline="") as f:
            f.write("delivery_month,feed,file\n2025-01,A,A.csv\n2025-01,A,GONE.csv\n")
        with open(os.path.join(folder, "2025-01", "A.csv"), "w", newline="") as f:
            f.write("id,name\n1,one\n2,two,surprise\n")
        feeds = relate.load(folder)
        assert len(feeds["A"]) == 2 and relate.LOADED["missing"] == ["2025-01/GONE.csv"]
        run = relate.Run(feeds)
        run.echo()
        assert "GONE.csv" in run.receipts[0]["detail"]
        extra = [p for p in run.proposals if p["action"] == "extra values"]
        assert len(extra) == 1 and extra[0]["value"] == "surprise" and extra[0]["evidence"] == "A.csv:3"
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_proposals_reach_the_kernel_gate_as_proposed_and_links_as_edges():
    import gate
    conn = gate.db.connect()
    assert gate.define_terms(conn, "2026-12-27T11:00Z")["held"] == 0
    picks = having("same_as", "link")[:2] + having("alias", "alias")[:1] + having("order", "hold")[:1]
    res = gate.stage_proposals(conn, picks, "relate-1", "2026-12-27T11:05Z")
    assert res["held"] == 0 and res["admitted"] > 0
    approvals = {a for (a,) in conn.execute("SELECT DISTINCT approval FROM store WHERE entity LIKE 'relate:%'")}
    assert approvals == {"proposed"}
    edges = conn.execute("SELECT edge, kind, approval FROM relationships").fetchall()
    assert len(edges) == 2 and all(k == "same_as" and a == "proposed" for _, k, a in edges)
    edge = edges[0][0]
    gate.db.approve(conn, edge, "a person", "D-relate-1", "2026-12-27T11:10Z")
    assert conn.execute("SELECT approval FROM relationships WHERE edge=?", (edge,)).fetchone()[0] == "approved"


def test_every_proposal_lands_in_one_decision_and_python_agrees_with_the_sql_rows():
    import decide
    decisions, members, domains = decide.group(P)
    assert sorted(m["proposal"] for m in members) == sorted(p["proposal"] for p in P)
    # the twin: the same grouping written plainly in Python must give the same groups and the same rule/case counts
    kinds = {k["relation"]: set(k["rule_actions"].split("|")) for k in relate.rows("decisions.csv")}
    plain = {}
    for p in P:
        g = plain.setdefault((p["relation"], p["feed"], p["column"], p["other_feed"], p["other_column"]), [0, 0])
        g[0 if p["action"] in kinds[p["relation"]] else 1] += 1
    sql = {(d["relation"], d["feed"], d["column"], d["other_feed"], d["other_column"]): [d["rules"], d["cases"]]
           for d in decisions}
    assert sql == plain
    assert len(decisions) < len(P)


def test_a_rule_and_its_cases_are_one_decision_with_one_ask():
    import decide
    decisions, members, _ = decide.group(P)
    of = {m["proposal"]: m for m in members}
    for rule, case in (("check", "hold"), ("rule", "hold")):
        rel = "order" if rule == "check" else "depends"
        r = having(rel, rule)[0]
        held = [p for p in having(rel, case) if p["feed"] == r["feed"] and p["column"] == r["column"]
                and p["other_column"] == r["other_column"]]
        assert held, rel
        assert {of[p["proposal"]]["decision"] for p in held + [r]} == {of[r["proposal"]]["decision"]}
        assert of[r["proposal"]]["role"] == "rule" and all(of[p["proposal"]]["role"] == "case" for p in held)
        d = [x for x in decisions if x["decision"] == of[r["proposal"]]["decision"]][0]
        assert d["cases"] == len(held) and str(len(held)) in d["ask"] and "{" not in d["ask"], d["ask"]


def test_links_chain_into_domains_and_crosswalks_wait_on_their_links():
    import decide
    decisions, _, domains = decide.group(P)
    links = [d for d in decisions if d["relation"] == "same_as" and d["rules"]]
    assert links and all(d["domain"] for d in links)
    assert len(domains) <= len(links) and sum(m["links"] for m in domains) == len(links)
    ids = {d["decision"] for d in links}
    waiting = [d for d in decisions if d["relation"] == "crosswalk"]
    assert waiting and all(d["after"] and set(d["after"].split("|")) <= ids for d in waiting)


def test_one_answer_decides_a_whole_group_in_the_kernel_and_one_by_one_overrides_it():
    import decide
    import gate
    decisions, members, domains = decide.group(P)
    conn = gate.db.connect()
    gate.define_terms(conn, "2026-12-27T12:00Z")
    gate.stage_proposals(conn, P, "relate-all", "2026-12-27T12:01Z")
    res = gate.stage_decisions(conn, decisions, members, domains, "relate-decisions", "2026-12-27T12:02Z")
    assert res["held"] == 0
    of = {m["proposal"]: m["decision"] for m in members}
    order = of[having("order", "check")[0]["proposal"]]
    dep = of[having("depends", "rule")[0]["proposal"]]
    gate.db.approve(conn, "relate-decision:" + order, "a person", "D-order", "2026-12-27T12:03Z")
    gate.db.reject(conn, "relate-decision:" + dep, "a person", "D-dep", "2026-12-27T12:04Z")
    one = [p for p, d in of.items() if d == dep][0]
    gate.db.approve(conn, "relate:" + one, "a person", "D-one", "2026-12-27T12:05Z")
    st = {r["proposal"][len("relate:"):]: r for r in gate.standing(conn)}
    assert len(st) == len(P)
    for p, d in of.items():
        want = ("approved", "its decision") if d == order else ("rejected", "its decision") if d == dep else ("proposed", "")
        if p == one:
            want = ("approved", "itself")
        assert (st[p]["approval"], st[p]["decided_through"]) == want, (p, st[p])
    # a link domain answers every link in it
    dom = domains[0]["domain"]
    gate.db.approve(conn, "relate-domain:" + dom, "a person", "D-dom", "2026-12-27T12:06Z")
    in_dom = {d["decision"] for d in decisions if d["domain"] == dom}
    st = gate.standing(conn)
    assert all(r["approval"] == "approved" and r["decided_through"] == "its domain"
               for r in st if r["decision"] in in_dom)


def test_the_sql_engine_proposes_exactly_what_the_python_engine_does_for_the_relations_it_runs():
    import engine
    out = tempfile.mkdtemp(prefix="relate-sql-")
    try:
        sql = engine.run(FOLDER, out)
        only_py, only_sql, same = engine.compare(P, sql)
        assert not only_py and not only_sql, (only_py[:3], only_sql[:3])
        assert same > 0 and {p["relation"] for p in sql} == engine.PORTED
    finally:
        shutil.rmtree(out, ignore_errors=True)


def test_the_sql_engine_comparison_catches_a_changed_setting():
    import engine
    out = tempfile.mkdtemp(prefix="relate-sql-")
    try:
        sql = engine.run(FOLDER, out)
        bent = [dict(p, support="0.5") if p["relation"] == "order" and p["action"] == "check" else p for p in sql]
        assert engine.compare(P, bent)[0]
    finally:
        shutil.rmtree(out, ignore_errors=True)


def teardown_module(module):
    shutil.rmtree(FOLDER, ignore_errors=True)


class RelateTests(unittest.TestCase):
    """The same tests for `python -m unittest` (the finish gate's runner); pytest collects the functions."""

    @classmethod
    def tearDownClass(cls):
        teardown_module(None)


for _name, _fn in list(globals().items()):
    if _name.startswith("test_") and callable(_fn):
        setattr(RelateTests, _name, lambda self, fn=_fn: fn())


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:      # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(e)[:300])
    teardown_module(None)
    sys.exit(1 if fails else 0)
