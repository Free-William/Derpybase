"""Checks for the bit-flag fork. Run: python test_bitflags.py (stdlib; numpy and duckdb used if present)."""
import copy
import os
import re
import sqlite3
import sys

import bitflags as B
import synth

S = "chronic"
R = B.Rows()
ROBOTS = []
MEMBERS, CLAIMS = synth.build(3000, robots=ROBOTS)
PTALL, PHOLDS = synth.profile(ROBOTS)
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("%s %s %s" % ("ok  " if ok else "FAIL", name, detail))


def data(version=None, rows=R):
    tall, holds = B.derive(rows, S, MEMBERS, CLAIMS, synth.AS_OF, version or rows.sets[S]["version"])
    packed = B.pack(rows, S, tall, holds)
    for e in MEMBERS:
        packed.setdefault(e, dict({p["plane"]: 0 for p in rows.planes}, v=rows.sets[S]["version"]))
    return tall, holds, packed


def all_pass(res):
    return all(ok for _, ok, _ in res)


def failed(res):
    return [c for c, ok, _ in res if not ok]


# b1 the gate passes on clean data, both mapping versions
TALL, HOLDS, PACKED = data()
check("b1 gate G1-G9 pass on 3,000 robots", all_pass(B.gate(R, S, PACKED, TALL, HOLDS)), failed(B.gate(R, S, PACKED, TALL, HOLDS)))

# b2 mapping v1 (before the B18 code split) holds MS flags that v2 answers; the bits follow the rows
t1, h1, p1 = data(version=1)
ms_v1 = sum(1 for h in h1 if h["attr"] == "chronic:MS")
ms_v2 = sum(1 for h in HOLDS if h["attr"] == "chronic:MS")
check("b2 v1 holds MS on the new G35A/G35D codes, v2 releases them", ms_v1 > 0 and ms_v2 == 0, "%d -> %d" % (ms_v1, ms_v2))

# b3 every state in states.csv shows up and round-trips
seen = {v for v in B.tall_answers(TALL, HOLDS).values()}
want = {(r["value"], r["approval"]) for r in R.states if r["value"]}
check("b3 all five recorded states occur and round-trip", want <= seen and B.unpack(R, S, PACKED) == B.tall_answers(TALL, HOLDS))

# b4 explain names the decoding row, the planes, and the evidence or the hold
held = HOLDS[0]
lines = B.explain(R, S, held["entity"], held["attr"].split(":")[1], PACKED, TALL, HOLDS)
yes = next(t for t in TALL if t["value"] == "yes")
ylines = B.explain(R, S, yes["entity"], yes["attr"].split(":")[1], PACKED, TALL, HOLDS)
check("b4 explain: meaning + source + planes + hold reason / claim ids",
      any("Meaning:" in l and "Source:" in l for l in lines) and any(l.startswith("Hold U1") for l in lines)
      and any("from C" in l for l in ylines))

# the profile set: coded fields (segment, county, sex, entitlement, dual status) + one flag
PPACKED = B.pack(R, "profile", PTALL, PHOLDS)
for e in MEMBERS:
    PPACKED.setdefault(e, dict({p["plane"]: 0 for p in R.planes}, v=R.sets["profile"]["version"]))
check("b1p gate G1-G9 pass on the profile set", all_pass(B.gate(R, "profile", PPACKED, PTALL, PHOLDS)),
      failed(B.gate(R, "profile", PPACKED, PTALL, PHOLDS)))
cl = B.explain(R, "profile", PHOLDS[0]["entity"], "COUNTY", PPACKED, PTALL, PHOLDS)
sl = B.explain(R, "profile", PTALL[0]["entity"], "SEG", PPACKED, PTALL, PHOLDS)
check("b4p explain a coded field: bits, code, value, hold", any("bits 3-6" in l for l in cl)
      and any(l.startswith("Hold Z1") for l in cl) and any("code" in l and "= " in l for l in sl))

# answers across both sets, for the reference
ANS = {}
for tl, hl in ((TALL, HOLDS), (PTALL, PHOLDS)):
    for (e, a), (v, _) in B.tall_answers(tl, hl).items():
        ANS.setdefault(e, {})[a.split(":", 1)[1]] = v


def ref_of(tree):
    out = {"yes": 0, "no": 0, "held": 0, None: 0}
    for e in MEMBERS:
        out[B.reference(tree, ANS.get(e, {}))] += 1
    return out


# b5 questions (one set and across sets): flag-major planes == row-by-row reference
import bench  # noqa: E402
PLANES = {p: {} for p in ("yes", "known", "held")}
for s_, pk in ((S, PACKED), ("profile", PPACKED)):
    for p in PLANES:
        PLANES[p].update(B.transpose(R, s_, pk, p)[0])
for q in R.questions:
    tree = B.parse(q["expr"])
    y, k, h = B.evaluate(R, None, tree, PLANES, len(MEMBERS))
    ny, nk, nh = bin(y).count("1"), bin(k).count("1"), bin(h).count("1")
    got = {"yes": ny, "no": nk - ny, "held": nh, None: len(MEMBERS) - nk - nh}
    check("b5 %s flag-major == reference" % q["id"], got == ref_of(tree), got)

# b6 compiled SQL (bi.csv + ops.csv) on SQLite and DuckDB == reference
_, _, p_rows, _, _ = bench.tables(R, MEMBERS, TALL, HOLDS, PACKED)
engines = [("sqlite", sqlite3.connect(":memory:"))]
try:
    import duckdb
    engines.append(("duckdb", duckdb.connect()))
except ImportError:
    pass
