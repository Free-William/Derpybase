"""Packed sets in the hybrid tall + star semantic layer (Will, 2026-12-18: "I bet this REALLY helps our hybrid
DERPYBase + star approach"). The tall rows stay the truth; the star side gets the member's facts four ways:

  bridge   classic star: dim_member (profile columns) + bridge_condition (member, cond, value) + dim_condition
  wide     one dim_member with a column per condition and per profile field
  packed   dim_member with the eight packed plane columns (chronic_* + profile_*)
  junk     a junk dimension of the distinct packed combinations; the fact carries one small junk key, no member join

The fact is one row per synthetic claim (paid amount from a fixed hash). The question: paid and claims by segment
for members where both(CHF, DM) is yes, plus how many claims belong to members where that answer is held.
Each form is checked against the tall reference and timed; star.csv gets joins, tables, BI fields, bytes, ms.

  python star.py --n 200000
"""
import argparse
import csv
import hashlib
import os
import sqlite3
import tempfile
import time

import bitflags as B
import synth

try:
    import duckdb
except ImportError:
    duckdb = None

def duck_bytes(con):
    """Used blocks x block size: the file size also counts free blocks left by loads (Antigravity, mine round S5/G14)."""
    used, size = con.execute("SELECT used_blocks, block_size FROM pragma_database_size()").fetchone()
    return int(used) * int(size)


HERE = os.path.dirname(os.path.abspath(__file__))
TREE = B.parse("both(has(CHF), has(DM))")


def paid(cid):
    return int(hashlib.blake2b(cid.encode(), digest_size=4).hexdigest(), 16) % 90000 / 100 + 25


def build(n):
    R, robots = B.Rows(), []
    members, claims = synth.build(n, robots=robots)
    ct, ch = B.derive(R, "chronic", members, claims, synth.AS_OF, R.sets["chronic"]["version"])
    pt, ph = synth.profile(robots)
    zero = lambda v: dict(yes=0, known=0, held=0, approved=0, v=v)
    cp, pp = B.pack(R, "chronic", ct, ch), B.pack(R, "profile", pt, ph)
    for e in members:
        cp.setdefault(e, zero(R.sets["chronic"]["version"]))
        pp.setdefault(e, zero(R.sets["profile"]["version"]))
    fact = [(e, cid, paid(cid)) for e, day, code, cid in claims]
    return R, members, fact, (ct, ch, cp), (pt, ph, pp)


def reference(R, members, fact, chronic, profile):
    ct, ch, _ = chronic
    pt, ph, _ = profile
    ans, seg = {}, {}
    for (e, a), (v, _) in B.tall_answers(ct, ch).items():
        ans.setdefault(e, {})[a.split(":")[1]] = v
    for t in pt:
        if t["attr"] == "profile:SEG":
            seg[t["entity"]] = t["value"]
    res = {}
    for e, cid, amt in fact:
        r = B.reference(TREE, ans.get(e, {}))
        key = (seg[e], r if r in ("yes", "held") else None)
        if key[1]:
            c, p = res.get(key, (0, 0.0))
            res[key] = (c + 1, p + amt)
    return {k: (c, round(p, 2)) for k, (c, p) in res.items()}


