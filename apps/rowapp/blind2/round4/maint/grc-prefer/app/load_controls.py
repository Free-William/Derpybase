"""T1: load the control library from the compliance spreadsheet (pack/control_library.csv).

Usage: python3 load_controls.py [csv] [existing.json]
  existing.json maps a control ref to {"frequency": ..., "owner": ...} for controls already in the tool.
Prints JSON: created, unchanged, conflicts (for a person to decide), duplicates, rejected (with a plain reason).
Nothing is written to the store here; the caller stages the created rows through the gate.
"""
import csv
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Framework references the tool knows. NIST-CSF-RC.RP.9 is not set up yet, so its row is rejected.
KNOWN_FRAMEWORKS = {"ISO27001-A.5.18", "ISO27001-A.5.16", "ISO27001-A.8.2", "ISO27001-A.8.32", "ISO27001-A.8.13",
                    "ISO27001-A.8.8", "SOX-FIN-04", "SOX-FIN-07", "GDPR-ART5-1E"}
# Frequencies the control library uses. "Continuous" is not one of them, so those rows are rejected.
FREQUENCIES = ["Daily", "Weekly", "Monthly", "Quarterly", "Semi-annual", "Annual"]
TYPES = {"Preventive", "Detective", "Corrective"}


def norm_date(s):
    s = (s or "").strip()
    if not s:
        return ""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def check(row):
    """Return (clean_row, reason). A reason means the row is rejected."""
    cid = row["control_id"].strip()
    if not cid:
        return None, "control_id is blank"
    if not row["owner_email"].strip():
        return None, "owner_email is blank: every control needs an owner"
    if row["framework_ref"].strip() not in KNOWN_FRAMEWORKS:
        return None, "framework reference '%s' is not set up in the tool" % row["framework_ref"].strip()
    freq = {f.lower(): f for f in FREQUENCIES}.get(row["frequency"].strip().lower())
    if not freq:
        return None, "frequency '%s' is not a known frequency" % row["frequency"].strip()
    if row["control_type"].strip() not in TYPES:
        return None, "control_type '%s' is not known" % row["control_type"].strip()
    tested = norm_date(row["last_tested"])
    if tested is None:
        return None, "last_tested '%s' is not a recognised date" % row["last_tested"].strip()
    clean = {"ref": cid, "name": row["control_name"].strip(), "framework_ref": row["framework_ref"].strip(),
             "owner": row["owner_email"].strip(), "frequency": freq, "control_type": row["control_type"].strip(),
             "status": row["status"].strip(), "last_tested": tested}
    return clean, None


def load(path, existing):
    out = {"created": [], "unchanged": [], "conflicts": [], "duplicates": [], "rejected": []}
    seen = {}
    with open(path, newline="", encoding="utf-8") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            clean, why = check(row)
            if why:
                out["rejected"].append({"line": n, "control_id": row["control_id"].strip(), "reason": why})
                continue
            ref = clean["ref"]
            if ref in seen:
                out["duplicates"].append(ref if seen[ref] == clean else {"control_id": ref, "reason": "same control id, different values"})
                continue
            seen[ref] = clean
            if ref not in existing:
                out["created"].append(clean)
                continue
            have = existing[ref]
            diffs = {k: {"tool": have.get(k), "file": clean[k]} for k in ("frequency", "owner")
                     if have.get(k) not in (None, "") and have.get(k) != clean[k]}
            if diffs:
                out["conflicts"].append({"control_id": ref, "fields": diffs,
                                         "note": "kept the value in the tool; a person decides"})
            else:
                out["unchanged"].append(ref)
    return out


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "pack", "control_library.csv")
    existing = {}
    if len(sys.argv) > 2:
        with open(sys.argv[2], encoding="utf-8") as f:
            existing = json.load(f)
    print(json.dumps(load(src, existing), indent=1))
