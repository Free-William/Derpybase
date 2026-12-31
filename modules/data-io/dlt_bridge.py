# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dlt_bridge (DRAFT): DERPYBase on both ends of a dlt pipeline. dlt (dlthub, Apache-2.0) is imported only here,
only when asked, and never bundled: `pip install dlt` plus the extra for the destination (dlt[postgres], dlt[snowflake]).

In:   landing(DIR) is a dlt destination. Point an append-only dlt source at it (dlt's verified sources, its REST API source, its
      sql_database source, your own @dlt.resource) and it writes what arrives as Singer messages in DIR, one
      <table>.singer.jsonl per table, keys and types from dlt's schema. Then `bring_in.py plan DIR ...` as usual:
      dlt does the extracting, paging, retries and flattening; the gate does the deciding.

          pipeline = dlt.pipeline("pharmacy", destination=dlt_bridge.landing("landing/"))
          pipeline.run(my_source())
          # python bring_in.py plan landing/ out/

Out:  send(tables, "DESTINATION[?dataset=D]") runs a dlt pipeline from the store's tables to any dlt destination:
      snowflake, bigquery, databricks, redshift, postgres, mssql, synapse, clickhouse, duckdb, motherduck, athena,
      filesystem (S3, GCS, Azure, local; parquet, delta or iceberg). Credentials stay where dlt keeps them
      (.dlt/secrets.toml or DESTINATION__<NAME>__CREDENTIALS): this module never reads or writes one. Meanings travel as
      column descriptions; keys as primary keys. Check numbers are read back through the pipeline's own SQL client.
