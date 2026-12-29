#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Sorted Parquet snapshot writer and DuckDB reader for the reference kernel's approved rows.

Part 2 (store-parquet) of the DuckDB/Parquet switch-over (spec/footprint/rows/switch-over.csv):
  - Exports every approved row of `store` (including historical superseded rows for two-clock reads) as
    Parquet files partitioned by entity kind, explicitly sorted by:
      (attr, entity, valid_from NULLS FIRST, learned_at, stmt_id)
  - Exports `holds` alongside approved rows so open and carried holds query identically on DuckDB using
    the same closed-at rule as `semantic_layer.hold_closed_at`.
  - Embeds meanings, types, sort order, store revision and dictionary entries in every Parquet file's
    footer via DuckDB `COPY ... (FORMAT PARQUET, KV_METADATA ...)` with zero pyarrow dependency.
  - Writes immutable generation files, verifies full-table `EXCEPT ALL` in both directions against the
    SQLite store BEFORE publishing, and swaps `manifest.json` atomically.
  - Reads verified Parquet files in DuckDB with single-source SQL macros (`covers_day`, `covers_month`,
    `month_end`, `hold_is_open`) and fails closed on missing, tampered, or path-escaping files.

Its own layout, sort order and column contract live in `kernel/rows/parquet-store.csv` (data first,
code last, never code alone).
"""
import argparse
import csv
import errno
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import threading
import time
import uuid
from collections import defaultdict
from pathlib import Path

if os.name == "nt":
    import msvcrt
else:
    import fcntl

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import derpybase_mini as k  # noqa: E402


def _load_spec():
    path = os.path.join(k.ROWS_DIR, "parquet-store.csv")
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    settings = {r["name"]: r["value"] for r in rows if r["section"] == "setting"}
    sort_cols = [r["value"] for r in sorted((r for r in rows if r["section"] == "sort"), key=lambda r: int(r["name"]))]
    approved_cols = [(r["name"], r["value"], r["why"]) for r in rows if r["section"] == "approved_col"]
    holds_cols = [(r["name"], r["value"], r["why"]) for r in rows if r["section"] == "holds_col"]
    return settings, tuple(sort_cols), tuple(approved_cols), tuple(holds_cols)


SPEC, SORT_COLUMNS, APPROVED_SCHEMA, HOLDS_SCHEMA = _load_spec()
APPROVED_COLUMNS = tuple(c[0] for c in APPROVED_SCHEMA)
HOLDS_COLUMNS = tuple(c[0] for c in HOLDS_SCHEMA)
SORT_ORDER_SQL = ", ".join("%s ASC NULLS FIRST" % c for c in SORT_COLUMNS)
SORT_ORDER_LABELS = tuple(("%s NULLS FIRST" % c) if c == "valid_from" else c for c in SORT_COLUMNS)
FORMAT_NAME = SPEC["format"]
FORMAT_VERSION = int(SPEC["format_version"])
KV_KEY = SPEC["kv_metadata_key"]
MANIFEST_FILE = SPEC["manifest_file"]
GENERATIONS_DIR = SPEC["generations_dir"]
STAGING_DIR = SPEC["staging_dir"]
LOCK_FILE = SPEC["lock_file"]
PRUNE_LOCK_FILE = SPEC["prune_lock_file"]
READER_PINS_DIR = SPEC["reader_pins_dir"]
REQUIRE_READER_PIN_DEFAULT = SPEC["require_reader_pin_default"].strip().lower() == "true"
LOCK_SCOPE = SPEC["lock_scope"]
REQUIRE_COMMITTED_SOURCE = SPEC["require_committed_source"].strip().lower() == "true"
REQUIRE_VERIFIED_SOURCE_PATH = SPEC["require_verified_source_path"].strip().lower() == "true"
DEFAULT_PRUNE_OLD = SPEC["prune_old_default"].strip().lower() == "true"
REQUIRE_NON_EMPTY_PROBES = SPEC["require_non_empty_probes"].strip().lower() == "true"
DEFAULT_BOUNDARY_PROBES_CAP = int(SPEC["default_boundary_probes_cap"])
DEFAULT_HOLD_PROBES_CAP = int(SPEC["default_hold_probes_cap"])
EAV_DIR = SPEC["eav_dir"]
HOLDS_FILE = SPEC["holds_file"]
EMPTY_APPROVED_FILE = SPEC["empty_approved_file"]
DEFAULT_COMPRESSION = SPEC["compression"]
DEFAULT_ROW_GROUP_SIZE = int(SPEC["row_group_size"])
DEFAULT_BLOOM_FPR = float(SPEC["bloom_filter_fpr"])

SAFE_COMPRESSION = {"zstd", "snappy", "gzip", "uncompressed"}
_SLUG_RE = re.compile(r"[^a-z0-9_-]+")
_REQUIRED_SQLITE_TABLES = ("store", "holds", "decisions", "store_rules")
_REQUIRED_SQLITE_VIEWS = ("current", "dictionary")

_LOCK_GUARD = threading.Lock()
_PATH_LOCKS = {}
_THREAD_LOCK_OWNER = {}

_PIN_GUARD = threading.Lock()
_PINNED_GENERATIONS = defaultdict(int)


class ParquetStoreError(k.Refusal):
    """Refusal raised by the Parquet store writer, manifest verifier, or DuckDB reader."""


def _import_duckdb():
    try:
        import duckdb
    except ImportError as e:
        raise ParquetStoreError(["duckdb is required for the Parquet store (%s)" % e])
    return duckdb


def _sql_str(text):
    return "'" + str(text).replace("'", "''") + "'"


def _sql_path(path):
    return _sql_str(Path(path).resolve().as_posix())


def _canonical_json(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _entity_kind(entity):
    if entity and ":" in entity:
        return entity.split(":", 1)[0]
    return "_root"


def _kind_filename(kind):
    """Filesystem-safe, case-collision-free filename for an entity kind (safe on Windows and POSIX)."""
    slug = _SLUG_RE.sub("_", kind.lower()).strip("_")[:40] or "kind"
    digest = _sha256_bytes(kind.encode("utf-8"))[:8]
    return "kind-%s-%s.parquet" % (slug, digest)


_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _safe_ident(name):
    if not _IDENT_RE.fullmatch(name):
        raise ParquetStoreError(["unsafe SQL identifier: %r" % (name,)])
    return '"%s"' % name


def _create_typed_table(dcon, name, schema):
    cols_sql = ", ".join("%s %s" % (_safe_ident(col), typ) for col, typ, _why in schema)
    ddl = "CREATE TEMP TABLE %s (%s)" % (_safe_ident(name), cols_sql)
    dcon.execute(ddl)


def _load_rows(dcon, name, schema, rows, chunk_size=500):
    _create_typed_table(dcon, name, schema)
    if not rows:
        return
    row_ph = "(" + ",".join("?" * len(schema)) + ")"
    for start in range(0, len(rows), chunk_size):
        batch = rows[start:start + chunk_size]
        sql = 'INSERT INTO "%s" VALUES %s' % (name, ",".join([row_ph] * len(batch)))
        params = [v for r in batch for v in r]
        dcon.execute(sql, params)


def _install_macros(dcon):
    """Install the single-source DuckDB SQL macros matching kernel/semantic_layer.py."""
    dcon.execute(
        "CREATE OR REPLACE MACRO month_end(m) AS "
        "CASE WHEN substr(CAST(m AS VARCHAR), 6, 2) = '12' "
        "THEN substr(CAST(m AS VARCHAR), 1, 4) || '-12-31' "
        "ELSE strftime(CAST(substr(CAST(m AS VARCHAR), 1, 10) AS DATE) + INTERVAL 1 MONTH - INTERVAL 1 DAY, '%Y-%m-%d') END"
    )
    dcon.execute(
        "CREATE OR REPLACE MACRO covers_day(vf, vt, d) AS "
        "(vf IS NULL OR vf <= substr(CAST(d AS VARCHAR), 1, 10)) "
        "AND (vt IS NULL OR substr(CAST(d AS VARCHAR), 1, 10) <= vt)"
    )
    dcon.execute(
        "CREATE OR REPLACE MACRO covers_month(vf, vt, m_start) AS "
        "(vf IS NULL OR vf <= month_end(m_start)) "
        "AND (vt IS NULL OR vt >= substr(CAST(m_start AS VARCHAR), 1, 10))"
    )
    dcon.execute(
        "CREATE OR REPLACE MACRO hold_is_open(held_at, closed_at, k_at) AS "
        "(held_at <= k_at AND (closed_at IS NULL OR closed_at > k_at))"
    )


def _inspect_sqlite_main_db(conn):
    """Positively identify whether `conn`'s main SQLite database is a file path or a confirmed in-memory/temp DB.

    Fails closed with `ParquetStoreError` if `PRAGMA database_list` fails (e.g., denied by an authorizer),
    if no `'main'` database row is returned, or if a reported file path is not an accessible regular file.
    """
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except sqlite3.Error as exc:
        raise ParquetStoreError([
            "cannot inspect SQLite main database path via PRAGMA database_list (%s): "
            "refusing to export without knowing whether the connection is file-backed" % exc
        ])
    main_found = False
    main_filename = None
    for row in rows:
        if len(row) >= 3 and row[1] == "main":
            main_found = True
            main_filename = row[2]
            break
    if not main_found:
        raise ParquetStoreError([
            "PRAGMA database_list returned no 'main' database entry: "
            "refusing to export from an unverified SQLite connection"
        ])
    if main_filename == "" or main_filename == ":memory:":
        return ("memory", None)
    if not isinstance(main_filename, str) or not os.path.isfile(main_filename):
        raise ParquetStoreError([
            "SQLite main database path %r is not an accessible regular file: "
            "refusing to fall back to the caller's connection" % (main_filename,)
        ])
    return ("file", main_filename)


def _refuse_open_transaction(conn):
    """Fail closed if a caller passes a SQLite connection with an open transaction (never commit or roll back)."""
    if REQUIRE_COMMITTED_SOURCE and getattr(conn, "in_transaction", False):
        raise ParquetStoreError([
            "cannot export from a SQLite connection with an open transaction: "
            "commit or roll back first, or pass the database file path"
        ])


def _snapshot_sqlite(conn):
    """Read approved rows, holds, dictionary and store revision inside one SQLite snapshot."""
    own_tx = not conn.in_transaction
    if own_tx:
        conn.execute("BEGIN")
    try:
        approved_sql = (
            "SELECT " + ", ".join(APPROVED_COLUMNS) + " FROM store WHERE approval = 'approved' "
            "ORDER BY " + ", ".join(SORT_COLUMNS)
        )
        approved_rows = conn.execute(approved_sql).fetchall()
        holds_sql = "SELECT " + ", ".join(HOLDS_COLUMNS) + " FROM holds ORDER BY hold_id"
        holds_rows = conn.execute(holds_sql).fetchall()

        dict_cols = ("attr",) + k.SEED_TERM_ATTRS + ("approval",)
        dict_sql = "SELECT " + ", ".join(_safe_ident(c) for c in dict_cols) + " FROM dictionary ORDER BY attr"
        dict_rows = conn.execute(dict_sql).fetchall()
        dictionary = {r[0]: dict(zip(dict_cols, r)) for r in dict_rows}

        max_stmt_id = conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store").fetchone()[0]
        max_hold_id = conn.execute("SELECT IFNULL(MAX(hold_id), 0) FROM holds").fetchone()[0]
        max_store_time = conn.execute(k.LATEST_STORE_TIME_SQL).fetchone()[0]
        max_time = conn.execute(k.LATEST_TIME_SQL).fetchone()[0]
        pending_proposals = conn.execute(
            "SELECT COUNT(*) FROM current WHERE approval = 'proposed'"
        ).fetchone()[0]
        rejected_rows = conn.execute(
            "SELECT COUNT(*) FROM store WHERE approval = 'rejected'"
        ).fetchone()[0]
        user_version = conn.execute("PRAGMA user_version").fetchone()[0]
        rules = dict(conn.execute("SELECT name, value FROM store_rules").fetchall())
    finally:
        if own_tx:
            conn.execute("COMMIT")

    revision = {
        "store_version": user_version,
        "same_time": rules.get("same_time", getattr(conn, "same_time", k.SETTINGS["same_time_rule"])),
        "approval_rule": rules.get("approval", getattr(conn, "approval", k.SETTINGS["approval_rule"])),
        "max_stmt_id": max_stmt_id,
        "max_hold_id": max_hold_id,
        "max_store_time": max_store_time,
        "max_time": max_time,
        "approved_row_count": len(approved_rows),
        "holds_row_count": len(holds_rows),
        "pending_proposal_count": pending_proposals,
        "rejected_row_count": rejected_rows,
    }
    return approved_rows, holds_rows, dictionary, revision


def _column_meta(schema):
    return {name: {"type": typ, "meaning": why} for name, typ, why in schema}


def _copy_parquet(dcon, table_name, cols, order_sql, dst_path, kv_payload, *, compression, row_group_size, bloom_fpr):
    kv_lit = _sql_str(_canonical_json(kv_payload))
    cols_sql = ", ".join('"%s"' % c for c in cols)
    opts = [
        "FORMAT PARQUET",
        "COMPRESSION %s" % compression.upper(),
        "ROW_GROUP_SIZE %d" % int(row_group_size),
    ]
    if bloom_fpr and bloom_fpr > 0:
        opts.append("BLOOM_FILTER_FALSE_POSITIVE_RATIO %s" % float(bloom_fpr))
    opts.append("KV_METADATA {%s: %s}" % (KV_KEY, kv_lit))
    sql = 'COPY (SELECT %s FROM "%s" ORDER BY %s) TO %s (%s)' % (
        cols_sql, table_name, order_sql, _sql_path(dst_path), ", ".join(opts)
    )
    dcon.execute(sql)


def read_kv_metadata(parquet_path, dcon=None):
    """Read and parse the DERPYBase JSON payload from a Parquet file's footer via DuckDB."""
    duckdb = _import_duckdb()
    own = dcon is None
    con = duckdb.connect() if own else dcon
    try:
        rows = con.execute(
            "SELECT key, value FROM parquet_kv_metadata(?)",
            [Path(parquet_path).resolve().as_posix()],
        ).fetchall()
    finally:
        if own:
            con.close()
    key_bytes = KV_KEY.encode("utf-8")
    for k_raw, v_raw in rows:
        k_b = bytes(k_raw) if not isinstance(k_raw, bytes) else k_raw
        if k_b == key_bytes:
            v_b = bytes(v_raw) if not isinstance(v_raw, bytes) else v_raw
            try:
                return json.loads(v_b.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as e:
                raise ParquetStoreError(["corrupt KV_METADATA in %s: %s" % (parquet_path, e)])
    raise ParquetStoreError(["missing %r KV_METADATA key in %s" % (KV_KEY, parquet_path)])


def _file_stats(dcon, parquet_path, rel_path, row_count, entity_kind=None):
    sha = _sha256_file(parquet_path)
    byte_size = os.path.getsize(parquet_path)
    rg_rows = dcon.execute(
        "SELECT COUNT(DISTINCT row_group_id) FROM parquet_metadata(%s)" % _sql_path(parquet_path)
    ).fetchone()[0]
    entry = {
        "path": rel_path,
        "row_count": row_count,
        "byte_size": byte_size,
        "sha256": sha,
        "row_groups": int(rg_rows),
    }
    if entity_kind is not None:
        entry["entity_kind"] = entity_kind
        mm = dcon.execute(
            "SELECT MIN(attr), MAX(attr) FROM read_parquet(%s)" % _sql_path(parquet_path)
        ).fetchone()
        entry["min_attr"] = mm[0]
        entry["max_attr"] = mm[1]
    return entry


def _manifest_digest(manifest):
    body = {k_: v for k_, v in manifest.items() if k_ != "manifest_digest"}
    return _sha256_bytes(_canonical_json(body).encode("utf-8"))


def _except_all_counts(dcon, left_table, right_table, cols):
    cols_sql = ", ".join('"%s"' % c for c in cols)
    l_minus_r = dcon.execute(
        "SELECT COUNT(*) FROM (SELECT %s FROM %s EXCEPT ALL SELECT %s FROM %s)" % (cols_sql, left_table, cols_sql, right_table)
    ).fetchone()[0]
    r_minus_l = dcon.execute(
        "SELECT COUNT(*) FROM (SELECT %s FROM %s EXCEPT ALL SELECT %s FROM %s)" % (cols_sql, right_table, cols_sql, left_table)
    ).fetchone()[0]
    return int(l_minus_r), int(r_minus_l)


def _resolve_under(root, rel_path):
    """Resolve a manifest relative path safely under `root`, refusing traversal or symlinks outside `root`."""
    if not isinstance(rel_path, str) or not rel_path or rel_path.startswith(("/", "\\")) or ".." in Path(rel_path).parts:
        raise ParquetStoreError(["unsafe manifest path: %r" % (rel_path,)])
    root_res = Path(root).resolve()
    full = (root_res / rel_path).resolve()
    try:
        full.relative_to(root_res)
    except ValueError:
        raise ParquetStoreError(["manifest path %r escapes store root %s" % (rel_path, root_res)])
    return full


def _read_parquet_list_sql(paths):
    return "read_parquet([" + ", ".join(_sql_path(p) for p in paths) + "])"


def _open_sqlite_readonly(path):
    """Open an existing DERPYBase SQLite store strictly read-only without creating or initializing files."""
    if str(path) == ":memory:":
        raise ParquetStoreError(["cannot open ':memory:' by path; pass an open SQLite connection instead"])
    p = Path(path)
    if not p.is_file():
        raise ParquetStoreError(["SQLite store does not exist: %s" % path])
    uri = p.resolve().as_uri() + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=k.BUSY_MS / 1000, factory=k.Store)
    except sqlite3.Error as e:
        raise ParquetStoreError(["cannot open SQLite store %s read-only: %s" % (path, e)])
    try:
        conn.real_clock = False
        conn.same_time = k.SETTINGS["same_time_rule"]
        conn.approval = k.SETTINGS["approval_rule"]
        conn.execute("PRAGMA query_only = ON")
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version != k.STORE_VERSION:
            raise ParquetStoreError([
                "%s is not an initialized derpybase_mini v%d store (schema version %d)"
                % (path, k.STORE_VERSION, version)
            ])
        objs = {
            (row[0], row[1])
            for row in conn.execute("SELECT type, name FROM sqlite_master WHERE type IN ('table', 'view')").fetchall()
        }
        missing_tables = [t for t in _REQUIRED_SQLITE_TABLES if ("table", t) not in objs]
        missing_views = [v for v in _REQUIRED_SQLITE_VIEWS if ("view", v) not in objs]
        if missing_tables or missing_views:
            raise ParquetStoreError([
                "%s is missing required derpybase_mini schema objects (tables=%s, views=%s)"
                % (path, missing_tables, missing_views)
            ])
        store_cols = tuple(r[1] for r in conn.execute("PRAGMA table_info(store)").fetchall())
        holds_cols = tuple(r[1] for r in conn.execute("PRAGMA table_info(holds)").fetchall())
        if store_cols != APPROVED_COLUMNS or holds_cols != HOLDS_COLUMNS:
            raise ParquetStoreError(["%s schema columns do not match expected store/holds contract" % path])
        rules = dict(conn.execute("SELECT name, value FROM store_rules").fetchall())
        if "same_time" in rules:
            conn.same_time = rules["same_time"]
        if "approval" in rules:
            conn.approval = rules["approval"]
    except ParquetStoreError:
        conn.close()
        raise
    except sqlite3.Error as e:
        conn.close()
        raise ParquetStoreError(["%s is not a valid derpybase_mini SQLite store: %s" % (path, e)])
    except BaseException:
        conn.close()
        raise
    return conn


