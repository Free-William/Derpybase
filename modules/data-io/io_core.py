# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""io_core (DRAFT): what bring_in.py and send_out.py share. Data in and data out, through the kernel's one gate.

Nothing here is a connector. DERPYBase doesn't rebuild what other projects already do well: it reads what they
produce and writes what they consume. Every outside tool it touches is a row in connectors.csv, with its licence and
the way we're allowed to use it (license_ok below), and a test refuses any adapter whose licence doesn't permit the
way the adapter uses it.

  streams       every reader turns its source into streams: a name, typed columns, a key, and rows (dicts)
  mapping.csv   one row per (stream, column): which dictionary key it lands on, its kernel type, its role, whether a
                person or a declared source approved it. Append-only: the latest row for a (stream, column) wins
  the store     the reference kernel (kernel/derpybase_mini.py), on a file, with two indexes that keep the
                dictionary look-ups fast. Values reach it only through stage() and admit()

Standard library only. pyarrow (Apache-2.0), duckdb (MIT), openpyxl (MIT) and dlt (Apache-2.0) are used when they're
installed and asked for, never bundled.
"""
import csv
import datetime as dt
import decimal
import math
import hashlib
import json
import os
import re
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "semantic-layer", "rowkit"))
from rowkit import type_map  # noqa: E402  (type translations are rows: semantic-layer/rowkit/typemaps.csv)
sys.path.insert(0, os.path.join(ROOT, "kernel"))
sys.path.append(os.path.join(ROOT, "modules", "bi-blend"))   # after this folder: both have a make_page.py and a mutate.py
import derpybase_mini as k  # noqa: E402

MAPPING_FIELDS = ("stream", "column", "attr", "type", "role", "meaning", "allowed", "blank_meaning", "status", "origin",
                  "note", "learned_at", "key_order", "requires_entity_id", "source_declaration")
ROLES = ("key", "entity_id", "value", "valid_from", "valid_to", "skip")
STATUSES = ("proposed", "approved", "rejected")
ENTITY_ID_MARK = "[derpybase entity_id]"
_KEY_ORDER = re.compile(r"[1-9][0-9]*$", re.ASCII)
# interchange types (the same names bi_roundtrip and dbconnect use) -> kernel types
KERNEL_TYPE = type_map("interchange.to.kernel")
NOW = "2026-12-03T00:00:00Z"


class IORefused(Exception):
    """A check failed. The message names it; nothing past the check ran. A URL password in it is never shown."""

    def __init__(self, msg=""):
        super().__init__(redact(str(msg)))


# ------------------------------------------------------------------------------------------------ licences

# SPDX id -> class. The class decides how DERPYBase may use a tool (see USES); anything not listed is "unknown",
# and an unknown licence may only be used the way a proprietary one may.
LICENSE_CLASS = {
    "Apache-2.0": "permissive", "MIT": "permissive", "BSD-2-Clause": "permissive", "BSD-3-Clause": "permissive",
    "ISC": "permissive", "PSF-2.0": "permissive", "Zlib": "permissive", "0BSD": "permissive", "Unlicense": "permissive",
    "MIT OR Apache-2.0": "permissive", "PostgreSQL": "permissive", "BSL-1.0": "permissive",
    "W3C-20150513": "permissive",
    "MPL-2.0": "weak-copyleft", "LGPL-2.1-only": "weak-copyleft", "LGPL-3.0-only": "weak-copyleft",
    "LGPL-3.0-or-later": "weak-copyleft", "EPL-2.0": "weak-copyleft",
    "GPL-2.0-only": "copyleft", "GPL-3.0-only": "copyleft", "GPL-3.0-or-later": "copyleft", "AGPL-3.0-only": "copyleft",
    "Elastic-2.0": "source-available", "BUSL-1.1": "source-available", "SSPL-1.0": "source-available",
    "LicenseRef-Proprietary": "proprietary",
}
# how an adapter touches a tool, from closest to farthest:
#   vendor        a copy of its code ships in this repository
#   import        our Python imports it, in our process (the customer installs it; we never ship it)
#   protocol      we read or write its open message format; the tool runs as its own process, the customer's choice
#   land-and-read the tool writes to the customer's own storage, and we read what landed there (or the reverse)
USES = ("vendor", "import", "protocol", "land-and-read")
ALLOWED_USES = {
    "permissive": ("vendor", "import", "protocol", "land-and-read"),        # keep its notice if ever vendored
    "weak-copyleft": ("import", "protocol", "land-and-read"),               # unmodified, installed by the customer
    "copyleft": ("protocol", "land-and-read"),                              # never linked into Apache-2.0 code
    "source-available": ("protocol", "land-and-read"),                      # the customer runs it under its terms
    "proprietary": ("land-and-read",),
    "unknown": ("land-and-read",),
}


def license_class(spdx):
    return LICENSE_CLASS.get((spdx or "").strip(), "unknown")


def license_ok(spdx, use):
    """True when a tool under `spdx` may be used by DERPYBase (Apache-2.0) in the way `use` describes."""
    if use not in USES:
        raise ValueError("unknown use %r (one of %s)" % (use, ", ".join(USES)))
    return use in ALLOWED_USES[license_class(spdx)]


def read_registry(path=None):
    path = path or os.path.join(HERE, "connectors.csv")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_registry(rows):
    """Every row's use is allowed by its licence; every built adapter has a test command. Returns problems."""
    bad = []
    for r in rows:
        if r["use"] not in USES:
            bad.append("%s: unknown use %r" % (r["id"], r["use"]))
        elif not license_ok(r["license"], r["use"]):
            bad.append("%s: %s (%s) can't be used by %s" % (r["id"], r["license"], license_class(r["license"]), r["use"]))
        if r["status"].startswith("built") and not r["adapter"]:
            bad.append("%s: built but names no adapter" % r["id"])
        if r["direction"] not in ("in", "out", "both"):
            bad.append("%s: direction must be in, out or both" % r["id"])
    return bad