for name, con in engines:
    tgt = {"sqlite": "sql"}.get(name, name)
    con.execute("CREATE TABLE packed (entity VARCHAR, chronic_yes BIGINT, chronic_known BIGINT, chronic_held BIGINT, "
                "chronic_approved BIGINT, profile_yes BIGINT, profile_known BIGINT, profile_held BIGINT, "
                "profile_approved BIGINT)")
    con.executemany("INSERT INTO packed VALUES (?,?,?,?,?,?,?,?,?)",
                    [(e, PACKED[e]["yes"], PACKED[e]["known"], PACKED[e]["held"], PACKED[e]["approved"],
                      PPACKED[e]["yes"], PPACKED[e]["known"], PPACKED[e]["held"], PPACKED[e]["approved"])
                     for e in sorted(MEMBERS)])
    for q in R.questions:
        tree = B.parse(q["expr"])
        y, k, h = B.compile_bi(R, B.first_set(R, tree), tree, tgt)
        got = bench.norm(con.execute("SELECT %s, count(*) FROM packed GROUP BY 1" % B.show(R, tgt, y, k, h)).fetchall())
        check("b6 %s %s compiled == reference" % (name, q["id"]), got == ref_of(tree), got)
    # coded fields decode to their labels in SQL, and match the tall values
    labels = {(v["flag"], v["value"]): v["label"] for v in R.values}
    want = {}
    for t in PTALL:
        if t["attr"] == "profile:COUNTY":
            want[labels[("COUNTY", t["value"])]] = want.get(labels[("COUNTY", t["value"])], 0) + 1
    want["held"] = sum(1 for x in PHOLDS if x["attr"] == "profile:COUNTY")
    want["not recorded"] = len(MEMBERS) - sum(want.values())
    if not want["not recorded"]:
        del want["not recorded"]
    got = dict(con.execute("SELECT %s, count(*) FROM packed GROUP BY 1" % B.show_code(R, "profile", "COUNTY", tgt)).fetchall())
    check("b6 %s County field decodes to labels == tall" % name, got == want)


# b7 Power BI and Tableau text: same logic, checked by a tiny reader of just the functions the templates use
def run_text(target, text, rows):
    x = text
    if target == "powerbi":
        x = re.sub(r"'members'\[(chronic|profile)_(\w+)\]", lambda m: str(rows[m.group(1)][m.group(2)]), x)
        x = (x.replace("BITAND", "_and").replace("BITOR", "_or").replace("BITRSHIFT", "_shr").replace("INT(", "_int(")
             .replace("<>", "!=").replace("IF(", "_if(").replace(" = ", " == "))
    else:
        x = re.sub(r"DIV\(\[(chronic|profile)_(\w+)\], (\d+)\)",
                   lambda m: "(%d // %s)" % (rows[m.group(1)][m.group(2)], m.group(3)), x)
        x = x.replace("IIF(", "_if(").replace(" = ", " == ")
    env = {"__builtins__": {}, "_and": lambda a, b: a & b, "_or": lambda a, b: a | b, "_int": lambda v: int(v),
           "_shr": lambda a, b: a >> b, "_if": lambda c, a, b: a if c else b}
    return eval(x, env)


for target in ("powerbi", "tableau"):
    bad = 0
    for q in R.questions:
        tree = B.parse(q["expr"])
        y, k, h = B.compile_bi(R, B.first_set(R, tree), tree, target)
        for e in sorted(MEMBERS)[:400]:
            rows = {"chronic": PACKED[e], "profile": PPACKED[e]}
            planes = {p: {} for p in ("yes", "known", "held")}
            for s_ in rows:
                for p in planes:
                    planes[p].update({n: (rows[s_][p] >> b) & 1 for n, b in B.lanes_of(R, s_, p)})
            want = B.evaluate(R, None, tree, planes, 1)
            if (run_text(target, y, rows), run_text(target, k, rows), run_text(target, h, rows)) != want:
                bad += 1
    check("b7 %s field text gives the same yes/known/held (400 robots x %d questions)" % (target, len(R.questions)), bad == 0, bad)

# b8 the naive single int is wrong where the planes are right (the reason for the planes)
tree = B.parse("both(has(CHF), has(DM))")
naive_no = sum(1 for e in MEMBERS if not ((PACKED[e]["yes"] >> 0) & (PACKED[e]["yes"] >> 2) & 1))
ref = bench.reference_answers(R, tree, MEMBERS, TALL, HOLDS)
check("b8 naive int reads every held / not-recorded answer as no", naive_no == ref["no"] + ref["held"] + ref[None])


# ------------------------------------------------------------------ mutants: each must make the gate fail
def mutant(name, expect, fn):
    rows = copy.deepcopy(R)
    tall, holds, packed = copy.deepcopy(TALL), copy.deepcopy(HOLDS), copy.deepcopy(PACKED)
    fn(rows, tall, holds, packed)
    res = B.gate(rows, S, packed, tall, holds)
    check("m %s caught by %s" % (name, expect), expect in failed(res), failed(res))


E = sorted(MEMBERS)[5]
mutant("yes without known", "G4", lambda r, t, h, p: p[E].update(yes=p[E]["yes"] | 1 << 7, known=p[E]["known"] & ~(1 << 7)))
mutant("approved without known", "G5", lambda r, t, h, p: p[E].update(approved=p[E]["approved"] | 1 << 9, known=p[E]["known"] & ~(1 << 9)))
mutant("held and known", "G6", lambda r, t, h, p: p[E].update(held=p[E]["held"] | (p[E]["known"] & -p[E]["known"])))
mutant("held reason dropped", "G6", lambda r, t, h, p: h[0].update(reason=""))
mutant("bit past the flags", "G1", lambda r, t, h, p: p[E].update(yes=p[E]["yes"] | 1 << 31, known=p[E]["known"] | 1 << 31))
mutant("flag with no meaning", "G1", lambda r, t, h, p: r.flags[3].update(meaning=""))
mutant("bit reused", "G2", lambda r, t, h, p: r.flags[4].update(bit=r.flags[3]["bit"]))
mutant("two flags swap bits", "G3", lambda r, t, h, p: (r.flags[0].update(bit="1"), r.flags[1].update(bit="0")))
mutant("tall row lost", "G7", lambda r, t, h, p: t.pop(10))
mutant("approval flipped", "G7", lambda r, t, h, p: t[10].update(approval="proposed" if t[10]["approval"] == "approved" else "approved"))
mutant("packed with old version", "G8", lambda r, t, h, p: p[E].update(v="1"))
mutant("lane wider than Tableau", "G9", lambda r, t, h, p: r.sets[S].update(lane_bits="63"))