def _ensure_lock_file(lock_path):
    """Create a 1-byte advisory lock file if it does not yet exist (avoids first-open writes on Windows)."""
    p = Path(lock_path)
    try:
        if p.is_file() and p.stat().st_size > 0:
            return
    except OSError:
        pass
    try:
        fd = os.open(str(p), os.O_CREAT | os.O_RDWR, 0o644)
    except OSError:
        return
    try:
        if os.fstat(fd).st_size == 0:
            os.write(fd, b"0")
    except OSError:
        pass
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def _replace_file(src, dst):
    """Atomically replace `dst` with `src`, tolerating brief Windows sharing transients from unpinned readers."""
    if os.name != "nt":
        os.replace(src, dst)
        return
    for attempt in range(25):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt == 24:
                raise
            time.sleep(0.02)


class _FileLock:
    """Exclusive cross-thread and cross-process advisory lock backed by an OS-locked file."""

    def __init__(self, out_root, lock_filename, *, label, timeout=30.0, create_root=True, error_hint=""):
        self.root = Path(out_root).resolve()
        self.lock_path = self.root / lock_filename
        self.label = label
        self.timeout = float(timeout)
        self.create_root = bool(create_root)
        self.error_hint = error_hint
        self._tlock = None
        self._fd = None

    def __enter__(self):
        tid = threading.get_ident()
        lock_key = self.lock_path
        with _LOCK_GUARD:
            if _THREAD_LOCK_OWNER.get(lock_key) == tid:
                raise ParquetStoreError(["concurrent re-entrant %s in progress for %s" % (self.label, self.root)])
            tlock = _PATH_LOCKS.get(lock_key)
            if tlock is None:
                tlock = threading.Lock()
                _PATH_LOCKS[lock_key] = tlock
        deadline = time.monotonic() + self.timeout
        acquired = tlock.acquire(timeout=max(0.0, self.timeout))
        if not acquired:
            raise ParquetStoreError(["timed out waiting for %s on %s" % (self.label, self.root)])
        self._tlock = tlock
        try:
            if self.create_root:
                try:
                    self.root.mkdir(parents=True, exist_ok=True)
                except OSError as exc:
                    raise ParquetStoreError([
                        "failed to create directory for %s at %s: %s%s"
                        % (self.label, self.root, exc, self.error_hint)
                    ])
            try:
                fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o644)
            except OSError as exc:
                raise ParquetStoreError([
                    "failed to open %s file %s: %s%s"
                    % (self.label, self.lock_path, exc, self.error_hint)
                ])
            try:
                if os.name == "nt":
                    if os.fstat(fd).st_size == 0:
                        written = os.write(fd, b"0")
                        if written != 1:
                            raise OSError(errno.ENOSPC, "short write on lock file")
                    while True:
                        try:
                            os.lseek(fd, 0, os.SEEK_SET)
                            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                            break
                        except OSError as exc:
                            if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                                raise ParquetStoreError([
                                    "failed to acquire cross-process %s on %s: %s%s"
                                    % (self.label, self.root, exc, self.error_hint)
                                ])
                            if time.monotonic() >= deadline:
                                raise ParquetStoreError([
                                    "timed out waiting for cross-process %s on %s" % (self.label, self.root)
                                ])
                            time.sleep(0.02)
                else:
                    while True:
                        try:
                            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            break
                        except BlockingIOError:
                            if time.monotonic() >= deadline:
                                raise ParquetStoreError([
                                    "timed out waiting for cross-process %s on %s" % (self.label, self.root)
                                ])
                            time.sleep(0.02)
                        except OSError as exc:
                            if exc.errno in (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK):
                                if time.monotonic() >= deadline:
                                    raise ParquetStoreError([
                                        "timed out waiting for cross-process %s on %s" % (self.label, self.root)
                                    ])
                                time.sleep(0.02)
                                continue
                            raise ParquetStoreError([
                                "failed to acquire cross-process %s on %s: %s%s"
                                % (self.label, self.root, exc, self.error_hint)
                            ])
            except ParquetStoreError:
                os.close(fd)
                raise
            except OSError as exc:
                os.close(fd)
                raise ParquetStoreError([
                    "failed to initialize cross-process %s on %s: %s%s"
                    % (self.label, self.root, exc, self.error_hint)
                ])
            except BaseException:
                os.close(fd)
                raise
            self._fd = fd
            with _LOCK_GUARD:
                _THREAD_LOCK_OWNER[lock_key] = tid
        except BaseException:
            self._tlock.release()
            self._tlock = None
            raise
        return self

    def __exit__(self, *_exc):
        try:
            with _LOCK_GUARD:
                if _THREAD_LOCK_OWNER.get(self.lock_path) == threading.get_ident():
                    _THREAD_LOCK_OWNER.pop(self.lock_path, None)
            if self._fd is not None:
                try:
                    if os.name == "nt":
                        os.lseek(self._fd, 0, os.SEEK_SET)
                        msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl.flock(self._fd, fcntl.LOCK_UN)
                except OSError:
                    pass
                try:
                    os.close(self._fd)
                finally:
                    self._fd = None
        finally:
            if self._tlock is not None:
                self._tlock.release()
                self._tlock = None


