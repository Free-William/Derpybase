"""rowmerge: 3-way key-and-field CSV merge, duplicate-header hold, and dual record digests.

Reopens pruned forks G3 (comparing and merging by meaning: rows by key, fields by name),
AG05 (key-aware merges without reorder conflicts), CXB07/CXD09 (preserve duplicate CSV
headers instead of silent DictReader drop), and CXB09/CXD13 (secondary parsed-record
digest beside the exact byte seal to diagnose LF/CRLF transport drift while respecting
CXB16 quoted embedded newlines and CXD05 immutable byte seals).

Usage:
  python rowmerge.py merge BASE.csv OURS.csv THEIRS.csv [--key COL[,COL]]
                     [--out MERGED.csv] [--holds-out HOLDS.csv]
                     [--mode strict|superposition] [--md]
  python rowmerge.py --git-driver %O %A %B [--key COL[,COL]] [--mode strict|superposition]
  python rowmerge.py digest FILE.csv
  python rowmerge.py compare-digest A.csv B.csv

Git custom merge driver (opt-in, local):
  git config merge.rows.name "DERPYBase key+field CSV merge"
  git config merge.rows.driver "python modules/pruned/tries/rowmerge.py --git-driver %O %A %B"
  echo "*.csv merge=rows" >> .git/info/attributes

Rules and conflict kinds live in tries/rowmerge_rules.csv.
Stdlib only. Exit 0 on clean merge / equal digest, 1 on holds / content difference, 2 on usage error.
"""
import csv
import hashlib
import io
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_CSV = os.path.join(HERE, "rowmerge_rules.csv")
HOLDS_COLS = ["conflict_id", "kind", "row_key", "column", "base_value", "ours_value", "theirs_value", "reason"]