# ------------------------------------------------------------------------------------------------ values and types

def snake(name):
    s = re.sub(r"[^0-9A-Za-z]+", "_", str(name)).strip("_").lower()
    s = re.sub(r"_+", "_", s)
    return ("c_" + s) if (not s or s[0].isdigit()) else s


def kernel_value(v, itype):
    """A source value as the kernel's text: integers plain, decimals without exponents, dates YYYY-MM-DD, booleans
    true/false, timestamps ISO 8601. None and '' stay blank (the gate decides what a blank means)."""
    if v is None:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, dt.datetime):
        if itype == "date" and v.tzinfo is None and v.time() == dt.time():
            return v.date().isoformat()
        return v.isoformat()
    if isinstance(v, dt.date):
        return v.isoformat()
    if isinstance(v, decimal.Decimal):
        return format(v.to_integral_value() if v.is_finite() and v == v.to_integral_value() else v, "f")
    if isinstance(v, float):
        if not math.isfinite(v):
            return repr(v)
        if itype == "int64" and v.is_integer():
            return str(int(v))
        return format(decimal.Decimal(repr(v)), "f")
    if isinstance(v, int):
        return str(v)
    s = str(v)
    if itype == "boolean":
        low = s.strip().lower()
        if low in ("true", "t", "1", "yes", "y"):
            return "true"
        if low in ("false", "f", "0", "no", "n"):
            return "false"
    if itype in ("decimal", "double") and re.fullmatch(r"\s*-?[0-9]+(\.[0-9]+)?[eE][-+]?[0-9]+\s*", s):
        return format(decimal.Decimal(s.strip()), "f")
    if itype == "date" and re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ]00:00:00(?:\.0+)?", s, re.ASCII):
        return s[:10]
    return s