class _PublishLock(_FileLock):
    """Exclusive cross-thread and cross-process lock serializing snapshot promotion, manifest swap and pruning."""

    def __init__(self, out_root, timeout=30.0):
        super().__init__(out_root, LOCK_FILE, label="publish lock", timeout=timeout, create_root=True)


class _PruneLock(_FileLock):
    """Exclusive cross-thread and cross-process lock serializing reader manifest-select-through-pin against pruning.

    Lock hierarchy: `_PublishLock` (outer) -> `_PruneLock` (inner). Readers acquire only `_PruneLock`
    briefly while selecting `manifest.json` and registering their OS-locked pin files, so publishers
    never block readers during SQLite read / Parquet write and pruners can never delete a generation
    between manifest selection and pin acquisition.
    """

    def __init__(self, out_root, timeout=30.0, *, create_root=False, error_hint=""):
        super().__init__(
            out_root,
            PRUNE_LOCK_FILE,
            label="reader/prune lock",
            timeout=timeout,
            create_root=create_root,
            error_hint=error_hint,
        )


def _pin_generations(gen_dirs):
    with _PIN_GUARD:
        for d in gen_dirs:
            _PINNED_GENERATIONS[d] += 1


def _unpin_generations(gen_dirs):
    with _PIN_GUARD:
        for d in gen_dirs:
            cur = _PINNED_GENERATIONS.get(d, 0)
            if cur <= 1:
                _PINNED_GENERATIONS.pop(d, None)
            else:
                _PINNED_GENERATIONS[d] = cur - 1


