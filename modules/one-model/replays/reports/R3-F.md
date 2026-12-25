### Finding 1: `_pick_stream` ignores existing matching `<name>__v<N>` files when the base `<name>.singer.jsonl` is absent or empty
- **Location:** `modules/data-io/dlt_bridge.py` lines 141–153 (`_pick_stream`)
- **Bug:** `_pick_stream` returns `(name, True)` as soon as `written.get(name)` is `None`, **before** searching existing `<name>__v<N>` versions in `written`. If the base v1 file (`fills.singer.jsonl`) is archived, deleted, or empty while `fills__v2.singer.jsonl` already holds v2's schema, the next v2 load writes v2's `SCHEMA` and records into `fills.singer.jsonl` (`stream: "fills"`) instead of reusing `fills__v2.singer.jsonl`. This duplicates the v2 stream and hijacks the base stream name `"fills"` with v2's schema, breaking previously approved v1 mappings for `"fills"`.
- **Reproduction:**
  ```python
  import json, os, sys, tempfile
  from unittest import mock
  import dlt_bridge

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  t_v1 = {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}}}
  t_v2 = {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True},
                                       "days": {"data_type": "bigint"}}}

  with tempfile.TemporaryDirectory() as land:
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink = dlt_bridge.landing(land)
      sink([{"id": "1"}], t_v1)
      sink([{"id": "2", "days": 30}], t_v2)
      os.remove(os.path.join(land, "fills.singer.jsonl"))  # v1 archived/removed

      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink2 = dlt_bridge.landing(land)
      sink2([{"id": "3", "days": 60}], t_v2)

      # Actual: creates fills.singer.jsonl with v2 schema ['days', 'id'] alongside fills__v2.singer.jsonl
      # Expected: appends to fills__v2.singer.jsonl only
      print(sorted(os.listdir(land)))  # ['fills.singer.jsonl', 'fills__v2.singer.jsonl']
      print(sorted(json.loads(open(os.path.join(land, "fills.singer.jsonl")).readline())["schema"]["properties"]))
      # ['days', 'id']
  ```

---

### Finding 2: `landing()` / `derpybase_landing()` is not thread-safe under `dlt`'s concurrent loader
- **Location:** `modules/data-io/dlt_bridge.py` lines 141–206 (`_pick_stream`, `landing`, `derpybase_landing`)
- **Bug:** `dlt` invokes `@dlt.destination` functions concurrently across worker threads (`ThreadPoolExecutor`, default 20 workers). `derpybase_landing` reads, iterates (`for st in written` at line 150), and mutates (`written[name] = ...` at line 144, `written[cand] = existing` at line 160, `written[stream_name] = sig` at line 204) the shared `written` dict and appends to files with no lock. Because `written[stream_name] = sig` is only written *after* `open(path, "a")` and `f.writelines(lines)`:
  1. **Conflicting/duplicate `SCHEMA` in one file:** Two threads concurrently landing batches for the same table with different new schemas (or two batches of a new table) both see `fills__v2` unused, both get `need_schema=True`, and both append their `SCHEMA` messages into `fills__v2.singer.jsonl`. `readers.read_singer` then refuses the file with `changes SCHEMA within a stream`. (On large batches, concurrent `writelines` also risk interleaved partial JSON lines.)
  2. **`RuntimeError: dictionary changed size during iteration`:** One thread splitting a table (iterating `for st in written` at line 150) while another thread adds a new table/version to `written` raises `RuntimeError`.
- **Reproduction:**
  ```python
  import json, os, sys, tempfile, threading
  from unittest import mock
  import dlt_bridge, readers

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  t_v1 = {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}}}

  with tempfile.TemporaryDirectory() as tmp:
      for trial in range(20):
          land = os.path.join(tmp, f"trial_{trial}")
          with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
              sink = dlt_bridge.landing(land)
          sink([{"id": "0"}], t_v1)
          barrier = threading.Barrier(2)

          def worker(col, sink=sink, barrier=barrier):
              barrier.wait()
              sink([{"id": "1", col: 1}], {
                  "name": "fills",
                  "columns": {"id": {"data_type": "text", "primary_key": True},
                              col: {"data_type": "bigint"}},
              })

          t1 = threading.Thread(target=worker, args=("col_a",))
          t2 = threading.Thread(target=worker, args=("col_b",))
          t1.start(); t2.start(); t1.join(); t2.join()

          v2 = os.path.join(land, "fills__v2.singer.jsonl")
          schemas = [json.loads(ln) for ln in open(v2) if json.loads(ln)["type"] == "SCHEMA"]
          if len(schemas) > 1:
              # Observed within a few trials: [['col_b', 'id'], ['col_a', 'id']] in fills__v2.singer.jsonl
              readers.read_singer(v2)  # raises IORefused: changes SCHEMA within a stream
              break
  ```