_INT = re.compile(r"-?\d+$", re.ASCII)
_DEC = re.compile(r"-?\d+\.\d+$", re.ASCII)
_DATE = re.compile(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$", re.ASCII)
_TS = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?$", re.ASCII)
_ASCII_TS = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]+)?)?(Z|[+-][0-9]{2}:?[0-9]{2})?$", re.ASCII)
_FRAC_OR_EXP = re.compile(r"-?[0-9]+(?:\.[0-9]+(?:[eE][+-]?[0-9]+)?|[eE][+-]?[0-9]+)$", re.ASCII)
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1


def _int_str_limit():
    return sys.get_int_max_str_digits() if hasattr(sys, "get_int_max_str_digits") else 0


def _parse_int64_str(s):
    """Parse an ASCII whole-number string within signed int64 bounds without raising on oversized digit counts."""
    digits = s[1:] if s.startswith("-") else s
    limit = _int_str_limit()
    if limit and len(digits) > limit:
        return None, "integer token exceeds %d-digit limit" % limit
    sig = digits.lstrip("0") or "0"
    if len(sig) > 19:
        return None, "outside signed int64 range"
    n = int(s)
    if n < INT64_MIN or n > INT64_MAX:
        return None, "outside signed int64 range"
    return n, None


def _fits_int64_str(s):
    if not k.INT_RE.fullmatch(s):
        return False
    _n, reason = _parse_int64_str(s)
    return reason is None


def typed_value(v, itype, keep_empty_text=False):
    """Convert one cell from kernel text to an exact Python value without float intermediates.

    Returns (value, reason). When valid, reason is None. When invalid, returns the original raw value
    unchanged together with a plain reason string so callers can retain and report it instead of guessing.
    When keep_empty_text is True, empty strings '' in text columns stay '' instead of merging with None.
    """
    if v is None:
        return None, None
    if v == "":
        if keep_empty_text and itype in ("string", "text", None, ""):
            return "", None
        return None, None
    if itype == "int64":
        if isinstance(v, bool):
            return v, "boolean is not a whole number"
        if isinstance(v, int):
            if v < INT64_MIN or v > INT64_MAX:
                return v, "outside signed int64 range"
            return v, None
        if isinstance(v, float):
            return v, "float is not allowed for exact int64"
        if isinstance(v, decimal.Decimal):
            if not v.is_finite() or v.as_tuple().exponent < 0:
                return v, "expected whole number without fractional part"
            if v.adjusted() > 19:
                return v, "outside signed int64 range"
            s = format(v, "f")
            if k.INT_RE.fullmatch(s):
                n, reason = _parse_int64_str(s)
                return (n, None) if reason is None else (v, reason)
            return v, "expected whole number without fractional part"
        if isinstance(v, str):
            if k.INT_RE.fullmatch(v):
                n, reason = _parse_int64_str(v)
                return (n, None) if reason is None else (v, reason)
            if _FRAC_OR_EXP.fullmatch(v):
                return v, "expected whole number without decimal point or exponent"
            return v, "not a whole number"
        return v, "not a whole number"
    if itype in ("decimal", "double"):
        if isinstance(v, bool):
            return v, "boolean is not a decimal"
        if isinstance(v, float):
            return v, "float is not allowed for exact decimal"
        if isinstance(v, int):
            return decimal.Decimal(v), None
        if isinstance(v, decimal.Decimal):
            return (v, None) if v.is_finite() else (v, "non-finite decimal")
        if isinstance(v, str):
            if k.DEC_RE.fullmatch(v):
                d = decimal.Decimal(v)
                if d.is_finite():
                    return d, None
            return v, "not a plain decimal"
        return v, "not a plain decimal"
    if itype == "date":
        if isinstance(v, dt.datetime):
            return v, "datetime is not a plain date"
        if isinstance(v, dt.date):
            return v, None
        if isinstance(v, str) and k.DATE_RE.fullmatch(v):
            try:
                return dt.date.fromisoformat(v), None
            except ValueError:
                return v, "impossible calendar date"
        return v, "expected YYYY-MM-DD date"
    if itype == "datetime":
        if isinstance(v, dt.datetime):
            return v, None
        if isinstance(v, str) and _ASCII_TS.fullmatch(v):
            try:
                return dt.datetime.fromisoformat(v[:-1] + "+00:00" if v.endswith("Z") else v), None
            except ValueError:
                return v, "impossible date-time"
        return v, "expected ISO-8601 date-time"
    if itype == "boolean":
        if isinstance(v, bool):
            return v, None
        if isinstance(v, str):
            if v == "true":
                return True, None
            if v == "false":
                return False, None
        return v, "expected true or false"
    if itype in ("string", "text", None, ""):
        return (v if isinstance(v, str) else str(v)), None
    return v, "unknown interchange type %r" % (itype,)