"""
import hashlib
import json
import os
import tempfile
import threading
import re
import urllib.parse

import io_core as ioc
from io_core import IORefused, dumps_exact

# dlt sends anonymous usage telemetry by default; a team's data tool shouldn't phone home unless the team says so
os.environ.setdefault("RUNTIME__DLTHUB_TELEMETRY", "false")

_COMMIT_STATE_KEY = "derpybase_landing_commit"

DLT_TO_JSON = {"bigint": {"type": ["integer", "null"]}, "double": {"type": ["number", "null"]},
               "decimal": {"type": ["number", "null"]}, "bool": {"type": ["boolean", "null"]},
               "date": {"type": ["string", "null"], "format": "date"},
               "timestamp": {"type": ["string", "null"], "format": "date-time"}, "text": {"type": ["string", "null"]}}
RESERVED = {"public", "main", "information_schema", "pg_catalog", "sys", "dbo"}
COMMENTS = ("postgres", "duckdb", "snowflake", "redshift")   # all take COMMENT ON COLUMN; others keep dlt's hints only
ITYPE_TO_DLT = ioc.type_map("interchange.to.dlt")


def _last_schema(path, limit=None):
    last = None
    with open(path, "rb") as f:
        data = f.read() if limit is None else f.read(limit)
    if limit is not None and len(data) != limit:
        raise IORefused("Landing file %r is shorter than expected (%d < %d)" % (path, len(data), limit))
    for line in data.decode("utf-8").splitlines():
        if line.strip():
            message = json.loads(line)
            if message.get("type") == "SCHEMA":
                last = message
    return last


def _read_slice(path, offset, length):
    with open(path, "rb") as f:
        f.seek(offset)
        return f.read(length)


def _rollback_file(path, existed, old_size):
    if existed:
        with open(path, "r+b") as f:
            f.truncate(old_size)
    elif os.path.exists(path):
        os.unlink(path)


def _render_table_lines(batches, last):
    lines = []
    for _key, (declaration, records) in sorted(batches.items()):
        if last != declaration:
            lines.append(dumps_exact(declaration))
            last = declaration
        lines.extend(records)
    return lines


def _same_dir(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def _validate_intent(load_id, directory, intent):
    if not isinstance(intent, dict):
        raise IORefused("Cannot recover dlt load %r: invalid commit intent" % load_id)
    status = intent.get("status")
    target_dir = intent.get("directory")
    files = intent.get("files")
    if status not in ("committing", "committed") or not isinstance(target_dir, str) or not isinstance(files, dict) or not files:
        raise IORefused("Cannot recover dlt load %r: invalid commit intent" % load_id)
    if not _same_dir(directory, target_dir):
        raise IORefused("Cannot recover dlt load %r: commit intent targets %r, not %r"
                        % (load_id, target_dir, directory))
    for name, entry in files.items():
        if not isinstance(name, str) or not isinstance(entry, dict):
            raise IORefused("Cannot recover dlt load %r: invalid commit intent entry" % load_id)
        existed = entry.get("existed")
        old_size = entry.get("old_size")
        payload_len = entry.get("payload_len")
        digest = entry.get("payload_sha256")
        if (not isinstance(existed, bool)
                or not isinstance(old_size, int) or isinstance(old_size, bool) or old_size < 0
                or (not existed and old_size != 0)
                or not isinstance(payload_len, int) or isinstance(payload_len, bool) or payload_len <= 0
                or not isinstance(digest, str)):
            raise IORefused("Cannot recover dlt load %r: invalid commit intent for %r" % (load_id, name))
    return status, files


def _verify_committed_files(load_id, directory, files, allow_trailing=False):
    for name in sorted(files):
        entry = files[name]
        path = _table_path(directory, name)
        if not os.path.isfile(path):
            return False
        cur_size = os.path.getsize(path)
        end = entry["old_size"] + entry["payload_len"]
        if cur_size < end or (not allow_trailing and cur_size != end):
            return False
        chunk = _read_slice(path, entry["old_size"], entry["payload_len"])
        if len(chunk) != entry["payload_len"] or hashlib.sha256(chunk).hexdigest() != entry["payload_sha256"]:
            return False
    return True


def _require_append(table):
    mode = table.get("write_disposition", "append")
    for hint in ("hard_delete", "dedup_sort"):
        if any(spec.get(hint) for spec in table.get("columns", {}).values()):
            raise IORefused("dlt landing is append-only. Table %r requests %s with %s" %
                            (table["name"], mode, hint))
    if mode != "append":
        raise IORefused("dlt landing is append-only. Table %r requests %r" % (table["name"], mode))


def _require_no_variants(table):
    name = table["name"]
    for c, spec in table.get("columns", {}).items():
        if not c.startswith("_dlt_") and spec.get("variant"):
            raise IORefused("dlt landing refuses variant column %s.%s (type drift); keep column types consistent"
                            % (name, c))


def _table_path(directory, name):
    if not name or name in (".", "..") or any(c in name for c in "/\\:\0"):
        raise IORefused("Expected a plain dlt table name, got %r" % name)
    path = os.path.join(directory, name + ".singer.jsonl")
    if os.path.islink(path):
        raise IORefused("Refusing a linked landing file for %r" % name)
    return path


def _encode_batch(items, table):
    _require_append(table)
    _require_no_variants(table)
    name = table["name"]
    cols = {c: spec for c, spec in table.get("columns", {}).items() if not c.startswith("_dlt_")}
    props, required = {}, []
    for c, spec in cols.items():
        dtype = spec.get("data_type")
        if dtype not in DLT_TO_JSON:
            raise IORefused("Missing or unsupported dlt type %r for %s.%s" % (dtype, name, c))
        prop = props[c] = dict(DLT_TO_JSON[dtype])
        if dtype in ("double", "decimal"):
            prop["x-derpybase-dlt-type"] = dtype
        if spec.get("nullable") is False:
            prop["type"] = prop["type"][0]
            required.append(c)
        if spec.get("description"):
            prop["description"] = spec["description"]
    key = [c for c, spec in cols.items() if spec.get("primary_key")]
    schema = {"type": "object", "properties": props}
    if required:
        schema["required"] = sorted(required)
    declaration = {"type": "SCHEMA", "stream": name, "schema": schema, "key_properties": key}
    # Encode the full declaration and every record in memory before touching disk.
    dumps_exact(declaration)
    records = []
    for it in items:
        record = {c: v for c, v in it.items() if not c.startswith("_dlt_")}
        if any(record.get(c) is None for c in required):
            raise IORefused("Missing non-nullable value in dlt table %r" % name)
        records.append(dumps_exact({"type": "RECORD", "stream": name, "record": record}))
    return name, declaration, records


def _landing_sink(directory):
    written = None

    def derpybase_landing(items, table):
        nonlocal written
        name, declaration, records = _encode_batch(items, table)
        path = _table_path(directory, name)
        if written is None:
            os.makedirs(directory, exist_ok=True)
            # Compare the complete emitted declaration. Dict order is immaterial, composite key order matters.
            written = {n[: -len(".singer.jsonl")]: _last_schema(os.path.join(directory, n))
                       for n in os.listdir(directory) if n.endswith(".singer.jsonl")}
        lines = []
        if written.get(name) != declaration:
            lines.append(dumps_exact(declaration))
        lines.extend(records)
        if lines:
            batch = ("\n".join(lines) + "\n").encode("utf-8")
            with open(path, "ab") as f:
                f.write(batch)
            written[name] = declaration
    return derpybase_landing


class _LoadStage:
    """Stages validated Singer batches per dlt load_id and commits every table together in complete_load."""

    def __init__(self, directory):
        self.directory = directory
        self._lock = threading.Lock()
        self._batches = {}
        self._failed = set()

    def is_failed(self, load_id):
        with self._lock:
            return load_id in self._failed

    def has_complete_job(self, load_id, table_name, job_key, expected_records):
        with self._lock:
            entries = self._batches.get(load_id, {}).get(table_name, {})
            batches = sorted((off, len(recs)) for (jk, off), (_decl, recs) in entries.items() if jk == job_key)
            if not batches:
                return expected_records == 0
            pos = 0
            for off, count in batches:
                if off != pos:
                    return False
                pos += count
            return pos == expected_records

    def clear_job(self, load_id, table_name, job_key):
        with self._lock:
            entries = self._batches.get(load_id, {}).get(table_name)
            if entries:
                for key in [k for k in entries if k[0] == job_key]:
                    del entries[key]

    def add(self, load_id, job_key, offset, table_name, declaration, records):
        with self._lock:
            if load_id in self._failed:
                return
            self._batches.setdefault(load_id, {}).setdefault(table_name, {})[(job_key, offset)] = (
                declaration, records)

    def fail(self, load_id):
        with self._lock:
            self._failed.add(load_id)
            self._batches.pop(load_id, None)

    def discard(self, load_id):
        with self._lock:
            self._batches.pop(load_id, None)

    def _assemble_plan(self, load_id, tables, prior_files=None):
        plan = []
        for name in sorted(tables):
            path = _table_path(self.directory, name)
            if prior_files is not None:
                entry = prior_files.get(name)
                if entry is None:
                    existed = os.path.exists(path)
                    last = _last_schema(path) if existed else None
                    if _render_table_lines(tables[name], last):
                        raise IORefused("Cannot recover dlt load %r: unexpected table %r not in persisted commit intent"
                                        % (load_id, name))
                    continue
                existed = entry["existed"]
                old_size = entry["old_size"]
                if existed:
                    if not os.path.isfile(path) or os.path.getsize(path) < old_size:
                        raise IORefused("Cannot recover ambiguous dlt load %r: landing file %r is shorter than commit intent"
                                        % (load_id, name))
                    last = _last_schema(path, limit=old_size)
                else:
                    last = None
            else:
                existed = os.path.exists(path)
                old_size = os.path.getsize(path) if existed else 0
                last = _last_schema(path) if existed else None
            lines = _render_table_lines(tables[name], last)
            if lines:
                payload = ("\n".join(lines) + "\n").encode("utf-8")
                plan.append((name, path, existed, old_size, payload))
        return plan

    def commit(self, load_id, intent=None, save_intent=None):
        with self._lock:
            if load_id in self._failed:
                self._failed.discard(load_id)
                self._batches.pop(load_id, None)
                raise IORefused("Refusing to commit failed dlt load %r" % load_id)
            prior_files = None
            if intent is not None:
                _status, prior_files = _validate_intent(load_id, self.directory, intent)
            tables = self._batches.get(load_id)
            if not tables:
                if prior_files is not None:
                    raise IORefused("Cannot recover dlt load %r: missing staged batches for persisted commit intent" % load_id)
                return
            # Validate every target path and assemble complete payloads before writing any file.
            plan = self._assemble_plan(load_id, tables, prior_files=prior_files)
            if not plan:
                if prior_files is not None:
                    raise IORefused("Cannot recover dlt load %r: empty staged plan disagrees with persisted commit intent" % load_id)
                self._batches.pop(load_id, None)
                return
            if prior_files is not None:
                if set(name for name, *_ in plan) != set(prior_files):
                    raise IORefused("Cannot recover dlt load %r: staged tables disagree with persisted commit intent" % load_id)
                states = {}
                for name, path, existed, old_size, payload in plan:
                    entry = prior_files[name]
                    if len(payload) != entry["payload_len"] or hashlib.sha256(payload).hexdigest() != entry["payload_sha256"]:
                        raise IORefused("Cannot recover dlt load %r: staged payload for %r disagrees with persisted commit intent"
                                        % (load_id, name))
                    cur_exists = os.path.exists(path)
                    if cur_exists and not os.path.isfile(path):
                        raise IORefused("Cannot recover ambiguous dlt load %r: %r is not a file" % (load_id, name))
                    cur_size = os.path.getsize(path) if cur_exists else 0
                    end = old_size + len(payload)
                    if (not existed and not cur_exists) or (existed and cur_exists and cur_size == old_size):
                        states[name] = "pre"
                    elif cur_exists and cur_size == end and _read_slice(path, old_size, len(payload)) == payload:
                        states[name] = "post"
                    elif (cur_exists and old_size <= cur_size < end
                          and _read_slice(path, old_size, cur_size - old_size) == payload[: cur_size - old_size]):
                        states[name] = "partial"
                    else:
                        raise IORefused("Cannot recover ambiguous dlt load %r: landing file %r does not match persisted commit intent"
                                        % (load_id, name))
                new_intent = dict(intent)
            else:
                new_intent = {
                    "status": "committing",
                    "directory": os.path.realpath(self.directory),
                    "files": {
                        name: {
                            "existed": existed,
                            "old_size": old_size,
                            "payload_len": len(payload),
                            "payload_sha256": hashlib.sha256(payload).hexdigest(),
                        }
                        for name, _path, existed, old_size, payload in plan
                    },
                }
                if save_intent is not None:
                    save_intent(new_intent)
                states = {name: "pre" for name, *_ in plan}
            os.makedirs(self.directory, exist_ok=True)
            written = [(path, existed, old_size) for name, path, existed, old_size, _payload in plan
                       if states[name] in ("post", "partial")]
            try:
                for name, path, existed, old_size, payload in plan:
                    state = states[name]
                    if state == "post":
                        continue
                    if state == "partial":
                        _rollback_file(path, existed, old_size)
                        written.remove((path, existed, old_size))
                    with open(path, "ab") as f:
                        written.append((path, existed, old_size))
                        f.write(payload)
            except BaseException:
                for path, existed, old_size in reversed(written):
                    _rollback_file(path, existed, old_size)
                if save_intent is not None:
                    try:
                        save_intent(None)
                    except Exception:
                        pass
                raise
            self._batches.pop(load_id, None)
            if save_intent is not None:
                save_intent(dict(new_intent, status="committed"))


def landing(directory):
    import dlt
    from dlt.common.destination.exceptions import DestinationTerminalException
    stage = _LoadStage(directory)
    destination = dlt.destination(_landing_sink(directory), name="derpybase_landing", batch_size=500,
                                  skip_dlt_columns_and_tables=True, naming_convention="direct")()

    # Empty replacements have no batch callback; multi-batch and sibling-table loads must commit atomically.
    class AppendClient(destination.client_class):
        def drop_storage(self):
            raise IORefused("dlt landing is append-only. Cannot drop storage.")

        def drop_tables(self, *args, **kwargs):
            raise IORefused("dlt landing is append-only. Cannot drop tables.")

        def initialize_storage(self, truncate_tables=None):
            if truncate_tables:
                raise IORefused("dlt landing is append-only. Cannot truncate tables.")
            return super().initialize_storage()

        def verify_schema(self, *args, **kwargs):
            from dlt.common.storages.load_package import load_package_state, CurrentLoadPackageStateNotAvailable
            try:
                package = load_package_state()["state"]
            except CurrentLoadPackageStateNotAvailable:
                # Direct verification must not inherit another pipeline's dev_mode.
                package = None
            if package is not None:
                refresh = package.get("refresh")
                if refresh or dlt.current.pipeline().dev_mode:
                    raise IORefused("dlt landing is append-only. Cannot use %s." % (refresh or "dev_mode"))
            for name in self.schema.data_table_names(include_incomplete=True):
                _require_append(self.schema.tables[name])
                _require_no_variants(self.schema.tables[name])
            tables = super().verify_schema(*args, **kwargs)
            for table in tables:
                if not table["name"].startswith("_dlt_"):
                    _require_append(table)
                    _require_no_variants(table)
            return tables

        def create_load_job(self, table, file_path, load_id, restore=False):
            job = super().create_load_job(table, file_path, load_id, restore=restore)
            if hasattr(job, "_callable"):
                def stage_batch(items, tbl):
                    try:
                        name, declaration, records = _encode_batch(items, tbl)
                        _table_path(directory, name)
                    except (IORefused, ValueError, TypeError) as exc:
                        stage.fail(load_id)
                        raise DestinationTerminalException(str(exc)) from exc
                    stage.add(load_id, job._state_key, job._record_offset, name, declaration, records)
                job._callable = stage_batch
            return job

        def _package_context(self, load_id):
            from dlt.common.configuration.container import Container
            from dlt.common.storages.load_package import LoadPackageStateInjectableContext

            container = Container()
            if LoadPackageStateInjectableContext not in container:
                return None
            ctx = container[LoadPackageStateInjectableContext]
            if ctx is None or ctx.storage is None or ctx.load_id != load_id:
                return None
            return ctx

        def _reconstruct_missing(self, load_id):
            from dlt.common.schema.utils import is_dlt_table_or_column
            from dlt.common.storages.load_package import (
                PackageStorage,
                destination_state,
            )
            from dlt.destinations.job_impl import JsonlFileBatchIterator, ParquetFileBatchIterator

            if stage.is_failed(load_id):
                return
            ctx = self._package_context(load_id)
            if ctx is None:
                return
            dest_state = destination_state()
            jobs_by_state = ctx.storage.get_load_package_jobs(load_id)
            prefix = self.schema._dlt_tables_prefix
            failed = [jf for jf in jobs_by_state.get(PackageStorage.FAILED_JOBS_FOLDER, [])
                      if not is_dlt_table_or_column(jf.table_name, prefix)]
            if failed:
                stage.fail(load_id)
                raise IORefused("Refusing to commit dlt load %r with failed jobs" % load_id)
            completed = sorted(
                (jf for jf in jobs_by_state.get(PackageStorage.COMPLETED_JOBS_FOLDER, [])
                 if not is_dlt_table_or_column(jf.table_name, prefix)),
                key=lambda jf: (jf.table_name, jf.file_id),
            )
            completed_keys = set()
            iterators = {
                "jsonl": JsonlFileBatchIterator,
                "typed-jsonl": JsonlFileBatchIterator,
                "parquet": ParquetFileBatchIterator,
            }
            for job_file in completed:
                job_key = "%s.%s" % (job_file.table_name, job_file.file_id)
                completed_keys.add(job_key)
                expected = dest_state.get(job_key)
                if expected and stage.has_complete_job(load_id, job_file.table_name, job_key, expected):
                    continue
                iter_cls = iterators.get(job_file.file_format)
                if iter_cls is None:
                    raise IORefused("Cannot recover staged dlt job %r: unsupported format %r"
                                    % (job_file.file_name(), job_file.file_format))
                rel_path = ctx.storage.get_job_file_path(
                    load_id, PackageStorage.COMPLETED_JOBS_FOLDER, job_file.file_name()
                )
                full_path = ctx.storage.storage.make_full_path(rel_path)
                if not os.path.isfile(full_path):
                    raise IORefused("Cannot recover staged dlt job %r: missing job file" % job_file.file_name())
                table = self.prepare_load_table(job_file.table_name)
                stage.clear_job(load_id, job_file.table_name, job_key)
                offset = 0
                try:
                    batch_size = self.config.batch_size or 500
                    for batch in iter_cls(full_path, batch_size, 0, list(table["columns"].keys())):
                        items = batch.to_pylist() if hasattr(batch, "to_pylist") else batch
                        if not items:
                            continue
                        name, declaration, records = _encode_batch(items, table)
                        _table_path(directory, name)
                        stage.add(load_id, job_key, offset, name, declaration, records)
                        offset += len(items)
                except (IORefused, ValueError, TypeError) as exc:
                    stage.fail(load_id)
                    raise DestinationTerminalException(str(exc)) from exc
                if expected and offset != expected:
                    stage.clear_job(load_id, job_file.table_name, job_key)
                    raise IORefused("Cannot recover staged dlt job %r: expected %d rows, read %d"
                                    % (job_file.file_name(), expected, offset))
            for job_key, expected in sorted(dest_state.items()):
                if not expected or job_key in completed_keys:
                    continue
                table_name = job_key.rsplit(".", 1)[0]
                if is_dlt_table_or_column(table_name, prefix):
                    continue
                if not stage.has_complete_job(load_id, table_name, job_key, expected):
                    raise IORefused("Cannot complete dlt load %r: missing staged job data for %s"
                                    % (load_id, job_key))

        def complete_load(self, load_id):
            if stage.is_failed(load_id):
                stage.commit(load_id)
                return super().complete_load(load_id)
            ctx = self._package_context(load_id)
            save_intent = None
            raw_intent = None
            if ctx is not None:
                def save_intent(value):
                    if value is None:
                        ctx.state.pop(_COMMIT_STATE_KEY, None)
                    else:
                        ctx.state[_COMMIT_STATE_KEY] = value
                    ctx.commit()

                raw_intent = ctx.state.get(_COMMIT_STATE_KEY)
                if raw_intent is not None:
                    status, files = _validate_intent(load_id, directory, raw_intent)
                    if status == "committed":
                        if not _verify_committed_files(load_id, directory, files, allow_trailing=True):
                            raise IORefused(
                                "Cannot verify committed dlt load %r: landing files do not match persisted commit intent"
                                % load_id
                            )
                        stage.discard(load_id)
                        return super().complete_load(load_id)
                    if _verify_committed_files(load_id, directory, files, allow_trailing=False):
                        save_intent(dict(raw_intent, status="committed"))
                        stage.discard(load_id)
                        return super().complete_load(load_id)
            self._reconstruct_missing(load_id)
            stage.commit(load_id, intent=raw_intent, save_intent=save_intent)
            return super().complete_load(load_id)

    class AppendDestination(type(destination)):
        @property
        def destination_type(self):
            # Preserve the generated destination identity across pipeline restarts.
            return destination.destination_type

        @property
        def client_class(self):
            return AppendClient

    return AppendDestination()


# each dlt destination send() may run, and the registry row whose licence must allow importing it
DESTINATION_ROW = {"postgres": "dlt-postgres", "duckdb": "dlt-duckdb", "motherduck": "dlt-duckdb",
                   "snowflake": "dlt-snowflake", "filesystem": "dlt-filesystem",
                   **{d: "dlt-bigquery-databricks-redshift" for d in
                      ("bigquery", "databricks", "redshift", "mssql", "synapse", "clickhouse", "athena")}}


def destination_allowed(dest):
    """Refuses a destination with no registry row, or one whose licence doesn't allow `import`."""
    row_id = DESTINATION_ROW.get(dest)
    rows = {r["id"]: r for r in ioc.read_registry()}
    if not row_id or row_id not in rows:
        raise IORefused("dlt destination %r has no row in connectors.csv; add one (with its licence) first" % dest)
    if not ioc.license_ok(rows[row_id]["license"], "import"):
        raise IORefused("dlt destination %r: its licence (%s) doesn't allow importing it" % (dest, rows[row_id]["license"]))
    return row_id