def _acquire_reader_pin_file(gen_dir):
    """Acquire an OS-backed exclusive lock on a per-reader pin file inside `gen_dir/.readers/`.

    Because the OS automatically releases byte-range/flock locks if a reader process crashes,
    `prune_generations()` in another process can distinguish live local readers from crashed ones.
    Fails closed with `ParquetStoreError` on any mkdir, open, write or lock error and cleans up
    partial state so transient I/O errors never silently leave a reader unprotected.
    """
    pins_dir = Path(gen_dir) / READER_PINS_DIR
    try:
        pins_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ParquetStoreError([
            "failed to create reader pin directory %s: %s "
            "(pass allow_unpinned=True only for explicitly offline read-only stores)" % (pins_dir, exc)
        ])
    pin_path = pins_dir / ("pin-%d-%s.lock" % (os.getpid(), uuid.uuid4().hex[:12]))
    try:
        fd = os.open(str(pin_path), os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o644)
    except OSError as exc:
        raise ParquetStoreError([
            "failed to create reader pin file %s: %s "
            "(pass allow_unpinned=True only for explicitly offline read-only stores)" % (pin_path, exc)
        ])
    locked = False
    try:
        written = os.write(fd, b"1")
        if written != 1:
            raise OSError(errno.ENOSPC, "short write on reader pin file")
        os.lseek(fd, 0, os.SEEK_SET)
        if os.name == "nt":
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        locked = True
    except BaseException as exc:
        if locked:
            try:
                if os.name == "nt":
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        try:
            os.close(fd)
        finally:
            try:
                pin_path.unlink(missing_ok=True)
            except OSError:
                pass
        if isinstance(exc, OSError):
            raise ParquetStoreError([
                "failed to write or lock reader pin file %s: %s "
                "(pass allow_unpinned=True only for explicitly offline read-only stores)" % (pin_path, exc)
            ])
        raise
    return (fd, pin_path)


def _release_reader_pin_file(handle):
    if handle is None:
        return
    fd, pin_path = handle
    try:
        if os.name == "nt":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass
    try:
        os.close(fd)
    except OSError:
        pass
    try:
        pin_path.unlink(missing_ok=True)
    except OSError:
        pass


def _has_live_cross_process_pins(gen_dir):
    """Return True if any live local process holds an OS lock in `gen_dir/.readers/`; cleans up orphaned pins."""
    pins_dir = Path(gen_dir) / READER_PINS_DIR
    if not pins_dir.is_dir():
        return False
    try:
        entries = list(pins_dir.iterdir())
    except OSError:
        return True
    now = time.time()
    for entry in entries:
        if not entry.name.startswith("pin-") or not entry.name.endswith(".lock"):
            continue
        try:
            fd = os.open(str(entry), os.O_RDWR)
        except FileNotFoundError:
            continue
        except OSError:
            return True
        locked = False
        try:
            st = os.fstat(fd)
            if st.st_size == 0 and (now - st.st_mtime) < 5.0:
                return True
            if st.st_size == 0:
                os.write(fd, b"1")
            os.lseek(fd, 0, os.SEEK_SET)
            try:
                if os.name == "nt":
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = True
            except (OSError, BlockingIOError):
                return True
        finally:
            if locked:
                try:
                    if os.name == "nt":
                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
            try:
                os.close(fd)
            except OSError:
                pass
        # Lock succeeded: the pin file was orphaned by a crashed process; remove it and keep scanning.
        try:
            entry.unlink(missing_ok=True)
        except OSError:
            pass
    return False


def _is_generation_pinned(gen_dir):
    resolved = Path(gen_dir).resolve()
    with _PIN_GUARD:
        if _PINNED_GENERATIONS.get(resolved, 0) > 0:
            return True
    return _has_live_cross_process_pins(resolved)