def infer_type(values):
    """Interchange type of a text column from its values (blanks ignored). Conservative: one value that doesn't fit
    makes it a string, so nothing is ever summed or dated by mistake."""
    vals = [v.strip() for v in values if v is not None and str(v).strip() != ""]
    if not vals:
        return "string"
    if all(_INT.match(v) and not (len(v) > 1 and v.lstrip("-").startswith("0")) for v in vals):
        if all(_fits_int64_str(v) for v in vals):
            return "int64"
    if all(_INT.match(v) or _DEC.match(v) for v in vals) and not any(re.match(r"-?0\d", v, re.ASCII) for v in vals):
        return "decimal"
    if all(_DATE.match(v) for v in vals):
        return "date"
    if all(_TS.match(v) for v in vals):
        return "datetime"
    if all(v.lower() in ("true", "false") for v in vals):
        return "boolean"
    return "string"


def json_schema_type(prop):
    """A Singer/Airbyte JSON-schema property -> interchange type."""
    t = prop.get("type", "string")
    ts = [x for x in (t if isinstance(t, list) else [t]) if x != "null"]
    t = ts[0] if ts else "string"
    fmt = prop.get("format") or prop.get("airbyte_type")
    if t == "integer":
        return "int64"
    if t == "number":
        return "decimal"
    if t == "boolean":
        return "boolean"
    if t == "string" and fmt == "date":
        return "date"
    if t == "string" and fmt in ("date-time", "timestamp_with_timezone", "timestamp_without_timezone"):
        return "datetime"
    return "string"


# ------------------------------------------------------------------------------------------------ streams

class Stream:
    """One table's worth of a source: name, [{"name", "type", "comment"}], key columns, rows (a list of dicts)."""

    def __init__(self, name, columns, rows, key=(), source="", comment=None, entity_id=None):
        self.name, self.columns, self.rows, self.key, self.source, self.comment = name, columns, rows, list(key), source, comment
        self.entity_id = entity_id

    def col(self, name):
        for c in self.columns:
            if c["name"] == name:
                return c
        return None

    def __repr__(self):
        return "Stream(%s, %d columns, %d rows, key=%s)" % (self.name, len(self.columns), len(self.rows), self.key)


def typed_columns(names, rows, declared=None):
    declared = declared or {}
    return [{"name": n, "type": declared.get(n) or infer_type(str(r.get(n)) if r.get(n) is not None else None for r in rows),
             "comment": None} for n in names]


# ------------------------------------------------------------------------------------------------ mapping.csv

def parse_key_order(v):
    """Positive integer key ordinal from a mapping cell, or None when blank/invalid."""
    s = ("" if v is None else str(v)).strip()
    return int(s) if _KEY_ORDER.fullmatch(s) else None


def read_mapping(path):
    """Latest row per (stream, column)."""
    latest = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            header = rd.fieldnames or []
            if len(set(header)) != len(header) or not set(MAPPING_FIELDS[:12]).issubset(header):
                raise IORefused("%s: invalid mapping header" % path)
            for r in rd:
                if None in r or None in r.values() or not r["stream"] or not r["column"]:
                    raise IORefused("%s: invalid mapping row %d" % (path, rd.line_num))
                key = (r["stream"], r["column"])
                row = {k2: r.get(k2, "") or "" for k2 in MAPPING_FIELDS}
                req_eid = row["requires_entity_id"].strip()
                # Legacy planners emitted entity_id only for marked exports. Carry that
                # evidence across consecutive approvals, never a role switch or invalid flag.
                if row["role"] == "entity_id":
                    if req_eid == "yes" or (not req_eid and (
                        row["origin"] == "declared" or
                        (row["origin"] == "inferred" and row["status"] == "proposed") or
                        (row["origin"] == "person" and latest.get(key, {}).get("role") == "entity_id"
                         and latest[key].get("requires_entity_id") == "yes")
                    )):
                        row["requires_entity_id"] = "yes"
                    elif not req_eid:
                        row["requires_entity_id"] = ""
                latest[key] = row
    return latest


