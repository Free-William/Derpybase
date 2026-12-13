# SPDX-License-Identifier: Apache-2.0
"""Shared fill and approval steps for the Tableau and Power BI metadata adapters."""
import csv

import blend


def hidden(v):
    if v in (True, False):
        return v, None
    if str(v).lower() in ("true", "false"):
        return str(v).lower() == "true", None
    return None, "hidden takes true or false, not %r" % v


def accept(fill_path, rows_path, who, writable, check_value):
    """Append what a person or an LLM wrote in fill.csv, as proposed rows. Blank lines, attributes outside the
    writable set and values of the wrong type are skipped and named."""
    new, skipped = [], []
    with open(fill_path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            v = (r.get("value") or "").strip()
            if not v:
                continue
            if r["attr"] not in writable:
                skipped.append("%s %s: not a writable attribute" % (r["subject"], r["attr"]))
                continue
            v, why = check_value(r["attr"], v)
            if why:
                skipped.append("%s %s: %s" % (r["subject"], r["attr"], why))
                continue
            new.append(blend.row(r["subject"], r["attr"], v, who, "proposed", "written in fill.csv"))
    blend.write_rows(new, rows_path, append=True)
    return new, skipped


def approve_all(rows_path, origin, who, kinds, groups):
    """Append a decision for each current proposal of a requested kind and origin."""
    cur = blend.current(blend.read_rows(rows_path))
    new = []
    for s, attrs in cur.items():
        for a, r in attrs.items():
            if r["status"] == "proposed" and (origin is None or r["origin"] == origin) and groups.get(a) in kinds:
                new.append(dict(r, status="approved", origin=who, note="approved by %s" % who, learned_at=blend.now()))
    blend.write_rows(new, rows_path, append=True)
    return new