def load_rules(path=RULES_CSV):
    modes, conflicts, digests = {}, {}, {}
    with open(path, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            k, key, val, note = r["kind"].strip(), r["key"].strip(), r["value"].strip(), r["note"].strip()
            if k == "mode":
                modes[key] = (val, note)
            elif k == "conflict":
                conflicts[key] = (val, note)
            elif k == "digest":
                digests[key] = (val, note)
    return {"modes": modes, "conflicts": conflicts, "digests": digests}


def read_positional(text):
    """Parse CSV preserving duplicate headings by (ordinal, header) without silent DictReader loss."""
    if not text or not text.strip():
        return [], [], []
    reader = csv.reader(io.StringIO(text, newline=""))
    cols = next(reader, [])
    dups = sorted(c for c, n in Counter(cols).items() if n > 1)
    records = []
    for raw in reader:
        if len(raw) < len(cols):
            raw = raw + [""] * (len(cols) - len(raw))
        elif len(raw) > len(cols):
            # Preserve overflow cells positionally rather than dropping them
            extra_cols = [f"__extra_{i}" for i in range(len(cols), len(raw))]
            records.append([(idx, name, val) for idx, (name, val) in enumerate(zip(cols + extra_cols, raw))])
            continue
        records.append([(idx, name, val) for idx, (name, val) in enumerate(zip(cols, raw))])
    return cols, records, dups


def read_table(text):
    """Parse CSV into (cols, dict_rows, dup_headers). Returns empty rows if duplicate headers exist."""
    cols, rows, dups, _ = read_table_checked(text)
    return cols, rows, dups


def read_table_checked(text):
    """Parse CSV into (cols, dict_rows, dup_headers, width_issues) without silent overflow/short normalization."""
    if not text or not text.strip():
        return [], [], [], []
    reader = csv.reader(io.StringIO(text, newline=""))
    cols = next(reader, [])
    dups = sorted(c for c, n in Counter(cols).items() if n > 1)
    width_issues = []
    rows = []
    for rec_num, raw in enumerate(reader, start=1):
        if len(raw) != len(cols):
            width_issues.append((rec_num, len(raw), len(cols), list(raw)))
            continue
        if not dups:
            rows.append(dict(zip(cols, raw)))
    if dups or width_issues:
        return cols, [], dups, width_issues
    return cols, rows, [], []


def _hash_records(cols, records, sort_rows=False):
    h = hashlib.sha256()
    h.update(f"C:{len(cols)}\0".encode("utf-8"))
    for c in cols:
        b = c.encode("utf-8")
        h.update(f"{len(b)}:".encode("ascii") + b + b"\0")
    rows_norm = []
    for rec in records:
        vals = [val for _, _, val in rec]
        rows_norm.append(vals)
    if sort_rows:
        rows_norm.sort()
    h.update(f"R:{len(rows_norm)}\0".encode("utf-8"))
    for vals in rows_norm:
        h.update(f"F:{len(vals)}\0".encode("utf-8"))
        for v in vals:
            b = v.encode("utf-8")
            h.update(f"{len(b)}:".encode("ascii") + b + b"\0")
    return h.hexdigest()


def digest_bytes(raw_bytes):
    """Compute exact byte SHA-256 beside parsed-record and order-insensitive record SHA-256."""
    byte_sha = hashlib.sha256(raw_bytes).hexdigest()
    # Decode with universal-newline preservation inside quoted fields: split only unquoted line breaks via csv.reader
    text = raw_bytes.decode("utf-8")
    cols, records, dups = read_positional(text)
    rec_sha = _hash_records(cols, records, sort_rows=False)
    set_sha = _hash_records(cols, records, sort_rows=True)
    return {
        "byte_sha256": byte_sha,
        "record_sha256": rec_sha,
        "record_set_sha256": set_sha,
        "columns": len(cols),
        "rows": len(records),
        "duplicate_headers": dups,
    }


def compare_digests(raw_a, raw_b):
    da = digest_bytes(raw_a)
    db = digest_bytes(raw_b)
    if da["byte_sha256"] == db["byte_sha256"]:
        status = "identical-bytes"
    elif da["record_sha256"] == db["record_sha256"]:
        status = "transport-drift-only"
    elif da["record_set_sha256"] == db["record_set_sha256"]:
        status = "reordered-same-records"
    else:
        status = "content-changed"
    return {"status": status, "left": da, "right": db}


def _row_key(row, key_cols):
    return tuple(row.get(k, "") for k in key_cols)


def _pick_key(base_c, base_r, ours_c, ours_r, theirs_c, theirs_r, asked):
    if asked:
        key = [k.strip() for k in asked.split(",") if k.strip()]
        for side, cols in (("base", base_c), ("ours", ours_c), ("theirs", theirs_c)):
            if cols:
                missing = [k for k in key if k not in cols]
                if missing:
                    return None, f"key column(s) {', '.join(missing)} missing from {side}"
        return key, None
    non_empty_cols = [c for c in (base_c, ours_c, theirs_c) if c]
    if not non_empty_cols:
        return [], None
    common = [c for c in non_empty_cols[0] if all(c in cs for cs in non_empty_cols[1:])]
    if not common:
        return None, "no shared column across base, ours and theirs"
    cand = common[0]
    for rows in (base_r, ours_r, theirs_r):
        if len({r.get(cand, "") for r in rows}) != len(rows):
            return None, f"first column {cand!r} has duplicate values; pass --key"
    return [cand], None


def _format_csv_record(cells):
    """Serialize one parsed CSV record with standard quoting so embedded commas/quotes/newlines stay faithful."""
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\r\n").writerow(cells)
    return buf.getvalue()[:-2]  # Strip only the writer's terminator after it has quoted CR and LF.


def _index_rows(rows, key_cols):
    idx = {}
    dups = []
    for r in rows:
        k = _row_key(r, key_cols)
        if k in idx:
            dups.append(",".join(k))
        else:
            idx[k] = r
    return idx, sorted(set(dups))


def merge_tables(base_text, ours_text, theirs_text, key=None, rules=None):
    """Perform a 3-way key-and-field CSV merge. Returns dict with cols, rows, holds, stats."""
    rules = rules or load_rules()
    holds = []

    def add_hold(kind, row_key, col, bv, ov, tv, reason=None):
        note = reason or (rules["conflicts"].get(kind, ("hold", kind))[1])
        holds.append({
            "conflict_id": f"H{len(holds) + 1:03d}",
            "kind": kind,
            "row_key": row_key,
            "column": col,
            "base_value": bv,
            "ours_value": ov,
            "theirs_value": tv,
            "reason": note,
        })

    base_c, base_r, base_dups, base_widths = read_table_checked(base_text)
    ours_c, ours_r, ours_dups, ours_widths = read_table_checked(ours_text)
    theirs_c, theirs_r, theirs_dups, theirs_widths = read_table_checked(theirs_text)

    for side, dups in (("base", base_dups), ("ours", ours_dups), ("theirs", theirs_dups)):
        for d in dups:
            add_hold("duplicate-header", "", d, side if side == "base" else "",
                     side if side == "ours" else "", side if side == "theirs" else "",
                     f"duplicate column header {d!r} in {side}; DictReader would silently drop one column")

    for side, widths in (("base", base_widths), ("ours", ours_widths), ("theirs", theirs_widths)):
        for rec_num, actual, expected, raw in widths:
            raw_repr = _format_csv_record(raw)
            add_hold("row-width-mismatch", f"{side}:record#{rec_num}", f"width:{actual}!=header:{expected}",
                     raw_repr if side == "base" else "",
                     raw_repr if side == "ours" else "",
                     raw_repr if side == "theirs" else "",
                     f"{side} record {rec_num} has {actual} cell(s) vs {expected} header column(s); refusing silent drop or padding")

    if holds:
        return {"ok": False, "key": None, "cols": ours_c or base_c, "rows": [], "holds": holds,
                "stats": {"added": 0, "removed": 0, "cell_merges": 0, "convergent": 0, "holds": len(holds)}}

    key_cols, key_err = _pick_key(base_c, base_r, ours_c, ours_r, theirs_c, theirs_r, key)
    if key_err:
        add_hold("no-unique-key", "", key or "", "", "", "", key_err)
        return {"ok": False, "key": None, "cols": ours_c or base_c, "rows": [], "holds": holds,
                "stats": {"added": 0, "removed": 0, "cell_merges": 0, "convergent": 0, "holds": len(holds)}}

    b_idx, b_kdups = _index_rows(base_r, key_cols)
    o_idx, o_kdups = _index_rows(ours_r, key_cols)
    t_idx, t_kdups = _index_rows(theirs_r, key_cols)
    for side, kdups in (("base", b_kdups), ("ours", o_kdups), ("theirs", t_kdups)):
        for kd in kdups:
            add_hold("duplicate-key", kd, ",".join(key_cols), "", "", "", f"duplicate key {kd!r} in {side}")

    if holds:
        return {"ok": False, "key": key_cols, "cols": ours_c or base_c, "rows": [], "holds": holds,
                "stats": {"added": 0, "removed": 0, "cell_merges": 0, "convergent": 0, "holds": len(holds)}}

    # 3-way column set merge
    b_set, o_set, t_set = set(base_c), set(ours_c), set(theirs_c)
    ours_dropped = b_set - o_set
    theirs_dropped = b_set - t_set
    ours_added_c = [c for c in ours_c if c not in b_set]
    theirs_added_c = [c for c in theirs_c if c not in b_set and c not in o_set]

    # Check if either side modified any value in a column dropped by the other side
    for col in sorted(ours_dropped):
        if col in t_set:
            changed_by_theirs = any(
                t_idx[k].get(col, "") != b_idx[k].get(col, "")
                for k in (set(b_idx) & set(t_idx))
            ) or any(t_idx[k].get(col, "") != "" for k in (set(t_idx) - set(b_idx)))
            if changed_by_theirs:
                add_hold("column-modify-delete", "", col, "present", "<dropped>", "modified",
                         f"ours dropped column {col!r} while theirs modified values in it")
    for col in sorted(theirs_dropped):
        if col in o_set:
            changed_by_ours = any(
                o_idx[k].get(col, "") != b_idx[k].get(col, "")
                for k in (set(b_idx) & set(o_idx))
            ) or any(o_idx[k].get(col, "") != "" for k in (set(o_idx) - set(b_idx)))
            if changed_by_ours:
                add_hold("column-modify-delete", "", col, "present", "modified", "<dropped>",
                         f"theirs dropped column {col!r} while ours modified values in it")

    merged_cols = []
    # Keep ours order for surviving/ours-added columns, drop columns cleanly deleted by theirs
    held_cols = {h["column"] for h in holds if h["kind"] == "column-modify-delete"}
    for c in ours_c:
        if c in theirs_dropped and c not in held_cols:
            continue
        merged_cols.append(c)
    for c in theirs_added_c:
        if c not in merged_cols:
            merged_cols.append(c)
    for c in sorted(held_cols):
        if c not in merged_cols:
            merged_cols.append(c)

    # Row order: preserve ours order for surviving rows, then append rows newly added by theirs in theirs order
    ordered_keys = []
    seen_keys = set()
    for r in ours_r:
        k = _row_key(r, key_cols)
        if k not in seen_keys:
            ordered_keys.append(k)
            seen_keys.add(k)
    for r in theirs_r:
        k = _row_key(r, key_cols)
        if k not in seen_keys:
            ordered_keys.append(k)
            seen_keys.add(k)
    for r in base_r:
        k = _row_key(r, key_cols)
        if k not in seen_keys:
            ordered_keys.append(k)
            seen_keys.add(k)

    merged_rows = []
    stats = {"added": 0, "removed": 0, "cell_merges": 0, "convergent": 0, "holds": 0}

    def row_changed(ref, cur):
        shared_cols = [c for c in merged_cols if c in ref or c in cur]
        return any(ref.get(c, "") != cur.get(c, "") for c in shared_cols)

    for k in ordered_keys:
        k_str = ",".join(k)
        in_b, in_o, in_t = k in b_idx, k in o_idx, k in t_idx

        if in_b and not in_o and not in_t:
            stats["removed"] += 1
            continue

        if in_b and not in_o and in_t:
            if not row_changed(b_idx[k], t_idx[k]):
                stats["removed"] += 1
                continue
            add_hold("modify-delete-conflict", k_str, "", "<present>", "<deleted>", "<modified>",
                     f"ours deleted row {k_str!r} while theirs modified it")
            merged_rows.append({c: b_idx[k].get(c, "") for c in merged_cols})
            continue

        if in_b and in_o and not in_t:
            if not row_changed(b_idx[k], o_idx[k]):
                stats["removed"] += 1
                continue
            add_hold("modify-delete-conflict", k_str, "", "<present>", "<modified>", "<deleted>",
                     f"theirs deleted row {k_str!r} while ours modified it")
            merged_rows.append({c: b_idx[k].get(c, "") for c in merged_cols})
            continue

        if not in_b and in_o and not in_t:
            stats["added"] += 1
            merged_rows.append({c: o_idx[k].get(c, "") for c in merged_cols})
            continue

        if not in_b and not in_o and in_t:
            stats["added"] += 1
            merged_rows.append({c: t_idx[k].get(c, "") for c in merged_cols})
            continue

        if not in_b and in_o and in_t:
            row_out = {}
            same_all = True
            for c in merged_cols:
                ov, tv = o_idx[k].get(c, ""), t_idx[k].get(c, "")
                if ov == tv:
                    row_out[c] = ov
                else:
                    same_all = False
                    add_hold("add-add-conflict", k_str, c, "", ov, tv,
                             f"both branches added key {k_str!r} with different values for {c!r}")
                    row_out[c] = ov
            stats["added"] += 1
            if same_all:
                stats["convergent"] += 1
            merged_rows.append(row_out)
            continue

        # Present in base, ours, and theirs -> 3-way cell-by-cell merge
        row_out = {}
        b_row, o_row, t_row = b_idx[k], o_idx[k], t_idx[k]
        for c in merged_cols:
            bv = b_row.get(c, "")
            ov = o_row.get(c, "")
            tv = t_row.get(c, "")
            if ov == tv:
                row_out[c] = ov
                if ov != bv:
                    stats["convergent"] += 1
            elif ov == bv:
                row_out[c] = tv
                stats["cell_merges"] += 1
            elif tv == bv:
                row_out[c] = ov
                stats["cell_merges"] += 1
            else:
                add_hold("cell-conflict", k_str, c, bv, ov, tv,
                         f"both branches changed {k_str}.{c} differently")
                row_out[c] = bv  # hold at base in superposition mode so table stays valid
        merged_rows.append(row_out)

    stats["holds"] = len(holds)
    return {
        "ok": len(holds) == 0,
        "key": key_cols,
        "cols": merged_cols,
        "rows": merged_rows,
        "holds": holds,
        "stats": stats,
    }


def format_csv(cols, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
    return buf.getvalue()


def write_holds(path, holds):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HOLDS_COLS, lineterminator="\n")
        w.writeheader()
        for h in holds:
            w.writerow(h)


def render_summary(res, md=False):
    st = res["stats"]
    kname = ",".join(res["key"]) if res["key"] else "(unresolved)"
    head = (f"clean merge: {st['cell_merges']} cell merge(s), {st['convergent']} convergent, "
            f"{st['added']} added, {st['removed']} removed, 0 holds (key: {kname})")
    if not res["ok"]:
        head = (f"HELD ({st['holds']} conflict(s)): {st['cell_merges']} cell merge(s), "
                f"{st['added']} added, {st['removed']} removed (key: {kname})")
    lines = [f"**{head}**" if md else head]
    b = "- " if md else "  "
    for h in res["holds"]:
        loc = f"{h['row_key']}.{h['column']}" if h["row_key"] and h["column"] else (h["row_key"] or h["column"] or "-")
        lines.append(f"{b}{h['conflict_id']} [{h['kind']}] {loc}: base={h['base_value']!r} "
                     f"ours={h['ours_value']!r} theirs={h['theirs_value']!r} ({h['reason']})")
    return "\n".join(lines)


def _read_file(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd = argv[0]

    if cmd == "digest" and len(argv) == 2:
        with open(argv[1], "rb") as fh:
            d = digest_bytes(fh.read())
        print(f"byte_sha256={d['byte_sha256']} record_sha256={d['record_sha256']} "
              f"record_set_sha256={d['record_set_sha256']} cols={d['columns']} rows={d['rows']}")
        if d["duplicate_headers"]:
            print(f"warning: duplicate headers: {', '.join(d['duplicate_headers'])}")
        return 0

    if cmd == "compare-digest" and len(argv) == 3:
        with open(argv[1], "rb") as fh:
            ra = fh.read()
        with open(argv[2], "rb") as fh:
            rb = fh.read()
        cmp = compare_digests(ra, rb)
        print(f"status={cmp['status']} left_byte={cmp['left']['byte_sha256'][:12]} "
              f"right_byte={cmp['right']['byte_sha256'][:12]} "
              f"left_rec={cmp['left']['record_sha256'][:12]} right_rec={cmp['right']['record_sha256'][:12]}")
        return 0 if cmp["status"] in ("identical-bytes", "transport-drift-only", "reordered-same-records") else 1

    if cmd in ("merge", "--git-driver"):
        git_mode = cmd == "--git-driver"
        rest = argv[1:]
        key, out_path, holds_path, mode, md = None, None, None, "strict", False
        pos = []
        i = 0
        while i < len(rest):
            a = rest[i]
            if a == "--key" and i + 1 < len(rest):
                key = rest[i + 1]; i += 2
            elif a == "--out" and i + 1 < len(rest):
                out_path = rest[i + 1]; i += 2
            elif a == "--holds-out" and i + 1 < len(rest):
                holds_path = rest[i + 1]; i += 2
            elif a == "--mode" and i + 1 < len(rest):
                mode = rest[i + 1]; i += 2
            elif a == "--md":
                md = True; i += 1
            elif a.startswith("--"):
                print(__doc__)
                return 2
            else:
                pos.append(a); i += 1
        if len(pos) != 3 or mode not in ("strict", "superposition"):
            print(__doc__)
            return 2
        base_p, ours_p, theirs_p = pos
        if git_mode and not out_path:
            out_path = ours_p
        if git_mode and mode == "superposition" and not holds_path:
            holds_path = ours_p + ".holds.csv"

        res = merge_tables(_read_file(base_p), _read_file(ours_p), _read_file(theirs_p), key=key)
        if holds_path and res["holds"]:
            write_holds(holds_path, res["holds"])
        structural = {"duplicate-header", "row-width-mismatch", "no-unique-key", "duplicate-key"}
        has_structural = any(h["kind"] in structural for h in res["holds"])
        if res["ok"] or (mode == "superposition" and not has_structural):
            if out_path and res["cols"]:
                with open(out_path, "w", encoding="utf-8", newline="") as fh:
                    fh.write(format_csv(res["cols"], res["rows"]))
        print(render_summary(res, md=md))
        return 0 if res["ok"] else 1

    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
