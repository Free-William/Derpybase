#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""send_out (DRAFT): data out of the store, into the formats and places a team's other tools already read.

  python send_out.py STORE TARGET [--shape wide|tall|both] [--as-of T] [--approved-only] [--kinds a,b] [--out DIR]

  TARGET                                   writes                                        connector row
  csv:DIR                                  one CSV per table + a W3C CSVW sidecar         csv-stdlib, csvw
                                           (types, meanings, key) per CSV
  jsonl:DIR                                one JSON-lines file per table                  jsonl-stdlib
  parquet:DIR | arrow:DIR                  Parquet / Arrow IPC, meanings in the schema    arrow-pyarrow
  xlsx:FILE                                one sheet per table + a dictionary sheet       xlsx-openpyxl
  sqlite:///FILE                           tables + _derpy_comments (T1 reads it back)    sqlite-stdlib
  postgresql://host/db?schema=S            tables in a schema send_out owns, COMMENT ON   postgres-psql
                                           every column, in one transaction
  singer:FILE | singer:-                   SCHEMA/RECORD/STATE for any Singer target      singer-protocol
                                           (target-snowflake, target-bigquery, ... via Meltano)
  dlt:DESTINATION[?dataset=D]              a dlt pipeline to any dlt destination          dlt
                                           (snowflake, bigquery, databricks, redshift, postgres, duckdb, motherduck,
                                           filesystem/S3 with delta or iceberg, ...); credentials stay in dlt's config

What goes out, and what never goes out quietly:
  wide    one table per entity kind (the part before ':' in an entity id): id + one column per attribute, plus
          derpy_status naming every cell that is proposed or held. A held value is never written as a blank or a zero
          without its flag
  tall    the store itself: every row with both clocks, superseded rows included, plus open holds as rows with
          approval 'held'. Lossless: bring_in reads it back to the same store
  derpy_dictionary goes with both: every key's meaning, type, unit, domain and blank meaning
  --approved-only refuses (and names them) when any selected cell is proposed or held, instead of leaving it out
  --as-of T writes what the store believed at recorded time T (kernel believed())