def pmutant(name, expect, fn):
    rows = copy.deepcopy(R)
    tall, holds, packed = copy.deepcopy(PTALL), copy.deepcopy(PHOLDS), copy.deepcopy(PPACKED)
    fn(rows, tall, holds, packed)
    res = B.gate(rows, "profile", packed, tall, holds)
    check("m profile %s caught by %s" % (name, expect), expect in failed(res), failed(res))


SEGBIT = 0
pmutant("segment code with no values row", "G1", lambda r, t, h, p: p[E].update(yes=p[E]["yes"] | 7))
pmutant("coded field without known", "G4", lambda r, t, h, p: p[E].update(yes=p[E]["yes"] | 2, known=p[E]["known"] & ~1))
pmutant("fields overlap", "G2", lambda r, t, h, p: [f.update(width="4") for f in r.flags if f["flag"] == "SEG"])
pmutant("county value relabelled", "G7", lambda r, t, h, p: [v.update(value="39999") for v in r.values if v["flag"] == "COUNTY" and v["code"] == "0"])
# from the box agents' mine round (Codex on BEAST S7/S8, Antigravity S4)
pmutant("segment codes 0 and 1 swapped", "G3", lambda r, t, h, p: [v.update(code={"0": "1", "1": "0"}[v["code"]])
                                                                  for v in r.values if v["flag"] == "SEG" and v["code"] in ("0", "1")])
pmutant("flag of width zero", "G2", lambda r, t, h, p: r.flags.append(dict(r.flags[-1], flag="EMPTY", bit="20", width="0", kind="flag")))
pmutant("negative bit", "G2", lambda r, t, h, p: r.flags.append(dict(r.flags[-1], flag="NEG", bit="-1")))
pmutant("values row for a field that isn't there", "G1", lambda r, t, h, p: r.values.append(dict(r.values[0], flag="NOPE")))
pmutant("one value under two codes", "G1", lambda r, t, h, p: r.values.append(dict(r.values[0], code="5")))
pmutant("gap in the codes", "G1", lambda r, t, h, p: r.values.append(dict(r.values[0], code="7", value="X")))
pmutant("width changed after sealing", "G3", lambda r, t, h, p: [f.update(width="1") for f in r.flags if f["flag"] == "DUAL"])

# never simplify with two-valued laws: absorption drops a hold (Codex on DERPY, mine round S10)
A_ABSENT, B_HELD = (0, 0, 0), (0, 0, 1)
pl = {p: {"A": v1, "B": v2} for p, v1, v2 in zip(("yes", "known", "held"), A_ABSENT, B_HELD)}
for expr in ("both(has(A), any of(has(A), has(B)))", "any of(has(A), both(has(A), has(B)))"):
    check("b9 '%s' keeps the hold; rewriting it to has(A) would lose it" % expr,
          B.evaluate(R, None, B.parse(expr), pl, 1) == (0, 0, 1) != B.evaluate(R, None, B.parse("has(A)"), pl, 1))

# b10 both / any of / not now take yes and known from Derpish's lowering.csv: every pair of the four answers
# (yes, no, held, not recorded) gives the same answer as the row-by-row reference, so one rule serves both
STATE = {"yes": (1, 1, 0), "no": (0, 1, 0), "held": (0, 0, 1), None: (0, 0, 0)}
bad = []
for expr in ("both(has(A), has(B))", "any of(has(A), has(B))", "not(has(A))"):
    for a in STATE:
        for b in STATE:
            pl = {p: {"A": STATE[a][i], "B": STATE[b][i]} for i, p in enumerate(("yes", "known", "held"))}
            y, k, h = B.evaluate(R, None, B.parse(expr), pl, 1)
            got = "yes" if y else "no" if k else "held" if h else None
            if got != B.reference(B.parse(expr), {"A": a, "B": b}):
                bad.append((expr, a, b, got))
check("b10 lowering.csv rules match the reference on all 16 answer pairs",
      all(R.ops[o]["lowering"] for o in ("both", "any of", "not")) and not bad, bad)

# b11 the same questions lowered to C and WebAssembly (machine.py) give the reference counts, and a broken
# lowering row (both read as any of) makes them differ: the kernels follow the rows, not code of their own
import shutil
import tempfile
if shutil.which("clang"):
    try:
        import machine
    except ImportError:
        machine = None
    if machine is not None:
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--n", "3000", "--reps", "1", "--cache", tmp, "--out", os.path.join(tmp, "m.csv")]
            check("b11 C, WebAssembly and DuckDB kernels match the reference on 3000 robots", machine.main(args) == 0)
            broken = copy.deepcopy(R)
            broken.ops["both"].update(yes=broken.ops["any of"]["yes"], known=broken.ops["any of"]["known"])
            check("b11 a broken lowering row shows up as wrong counts", machine.main(args + ["--rungs", "c"], broken) == 1)
    else:
        print("skip b11: no numpy")
else:
    print("skip b11: no clang")