def _fsync_dir(path):
    if os.name == "nt":
        return
    try:
        dfd = os.open(str(path), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(dfd)
    except OSError:
        pass
    finally:
        os.close(dfd)


def _prune_generations_locked(out_root, *, keep_generations=1, lock_timeout=30.0):
    """Prune unreferenced generations under `_PublishLock` + `_PruneLock`. Never touches staging or pinned readers."""
    if keep_generations < 1:
        raise ParquetStoreError(["keep_generations must be >= 1, got %r" % (keep_generations,)])
    root = Path(out_root).resolve()
    if not (root / MANIFEST_FILE).is_file():
        raise ParquetStoreError(["missing manifest %s" % (root / MANIFEST_FILE)])
    with _PruneLock(root, timeout=lock_timeout, create_root=False):
        manifest = load_manifest(root, verify_digests=False)
        live_gen = manifest.get("generation")
        gens_root = root / GENERATIONS_DIR
        if not gens_root.is_dir():
            return {"live": live_gen, "kept": [live_gen] if live_gen else [], "removed": [], "skipped_pinned": []}

        live_dirs = set()
        for entry in list(manifest["approved_files"]) + [manifest["holds_file"]]:
            full = _resolve_under(root, entry["path"])
            try:
                rel_parts = full.relative_to(gens_root.resolve()).parts
                if rel_parts:
                    live_dirs.add(rel_parts[0])
            except ValueError:
                pass
        if live_gen:
            live_dirs.add(live_gen)

        candidates = []
        for child in gens_root.iterdir():
            if not child.is_dir():
                continue
            if child.name in live_dirs:
                continue
            try:
                mtime = child.stat().st_mtime_ns
            except OSError:
                mtime = 0
            candidates.append((mtime, child.name, child))

        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        extra_keep = max(0, int(keep_generations) - 1)
        kept = sorted(live_dirs)
        removed = []
        skipped_pinned = []
        for idx, (_mtime, name, child) in enumerate(candidates):
            if idx < extra_keep:
                kept.append(name)
                continue
            if _is_generation_pinned(child):
                skipped_pinned.append(name)
                kept.append(name)
                continue
            try:
                shutil.rmtree(child)
                removed.append(name)
            except OSError:
                skipped_pinned.append(name)
                kept.append(name)
        return {"live": live_gen, "kept": kept, "removed": removed, "skipped_pinned": skipped_pinned}


def prune_generations(out_dir, *, keep_generations=1, lock_timeout=30.0):
    """Explicit maintenance pruning of unreferenced old Parquet generations under the exclusive publish lock.

    Retains the live generation in `manifest.json`, the newest `keep_generations - 1` prior generations,
    any generation currently pinned by an open `ParquetStore` handle in this or another local process
    (via OS-locked files in `generations/<id>/.readers/`), and never touches active `staging/`
    directories. Serializes generation checks and deletion against concurrent reader opens via
    `.prune.lock`. For read-only or shared network mounts where readers cannot write local pin files,
    run explicit pruning offline after readers have closed.
    """
    out_root = Path(out_dir).resolve()
    with _PublishLock(out_root, timeout=lock_timeout):
        return _prune_generations_locked(out_root, keep_generations=keep_generations, lock_timeout=lock_timeout)


def export_store(conn_or_path, out_dir, *, row_group_size=None, compression=None, bloom_fpr=None,
                 verify=True, prune_old=DEFAULT_PRUNE_OLD, lock_timeout=30.0):
    """Export all approved store rows and holds from SQLite to sorted Parquet files + atomic manifest.

    Rows are partitioned by entity kind and explicitly sorted by:
      (attr, entity, valid_from NULLS FIRST, learned_at, stmt_id)

    When `verify=True` (default), acquires the exclusive destination publish lock before reading the
    SQLite snapshot so competing writers are strictly ordered and an older export can never replace a
    newer snapshot. Builds and verifies full-table `EXCEPT ALL` in both directions plus `KV_METADATA`
    in an isolated staging directory before promoting the generation and atomically swapping
    `manifest.json`. Prior generations are retained by default (`prune_old=False`) so open readers
    never lose their backing files; run `prune_generations()` during explicit maintenance to reclaim
    older snapshots.
    """
    duckdb = _import_duckdb()
    comp = (compression or DEFAULT_COMPRESSION).lower()
    if comp not in SAFE_COMPRESSION:
        raise ParquetStoreError(["unsupported Parquet compression %r (use one of %s)" % (comp, sorted(SAFE_COMPRESSION))])
    rgs = int(row_group_size if row_group_size is not None else DEFAULT_ROW_GROUP_SIZE)
    if rgs < 1:
        raise ParquetStoreError(["row_group_size must be >= 1, got %r" % (rgs,)])
    bfpr = float(DEFAULT_BLOOM_FPR if bloom_fpr is None else bloom_fpr)

    own_conn = isinstance(conn_or_path, (str, os.PathLike))
    if own_conn:
        # Fail closed before creating out_dir or acquiring .publish.lock if the SQLite source is missing/invalid.
        probe_conn = _open_sqlite_readonly(conn_or_path)
        probe_conn.close()
    else:
        # Fail closed before creating out_dir or touching manifest.json on open tx or unverified source path.
        _refuse_open_transaction(conn_or_path)
        if REQUIRE_VERIFIED_SOURCE_PATH:
            src_kind, src_file = _inspect_sqlite_main_db(conn_or_path)
            if src_kind == "file":
                probe_conn = _open_sqlite_readonly(src_file)
                probe_conn.close()

    out_root = Path(out_dir).resolve()
    with _PublishLock(out_root, timeout=lock_timeout):
        if own_conn:
            conn = _open_sqlite_readonly(conn_or_path)
            close_conn = True
        else:
            _refuse_open_transaction(conn_or_path)
            src_kind, db_file = _inspect_sqlite_main_db(conn_or_path)
            if src_kind == "file":
                # Open a fresh read-only connection under the publish lock so even an unconsumed cursor on a
                # file-backed WAL connection cannot publish a stale snapshot.
                conn = _open_sqlite_readonly(db_file)
                close_conn = True
            else:
                conn = conn_or_path
                close_conn = False
        try:
            approved_rows, holds_rows, dictionary, revision = _snapshot_sqlite(conn)
        finally:
            if close_conn:
                conn.close()

        dict_digest = _sha256_bytes(_canonical_json(dictionary).encode("utf-8"))
        out_root.mkdir(parents=True, exist_ok=True)
        _ensure_lock_file(out_root / PRUNE_LOCK_FILE)
        gen_id = "gen-%08d-%s" % (revision["max_stmt_id"], uuid.uuid4().hex[:12])
        gen_rel = "%s/%s" % (GENERATIONS_DIR, gen_id)
        stage_dir = out_root / STAGING_DIR / gen_id
        stage_eav_dir = stage_dir / EAV_DIR
        gen_dir = out_root / GENERATIONS_DIR / gen_id
        stage_eav_dir.mkdir(parents=True, exist_ok=True)

        by_kind = defaultdict(list)
        for row in approved_rows:
            by_kind[_entity_kind(row[1])].append(row)

        promoted = False
        replacing = False
        published = False
        tmp_manifest = None
        dcon = duckdb.connect()
        try:
            try:
                dcon.execute("SET preserve_insertion_order = true")
                dcon.execute("SET threads = 1")
                approved_entries = []
                staged_approved_paths = []
                approved_col_meta = _column_meta(APPROVED_SCHEMA)

                if by_kind:
                    for kind in sorted(by_kind):
                        kind_rows = by_kind[kind]
                        table_name = "_stage_kind"
                        drop_sql = "DROP TABLE IF EXISTS %s" % _safe_ident(table_name)
                        dcon.execute(drop_sql)
                        _load_rows(dcon, table_name, APPROVED_SCHEMA, kind_rows)
                        attrs_in_kind = sorted({r[2] for r in kind_rows})
                        kind_dict = {a: dictionary[a] for a in attrs_in_kind if a in dictionary}
                        fname = _kind_filename(kind)
                        dst = stage_eav_dir / fname
                        rel = "%s/%s/%s" % (gen_rel, EAV_DIR, fname)
                        kv = {
                            "format": FORMAT_NAME,
                            "format_version": FORMAT_VERSION,
                            "table": "store_approved",
                            "entity_kind": kind,
                            "sort_order": list(SORT_ORDER_LABELS),
                            "columns": approved_col_meta,
                            "dictionary": kind_dict,
                            "dictionary_digest": dict_digest,
                            "store_revision": revision,
                            "row_count": len(kind_rows),
                        }
                        _copy_parquet(dcon, table_name, APPROVED_COLUMNS, SORT_ORDER_SQL, dst, kv,
                                      compression=comp, row_group_size=rgs, bloom_fpr=bfpr)
                        approved_entries.append(_file_stats(dcon, dst, rel, len(kind_rows), entity_kind=kind))
                        staged_approved_paths.append(dst)
                else:
                    table_name = "_stage_empty"
                    _load_rows(dcon, table_name, APPROVED_SCHEMA, [])
                    dst = stage_dir / EMPTY_APPROVED_FILE
                    rel = "%s/%s" % (gen_rel, EMPTY_APPROVED_FILE)
                    kv = {
                        "format": FORMAT_NAME,
                        "format_version": FORMAT_VERSION,
                        "table": "store_approved",
                        "entity_kind": None,
                        "sort_order": list(SORT_ORDER_LABELS),
                        "columns": approved_col_meta,
                        "dictionary": {},
                        "dictionary_digest": dict_digest,
                        "store_revision": revision,
                        "row_count": 0,
                    }
                    _copy_parquet(dcon, table_name, APPROVED_COLUMNS, SORT_ORDER_SQL, dst, kv,
                                  compression=comp, row_group_size=rgs, bloom_fpr=0)
                    entry = _file_stats(dcon, dst, rel, 0)
                    entry["entity_kind"] = None
                    entry["min_attr"] = None
                    entry["max_attr"] = None
                    approved_entries.append(entry)
                    staged_approved_paths.append(dst)

                # Export holds table alongside approved rows so open/carried holds query identically on DuckDB.
                _load_rows(dcon, "_stage_holds", HOLDS_SCHEMA, holds_rows)
                holds_dst = stage_dir / HOLDS_FILE
                holds_rel = "%s/%s" % (gen_rel, HOLDS_FILE)
                holds_kv = {
                    "format": FORMAT_NAME,
                    "format_version": FORMAT_VERSION,
                    "table": "holds",
                    "entity_kind": None,
                    "sort_order": ["hold_id"],
                    "columns": _column_meta(HOLDS_SCHEMA),
                    "dictionary_digest": dict_digest,
                    "store_revision": revision,
                    "row_count": len(holds_rows),
                }
                _copy_parquet(dcon, "_stage_holds", HOLDS_COLUMNS, "hold_id ASC NULLS FIRST", holds_dst, holds_kv,
                              compression=comp, row_group_size=rgs, bloom_fpr=0)
                holds_entry = _file_stats(dcon, holds_dst, holds_rel, len(holds_rows))

                verified_info = None
                if verify:
                    vcon = duckdb.connect()
                    try:
                        _load_rows(vcon, "_sqlite_approved", APPROVED_SCHEMA, approved_rows)
                        _load_rows(vcon, "_sqlite_holds", HOLDS_SCHEMA, holds_rows)
                        vcon.execute("CREATE TEMP VIEW _pq_approved AS SELECT %s FROM %s"
                                     % (", ".join('"%s"' % c for c in APPROVED_COLUMNS), _read_parquet_list_sql(staged_approved_paths)))
                        vcon.execute("CREATE TEMP VIEW _pq_holds AS SELECT %s FROM read_parquet(%s)"
                                     % (", ".join('"%s"' % c for c in HOLDS_COLUMNS), _sql_path(holds_dst)))
                        a_sm, a_ms = _except_all_counts(vcon, "_sqlite_approved", "_pq_approved", APPROVED_COLUMNS)
                        h_sm, h_ms = _except_all_counts(vcon, "_sqlite_holds", "_pq_holds", HOLDS_COLUMNS)
                        if a_sm or a_ms or h_sm or h_ms:
                            raise ParquetStoreError([
                                "EXCEPT ALL verification failed (approved sqlite-parquet=%d parquet-sqlite=%d; "
                                "holds sqlite-parquet=%d parquet-sqlite=%d)" % (a_sm, a_ms, h_sm, h_ms)
                            ])
                        for e, spath in zip(approved_entries, staged_approved_paths):
                            meta = read_kv_metadata(spath, dcon=vcon)
                            if meta.get("row_count") != e["row_count"] or meta.get("entity_kind") != e["entity_kind"]:
                                raise ParquetStoreError(["KV_METADATA mismatch in %s" % e["path"]])
                        hmeta = read_kv_metadata(holds_dst, dcon=vcon)
                        if hmeta.get("row_count") != holds_entry["row_count"] or hmeta.get("table") != "holds":
                            raise ParquetStoreError(["KV_METADATA mismatch in %s" % holds_rel])
                        verified_info = {
                            "approved_sqlite_minus_parquet": a_sm,
                            "approved_parquet_minus_sqlite": a_ms,
                            "holds_sqlite_minus_parquet": h_sm,
                            "holds_parquet_minus_sqlite": h_ms,
                        }
                    finally:
                        vcon.close()
            finally:
                dcon.close()

            manifest = {
                "format": FORMAT_NAME,
                "format_version": FORMAT_VERSION,
                "generation": gen_id,
                "sort_order": list(SORT_ORDER_LABELS),
                "compression": comp,
                "row_group_size": rgs,
                "store_revision": revision,
                "dictionary_digest": dict_digest,
                "approved_files": approved_entries,
                "holds_file": holds_entry,
                "verified": verified_info,
            }
            manifest["manifest_digest"] = _manifest_digest(manifest)
            payload = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=True) + "\n"

            (out_root / GENERATIONS_DIR).mkdir(parents=True, exist_ok=True)
            os.rename(stage_dir, gen_dir)
            promoted = True
            _fsync_dir(out_root / GENERATIONS_DIR)

            tmp_manifest = out_root / (".%s.%s.tmp" % (MANIFEST_FILE, uuid.uuid4().hex[:8]))
            with open(tmp_manifest, "w", encoding="utf-8", newline="\n") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())

            # Once os.replace begins, never delete gen_dir on BaseException: the swap may have committed.
            replacing = True
            _replace_file(tmp_manifest, out_root / MANIFEST_FILE)
            published = True
            _fsync_dir(out_root)

            if prune_old:
                _prune_generations_locked(out_root, keep_generations=1, lock_timeout=lock_timeout)
        except BaseException:
            if tmp_manifest is not None and not published:
                try:
                    tmp_manifest.unlink(missing_ok=True)
                except OSError:
                    pass
            if not promoted:
                shutil.rmtree(stage_dir, ignore_errors=True)
            elif not replacing:
                shutil.rmtree(gen_dir, ignore_errors=True)
            raise

    return manifest