Every run writes receipt.json: per table its rows, columns, flagged cells and check numbers (row count, non-blank
count per column, sum of every numeric column) computed from the store, and the same numbers read back from the
target after writing. A mismatch fails the run.
"""
import argparse
import csv
import datetime as dt
import decimal
import contextlib
import hashlib
import io
import itertools
import re
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402
import semantic_layer as sl  # noqa: E402  (the open-holds rule; kernel/ is on the path through io_core)

k = ioc.k
ITYPE = ioc.type_map("kernel.to.interchange")
TALL_COLUMNS = [("entity", "string"), ("attr", "string"), ("value", "string"), ("approval", "string"),
                ("origin", "string"), ("source", "string"), ("approved_by", "string"), ("valid_from", "string"),
                ("valid_to", "string"), ("learned_at", "string"), ("superseded_at", "string"), ("hold_code", "string")]
DICT_COLUMNS = [("attr", "string"), ("meaning", "string"), ("type", "string"), ("unit", "string"),
                ("allowed", "string"), ("blank_meaning", "string"), ("approval", "string")]
MARKER = "derpybase send_out: this schema's tables are rewritten on every export; nothing else is touched"
TABLE_MARK = " [derpybase send_out]"
EXACT = decimal.Context(prec=100)     # decimal arithmetic that never rounds a value we send (the default stops at 28 digits)
SAFE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")


class Table:
    def __init__(self, name, columns, rows, key=(), meanings=None, comment="", entity_id=None):
        self.name, self.columns, self.rows, self.key = name, list(columns), rows, list(key)
        self.meanings, self.comment, self.entity_id = meanings or {}, comment, entity_id

    @property
    def names(self):
        return [c for c, _t in self.columns]


def _col_comment(t, c):
    m = t.meanings.get(c) or ""
    return (m + " " + ioc.ENTITY_ID_MARK).strip() if t.entity_id == c else m


# ------------------------------------------------------------------------------------------------ tables from the store

def _rows(conn, as_of):
    if as_of is not None:   # only None is now: "" is not a time, and believed() refuses it (C97-03)
        return [dict(zip(("entity", "attr", "value", "approval", "origin", "valid_from", "valid_to", "learned_at"), r))
                for r in k.believed(conn, as_of)]
    cur = conn.execute("SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at FROM current ORDER BY stmt_id")
    return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]


def _open_holds(conn, as_of):
    # open as the semantic layer defines it, on the kernel's holds table: a carried hold is one hold, not two (NB67)
    # and read at the one cutoff _rows reads at (sl._cutoff, the kernel's _read_time): raw 00:00Z text let a seconds
    # store's 00:00:30Z hold in, and lost a minutes store's 00:00Z hold at 00:00:30Z (C97-03)
    q = ("SELECT entity, attr, value, source, origin, valid_from, valid_to, held_at, code FROM holds h "
         "WHERE entity IS NOT NULL AND " + sl.hold_open("h", "?" if as_of is not None else None))
    cut = sl._cutoff(conn, as_of) if as_of is not None else None
    args = [cut, cut] if as_of is not None else []
    cur = conn.execute(q, args)
    return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]


def _typed(v, itype):
    val, reason = ioc.typed_value(v, itype)
    if reason is not None:
        raise ValueError("%s (%r for %s)" % (reason, v, itype))
    return val


HASH_ID = re.compile(r"^h[0-9a-f]{12}$")
RECORD_ID = "derpy_record_id"


def _source_order(conn):
    """Where each entity and each (entity, attr) first arrived: the intake row it was staged from. Wide tables follow
    it, so an export keeps the columns and rows in the order of the file the team brought in."""
    first_ent, first_attr = {}, {}
    for ent, attr, n in conn.execute("SELECT entity, attr, MIN(row_id) FROM intake GROUP BY entity, attr"):
        first_attr[(ent, attr)] = n
        first_ent[ent] = min(n, first_ent.get(ent, n))
    return first_ent, first_attr


def wide_tables(conn, as_of=None, kinds=None):
    d = ioc.dictionary(conn)
    first_ent, first_attr = _source_order(conn)
    rows = [r for r in _rows(conn, as_of) if not r["entity"].startswith(("term:", "edge:"))]
    holds = _open_holds(conn, as_of)
    by_kind = defaultdict(lambda: defaultdict(dict))
    attrs = defaultdict(list)
    # The kernel keys a waiting proposal by start date. An amended end date is still a proposal.
    def period(row):
        return row["entity"], row["attr"], row["valid_from"] or ""

    proposals = {period(r) for r in rows if r["approval"] == "proposed"}
    waiting = {period(r) for r in rows if r["approval"] == "approved" and period(r) in proposals}
    mixed = defaultdict(set)    # (kind, ident) -> attrs holding both a dated and an undated value
    for r in rows:
        if ":" not in r["entity"]:
            continue
        kind, ident = r["entity"].split(":", 1)
        cell = by_kind[kind][ident]
        if r["approval"] == "proposed" and period(r) in waiting:
            continue
        prev = cell.get(r["attr"])
        if prev is not None:
            was_dated, is_dated = bool(prev["valid_from"] or prev["valid_to"]), bool(r["valid_from"] or r["valid_to"])
            if was_dated != is_dated:
                # C97R2-09 (Antigravity): an undated value silently replaced a dated one. One cell can't hold both:
                # wide keeps the dated one and says so in derpy_status (so --approved-only refuses); tall keeps both
                mixed[(kind, ident)].add(r["attr"])
                if was_dated:
                    continue
            elif is_dated and (prev["valid_from"] or "") > (r["valid_from"] or ""):
                # several valid-time versions of one attribute: wide keeps the latest valid one; tall keeps them all
                continue
        cell[r["attr"]] = r
        if r["attr"] not in attrs[kind]:
            attrs[kind].append(r["attr"])
    held = defaultdict(lambda: defaultdict(list))
    for h in holds:
        if ":" not in h["entity"] or h["entity"].startswith(("term:", "edge:")):
            continue
        kind, ident = h["entity"].split(":", 1)
        by_kind[kind].setdefault(ident, {})
        held[kind][ident].append(h)
        if h["attr"] and h["attr"] not in attrs[kind]:
            attrs[kind].append(h["attr"])
    out = []
    for kind in sorted(by_kind):
        if kinds and kind not in kinds:
            continue
        # a key named after its kind (pharmacy_fill_paid_amt in pharmacy_fill) is written as paid_amt, unless that
        # would collide; the meaning travels with the column either way
        idents = list(by_kind[kind])
        keyless = bool(idents) and all(HASH_ID.match(i) for i in idents)
        idc = RECORD_ID if keyless else "id"
        # C97R2-09 (Antigravity): an attribute named id or derpy_status went out as a second column of that name, and
        # the record's own id overwrote its value; it takes a kind-prefixed name instead
        # PR125-AG-02/03 (Antigravity, Codex): names are compared the way a destination compares them
        # (case-insensitively; casefold is the stricter reading), so 'ID', 'item_Id' or 'plan' beside 'PLAN' no longer
        # make a duplicate column, and the numbered suffixes go on until one is free (a hundred clashes raised KeyError)
        used = {"id", RECORD_ID.casefold(), "derpy_status"}     # both id names stay reserved whichever one this kind uses (PR 142)
        others = defaultdict(set)
        for x in attrs[kind]:
            others[x.casefold()].add(x)
        col_of = {}
        for a in attrs[kind]:
            short = a[len(kind) + 1:] if a.startswith(kind + "_") and len(a) > len(kind) + 1 else a
            for cand in itertools.chain((short, a, "%s_%s" % (kind, a)), ("%s_%s_%d" % (kind, a, n) for n in itertools.count(2))):
                cf = cand.casefold()
                if cf not in used and (cand == a or not (others[cf] - {a})):
                    col_of[a] = cand
                    used.add(cf)
                    break
        far = float("inf")
        attr_at = defaultdict(lambda: far)
        for ident in by_kind[kind]:
            for a in attrs[kind]:
                attr_at[a] = min(attr_at[a], first_attr.get(("%s:%s" % (kind, ident), a), far))
        attrs[kind].sort(key=lambda a: attr_at[a])          # stable: attrs never staged keep store order, at the end
        # records keyed by their content (the source had no key) carry a hash id: it goes last, named for what it is
        values = [(col_of[a], ITYPE.get((d.get(a) or {}).get("type") or "text", ITYPE.fallback)) for a in attrs[kind]]
        cols = (values + [(idc, "string")]) if keyless else ([(idc, "string")] + values)
        cols.append(("derpy_status", "string"))
        tab = []
        for ident in sorted(idents, key=lambda i: (first_ent.get("%s:%s" % (kind, i), far), i)):
            cell = by_kind[kind][ident]
            rec, flags = {idc: ident}, []
            for a in attrs[kind]:
                r = cell.get(a)
                rec[col_of[a]] = _typed(r["value"], ITYPE.get((d.get(a) or {}).get("type") or "text", ITYPE.fallback)) if r else None
                if r and r["approval"] != "approved":
                    flags.append("%s:%s" % (col_of[a], r["approval"]))
                elif r and period(r) in waiting:
                    flags.append("%s:proposal waiting" % col_of[a])
            for a in attrs[kind]:
                if a in mixed.get((kind, ident), ()):
                    flags.append("%s:dated and undated values (this is the dated one; derpy_tall has both)" % col_of[a])
            for h in held[kind].get(ident, []):
                f = "%s:held %s%s" % (col_of.get(h["attr"], h["attr"]), h["code"], " (newer value; stored value kept)" if h["attr"] in cell else "")
                if f not in flags:
                    flags.append(f)
            rec["derpy_status"] = "; ".join(flags) or None
            tab.append(rec)
        meanings = {col_of[a]: (d.get(a) or {}).get("meaning") for a in attrs[kind]}
        meanings[idc] = ("DERPYBase's id for each %s record: the source had no key, so it's made from the record's content "
                         "(entity %s:<id>)" % (kind, kind)) if keyless else \
            "the %s's key, as its source declared it (entity %s:<id>)" % (kind, kind)
        meanings["derpy_status"] = "cells in this row that are proposed or held, with the hold code; blank means every value is approved"
        t = Table(kind, cols, tab, key=[idc], meanings=meanings, comment="%s, from a DERPYBase store" % kind, entity_id=idc)
        t.attrs = list(attrs[kind])     # the dictionary keys behind the columns (a column may carry a shorter name)
        t.source_attrs = set(attrs[kind])
        out.append(t)
    return out


def tall_table(conn, as_of=None, kinds=None):
    if as_of is not None:
        base = [dict(r, source=None, approved_by=None, superseded_at=None, hold_code=None) for r in _rows(conn, as_of)]
    else:
        cur = conn.execute("SELECT entity, attr, value, approval, origin, source, approved_by, valid_from, valid_to, learned_at, "
                           "superseded_at FROM store ORDER BY stmt_id")
        base = [dict(zip([d[0] for d in cur.description], r), hold_code=None) for r in cur.fetchall()]
    for h in _open_holds(conn, as_of):
        base.append({"entity": h["entity"], "attr": h["attr"], "value": h["value"], "approval": "held", "origin": h["origin"],
                     "source": h["source"], "approved_by": None, "valid_from": h["valid_from"], "valid_to": h["valid_to"],
                     "learned_at": h["held_at"], "superseded_at": None, "hold_code": h["code"]})
    if kinds:
        base = [r for r in base if r["entity"].split(":", 1)[0] in kinds]
    meanings = {"entity": "kind:id", "attr": "dictionary key (see derpy_dictionary)", "value": "the value as the kernel holds it (text)",
                "approval": "approved, proposed, rejected, or held (an open hold; value is what arrived)",
                "origin": "observed, inferred, inherited, supplied, or origin not recorded", "source": "where the value came from",
                "approved_by": "the policy or decision that approved it", "valid_from": "valid time: from (source's clock)",
                "valid_to": "valid time: to", "learned_at": "recorded time: when the store learned it",
                "superseded_at": "recorded time a later row replaced it (kept, never deleted)", "hold_code": "why it is held"}
    return Table("derpy_tall", TALL_COLUMNS, base, meanings=meanings, comment="every row of a DERPYBase store, both clocks")


def dictionary_table(conn):
    rows = [{c: r.get(c) for c, _t in DICT_COLUMNS} for r in ioc.dictionary(conn).values()]
    return Table("derpy_dictionary", DICT_COLUMNS, rows, key=["attr"],
                 meanings={"attr": "the key", "meaning": "what it means (one meaning per key, C8)", "type": "kernel type",
                           "unit": "unit", "allowed": "allowed codes, | separated", "blank_meaning": "what a blank means",
                           "approval": "approved, proposed or rejected"},
                 comment="the dictionary: the gate every value passed")


def select(conn, shape="wide", as_of=None, approved_only=False, kinds=None):
    tables = []
    if shape in ("wide", "both"):
        tables += wide_tables(conn, as_of, kinds)
    if shape in ("tall", "both"):
        tables.append(tall_table(conn, as_of, kinds))
    if not tables:
        raise ioc.IORefused("the store has nothing to send%s" % (" for kinds %s" % ", ".join(kinds) if kinds else ""))
    if kinds:
        # by the keys behind the columns: claim_paid_amt goes out as paid_amt, and its dictionary row went missing (C97R2-09)
        used = {c for t in tables if t.name != "derpy_tall" for c in getattr(t, "attrs", t.names)} | \
               {r["attr"] for t in tables if t.name == "derpy_tall" for r in t.rows}
        dt_ = dictionary_table(conn)
        dt_.rows = [r for r in dt_.rows if r["attr"] in used]
        tables.append(dt_)
    else:
        tables.append(dictionary_table(conn))
    names = [t.name for t in tables]
    bad = sorted({n for n in names if names.count(n) > 1 or not SAFE_NAME.match(n)})
    if bad:
        raise ioc.IORefused("table names must be unique and plain (letters, digits, _): %s" % ", ".join(bad))
    if approved_only:
        bad = []
        for t in tables:
            if t.name == "derpy_tall":
                bad += ["%s.%s is %s" % (r["entity"], r["attr"], r["approval"]) for r in t.rows
                        if r["approval"] != "approved" and not r["superseded_at"]]
            elif t.name == "derpy_dictionary":
                bad += ["term:%s is %s" % (r["attr"], r["approval"]) for r in t.rows if r["approval"] != "approved"]
            elif "derpy_status" in t.names:
                bad += ["%s %s: %s" % (t.name, r[t.key[0]], r["derpy_status"]) for r in t.rows if r["derpy_status"]]
        if bad:
            raise ioc.IORefused("--approved-only, and %d cell(s) aren't approved: %s%s"
                                % (len(bad), "; ".join(bad[:6]), " ..." if len(bad) > 6 else ""))
    return tables


# ------------------------------------------------------------------------------------------------ check numbers

def _num(v):
    return decimal.Decimal(str(v)) if v not in (None, "") else None


def canon(v, it, keep_empty_text=False):
    """One spelling per value, whatever the target hands back: decimals normalized, dates as YYYY-MM-DD."""
    if v is None:
        return None if keep_empty_text else ""
    if v == "":
        return "" if (keep_empty_text and it in ("string", "text", None, "")) else (None if keep_empty_text else "")
    if it in ("int64", "decimal"):
        d = decimal.Decimal(repr(v)) if isinstance(v, float) else decimal.Decimal(str(v))
        d = EXACT.normalize(d)
        return format(d, "f") if d != 0 else "0"
    if it == "date":
        return str(v)[:10]
    return str(v)


def _row_hash(row, columns, keep_empty_text=False):
    rec = json.dumps([canon(row.get(name), it, keep_empty_text=keep_empty_text) for name, it in columns],
                     separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(rec.encode("utf-8")).hexdigest()


def row_counts(columns, rows, keep_empty_text=False):
    """Canonical whole-row digest counts for one batch: preserves duplicate counts and ignores row order."""
    return Counter(_row_hash(r, columns, keep_empty_text=keep_empty_text) for r in rows)


def row_digest(counts):
    """Order-independent SHA-256 of merged canonical whole-row counts."""
    h = hashlib.sha256()
    for dig, cnt in sorted(counts.items()):
        if cnt:
            h.update(("%s:%d\n" % (dig, cnt)).encode("ascii"))
    return h.hexdigest()


def checks_batches(columns, batches, keep_empty_text=False):
    """Compute check numbers across bounded row batches (same result as checks(), without holding every batch at once)."""
    cols = list(columns)
    total_rows = 0
    non_blank = {name: 0 for name, _it in cols}
    sums = {name: decimal.Decimal(0) for name, it in cols if it in ("int64", "decimal")}
    col_counts = {name: Counter() for name, _it in cols}
    rows_seen = Counter()
    for batch in batches:
        b_rows = list(batch)
        total_rows += len(b_rows)
        rows_seen.update(row_counts(cols, b_rows, keep_empty_text=keep_empty_text))
        for r in b_rows:
            for name, it in cols:
                v = r.get(name)
                cv = canon(v, it, keep_empty_text=keep_empty_text)
                col_counts[name]["" if cv is None else ("\x01" + cv if keep_empty_text else cv)] += 1
                is_present = (v is not None and (v != "" or (keep_empty_text and it in ("string", "text", None, ""))))
                if is_present:
                    non_blank[name] += 1
                    if it in ("int64", "decimal"):
                        sums[name] = EXACT.add(sums[name], decimal.Decimal(cv))
    c = {"rows": total_rows, "non_blank": non_blank,
         "sums": {name: canon(sums[name], it) for name, it in cols if it in ("int64", "decimal")},
         "digest": {}, "row_digest": row_digest(rows_seen)}
    for name, _it in cols:
        h = hashlib.sha256()
        first = True
        for cv, cnt in sorted(col_counts[name].items()):
            chunk = cv.encode("utf-8")
            for _ in range(cnt):
                if not first:
                    h.update(b"\n")
                first = False
                h.update(chunk)
        c["digest"][name] = h.hexdigest()[:16]
    return c


def checks(t, keep_empty_text=False):
    """Row count, non-blank count per column, the sum of every numeric column, per-column canonical digests,
    and an order-independent whole-row multiset digest: what the target must show. The whole-row digest catches
    cross-row value swaps and duplicate-count shifts that column-wise digests and sums cannot."""
    return checks_batches(t.columns, (t.rows,), keep_empty_text=keep_empty_text)


def same(a, b):
    return a["rows"] == b["rows"] and a["non_blank"] == b["non_blank"] and a["digest"] == b.get("digest") and \
        a["row_digest"] == b.get("row_digest") and \
        all(decimal.Decimal(a["sums"][kk]) == decimal.Decimal(b["sums"].get(kk, "NaN")) for kk in a["sums"])


def checks_from_rows(t, rows, keep_empty_text=False):
    return checks(Table(t.name, t.columns, rows), keep_empty_text=keep_empty_text)


# ------------------------------------------------------------------------------------------------ writers

def _text(v):
    if v is None:
        return ""
    if isinstance(v, decimal.Decimal):
        return format(v, "f")
    return v.isoformat() if isinstance(v, (dt.date, dt.datetime)) else str(v)


CSVW_TYPE = ioc.type_map("interchange.to.csvw")


with open(os.path.join(HERE, "csv_formula_guard.csv"), newline="", encoding="utf-8") as _f:
    FORMULA_STARTS = tuple({r"\t": "\t", r"\r": "\r", r"\n": "\n"}.get(r["start"], r["start"])
                           for r in csv.DictReader(_f))


def _guard_csv(text):
    """Quote literal prefixes too, so the CSVW reader can undo exactly one layer."""
    if text.startswith(FORMULA_STARTS) or text.lstrip().startswith(FORMULA_STARTS):
        if not re.fullmatch(r"[+-](?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?", text):
            return "'" + text
    return text


def _csv_cell(s):
    """RFC-4180 cell quoting covering both LF and lone CR (stdlib csv.writer with lineterminator='\\n' leaves lone CR unquoted)."""
    if any(ch in s for ch in (",", '"', "\n", "\r")):
        return '"' + s.replace('"', '""') + '"'
    return s


def _write_csv_row(f, cells, null_marker=None):
    if len(cells) == 1 and str(cells[0]) == "":
        # csv.DictReader skips blank lines, so quote a sole empty field to keep the record.
        f.write('""\n')
        return

    def encode(c):
        if null_marker is not None:
            if c is None:
                return null_marker
            if str(c) == null_marker:
                return '"' + null_marker.replace('"', '""') + '"'
        return _csv_cell(str(c))

    f.write(",".join(encode(c) for c in cells) + "\n")


def _csvw_sidecar(t, p):
    """A W3C CSVW metadata file beside p: types, meanings, key, and CSV dialect (readers._csvw_meta reads it back)."""
    meta = {"@context": "http://www.w3.org/ns/csvw", "url": os.path.basename(p), "dc:title": t.name,
            "dc:description": t.comment, "dc:source": "DERPYBase send_out",
            **({"dialect": {"delimiter": ",", "quoteChar": '"', "lineTerminators": ["\n"]}} if p.lower().endswith(".csv") else {}),
            "tableSchema": {"columns": [{"name": c, "titles": c, "datatype": CSVW_TYPE[it],
                                         **({"dc:description": t.meanings[c]} if t.meanings.get(c) else {}),
                                         **({"derpybase:entityId": True} if t.entity_id == c else {})}
                                        for c, it in t.columns],
                            **({"primaryKey": t.key[0] if len(t.key) == 1 else t.key} if t.key else {})}}
    if p.lower().endswith(".csv"):
        meta["derpybase:formulaGuard"] = "apostrophe-v1"
    ioc.write_json(p + "-metadata.json", meta)


def write_csv(tables, out, keep_empty_text=False):
    os.makedirs(out, exist_ok=True)
    files = []
    for t in tables:
        if keep_empty_text:
            for c, it in t.columns:
                if it in ("string", "text") and any(r.get(c) == "" for r in t.rows):
                    raise ioc.IORefused(
                        "%s.%s contains empty text ''; plain CSV cannot distinguish '' from missing/null "
                        "(use jsonl:, parquet:, or sqlite:/// when empty text must stay distinct from missing)" % (t.name, c))
        p = os.path.join(out, t.name + ".csv")
        with open(p, "w", newline="", encoding="utf-8") as f:
            _write_csv_row(f, [_guard_csv(c) for c in t.names])
            for r in t.rows:
                _write_csv_row(f, [_guard_csv(_text(r.get(c))) for c in t.names])
        _csvw_sidecar(t, p)
        files += [p, p + "-metadata.json"]
    return files


def write_jsonl(tables, out):
    os.makedirs(out, exist_ok=True)
    files = []
    for t in tables:
        p = os.path.join(out, t.name + ".jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for r in t.rows:
                # integers as JSON numbers; decimals as text, so no digit is lost to floating point
                f.write(json.dumps({c: (None if r.get(c) is None else r[c] if it == "int64" else _text(r[c]))
                                    for c, it in t.columns}) + "\n")
        _csvw_sidecar(t, p)
        files += [p, p + "-metadata.json"]
    return files


def decimal_shape(vals):
    """(precision, scale) that holds every value exactly; refused past 38 digits, the widest common decimal."""
    scale, whole = 0, 1
    for v in vals:
        if v is None:
            continue
        sign, digits, exp = decimal.Decimal(v).as_tuple()
        scale = max(scale, -exp if exp < 0 else 0)
        whole = max(whole, len(digits) + exp if len(digits) + exp > 0 else 1)
    if whole + scale > 38:
        raise ioc.IORefused("a decimal needs %d digits; Parquet, Arrow and most warehouses stop at 38" % (whole + scale))
    return whole + scale, scale


def _arrow_schema(t):
    import pyarrow as pa
    def typ(c, it):
        if it == "decimal":
            return pa.decimal128(*decimal_shape([r.get(c) for r in t.rows]))
        return {"int64": pa.int64(), "date": pa.date32(), "string": pa.string()}[it]
    fields = [pa.field(c, typ(c, it), metadata={"derpybase.meaning": t.meanings.get(c) or ""}) for c, it in t.columns]
    return pa.schema(fields, metadata={"derpybase": json.dumps({"table": t.name, "key": t.key, "comment": t.comment,
                                                                **({"entity_id": t.entity_id} if t.entity_id else {})})})


def write_arrow(tables, out, fmt="parquet"):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
        import pyarrow.feather as feather
    except ImportError:
        raise ioc.IORefused("Parquet and Arrow need pyarrow (pip install pyarrow); csv: and jsonl: need nothing")
    os.makedirs(out, exist_ok=True)
    files = []
    for t in tables:
        schema = _arrow_schema(t)
        cols = {}
        for c, it in t.columns:
            vals = [r.get(c) for r in t.rows]
            if it == "decimal":       # widened to the column's scale, never rounded (decimal_shape fits every value)
                sc = schema.field(c).type.scale
                vals = [None if v is None else EXACT.quantize(decimal.Decimal(v), decimal.Decimal(1).scaleb(-sc)) for v in vals]
            cols[c] = vals
        tab = pa.Table.from_pydict(cols, schema=schema)
        p = os.path.join(out, t.name + (".parquet" if fmt == "parquet" else ".arrow"))
        if fmt == "parquet":
            pq.write_table(tab, p)
        else:
            feather.write_feather(tab, p, compression="uncompressed")
        files.append(p)
    return files


def _xl(v):
    """Excel keeps numbers as doubles: a decimal goes in as a number only when the double is exactly the decimal."""
    if isinstance(v, decimal.Decimal):
        f = float(v)
        return f if decimal.Decimal(repr(f)) == v else format(v, "f")
    return v


def write_xlsx(tables, path):
    try:
        import openpyxl
        from openpyxl.comments import Comment
        from openpyxl.styles import Font
    except ImportError:
        raise ioc.IORefused("Excel needs openpyxl (pip install openpyxl)")
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for t in tables:
        ws = wb.create_sheet(t.name[:31])
        ws.append(t.names)
        for i, c in enumerate(t.names):
            cell = ws.cell(row=1, column=i + 1)
            cell.font = Font(bold=True)
            m = _col_comment(t, c)
            if m:
                cell.comment = Comment(m, "DERPYBase")
        for r in t.rows:
            ws.append([_xl(v) for v in (r.get(c) for c in t.names)])
        ws.freeze_panes = "A2"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wb.save(path)
    return [path]


SQL_TYPE = ioc.type_map("interchange.to.sql")
SQLITE_TYPE = ioc.type_map("interchange.to.sqlite.export")


def _qi(n):
    return '"%s"' % n.replace('"', '""')


def _lit(s):
    return "'%s'" % str(s).replace("'", "''")


def write_sqlite(tables, path):
    import sqlite3
    try:
        return _write_sqlite(tables, path)
    except sqlite3.DatabaseError as exc:
        raise ioc.IORefused("cannot write SQLite destination: %s" % exc) from exc


def _write_sqlite(tables, path):
    import sqlite3
    # SQLite folds ASCII alone for identifiers, including in COLLATE NOCASE.
    def identifier(name):
        return name.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"))

    with contextlib.closing(sqlite3.connect(path)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        existing = {identifier(r[0]) for r in con.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        marker = 0x44525059  # DRPY, plus a per-table entry in the export catalog
        app = con.execute("PRAGMA application_id").fetchone()[0]
        if existing or app:
            if app != marker or "_derpy_comments" not in existing:
                raise ioc.IORefused("SQLite destination is not a send_out export; choose a new file")
            owned = {identifier(r[0]) for r in con.execute("SELECT tbl FROM _derpy_comments WHERE col IS NULL")}
            if any(identifier(t.name) in existing - owned for t in tables):
                raise ioc.IORefused("SQLite destination contains a table send_out does not own")
        if any(identifier(t.name) == "_derpy_comments" for t in tables):
            raise ioc.IORefused("reserved SQLite export catalog name")
        con.execute("PRAGMA application_id = %d" % marker)
        for t in tables:
            con.execute("DROP TABLE IF EXISTS %s" % _qi(t.name))
            pk = ", PRIMARY KEY (%s)" % ", ".join(map(_qi, t.key)) if t.key else ""
            con.execute("CREATE TABLE %s (%s%s)" % (_qi(t.name), ", ".join("%s %s" % (_qi(c), SQLITE_TYPE[it]) for c, it in t.columns), pk))
            con.executemany("INSERT INTO %s VALUES (%s)" % (_qi(t.name), ",".join("?" * len(t.columns))),
                            [[_text(r.get(c)) if r.get(c) is not None and it in ("decimal", "date") else r.get(c)
                              for c, it in t.columns] for r in t.rows])
        # SQLite has no COMMENT ON; T1's dbconnect reads this table as the owners' comments
        con.execute("CREATE TABLE IF NOT EXISTS _derpy_comments (tbl text, col text, \"comment\" text)")
        for t in tables:
            con.execute("DELETE FROM _derpy_comments WHERE tbl = ? COLLATE NOCASE", (t.name,))
            con.executemany("INSERT INTO _derpy_comments VALUES (?,?,?)",
                            [(t.name, None, t.comment)] +
                            [(t.name, c, _col_comment(t, c)) for c, _it in t.columns if _col_comment(t, c)])
    return [path]


def _pg_env_and_url(url):
    """libpq URL without the password or our schema=, and an environment carrying the password. Write access."""
    u = urllib.parse.urlsplit(url)
    if any(a.lower() in ("sslpassword", "sslkey", "sslcert") for a, _b in urllib.parse.parse_qsl(u.query)):
        raise ioc.IORefused("keep sslpassword, sslkey and sslcert out of the URL (use PGSSLKEY, PGSSLCERT and ~/.pgpass); a URL ends up on psql's command line")
    q = [(a, b) for a, b in urllib.parse.parse_qsl(u.query) if a.lower() not in ("schema", "password", "options", "service", "passfile", "user")]
    pw = urllib.parse.unquote(u.password) if u.password else dict(urllib.parse.parse_qsl(u.query)).get("password")
    netloc = (u.hostname or "localhost") + (":%d" % u.port if u.port else "")
    if u.username:
        netloc = urllib.parse.quote(urllib.parse.unquote(u.username), safe="") + "@" + netloc
    env = dict(os.environ, PGCONNECT_TIMEOUT="10")
    env.pop("PGOPTIONS", None)
    if pw:
        env["PGPASSWORD"] = pw
    return urllib.parse.urlunsplit(("postgresql", netloc, u.path, urllib.parse.urlencode(q), "")), env


def write_postgres(tables, url, workdir):
    u = urllib.parse.urlsplit(url)
    schema = (urllib.parse.parse_qs(u.query).get("schema") or [""])[0]
    if not schema or schema.lower() in ("public", "pg_catalog", "information_schema") or schema.startswith("pg_"):
        raise ioc.IORefused("name a schema send_out may own (?schema=derpy_out); it never writes to public or a system schema")
    if not shutil.which("psql"):
        raise ioc.IORefused("Postgres export needs the psql command line")
    libpq, env = _pg_env_and_url(url)

    def psql(args, stdin=None):
        p = subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", libpq] + args, input=stdin,
                           capture_output=True, text=True, env=env)
        if p.returncode:
            lines = p.stderr.strip().splitlines() or ["psql failed"]
            err = next((ln.split("ERROR:", 1)[1].strip() for ln in lines if "ERROR:" in ln), lines[-1])
            raise ioc.IORefused("Postgres refused: %s" % err)
        return p.stdout

    # Ownership, checked inside the same transaction as the writes, under a lock on the schema's name: a schema that
    # exists must carry send_out's marker (an empty one without it is still someone's), and a table send_out is about
    # to replace must carry its table mark, so a same-named table someone else added inside our schema is never dropped
    names = ", ".join(_lit(t.name) for t in tables)
    s = _qi(schema)
    sql = ["SELECT pg_advisory_xact_lock(hashtext(%s));" % _lit("derpybase send_out " + schema),
           """DO $derpy_guard$
