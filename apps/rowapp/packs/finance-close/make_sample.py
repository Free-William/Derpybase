# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): an invented November close, seeded. After approval, a late bank
statement restates one source balance, which the clock shows. Plants five bad changes (PLANTED)."""
import csv
import random

rnd = random.Random(3)
rows = []


def add(b, at, ent, attr, value, source, origin="observed"):
    rows.append([b, at, ent, attr, value, source, origin, ""])


def edge(b, at, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(b, at, eid, a, v, source)


b0, t0 = "01-calendar", "2026-11-30T18:00"
PEOPLE = [("kim", "Kim Osei", "staff accountant"), ("lu", "Lu Fang", "staff accountant"),
          ("mo", "Mo Haddad", "senior accountant"), ("nell", "Nell Varga", "controller")]
for p, n, r in PEOPLE:
    for a, v in (("kind", "person"), ("name", n), ("role", r)):
        add(b0, t0, "person:" + p, a, v, "HR roster")
add(b0, t0, "period:2026-11", "kind", "period", "close calendar")
add(b0, t0, "period:2026-11", "name", "November 2026", "close calendar")
ACC = [("1010", "Operating cash", "Cash"), ("1020", "Payroll cash", "Cash"), ("1200", "Trade receivables", "Receivables"),
       ("1300", "Prepaid insurance", "Prepaids"), ("1310", "Prepaid software", "Prepaids"), ("2000", "Trade payables", "Payables"),
       ("2100", "Accrued bonuses", "Accruals"), ("2110", "Accrued utilities", "Accruals"), ("4000", "Deferred revenue", "Revenue"),
       ("2200", "Sales tax payable", "Payables")]
recs = {}
for num, name, typ in ACC:
    aid, rid = "account:" + num, "recon:%s-2026-11" % num
    for a, v in (("kind", "account"), ("name", name), ("number", num), ("account_type", typ)):
        add(b0, t0, aid, a, v, "chart of accounts")
    gl = round(rnd.uniform(5_000, 900_000), 2)
    diff = rnd.choice([0, 0, 0, 0, 0, round(rnd.uniform(-900, 900), 2)])
    recs[rid] = {"status": "Not started", "gl": gl, "sub": round(gl - diff, 2), "diff": diff, "prep": "", "rev": ""}
    for a, v in (("kind", "recon"), ("name", name + " (Nov)"), ("status", "Not started"), ("preparer", ""), ("reviewer", ""),
                 ("approver", ""), ("gl_balance", ""), ("sub_balance", ""), ("explanation", ""),
                 ("due", "2026-12-0%d" % rnd.choice([2, 3, 3, 4]))):
        add(b0, t0, rid, a, v, "close calendar")
    edge(b0, t0, "edge:%s:acct" % rid, rid, "reconciles", aid, "close calendar")
    edge(b0, t0, "edge:%s:period" % rid, rid, "in_period", "period:2026-11", "close calendar")
PLANTED = {}
days = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
jn = 0
for di, day in enumerate(days):
    for half, hh in ((0, "12:00"), (1, "18:00")):
        b, at, s = "%02d-%s-%s" % (2 + di * 2 + half, day, hh.replace(":", "")), day + "T" + hh, "close workpaper " + day
        fresh = set()
        for rid, r in recs.items():
            if rnd.random() < .45 or rid == "recon:1300-2026-11":   # 1300 is the planted one below
                continue
            if r["status"] == "Not started":
                r["prep"] = rnd.choice(["kim", "lu"])
                add(b, at, rid, "preparer", "person:" + r["prep"], s)
                r["status"] = "In preparation"
            elif r["status"] == "In preparation":
                add(b, at, rid, "gl_balance", "%.2f" % r["gl"], "GL trial balance")
                add(b, at, rid, "sub_balance", "%.2f" % r["sub"], "bank / subledger")
                if r["diff"] and not r.get("jdone"):
                    jn += 1
                    jid = "journal:JE-%03d" % jn
                    for a, v in (("kind", "journal"), ("memo", "True-up " + rid.split(":")[1]), ("amount", "%.2f" % -r["diff"]),
                                 ("status", "Draft"), ("created_by", "person:" + r["prep"]), ("approver", "")):
                        add(b, at, jid, a, v, s)
                    edge(b, at, "edge:%s:recon" % jid, jid, "adjusts", rid, s)
                    r["jdone"], r["jid"], r["jst"] = True, jid, "Draft"
                    fresh.add(jid)
                    continue
                if r["diff"] and r.get("jst") != "Posted":
                    add(b, at, rid, "explanation", "Timing: true-up journal %s pending" % r["jid"], s)
                r["status"] = "Prepared"
            elif r["status"] == "Prepared":
                r["rev"] = "mo"
                add(b, at, rid, "reviewer", "person:mo", s)
                r["status"] = "Reviewed"
            elif r["status"] == "Reviewed":
                add(b, at, rid, "approver", "person:nell", s)
                r["status"] = "Approved"
            else:
                continue
            add(b, at, rid, "status", r["status"], s)
        for rid, r in recs.items():   # journals move along too
            if r.get("jid") in fresh:
                continue
            if r.get("jst") == "Draft":
                r["jst"] = "Submitted"
                add(b, at, r["jid"], "status", "Submitted", s)
            elif r.get("jst") == "Submitted" and rnd.random() < .7:
                r["jst"] = "Posted"
                add(b, at, r["jid"], "approver", "person:nell", s)
                add(b, at, r["jid"], "status", "Posted", s)
        step = di * 2 + half
        if step == 0:
            add(b, at, "recon:1300-2026-11", "preparer", "person:kim", "close workpaper " + day)
            add(b, at, "recon:1300-2026-11", "status", "In preparation", "close workpaper " + day)
        if step == 1:   # planted: prepared while the balances don't tie and nothing explains it
            add(b, at, "recon:1300-2026-11", "gl_balance", "18450.00", "GL trial balance")
            add(b, at, "recon:1300-2026-11", "sub_balance", "18045.00", "insurance schedule")
            add(b, at, "recon:1300-2026-11", "status", "Prepared", "close workpaper " + day)
        if step == 3:   # planted: a journal approved and posted by the person who drafted it
            jn += 1
            jid = "journal:JE-%03d" % jn
            for a, v in (("kind", "journal"), ("memo", "Reclass software spend"), ("amount", "1200.00"), ("status", "Draft"),
                         ("created_by", "person:lu"), ("approver", "")):
                add(b, at, jid, a, v, "close workpaper " + day)
            edge(b, at, "edge:%s:recon" % jid, jid, "adjusts", "recon:1310-2026-11", "close workpaper " + day)
            PLANTED["selfapprove"] = jid
        if step == 4:
            add(b, at, PLANTED["selfapprove"], "status", "Submitted", "close workpaper " + day)
        if step == 5:
            add(b, at, PLANTED["selfapprove"], "approver", "person:lu", "close workpaper " + day)
            add(b, at, PLANTED["selfapprove"], "status", "Posted", "close workpaper " + day)
            add(b, at, "account:2200", "account_type", "Tax", "spreadsheet upload")   # planted: outside the domain
            # a matching bot suggests an explanation: inferred, so it stays proposed until a person accepts it
            add(b, at, "recon:2110-2026-11", "explanation", "Likely the utility invoice dated 30 Nov (bot match 0.82)",
                "matching-bot", "inferred")
        if step == 6:   # planted: the preparer tries to review their own work
            r = next((x for x, v in recs.items() if v["status"] == "Prepared"), None)
            if r:
                add(b, at, r, "reviewer", "person:" + recs[r]["prep"], "close workpaper " + day)
                add(b, at, r, "status", "Reviewed", "close workpaper " + day)
        if step == 7:   # after sign-off, the late bank statement restates operating cash's source balance
            add(b, at, "recon:1010-2026-11", "sub_balance", "%.2f" % (recs["recon:1010-2026-11"]["sub"] - 312.40),
                "bank statement (late, final)")

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
