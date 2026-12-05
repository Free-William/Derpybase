#!/usr/bin/env python3
"""Load a control-library CSV (compliance team's spreadsheet export) into the pack as control_load.csv.

Usage: python3 pack/load_controls.py [path/to/controls.csv] [--dry-run]

- Controls already in the store (rows.csv, manual_entries.csv, control_load.csv) are never re-created. A file row that
  differs from the stored value is reported as a conflict for a person to decide; the stored value is kept.
- Duplicate identical rows inside the file are loaded once.
- Rows that can't be loaded are reported with a plain reason (rejected list). Nothing is guessed.
- Writes out/control_load_report.txt and appends new control batches to pack/control_load.csv (rows.csv format).
"""
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import rowapp  # noqa: E402

DEFAULT_CSV = os.path.join(HERE, "import", "control_library_batch1.csv")
LOAD_FILE = os.path.join(HERE, "control_load.csv")
REPORT = os.path.join(HERE, "..", "out", "control_load_report.txt")
COMPARED = [("control_name", "name"), ("owner_email", "owner"), ("frequency", "frequency"),
            ("control_type", "control_type"), ("framework_ref", "framework_ref"), ("last_tested", "last_tested"),
            ("status", "status")]
STATUSES = {"Draft", "Active", "Retired"}


def norm_date(v):
    v = v.strip()
    if not v:
        return "", None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return v, None
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", v)
    if m:   # DD/MM/YYYY, the spreadsheet's local format
        d, mo, y = map(int, m.groups())
        try:
            return dt.date(y, mo, d).isoformat(), None
        except ValueError:
            pass
    return None, "last_tested %r is not a date" % v