def _verify_manifest_files(root, manifest, *, verify_digests=True):
    approved_files = manifest.get("approved_files")
    holds_file = manifest.get("holds_file")
    for entry in list(approved_files) + [holds_file]:
        full = _resolve_under(root, entry.get("path"))
        if not full.is_file():
            raise ParquetStoreError(["missing Parquet file %s" % entry.get("path")])
        if verify_digests:
            actual_size = full.stat().st_size
            if actual_size != entry.get("byte_size"):
                raise ParquetStoreError(["size mismatch for %s: expected %r, got %d"
                                         % (entry["path"], entry.get("byte_size"), actual_size)])
            actual_sha = _sha256_file(full)
            if actual_sha != entry.get("sha256"):
                raise ParquetStoreError(["SHA-256 mismatch for %s: expected %s, got %s"
                                         % (entry["path"], entry.get("sha256"), actual_sha)])


def load_manifest(out_dir, *, verify_digests=True):
    """Load and verify `manifest.json` (and, by default, every file's SHA-256 digest and size)."""
    root = Path(out_dir).resolve()
    mpath = root / MANIFEST_FILE
    if not mpath.is_file():
        raise ParquetStoreError(["missing manifest %s" % mpath])
    try:
        manifest = None
        for attempt in range(25 if os.name == "nt" else 1):
            try:
                with open(mpath, encoding="utf-8") as f:
                    manifest = json.load(f)
                break
            except PermissionError:
                if os.name != "nt" or attempt == 24:
                    raise
                time.sleep(0.02)
    except (OSError, ValueError) as e:
        raise ParquetStoreError(["unreadable manifest %s: %s" % (mpath, e)])
    if not isinstance(manifest, dict):
        raise ParquetStoreError(["manifest %s must be a JSON object" % mpath])
    if manifest.get("format") != FORMAT_NAME or manifest.get("format_version") != FORMAT_VERSION:
        raise ParquetStoreError(["unsupported Parquet store format %r v%r"
                                 % (manifest.get("format"), manifest.get("format_version"))])
    want_digest = manifest.get("manifest_digest")
    if not want_digest or want_digest != _manifest_digest(manifest):
        raise ParquetStoreError(["manifest digest mismatch in %s (file may have been edited)" % mpath])

    approved_files = manifest.get("approved_files")
    holds_file = manifest.get("holds_file")
    if not isinstance(approved_files, list) or not approved_files or not isinstance(holds_file, dict):
        raise ParquetStoreError(["manifest %s is missing approved_files or holds_file" % mpath])

    _verify_manifest_files(root, manifest, verify_digests=verify_digests)
    return manifest


def _normalize_read_time(recorded_at, max_time):
    """Bring `recorded_at` to the store's UTC timestamp shape, matching `derpybase_mini._read_time`."""
    if not isinstance(recorded_at, str) or not k.TIME_RE.fullmatch(recorded_at) or not k._real_time(recorded_at):
        raise ParquetStoreError(["recorded time %r isn't a real UTC time of the form YYYY-MM-DDTHH:MMZ (or with seconds)"
                                 % (recorded_at,)])
    if max_time and len(max_time) != len(recorded_at):
        return recorded_at[:16] + "Z" if len(max_time) == 17 else recorded_at[:16] + ":00Z"
    return recorded_at


class ParquetStore:
    """Verified read-only DuckDB handle over a sorted Parquet store snapshot."""

    def __init__(self, out_dir, *, verify_digests=True, allow_unpinned=not REQUIRE_READER_PIN_DEFAULT,
                 lock_timeout=30.0):
        duckdb = _import_duckdb()
        self.root = Path(out_dir).resolve()
        self.con = None
        self.allow_unpinned = bool(allow_unpinned)
        self.pinned = False
        self._pinned_dirs = ()
        self._pin_handles = []
        self.manifest = None
        self.approved_paths = []
        self.holds_path = None

        if not (self.root / MANIFEST_FILE).is_file():
            raise ParquetStoreError(["missing manifest %s" % (self.root / MANIFEST_FILE)])

        def _select_and_pin_manifest():
            self.manifest = load_manifest(self.root, verify_digests=False)
            self.approved_paths = [_resolve_under(self.root, e["path"]) for e in self.manifest["approved_files"]]
            self.holds_path = _resolve_under(self.root, self.manifest["holds_file"]["path"])

            gens_root = (self.root / GENERATIONS_DIR).resolve()
            pinned = set()
            for p in list(self.approved_paths) + [self.holds_path]:
                try:
                    rel_parts = p.resolve().relative_to(gens_root).parts
                    if rel_parts:
                        pinned.add((gens_root / rel_parts[0]).resolve())
                except ValueError:
                    pass
            gen_name = self.manifest.get("generation")
            if isinstance(gen_name, str) and gen_name:
                pinned.add((gens_root / gen_name).resolve())
            self._pinned_dirs = tuple(sorted(pinned))
            _pin_generations(self._pinned_dirs)

            if not self.allow_unpinned:
                if not self._pinned_dirs:
                    raise ParquetStoreError([
                        "manifest references no generation directory to pin "
                        "(pass allow_unpinned=True only for explicitly offline read-only stores)"
                    ])
                for gen_dir in self._pinned_dirs:
                    if not gen_dir.is_dir():
                        raise ParquetStoreError(["generation directory missing for reader pin: %s" % (gen_dir,)])
                    handle = _acquire_reader_pin_file(gen_dir)
                    self._pin_handles.append(handle)
                self.pinned = True

        try:
            if not self.allow_unpinned:
                with _PruneLock(
                    self.root,
                    timeout=lock_timeout,
                    create_root=False,
                    error_hint=" (pass allow_unpinned=True only for explicitly offline read-only stores)",
                ):
                    _select_and_pin_manifest()
            else:
                _select_and_pin_manifest()
            _verify_manifest_files(self.root, self.manifest, verify_digests=verify_digests)
            self.con = duckdb.connect()
            _install_macros(self.con)
            cols_a = ", ".join('"%s"' % c for c in APPROVED_COLUMNS)
            cols_h = ", ".join('"%s"' % c for c in HOLDS_COLUMNS)
            self.con.execute("CREATE VIEW store_approved AS SELECT %s FROM %s"
                             % (cols_a, _read_parquet_list_sql(self.approved_paths)))
            self.con.execute("CREATE VIEW current_approved AS SELECT %s FROM store_approved WHERE superseded_at IS NULL"
                             % cols_a)
            self.con.execute("CREATE VIEW holds AS SELECT %s FROM read_parquet(%s)"
                             % (cols_h, _sql_path(self.holds_path)))
            self.con.execute(
                "CREATE VIEW holds_with_closed AS "
                "SELECT h.*, COALESCE(h.released_at, (SELECT n.held_at FROM holds n WHERE n.hold_id = h.carried_to)) AS closed_at "
                "FROM holds h"
            )
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.con is not None:
            try:
                self.con.close()
            finally:
                self.con = None
        if self._pin_handles:
            handles = self._pin_handles
            self._pin_handles = []
            for h in handles:
                _release_reader_pin_file(h)
        if self._pinned_dirs:
            pinned = self._pinned_dirs
            self._pinned_dirs = ()
            _unpin_generations(pinned)

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    def kv_metadata(self, entity_kind=None):
        """Return parsed `KV_METADATA` dicts for all approved files (or one `entity_kind`)."""
        out = {}
        for entry, path in zip(self.manifest["approved_files"], self.approved_paths):
            ek = entry.get("entity_kind")
            if entity_kind is not None and ek != entity_kind:
                continue
            out[ek if ek is not None else "_empty"] = read_kv_metadata(path, dcon=self.con)
        return out

    def holds_kv_metadata(self):
        return read_kv_metadata(self.holds_path, dcon=self.con)

    def believed(self, recorded_at, valid_on=None):
        """Two-clock approved read matching `derpybase_mini.believed()` on approved rows."""
        rev = self.manifest["store_revision"]
        cut = _normalize_read_time(recorded_at, rev.get("max_time"))
        if valid_on is not None and not k._type_ok("date", valid_on):
            raise ParquetStoreError(["valid date %r isn't a calendar date (YYYY-MM-DD)" % (valid_on,)])
        sql = (
            "SELECT entity, attr, value, approval, origin, valid_from, valid_to, learned_at "
            "FROM store_approved "
            "WHERE learned_at <= ? AND (superseded_at IS NULL OR superseded_at > ?)"
        )
        args = [cut, cut]
        if valid_on is not None:
            sql += " AND covers_day(valid_from, valid_to, ?)"
            args.append(valid_on)
        sql += " ORDER BY entity, attr, valid_from NULLS FIRST, stmt_id"
        rows = self.con.execute(sql, args).fetchall()
        out = k.Belief(rows)
        latest = rev.get("max_store_time")
        out.final = latest is not None and latest > cut
        return out

    def open_holds(self, known_at=None):
        """Open holds now or at `known_at`, matching `semantic_layer.hold_open` (carried holds never doubled)."""
        cols = ", ".join('"%s"' % c for c in HOLDS_COLUMNS)
        if known_at is None:
            return self.con.execute(
                "SELECT %s FROM holds_with_closed WHERE closed_at IS NULL ORDER BY hold_id" % cols
            ).fetchall()
        cut = _normalize_read_time(known_at, self.manifest["store_revision"].get("max_time"))
        return self.con.execute(
            "SELECT %s FROM holds_with_closed WHERE hold_is_open(held_at, closed_at, ?) ORDER BY hold_id" % cols,
            [cut],
        ).fetchall()

    def verify_sort_order(self):
        """Verify physical row order inside every approved Parquet file matches SORT_COLUMNS (NULLS FIRST)."""
        def _sort_key(row):
            attr, entity, valid_from, learned_at, stmt_id = row
            return (
                attr is not None, "" if attr is None else attr,
                entity is not None, "" if entity is None else entity,
                valid_from is not None, "" if valid_from is None else valid_from,
                learned_at is not None, "" if learned_at is None else learned_at,
                stmt_id,
            )

        for entry, path in zip(self.manifest["approved_files"], self.approved_paths):
            rows = self.con.execute(
                "SELECT attr, entity, valid_from, learned_at, stmt_id FROM read_parquet(%s)" % _sql_path(path)
            ).fetchall()
            for idx in range(1, len(rows)):
                if _sort_key(rows[idx - 1]) > _sort_key(rows[idx]):
                    raise ParquetStoreError([
                        "%s is out of sort order at row %d: %r > %r"
                        % (entry["path"], idx, rows[idx - 1], rows[idx])
                    ])
        return True

    def zone_map_stats(self):
        """Return per-file, per-row-group min/max stats for `attr` from DuckDB `parquet_metadata()`."""
        stats = []
        for entry, path in zip(self.manifest["approved_files"], self.approved_paths):
            rows = self.con.execute(
                "SELECT row_group_id, row_group_num_rows, stats_min_value, stats_max_value, bloom_filter_length "
                "FROM parquet_metadata(%s) WHERE path_in_schema = 'attr' ORDER BY row_group_id" % _sql_path(path)
            ).fetchall()
            for rg_id, n_rows, smin, smax, bf_len in rows:
                stats.append({
                    "entity_kind": entry.get("entity_kind"),
                    "path": entry["path"],
                    "row_group_id": int(rg_id),
                    "num_rows": int(n_rows),
                    "attr_min": smin,
                    "attr_max": smax,
                    "bloom_filter_length": bf_len,
                })
        return stats