# ------------------------------------------------------------------ C68: exact beyond 62 bits (multi-word striping)
def eval_bi_expr(target, text, col_rows):
    """Evaluates generated Power BI DAX or Tableau formula against multi-word column dicts,
    enforcing that every numeric literal and every column value stays strictly within the 62-bit exactness ceiling."""
    lim = 1 << 62
    for cname, v in col_rows.items():
        if cname.endswith("_v"):
            assert isinstance(v, str) and v.strip(), "provenance column %s=%r must be non-empty str" % (cname, v)
            continue
        assert isinstance(v, int) and not isinstance(v, bool) and 0 <= v < lim, (
            "column %s=%r exceeds 62-bit ceiling" % (cname, v))
    for num in re.findall(r"\b\d+\b", text):
        assert int(num) < lim, "literal %s in %s formula exceeds 62-bit ceiling" % (num, target)
    x = text
    if target == "powerbi":
        x = re.sub(r"'members'\[([A-Za-z0-9_]+)\]", lambda m: str(col_rows[m.group(1)]), x)
        x = (x.replace("BITAND", "_and").replace("BITOR", "_or").replace("BITRSHIFT", "_shr").replace("INT(", "_int(")
             .replace("<>", "!=").replace("IF(", "_if(").replace(" = ", " == "))
    else:
        x = re.sub(r"DIV\(\[([A-Za-z0-9_]+)\], (\d+)\)",
                   lambda m: "(%d // %s)" % (col_rows[m.group(1)], m.group(2)), x)
        x = x.replace("IIF(", "_if(").replace(" = ", " == ")
    env = {"__builtins__": {}, "_and": lambda a, b: a & b, "_or": lambda a, b: a | b, "_int": lambda v: int(v),
           "_shr": lambda a, b: a >> b, "_if": lambda c, a, b: a if c else b}
    return eval(x, env)


def eval_show_code_bi(target, text, col_rows):
    """Evaluates generated Power BI or Tableau show_code expression (including boundary-spanning combine_code)."""
    lim = 1 << 62
    for cname, v in col_rows.items():
        if cname.endswith("_v"):
            assert isinstance(v, str) and v.strip()
            continue
        assert isinstance(v, int) and not isinstance(v, bool) and 0 <= v < lim
    if target == "powerbi":
        m = re.match(r'^SWITCH\(TRUE\(\), (.+) = 1, SWITCH\((.+)\), (.+) = 1, "held", "not recorded"\)$', text)
        assert m, text
        k_expr, sw_body, h_expr = m.groups()
        if eval_bi_expr("powerbi", k_expr, col_rows) == 1:
            idx = sw_body.find(", 0, ")
            assert idx > 0, sw_body
            code_val = eval_bi_expr("powerbi", sw_body[:idx], col_rows)
            pairs = re.findall(r'(\d+), "([^"]*)"', sw_body[idx + 2:])
            return dict((int(c), lab) for c, lab in pairs)[code_val]
        return "held" if eval_bi_expr("powerbi", h_expr, col_rows) == 1 else "not recorded"
    m = re.match(r"^IF (.+) = 1 THEN CASE (.+) END ELSEIF (.+) = 1 THEN 'held' ELSE 'not recorded' END$", text)
    assert m, text
    k_expr, case_body, h_expr = m.groups()
    if eval_bi_expr("tableau", k_expr, col_rows) == 1:
        idx = case_body.find(" WHEN ")
        assert idx > 0, case_body
        code_val = eval_bi_expr("tableau", case_body[:idx], col_rows)
        pairs = re.findall(r"WHEN (\d+) THEN '((?:''|[^'])*)'", case_body[idx:])
        return dict((int(c), lab.replace("''", "'")) for c, lab in pairs)[code_val]
    return "held" if eval_bi_expr("tableau", h_expr, col_rows) == 1 else "not recorded"


def make_wide_rows(lane_bits=130, word_bits=62, set_name="entitle"):
    """P62 cross-field transfer: a non-healthcare 130-bit entitlement & compliance matrix spanning 3 x 62-bit words,
    with two boundary-spanning coded fields (REGION across w0/w1 at bits 60-63, TIER across w1/w2 at bits 122-125)."""
    WR = copy.deepcopy(R)
    WR.sets[set_name] = dict(
        set=set_name, entity="account", attr_prefix=set_name + ":",
        about="Cross-field entitlement & regional compliance flags (>62 bits striped across 62-bit words).",
        lane_bits=str(lane_bits), word_bits=str(word_bits),
        targets="sql|duckdb|powerbi|tableau", version="1", source="test:c68-wide",
    )
    # Boundary-spanning coded fields and flags at every critical boundary (0, 53, 54, 61, 62, 63, 64, 123, 124, 129)
    specs = [
        (0, 1, "flag", "W_F0", "Flag 0"),
        (10, 3, "code", "W_ENV", "Environment"),
        (53, 1, "flag", "W_F53", "Bit 53 (float boundary)"),
        (54, 1, "flag", "W_F54", "Bit 54 (past float53)"),
        (60, 4, "code", "W_REGION", "Region (crosses 62-bit word 0->1)"),
        (64, 1, "flag", "W_F64", "Bit 64 (past uint64)"),
        (95, 1, "flag", "W_F95", "Bit 95 (mid word 1)"),
        (122, 4, "code", "W_TIER", "Tier (crosses 124-bit word 1->2)"),
        (126, 1, "flag", "W_F126", "Bit 126 (word 2)"),
        (129, 1, "flag", "W_F129", "Bit 129 (top bit)"),
    ]
    if lane_bits > 130:
        specs.append((lane_bits - 1, 1, "flag", "W_TOP", "Top bit %d" % (lane_bits - 1)))
    for b, w, kind, fname, label in specs:
        WR.flags.append(dict(set=set_name, bit=str(b), width=str(w), kind=kind, flag=fname,
                             label=label, meaning="Synthetic %s." % label, source="test:c68", since="1", retired=""))
    for i, val in enumerate(("dev", "stage", "prod", "sandbox", "gov")):
        WR.values.append(dict(set=set_name, flag="W_ENV", code=str(i), value=val, label=val.upper(), source="test:c68"))
    for i in range(12):
        WR.values.append(dict(set=set_name, flag="W_REGION", code=str(i), value="R%02d" % i,
                              label="Region %02d" % i, source="test:c68"))
    for i in range(10):
        WR.values.append(dict(set=set_name, flag="W_TIER", code=str(i), value="T%d" % i,
                              label="Tier %d" % i, source="test:c68"))
    return WR