def _shape(vals):
    import send_out
    return send_out.decimal_shape(vals)


def _checks(t, rows):
    import send_out
    return send_out.checks_from_rows(t, rows)


def send(tables, where, pipelines_dir=None):
    """(files written, {table: check numbers read back}) after a dlt run of `tables` into destination `where`."""
    import dlt
    u = urllib.parse.urlsplit(where)
    dest = u.path or u.netloc
    destination_allowed(dest)
    q = dict(urllib.parse.parse_qsl(u.query))
    dataset = q.get("dataset", "derpy_out")
    kwargs = {}
    if dest == "duckdb" and q.get("file"):
        kwargs["destination"] = dlt.destinations.duckdb(q["file"])
    else:
        kwargs["destination"] = dest
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", dataset) or dataset in RESERVED:
        raise IORefused("dataset %r: name a dataset send_out may own (letters, digits, _), never %s" % (dataset, ", ".join(sorted(RESERVED))))
    pipelines_dir = pipelines_dir or tempfile.mkdtemp(prefix="derpy_dlt_")
    p = dlt.pipeline(pipeline_name="derpybase_send_out", dataset_name=dataset, pipelines_dir=pipelines_dir, **kwargs)
    sql = dest in COMMENTS                     # destinations whose schema we can inspect and comment through dlt's client
    if sql:
        # the same rule as postgresql://: a dataset that already holds tables dlt didn't load is someone else's
        with p.sql_client() as client:
            rows = client.execute_sql("SELECT table_name FROM information_schema.tables WHERE lower(table_schema) = '%s'" % dataset) or []
            have = {r[0].lower() for r in rows}
            ours = False
            if "_dlt_pipeline_state" in have:
                n = client.execute_sql("SELECT count(*) FROM %s WHERE pipeline_name = 'derpybase_send_out'"
                                       % client.make_qualified_table_name("_dlt_pipeline_state"))
                ours = bool(n and n[0][0])
        # a dataset that already exists is ours only if send_out's own pipeline loaded it; dlt's "replace" then
        # touches only the tables it names, so anything else in it is left alone
        if have and not ours:
            raise IORefused("dataset %s already exists and send_out's pipeline didn't create it (%s); pick a new dataset"
                            % (dataset, ", ".join(sorted(have)[:5])))
    resources = []
    for t in tables:
        def _desc(col):
            m = t.meanings.get(col) or ""
            return (m + " " + ioc.ENTITY_ID_MARK).strip() if getattr(t, "entity_id", None) == col else m

        hints = {c: {"data_type": ITYPE_TO_DLT[it], "nullable": c not in t.key,
                     **(dict(zip(("precision", "scale"), _shape([r.get(c) for r in t.rows]))) if it == "decimal" else {}),
                     **({"description": _desc(c)} if _desc(c) else {}),
                     **({"primary_key": True} if c in t.key else {})} for c, it in t.columns}
        rows = [{c: r.get(c) for c in t.names} for r in t.rows]
        resources.append(dlt.resource(rows, name=t.name, write_disposition="replace", columns=hints,
                                      primary_key=t.key or None))
    p.run(resources)
    got = {}
    with p.sql_client() as client:
        if sql:
            # dlt keeps descriptions in its own schema only; write them where the database (and T1) can read them
            for t in tables:
                rel = client.make_qualified_table_name(t.name)
                for c, _it in t.columns:
                    m = ((t.meanings.get(c) or "") + (" " + ioc.ENTITY_ID_MARK if getattr(t, "entity_id", None) == c else "")).strip()
                    if m:
                        client.execute_sql("COMMENT ON COLUMN %s.%s IS '%s'" % (rel, client.escape_column_name(c), m.replace("'", "''")))
        for t in tables:
            # fetch the values and compare them the same way as every other target (see send_out.checks)
            rows = client.execute_sql("SELECT %s FROM %s" % (", ".join(client.escape_column_name(c) for c in t.names),
                                                             client.make_qualified_table_name(t.name))) or []
            got[t.name] = _checks(t, [dict(zip(t.names, r)) for r in rows])
    return [], got