---

### Finding 3: Appending to an existing `.singer.jsonl` file that lacks a trailing newline corrupts the JSONL file
- **Location:** `modules/data-io/dlt_bridge.py` lines 201–202 (`derpybase_landing`)
- **Bug:** `_file_schema` accepts any valid Singer file whose last line has no trailing `\n`. When `derpybase_landing` reuses that file (`need_schema=False`), it opens `path` with `"a"` and calls `f.writelines(lines)` without checking `ioc.needs_newline(path)` (unlike `io_core.append_mapping` and `bring_in.record_delivery`). The first appended `RECORD` JSON object is concatenated onto the previous line (`{...}{"type": "RECORD", ...}\n`), making the file unreadable by `readers.read_singer`.
- **Reproduction:**
  ```python
  import json, os, sys, tempfile
  from unittest import mock
  import dlt_bridge, readers

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  with tempfile.TemporaryDirectory() as land:
      p = os.path.join(land, "fills.singer.jsonl")
      with open(p, "w", encoding="utf-8") as f:
          # Valid SCHEMA message without trailing newline
          f.write(json.dumps({
              "type": "SCHEMA", "stream": "fills",
              "schema": {"type": "object", "properties": {"id": {"type": ["string", "null"]}}},
              "key_properties": ["id"],
          }))
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink = dlt_bridge.landing(land)
      sink([{"id": "RX1"}], {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}}})

      # Line 1 now contains `{...SCHEMA...}{...RECORD...}` -> json.loads fails with Extra data
      readers.read_singer(p)  # raises IORefused: ... line 1 isn't a JSON message
  ```

---

### Finding 4: Stale `None` cache in `written` for empty `.singer.jsonl` files causes conflicting `SCHEMA` writes (and cross-stream clobbering on case-insensitive filesystems)
- **Location:** `modules/data-io/dlt_bridge.py` lines 141–171 and 177–178 (`_pick_stream`, `landing`)
- **Bug:** `landing()` caches `written[stem] = None` for any pre-existing empty/whitespace-only `.singer.jsonl` file. `_pick_stream` only re-reads disk when `name not in written` (line 141) or `cand not in written` (line 157); when the key is cached as `None` (lines 146 and 169), it returns `(name, True)` / `(cand, True)` without re-checking disk.
  1. If two `landing(land)` instances (e.g. two pipelines) observe an empty `fills.singer.jsonl` (or `fills__v2.singer.jsonl`), instance A writes `SCHEMA` v1, and instance B still sees cached `None` and appends `SCHEMA` v2 into the same file — corrupting it for `readers.read_singer`.
  2. On case-insensitive filesystems (Windows/macOS), even within a *single* `landing(land)` instance, if empty `fills.singer.jsonl` exists (`written = {"fills": None}`), landing table `"Fills"` writes `stream: "Fills"` into `fills.singer.jsonl` and sets `written["Fills"] = sig` while leaving `written["fills"] = None`; landing `"fills"` then uses cached `None` and appends `stream: "fills"` into the same physical file.
  3. Similarly, if another writer creates `fills__v3.singer.jsonl` (matching `sig`) while `fills__v2.singer.jsonl` is absent or empty, a live `landing()` instance never rescans `directory` for new `<name>__v<N>` files in `versions`, so it allocates `fills__v2.singer.jsonl` and duplicates the stream.
- **Reproduction:**
  ```python
  import json, os, sys, tempfile
  from unittest import mock
  import dlt_bridge, readers

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  t_v1 = {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}}}
  t_v2 = {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True},
                                       "days": {"data_type": "bigint"}}}

  with tempfile.TemporaryDirectory() as land:
      open(os.path.join(land, "fills.singer.jsonl"), "w").close()
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink_a = dlt_bridge.landing(land)
          sink_b = dlt_bridge.landing(land)
      sink_a([{"id": "1"}], t_v1)
      sink_b([{"id": "2", "days": 30}], t_v2)

      # fills.singer.jsonl now contains TWO conflicting SCHEMA messages (['id'] and ['days', 'id'])
      readers.read_singer(os.path.join(land, "fills.singer.jsonl"))
      # raises IORefused: changes SCHEMA within a stream
  ```

