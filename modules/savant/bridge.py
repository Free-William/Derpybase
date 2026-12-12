# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Hand the savant's proposals to bi-improve's fill step (EXPERIMENT). Nothing in bi-improve changes: the savant is
one more origin, like 'fill' or 'rules', and its rows go through the same type checks, review and approval.

  python bridge.py tableau FILE.tds SAVANT.csv OUT_DIR

reads the Tableau data source with bi-improve (OUT_DIR/rows.csv, issues.md, review.md, fill.csv), maps every savant
proposal for column:TABLE.COLUMN onto the Tableau field that reads that column, writes OUT_DIR/savant-fill.csv and
appends it to rows.csv as proposals with origin 'savant'. Then the usual commands apply:

  python ../bi-improve/improve.py approve-all OUT_DIR/rows.csv --origin savant      (captions, descriptions, pane)
  python ../bi-improve/improve.py write FILE.tds OUT_DIR/rows.csv OUT_DIR/written

Refused here, with the reason: any savant row that isn't 'proposed' (the savant never approves anything), any
attribute bi-improve can't write, and a proposal where the field already has a value, the team's or another
origin's proposal (the savant only fills gaps).
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bi-improve"))
sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
import improve  # noqa: E402
import blend  # noqa: E402

MAPPED = ("caption", "folder", "hidden", "description")


def to_fill(savant_rows, bi_rows):
    """(fill rows, refused reasons). A field is found by the column it reads (its _exists note, 'table.column')."""
    reads = {}
    for r in bi_rows:
        if r["attr"] == "_exists" and r["value"] == "column" and r["note"]:
            reads[r["note"]] = r["subject"]
    cur = blend.current(bi_rows)
    fill, refused = [], []
    for r in savant_rows:
        if r.get("status") != "proposed" or r.get("origin") != "savant":
            refused.append("%s %s: only savant proposals are taken (status %r, origin %r)"
                           % (r["subject"], r["attr"], r.get("status"), r.get("origin")))
            continue
        if not r["subject"].startswith("column:") or r["attr"] not in MAPPED:
            continue
        col = r["subject"].split(":", 1)[1]
        field = reads.get(col)
        if not field:
            continue
        have = cur.get(field, {}).get(r["attr"]) or {}
        if have.get("value") not in (None, ""):
            who = "the team's own value" if have.get("origin") == "tableau" else "a %s proposal" % have.get("origin")
            refused.append("%s %s: %s is there already (%r); the savant only fills gaps"
                           % (field, r["attr"], who, have.get("value")))
            continue
        fill.append({"subject": field, "attr": r["attr"], "value": r["value"], "caption_now": "", "reads": col,
                     "note": "savant: " + r["note"]})
    return fill, refused


def tableau(src, savant_csv, out_dir):
    res = improve.run(src, out_dir)
    rows_path = os.path.join(out_dir, "rows.csv")
    with open(savant_csv, newline="", encoding="utf-8") as f:
        srows = list(csv.DictReader(f))
    fill, refused = to_fill(srows, blend.read_rows(rows_path))
    fpath = os.path.join(out_dir, "savant-fill.csv")
    with open(fpath, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=improve.FILL_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(fill)
    new, skipped = improve.accept(fpath, rows_path, who="savant")
    return {"fields": len(res["inventory"]["fields"]), "proposed": len(new), "refused": refused, "skipped": skipped}


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "tableau":
        sys.exit(__doc__)
    out = tableau(sys.argv[2], sys.argv[3], sys.argv[4])
    print("%d fields read; %d savant proposals appended; %d refused; %d skipped by bi-improve's checks"
          % (out["fields"], out["proposed"], len(out["refused"]), len(out["skipped"])))
    for x in out["refused"] + out["skipped"]:
        print("  " + x)