def open_parquet_store(out_dir, *, verify_digests=True, allow_unpinned=not REQUIRE_READER_PIN_DEFAULT,
                       lock_timeout=30.0):
    """Open a verified `ParquetStore` over `out_dir`.

    By default (`allow_unpinned=False`), opening serializes manifest selection through OS-locked
    cross-process reader pin acquisition against `prune_generations()` via `.prune.lock`, and fails
    closed if pins cannot be created/locked in `generations/<id>/.readers/`. Pass `allow_unpinned=True`
    only when intentionally reading an offline or read-only snapshot where pruning is coordinated externally.
    """
    return ParquetStore(
        out_dir,
        verify_digests=verify_digests,
        allow_unpinned=allow_unpinned,
        lock_timeout=lock_timeout,
    )


def _sample_ordered(values, cap):
    """Return up to `cap` sorted distinct values, always keeping endpoints and evenly spaced interior edges."""
    ordered = sorted(set(values))
    if cap <= 0 or len(ordered) <= cap:
        return ordered
    if cap == 1:
        return [ordered[0]]
    picks = []
    last = len(ordered) - 1
    for i in range(cap):
        idx = round(i * last / (cap - 1))
        val = ordered[idx]
        if not picks or picks[-1] != val:
            picks.append(val)
    return picks


def _derive_boundary_probes(approved_rows, revision):
    """Derive switch-over gate `(recorded_at, valid_on)` boundary probes from the SQLite snapshot."""
    latest_t = revision.get("max_time") or revision.get("max_store_time") or "2026-01-01T00:00Z"
    probes = [(latest_t, None)]
    idx_vf = APPROVED_COLUMNS.index("valid_from")
    idx_vt = APPROVED_COLUMNS.index("valid_to")
    idx_lt = APPROVED_COLUMNS.index("learned_at")
    if approved_rows:
        learned_times = [r[idx_lt] for r in approved_rows if r[idx_lt] is not None]
        if learned_times:
            earliest_t = min(learned_times)
            if earliest_t != latest_t:
                probes.append((earliest_t, None))
        dates = []
        for r in approved_rows:
            if r[idx_vf] is not None:
                dates.append(r[idx_vf])
            if r[idx_vt] is not None:
                dates.append(r[idx_vt])
        for d in _sample_ordered(dates, DEFAULT_BOUNDARY_PROBES_CAP):
            probes.append((latest_t, d))
    return tuple(dict.fromkeys(probes))


def _derive_hold_probes(holds_rows):
    """Derive switch-over gate `known_at` hold probes (always `None` plus sampled hold lifecycle timestamps)."""
    probes = [None]
    idx_held = HOLDS_COLUMNS.index("held_at")
    idx_rel = HOLDS_COLUMNS.index("released_at")
    if holds_rows:
        times = []
        for r in holds_rows:
            if r[idx_held] is not None:
                times.append(r[idx_held])
            if r[idx_rel] is not None:
                times.append(r[idx_rel])
        probes.extend(_sample_ordered(times, DEFAULT_HOLD_PROBES_CAP))
    return tuple(dict.fromkeys(probes))