def validate(row, dic):
    """Return (clean dict, reasons). clean is None when the row is rejected."""
    reasons = []
    cid = row["control_id"].strip()
    if not re.fullmatch(r"[A-Z]{2,3}-\d{2}", cid):
        reasons.append("control_id %r is not in the form XX-99" % cid)
    if not row["control_name"].strip():
        reasons.append("control_name is blank")
    owner = row["owner_email"].strip()
    if not owner:
        reasons.append("owner_email is blank; a control needs an owner")
    fw = row["framework_ref"].strip()
    if fw not in dic["framework_ref"]:
        reasons.append("framework_ref %r is not set up in the dictionary" % fw)
    freq = {f.lower(): f for f in dic["frequency"]}.get(row["frequency"].strip().lower())
    if not freq:
        reasons.append("frequency %r is not a known frequency (%s)" % (row["frequency"].strip(),
                                                                       "|".join(dic["frequency"])))
    ctype = row["control_type"].strip()
    if ctype not in dic["control_type"]:
        reasons.append("control_type %r is not known" % ctype)
    status = row["status"].strip() or "Draft"
    if status not in STATUSES:
        reasons.append("status %r is not Draft, Active or Retired" % status)
    tested, err = norm_date(row["last_tested"])
    if err:
        reasons.append(err)
    if reasons:
        return None, reasons
    return {"control_id": cid, "name": row["control_name"].strip(), "owner": owner, "frequency": freq,
            "control_type": ctype, "framework_ref": fw, "last_tested": tested, "status": status}, []


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    src = args[0] if args else DEFAULT_CSV
    conn, data = rowapp.build(HERE)
    ents, _inc, _out = rowapp.state(conn)
    dic = {d["attr"]: d for d in data["dictionary"]}
    allowed = {"framework_ref": set(dic["framework_ref"]["allowed"].split("|")),
               "frequency": dic["frequency"]["allowed"].split("|"),
               "control_type": dic["control_type"]["allowed"].split("|")}
    with open(src, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    latest = max(r["learned_at"].rstrip("Z") for r in data["store"])
    base = max(latest, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M"))
    base = (dt.datetime.fromisoformat(base) + dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M")
    stamp = base.replace("-", "").replace(":", "").replace("T", "")
    loaded, same, conflicts, rejected, dups, seen = [], [], [], [], [], {}
    tick = 0   # every batch gets its own recorded minute, in order, so the store never sees a backdated write
    out_rows = []
    for n, row in enumerate(rows, start=2):   # line numbers as the spreadsheet shows them
        cid_raw = row.get("control_id", "").strip()
        key = tuple(v.strip() for v in row.values())
        if cid_raw in seen:
            first_line, first_key = seen[cid_raw]
            if first_key == key:
                dups.append((n, cid_raw))
            else:
                rejected.append((n, cid_raw, "conflicting second row for %s (first row is line %d)" % (cid_raw, first_line)))
            continue
        seen[cid_raw] = (n, key)
        clean, reasons = validate(row, {"framework_ref": allowed["framework_ref"],
                                        "frequency": allowed["frequency"], "control_type": allowed["control_type"]})
        if reasons:
            rejected.append((n, cid_raw, "; ".join(reasons)))
            continue
        eid = "control:" + clean["control_id"]
        if eid in ents:
            stored = ents[eid]
            diffs = []
            for csv_col, attr in COMPARED:
                want = clean[{"control_name": "name", "owner_email": "owner"}.get(csv_col, csv_col)] \
                    if csv_col not in ("last_tested",) else clean["last_tested"]
                have = stored.get(attr, "")
                if str(have) != str(want) and not (csv_col == "last_tested" and want == ""):
                    diffs.append("%s: stored %r, file %r (control library CSV line %d)" % (
                        attr, have, want, n))
            if diffs:
                conflicts.append((clean["control_id"], diffs))
            else:
                same.append(clean["control_id"])
            continue
        # new control: first row in Draft (the rules need an owner and description before Active), then the status
        steps = ["Draft"] + (["Active"] if clean["status"] in ("Active", "Retired") else []) + \
                (["Retired"] if clean["status"] == "Retired" else [])
        for i, st in enumerate(steps):
            batch = "load-%s-%s-%d" % (stamp, clean["control_id"], i)
            learned = (dt.datetime.fromisoformat(base) + dt.timedelta(minutes=tick)).strftime("%Y-%m-%dT%H:%M")
            tick += 1
            src_name = "control library CSV line %d" % n
            if i == 0:
                facts = [("kind", "control"), ("name", clean["name"]), ("description", clean["name"]),
                         ("control_type", clean["control_type"]), ("frequency", clean["frequency"]),
                         ("owner", clean["owner"]), ("framework_ref", clean["framework_ref"]),
                         ("last_tested", clean["last_tested"]), ("status", "Draft")]
            else:
                facts = [("status", st)]
            for a, v in facts:
                if v == "":
                    continue
                out_rows.append([batch, learned, eid, a, v, src_name, "supplied", ""])
        loaded.append(clean["control_id"])
    # dedupe conflicts, report
    report = []
    report.append("Control library load: %s (%s)" % (os.path.relpath(src), stamp))
    report.append("Loaded (%d): %s" % (len(loaded), ", ".join(loaded) or "none"))
    report.append("Already in the tool, unchanged (%d): %s" % (len(same), ", ".join(same) or "none"))
    report.append("Duplicate rows in the file, loaded once (%d): %s" % (
        len(dups), ", ".join("line %d (%s)" % (n, c) for n, c in dups) or "none"))
    report.append("Conflicts for a person to decide (%d):" % len(conflicts))
    for cid, diffs in conflicts:
        report.append("  control:%s" % cid)
        report.extend("    - " + d for d in diffs)
    report.append("Rejected rows (%d):" % len(rejected))
    for n, cid, why in rejected:
        report.append("  line %d %s: %s" % (n, cid or "(no id)", why))
    text = "\n".join(report) + "\n"
    print(text, end="")
    if dry:
        return
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(text)
    new = not os.path.exists(LOAD_FILE)
    with open(LOAD_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
        w.writerows(out_rows)


if __name__ == "__main__":
    main()
