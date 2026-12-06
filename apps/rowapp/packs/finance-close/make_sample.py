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

# ---- Synthetic depth (added 2026-12-05). Invented, plausible, not accurate: two more companies, 30 more accounts,
# more people, and the September and October closes already signed off, so the app has periods to compare and
# enough work to sort and filter. New fields: company, risk and team. A separate seed, appended after the rows
# above, so every original row (and every planted bad change) is unchanged. Every synthetic move follows rules.csv.
syn = random.Random(1205)
SPEOPLE = [("ari", "Ari Lindqvist", "staff accountant"), ("bea", "Bea Mensah", "staff accountant"),
           ("cy", "Cy Navarro", "staff accountant"), ("dee", "Dee Kowalski", "senior accountant"),
           ("raf", "Raf Ibsen", "assistant controller")]
for p, n, r in SPEOPLE:
    for a, v in (("kind", "person"), ("name", n), ("role", r)):
        add(b0, t0, "person:" + p, a, v, "HR roster")
for per, nm in (("2026-09", "September 2026"), ("2026-10", "October 2026")):
    add(b0, t0, "period:" + per, "kind", "period", "close calendar")
    add(b0, t0, "period:" + per, "name", nm, "close calendar")
COMPANIES = ["Ledgerline US", "Ledgerline UK", "Ledgerline Canada"]
TEAMS = {"Cash": "Treasury", "Receivables": "Order to cash", "Payables": "Procure to pay", "Accruals": "General ledger",
         "Prepaids": "General ledger", "Revenue": "Revenue"}
RISK = {"Cash": "High", "Receivables": "High", "Revenue": "High", "Payables": "Medium", "Accruals": "Medium", "Prepaids": "Low"}
SACC = [("Operating cash", "Cash"), ("Merchant clearing", "Cash"), ("Trade receivables", "Receivables"),
        ("Allowance for doubtful accounts", "Receivables"), ("Prepaid rent", "Prepaids"), ("Prepaid marketing", "Prepaids"),
        ("Trade payables", "Payables"), ("Accrued payroll", "Accruals"), ("Accrued audit fees", "Accruals"),
        ("Deferred revenue", "Revenue")]
for num, name, typ in ACC:   # the original ten belong to the US company
    aid = "account:" + num
    add(b0, t0, aid, "company", COMPANIES[0], "chart of accounts")
    add(b0, t0, aid, "risk", RISK[typ], "chart of accounts")
    add(b0, t0, aid, "team", TEAMS[typ], "chart of accounts")
allacc = [(num, name, typ, COMPANIES[0]) for num, name, typ in ACC]
for ci, co in enumerate(COMPANIES):
    for j, (name, typ) in enumerate(SACC):
        if ci == 0 and j in (0, 2, 6, 9):
            continue   # the US company already has these
        num = "%d%d%02d" % (ci + 5, {"Cash": 0, "Receivables": 2, "Prepaids": 3, "Payables": 4, "Accruals": 6, "Revenue": 8}[typ], j)
        aid = "account:" + num
        for a, v in (("kind", "account"), ("name", name + " (" + co.split()[-1] + ")"), ("number", num), ("account_type", typ),
                     ("company", co), ("risk", RISK[typ]), ("team", TEAMS[typ])):
            add(b0, t0, aid, a, v, "chart of accounts")
        allacc.append((num, name + " (" + co.split()[-1] + ")", typ, co))
STAFF, SENIORS, APPROVERS = ["kim", "lu", "ari", "bea", "cy"], ["mo", "dee"], ["nell", "raf"]
for per, mon, due in (("2026-09", "Sep", "2026-10-0"), ("2026-10", "Oct", "2026-11-0")):   # closes already signed off
    for num, name, typ, co in allacc:
        rid = "recon:%s-%s" % (num, per)
        gl = round(syn.uniform(5_000, 900_000), 2)
        diff = syn.choice([0] * 7 + [round(syn.uniform(-600, 600), 2)])
        prep, rev, appr = syn.choice(STAFF), syn.choice(SENIORS), syn.choice(APPROVERS)
        for a, v in (("kind", "recon"), ("name", "%s (%s)" % (name, mon)), ("status", "Approved"), ("preparer", "person:" + prep),
                     ("reviewer", "person:" + rev), ("approver", "person:" + appr), ("gl_balance", "%.2f" % gl),
                     ("sub_balance", "%.2f" % (gl - diff)), ("explanation", "Timing: cleared early next month" if diff else ""),
                     ("due", due + str(syn.choice([2, 3, 3, 4])))):
            add(b0, t0, rid, a, v, "close calendar (prior period, signed)")
        edge(b0, t0, "edge:%s:acct" % rid, rid, "reconciles", "account:" + num, "close calendar")
        edge(b0, t0, "edge:%s:period" % rid, rid, "in_period", "period:" + per, "close calendar")
srecs = {}
for num, name, typ, co in allacc[len(ACC):]:   # November for the new accounts
    rid = "recon:%s-2026-11" % num
    gl = round(syn.uniform(5_000, 900_000), 2)
    diff = syn.choice([0, 0, 0, 0, round(syn.uniform(-900, 900), 2)])
    srecs[rid] = {"status": "Not started", "gl": gl, "sub": round(gl - diff, 2), "diff": diff, "prep": "", "rev": "",
                  "pace": syn.choice([.3, .5, .6, .75])}
    for a, v in (("kind", "recon"), ("name", name + " (Nov)"), ("status", "Not started"), ("preparer", ""), ("reviewer", ""),
                 ("approver", ""), ("gl_balance", ""), ("sub_balance", ""), ("explanation", ""),
                 ("due", "2026-12-0%d" % syn.choice([2, 3, 3, 4, 5]))):
        add(b0, t0, rid, a, v, "close calendar")
    edge(b0, t0, "edge:%s:acct" % rid, rid, "reconciles", "account:" + num, "close calendar")
    edge(b0, t0, "edge:%s:period" % rid, rid, "in_period", "period:2026-11", "close calendar")
for di, day in enumerate(days):
    for half, hh in ((0, "12:00"), (1, "18:00")):
        b, at, s = "%02d-%s-%s" % (2 + di * 2 + half, day, hh.replace(":", "")), day + "T" + hh, "close workpaper " + day
        fresh = set()
        for rid, r in srecs.items():
            if syn.random() > r["pace"]:
                continue
            if r["status"] == "Not started":
                r["prep"] = syn.choice(STAFF)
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
                r["rev"] = syn.choice(SENIORS)
                add(b, at, rid, "reviewer", "person:" + r["rev"], s)
                r["status"] = "Reviewed"
            elif r["status"] == "Reviewed":
                add(b, at, rid, "approver", "person:" + syn.choice(APPROVERS), s)
                r["status"] = "Approved"
            else:
                continue
            add(b, at, rid, "status", r["status"], s)
        for rid, r in srecs.items():
            if r.get("jid") in fresh:
                continue
            if r.get("jst") == "Draft":
                r["jst"] = "Submitted"
                add(b, at, r["jid"], "status", "Submitted", s)
            elif r.get("jst") == "Submitted" and syn.random() < .7:
                r["jst"] = "Posted"
                add(b, at, r["jid"], "approver", "person:" + syn.choice(APPROVERS), s)
                add(b, at, r["jid"], "status", "Posted", s)

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
