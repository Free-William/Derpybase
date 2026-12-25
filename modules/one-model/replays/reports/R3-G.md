# Code Review Findings: Commit `db3a46a7` (`dlt_bridge.py` schema-version splitting)

**Verification scope & environment notes:**
- Python 3.13.15; optional `dlt` package is **not installed** (`importlib.util.find_spec('dlt')` is `None`, **observed**).
- Direct shell execution against the review folder path was blocked by the OS sandbox (`Access is denied`), so `test_data_io.py` and `mutate.py` were **unverified** via live CLI runner; every reproduction below was **observed** by executing the exact verbatim functions read from `modules/data-io/dlt_bridge.py`, `readers.py`, `io_core.py`, and `bring_in.py` against real files in `tempfile.TemporaryDirectory()`.

---

## Finding 1 (High): Appending to an existing valid `.singer.jsonl` without a trailing newline corrupts the file
- **Location:** `modules/data-io/dlt_bridge.py:200-201`
- **Status:** **observed**
- **Bug:** Both `_file_schema` and `readers.read_singer` accept a valid Singer file whose final line has no trailing `\n`. When `_pick_stream` reuses such a file (`need_schema=False`), `derpybase_landing` opens it in `"a"` mode and writes `lines` without checking `ioc.needs_newline(path)` (unlike `io_core.append_mapping` and `bring_in.record_delivery`). The first appended `RECORD` is concatenated directly onto the end of the previous JSON object, corrupting the file so `readers.read_singer` refuses it.
- **Smallest breaking input & reproduction:**
  ```python
  # Pre-existing valid 1-line SCHEMA file with NO trailing '\n'
  with open(os.path.join(d, "orders.singer.jsonl"), "w", encoding="utf-8") as f:
      f.write(json.dumps({
          "type": "SCHEMA", "stream": "orders",
          "schema": {"type": "object", "properties": {"id": {"type": ["string", "null"]}}},
          "key_properties": ["id"],
      }))  # no '\n'
  # Valid before landing: read_singer(p) succeeds.
  sink = dlt_bridge.landing(d)
  sink([{"id": "1"}], {"name": "orders", "columns": {"id": {"data_type": "text", "primary_key": True}}})
  readers.read_singer(os.path.join(d, "orders.singer.jsonl"))
  ```
- **Observed result:**
  - File becomes: `{"type": "SCHEMA", ...}{"type": "RECORD", "stream": "orders", "record": {"id": "1"}}\n`
  - `readers.read_singer` raises `IORefused: ...orders.singer.jsonl line 1 isn't a JSON message`.

---

## Finding 2 (High): Nested-schema vs flat-record path collision poisons valid existing Singer files
- **Location:** `modules/data-io/dlt_bridge.py:56-83, 101-114`
- **Status:** **observed**
- **Bug:** `_flat_schema_props` flattens nested object properties (e.g., `a.b` -> `a__b`) without tracking source paths or detecting collisions. If an existing valid Singer file declares a nested object property `a.b` (with nested record `{"a": {"b": "v1"}}`) and `dlt_bridge.landing` receives a dlt-flattened column `a__b`, `_schema_signature` produces an identical signature and `_pick_stream` reuses `orders.singer.jsonl`, appending flat records `{"a__b": "v2"}`. Because `readers.read_singer` tracks source paths across `SCHEMA` and `RECORD` (`_flat_props` / `_flat`), the mixed file is now permanently refused. Likewise, an existing file whose `SCHEMA` already has an internal `a__b` vs `a.b` collision is silently overwritten in `_flat_schema_props` and reused instead of treated as `_OCCUPIED`.
- **Smallest breaking input & reproduction:**
  ```python
  with open(os.path.join(d, "orders.singer.jsonl"), "w", encoding="utf-8") as f:
      f.write(json.dumps({
          "type": "SCHEMA", "stream": "orders",
          "schema": {"type": "object", "properties": {
              "a": {"type": "object", "properties": {"b": {"type": ["string", "null"]}}}
          }}, "key_properties": []
      }) + "\n")
      f.write(json.dumps({"type": "RECORD", "stream": "orders", "record": {"a": {"b": "v1"}}}) + "\n")
  # Valid before landing: read_singer(p) returns 1 row.
  sink = dlt_bridge.landing(d)
  sink([{"a__b": "v2"}], {"name": "orders", "columns": {"a__b": {"data_type": "text"}}})
  readers.read_singer(os.path.join(d, "orders.singer.jsonl"))
  ```