WR = make_wide_rows(130, 62, "entitle")
W_ENTS = ["ACCT%03d" % i for i in range(60)]
W_TALL, W_HOLDS = [], []
for i, e in enumerate(W_ENTS):
    # Mix all 5 recorded states + not recorded across all 3 words and both boundary-spanning coded fields
    for idx, fname in enumerate(("W_F0", "W_F53", "W_F54", "W_F64", "W_F95", "W_F126", "W_F129")):
        st_code = (i + idx * 3) % 6
        if st_code == 0:
            W_TALL.append(dict(entity=e, attr="entitle:" + fname, value="yes", approval="approved", came_from="C1"))
        elif st_code == 1:
            W_TALL.append(dict(entity=e, attr="entitle:" + fname, value="yes", approval="proposed", came_from="C2"))
        elif st_code == 2:
            W_TALL.append(dict(entity=e, attr="entitle:" + fname, value="no", approval="approved", came_from="C3"))
        elif st_code == 3:
            W_TALL.append(dict(entity=e, attr="entitle:" + fname, value="no", approval="proposed", came_from="C4"))
        elif st_code == 4:
            W_HOLDS.append(dict(entity=e, attr="entitle:" + fname, code="P1", reason="pending compliance review"))
    # Coded fields: in-word W_ENV, boundary-spanning W_REGION (bits 60..63), boundary-spanning W_TIER (bits 122..125)
    env_vals = ("dev", "stage", "prod", "sandbox", "gov")
    if i % 7 != 6:
        W_TALL.append(dict(entity=e, attr="entitle:W_ENV", value=env_vals[i % 5],
                           approval="approved" if i % 2 == 0 else "proposed", came_from="E1"))
    elif i % 14 == 6:
        W_HOLDS.append(dict(entity=e, attr="entitle:W_ENV", code="P2", reason="unmapped env"))
    if i % 15 == 13:
        W_HOLDS.append(dict(entity=e, attr="entitle:W_REGION", code="P3", reason="region under audit"))
    elif i % 15 != 14:
        W_TALL.append(dict(entity=e, attr="entitle:W_REGION", value="R%02d" % (i % 12),
                           approval="approved" if i % 3 else "proposed", came_from="E2"))
    if i % 13 == 11:
        W_HOLDS.append(dict(entity=e, attr="entitle:W_TIER", code="P4", reason="tier awaiting sign-off"))
    elif i % 13 != 12:
        W_TALL.append(dict(entity=e, attr="entitle:W_TIER", value="T%d" % (i % 10),
                           approval="approved" if i % 2 else "proposed", came_from="E3"))

W_PACKED = B.pack(WR, "entitle", W_TALL, W_HOLDS)
for e in W_ENTS:
    W_PACKED.setdefault(e, dict(yes=0, known=0, held=0, approved=0, v="1"))

# b12: 130-bit multi-word gate, split/join, transpose/evaluate, SQLite, Power BI, Tableau, explain
check("b12 wide 130-bit (3x62w) gate G1-G9 passes", all_pass(B.gate(WR, "entitle", W_PACKED, W_TALL, W_HOLDS)),
      failed(B.gate(WR, "entitle", W_PACKED, W_TALL, W_HOLDS)))
check("b12 word_count=3 and every split word < 2^62 with exact join_packed round-trip",
      B.word_count(WR, "entitle") == 3
      and all(B.split_packed(WR, "entitle", W_PACKED[e])["entitle_v"] == W_PACKED[e]["v"]
              and all(0 <= B.split_packed(WR, "entitle", W_PACKED[e])[c] < (1 << 62)
                      for _, _, c in B.plane_columns(WR, "entitle"))
              for e in W_ENTS)
      and all(B.join_packed(WR, "entitle", B.split_packed(WR, "entitle", W_PACKED[e])) == W_PACKED[e] for e in W_ENTS))

W_ANS = {}
for (e, a), (v, _) in B.tall_answers(W_TALL, W_HOLDS).items():
    W_ANS.setdefault(e, {})[a.split(":", 1)[1]] = v

W_QUESTIONS = [
    "has(W_F129)",
    "both(has(W_F54), has(W_F64))",
    "any of(has(W_F95), has(W_F129))",
    "both(is(W_REGION, R11), has(W_F64))",
    "both(is(W_REGION, R07), is(W_TIER, T9))",
    "not(is(W_TIER, T0))",
]
W_PLANES = {p: B.transpose(WR, "entitle", W_PACKED, p)[0] for p in ("yes", "known", "held")}
w_eval_bad = 0
for expr in W_QUESTIONS:
    tr = B.parse(expr)
    y, k, h = B.evaluate(WR, "entitle", tr, W_PLANES, len(W_ENTS))
    got = {"yes": bin(y).count("1"), "no": bin(k).count("1") - bin(y).count("1"),
           "held": bin(h).count("1"), None: len(W_ENTS) - bin(k).count("1") - bin(h).count("1")}
    want = {"yes": 0, "no": 0, "held": 0, None: 0}
    for e in W_ENTS:
        want[B.reference(tr, W_ANS.get(e, {}))] += 1
    if got != want:
        w_eval_bad += 1