def needs_newline(path):
    """True when an existing non-empty file doesn't end with a line boundary."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return False
    with open(path, "rb") as f:
        f.seek(-1, os.SEEK_END)
        return f.read(1) not in (b"\n", b"\r")


def append_mapping(path, rows):
    if not rows and os.path.exists(path):
        return
    existing = None
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            if rd.fieldnames != list(MAPPING_FIELDS):
                existing = [{k2: r.get(k2, "") or "" for k2 in MAPPING_FIELDS} for r in rd]
    if existing is not None:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=MAPPING_FIELDS, lineterminator="\n")
            w.writeheader()
            for r in existing + list(rows):
                w.writerow({k2: r.get(k2, "") for k2 in MAPPING_FIELDS})
        return
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    needs_separator = not new and needs_newline(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        if needs_separator:
            f.write("\n")
        w = csv.DictWriter(f, fieldnames=MAPPING_FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k2: r.get(k2, "") for k2 in MAPPING_FIELDS})


def check_mapping_row(r):
    """Problems with one mapping row (the gate does the rest when the terms are admitted)."""
    bad = []
    if r["role"] not in ROLES:
        bad.append("role %r is not one of %s" % (r["role"], ", ".join(ROLES)))
    if r["status"] not in STATUSES:
        bad.append("status %r is not one of %s" % (r["status"], ", ".join(STATUSES)))
    ord_raw = ("" if r.get("key_order") is None else str(r.get("key_order"))).strip()
    if ord_raw:
        if r["role"] != "key":
            bad.append("key_order is only allowed when role is 'key'")
        elif parse_key_order(ord_raw) is None:
            bad.append("key_order %r must be a positive integer" % ord_raw)
    req_eid = ("" if r.get("requires_entity_id") is None else str(r.get("requires_entity_id"))).strip()
    if req_eid:
        if r["role"] != "entity_id":
            bad.append("requires_entity_id is only allowed when role is 'entity_id'")
        elif req_eid != "yes":
            bad.append("requires_entity_id %r must be 'yes' or blank" % req_eid)
    if r["role"] == "value":
        if r["type"] == "code" and r["status"] == "approved":
            if any(not v or v != v.strip() for v in (r.get("allowed") or "").split("|")):
                bad.append("code list requires explicit nonempty codes without surrounding whitespace")
        if r["type"] not in k.TYPES:
            bad.append("type %r is not a kernel type %s" % (r["type"], k.TYPES))
        if not r["attr"]:
            bad.append("no dictionary key")
        if not r["meaning"].strip():
            bad.append("no meaning: the gate admits a key only with one (C3)")
    return bad


# ------------------------------------------------------------------------------------------------ the store

INDEXES = ("CREATE INDEX IF NOT EXISTS io_store_entity ON store(entity, attr);"
           "CREATE INDEX IF NOT EXISTS io_store_current ON store(superseded_at, entity);"
           "CREATE INDEX IF NOT EXISTS io_holds_entity ON holds(entity, attr);")


def _upgrade_io_store(path):
    """Recognize only the exact unversioned schema written by this intake version."""
    old = sqlite3.connect(path, isolation_level=None)
    model = sqlite3.connect(":memory:")
    try:
        old.execute("BEGIN IMMEDIATE")
        version = old.execute("PRAGMA user_version").fetchone()[0]
        if version != 0:
            return version == k.STORE_VERSION  # Another opener may have upgraded while we waited.
        model.executescript(k.SCHEMA + INDEXES)
        query = "SELECT type, name, sql FROM sqlite_master WHERE sql IS NOT NULL"
        expected = set(model.execute(query))
        actual = set(old.execute(query))
        legacy = ("view", "relationships", k.LEGACY_RELATIONSHIPS)
        if legacy in actual:
            actual.remove(legacy)
            actual.add(("view", "relationships", k.RELATIONSHIPS))
        if actual != expected:
            # The last pre-rules intake layout differs by this table alone.
            rules = next(row for row in expected if row[:2] == ("table", "store_rules"))
            if actual != expected - {rules}:
                return False
            old.execute(rules[2])
        for statement in k.INDEXES.split(";"):
            if statement.strip():
                old.execute(statement)
        # SQLite does not bind PRAGMA values. Only stamp the layout checked here.
        if k.STORE_VERSION != 4:
            return False
        k._backfill_hold_order(old)
        old.execute("PRAGMA user_version = 4")
        old.commit()
        return True
    finally:
        old.close()
        model.close()


def open_store(path):
    """Use the kernel's version, durable writes, clock and persisted approval rules."""
    try:
        conn = k.connect(path)
    except k.Refusal as exc:
        if path == ":memory:" or not _upgrade_io_store(path):
            raise IORefused(str(exc)) from exc
        conn = k.connect(path)
    try:
        conn.execute("PRAGMA case_sensitive_like=ON")
        if path != ":memory:":
            # Competing journal mode changes can return BUSY without waiting.
            deadline = time.monotonic() + k.BUSY_MS / 1000
            while True:
                try:
                    conn.execute("PRAGMA journal_mode=WAL")
                    break
                except sqlite3.OperationalError as exc:
                    if getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_BUSY or time.monotonic() >= deadline:
                        raise
                    time.sleep(0.01)
        conn.executescript(INDEXES)
        return conn
    except BaseException:
        conn.close()
        raise