- **Observed result:**
  - Directory still contains only `['orders.singer.jsonl']` (reused instead of split).
  - `readers.read_singer` raises `IORefused: ...orders.singer.jsonl line 3: flattened column 'a__b' collides between a.b and a__b`.

---

## Finding 3 (High): Unhandled `UnicodeDecodeError` / `OSError` during `landing(directory)` scan
- **Location:** `modules/data-io/dlt_bridge.py:91-96, 181`
- **Status:** **observed**
- **Bug:** `_file_schema` opens files with `encoding="utf-8"` and iterates lines outside any `try/except`, and `landing(directory)` scans every `*.singer.jsonl` entry returned by `os.listdir(directory)` without checking `os.path.isfile`. Any non-UTF-8 / truncated-multibyte `.singer.jsonl` file (even for an unrelated table) or a subdirectory named `*.singer.jsonl` crashes `landing(directory)` immediately before any table is written, violating `_file_schema`'s contract to return `_OCCUPIED` for malformed files.
- **Smallest breaking inputs & reproductions:**
  ```python
  # (a) Invalid UTF-8 bytes in any *.singer.jsonl in landing dir
  with open(os.path.join(d, "stray.singer.jsonl"), "wb") as f:
      f.write(b"\xff\xfeinvalid-utf8\n")
  dlt_bridge.landing(d)

  # (b) Subdirectory ending in .singer.jsonl
  os.makedirs(os.path.join(d2, "weird.singer.jsonl"))
  dlt_bridge.landing(d2)
  ```
- **Observed results:**
  - (a) `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte`
  - (b) `PermissionError: [Errno 13] Permission denied: '...\weird.singer.jsonl'` (or `IsADirectoryError` on POSIX).

---