check("b12 wide 130-bit transpose + evaluate == reference across 6 boundary questions", w_eval_bad == 0, w_eval_bad)

# SQLite real execution on 3-word BIGINT columns (every column strictly < 2^62)
wcon = sqlite3.connect(":memory:")
wcols = [cname for _, _, cname in B.plane_columns(WR, "entitle")]
wcon.execute("CREATE TABLE wide_packed (entity VARCHAR, %s)" % ", ".join("%s BIGINT" % c for c in wcols))
wsplit = {e: B.split_packed(WR, "entitle", W_PACKED[e]) for e in W_ENTS}
wcon.executemany("INSERT INTO wide_packed VALUES (%s)" % ",".join("?" * (1 + len(wcols))),
                 [(e,) + tuple(wsplit[e][c] for c in wcols) for e in W_ENTS])
w_sql_bad = 0
for expr in W_QUESTIONS:
    tr = B.parse(expr)
    y, k, h = B.compile_bi(WR, "entitle", tr, "sql")
    got = bench.norm(wcon.execute("SELECT %s, count(*) FROM wide_packed GROUP BY 1" % B.show(WR, "sql", y, k, h)).fetchall())
    want = {"yes": 0, "no": 0, "held": 0, None: 0}
    for e in W_ENTS:
        want[B.reference(tr, W_ANS.get(e, {}))] += 1
    if got != want:
        w_sql_bad += 1
check("b12 wide 130-bit SQLite compiled queries == reference (all 6 boundary questions)", w_sql_bad == 0, w_sql_bad)

# Boundary-spanning coded fields decode to exact labels in SQLite, Power BI DAX, and Tableau DIV/%
w_code_bad = 0
for cflag in ("W_ENV", "W_REGION", "W_TIER"):
    lab_map = {v["value"]: v["label"] for v in WR.values if v["set"] == "entitle" and v["flag"] == cflag}
    want_per_ent = {}
    for e in W_ENTS:
        raw = W_ANS.get(e, {}).get(cflag)
        want_per_ent[e] = "not recorded" if raw is None else ("held" if raw == "held" else lab_map[raw])
    want_counts = {}
    for lab in want_per_ent.values():
        want_counts[lab] = want_counts.get(lab, 0) + 1
    got_sql = dict(wcon.execute("SELECT %s, count(*) FROM wide_packed GROUP BY 1"
                                % B.show_code(WR, "entitle", cflag, "sql")).fetchall())
    if got_sql != want_counts:
        w_code_bad += 1
    for tgt in ("powerbi", "tableau"):
        sc_expr = B.show_code(WR, "entitle", cflag, tgt)
        for e in W_ENTS:
            if eval_show_code_bi(tgt, sc_expr, wsplit[e]) != want_per_ent[e]:
                w_code_bad += 1
check("b12 boundary-spanning coded fields (W_REGION w0->w1, W_TIER w1->w2) decode exact in SQLite, Power BI, Tableau",
      w_code_bad == 0, w_code_bad)

# Power BI and Tableau expression parity across all 6 multi-word questions (all literals & columns < 2^62)
w_bi_bad = 0
for tgt in ("powerbi", "tableau"):
    for expr in W_QUESTIONS:
        tr = B.parse(expr)
        y_e, k_e, h_e = B.compile_bi(WR, "entitle", tr, tgt)
        for e in W_ENTS:
            got_y = eval_bi_expr(tgt, y_e, wsplit[e])
            got_k = eval_bi_expr(tgt, k_e, wsplit[e])
            got_h = eval_bi_expr(tgt, h_e, wsplit[e])
            want_v = B.reference(tr, W_ANS.get(e, {}))
            want_t = {"yes": (1, 1, 0), "no": (0, 1, 0), "held": (0, 0, 1), None: (0, 0, 0)}[want_v]
            if (got_y, got_k, got_h) != want_t:
                w_bi_bad += 1
check("b12 wide 130-bit Power BI & Tableau expressions == reference (every literal & column < 2^62)",
      w_bi_bad == 0, w_bi_bad)

# Cross-set query combining 3-word wide set (entitle) + 1-word set (profile)
xtree = B.parse("both(has(W_F129), is(SEG, AGED_COMM))")
x_ok = True
for tgt in ("sql", "powerbi", "tableau"):
    y_e, k_e, h_e = B.compile_bi(WR, "entitle", xtree, tgt)
    if "entitle_yes_w2" not in y_e or "profile_yes" not in y_e or "profile_yes_w" in y_e:
        x_ok = False
check("b12 cross-set compile_bi mixes multi-word (_w2) and single-word (profile_yes) cleanly", x_ok)

# explain() annotates word & local bit on multi-word sets
exp_reg = B.explain(WR, "entitle", W_ENTS[7], "W_REGION", W_PACKED, W_TALL, W_HOLDS)
exp_top = B.explain(WR, "entitle", W_ENTS[0], "W_F129", W_PACKED, W_TALL, W_HOLDS)
check("b12 explain() shows [words 0-1] for boundary-spanning code and [word 2, bit 5] for bit 129",
      any("[words 0-1]" in l for l in exp_reg) and any("[word 2, bit 5]" in l for l in exp_top))

# b13: 256-bit set (5 words at word_bits=62) + 3-word-spanning 10-bit coded field under word_bits=4
WR256 = make_wide_rows(256, 62, "wide256")
t256 = [dict(entity="E1", attr="wide256:W_TOP", value="yes", approval="approved", came_from="X"),
        dict(entity="E1", attr="wide256:W_REGION", value="R11", approval="approved", came_from="X")]
