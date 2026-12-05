"""Invented sample data for Harbor CRM. No real people or companies: every name here is made up.

Loaded through the same gate as the app (Store.create / Store.write), so the sample store exercises the kernel
the same way a user would. One opportunity gets an assistant-drafted close date (origin "inferred"), which stays
proposed until someone approves it.
"""
from crm import Store

ACCOUNTS = [
    ("Brightwater Freight", "Logistics", "Priya Anand", "Harbor city", "555-0101"),
    ("Quill and Ferrow Architects", "Architecture", "Marco Diaz", "Lantern Bay", "555-0102"),
    ("Oriel Path Clinics", "Healthcare", "Priya Anand", "Millbrook", "555-0103"),
    ("Tidewell Foods", "Food and beverage", "Sam Okafor", "Cedar Falls", "555-0104"),
    ("Cobalt Ridge Software", "Software", "Marco Diaz", "Pinecrest", "555-0105"),
    ("Marrow Bay Insurance", "Insurance", "Sam Okafor", "Rookery", "555-0106"),
]

CONTACTS = [
    (0, "Elena Vasquez", "Operations Director", "elena.v@example.test"),
    (0, "Tomas Reinholt", "Procurement Lead", "t.reinholt@example.test"),
    (1, "Mira Castellan", "Managing Partner", "mira@example.test"),
    (2, "Dev Raman", "IT Manager", "dev.raman@example.test"),
    (2, "Lucy Adeyemi", "Practice Administrator", "lucy.a@example.test"),
    (3, "Hugo Lindqvist", "Head of Supply", "hugo.l@example.test"),
    (4, "Nadia Petrov", "CTO", "nadia.p@example.test"),
    (5, "Owen Brackley", "Claims Manager", "owen.b@example.test"),
]

# name, account index, stage, amount, close date (or None), rep
OPPS = [
    ("Fleet routing pilot", 0, "Negotiation", "84000", "2027-01-29", "Priya Anand"),
    ("Office relocation design", 1, "Proposal", "36500", "2027-02-12", "Marco Diaz"),
    ("Patient portal rollout", 2, "Qualification", "120000", None, "Priya Anand"),
    ("Cold chain sensors", 3, "Prospecting", "22000", None, "Sam Okafor"),
    ("Analytics platform seats", 4, "Closed Won", "58000", "2026-11-20", "Marco Diaz"),
    ("Claims triage automation", 5, "Proposal", "67500", "2027-03-05", "Sam Okafor"),
    ("Warehouse scheduling add-on", 0, "Closed Lost", "15000", "2026-10-02", "Priya Anand"),
]

# subject, type, related (opp index or account index: 'o' or 'a'), due date, done
ACTIVITIES = [
    ("Send revised pilot pricing", "Email", ("o", 0), "2026-12-01", "No"),
    ("Walk through design brief", "Meeting", ("o", 1), "2026-11-28", "Yes"),
    ("Discovery call with IT", "Call", ("o", 2), "2026-12-10", "No"),
    ("Confirm sensor vendor list", "Task", ("o", 3), "2026-12-18", "No"),
    ("Renewal check-in", "Call", ("a", 4), "2027-01-15", "No"),
    ("Claims data security review", "Meeting", ("o", 5), "2026-12-07", "No"),
    ("Thank-you note after signing", "Email", ("o", 4), "2026-11-22", "Yes"),
    ("Quarterly review with Tidewell", "Meeting", ("a", 3), "2026-12-15", "No"),
]


def seed(store):
    if any(r["kind"] == "account" for r in store.records()):
        return False
    accounts = [store.create("account", {"name": n, "industry": ind, "rep": rep, "city": city, "phone": ph}, "seed")["id"]
                for n, ind, rep, city, ph in ACCOUNTS]
    for ai, name, title, email in CONTACTS:
        store.create("contact", {"name": name, "title": title, "email": email, "account": accounts[ai],
                                 "phone": ""}, "seed")
    opps = []
    for name, ai, stage, amount, close, rep in OPPS:
        opp = store.create("opportunity", {"name": name, "account": accounts[ai], "stage": stage, "amount": amount,
                                           "close_date": close or "", "rep": rep}, "seed")["id"]
        opps.append(opp)
    # an assistant's draft: origin inferred, so it stays proposed until a person approves it
    store.write(opps[2], {"close_date": "2027-02-26"}, "seed", origin="inferred",
                source="crm-assistant-draft (from call notes)")
    for subject, typ, (where, idx), due, done in ACTIVITIES:
        related = opps[idx] if where == "o" else accounts[idx]
        store.create("activity", {"subject": subject, "activity_type": typ, "related": related, "due_date": due,
                                  "done": done, "rep": ""}, "seed")
    return True


if __name__ == "__main__":
    import sys
    store = Store(sys.argv[1] if len(sys.argv) > 1 else "crm.sqlite")
    print("seeded" if seed(store) else "already has data")
