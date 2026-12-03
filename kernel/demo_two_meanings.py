# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The five-row 'two meanings of active customer' example (starters/two-meanings.md), run through the kernel's gate.

Run: python3 demo_two_meanings.py
"""
import derpybase_mini as db

REPORT_DATE = "2026-06-30"
SALES_FROM = "2026-04-01"   # Sales: ordered on or after 1 April, up to the report date (both days included)

conn = db.connect()

# 1. The dictionary, as data, through the gate. Two measures, two keys: matching captions never share a key (C8).
terms = [
    ("customer_name", "meaning", "the customer's trading name"), ("customer_name", "type", "text"),
    ("last_order", "meaning", "date of the customer's most recent order"), ("last_order", "type", "date"),
    ("contract_end", "meaning", "last day of the customer's current contract"), ("contract_end", "type", "date"),
    ("contract_end", "blank_meaning", "no recorded contract"),
    ("active_customer_sales", "meaning", "placed an order from 1 April to the report date, both included"),
    ("active_customer_sales", "type", "integer"), ("active_customer_sales", "owner", "Sales"),
    ("active_customer_sales", "grain", "customer"), ("active_customer_sales", "period_anchor", "last_order"),
    ("active_customer_support", "meaning", "has a contract that hasn't ended by the report date"),
    ("active_customer_support", "type", "integer"), ("active_customer_support", "owner", "Support"),
    ("active_customer_support", "grain", "customer"), ("active_customer_support", "period_anchor", "contract_end"),
]
db.stage(conn, "dict", [{"source_row": "t%d" % i, "entity": "term:" + a, "attr": k, "value": v, "source": "owners", "origin": "supplied"}
                        for i, (a, k, v) in enumerate(terms)])
db.admit(conn, "dict", "2026-06-30T09:00Z")

# 2. The five invented rows.
rows = [("Aster Bakery", "2026-06-12", "2026-12-31"), ("Birch & Co", "2026-02-03", "2027-01-31"),
        ("Cobalt Studio", "2026-05-20", ""), ("Dune Outfitters", "2025-11-01", "2026-03-31"),
        ("Elm Street Florist", "2026-04-15", "2026-09-30")]
staged = []
for i, (name, last, end) in enumerate(rows):
    ent = "cust:" + name.split()[0].lower()
    staged += [{"source_row": "r%d" % i, "entity": ent, "attr": "customer_name", "value": name, "source": "crm", "origin": "observed"},
               {"source_row": "r%d" % i, "entity": ent, "attr": "last_order", "value": last, "source": "crm", "origin": "observed"},
               {"source_row": "r%d" % i, "entity": ent, "attr": "contract_end", "value": end, "source": "crm", "origin": "observed"}]
db.stage(conn, "load-1", staged)
result = db.admit(conn, "load-1", "2026-06-30T10:00Z")
print("Admitted:", result)
for step in db.receipts(conn, "run:load-1"):
    print("  step %d %-26s %-48s %s %s" % step)

# 3. Both measures, from the store (not from the raw rows).
vals = {}
for ent, attr, value, approval, origin in db.values(conn, require_approved=True):
    vals.setdefault(ent, {})[attr] = value
sales = sorted(v["customer_name"] for v in vals.values() if v.get("last_order") and SALES_FROM <= v["last_order"] <= REPORT_DATE)
support = sorted(v["customer_name"] for v in vals.values() if v.get("contract_end") and v["contract_end"] >= REPORT_DATE)
print("\nactive_customer_sales   = %d  %s" % (len(sales), sales))
print("active_customer_support = %d  %s" % (len(support), support))
print("Same total, different customers. Sales only: %s. Support only: %s."
      % (sorted(set(sales) - set(support)), sorted(set(support) - set(sales))))
print("Cobalt's blank contract_end was admitted with its declared meaning: 'no recorded contract'.")

# 4. The tempting shortcut, refused: giving 'active_customer_sales' Support's meaning under the same key.
db.stage(conn, "dict-2", [{"source_row": "x1", "entity": "term:active_customer_sales", "attr": "meaning",
                           "value": "has a contract that hasn't ended by the report date", "source": "a dashboard", "origin": "supplied"}])
try:
    db.admit(conn, "dict-2", "2026-06-30T11:00Z")
except db.Refusal as e:
    print("\nRefused, store untouched:", e.reasons[0])

# 5. The generated metadata wiki page for one measure.
print("\n--- wiki page: active_customer_support.md ---")
print(db.wiki_pages(conn)["active_customer_support.md"])
