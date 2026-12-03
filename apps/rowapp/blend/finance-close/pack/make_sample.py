"""Sample data only (not app code): an invented November 2026 close for an invented retailer, Harbor & Pine
Outfitters. Every person and company is made up. Plants bad changes (PLANTED) that the gate must hold."""
import csv
import os

rows = []
SLOTS = ["2026-11-24T09:00", "2026-12-01T07:00", "2026-12-01T10:00", "2026-12-01T16:00", "2026-12-02T10:00",
         "2026-12-02T16:00", "2026-12-03T10:00", "2026-12-03T16:00", "2026-12-04T09:00", "2026-12-04T11:30"]


def add(slot, ent, attr, value, source, origin="observed"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def edge(slot, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(slot, eid, a, v, source)


def ent(slot, eid, source, **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source)


P = "period:2026-11"
PEOPLE = [("dana", "Dana Whitlock", "Controller"), ("marcus", "Marcus Bell", "Assistant controller"),
          ("ines", "Ines Carvalho", "Senior accountant"), ("tomas", "Tomas Reyes", "Staff accountant"),
          ("aiko", "Aiko Brandt", "Staff accountant"), ("sam", "Sam Okafor", "Staff accountant")]
for pid, n, r in PEOPLE:
    ent(0, "person:" + pid, "HR roster", kind="person", name=n, role=r, email=pid + "@harborpine.example")
ent(0, P, "close calendar", kind="period", name="November 2026", status="Open", start="2026-11-01", end="2026-11-30",
    reopen_reason="", locked_by="")

# num, name, type, risk, prior, gl, sub, items [(type, memo, amount, date)], plan, preparer, due
ACC = [
    ("1010", "Operating cash - First Coastal Bank", "Cash", "High", 1198402.55, 1284550.12, 1273320.62,
     [("Deposit in transit", "Store deposits 29-30 Nov", 18400.00, "2026-11-30"),
      ("Outstanding check", "Check 40418 Pinecrest Freight", -7215.50, "2026-11-27"),
      ("Bank fee", "Analysis fee Nov", 45.00, "2026-11-30")], "approve", "aiko", "2026-12-02"),
    ("1020", "Payroll cash", "Cash", "Medium", 85000.00, 82114.30, 82114.30, [], "approve", "aiko", "2026-12-02"),
    ("1030", "Card merchant clearing", "Cash", "High", 41220.18, 39877.64, 38211.40,
     [("Timing", "Settlement batch 30 Nov arrives 2 Dec", 1666.24, "2026-11-30")], "prepare", "sam", "2026-12-03"),
    ("1200", "Trade receivables", "Receivables", "High", 612300.00, 655118.47, 655118.47, [], "review", "tomas", "2026-12-03"),
    ("1250", "Allowance for doubtful accounts", "Receivables", "Medium", -18200.00, -26950.00, -26950.00, [], "prep",
     "tomas", "2026-12-03"),
    ("1300", "Merchandise inventory", "Inventory", "High", 2410556.90, 2388120.33, 2387310.33,
     [("Timing", "Receipts in transit, PO 7781", 810.00, "2026-11-29")], "prepare", "ines", "2026-12-04"),
    ("1400", "Prepaid insurance", "Prepaids", "Low", 22140.00, 18450.00, 18450.00, [], "prep", "sam", "2026-12-03"),
    ("1410", "Prepaid software", "Prepaids", "Low", 31800.00, 29150.00, 29150.00, [], "approve", "sam", "2026-12-02"),
    ("1500", "Store fixtures and equipment", "Fixed assets", "Medium", 905400.00, 912650.00, 912650.00, [], "review",
     "ines", "2026-12-03"),
    ("1550", "Accumulated depreciation", "Fixed assets", "Low", -301220.00, -301220.00, -309870.00, [], "approve",
     "ines", "2026-12-02"),
    ("2000", "Trade payables", "Payables", "High", -488210.40, -512006.75, -512006.75, [], "prepare", "tomas", "2026-12-03"),
    ("2100", "Accrued bonuses", "Accruals", "Medium", -96000.00, -96000.00, -144000.00, [], "prep", "tomas", "2026-12-04"),
    ("2110", "Accrued utilities", "Accruals", "Low", -14200.00, -13980.00, -16125.00, [], "prep", "aiko", "2026-12-04"),
    ("2200", "Sales tax payable", "Payables", "Medium", -58410.22, -61230.87, -61230.87, [], "none", "", "2026-12-05"),
    ("2300", "Accrued payroll", "Accruals", "Medium", -132400.00, -128755.10, -128755.10, [], "approve", "sam",
     "2026-12-02"),
    ("2400", "Deferred revenue - gift cards", "Deferred revenue", "High", -220400.00, -248930.00, -247115.00,
     [], "prep", "ines", "2026-12-04"),
    ("1600", "Security deposits", "Prepaids", "Low", 15000.00, 15000.00, 15000.00, [], "none", "", "2026-12-05"),
    ("3000", "Retained earnings", "Equity", "Low", 1820450.00, 1820450.00, 1820450.00, [], "none", "", "2026-12-07"),
]
SUBSRC = {"Cash": "bank statement", "Receivables": "AR subledger", "Inventory": "perpetual inventory report",
          "Prepaids": "amortization schedule", "Fixed assets": "fixed asset register", "Payables": "AP subledger",
          "Accruals": "accrual schedule", "Deferred revenue": "gift card platform report", "Equity": "equity roll-forward"}
STAGES = ["assign", "prepare", "review", "approve"]
PLANS = {"none": 0, "prep": 1, "prepare": 2, "review": 3, "approve": 4}
REVIEWER = {"aiko": "ines", "sam": "ines", "tomas": "ines", "ines": "marcus"}
for i, (n, name, typ, risk, prior, gl, sub, items, plan, prep, due) in enumerate(ACC):
    aid, rid = "account:" + n, "recon:%s-2026-11" % n
    ent(0, aid, "chart of accounts", kind="account", name=name, number=n, account_type=typ, risk=risk, frequency="Monthly")
    ent(0, rid, "close calendar", kind="recon", name=name, status="Not started", preparer="", reviewer="", approver="",
        gl_balance="", sub_balance="", prior_balance="", explanation="", flux_explanation="", support="", due=due)
    edge(0, "edge:%s:acct" % rid, rid, "reconciles", aid, "close calendar")
    edge(0, "edge:%s:period" % rid, rid, "in_period", P, "close calendar")
    # balances pulled on WD1 morning
    add(1, rid, "gl_balance", "%.2f" % gl, "GL trial balance")
    add(1, rid, "prior_balance", "%.2f" % prior, "GL trial balance")
    add(1, rid, "sub_balance", "%.2f" % sub, SUBSRC[typ])
    stage = PLANS[plan]
    s0 = 2 + (i % 2)
    src = "close workpaper"
    if stage >= 1:
        ent(s0, rid, src, preparer="person:" + prep, status="In preparation")
    if stage >= 2:
        s = s0 + 2 + (i % 3 == 0)
        for j, (it, memo, amt, d) in enumerate(items):
            iid = "item:%s-%d" % (n, j + 1)
            ent(s, iid, src, kind="item", item_type=it, memo=memo, amount="%.2f" % amt, item_date=d, status="Open",
                created_by="person:" + prep)
            edge(s, "edge:%s:recon" % iid, iid, "explains", rid, src)
        if risk == "High":
            add(s, rid, "support", "%s_Nov26_statement.pdf; %s_tieout.xlsx" % (n, n), src)
        f = gl - prior
        if abs(f) > 5000 and abs(f) * 100 / abs(prior or 1) > 10:
            add(s, rid, "flux_explanation", "Seasonal build ahead of holiday trading; in line with plan", src)
        add(s, rid, "status", "Prepared", src)
    if stage >= 3:
        s = min(s + 2, 7)
        ent(s, rid, src, reviewer="person:" + REVIEWER[prep], status="Reviewed")
    if stage >= 4:
        s = min(s + 1, 8)
        ent(s, rid, src, approver="person:" + ("dana" if risk == "High" or REVIEWER[prep] == "marcus" else "marcus"), status="Approved")

# bank vs GL transactions for operating cash (most pair up; a few are reconciling items)
TX = [("2026-11-24", 12850.00, "Store 04 deposit"), ("2026-11-24", -4310.20, "ACH Brightwell Packaging"),
      ("2026-11-25", 22410.75, "Store 01 deposit"), ("2026-11-25", -18000.00, "Wire Northgate Textiles"),
      ("2026-11-26", 9875.40, "Store 07 deposit"), ("2026-11-26", -2290.00, "Check 40412 Lantern Cleaning"),
      ("2026-11-27", 31120.10, "Card settlement"), ("2026-11-27", -6140.33, "ACH Cobalt Utilities"),
      ("2026-11-28", 15532.00, "Store 02 deposit"), ("2026-11-28", -950.00, "Check 40415 Fernhill Signs"),
      ("2026-11-29", 27400.55, "Card settlement"), ("2026-11-30", -12775.00, "Wire Saltmarsh Logistics")]
for k, (d, a, memo) in enumerate(TX):
    bd = d if k % 4 else d[:-2] + "%02d" % (int(d[-2:]) + 1)   # some clear the bank a day later
    ent(1, "txn:B%03d" % (k + 1), "bank feed", kind="txn", side="Bank", txn_date=bd, amount="%.2f" % a, memo=memo.upper(),
        status="Unmatched", match_group="")
    edge(1, "edge:txn:B%03d" % (k + 1), "txn:B%03d" % (k + 1), "for", "recon:1010-2026-11", "bank feed")
    ent(1, "txn:G%03d" % (k + 1), "GL detail", kind="txn", side="GL", txn_date=d, amount="%.2f" % a, memo=memo,
        status="Unmatched", match_group="")
    edge(1, "edge:txn:G%03d" % (k + 1), "txn:G%03d" % (k + 1), "for", "recon:1010-2026-11", "GL detail")
for k, (side, d, a, memo) in enumerate([("GL", "2026-11-30", 18400.00, "Store deposits 29-30 Nov"),
                                        ("GL", "2026-11-27", -7215.50, "Check 40418 Pinecrest Freight"),
                                        ("Bank", "2026-11-30", -45.00, "ANALYSIS FEE NOV"),
                                        ("Bank", "2026-11-28", 3120.00, "STORE 05 DEPOSIT"),
                                        ("GL", "2026-11-28", 3210.00, "Store 05 deposit")]):
    tid = "txn:X%03d" % (k + 1)
    ent(1, tid, "bank feed" if side == "Bank" else "GL detail", kind="txn", side=side, txn_date=d, amount="%.2f" % a,
        memo=memo, status="Unmatched", match_group="")
    edge(1, "edge:" + tid, tid, "for", "recon:1010-2026-11", "bank feed" if side == "Bank" else "GL detail")
# an earlier matching run paired the first four
for k in range(4):
    for sd in "BG":
        ent(2, "txn:%s%03d" % (sd, k + 1), "auto-match run 1", match_group="M%03d" % (k + 1), status="Matched")

# close checklist
TASKS = [("t01", "Confirm AP cut-off with purchasing", -2, "ines", "", "Done"),
         ("t02", "Send intercompany balance confirmations", -1, "marcus", "", "Done"),
         ("t03", "Import bank statements", 1, "aiko", "", "Done"),
         ("t04", "Run AR aging and bad-debt review", 1, "tomas", "", "Done"),
         ("t05", "Post payroll accrual", 1, "sam", "", "Done"),
         ("t06", "Complete cash reconciliations", 2, "aiko", "task:t03", "Done"),
         ("t07", "Calculate depreciation", 2, "ines", "", "Done"),
         ("t08", "Inventory count roll-forward", 2, "ines", "", "In progress"),
         ("t09", "Accrue bonuses and commissions", 3, "tomas", "", "In progress"),
         ("t10", "Reconcile AP subledger to GL", 3, "tomas", "", "In progress"),
         ("t11", "Gift card breakage estimate", 3, "ines", "", "To do"),
         ("t12", "Review flux analysis", 4, "marcus", "task:t09", "To do"),
         ("t13", "Controller review of reconciliations", 4, "dana", "task:t12", "To do"),
         ("t14", "Prepare financial statements", 5, "marcus", "task:t13", "To do"),
         ("t15", "Lock November period", 5, "dana", "task:t14", "To do")]
WD = {-2: "2026-11-26", -1: "2026-11-27", 1: "2026-12-01", 2: "2026-12-02", 3: "2026-12-03", 4: "2026-12-04",
      5: "2026-12-07"}
for tid, name, wd, owner, dep, st in TASKS:
    eid = "task:" + tid
    ent(0, eid, "close calendar", kind="task", name=name, workday=str(wd), due=WD[wd], owner="person:" + owner,
        depends_on=dep, status="To do")
    edge(0, "edge:%s:period" % eid, eid, "in_period", P, "close calendar")
    if st in ("In progress", "Done"):
        add(2 if wd < 2 else 4, eid, "status", "In progress", "close workpaper")
    if st == "Done":
        add(3 if wd < 2 else 6, eid, "status", "Done", "close workpaper")


def journal(slot, jid, by, memo, amount, jt, dr, cr, recon, src="close workpaper"):
    ent(slot, jid, src, kind="journal", memo=memo, amount=amount, je_type=jt, debit_account=dr, credit_account=cr,
        created_by="person:" + by, approver="", status="Draft")
    edge(slot, "edge:%s:recon" % jid, jid, "adjusts", recon, src)
    edge(slot, "edge:%s:period" % jid, jid, "in_period", P, src)


journal(3, "journal:JE-1001", "tomas", "November bonus accrual", "-48000.00", "Accrual", "account:3000", "account:2100",
        "recon:2100-2026-11")
add(5, "journal:JE-1001", "status", "Submitted", "close workpaper")
journal(4, "journal:JE-1002", "aiko", "Record November bank analysis fee", "-45.00", "Adjusting", "account:3000",
        "account:1010", "recon:1010-2026-11")
add(5, "journal:JE-1002", "status", "Submitted", "close workpaper")
ent(6, "journal:JE-1002", "close workpaper", approver="person:marcus", status="Posted")
add(6, "item:1010-3", "status", "Cleared", "close workpaper")
journal(4, "journal:JE-1003", "sam", "Reclass annual design-tool licence", "1200.00", "Reclass", "account:1410",
        "account:3000", "recon:1410-2026-11")
add(5, "journal:JE-1003", "status", "Submitted", "close workpaper")
journal(6, "journal:JE-1004", "aiko", "Accrue November electricity", "-2145.00", "Accrual", "account:3000",
        "account:2110", "recon:2110-2026-11")
journal(5, "journal:JE-1005", "sam", "Insurance amortization", "-3690.00", "Adjusting", "account:1400", "account:3000",
        "recon:1400-2026-11")
journal(3, "journal:JE-0998", "ines", "Depreciation November", "-8650.00", "Adjusting", "account:3000", "account:1550",
        "recon:1550-2026-11")
add(4, "journal:JE-0998", "status", "Submitted", "close workpaper")
ent(5, "journal:JE-0998", "close workpaper", approver="person:marcus", status="Posted")

# comments (rows too)
for k, (slot, on, by, body) in enumerate([
        (4, "recon:1010-2026-11", "aiko", "Deposit in transit cleared the bank on 1 Dec; statement image attached."),
        (5, "recon:1010-2026-11", "ines", "Checked the outstanding check list against the register. Looks right."),
        (5, "recon:2100-2026-11", "tomas", "Bonus pool confirmed with HR at 48k; JE-1001 waiting on Dana."),
        (6, "recon:1400-2026-11", "sam", "Schedule shows 18,045 but GL is 18,450. Chasing the broker invoice."),
        (7, "recon:2400-2026-11", "ines", "Platform report runs a day behind; expecting the final file Friday."),
        (7, "journal:JE-1005", "dana", "Rejected: amortization should credit 1400, not debit it. Please redo."),
]):
    cid = "comment:%03d" % (k + 1)
    ent(slot, cid, "close workpaper", kind="comment", body=body, created_by="person:" + by)
    edge(slot, "edge:%s" % cid, cid, "on", on, "close workpaper")

# ---- PLANTED: each must be held at the gate, for its own reason
add(6, "recon:1400-2026-11", "sub_balance", "18045.00", "amortization schedule (revised)")    # restates: now off
add(7, "recon:1400-2026-11", "status", "Prepared", "close workpaper")                        # HOLD-TRANSITION: off
add(7, "recon:1250-2026-11", "status", "Prepared", "close workpaper")                        # HOLD-TRANSITION: flux
ent(8, "recon:2000-2026-11", "close workpaper", reviewer="person:tomas", status="Reviewed")   # self-review
ent(8, "recon:1500-2026-11", "close workpaper", approver="person:tomas", status="Approved")    # senior can't approve
ent(7, "journal:JE-1003", "close workpaper", approver="person:sam", status="Posted")          # self-post
add(7, "journal:JE-1001", "approver", "person:marcus", "close workpaper")                     # over limit
add(7, "journal:JE-1001", "status", "Posted", "close workpaper")
add(5, "account:2200", "account_type", "Tax", "spreadsheet upload")                             # HOLD-UNKNOWN-CODE
add(6, "recon:2400-2026-11", "gl_balance", "-248930.00", "GL trial balance")                  # HOLD-CONFLICT
add(6, "recon:2400-2026-11", "gl_balance", "-249180.00", "gift card platform report")
ent(7, "journal:JE-1006", "spreadsheet upload", kind="journal", memo="", amount="500.00", je_type="Adjusting",
    status="Draft", created_by="person:sam")                                                    # HOLD-BLANK memo
add(7, "task:t12", "status", "In progress", "close workpaper")
add(8, "task:t12", "status", "Done", "close workpaper")                                       # dependency not done
ent(9, P, "close workpaper", locked_by="person:dana", status="Locked")                        # lock too early
add(6, "journal:JE-1005", "status", "Submitted", "close workpaper")
add(7, "journal:JE-1005", "status", "Rejected", "close workpaper")
# a bot suggests an explanation: inferred, so it stays proposed until a person accepts it
add(7, "recon:2110-2026-11", "explanation", "Likely the Cobalt Utilities invoice dated 30 Nov (bot match 0.82)",
    "matching-bot", "inferred")
# after sign-off, the late final bank statement restates operating cash's source balance
add(9, "recon:1010-2026-11", "sub_balance", "1273008.22", "bank statement (late, final)")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(sorted(rows, key=lambda r: r[0]))
print(len(rows), "rows")
