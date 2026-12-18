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
MEMBERS, CLAIMS = synth.build(3000)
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

# b5 questions: flag-major planes == row-by-row reference
import bench  # noqa: E402
for q in R.questions:
    tree = B.parse(q["expr"])
    ref = bench.reference_answers(R, tree, MEMBERS, TALL, HOLDS)
    check("b5 %s flag-major == reference" % q["id"], bench.flag_major(R, tree, PACKED) == ref)

# b6 compiled SQL (bi.csv + ops.csv) on SQLite and DuckDB == reference
_, _, p_rows, _, _ = bench.tables(R, MEMBERS, TALL, HOLDS, PACKED)
engines = [("sqlite", sqlite3.connect(":memory:"))]
try:
    import duckdb
    engines.append(("duckdb", duckdb.connect()))
except ImportError:
    pass
for name, con in engines:
    con.execute(bench.ddl([])["packed"][0])
    con.executemany("INSERT INTO packed VALUES (?,?,?,?,?,?)", p_rows)
    for q in R.questions:
        tree = B.parse(q["expr"])
        y, k, h = B.compile_bi(R, S, tree, {"sqlite": "sql"}.get(name, name))
        got = bench.norm(con.execute("SELECT %s, count(*) FROM packed GROUP BY 1" % B.show(R, {"sqlite": "sql"}.get(name, name), y, k, h)).fetchall())
        check("b6 %s %s compiled == reference" % (name, q["id"]), got == bench.reference_answers(R, tree, MEMBERS, TALL, HOLDS))


# b7 Power BI and Tableau text: same logic, checked by a tiny reader of just the functions the templates use
def run_text(target, text, row):
    x = text
    if target == "powerbi":
        x = re.sub(r"'members'\[chronic_(\w+)\]", lambda m: str(row[m.group(1)]), x)
        x = x.replace("BITAND", "_and").replace("BITOR", "_or").replace("INT(", "_int(").replace("<>", "!=")
    else:
        x = re.sub(r"DIV\(\[chronic_(\w+)\], (\d+)\)", lambda m: "(%d // %s)" % (row[m.group(1)], m.group(2)), x)
    env = {"__builtins__": {}, "_and": lambda a, b: a & b, "_or": lambda a, b: a | b, "_int": lambda v: int(v)}
    return eval(x, env)


for target in ("powerbi", "tableau"):
    bad = 0
    for q in R.questions:
        tree = B.parse(q["expr"])
        y, k, h = B.compile_bi(R, S, tree, target)
        for e in sorted(MEMBERS)[:400]:
            row = PACKED[e]
            planes = {p: {f["flag"]: (row[p] >> int(f["bit"])) & 1 for f in R.flags_of(S)} for p in ("yes", "known", "held")}
            want = B.evaluate(R, S, tree, planes, 1)
            if (run_text(target, y, row), run_text(target, k, row), run_text(target, h, row)) != want:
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
mutant("lane wider than Tableau", "G9", lambda r, t, h, p: r.sets[S].update(lane_bits="40"))

n_ok = sum(ok for _, ok in RESULTS)
print("%d/%d checks pass" % (n_ok, len(RESULTS)))
sys.exit(0 if n_ok == len(RESULTS) else 1)