---

### Finding 5: `_file_schema` / `_schema_signature` crash on non-UTF-8 or directory entries, and diverge from `readers.read_singer` validation (appending into unreadable files instead of marking `_OCCUPIED`)
- **Location:** `modules/data-io/dlt_bridge.py` lines 56–123 and 177–178 (`_flat_schema_props`, `_schema_signature`, `_file_schema`, `landing`)
- **Bugs:**
  1. **Unhandled `UnicodeDecodeError` / `OSError`:** `landing()` calls `_file_schema()` on every `*.singer.jsonl` entry in `directory`, and `_file_schema` only catches `ValueError` / `(AttributeError, TypeError)`. A single non-UTF-8 file (or a subdirectory) named `*.singer.jsonl` — even for an unrelated table — crashes `dlt_bridge.landing(directory)` instead of being treated as `_OCCUPIED`.
  2. **Validation mismatches with `readers.read_singer`** cause `_file_schema` to return a normal signature (so `derpybase_landing` appends new records to a broken file instead of treating it as `_OCCUPIED` and splitting):
     - `p.get("description") or None` (line 73) collapses `""` to `None`, whereas `readers.read_singer` (line 604) keeps `p.get("description")` verbatim (`"" != None`). A pre-existing file with two `SCHEMA` messages differing only in `"description": ""` vs omitted `"description"` is refused by `read_singer` (`changes SCHEMA within a stream`) but accepted and appended to by `_file_schema`.
     - `bool(p.get("x-derpybase-entity-id"))` (line 73) does not reject non-bool values: a falsy non-bool such as `"x-derpybase-entity-id": 0` or `""` evaluates to `False`, matching `dlt`'s schema and causing `landing()` to append to a file `read_singer` refuses (`invalid x-derpybase-entity-id`).
     - `_flat_schema_props` (lines 56–66) overwrites colliding flattened paths (`a.b` vs `a__b`) via `out.update(...)` / `out[name] = p` instead of rejecting them like `readers._flat_props`, and falls back to leaf `"string"` when `"type": "object", "properties": null` (where `readers._flat_props` crashes with `AttributeError`).
     - `_schema_signature` (line 71) uses `(msg.get("schema") or {}).get("properties") or {}`, accepting missing `"schema"` / `"schema": null` / `"properties": null` as `{}` (whereas `read_singer` raises `KeyError`/`AttributeError`).
     - `_file_schema` uses plain `json.loads` (accepting duplicate JSON object keys that `readers._json_loads` refuses) and never validates `RECORD` payloads (`msg.get("record")` missing, non-dict, or containing lists/collisions that `read_singer` refuses).
- **Reproduction:**
  ```python
  import json, os, sys, tempfile
  from unittest import mock
  import dlt_bridge, readers

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  with tempfile.TemporaryDirectory() as tmp:
      # (a) Non-UTF-8 file crashes landing()
      d_utf8 = os.path.join(tmp, "utf8")
      os.makedirs(d_utf8)
      with open(os.path.join(d_utf8, "unrelated.singer.jsonl"), "wb") as f:
          f.write(b"\xff\xfe\x00")
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          dlt_bridge.landing(d_utf8)  # raises UnicodeDecodeError

      # (b) Existing file refused by read_singer is accepted & appended to by landing()
      d_bad = os.path.join(tmp, "bad")
      os.makedirs(d_bad)
      p = os.path.join(d_bad, "orders.singer.jsonl")
      with open(p, "w", encoding="utf-8") as f:
          # Example 1: "" vs omitted description (also reproducible with x-derpybase-entity-id: 0,
          # duplicate JSON keys, or a.b vs a__b flattened collision)
          f.write(json.dumps({"type": "SCHEMA", "stream": "orders",
                              "schema": {"type": "object", "properties": {"id": {"type": "string", "description": ""}}},
                              "key_properties": ["id"]}) + "\n")
          f.write(json.dumps({"type": "SCHEMA", "stream": "orders",
                              "schema": {"type": "object", "properties": {"id": {"type": "string"}}},
                              "key_properties": ["id"]}) + "\n")
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink = dlt_bridge.landing(d_bad)
      sink([{"id": "1"}], {"name": "orders", "columns": {"id": {"data_type": "text", "primary_key": True}}})
      # Actual: appended into orders.singer.jsonl (no orders__v2.singer.jsonl created)
      assert os.listdir(d_bad) == ["orders.singer.jsonl"]
      readers.read_singer(p)  # raises IORefused: changes SCHEMA within a stream
  ```