DECLARE have boolean; mark text; bad text;
BEGIN
  SELECT true, coalesce(obj_description(oid, 'pg_namespace'), '') INTO have, mark FROM pg_namespace WHERE nspname = %(s)s;
  IF have AND mark <> %(m)s THEN
    RAISE EXCEPTION 'schema %% already exists and send_out did not create it; pick a new schema', %(s)s;
  END IF;
  IF have THEN
    SELECT string_agg(c.relname, ', ') INTO bad FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
     WHERE n.nspname = %(s)s AND c.relname IN (%(names)s) AND c.relkind IN ('r', 'v', 'm', 'p', 'f')
       AND coalesce(obj_description(c.oid, 'pg_class'), '') NOT LIKE %(tm)s;
    IF bad IS NOT NULL THEN
      RAISE EXCEPTION 'schema %% holds tables send_out did not write (%%); it will not replace them', %(s)s, bad;
    END IF;
  END IF;
END $derpy_guard$;""" % {"s": _lit(schema), "m": _lit(MARKER), "names": names, "tm": _lit("%" + TABLE_MARK)},
           "CREATE SCHEMA IF NOT EXISTS %s;" % s, "COMMENT ON SCHEMA %s IS %s;" % (s, _lit(MARKER))]
    for t in tables:
        rel = "%s.%s" % (s, _qi(t.name))
        pk = ", PRIMARY KEY (%s)" % ", ".join(map(_qi, t.key)) if t.key else ""
        sql.append("DROP TABLE IF EXISTS %s;" % rel)
        sql.append("CREATE TABLE %s (%s%s);" % (rel, ", ".join("%s %s" % (_qi(c), SQL_TYPE[it]) for c, it in t.columns), pk))
        sql.append("COMMENT ON TABLE %s IS %s;" % (rel, _lit((t.comment or t.name) + TABLE_MARK)))
        for c, _it in t.columns:
            m = _col_comment(t, c)
            if m:
                sql.append("COMMENT ON COLUMN %s.%s IS %s;" % (rel, _qi(c), _lit(m)))
        buf = io.StringIO()
        for r in t.rows:
            _write_csv_row(buf, [None if r.get(c) is None else _text(r.get(c)) for c in t.names], null_marker=r"\N")
        if any(line == r"\." for line in buf.getvalue().splitlines()):
            raise ioc.IORefused("a PostgreSQL COPY data line equals the end marker")
        sql.append("COPY %s FROM STDIN WITH (FORMAT csv, NULL '\\N');" % rel)
        sql.append(buf.getvalue() + "\\.")
    # one transaction, all tables or none; the script (which holds the data) goes over stdin and never touches disk
    psql(["-1", "-f", "-"], stdin="\n".join(sql) + "\n")
    return []


def write_singer(tables, path):
    f = sys.stdout if path in ("", "-") else open(path, "w", encoding="utf-8")
    jt = {"int64": {"type": ["integer", "null"]}, "decimal": {"type": ["number", "null"]},
          "date": {"type": ["string", "null"], "format": "date"}, "string": {"type": ["string", "null"]}}
    try:
        for t in tables:
            props = {c: dict(jt[it], **({"description": t.meanings[c]} if t.meanings.get(c) else {}),
                             **({"x-derpybase-entity-id": True} if t.entity_id == c else {})) for c, it in t.columns}
            f.write(json.dumps({"type": "SCHEMA", "stream": t.name, "schema": {"type": "object", "properties": props},
                                "key_properties": t.key}) + "\n")
            for r in t.rows:
                rec = {}
                for c, it in t.columns:
                    v = r.get(c)
                    rec[c] = None if v is None else (v if it in ("int64", "decimal") else _text(v))
                f.write(ioc.dumps_exact({"type": "RECORD", "stream": t.name, "record": rec}) + "\n")
        f.write(json.dumps({"type": "STATE", "value": {"derpybase": {"tables": [t.name for t in tables]}}}) + "\n")
    finally:
        if f is not sys.stdout:
            f.close()
    return [] if f is sys.stdout else [path]


# ------------------------------------------------------------------------------------------------ read back

def readback(tables, target, kind):
    """The check numbers as the target itself reports them."""
    got = {}
    if kind in ("csv", "jsonl", "parquet", "arrow"):
        import readers
        ext = {"csv": ".csv", "jsonl": ".jsonl", "parquet": ".parquet", "arrow": ".arrow"}[kind]
        for t in tables:
            _u, streams = readers.open_source(os.path.join(target, t.name + ext))
            got[t.name] = checks_from_rows(t, streams[0].rows)
    elif kind == "xlsx":
        import readers
        streams = {s.name: s for s in readers.read_xlsx(target)}
        for t in tables:
            got[t.name] = checks_from_rows(t, streams[t.name[:31]].rows)
    elif kind == "singer":
        import readers
        streams = {s.name: s for s in readers.read_singer(target)}
        for t in tables:
            got[t.name] = checks_from_rows(t, streams[t.name].rows)
    elif kind in ("sqlite", "postgres"):
        import dbconnect as dbc
        db = dbc.connect(target)
        for t in tables:
            rows = db.query("SELECT %s FROM %s" % (", ".join(dbc.qi(c) for c in t.names), db.rel(t.name)))
            if kind == "postgres":       # psql --csv gives '' for NULL; a blank string never reaches the store anyway
                rows = [{kk: (None if v == "" else v) for kk, v in r.items()} for r in rows]
            got[t.name] = checks_from_rows(t, rows)
    return got


# ------------------------------------------------------------------------------------------------ run

def target_kind(target):
    if target.startswith(("postgres://", "postgresql://")):
        return "postgres", target
    if target.startswith("sqlite:///"):
        return "sqlite", target
    if ":" in target:
        kind, rest = target.split(":", 1)
        if kind in ("csv", "jsonl", "parquet", "arrow", "xlsx", "singer", "dlt"):
            return kind, rest
    import dbconnect as dbc
    raise ioc.IORefused("no writer for %r (csv:, jsonl:, parquet:, arrow:, xlsx:, sqlite:///, postgresql://, singer:, dlt:)" % dbc.safe_url(target))


CONNECTOR = {"csv": ["csv-stdlib", "csvw"], "jsonl": ["jsonl-stdlib"], "parquet": ["arrow-pyarrow"], "arrow": ["arrow-pyarrow"],
             "xlsx": ["xlsx-openpyxl"], "sqlite": ["sqlite-stdlib"], "postgres": ["postgres-psql"], "singer": ["singer-protocol"],
             "dlt": ["dlt"]}


def send(store_path, target, shape="wide", as_of=None, approved_only=False, kinds=None, out=None):
    kind, where = target_kind(target)
    if kind == "sqlite":
        db_path = where[len("sqlite:///"):]
        if os.path.exists(db_path) and os.path.exists(store_path) and os.path.samefile(db_path, store_path):
            raise ioc.IORefused("cannot export over the source store")
    with contextlib.closing(ioc.open_store(store_path)) as conn:
        tables = select(conn, shape, as_of, approved_only, kinds)
    expected = {t.name: checks(t) for t in tables}
    workdir = out or (where if kind in ("csv", "jsonl", "parquet", "arrow") else os.path.dirname(os.path.abspath(store_path)))
    os.makedirs(workdir, exist_ok=True)
    if kind == "csv":
        files = write_csv(tables, where)
    elif kind == "jsonl":
        files = write_jsonl(tables, where)
    elif kind in ("parquet", "arrow"):
        files = write_arrow(tables, where, kind)
    elif kind == "xlsx":
        if where.endswith(("/", os.sep)) or os.path.isdir(where):
            # a folder: the workbook is named after what's in it (members.xlsx), not after the store
            wide = [t.name for t in tables if t.name not in ("derpy_dictionary", "derpy_tall")]
            stem = wide[0] if len(wide) == 1 else os.path.splitext(os.path.basename(store_path))[0]
            os.makedirs(where, exist_ok=True)
            where = os.path.join(where, stem + ".xlsx")
        files = write_xlsx(tables, where)
    elif kind == "sqlite":
        files = write_sqlite(tables, db_path)
    elif kind == "postgres":
        files = write_postgres(tables, where, workdir)
    elif kind == "singer":
        files = write_singer(tables, where)
    else:
        import dlt_bridge
        files, got_dlt = dlt_bridge.send(tables, where)
    if kind == "dlt":
        got = got_dlt
    elif kind == "singer" and where in ("", "-"):
        got = {}
    else:
        got = readback(tables, where, kind)
    import dbconnect as dbc
    receipt = {"store": os.path.basename(store_path), "target": dbc.safe_url(target) if kind in ("postgres", "dlt") else target,
               "connectors": CONNECTOR[kind], "shape": shape, "as_of": as_of, "approved_only": approved_only,
               "tables": [], "files": {os.path.basename(f): ioc.sha256_file(f) for f in files}}
    ok = True
    for t in tables:
        match = same(expected[t.name], got[t.name]) if t.name in got else None
        ok = ok and match is not False
        flagged = sum(1 for r in t.rows if r.get("derpy_status")) if "derpy_status" in t.names else \
            sum(1 for r in t.rows if r.get("approval") not in (None, "approved") and not r.get("superseded_at")) if t.name == "derpy_tall" else 0
        receipt["tables"].append({"table": t.name, "rows": len(t.rows), "columns": t.names, "flagged_rows": flagged,
                                  "check_numbers": expected[t.name], "read_back": got.get(t.name),
                                  "read_back_matches": match})
    receipt["result"] = "pass" if ok else "fail"
    rpath = os.path.join(workdir, "receipt.json")
    ioc.write_json(rpath, receipt)
    if not ok:
        bad = [t["table"] for t in receipt["tables"] if t["read_back_matches"] is False]
        raise ioc.IORefused("read-back didn't match for %s (receipt: %s)" % (", ".join(bad), rpath))
    return receipt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("store")
    ap.add_argument("target")
    ap.add_argument("--shape", choices=("wide", "tall", "both"), default="wide")
    ap.add_argument("--as-of")
    ap.add_argument("--approved-only", action="store_true")
    ap.add_argument("--kinds", help="comma-separated entity kinds (default: all)")
    ap.add_argument("--out", help="where receipt.json goes (default: the target folder, or beside the store)")
    a = ap.parse_args(argv)
    try:
        r = send(a.store, a.target, a.shape, a.as_of, a.approved_only, a.kinds.split(",") if a.kinds else None, a.out)
    except (ioc.IORefused, k.Refusal) as e:
        print("refused: %s" % e, file=sys.stderr)
        return 2
    if a.target not in ("singer:-", "singer:"):
        for t in r["tables"]:
            print("%-22s %6d rows  %3d flagged  read back: %s" % (t["table"], t["rows"], t["flagged_rows"],
                                                                 {True: "matches", False: "MISMATCH", None: "n/a"}[t["read_back_matches"]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