p256 = B.pack(WR256, "wide256", t256, [])
s256 = B.split_packed(WR256, "wide256", p256["E1"])
y256, k256, h256 = B.compile_bi(WR256, "wide256", B.parse("both(has(W_TOP), is(W_REGION, R11))"), "tableau")
check("b13 256-bit set (5 words, bit 255) passes gate G1-G9, split/join, and Tableau DIV/% exactness",
      all_pass(B.gate(WR256, "wide256", p256, t256, []))
      and B.word_count(WR256, "wide256") == 5
      and B.join_packed(WR256, "wide256", s256) == p256["E1"]
      and (eval_bi_expr("tableau", y256, s256), eval_bi_expr("tableau", k256, s256), eval_bi_expr("tableau", h256, s256)) == (1, 1, 0))

# 3-word-spanning coded field: bit 3, width 10, word_bits=4 -> spans w0 (bit 3, 1b), w1 (bits 0-3, 4b), w2 (bits 0-3, 4b), w3 (bit 0, 1b) = 4 words!
WR4 = copy.deepcopy(R)
WR4.sets["narrow4"] = dict(set="narrow4", entity="e", attr_prefix="n4:", about="4-word coded span test",
                           lane_bits="16", word_bits="4", targets="sql|powerbi|tableau", version="1", source="test")
WR4.flags.append(dict(set="narrow4", bit="3", width="10", kind="code", flag="BIGCODE", label="Big code",
                      meaning="10-bit code across 4 x 4-bit words", source="test", since="1", retired=""))
for c in range(1024):
    WR4.values.append(dict(set="narrow4", flag="BIGCODE", code=str(c), value="V%d" % c, label="L%d" % c, source="test"))
t4 = [dict(entity="A", attr="n4:BIGCODE", value="V683", approval="approved", came_from="T")]
p4 = B.pack(WR4, "narrow4", t4, [])
s4 = B.split_packed(WR4, "narrow4", p4["A"])
c4_ok = (all_pass(B.gate(WR4, "narrow4", p4, t4, []))
         and s4["narrow4_v"] == "1"
         and all(0 <= s4[c] < 16 for _, _, c in B.plane_columns(WR4, "narrow4")))
for tgt in ("powerbi", "tableau"):
    y4, k4, h4 = B.compile_bi(WR4, "narrow4", B.parse("is(BIGCODE, V683)"), tgt)
    c4_ok = c4_ok and (eval_bi_expr(tgt, y4, s4), eval_bi_expr(tgt, k4, s4), eval_bi_expr(tgt, h4, s4)) == (1, 1, 0)
    c4_ok = c4_ok and eval_show_code_bi(tgt, B.show_code(WR4, "narrow4", "BIGCODE", tgt), s4) == "L683"
check("b13 10-bit coded field spanning 4 words (word_bits=4) decodes exact across Power BI & Tableau", c4_ok)

# b14: exhaustive illegal 4-bit states + custom states.csv + split/join range guards
bad_states_caught = 0
valid_4 = {(int(r["yes"]), int(r["known"]), int(r["held"]), int(r["approved"])) for r in R.states}
for bit_pos in (0, 54, 64, 129):
    for bits4 in range(16):
        tup = ((bits4 >> 3) & 1, (bits4 >> 2) & 1, (bits4 >> 1) & 1, bits4 & 1)
        if tup in valid_4:
            continue
        row = dict(yes=tup[0] << bit_pos, known=tup[1] << bit_pos, held=tup[2] << bit_pos, approved=tup[3] << bit_pos, v="1")
        try:
            B.unpack(WR, "entitle", {"X": row})
        except ValueError:
            bad_states_caught += 1
check("b14 unpack catches all 10 illegal plane states across bits 0, 54, 64, 129 (40/40)", bad_states_caught == 40, bad_states_caught)

# Custom states.csv fallback (removing held row makes held illegal; adding custom non-empty zero state emits it)
R_cust = copy.deepcopy(R)
R_cust.states = [r for r in R_cust.states if r["value"] != "held"]
cust_caught = False
try:
    B.unpack(R_cust, S, PACKED)
except ValueError:
    cust_caught = True
check("b14 unpack follows edited states.csv dynamically (general fallback catches removed state)", cust_caught)

# split_packed / join_packed refuse negative, bool, and out-of-range words
guard_hits = 0
for bad_row in (dict(yes=-1, known=0, held=0, approved=0, v="1"),
                dict(yes=1 << 186, known=0, held=0, approved=0, v="1"),
                dict(yes=True, known=0, held=0, approved=0, v="1")):
    try:
        B.split_packed(WR, "entitle", bad_row)
    except ValueError:
        guard_hits += 1
good_split = B.split_packed(WR, "entitle", W_PACKED[W_ENTS[0]])
for bad_word in (-1, 1 << 62, True):
    corrupt = dict(good_split, entitle_yes_w1=bad_word)
    try:
        B.join_packed(WR, "entitle", corrupt)
    except ValueError:
        guard_hits += 1
check("b14 split_packed and join_packed refuse negative, bool, and out-of-range words (6/6)", guard_hits == 6, guard_hits)

# b15: split_packed / join_packed version provenance (G8 survives split/join and later reader upgrades)
R_prov = copy.deepcopy(R)
R_prov.sets["chronic"].update(lane_bits="130", word_bits="62")
v1_row = dict(v="1", yes=1, known=1, held=0, approved=1)
v1_split = B.split_packed(R_prov, "chronic", v1_row)
v1_rejoined = B.join_packed(R_prov, "chronic", v1_split)
v1_rejected = False
try:
    B.unpack(R_prov, "chronic", {"demo": v1_rejoined})