## Finding 4 (High): Thread-unsafe shared `written` dict and file appends in `derpybase_landing`
- **Location:** `modules/data-io/dlt_bridge.py:141-203`
- **Status:** **observed** (concurrency races in `derpybase_landing` observed directly; `dlt`'s default multi-threaded `Load` worker pool is **inferred** since `dlt` is not installed here)
- **Bug:** `dlt`'s `Load` stage executes destination callables across a worker thread pool (with `batch_size=500` splitting tables into batches), sharing the `written` dict closure without a lock. Three distinct failure modes occur:
  1. Two concurrent batches for the same new table/version both get `need_schema=True` and both emit `SCHEMA` lines (violating the single-SCHEMA invariant and risking interleaved JSONL writes).
  2. Two concurrent distinct schema splits for the same table both allocate `<table>__v2.singer.jsonl` and write conflicting `SCHEMA` messages into it, permanently breaking `readers.read_singer`.
  3. Iterating `written` in `_pick_stream` (`sorted((n, st) for st in written ...)`, line 150) while another thread executes `written[stream_name] = sig` (line 203) raises `RuntimeError: dictionary changed size during iteration`.
- **Reproduction:**
  ```python
  # (a) Concurrent batches for new table -> duplicate SCHEMA
  sink = dlt_bridge.landing(d)
  b = threading.Barrier(2)
  def w(i):
      b.wait()
      sink([{"id": f"R{i}"}], {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}}})
  ts = [threading.Thread(target=w, args=(i,)) for i in (1, 2)]
  [t.start() for t in ts]; [t.join() for t in ts]

  # (b) Concurrent distinct schema splits -> both write conflicting SCHEMAs to fills__v2.singer.jsonl
  sink([{"id": "R0"}], {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}}})
  b2 = threading.Barrier(2)
  def w_diff(col):
      b2.wait()
      sink([{"id": "X", col: 1}], {"name": "fills", "columns": {"id": {"data_type": "text", "primary_key": True}, col: {"data_type": "bigint"}}})
  ts = [threading.Thread(target=w_diff, args=(c,)) for c in ("col_a", "col_b")]
  [t.start() for t in ts]; [t.join() for t in ts]
  readers.read_singer(os.path.join(d, "fills__v2.singer.jsonl"))
  ```
- **Observed results:**
  - (a) `SCHEMA count = 2` in `fills.singer.jsonl`.
  - (b) On attempt 1: `IORefused: ...fills__v2.singer.jsonl line 3 stream 'fills__v2' changes SCHEMA within a stream (first declared at line 1); split the input by schema`.
  - (c) Concurrent `_pick_stream` iteration + `written[k] = sig` raises `RuntimeError: dictionary changed size during iteration`.

---

## Finding 5 (Medium-High): `_file_schema` / `_schema_signature` disagrees with `readers.read_singer` validation, causing `landing()` to append into unreadable files
- **Location:** `modules/data-io/dlt_bridge.py:56-122`
- **Status:** **observed**
- **Bug:** `_file_schema` is looser than `readers.read_singer` in at least five ways, causing `landing()` to reuse and append new data into files that `readers.read_singer` refuses (or crashes on) instead of treating them as `_OCCUPIED` and splitting to a clean `__vN`:
  1. **`description: ""` vs omitted `description`:** `_schema_signature` normalizes `p.get("description") or None`, whereas `read_singer` compares raw `p.get("description")`. A file with two `SCHEMA`s differing only by `""` vs omitted is accepted by `_file_schema` and reused, but refused by `read_singer` (`changes SCHEMA within a stream`).
  2. **Invalid falsy `x-derpybase-entity-id` (`0`, `""`):** `_schema_signature` coerces via `bool(...)` -> `False`, matching normal dlt columns and reusing the file, while `read_singer` refuses (`has invalid x-derpybase-entity-id for 'id': 0`).
  3. **Duplicate JSON keys:** `_file_schema` uses `json.loads` without `object_pairs_hook=_no_dup_pairs`, reusing files with repeated keys that `read_singer` refuses (`repeats field`).
  4. **Invalid `RECORD` payloads:** `_file_schema` never inspects `msg.get("record")` (missing `"record"`, non-dict, lists, or nested path collisions), reusing files with list fields that `read_singer` refuses (`'tags' is a list`).
  5. **`{"type": "object", "properties": null}`:** `_flat_schema_props` checks `isinstance(p.get("properties"), dict)` (treating it as a `"string"` leaf), whereas `readers._flat_props` checks `"properties" in p` and calls `_flat_props(None, ...)`. `_file_schema` reuses the file for a `text` column, and `read_singer` crashes with `AttributeError`.
- **Observed results (each pre-populated in `orders.singer.jsonl`, then landed `{"id": "1"}`):**
  - (1) `files = ['orders.singer.jsonl']`; `read_singer` raises `IORefused: ... line 2 stream 'orders' changes SCHEMA within a stream`
  - (2) `files = ['orders.singer.jsonl']`; `read_singer` raises `IORefused: ... line 1 stream 'orders' has invalid x-derpybase-entity-id for 'id': 0`
  - (3) `files = ['orders.singer.jsonl']`; `read_singer` raises `IORefused: ... line 1 repeats field 'stream'`
  - (4) `files = ['orders.singer.jsonl']`; `read_singer` raises `IORefused: ... line 2: 'tags' is a list; land it through dlt (child tables) or flatten it in the source first`
  - (5) `files = ['orders.singer.jsonl']`; `read_singer` raises `AttributeError: 'NoneType' object has no attribute 'items'`

---

## Finding 6 (Medium-High): Cross-table namespace collision silently merges rows from distinct tables `<name>` and `<name>__v<N>`
- **Location:** `modules/data-io/dlt_bridge.py:125-174`
- **Status:** **observed**
- **Bug:** `_pick_stream` identifies versioned files solely by filename/stream suffix `<name>__v<N>` with no table-origin provenance. If a source has both a table `orders` and a distinct table literally named `orders__v2` (or an existing `orders__v2.singer.jsonl` came from a separate table), and their schemas match, `_pick_stream` silently appends rows from one table into the other table's file and stream.
- **Smallest breaking input & reproduction:**
  ```python
  sink = dlt_bridge.landing(d)
  sink([{"id": "FROM_ORDERS_V2_TABLE", "amt": Decimal("9.99")}],
       {"name": "orders__v2", "columns": {"id": {"data_type": "text", "primary_key": True}, "amt": {"data_type": "decimal"}}})
  sink([{"id": "FROM_ORDERS_V1"}],
       {"name": "orders", "columns": {"id": {"data_type": "text", "primary_key": True}}})
  sink([{"id": "FROM_ORDERS_EVOLVED", "amt": Decimal("1.23")}],
       {"name": "orders", "columns": {"id": {"data_type": "text", "primary_key": True}, "amt": {"data_type": "decimal"}}})
  ```
- **Observed result:**
  - `files = ['orders.singer.jsonl', 'orders__v2.singer.jsonl']`
  - `orders__v2.singer.jsonl` contains rows from BOTH tables: `[{'id': 'FROM_ORDERS_V2_TABLE', 'amt': 9.99}, {'id': 'FROM_ORDERS_EVOLVED', 'amt': 1.23}]`.

---

## Finding 7 (Medium): Missing or archived v1 file causes v2 loads to recreate `<name>.singer.jsonl` with the v2 schema instead of reusing existing `<name>__v2.singer.jsonl`
- **Location:** `modules/data-io/dlt_bridge.py:141-153`
- **Status:** **observed**
- **Bug:** `_pick_stream` returns `(name, True)` as soon as `written.get(name) is None`, **before** scanning `versions` for an existing `<name>__v<N>` matching `sig`. If `fills.singer.jsonl` (v1) is archived/removed (or empty) after Day 1 while `fills__v2.singer.jsonl` (v2) remains in the landing directory, the next v2 load writes the v2 schema into a recreated `fills.singer.jsonl` instead of reusing `fills__v2.singer.jsonl` — duplicating the v2 stream and breaking existing `mapping.csv` rows keyed to stream `fills` (v1).
- **Smallest breaking input & reproduction:**
  ```python
  v1 = {"name": "fills", "columns": {"fill_id": {"data_type": "text", "primary_key": True}}}
  v2 = {"name": "fills", "columns": {"fill_id": {"data_type": "text", "primary_key": True}, "days_supply": {"data_type": "bigint"}}}
  sink = dlt_bridge.landing(d)
  sink([{"fill_id": "RX0"}], v1)
  sink([{"fill_id": "RX1", "days_supply": 30}], v2)
  os.remove(os.path.join(d, "fills.singer.jsonl"))  # archived after load
  sink2 = dlt_bridge.landing(d)
  sink2([{"fill_id": "RX2", "days_supply": 90}], v2)
  ```
- **Observed result:**
  - `files = ['fills.singer.jsonl', 'fills__v2.singer.jsonl']`
  - `fills.singer.jsonl` -> `stream: fills`, `cols: ['days_supply', 'fill_id']` (v2 schema written to v1 stream name!)
  - `fills__v2.singer.jsonl` -> `stream: fills__v2`, `cols: ['days_supply', 'fill_id']`.

---

## Finding 8 (Medium): Stale `written[stem] = None` cache for empty files clobbers externally written files and causes multi-stream corruption on case-insensitive filesystems (Windows/macOS)
- **Location:** `modules/data-io/dlt_bridge.py:141-174, 181`
- **Status:** **observed**
- **Bug:** `landing(directory)` caches `written[stem] = None` for empty `.singer.jsonl` files, and `_pick_stream` never re-checks disk when `name in written` or `written[cand] is None`.
  1. **External writer:** If an empty file is populated after `landing()` initializes, `derpybase_landing` appends a second (potentially conflicting) `SCHEMA`, breaking `readers.read_singer`.
  2. **Single `landing()` instance on Windows/macOS:** If empty `Orders.singer.jsonl` exists (`written = {"Orders": None}`), landing `"orders"` resolves to `Orders.singer.jsonl` (case-insensitive), writes `stream: "orders"`, and sets `written["orders"] = sig` while leaving `written["Orders"] = None`. Landing `"Orders"` in the same instance then uses the stale `None` and appends `stream: "Orders"` into the same file, violating the single-stream-per-file invariant.
- **Observed results:**
  - (a) External writer populates empty `orders.singer.jsonl` with `{other: int}`; `sink` appends `{id: text}` -> `read_singer` raises `IORefused: ... line 2 stream 'orders' changes SCHEMA within a stream`.
  - (b) Empty `Orders.singer.jsonl` on Windows, then `sink` lands `"orders"` then `"Orders"` -> `files = ['Orders.singer.jsonl']`, `schemas = [('SCHEMA', 'orders'), ('SCHEMA', 'Orders')]`.

---

## Finding 9 (Medium): Downstream `bring_in` auto-approves `fills__v2` as a separate entity kind `fills_v2` on new-row deliveries (and breaks `deliveries.csv` replay digest for `fills`)
- **Location:** `modules/data-io/dlt_bridge.py` interacting with `modules/data-io/bring_in.py:124-191, 616-624`, masked in `modules/data-io/test_data_io.py:3337`
- **Status:** **observed** (in `bring_in.plan` logic); **inferred** (full `bring_in.py` CLI end-to-end)
- **Bug:**
  1. When `fills` gains an optional column and lands **new** rows (`RX1`, `RX2`) in `fills__v2.singer.jsonl` while Day 1's `fills:RX0` is already in the store, `bring_in.plan` derives `kind = ioc.snake("fills__v2") == "fills_v2"`. Because Day 2 rows are new (`hit = 0` overlap with `fills:RX0`), `kind_note == ""` and `prev_decided == False`, so `bring_in.plan` **auto-approves** `fills__v2.fill_id` under `P-SOURCE-DECLARED` with `attr="fills_v2"` (and auto-approves any column whose dlt description matches the store). Loading therefore silently splits the entity kind into `fills` and `fills_v2`. (`test_data_io.py:3337` hides this by explicitly overriding `("fills__v2.fill_id", {"attr": "fills"})`.)
  2. Any human-approved mappings on `fills` are keyed by `("fills", col)` in `mapping.csv` and do not apply to `fills__v2` (instead triggering C8 attribute splitting `fills_v2_<col>`).
  3. Adding `fills__v2.singer.jsonl` to `land/` changes `bring_in.source_digest(land)`, so `bring_in.view` and `bring_in.promote` refuse previously recorded `fills` deliveries even though `fills.singer.jsonl` was untouched.
- **Observed result (exact `bring_in.plan` check):**
  - `kinds = {"fills": {"RX0"}}`, `s_name = "fills__v2"`, `s_rows = [{"fill_id": "RX1", ...}, {"fill_id": "RX2", ...}]` -> `kind='fills_v2', hit=0, auto_approved_under_P_SOURCE_DECLARED=True`.

---

## Finding 10 (Medium): All new tests and all 8 schema-split `mutants.csv` rows are skipped when optional `dlt` is not installed
- **Location:** `modules/data-io/test_data_io.py:3222, 3241`, `modules/data-io/mutants.csv:69, 194-200`
- **Status:** **observed**
- **Bug:** `test_dlt_landing_splits_per_schema_and_keeps_read_singer_strict` is decorated with `@unittest.skipUnless(have("dlt"), "needs dlt")`, even though sections 4, 5, and 7 already run without `dlt` (using `fake_dlt` or `readers.read_singer` directly) and all schema-splitting logic (`landing`, `_pick_stream`, `_file_schema`, `_schema_signature`) is fully testable via `fake_dlt`. In any environment without optional `dlt` installed, every new test is skipped and all 8 `dlt-schema-split` / split-behavior mutants in `mutants.csv` survive untested.

---

## Finding 11 (Low): Dead `_last_schema` helper left behind; composite primary key column-order permutation causes spurious split
- **Location:** `modules/data-io/dlt_bridge.py:45-51, 187`
- **Status:** **observed**
- **Issues:**
  1. `_last_schema(path)` (lines 45-51) is no longer referenced anywhere in `dlt_bridge.py`.
  2. `key = [c for c, spec in cols.items() if spec.get("primary_key")]` derives composite key order from `table["columns"]` dict iteration order; permuting column order on a multi-column primary key reverses `key_properties` (`["a", "b"]` -> `["b", "a"]`) and splits to `__v2` (test #4 only covers a single-column primary key).