def verify_against_sqlite(
    conn_or_path, out_dir, *, boundary_probes=None, hold_probes=None, verify_digests=True,
    allow_unpinned=not REQUIRE_READER_PIN_DEFAULT,
):
    """Gate check: run full-table `EXCEPT ALL` in BOTH directions between SQLite and the Parquet store.

    Checks:
      1. Full `store` (WHERE approval = 'approved') EXCEPT ALL both ways
      2. Full `holds` EXCEPT ALL both ways
      3. Bitemporal `(recorded_at, valid_on)` boundary probes EXCEPT ALL both ways (auto-derived from
         the SQLite snapshot when `boundary_probes is None`; explicitly empty/exhausted iterables refuse)
      4. `known_at` open-hold probes (including carried holds) EXCEPT ALL both ways (auto-derived from
         `None` plus hold lifecycle timestamps when `hold_probes is None`; empty/exhausted iterables refuse)
      5. Physical sort order of every approved Parquet file

    Every individual probe execution is recorded by ordinal so a later passing comparison for the same
    probe key can never erase an earlier failure.
    """
    if boundary_probes is not None:
        boundary_probes = tuple(boundary_probes)
        if REQUIRE_NON_EMPTY_PROBES and not boundary_probes:
            raise ParquetStoreError([
                "boundary_probes is empty (exhausted iterator or empty sequence); "
                "the switch-over gate requires at least one boundary comparison"
            ])
    if hold_probes is not None:
        hold_probes = tuple(hold_probes)
        if REQUIRE_NON_EMPTY_PROBES and not hold_probes:
            raise ParquetStoreError([
                "hold_probes is empty (exhausted iterator or empty sequence); "
                "the switch-over gate requires at least one hold comparison"
            ])

    own_conn = isinstance(conn_or_path, (str, os.PathLike))
    conn = _open_sqlite_readonly(conn_or_path) if own_conn else conn_or_path
    try:
        approved_rows, holds_rows, _dictionary, revision = _snapshot_sqlite(conn)
        if boundary_probes is None:
            boundary_probes = _derive_boundary_probes(approved_rows, revision)
        if hold_probes is None:
            hold_probes = _derive_hold_probes(holds_rows)

        sqlite_believed_rows = []
        for recorded_at, valid_on in boundary_probes:
            b = k.believed(conn, recorded_at, valid_on=valid_on, require_approved=False)
            sqlite_believed_rows.append([r for r in b if r[3] == "approved"])
        sqlite_open_holds = []
        for known_at in hold_probes:
            if known_at is None:
                q = (
                    "SELECT " + ", ".join("h." + c for c in HOLDS_COLUMNS) + " FROM holds h "
                    "WHERE COALESCE(h.released_at, (SELECT n.held_at FROM holds n WHERE n.hold_id = h.carried_to)) IS NULL "
                    "ORDER BY h.hold_id"
                )
                sqlite_open_holds.append(conn.execute(q).fetchall())
            else:
                cut = k._read_time(conn, known_at)
                closed = "COALESCE(h.released_at, (SELECT n.held_at FROM holds n WHERE n.hold_id = h.carried_to))"
                q = (
                    "SELECT " + ", ".join("h." + c for c in HOLDS_COLUMNS) + " FROM holds h "
                    "WHERE h.held_at <= ? AND (" + closed + " IS NULL OR " + closed + " > ?) "
                    "ORDER BY h.hold_id"
                )
                sqlite_open_holds.append(conn.execute(q, (cut, cut)).fetchall())
    finally:
        if own_conn:
            conn.close()

    with open_parquet_store(out_dir, verify_digests=verify_digests, allow_unpinned=allow_unpinned) as ps:
        ps.verify_sort_order()
        _load_rows(ps.con, "_sq_approved", APPROVED_SCHEMA, approved_rows)
        _load_rows(ps.con, "_sq_holds", HOLDS_SCHEMA, holds_rows)
        a_sm, a_ms = _except_all_counts(ps.con, "_sq_approved", "store_approved", APPROVED_COLUMNS)
        h_sm, h_ms = _except_all_counts(ps.con, "_sq_holds", "holds", HOLDS_COLUMNS)

        believed_schema = (
            ("entity", "VARCHAR", ""), ("attr", "VARCHAR", ""), ("value", "VARCHAR", ""),
            ("approval", "VARCHAR", ""), ("origin", "VARCHAR", ""), ("valid_from", "VARCHAR", ""),
            ("valid_to", "VARCHAR", ""), ("learned_at", "VARCHAR", ""),
        )
        believed_cols = tuple(c[0] for c in believed_schema)
        probes_ok = True
        probe_failures = []

        boundary_results = {}
        boundary_runs = []
        for idx, (recorded_at, valid_on) in enumerate(boundary_probes):
            sq_t = "_sq_b_%d" % idx
            pq_t = "_pq_b_%d" % idx
            expected_rows = sqlite_believed_rows[idx]
            _load_rows(ps.con, sq_t, believed_schema, expected_rows)
            _load_rows(ps.con, pq_t, believed_schema, list(ps.believed(recorded_at, valid_on=valid_on)))
            sm, ms = _except_all_counts(ps.con, sq_t, pq_t, believed_cols)
            run_ok = (sm == 0 and ms == 0)
            probes_ok = probes_ok and run_ok
            boundary_runs.append({
                "ordinal": idx,
                "recorded_at": recorded_at,
                "valid_on": valid_on,
                "sqlite_minus_parquet": sm,
                "parquet_minus_sqlite": ms,
                "row_count": len(expected_rows),
                "ok": run_ok,
            })
            if not run_ok:
                probe_failures.append({
                    "kind": "boundary",
                    "ordinal": idx,
                    "probe": [recorded_at, valid_on],
                    "sqlite_minus_parquet": sm,
                    "parquet_minus_sqlite": ms,
                    "row_count": len(expected_rows),
                })
            key = "%s|%s" % (recorded_at, valid_on)
            prev = boundary_results.get(key)
            if prev is None:
                boundary_results[key] = {
                    "sqlite_minus_parquet": sm,
                    "parquet_minus_sqlite": ms,
                    "row_count": len(expected_rows),
                }
            else:
                boundary_results[key] = {
                    "sqlite_minus_parquet": max(prev["sqlite_minus_parquet"], sm),
                    "parquet_minus_sqlite": max(prev["parquet_minus_sqlite"], ms),
                    "row_count": len(expected_rows),
                }

        hold_results = {}
        hold_runs = []
        for idx, known_at in enumerate(hold_probes):
            sq_t = "_sq_h_%d" % idx
            pq_t = "_pq_h_%d" % idx
            expected_rows = sqlite_open_holds[idx]
            _load_rows(ps.con, sq_t, HOLDS_SCHEMA, expected_rows)
            _load_rows(ps.con, pq_t, HOLDS_SCHEMA, ps.open_holds(known_at=known_at))
            sm, ms = _except_all_counts(ps.con, sq_t, pq_t, HOLDS_COLUMNS)
            run_ok = (sm == 0 and ms == 0)
            probes_ok = probes_ok and run_ok
            hold_runs.append({
                "ordinal": idx,
                "known_at": known_at,
                "sqlite_minus_parquet": sm,
                "parquet_minus_sqlite": ms,
                "row_count": len(expected_rows),
                "ok": run_ok,
            })
            if not run_ok:
                probe_failures.append({
                    "kind": "hold",
                    "ordinal": idx,
                    "probe": known_at,
                    "sqlite_minus_parquet": sm,
                    "parquet_minus_sqlite": ms,
                    "row_count": len(expected_rows),
                })
            key = str(known_at)
            prev = hold_results.get(key)
            if prev is None:
                hold_results[key] = {
                    "sqlite_minus_parquet": sm,
                    "parquet_minus_sqlite": ms,
                    "row_count": len(expected_rows),
                }
            else:
                hold_results[key] = {
                    "sqlite_minus_parquet": max(prev["sqlite_minus_parquet"], sm),
                    "parquet_minus_sqlite": max(prev["parquet_minus_sqlite"], ms),
                    "row_count": len(expected_rows),
                }

        ok = (
            a_sm == 0 and a_ms == 0 and h_sm == 0 and h_ms == 0
            and probes_ok
            and len(boundary_runs) > 0
            and len(hold_runs) > 0
        )
        return {
            "ok": ok,
            "approved": {
                "sqlite_minus_parquet": a_sm,
                "parquet_minus_sqlite": a_ms,
                "row_count": len(approved_rows),
            },
            "holds": {
                "sqlite_minus_parquet": h_sm,
                "parquet_minus_sqlite": h_ms,
                "row_count": len(holds_rows),
            },
            "boundary_probes": boundary_results,
            "hold_probes": hold_results,
            "boundary_probe_runs": boundary_runs,
            "hold_probe_runs": hold_runs,
            "probe_failures": probe_failures,
            "store_revision": revision,
        }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="parquet_store.py", description="Sorted Parquet snapshot writer and DuckDB verifier.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_exp = sub.add_parser("export", help="export approved store rows + holds to sorted Parquet with manifest")
    p_exp.add_argument("--store", required=True, help="path to SQLite store file")
    p_exp.add_argument("--out", required=True, help="output directory for the Parquet snapshot")
    p_exp.add_argument("--row-group-size", type=int, default=DEFAULT_ROW_GROUP_SIZE)
    p_exp.add_argument("--compression", default=DEFAULT_COMPRESSION)

    p_ver = sub.add_parser("verify", help="verify EXCEPT ALL both ways against the SQLite store")
    p_ver.add_argument("--store", required=True, help="path to SQLite store file")
    p_ver.add_argument("--out", required=True, help="Parquet snapshot directory")

    p_ins = sub.add_parser("inspect", help="inspect manifest, sort order and KV_METADATA")
    p_ins.add_argument("--out", required=True, help="Parquet snapshot directory")
    p_ins.add_argument(
        "--allow-unpinned", action="store_true",
        help="open an offline/read-only snapshot without creating OS-locked reader pin files",
    )

    p_prn = sub.add_parser(
        "prune",
        help="explicitly prune unreferenced old Parquet generations (skips generations pinned by active local readers; "
             "coordinate offline for read-only or shared network mounts)",
        description="Explicitly prune unreferenced old Parquet generations under the exclusive publish lock. "
                    "Skips generations pinned by active local readers via OS-locked files in generations/<id>/.readers/; "
                    "for read-only or shared network mounts, coordinate pruning offline after readers have closed.",
    )
    p_prn.add_argument("--out", required=True, help="Parquet snapshot directory")
    p_prn.add_argument("--keep", type=int, default=1, help="generations to retain (minimum 1 = live)")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "export":
            m = export_store(args.store, args.out, row_group_size=args.row_group_size, compression=args.compression)
            print(json.dumps(m, indent=2, sort_keys=True))
            return 0
        if args.cmd == "verify":
            res = verify_against_sqlite(args.store, args.out)
            print(json.dumps(res, indent=2, sort_keys=True))
            return 0 if res["ok"] else 1
        if args.cmd == "inspect":
            with open_parquet_store(args.out, allow_unpinned=args.allow_unpinned) as ps:
                ps.verify_sort_order()
                info = {
                    "manifest": ps.manifest,
                    "zone_maps": ps.zone_map_stats(),
                    "kv_kinds": sorted(ps.kv_metadata().keys()),
                }
            print(json.dumps(info, indent=2, sort_keys=True))
            return 0
        if args.cmd == "prune":
            res = prune_generations(args.out, keep_generations=args.keep)
            print(json.dumps(res, indent=2, sort_keys=True))
            return 0
    except k.Refusal as e:
        print("REFUSED: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