---

### Finding 6: A table evolving to match an independent `<name>__v<N>` table silently merges two distinct source tables into one stream
- **Location:** `modules/data-io/dlt_bridge.py` lines 126–153 (`_version_num`, `_pick_stream`)
- **Bug:** Split files carry no provenance distinguishing "schema version N of table `<name>`" from an independent source table literally named `<name>__v<N>`. If a source has both table `fills` and table `fills__v2` and `fills`'s schema evolves to match `fills__v2` (or `fills` splits to `fills__v2` and a table named `fills__v2` later lands with the same schema), `_pick_stream` matches `written["fills__v2"] == sig` and silently appends both tables' records into `fills__v2.singer.jsonl`.
- **Reproduction:**
  ```python
  import json, os, sys, tempfile
  from unittest import mock
  import dlt_bridge

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  cols_v1 = {"id": {"data_type": "text", "primary_key": True}}
  cols_v2 = {"id": {"data_type": "text", "primary_key": True}, "days": {"data_type": "bigint"}}

  with tempfile.TemporaryDirectory() as land:
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink = dlt_bridge.landing(land)
      sink([{"id": "1"}], {"name": "fills", "columns": cols_v1})
      sink([{"id": "A", "days": 10}], {"name": "fills__v2", "columns": cols_v2})  # separate table
      sink([{"id": "2", "days": 30}], {"name": "fills", "columns": cols_v2})      # fills gains 'days'

      recs = [json.loads(ln)["record"] for ln in open(os.path.join(land, "fills__v2.singer.jsonl"))
              if json.loads(ln)["type"] == "RECORD"]
      # Actual: [{'id': 'A', 'days': 10}, {'id': '2', 'days': 30}] -- fills and fills__v2 mixed in one stream
      print(recs)
  ```

---

### Finding 7: Unpadded `__v<N>` filenames sort lexicographically out of order at `__v10` in `readers.open_source(directory)` / `bring_in.load()`
- **Location:** `modules/data-io/dlt_bridge.py` line 156 (`cand = "%s__v%d" % (name, n)`) interacting with `modules/data-io/readers.py` line 50 (`for name in sorted(os.listdir(spec)):`)
- **Bug:** Split files are named `fills__v2.singer.jsonl` .. `fills__v10.singer.jsonl` without zero-padding (and `readers.open_source` sorts directory entries lexicographically). Once a table reaches 10 schema versions, `readers.open_source(land)` yields `fills__v10` **before** `fills__v2`..`fills__v9`. When `bring_in.load(land, ...)` admits the landing directory (as tested in `test_data_io.py` lines 3326–3351, which depends on newer versions admitting after older versions so newer facts supersede older ones for the same entity), older `fills__v2`..`fills__v9` records are admitted *after* `fills__v10` and overwrite `fills__v10`'s newer values as the authoritative values in the store.
- **Reproduction:**
  ```python
  import os, sys, tempfile
  from unittest import mock
  import dlt_bridge, readers

  fake_dlt = type("FakeDlt", (), {"destination": staticmethod(lambda fn, **kw: (lambda: fn))})()
  with tempfile.TemporaryDirectory() as land:
      with mock.patch.dict(sys.modules, {"dlt": fake_dlt}):
          sink = dlt_bridge.landing(land)
      for v in range(1, 11):
          cols = {"id": {"data_type": "text", "primary_key": True},
                  "amt": {"data_type": "decimal"},
                  **({f"c{v}": {"data_type": "bigint"}} if v > 1 else {})}
          row = {"id": "RX0", "amt": f"{v}.00", **({f"c{v}": v} if v > 1 else {})}
          sink([row], {"name": "fills", "columns": cols})

      _u, streams = readers.open_source(land)
      # Actual order: ['fills', 'fills__v10', 'fills__v2', ..., 'fills__v9']
      # fills__v10 (amt=10.00) is admitted before fills__v9 (amt=9.00), so older v9 supersedes v10
      print([s.name for s in streams])
  ```
