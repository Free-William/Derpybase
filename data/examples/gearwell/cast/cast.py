"""Pick the report-breaker cast: a few members who, together, carry every person-level algorithm buster at least
twice. Which member carries which buster is a row of SQL each (rows/evidence.csv); the picking rule's numbers are
rows too (rows/pick.csv). Writes out/person_busters.csv, out/cast.csv and out/grid.csv.

    python cast.py --gw /tmp/gw --out out
"""
import argparse, csv, glob, gzip, io, os, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_csv(db, table, path, cols=None):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", newline="", encoding="utf-8-sig") as f:
        r = csv.reader(f)
        head = next(r)
        idx = [head.index(c) for c in cols] if cols else list(range(len(head)))
        names = [head[i] for i in idx]
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
            db.execute("CREATE TABLE %s (%s)" % (table, ",".join('"%s"' % n for n in names)))
        q = "INSERT INTO %s VALUES (%s)" % (table, ",".join("?" * len(idx)))
        db.executemany(q, ([row[i] for i in idx] for row in r if len(row) == len(head)))


def load(gw):
    db = sqlite3.connect(":memory:")
    ak = os.path.join(gw, "answer_key")
    for t in ("members", "claims", "claim_versions", "episodes", "discharges", "stays", "status_changes",
              "member_month", "reality_planted", "enrollment_spans", "story_facts"):
        load_csv(db, t, os.path.join(ak, t + ".csv.gz"))
    load_csv(db, "planted", os.path.join(ak, "busters_planted.csv.gz"))
    st = os.path.join(gw, "staging")
    for p in sorted(glob.glob(os.path.join(st, "*", "GWIC_MCD_CLAIMS_*.csv"))):
        load_csv(db, "mcd_ids", p, ["claim_id", "medicaid_id"])
    for p in sorted(glob.glob(os.path.join(st, "*", "GWIC_ADT_*.csv"))):
        try:
            load_csv(db, "adt_ids", p, ["message_id", "plan_member_id"])
        except (StopIteration, ValueError):
            pass   # an empty or header-only month (B24 lives in another feed; this guards the same shape)
    db.execute("ALTER TABLE adt_ids RENAME COLUMN plan_member_id TO medicaid_id")
    for p in sorted(glob.glob(os.path.join(st, "*", "P.R0001.ACO.ZC7Y*"))):
        load_csv(db, "rx_ids", p, ["cur_clm_uniq_id", "bene_mbi_id"])
    db.execute("ALTER TABLE rx_ids RENAME COLUMN cur_clm_uniq_id TO claim")
    db.execute("ALTER TABLE rx_ids RENAME COLUMN bene_mbi_id TO mbi")
    for ix in ("planted(buster,key)", "claims(claim_id)", "claim_versions(cur_clm_uniq_id)", "mcd_ids(claim_id)",
               "adt_ids(message_id)", "rx_ids(claim)", "members(medicaid_id)", "members(mbi)"):
        db.execute("CREATE INDEX IF NOT EXISTS i%d ON %s" % (abs(hash(ix)) % 10 ** 8, ix))
    return db


def pick(carry, settings, people, family, first=()):
    """Greedy: each step takes the member who adds the most still-needed coverage (each person-level buster once,
    each buster family twice; rare busters weigh more). Ties go to the longest enrolled member, then the id, so the
    pick is the same on every run."""
    count = {}
    for bs in carry.values():
        for b in bs:
            count[b] = count.get(b, 0) + 1
    loose = set(settings.get("family_only", "").split())
    need_b = {b: (0 if family[b] in loose else int(settings["times_buster"])) for b in count}
    need_f = {family[b]: int(settings["times_family"]) for b in count}
    rare_below, rare_w = int(settings["rare_below"]), float(settings["rare_weight"])

    def gain(m):
        g = sum((rare_w if count[b] < rare_below else 1.0) for b in carry[m] if need_b[b] > 0)
        g += sum(1.0 for f in {family[b] for b in carry[m]} if need_f[f] > 0)
        return g

    chosen = []
    for m in first:         # story members are in the cast by design (rows/pick.csv include_stories)
        chosen.append(m)
        for b in carry.get(m, ()):
            need_b[b] = max(0, need_b[b] - 1)
        for f in {family[b] for b in carry.get(m, ())}:
            need_f[f] = max(0, need_f[f] - 1)
    while (any(v > 0 for v in need_b.values()) or any(v > 0 for v in need_f.values())) \
            and len(chosen) < int(settings["max_cast"]):
        best = max((m for m in carry if m not in chosen), key=lambda m: (gain(m), people[m]["months"], m))
        if gain(best) == 0:
            break
        chosen.append(best)
        for b in carry[best]:
            need_b[b] = max(0, need_b[b] - 1)
        for f in {family[b] for b in carry[best]}:
            need_f[f] = max(0, need_f[f] - 1)
    return chosen, {**{b: v for b, v in need_b.items() if v}, **{"family:" + f: v for f, v in need_f.items() if v}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gw", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    settings = {r["key"]: r["value"] for r in rows("pick.csv")}
    family = {r["id"]: r["family"] for r in csv.DictReader(open(os.path.join(HERE, "..", "spec", "busters.csv"),
                                                                     newline="", encoding="utf-8"))}
    db = load(a.gw)
    carry = {}
    found = []
    for ev in rows("evidence.csv"):
        if ev["scope"] != "person":
            continue
        ms = [r[0] for r in db.execute(ev["sql"])]
        found.append((ev["buster"], len(ms)))
        for m in ms:
            carry.setdefault(m, set()).add(ev["buster"])
    people = {}
    for mid, months, first, model, last in db.execute(
            "SELECT member_id, (SELECT count(*) FROM member_month mm WHERE mm.member_id=m.member_id),"
            " first_name, model, last_name FROM members m"):
        people[mid] = {"months": months, "name": "%s %s, model %s" % (first, last, model)}
    keep_dead = settings.get("include_dead", "1") == "1"
    if not keep_dead:
        dead = {r[0] for r in db.execute("SELECT member_id FROM members WHERE death_date<>''")}
        carry = {m: b for m, b in carry.items() if m not in dead}
    first = [r[0] for r in db.execute("SELECT DISTINCT member_id FROM story_facts ORDER BY 1")] \
        if settings.get("include_stories") == "1" else []
    for m in first:
        carry.setdefault(m, set())
    chosen, need = pick(carry, settings, people, family, first)
    with open(os.path.join(a.out, "person_busters.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["member_id", "buster"])
        for m in sorted(carry):
            for b in sorted(carry[m]):
                w.writerow([m, b])
    looks = rows("looks.csv")
    with open(os.path.join(a.out, "cast.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["slot", "member_id", "name", "colour", "glyph", "months", "busters"])
        for i, m in enumerate(chosen):
            lk = looks[i % len(looks)]
            w.writerow([lk["slot"], m, people[m]["name"], lk["colour"], lk["glyph"], people[m]["months"],
                        " ".join(sorted(carry[m]))])
    allb = sorted({b for bs in carry.values() for b in bs})
    with open(os.path.join(a.out, "grid.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["buster"] + chosen + ["times"])
        for b in allb:
            hits = [1 if b in carry[m] else 0 for m in chosen]
            w.writerow([b] + hits + [sum(hits)])
    for b, n in found:
        print("%s %6d members" % (b, n))
    short = sorted(need)
    print("cast:", len(chosen), " ".join(chosen))
    print("%d person-level busters in %d families; still short: %s" % (
        len(allb), len({family[b] for b in allb}), " ".join(short) or "none"))
    return 0 if not short else 1


if __name__ == "__main__":
    sys.exit(main())