def tables(R, members, fact, chronic, profile):
    ct, ch, cp = chronic
    pt, ph, pp = profile
    flags = [f["flag"] for f in R.flags_of("chronic")]
    pflags = [f["flag"] for f in R.flags_of("profile")]
    cans, pans = B.tall_answers(ct, ch), B.tall_answers(pt, ph)
    ents = sorted(members)
    seglab = {v["value"]: v["value"] for v in R.values if v["flag"] == "SEG"}
    out = {}
    prof_cols = [(f, "VARCHAR") for f in pflags]
    prof_rows = {e: [pans.get((e, "profile:" + f), (None,))[0] for f in pflags] for e in ents}
    out["bridge"] = {
        "fact": (["member VARCHAR", "claim VARCHAR", "paid DOUBLE"], fact),
        "dim_member": (["member VARCHAR"] + ["%s %s" % c for c in prof_cols], [tuple([e] + prof_rows[e]) for e in ents]),
        "bridge_condition": (["member VARCHAR", "cond VARCHAR", "value VARCHAR"],
                             [(e, a.split(":")[1], v) for (e, a), (v, _) in sorted(cans.items())]),
        "dim_condition": (["cond VARCHAR", "label VARCHAR"], [(f["flag"], f["label"]) for f in R.flags_of("chronic")]),
    }
    out["wide"] = {
        "fact": (["member VARCHAR", "claim VARCHAR", "paid DOUBLE"], fact),
        "dim_member": (["member VARCHAR"] + ["%s VARCHAR" % f for f in pflags] + ['"%s" VARCHAR' % f for f in flags],
                       [tuple([e] + prof_rows[e] + [cans.get((e, "chronic:" + f), (None,))[0] for f in flags])
                        for e in ents]),
    }
    planes = ["yes", "known", "held", "approved"]
    pk = lambda e: tuple([cp[e][p] for p in planes] + [pp[e][p] for p in planes])
    pcols = ["chronic_%s BIGINT" % p for p in planes] + ["profile_%s BIGINT" % p for p in planes]
    out["packed"] = {
        "fact": (["member VARCHAR", "claim VARCHAR", "paid DOUBLE"], fact),
        "dim_member": (["member VARCHAR"] + pcols, [tuple([e]) + pk(e) for e in ents]),
    }
    combos = {}
    for e in ents:
        combos.setdefault(pk(e), len(combos))
    jfact = [(combos[pk(e)], cid, amt) for e, cid, amt in fact]
    out["junk"] = {
        "fact": (["junk INTEGER", "claim VARCHAR", "paid DOUBLE"], jfact),
        "dim_junk": (["junk INTEGER"] + pcols, [tuple([i]) + k for k, i in combos.items()]),
    }
    # a junk dimension for the small coded set only (profile), the classic Kimball use; chronic stays on dim_member
    pkey = lambda e: tuple(pp[e][p] for p in planes)
    pcombos = {}
    for e in ents:
        pcombos.setdefault(pkey(e), len(pcombos))
    out["junk_profile"] = {
        "fact": (["member VARCHAR", "pj INTEGER", "claim VARCHAR", "paid DOUBLE"],
                 [(e, pcombos[pkey(e)], cid, amt) for e, cid, amt in fact]),
        "dim_member": (["member VARCHAR"] + ["chronic_%s BIGINT" % p for p in planes],
                       [tuple([e] + [cp[e][p] for p in planes]) for e in ents]),
        "dim_profile_junk": (["pj INTEGER"] + ["profile_%s BIGINT" % p for p in planes],
                             [tuple([i]) + k for k, i in pcombos.items()]),
    }
    return out, (len(combos), len(pcombos)), seglab


def queries(R):
    y, k, h = B.compile_bi(R, "chronic", TREE, "sql")
    shown = B.show(R, "sql", y, k, h)
    f = R.find("SEG")[1]
    code = R.bi["sql"]["code"].format(col="profile", bit=f["bit"], wmask=(1 << int(f["width"])) - 1)
    segcase = "CASE %s %s END" % (code, " ".join("WHEN %s THEN '%s'" % (v["code"], v["value"])
                                                 for v in R.values if v["flag"] == "SEG"))
    q = {}
    q["bridge"] = ("""SELECT m.SEG, CASE WHEN c.value = 'no' OR d.value = 'no' THEN 'no'
           WHEN c.value = 'yes' AND d.value = 'yes' THEN 'yes'
           WHEN c.value = 'held' OR d.value = 'held' THEN 'held' ELSE 'nr' END AS a, count(*), round(sum(f.paid), 2)
        FROM fact f JOIN dim_member m ON m.member = f.member
        LEFT JOIN bridge_condition c ON c.member = f.member AND c.cond = 'CHF'
        LEFT JOIN bridge_condition d ON d.member = f.member AND d.cond = 'DM'
        GROUP BY 1, 2""", 3)
    q["wide"] = ("""SELECT m.SEG, CASE WHEN m.CHF = 'no' OR m.DM = 'no' THEN 'no'
           WHEN m.CHF = 'yes' AND m.DM = 'yes' THEN 'yes'
           WHEN m.CHF = 'held' OR m.DM = 'held' THEN 'held' ELSE 'nr' END AS a, count(*), round(sum(f.paid), 2)
        FROM fact f JOIN dim_member m ON m.member = f.member GROUP BY 1, 2""", 1)
    q["packed"] = ("SELECT %s AS seg, %s AS a, count(*), round(sum(f.paid), 2) FROM fact f "
                   "JOIN dim_member m ON m.member = f.member GROUP BY 1, 2" % (segcase, shown), 1)
    q["junk"] = ("SELECT %s AS seg, %s AS a, count(*), round(sum(f.paid), 2) FROM fact f "
                 "JOIN dim_junk m ON m.junk = f.junk GROUP BY 1, 2" % (segcase, shown), 1)
    q["junk_profile"] = ("SELECT %s AS seg, %s AS a, count(*), round(sum(f.paid), 2) FROM fact f "
                         "JOIN dim_member m ON m.member = f.member JOIN dim_profile_junk j ON j.pj = f.pj "
                         "GROUP BY 1, 2" % (segcase.replace("profile_", "j.profile_"),
                                            shown.replace("chronic_", "m.chronic_")), 2)
    return q


