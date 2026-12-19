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
import machine
if shutil.which("clang"):
    with tempfile.TemporaryDirectory() as tmp:
        args = ["--n", "3000", "--reps", "1", "--cache", tmp, "--out", os.path.join(tmp, "m.csv")]
        check("b11 C, WebAssembly and DuckDB kernels match the reference on 3000 robots", machine.main(args) == 0)
        broken = copy.deepcopy(R)
        broken.ops["both"].update(yes=broken.ops["any of"]["yes"], known=broken.ops["any of"]["known"])
        check("b11 a broken lowering row shows up as wrong counts", machine.main(args + ["--rungs", "c"], broken) == 1)
else:
    print("skip b11: no clang")

n_ok = sum(ok for _, ok in RESULTS)
print("%d/%d checks pass" % (n_ok, len(RESULTS)))
sys.exit(0 if n_ok == len(RESULTS) else 1)