except ValueError:
    v1_rejected = True
check("b15 old-version row keeps v=1 across split_packed/join_packed and fails G8 against reader v2",
      v1_split["chronic_v"] == "1" and v1_rejoined == v1_row and v1_rejected
      and "G8" in failed(B.gate(R_prov, "chronic", {"demo": v1_rejoined}, [], [])))

# Current v2 export remains v2 after a later reader upgrade to v3
v2_row = dict(v="2", yes=1, known=1, held=0, approved=1)
v2_exported = B.split_packed(R_prov, "chronic", v2_row)
v2_ok_now = (B.join_packed(R_prov, "chronic", v2_exported) == v2_row
             and B.unpack(R_prov, "chronic", {"demo": B.join_packed(R_prov, "chronic", v2_exported)}) == {("demo", "chronic:CHF"): ("yes", "approved")})
R_upgraded = copy.deepcopy(R_prov)
R_upgraded.sets["chronic"]["version"] = "3"
v2_after_bump = B.join_packed(R_upgraded, "chronic", v2_exported)
v2_bump_rejected = False
try:
    B.unpack(R_upgraded, "chronic", {"demo": v2_after_bump})
except ValueError:
    v2_bump_rejected = True
check("b15 current-version export passes before upgrade and fails G8 after reader bumps v2 -> v3",
      v2_ok_now and v2_after_bump["v"] == "2" and v2_bump_rejected
      and "G8" in failed(B.gate(R_upgraded, "chronic", {"demo": v2_after_bump}, [], [])))

# Verified export manifest (word-only row + explicit version) and custom col prefix
word_only = {k: v for k, v in v2_exported.items() if k != "chronic_v"}
alt_split = B.split_packed(R_prov, "chronic", v2_row, col="alt")
check("b15 join_packed accepts explicit manifest version on word-only rows and preserves custom col_v",
      B.join_packed(R_prov, "chronic", word_only, version="2") == v2_row
      and alt_split["alt_v"] == "2"
      and B.join_packed(R_prov, "chronic", alt_split, col="alt") == v2_row)

# Missing, blank, bool, or conflicting versions are rejected
prov_hits = 0
for bad_v_row in (dict(yes=1, known=1, held=0, approved=1),
                  dict(v="", yes=1, known=1, held=0, approved=1),
                  dict(v="   ", yes=1, known=1, held=0, approved=1),
                  dict(v=None, yes=1, known=1, held=0, approved=1),
                  dict(v=True, yes=1, known=1, held=0, approved=1)):
    try:
        B.split_packed(R_prov, "chronic", bad_v_row)
    except ValueError:
        prov_hits += 1
for bad_join in (
    lambda: B.join_packed(R_prov, "chronic", word_only),
    lambda: B.join_packed(R_prov, "chronic", word_only, version=""),
    lambda: B.join_packed(R_prov, "chronic", word_only, version=True),
    lambda: B.join_packed(R_prov, "chronic", dict(word_only, chronic_v=""), version="2"),
    lambda: B.join_packed(R_prov, "chronic", dict(word_only, chronic_v=None), version="2"),
    lambda: B.join_packed(R_prov, "chronic", v1_split, version="2"),
):
    try:
        bad_join()
    except ValueError:
        prov_hits += 1
check("b15 split_packed/join_packed reject missing, blank, bool, and conflicting versions (11/11)",
      prov_hits == 11, prov_hits)


# Multi-word & G9 mutants
def wmutant(name, expect, fn):
    rows = copy.deepcopy(WR)
    tall, holds, packed = copy.deepcopy(W_TALL), copy.deepcopy(W_HOLDS), copy.deepcopy(W_PACKED)
    fn(rows, tall, holds, packed)
    res = B.gate(rows, "entitle", packed, tall, holds)
    check("m wide %s caught by %s" % (name, expect), expect in failed(res), failed(res))


WE = W_ENTS[0]
wmutant("word_bits wider than 62", "G9", lambda r, t, h, p: r.sets["entitle"].update(word_bits="63"))
wmutant("word_bits zero", "G9", lambda r, t, h, p: r.sets["entitle"].update(word_bits="0"))
wmutant("coded field wider than 62", "G9", lambda r, t, h, p: r.flags.append(
    dict(set="entitle", bit="130", width="63", kind="code", flag="TOO_WIDE", label="Too wide",
         meaning="Too wide", source="test", since="1", retired="")))
wmutant("word 2 bit 129 yes without known", "G4", lambda r, t, h, p: p[WE].update(
    yes=p[WE]["yes"] | (1 << 129), known=p[WE]["known"] & ~(1 << 129)))
wmutant("word 2 bit 126 approved without known", "G5", lambda r, t, h, p: p[WE].update(
    approved=p[WE]["approved"] | (1 << 126), known=p[WE]["known"] & ~(1 << 126)))
wmutant("word 1 bit 64 held and known", "G6", lambda r, t, h, p: p[WE].update(
    held=p[WE]["held"] | (1 << 64), known=p[WE]["known"] | (1 << 64)))
wmutant("boundary-spanning W_REGION unmapped code (15) across w0/w1", "G1", lambda r, t, h, p: p[WE].update(
    yes=p[WE]["yes"] | (15 << 60), known=p[WE]["known"] | (1 << 60)))
wmutant("bit past lane_bits 130 (bit 130 set)", "G1", lambda r, t, h, p: p[WE].update(
    yes=p[WE]["yes"] | (1 << 130), known=p[WE]["known"] | (1 << 130)))

n_ok = sum(ok for _, ok in RESULTS)
print("%d/%d checks pass" % (n_ok, len(RESULTS)))
sys.exit(0 if n_ok == len(RESULTS) else 1)