def load(con, engine, name, cols, rows, d):
    con.execute("CREATE TABLE %s (%s)" % (name, ", ".join(cols)))
    if engine == "sqlite":
        con.executemany("INSERT INTO %s VALUES (%s)" % (name, ",".join("?" * len(cols))), rows)
        return
    path = os.path.join(d, name + ".csv")
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    spec = ", ".join("'%s': '%s'" % (c.split()[0].strip('"'), c.split()[1]) for c in cols)
    con.execute("INSERT INTO %s SELECT * FROM read_csv('%s', header = false, columns = {%s}, nullstr = '')"
                % (name, path, spec))


def bi_fields(R, form, model):
    """What a BI author sees: readable fields. Packed and junk expose one field per flag/coded field from views."""
    if form in ("packed", "junk", "junk_profile"):
        return len(R.flags_of("chronic")) + len(R.flags_of("profile")) + 2  # + paid, claim
    return sum(len(cols) for t, (cols, _) in model.items()) - (2 if form == "bridge" else 1)  # minus join keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200000)
    a = ap.parse_args()
    R, members, fact, chronic, profile = build(a.n)
    ref = reference(R, members, fact, chronic, profile)
    models, n_combos, _ = tables(R, members, fact, chronic, profile)
    qs, out = queries(R), []
    for engine in ["sqlite"] + (["duckdb"] if duckdb else []):
        for form, model in models.items():
            d = tempfile.mkdtemp()
            path = os.path.join(d, "m." + engine)
            con = sqlite3.connect(path) if engine == "sqlite" else duckdb.connect(path)
            for name, (cols, rows) in model.items():
                load(con, engine, name, cols, rows, d)
            if engine == "sqlite":
                for name, (cols, _) in model.items():
                    if name != "fact":
                        con.execute("CREATE INDEX i_%s ON %s (%s)" % (name, name, cols[0].split()[0]))
                if form == "bridge":
                    con.execute("CREATE INDEX i_bc ON bridge_condition (member, cond)")
                con.commit()
            else:
                con.execute("CHECKPOINT")
            size = os.path.getsize(path) if engine == "sqlite" else duck_bytes(con)
            sql, joins = qs[form]
            best = None
            for _ in range(3):
                t = time.perf_counter()
                rows = con.execute(sql).fetchall()
                best = min(best or 9e9, (time.perf_counter() - t) * 1000)
            con.close()
            got = {}
            for seg, ans, c, p in rows:
                if ans in ("yes", "held"):
                    got[(seg, ans)] = (c, round(p, 2))
            ok = got.keys() == ref.keys() and all(got[k][0] == ref[k][0] and abs(got[k][1] - ref[k][1]) < 0.05
                                                  for k in ref)
            out.append(dict(engine=engine, n=a.n, form=form, ok=ok, joins=joins, tables=len(model),
                            bi_fields=bi_fields(R, form, model),
                            physical_columns=sum(len(c) for c, _ in model.values()), bytes=size, ms="%.1f" % best,
                            junk_rows={"junk": n_combos[0], "junk_profile": n_combos[1]}.get(form, "")))
            print(out[-1])
    with open(os.path.join(HERE, "star.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