def entity_kinds(conn):
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT substr(entity, 1, instr(entity, ':') - 1) FROM store WHERE entity NOT LIKE 'term:%' "
        "AND entity NOT LIKE 'edge:%' AND instr(entity, ':') > 0 UNION SELECT DISTINCT substr(entity, 1, instr(entity, ':') - 1) "
        "FROM holds WHERE entity IS NOT NULL AND instr(entity, ':') > 0 ORDER BY 1")]


def dictionary(conn):
    cur = conn.execute("SELECT * FROM dictionary ORDER BY attr")
    cols = [d[0] for d in cur.description]
    return {r[0]: dict(zip(cols, r)) for r in cur.fetchall()}


_USERINFO = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^:/@\s]*):[^/?#\s]*@", re.I)
_QSECRET = re.compile(r"([?&](?:password|sslpassword|passfile)=)[^&\s'\"]*", re.I)


def redact(text):
    """Any URL password inside free text (an error message, a log line) replaced by ***."""
    return _QSECRET.sub(r"\1***", _USERINFO.sub(r"\1:***@", text or ""))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dumps_exact(obj):
    """json.dumps that writes a Decimal as a JSON number with every digit (Singer readers parse it back exactly)."""
    # Emit decimals at their own position. A placeholder can also be a real key or value.
    def emit(o):
        if isinstance(o, decimal.Decimal):
            if not o.is_finite():
                raise ValueError("non-finite decimal cannot be a JSON number")
            return format(o, "f")
        if isinstance(o, dict):
            if any(not isinstance(k, str) for k in o):
                raise TypeError("Singer object keys must be strings")
            return "{" + ", ".join(json.dumps(k) + ": " + emit(v) for k, v in o.items()) + "}"
        if isinstance(o, (list, tuple)):
            return "[" + ", ".join(emit(v) for v in o) + "]"
        return json.dumps(o.isoformat() if hasattr(o, "isoformat") else o, allow_nan=False)

    return emit(obj)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, default=str)
        f.write("\n")
