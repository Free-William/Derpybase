# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for data in and data out (DRAFT). Every check in bring_in and send_out has a known-bad input here.

  python -m unittest test_data_io -v
The Postgres tests run when DERPY_PG_URL names a database the test may create schemas in
(postgresql://USER:PASSWORD@HOST:5432/DB). The dlt, pyarrow, openpyxl and singer-sdk tests run when those are
installed, and say so when they skip.
"""
import ast
import builtins
import contextlib
import csv
import datetime as dt
import decimal
import glob
import hashlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402
import bring_in  # noqa: E402
import readers  # noqa: E402
import send_out  # noqa: E402

k = ioc.k
PG = os.environ.get("DERPY_PG_URL")


def have(mod):
    try:
        __import__(mod)
        return True
    except ImportError:
        return False


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return path


FILLS = ("fill_id,member_id,drug_class,fill_date,paid_amt,days_supply\n"
         "RX1,M1,statin,2026-01-02,12.50,30\nRX2,M2,ssri,2026-01-03,7.25,90\nRX3,M1,statin,2026-02-01,12.50,30\n"
         "RX4,M3,ssri,2026-02-11,7.25,30\nRX5,M2,statin,2026-03-01,12.50,30\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="derpy_io_")
        self.store_path = os.path.join(self.tmp, "store.db")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def csv_source(self, text=FILLS, name="fills.csv"):
        return write(os.path.join(self.tmp, "src", name), text)

    def bring(self, source, approvals=(("fills", {}),), learned_at="2026-12-01T00:00:00Z", out="plan"):
        out = os.path.join(self.tmp, out)
        os.makedirs(out, exist_ok=True)
        mpath = os.path.join(out, "mapping.csv")
        previous = ioc.read_mapping(mpath)
        _u, streams = readers.open_source(source)
        conn = ioc.open_store(self.store_path)
        rows = bring_in.plan(streams, conn, learned_at, previous=previous)
        ioc.append_mapping(mpath, [r for r in rows if previous.get((r["stream"], r["column"])) != r])
        for target, ch in approvals:
            bring_in.approve(mpath, target, learned_at=learned_at, **ch)
        return mpath, bring_in.load(source, mpath, self.store_path, learned_at)

    def count(self, table="store"):
        return ioc.open_store(self.store_path).execute("SELECT count(*) FROM %s" % table).fetchone()[0]


# ------------------------------------------------------------------------------------------------ licences

class Licences(unittest.TestCase):
    def test_registry_passes(self):
        self.assertEqual(ioc.check_registry(ioc.read_registry()), [])

    def test_known_bad_uses_are_refused(self):
        self.assertFalse(ioc.license_ok("GPL-3.0-only", "import"))          # never linked into Apache-2.0 code
        self.assertTrue(ioc.license_ok("GPL-3.0-only", "protocol"))         # the customer may run it as its own process
        self.assertFalse(ioc.license_ok("Elastic-2.0", "import"))
        self.assertFalse(ioc.license_ok("Elastic-2.0", "vendor"))
        self.assertTrue(ioc.license_ok("Elastic-2.0", "protocol"))
        self.assertFalse(ioc.license_ok("LGPL-3.0-only", "vendor"))
        self.assertTrue(ioc.license_ok("LGPL-3.0-only", "import"))
        self.assertFalse(ioc.license_ok("LicenseRef-Proprietary", "protocol"))
        self.assertFalse(ioc.license_ok("Some-New-Licence", "import"))        # unknown = proprietary until classified
        self.assertTrue(ioc.license_ok("Apache-2.0", "vendor"))
        with self.assertRaises(ValueError):
            ioc.license_ok("MIT", "borrow")

    def test_check_registry_flags_a_bad_row(self):
        rows = ioc.read_registry() + [{"id": "sling-imported", "direction": "both", "license": "GPL-3.0-only", "use": "import",
                                       "status": "built-tested", "adapter": "x"}]
        self.assertTrue(any("sling-imported" in b for b in ioc.check_registry(rows)))
        rows = [{"id": "no-adapter", "direction": "in", "license": "MIT", "use": "import", "status": "built-tested", "adapter": ""}]
        self.assertTrue(ioc.check_registry(rows))

    def test_every_connector_the_code_names_is_registered_built_and_allowed(self):
        reg = {r["id"]: r for r in ioc.read_registry()}
        named = set()
        for f in ("readers.py", "send_out.py", "bring_in.py", "demo.py"):
            with open(os.path.join(HERE, f), encoding="utf-8") as fh:
                src = fh.read()
            named |= {x for x in reg if '"%s"' % x in src}
        used = set(sum(send_out.CONNECTOR.values(), []))
        for cid in used | {"csv-stdlib", "jsonl-stdlib", "arrow-pyarrow", "duckdb-files", "xlsx-openpyxl", "sqlite-stdlib",
                           "postgres-psql", "singer-protocol", "airbyte-protocol"}:
            self.assertIn(cid, reg, cid)
            self.assertTrue(reg[cid]["status"].startswith("built"), cid)
            self.assertTrue(ioc.license_ok(reg[cid]["license"], reg[cid]["use"]), cid)
        self.assertTrue(used <= named, used - named)

    def test_no_python_here_imports_a_tool_whose_licence_forbids_it(self):
        """Every top-level package any .py in this folder imports is the standard library, this repository, or a
        registry row whose licence allows `import`. Known-bad: an import of airbyte_cdk's connectors or sling."""
        reg = ioc.read_registry()
        allowed = {"pyarrow": "arrow-pyarrow", "duckdb": "duckdb-files", "openpyxl": "xlsx-openpyxl", "dlt": "dlt",
                   "singer_sdk": "singer-sdk", "psycopg": "psycopg", "psycopg2": "psycopg2"}
        byid = {r["id"]: r for r in reg}
        ours = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(HERE, "*.py"))} | \
               {"derpybase_mini", "semantic_layer", "dbconnect", "demo_warehouse", "bi_roundtrip", "blend", "pagekit", "rowkit"}
        self.assertTrue(os.path.isfile(os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit", "pagekit.py")))
        stdlib = set(sys.stdlib_module_names)
        for p in glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "fixtures", "*.py")):
            with open(p, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                        [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
                for n in names:
                    top = n.split(".")[0]
                    if top in stdlib or top in ours:
                        continue
                    self.assertIn(top, allowed, "%s imports %s, which has no registry row" % (os.path.basename(p), top))
                    row = byid[allowed[top]]
                    # a fixture is Python that imports too: the same rule holds for it
                    self.assertTrue(ioc.license_ok(row["license"], "import"), "%s imports %s (%s)" % (p, top, row["license"]))


# ------------------------------------------------------------------------------------------------ readers

class Readers(Base):
    def test_exponent_ascii_digits_with_unicode_spacing(self):
        for kind in ("decimal", "double"):
            for token in (" 1e2 ", "\u00a01e2\u00a0", "\u202f1e2\u202f"):
                self.assertEqual(ioc.kernel_value(token, kind), "100")
            for token in ("１e2", "１e２", "1e２", "1.２e3"):
                self.assertEqual(ioc.kernel_value(token, kind), token)
        # End-to-end SQLite declared DECIMAL column with Unicode spacing vs non-ASCII digits
        db_path = os.path.join(self.tmp, "exp_space.db")
        con = sqlite3.connect(db_path)
        try:
            con.execute("CREATE TABLE amounts (v DECIMAL)")
            con.executemany("INSERT INTO amounts VALUES (?)",
                            [(s,) for s in ("\u00a01e2\u00a0", "\u202f1e2\u202f", "１e2", "1e２")])
            con.commit()
        finally:
            con.close()
        _, (stream,), holds = readers.open_typed("sqlite:///" + db_path)
        self.assertEqual([r["v"] for r in stream.rows[:2]], [decimal.Decimal("100"), decimal.Decimal("100")])
        self.assertEqual([r["v"] for r in stream.rows[2:]], ["１e2", "1e２"])
        self.assertEqual(len(holds), 2)
        self.assertTrue(all("not a plain decimal" in h["reason"] for h in holds))

    def test_unicode_digit_codes(self):
        cases = [
            ("-００１", "-１"),
            ("٠٠١", "١"),
            ("1.２", "1.2"),
            ("２０２６-01-15", "2026-01-16"),
            ("２０２６-01-15T12:00:00Z", "2026-01-16T12:00:00Z"),
        ]
        for pair in cases:
            with self.subTest(pair=pair):
                path = os.path.join(self.tmp, "digit_codes.csv")
                with open(path, "w", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerows([("code",), (pair[0],), (pair[1],)])
                _, (stream,), holds = readers.open_typed(path)
                self.assertEqual(holds, [])
                self.assertEqual(stream.columns[0]["type"], "string")
                self.assertEqual([r["code"] for r in stream.rows], list(pair))
                # Round-trip through write_csv (with CSVW sidecar and plain CSV)
                out_dir = os.path.join(self.tmp, "rt")
                os.makedirs(out_dir, exist_ok=True)
                table = send_out.Table("out", [("code", "string")], [{"code": v} for v in pair])
                out_csv, meta = send_out.write_csv([table], out_dir)
                _, (s_meta,), h_meta = readers.open_typed(out_csv)
                self.assertEqual(h_meta, [])
                self.assertEqual(s_meta.columns[0]["type"], "string")
                self.assertEqual([r["code"] for r in s_meta.rows], list(pair))
                os.remove(meta)
                _, (s_plain,), h_plain = readers.open_typed(out_csv)
                self.assertEqual(h_plain, [])
                self.assertEqual(s_plain.columns[0]["type"], "string")
                self.assertEqual([r["code"] for r in s_plain.rows], list(pair))
        # Explicit typed columns still keep non-ASCII digits intact (no silent normalization)
        self.assertEqual(ioc.kernel_value("１e2", "decimal"), "１e2")
        self.assertEqual(ioc.kernel_value("２０２６-01-15T12:00:00Z", "date"), "２０２６-01-15T12:00:00Z")

    def test_signed_padded_codes(self):
        for left, right in [("-001", "-1"), ("-00.50", "-0.50"), ("001", "1")]:
            self.assertEqual(ioc.infer_type([left, right]), "string")
        self.assertEqual(ioc.infer_type(["-0.50", "-1.50"]), "decimal")
        self.assertEqual(ioc.infer_type(["-12", "0"]), "int64")
        self.assertEqual(ioc.infer_type(["0.50", "1.50"]), "decimal")
        # End-to-end open_typed check on CSV: signed padded codes keep distinct raw spellings with zero holds
        for a, b, want in [
            ("001", "1", "string"), ("-001", "-1", "string"), ("-00.50", "-0.50", "string"),
            ("-0.50", "-1.50", "decimal"), ("-12", "0", "int64"), ("0.50", "1.50", "decimal"),
        ]:
            path = os.path.join(self.tmp, "signed_pad.csv")
            with open(path, "w", encoding="utf-8", newline="") as f:
                csv.writer(f).writerows([("code",), (a,), (b,)])
            _, (s,), holds = readers.open_typed(path)
            self.assertEqual(s.columns[0]["type"], want)
            vals = [r["code"] for r in s.rows]
            self.assertEqual([str(v) for v in vals], [a, b])
            self.assertEqual(len(set(vals)), 2)
            self.assertEqual(holds, [])

    def test_airbyte_catalog_consistency(self):
        path = os.path.join(self.tmp, "orders.jsonl")
        side = os.path.join(self.tmp, "catalog.json")
        def catalog(*streams):
            return {"type": "CATALOG", "catalog": {"streams": streams}}
        def record(order):
            return {"type": "RECORD", "record": {"stream": "orders", "data": {"id": order, "buyer": 7}}}
        first = {"name": "orders", "source_defined_primary_key": [["id"]],
                 "json_schema": {"properties": {"id": {"type": "integer"}, "buyer": {"type": "integer"}}}}
        for mode in ("late", "inline", "sidecar", "configured", "external"):
            for change in ("key", "type", "description", "repeat", "other"):
                with self.subTest(mode=mode, change=change):
                    last = json.loads(json.dumps(first))
                    if change == "key":
                        last["source_defined_primary_key"] = [["buyer"]]
                    elif change == "type":
                        last["json_schema"]["properties"]["id"]["type"] = "string"
                    elif change == "description":
                        last["json_schema"]["properties"]["id"]["description"] = "different meaning"
                    elif change == "other":
                        last["name"] = "other"
                    else:
                        last["json_schema"]["properties"] = dict(reversed(list(last["json_schema"]["properties"].items())))
                    spec = "airbyte:" + path
                    msgs = [record(1), record(2)]
                    if mode == "late":
                        msgs = [catalog(first), msgs[0], catalog(last), msgs[1]]
                    elif mode == "inline":
                        msgs.insert(0, catalog(first, last))
                    else:
                        spec += "?catalog=" + side
                        entries = [{"stream": first}] if mode == "configured" else [first]
                        if mode == "external":
                            entries.append(last)
                        else:
                            msgs.insert(0, catalog(last))
                        write(side, json.dumps({"streams": entries}))
                    write(path, "".join(json.dumps(m) + "\n" for m in msgs))
                    if change in ("repeat", "other"):
                        _, streams, holds = readers.open_typed(spec)
                        self.assertEqual((streams[0].key, [c["name"] for c in streams[0].columns],
                                          len(streams[0].rows), holds), (["id"], ["id", "buyer"], 2, []))
                    else:
                        with self.assertRaisesRegex(ioc.IORefused, "conflicting Airbyte catalogs"):
                            readers.open_typed(spec)

        # Flat-vs-nested path change, composite key reorder, key drop, field addition/removal, and non-list falsy pk
        flat_cat = {"name": "orders", "source_defined_primary_key": [["site__id"]],
                    "json_schema": {"properties": {"site__id": {"type": "string"}}}}
        nest_cat = {"name": "orders", "source_defined_primary_key": [["site", "id"]],
                    "json_schema": {"properties": {"site": {"type": "object", "properties": {"id": {"type": "string"}}}}}}
        nest_same_pk = {"name": "orders", "source_defined_primary_key": [],
                        "json_schema": {"properties": {"site": {"type": "object", "properties": {"id": {"type": "string"}}}}}}
        flat_same_pk = {"name": "orders", "source_defined_primary_key": [],
                        "json_schema": {"properties": {"site__id": {"type": "string"}}}}
        comp_a = {"name": "orders", "source_defined_primary_key": [["id"], ["buyer"]],
                  "json_schema": {"properties": {"id": {"type": "integer"}, "buyer": {"type": "integer"}}}}
        comp_b = {"name": "orders", "source_defined_primary_key": [["buyer"], ["id"]],
                  "json_schema": {"properties": {"id": {"type": "integer"}, "buyer": {"type": "integer"}}}}
        dropped_key = {"name": "orders", "json_schema": first["json_schema"]}
        added_col = {"name": "orders", "source_defined_primary_key": [["id"]],
                     "json_schema": {"properties": {"id": {"type": "integer"}, "buyer": {"type": "integer"},
                                                    "note": {"type": "string"}}}}
        for label, c1, c2, rec in (
            ("flat_vs_nested_same_pk", flat_same_pk, nest_same_pk, {"site__id": "S1"}),
            ("flat_vs_nested_pk", flat_cat, nest_cat, {"site__id": "S1"}),
            ("composite_reorder", comp_a, comp_b, {"id": 1, "buyer": 7}),
            ("drop_key", first, dropped_key, {"id": 1, "buyer": 7}),
            ("add_field", first, added_col, {"id": 1, "buyer": 7}),
        ):
            with self.subTest(extra=label):
                msgs = [catalog(c1), {"type": "RECORD", "record": {"stream": "orders", "data": rec}}, catalog(c2)]
                write(path, "".join(json.dumps(m) + "\n" for m in msgs))
                with self.assertRaisesRegex(ioc.IORefused, "conflicting Airbyte catalogs"):
                    readers.open_typed("airbyte:" + path)

        for falsy_pk in (False, 0, ""):
            with self.subTest(falsy_pk=falsy_pk):
                bad = dict(first, source_defined_primary_key=falsy_pk)
                write(path, json.dumps(catalog(bad)) + "\n" + json.dumps(record(1)) + "\n")
                with self.assertRaisesRegex(ioc.IORefused, "invalid Airbyte primary key"):
                    readers.open_typed("airbyte:" + path)

    def test_csv_types_are_conservative(self):
        p = self.csv_source("code,amount,when,flag\n007,1.50,2026-01-01,true\n010,2,2026-01-02,false\n")
        s = readers.read_csv(p)
        types = {c["name"]: c["type"] for c in s.columns}
        self.assertEqual(types, {"code": "string", "amount": "decimal", "when": "date", "flag": "boolean"})
        p = self.csv_source("n\n1\n2\nthree\n", "mixed.csv")
        self.assertEqual(readers.read_csv(p).columns[0]["type"], "string")

    def test_csv_record_width(self):
        for ext, sep in (("csv", ","), ("tsv", "\t")):
            for prefix in ("", ("ok" + sep + "1\n") * 26):
                for tail, valid in (("x", False), ("x" + sep + "1" + sep, False),
                                    ("x" + sep, True), ("x" + sep + '""', True),
                                    ('"x\ny"' + sep + "1", True)):
                    path = self.csv_source("id" + sep + "qty\n" + prefix + tail + "\n", "width." + ext)
                    for read in (readers.read_csv, readers.open_typed):
                        with self.subTest(ext=ext, prior=prefix.count("\n"), tail=tail, read=read.__name__):
                            if valid:
                                result = read(path)
                                stream = result if read is readers.read_csv else result[1][0]
                                self.assertEqual(len(stream.rows), prefix.count("\n") + 1)
                            else:
                                with self.assertRaises(ioc.IORefused):
                                    read(path)

    def test_csvw_key_matches_source(self):
        # 1. CSV and JSONL: every declared CSVW primaryKey column must exist in the resolved source columns.
        for fmt, data in (("csv", "id,qty\n001,7\n"), ("csv", "id,qty\n"),
                          ("jsonl", '{"id":"001","qty":7}\n'), ("jsonl", "")):
            path = os.path.join(self.tmp, "orders." + fmt)
            write(path, data)
            for key in (["tenant"], ["id", "tenant"]):
                for declared in (False, True):
                    with self.subTest(fmt=fmt, data=data, key=key, declared=declared):
                        schema = {"primaryKey": key}
                        if declared:
                            schema["columns"] = [{"name": n} for n in ("id", "qty", "tenant")]
                        write(path + "-metadata.json", json.dumps({"tableSchema": schema}))
                        if not data and declared:  # Empty JSONL takes all columns from CSVW.
                            self.assertEqual(readers.open_source(path)[1][0].key, key)
                        else:
                            with self.assertRaisesRegex(ioc.IORefused, "metadata.json.*absent.*tenant"):
                                readers.open_source(path)
        # Controls: reversed composite key order is retained on both CSV and JSONL.
        for fmt, data in (("csv", "id,qty,tenant\n001,7,X\n"), ("jsonl", '{"id":"001","qty":7,"tenant":"X"}\n')):
            path = os.path.join(self.tmp, "orders_rev." + fmt)
            write(path, data)
            write(path + "-metadata.json", json.dumps({"tableSchema": {
                "columns": [{"name": n} for n in ("id", "qty", "tenant")],
                "primaryKey": ["tenant", "id"],
            }}))
            s = readers.open_typed(path)[1][0]
            self.assertEqual(s.key, ["tenant", "id"])
            plan = bring_in.plan([s])
            keys = [r["column"] for r in sorted(plan, key=lambda r: int(r["key_order"] or 0)) if r["role"] == "key"]
            self.assertEqual(keys, ["tenant", "id"])
        # Empty-object JSONL row ({}) must not bypass derpybase:entityId column presence check.
        ej = write(os.path.join(self.tmp, "empty_obj.jsonl"), "{}\n")
        write(ej + "-metadata.json", json.dumps({"tableSchema": {
            "columns": [{"name": "id", "datatype": "string", "derpybase:entityId": True}],
            "primaryKey": "id",
        }}))
        with self.assertRaisesRegex(ioc.IORefused, "derpybase:entityId 'id' is not in columns"):
            readers.open_source(ej)

        # 2. Singer: invalid, duplicate, or absent key_properties columns must be refused, not silently shortened.
        sg_cases = (
            ("missing", ["id", "tenant"], "key_properties names columns absent"),
            ("duplicate", ["id", "id"], "repeats a column in key_properties"),
            ("invalid_str", "id", "invalid key_properties"),
            ("invalid_empty", [""], "invalid key_properties"),
        )
        for label, kp, pat in sg_cases:
            with self.subTest(singer_key=label):
                sp = write(os.path.join(self.tmp, "sg_%s.jsonl" % label), "\n".join([
                    json.dumps({"type": "SCHEMA", "stream": "orders",
                                "schema": {"type": "object", "properties": {"id": {"type": "string"}, "qty": {"type": "integer"}}},
                                "key_properties": kp}),
                    json.dumps({"type": "RECORD", "stream": "orders", "record": {"id": "001", "qty": 7}}),
                ]) + "\n")
                with self.assertRaisesRegex(ioc.IORefused, pat):
                    readers.open_source("singer:" + sp)

        # 3. Defense in depth: bring_in.plan() itself refuses a Stream with absent or duplicate declared keys.
        cols = [{"name": "id", "type": "string", "comment": None}, {"name": "qty", "type": "int64", "comment": None}]
        with self.assertRaisesRegex(ioc.IORefused, "declared key names columns absent"):
            bring_in.plan([ioc.Stream("orders", cols, [{"id": "001", "qty": "7"}], key=["id", "tenant"])])
        with self.assertRaisesRegex(ioc.IORefused, "declared key repeats a column"):
            bring_in.plan([ioc.Stream("orders", cols, [{"id": "001", "qty": "7"}], key=["id", "id"])])

    def test_csvw_ambiguous_schema(self):
        for fmt in ("csv", "jsonl"):
            for rows in ([], [{"id": "001", "qty": None}]):
                table = send_out.Table("orders", [("id", "string"), ("qty", "int64")], rows,
                                       key=["id"], meanings={"id": "Order number"})
                path = getattr(send_out, "write_" + fmt)([table], self.tmp)[0]
                side = path + "-metadata.json"
                with open(side, encoding="utf-8") as f:
                    schema = json.load(f)["tableSchema"]
                stream = readers.open_source(path)[1][0]
                self.assertEqual([(c["name"], c["type"]) for c in stream.columns], table.columns)
                self.assertEqual(readers.typed_rows(stream), (rows, []))
                for case in ("column", "member", "dup_pk", "dangling_pk", "bad_pk", "bad_col", "bad_dt"):
                    with self.subTest(fmt=fmt, rows=len(rows), case=case):
                        s_copy = json.loads(json.dumps(schema))
                        if case == "column":
                            s_copy["columns"].append({"name": "id", "datatype": "integer"})
                            payload = '{"tableSchema": ' + json.dumps(s_copy) + '}'
                            pat = "metadata.json.*repeats"
                        elif case == "member":
                            payload = '{"tableSchema": ' + json.dumps(s_copy)[:-1] + ', "primaryKey": "qty"}}'
                            pat = "metadata.json.*repeats"
                        elif case == "dup_pk":
                            s_copy["primaryKey"] = ["id", "id"]
                            payload = '{"tableSchema": ' + json.dumps(s_copy) + '}'
                            pat = "metadata.json.*repeats"
                        elif case == "dangling_pk":
                            s_copy["primaryKey"] = "missing"
                            payload = '{"tableSchema": ' + json.dumps(s_copy) + '}'
                            pat = "metadata.json.*not in tableSchema.columns"
                        elif case == "bad_pk":
                            s_copy["primaryKey"] = ""
                            payload = '{"tableSchema": ' + json.dumps(s_copy) + '}'
                            pat = "metadata.json.*invalid primaryKey"
                        elif case == "bad_col":
                            s_copy["columns"].append({"datatype": "integer"})
                            payload = '{"tableSchema": ' + json.dumps(s_copy) + '}'
                            pat = "metadata.json.*invalid column entry"
                        else:
                            s_copy["columns"][0]["datatype"] = {"base": "string"}
                            payload = '{"tableSchema": ' + json.dumps(s_copy) + '}'
                            pat = "metadata.json.*unsupported datatype"
                        write(side, payload)
                        with self.assertRaisesRegex(ioc.IORefused, pat):
                            readers.open_source(path)

    def test_empty_jsonl_keeps_csvw_schema(self):
        for fmt in ("csv", "jsonl", "singer"):
            for rows in ([], [{"id": "001", "qty": 3}]):
                with self.subTest(fmt=fmt, rows=len(rows)):
                    table = send_out.Table("orders", [("id", "string"), ("qty", "int64")], rows,
                                           key=["id"], meanings={"id": "Order number"})
                    sub = os.path.join(self.tmp, "empty_schema_%s_%d" % (fmt, len(rows)))
                    dest = sub + ".singer" if fmt == "singer" else sub
                    path = getattr(send_out, "write_" + fmt)([table], dest)[0]
                    stream = readers.read_singer(path)[0] if fmt == "singer" else readers.open_source(path)[1][0]
                    self.assertEqual([(c["name"], c["type"]) for c in stream.columns], table.columns)
                    self.assertEqual(stream.key, table.key)
                    self.assertEqual(stream.col("id")["comment"], "Order number")
                    typed, holds = readers.typed_rows(stream)
                    self.assertEqual(typed, rows)
                    self.assertEqual(holds, [])
                    self.assertTrue(send_out.same(send_out.checks(table), send_out.readback([table], dest, fmt)[table.name]))
        empty_dir = os.path.join(self.tmp, "empty_jsonl_unschematized")
        table = send_out.Table("orders", [("id", "string"), ("qty", "int64")], [], key=["id"],
                               meanings={"id": "Order number"})
        path = send_out.write_jsonl([table], empty_dir)[0]
        os.remove(path + "-metadata.json")
        unschematized = readers.read_jsonl(path)
        self.assertEqual(unschematized.columns, [])
        self.assertEqual(unschematized.key, [])

    def test_xlsx_effective_header_names(self):
        path = os.path.join(self.tmp, "audit.xlsx")
        open(path, "wb").close()
        sheet = mock.Mock(title="Audit")
        lib = mock.Mock()
        lib.load_workbook.return_value.worksheets = [sheet]
        cases = (
            (("id", "id"), None),
            ((1, "1"), None),
            (("column_2", None), None),
            ((None, "column_1"), None),
            (("", ""), None),
            (("id", None), [{"id": "left", "column_2": "right"}]),
            (("id", "other"), [{"id": "left", "other": "right"}]),
        )
        with mock.patch.dict(sys.modules, {"openpyxl": lib}):
            for header, expected in cases:
                def iter_rows(values_only=False, _hdr=header, **kwargs):
                    return iter([_hdr, ("left", "right")]) if values_only else iter([()])
                sheet.iter_rows.side_effect = iter_rows
                for read in (readers.open_source, readers.open_typed):
                    with self.subTest(header=header, reader=read.__name__):
                        if expected is not None:
                            self.assertEqual(read(path)[1][0].rows, expected)
                        else:
                            with self.assertRaisesRegex(ioc.IORefused, "Audit repeats a column name"):
                                read(path)

    def test_csv_known_bad(self):
        with self.assertRaises(ioc.IORefused):
            readers.read_csv(self.csv_source("a,a\n1,2\n", "dup.csv"))
        with self.assertRaises(ioc.IORefused):
            readers.read_csv(self.csv_source("a,b\n1,2,3\n", "ragged.csv"))
        with self.assertRaises(ioc.IORefused):
            readers.open_source(os.path.join(self.tmp, "nope.txt"))

    def test_jsonl_flattens_objects_and_refuses_lists(self):
        p = write(os.path.join(self.tmp, "a.jsonl"), '{"id": 1, "addr": {"city": "Kingsville", "zip": "70292"}}\n')
        s = readers.read_jsonl(p)
        self.assertEqual([c["name"] for c in s.columns], ["id", "addr__city", "addr__zip"])
        p = write(os.path.join(self.tmp, "b.jsonl"), '{"id": 1, "tags": ["a", "b"]}\n')
        with self.assertRaises(ioc.IORefused):
            readers.read_jsonl(p)

    def test_singer_refuses_batches_even_alongside_inline_records(self):
        schema = dict(type="SCHEMA", stream="orders", schema={"properties": {"id": {"type": "integer"}}},
                      key_properties=["id"])
        record = dict(type="RECORD", stream="orders", record={"id": 1})
        batch = dict(type="BATCH", stream="orders", encoding={"format": "jsonl", "compression": "gzip"},
                     manifest=["file:///fiction/orders.jsonl.gz"])
        for messages in ([batch], [schema, batch], [schema, record, batch], [schema, batch, record]):
            with self.subTest(messages=messages):
                path = write(os.path.join(self.tmp, "batch.jsonl"), "".join(json.dumps(m) + "\n" for m in messages))
                with self.assertRaisesRegex(ioc.IORefused, "line %d: Singer BATCH.*orders.*RECORD" %
                                            (messages.index(batch) + 1)):
                    readers.read_singer(path)

    def test_singer_schema_changes_within_stream(self):
        def schema(props, keys=(), s="orders", extra=None):
            sch = {"type": "object", "properties": props}
            if extra:
                sch.update(extra)
            return {"type": "SCHEMA", "stream": s, "schema": sch, "key_properties": list(keys)}

        def rec(s="orders", **values):
            return {"type": "RECORD", "stream": s, "record": values}

        txt = {"type": "string"}
        num = {"type": "integer"}
        a = schema({"id": txt, "sku": txt}, ["id"])
        b = schema({"id": num, "sku": txt}, ["id"])
        r = rec(id="0012", sku="A")
        flat = schema({"site__id": txt})
        nested = schema({"site": {"type": "object", "properties": {"id": txt}}})
        one = [("orders", ["id"], [r["record"]])]
        path = os.path.join(self.tmp, "singer_schema.jsonl")

        qty = {"type": ["integer", "null"]}
        plus = schema({"sku": txt, "id": txt, "qty": qty}, ["id"])
        accepted = (
            ("nullable_growth", [a, r, plus, rec(id="B", sku="C", qty=3), plus],
             [("orders", ["id"], [dict(r["record"], qty=None), {"id": "B", "sku": "C", "qty": 3}])]),
            ("single", [a, r], one),
            ("repeat", [a, r, a, r], [("orders", ["id"], [r["record"], r["record"]])]),
            ("reordered", [a, r, schema({"sku": txt, "id": txt}, ["id"])], one),
            ("numeric_constraint_repeat", [
                schema({"id": txt, "sku": txt}, ["id"], extra={"multipleOf": 0.1}), r,
                schema({"id": txt, "sku": txt}, ["id"], extra={"multipleOf": 0.1}),
            ], one),
            ("independent", [a, r, schema({"id": num}, s="other"), rec("other", id=3)],
             one + [("other", [], [{"id": 3}])]),
            ("nested_repeat", [nested, rec(site={"id": "W"}), nested],
             [("orders", [], [{"site__id": "W"}])]),
        )
        for label, msgs, expected in accepted:
            with self.subTest(label=label):
                write(path, "".join(json.dumps(m) + "\n" for m in msgs))
                _u, ss, holds = readers.open_typed("singer:" + path)
                self.assertEqual(holds, [])
                self.assertEqual([(s.name, s.key, s.rows) for s in ss], expected)

        refused = (
            ("rename", [a, r, schema({"id": txt, "code": txt}, ["id"])], "dropped or renamed.*sku"),
            ("drop_added", [a, r, plus, a], "dropped or renamed.*qty"),
            ("required", [a, r, dict(plus, schema=dict(plus["schema"], required=["qty"]))], "required.*qty"),
            ("used", [a, rec(id="B", qty="007"), plus], "earlier RECORD.*qty"),
            ("new_identity", [schema({"id": txt}), rec(id="0012"),
                              schema({"id": txt, "eid": dict(qty, **{"x-derpybase-entity-id": True})})],
             "new identity.*eid"),
            ("nested_required", [a, r, schema({"id": txt, "sku": txt, "detail": {
                "type": "object", "properties": {"qty": qty}, "required": ["qty"]}}, ["id"])],
             "required.*detail__qty"),
            ("nullable_change", [a, r, schema({"id": txt, "sku": {"type": ["string", "null"]}}, ["id"])], "type.*sku"),
            ("nonnullable", [a, r, schema({"id": txt, "sku": txt, "qty": num}, ["id"])], "non-nullable.*qty"),
            ("leading_zeros", [a, r, b], "line 3 stream 'orders' changes SCHEMA.*first declared at line 1"),
            ("integer_to_text", [b, rec(id=12, sku="A"), a], "line 3 stream 'orders' changes SCHEMA.*first declared at line 1"),
            ("replace_key", [a, r, dict(a, key_properties=["sku"])], "changes SCHEMA.*first declared at line 1"),
            ("drop_key", [a, r, dict(a, key_properties=[])], "changes SCHEMA.*first declared at line 1"),
            ("reorder_key", [dict(a, key_properties=["id", "sku"]), r, dict(a, key_properties=["sku", "id"])],
             "changes SCHEMA.*first declared at line 1"),
            ("change_meaning", [a, r, schema({"id": txt, "sku": dict(txt, description="price")}, ["id"])],
             "changes SCHEMA.*first declared at line 1"),
            ("drop_field", [a, r, schema({"id": txt}, ["id"])], "changes SCHEMA.*first declared at line 1"),
            ("add_field", [a, rec(id="0012", sku="A", qty="007"), schema({"id": txt, "sku": txt, "qty": num}, ["id"])],
             "changes SCHEMA.*first declared at line 1"),
            ("flat_then_nested", [flat, nested, rec(site={"id": "W"})], "flattened schema column 'site__id' collides"),
            ("nested_then_flat", [nested, flat, rec(site__id="W")], "flattened schema column 'site__id' collides"),
            ("interleaved", [a, r, schema({"id": txt}, s="other"), b],
             "line 4 stream 'orders' changes SCHEMA.*first declared at line 1"),
        )
        for label, msgs, pattern in refused:
            with self.subTest(label=label):
                write(path, "".join(json.dumps(m) + "\n" for m in msgs))
                with self.assertRaisesRegex(ioc.IORefused, pattern):
                    readers.open_typed("singer:" + path)

    def test_singer_known_bad_and_exact_decimals(self):
        bad = write(os.path.join(self.tmp, "bad.singer.jsonl"), '{"type": "RECORD", "stream": "s", "record": {"a": 1}}\n')
        with self.assertRaises(ioc.IORefused):
            readers.read_singer(bad)
        other = write(os.path.join(self.tmp, "other.singer.jsonl"), '{"type": "SCHEMA", "stream": "a", "schema": {"properties": '
                      '{"x": {"type": "integer"}}}, "key_properties": []}\n{"type": "RECORD", "stream": "b", "record": {"x": 1}}\n')
        with self.assertRaises(ioc.IORefused):
            readers.read_singer(other)
        odd = write(os.path.join(self.tmp, "odd.singer.jsonl"), '{"type": "SCHEMA", "stream": "s", "schema": {"properties": {}}, '
                    '"key_properties": []}\n{"type": "HELLO"}\n')
        with self.assertRaises(ioc.IORefused):
            readers.read_singer(odd)
        ok = write(os.path.join(self.tmp, "ok.singer.jsonl"),
                   '{"type": "SCHEMA", "stream": "s", "schema": {"properties": {"id": {"type": "string"}, "amt": {"type": ["number", "null"]}}}, '
                   '"key_properties": ["id"]}\n{"type": "RECORD", "stream": "s", "record": {"id": "a", "amt": 12345678901.123456789}}\n')
        s = readers.read_singer(ok)[0]
        self.assertEqual(s.rows[0]["amt"], "12345678901.123456789")
        self.assertEqual(s.key, ["id"])

    def test_airbyte_with_and_without_catalog(self):
        fx = os.path.join(HERE, "fixtures")
        s = readers.read_airbyte("%s?catalog=%s" % (os.path.join(fx, "airbyte_source_faker_products.jsonl"),
                                                    os.path.join(fx, "airbyte_source_faker_catalog.json")))[0]
        self.assertEqual(s.key, ["id"])
        self.assertEqual(len(s.rows), 20)
        self.assertEqual(s.col("year")["type"], "int64")
        s2 = readers.read_airbyte(os.path.join(fx, "airbyte_source_faker_products.jsonl"))[0]
        self.assertEqual(s2.key, [])                           # no catalog: no key is guessed
        bad = write(os.path.join(self.tmp, "ab.jsonl"), '{"type": "RECORD", "record": {"stream": "x", "data": {"l": [1]}}}\n')
        with self.assertRaises(ioc.IORefused):
            readers.read_airbyte(bad)

    def test_airbyte_namespace_is_part_of_stream_identity(self):
        def obj(ns, name="orders", schema=False):
            if schema:
                x = {"name": name, "source_defined_primary_key": [["id"]],
                     "json_schema": {"properties": {"id": {"type": "integer"}}}}
            else:
                x = {"stream": name, "data": {"id": 7}}
            if ns != "-":
                x["namespace"] = ns
            return x

        path = os.path.join(self.tmp, "orders.jsonl")
        side = os.path.join(self.tmp, "catalog.json")
        # Full 35-case matrix across records, inline, sidecar, configured, and late catalogs
        for mode in ("records", "inline", "sidecar", "configured", "late"):
            for a, b, name in (
                ("east", "west", "orders"),
                ("west", "east", "orders"),
                ("east", "-", "orders"),
                ("-", "west", "orders"),
                ("east", "east", "orders"),
                ("-", None, "orders"),
                ("east", "west", "sales"),
            ):
                recs = [{"type": "RECORD", "record": obj(a)}]
                if mode == "records":
                    recs.append({"type": "RECORD", "record": obj(b, name)})
                else:
                    cat = {"streams": [obj(b, name, schema=True)]}
                    msg = {"type": "CATALOG", "catalog": cat}
                    if mode == "inline":
                        recs.insert(0, msg)
                    elif mode == "late":
                        recs.append(msg)
                    else:
                        if mode == "configured":
                            cat = {"streams": [{"stream": cat["streams"][0]}]}
                        write(side, json.dumps(cat))
                write(path, "".join(json.dumps(r) + "\n" for r in recs))
                spec = "airbyte:" + path + ("?catalog=" + side if mode in ("configured", "sidecar") else "")
                should_refuse = name == "orders" and a != b and (a, b) != ("-", None)
                if should_refuse:
                    with self.assertRaisesRegex(ioc.IORefused, "conflicting namespaces", msg=(mode, a, b, name)):
                        readers.open_typed(spec)
                else:
                    _u, streams, holds = readers.open_typed(spec)
                    self.assertEqual(holds, [], (mode, a, b, name))
                    if mode == "records" and name == "orders":
                        self.assertEqual([(s.name, s.key, s.rows) for s in streams],
                                         [("orders", [], [{"id": 7}, {"id": 7}])], (mode, a, b, name))
                    elif mode == "records":
                        self.assertEqual([(s.name, s.key, s.rows) for s in streams],
                                         [("orders", [], [{"id": 7}]), (name, [], [{"id": 7}])], (mode, a, b, name))
                    else:
                        want_key = ["id"] if name == "orders" else []
                        self.assertEqual([(s.name, s.key, s.rows) for s in streams],
                                         [("orders", want_key, [{"id": 7}])], (mode, a, b, name))

        # Conflicting duplicate stream names inside a single external or inline catalog are also refused
        dup_cat = {"streams": [obj("east", "orders", schema=True), obj("west", "orders", schema=True)]}
        write(side, json.dumps(dup_cat))
        write(path, json.dumps({"type": "RECORD", "record": obj("east")}) + "\n")
        with self.assertRaisesRegex(ioc.IORefused, "conflicting namespaces"):
            readers.read_airbyte(path + "?catalog=" + side)
        write(path, json.dumps({"type": "CATALOG", "catalog": dup_cat}) + "\n"
              + json.dumps({"type": "RECORD", "record": obj("east")}) + "\n")
        with self.assertRaisesRegex(ioc.IORefused, "conflicting namespaces"):
            readers.read_airbyte(path)

        # Empty-string namespace conflicts with omitted/null, but agrees with itself
        write(path, json.dumps({"type": "RECORD", "record": obj("")}) + "\n"
              + json.dumps({"type": "RECORD", "record": obj("-")}) + "\n")
        with self.assertRaisesRegex(ioc.IORefused, "conflicting namespaces"):
            readers.read_airbyte(path)
        write(path, json.dumps({"type": "RECORD", "record": obj("")}) + "\n"
              + json.dumps({"type": "RECORD", "record": obj("")}) + "\n")
        stream, = readers.read_airbyte(path)
        self.assertEqual(len(stream.rows), 2)

    def test_airbyte_nested_and_composite_primary_keys(self):
        path = os.path.join(self.tmp, "ab_keys.jsonl")
        cat_path = os.path.join(self.tmp, "ab_keys.json")
        schema = {"tenant": {"type": "string"},
                  "buyer": {"type": "object", "properties": {"id": {"type": "integer"}}}}
        for mode in ("inline", "late", "configured"):
            for pk in ([["tenant"]], [["buyer", "id"]], [["tenant"], ["buyer", "id"]], [["buyer", "id"], ["tenant"]]):
                with self.subTest(mode=mode, pk=pk):
                    stream_def = {"name": "orders", "namespace": "east",
                                  "json_schema": {"properties": schema},
                                  "source_defined_primary_key": pk}
                    recs = [{"type": "RECORD", "record": {
                        "stream": "orders", "namespace": "east",
                        "data": {"tenant": "A" if len(pk) > 1 else str(i), "buyer": {"id": i}},
                    }} for i in (7, 8)]
                    spec = "airbyte:" + path
                    if mode == "configured":
                        write(cat_path, json.dumps({"streams": [{"stream": stream_def}]}))
                        spec += "?catalog=" + cat_path
                    else:
                        recs.insert(0 if mode == "inline" else 2,
                                    {"type": "CATALOG", "catalog": {"streams": [stream_def]}})
                    write(path, "".join(json.dumps(r) + "\n" for r in recs))
                    _u, streams, holds = readers.open_typed(spec)
                    self.assertEqual(holds, [])
                    s, = streams
                    expected = ["__".join(p) for p in pk]
                    self.assertEqual(s.key, expected)
                    self.assertEqual([str(r["buyer__id"]) for r in s.rows], ["7", "8"])
                    approved_keys = [r["column"] for r in bring_in.plan(streams)
                                     if r["role"] == "key" and r["status"] == "approved"]
                    self.assertEqual(set(approved_keys), set(expected))

        # Literal double-underscore field matches declared literal key, never a nested path
        lit_rec = {"type": "RECORD", "record": {"stream": "orders", "data": {"buyer__id": 7}}}
        lit_ok = {"type": "CATALOG", "catalog": {"streams": [{
            "name": "orders",
            "json_schema": {"properties": {"buyer__id": {"type": "integer"}}},
            "source_defined_primary_key": [["buyer__id"]],
        }]}}
        write(path, json.dumps(lit_ok) + "\n" + json.dumps(lit_rec) + "\n")
        self.assertEqual(readers.read_airbyte(path)[0].key, ["buyer__id"])

        # Mismatched literal vs nested, absent field, object container, empty/non-string/duplicate/non-list keys are refused
        bad_cases = (
            ("literal_masquerade", {"buyer__id": {"type": "integer"}}, [["buyer", "id"]], {"buyer__id": 7}, "does not match a column"),
            ("absent_field", schema, [["missing"]], {"tenant": "A", "buyer": {"id": 7}}, "does not match a column"),
            ("object_container", schema, [["buyer"]], {"tenant": "A", "buyer": {"id": 7}}, "does not match a column"),
            ("empty_path", schema, [[]], {"tenant": "A", "buyer": {"id": 7}}, "invalid Airbyte primary key path"),
            ("non_string_segment", schema, [[1]], {"tenant": "A", "buyer": {"id": 7}}, "invalid Airbyte primary key path"),
            ("duplicate_key", schema, [["tenant"], ["tenant"]], {"tenant": "A", "buyer": {"id": 7}}, "is repeated"),
            ("non_list_pk", schema, "tenant", {"tenant": "A", "buyer": {"id": 7}}, "invalid Airbyte primary key"),
        )
        for label, props, pk, rec_data, pattern in bad_cases:
            with self.subTest(bad=label):
                cat = {"type": "CATALOG", "catalog": {"streams": [{
                    "name": "orders",
                    "json_schema": {"properties": props},
                    "source_defined_primary_key": pk,
                }]}}
                rec = {"type": "RECORD", "record": {"stream": "orders", "data": rec_data}}
                write(path, json.dumps(cat) + "\n" + json.dumps(rec) + "\n")
                with self.assertRaisesRegex(ioc.IORefused, pattern):
                    readers.read_airbyte(path)

    def test_database_read_leaves_the_file_unchanged(self):
        db = os.path.join(self.tmp, "w.db")
        con = sqlite3.connect(db)
        con.executescript("CREATE TABLE t (id TEXT PRIMARY KEY, v INTEGER); INSERT INTO t VALUES ('a', 1), ('b', 2);")
        con.commit()
        con.close()
        before = hashlib.sha256(open(db, "rb").read()).hexdigest()
        _u, streams = readers.open_source("sqlite:///" + db)
        self.assertEqual(streams[0].key, ["id"])
        self.assertEqual(hashlib.sha256(open(db, "rb").read()).hexdigest(), before)

    @unittest.skipUnless(have("duckdb") and have("pyarrow"), "needs duckdb and pyarrow")
    def test_parquet_through_duckdb_when_pyarrow_is_missing(self):
        self.bring(self.csv_source())
        out = os.path.join(self.tmp, "pq")
        send_out.send(self.store_path, "parquet:" + out)
        _u, via_arrow = readers.open_source(os.path.join(out, "fills.parquet"))
        real = builtins.__import__

        def no_arrow(name, *a, **kw):
            if name.startswith("pyarrow"):
                raise ImportError(name)
            return real(name, *a, **kw)
        builtins.__import__ = no_arrow
        try:
            used, via_duck = readers.open_source(os.path.join(out, "fills.parquet"))
        finally:
            builtins.__import__ = real
        self.assertEqual(used, ["duckdb-files"])
        self.assertEqual(via_duck[0].rows, via_arrow[0].rows)


# ------------------------------------------------------------------------------------------------ plan, approve, load

class IntakeExportRules(Base):
    def test_receipt_preflight(self):
        stream = readers.read_csv(self.csv_source())
        stream.name = "sub/nested"
        with mock.patch.object(readers, "open_source", return_value=(["csv"], [stream])):
            with self.assertRaisesRegex(ioc.IORefused, "receipt"):
                bring_in.load("source", os.path.join(self.tmp, "mapping.csv"), self.store_path, out_dir=self.tmp)
        self.assertFalse(os.path.exists(self.store_path))

    def test_replay_metadata(self):
        src = self.csv_source()
        path, _ = self.bring(src, approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        side = write(src + "-metadata.json", "{}")
        with self.assertRaisesRegex(ioc.IORefused, "changed"):
            bring_in.view(path, "fills")
        with self.assertRaisesRegex(ioc.IORefused, "changed"):
            bring_in.promote(path, "fills.days_supply", self.store_path)
        os.remove(side)
        self.assertTrue(bring_in.view(path, "fills")[1])

    def test_export_identity(self):
        def fact(a, v, start=None):
            return dict(entity="doc:abc", attr=a, value=v, valid_from=start, valid_to=None, approval="approved")
        data = [fact("doc_amount", "100", "2026-06-01"), fact("doc_amount", "50"), fact("id", "other")]
        terms = {a: dict(attr=a, approval="approved", type="text") for a in ("doc_amount", "id")}
        with mock.patch.object(send_out, "_rows", return_value=data), \
                mock.patch.object(send_out, "_source_order", return_value=({}, {})), \
                mock.patch.object(send_out, "_open_holds", return_value=[dict(entity="term:x"), dict(entity="edge:y")]), \
                mock.patch.object(ioc, "dictionary", return_value=terms):
            self.assertEqual([t.name for t in send_out.wide_tables(None)], ["doc"])
            t, d = send_out.select(None, kinds=["doc"])
            self.assertEqual((t.rows[0]["id"], t.rows[0]["amount"]), ("abc", "100"))
            self.assertIn("other", t.rows[0].values())
            self.assertEqual({r["attr"] for r in d.rows}, set(terms))
            terms["id"]["approval"] = "proposed"
            with self.assertRaisesRegex(ioc.IORefused, "term:id"):
                send_out.select(None, approved_only=True)

    def test_sqlite_destination_preflight(self):
        tab = send_out.Table("doc", [("v", "string")], [{"v": "a"}])
        path = os.path.join(self.tmp, "export.db")
        send_out.write_sqlite([tab], path)
        with self.subTest("alias"), self.assertRaisesRegex(ioc.IORefused, "over the source store"):
            send_out.send(path, "sqlite:///" + path)
        tab.name = "Doc"
        send_out.write_sqlite([tab], path)
        with self.subTest("case"), contextlib.closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT DISTINCT tbl FROM _derpy_comments").fetchall(), [("Doc",)])
        tab.name = "Straße"
        send_out.write_sqlite([tab], path)
        with contextlib.closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE STRASSE (original TEXT)")
        tab.name = "STRASSE"
        with self.assertRaisesRegex(ioc.IORefused, "does not own"):
            send_out.write_sqlite([tab], path)
        with open(path, "wb") as f:
            f.write(b"plain text" * 50)
        with self.assertRaises(ioc.IORefused):
            send_out.write_sqlite([tab], path)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), b"plain text" * 50)

    def test_upgrade_declared_code_and_inferred_comment(self):
        c = dict(name="status", type="string", comment="Vendor status")
        stream = ioc.Stream("visits", [c], [{"status": "open"}])
        row, = bring_in.plan([stream])
        old = dict(row, type="code", status="approved", origin="declared",
                   allowed="open|closed", source_declaration="")
        upgraded, = bring_in.plan([stream], previous={("visits", "status"): old})
        self.assertEqual((upgraded["status"], upgraded["allowed"]), ("approved", "open|closed"))
        c.update(type="int64")
        self.assertEqual(bring_in.plan([stream])[0]["source_declaration"], row["source_declaration"])

    def test_sqlite_type_is_declared(self):
        path = os.path.join(self.tmp, "typed.sqlite")
        with contextlib.closing(sqlite3.connect(path)) as db:
            db.execute("create table visits (amount INTEGER)")
        stream, = readers.read_database("sqlite:///" + path)[1]
        self.assertTrue(stream.columns[0].get("declared_type"))

    def test_repeat_person_decision(self):
        s = ioc.Stream("visits", [dict(name="status", type="string", declared_type=True,
                                       comment="Vendor status")], [{"status": "open"}])
        path = os.path.join(self.tmp, "mapping.csv")
        ioc.append_mapping(path, bring_in.plan([s]))
        bring_in.approve_codes(path, "visits.status", [dict(code="open"), dict(code="closed")],
                               meaning="Clinic status")
        previous = ioc.read_mapping(path)
        row, = bring_in.plan([s], previous=previous)
        self.assertEqual((row["status"], row["meaning"], row["allowed"]),
                         ("approved", "Clinic status", "open|closed"))
        legacy = dict(previous["visits", "status"])
        legacy.pop("source_declaration")
        migrated, = bring_in.plan([s], previous={("visits", "status"): legacy})
        self.assertEqual(migrated, row)
        s.columns[0]["comment"] = "Revised vendor status"
        changed, = bring_in.plan([s], previous=previous)
        self.assertEqual(changed["status"], "proposed")
        s.columns[0].update(comment="Vendor status", type="boolean")
        for _ in range(2):
            row, = bring_in.plan([s], previous=previous)
            self.assertEqual((row["status"], row["type"], row["allowed"]), ("proposed", "code", "false|true"))
            previous = {("visits", "status"): row}

    def test_destination_ownership(self):
        tab = send_out.Table("doc", [("v", "string")], [{"v": "a"}])
        path = os.path.join(self.tmp, "export.db")
        send_out.write_sqlite([tab], path)
        send_out.write_sqlite([tab], path)
        with contextlib.closing(sqlite3.connect(self.store_path)) as db:
            db.execute("CREATE TABLE doc (original TEXT)")
            with self.assertRaises(ioc.IORefused):
                send_out.write_sqlite([tab], self.store_path)
            db.execute("SELECT original FROM doc")
        tab.rows = [{"v": "one\n\\.\ntwo"}]
        with mock.patch.object(send_out.shutil, "which", return_value="psql"), \
                mock.patch.object(send_out.subprocess, "run") as run:
            with self.assertRaisesRegex(ioc.IORefused, "end marker"):
                send_out.write_postgres([tab], "postgresql://localhost/test?schema=sample", self.tmp)
            run.assert_not_called()

    def test_declarations_and_person_review(self):
        s = ioc.Stream("orders", [dict(name="qty", type="int64", comment="Quantity")], [{"qty": "1"}])
        mapping = {("orders", "qty"): bring_in.plan([s])[0]}
        with contextlib.closing(k.connect(approval="person", real_clock=False)) as db:
            with self.assertRaisesRegex(ioc.IORefused, "dictionary"):
                bring_in.load_stream(db, s, mapping, "csv")
            bring_in.propose_terms(db, s, mapping, "csv", "2026-01-01T00:00Z")
            self.assertEqual(ioc.dictionary(db)["qty"]["approval"], "proposed")
            self.assertFalse(db.execute("SELECT 1 FROM current WHERE entity LIKE 'orders:%'").fetchone())
            k.approve(db, "term:qty", "tester", "review1", "2026-01-02T00:00Z")
            bring_in.load_stream(db, s, mapping, "csv", "2026-01-03T00:00Z")
        s.columns[0].update(type="string", comment="Other")
        self.assertEqual(bring_in.plan([s], previous=mapping)[0]["status"], "proposed")
        s = readers.read_csv(self.csv_source("id,valid_from,effective_date,qty\n1,2026-01-01,2026-02-01,3\n"))
        rows = {(s.name, r["column"]): dict(r, status="approved") for r in bring_in.plan([s])}
        with contextlib.closing(k.connect()) as db, self.assertRaisesRegex(ioc.IORefused, "multiple approved"):
            bring_in.load_stream(db, s, rows, "csv")

    def test_stream_identity(self):
        src = self.csv_source(name="sales.2026.csv")
        path, _ = self.bring(src, approvals=[("sales.2026.fill_id", {}), ("sales.2026.paid_amt", {})])
        bring_in.promote(path, "sales.2026.days_supply", self.store_path, learned_at="2026-12-02T00:00:00Z")
        self.csv_source('{"qty":1}\n', "sales.2026.jsonl")
        with self.assertRaisesRegex(ioc.IORefused, "duplicate stream"):
            readers.open_source(os.path.dirname(src))
        with self.assertRaises(ioc.IORefused):
            readers._flat({"meta": {}}, "sample")
        catalogs = [dict(type="CATALOG", catalog=dict(streams=[dict(name="s", json_schema=dict(
            properties={"qty": {"type": typ}}))])) for typ in ("integer", ["integer", "null"])]
        source = self.csv_source("\n".join(map(json.dumps, catalogs)), "feed.airbyte.jsonl")
        with self.assertRaisesRegex(ioc.IORefused, "conflicting Airbyte"):
            readers.read_airbyte(source)

    def test_scoped_levels(self):
        path, _ = self.bring(self.csv_source())
        row = dict(ioc.read_mapping(path)["fills", "paid_amt"], stream="other")
        ioc.append_mapping(path, [row])
        delivery = dict(stream="other", columns="paid_amt")
        with mock.patch.object(bring_in, "read_deliveries", return_value=[delivery]):
            self.assertEqual(bring_in.column_levels(path, self.store_path), [("other", "paid_amt", "virtual")])

    def test_input_errors(self):
        self.assertEqual(ioc.redact("postgresql://user:one@two@localhost/db"), "postgresql://user:***@localhost/db")
        with self.assertRaises(ioc.IORefused):
            ioc.read_mapping(self.csv_source("bad\nx\n"))
        with self.assertRaises(ioc.IORefused):
            readers.open_source(self.csv_source("", "empty.jsonl"))
        src = self.csv_source()
        for meta in [dict(dialect=dict(delimiter=",,")), dict(tableSchema=dict(columns=[dict(name="id", datatype="other")]))]:
            write(src + "-metadata.json", json.dumps(meta))
            with self.assertRaises(ioc.IORefused):
                readers.read_csv(src)


class BringIn(Base):
    def test_exact_source_values(self):
        digits = "1" + "0" * 104 + "7"
        for value, typ, want in [(1.9, "int64", "1.9"), (2., "int64", "2"),
                                 (float("nan"), "decimal", "nan"), (float("inf"), "int64", "inf"),
                                 (decimal.Decimal(digits), "decimal", digits),
                                 (dt.datetime(2026, 1, 15), "date", "2026-01-15"),
                                 ("2026-01-15 junk", "date", "2026-01-15 junk"),
                                 ("2026-01-15T23:59:59-05:00", "date", "2026-01-15T23:59:59-05:00")]:
            with self.subTest(value=value):
                self.assertEqual(ioc.kernel_value(value, typ), want)

    def test_refused_promotion_leaves_mapping_unchanged(self):
        path, _ = self.bring(self.csv_source(), approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        with open(path, "rb") as f:
            before = f.read()
        for col, changes in [("fill_id", {}), ("days_supply", dict(attr="paid_amt", type="text"))]:
            with self.subTest(col=col):
                with self.assertRaises(ioc.IORefused):
                    bring_in.promote(path, "fills." + col, self.store_path, **changes)
                with open(path, "rb") as f:
                    self.assertEqual(before, f.read())

    def test_code_lists_are_decisions_not_observations(self):
        src = self.csv_source("id,person\n1,A\n2,A\n3,Z\n4,Z\n", "visits.csv")
        rows = bring_in.plan(readers.open_source(src)[1])
        person = next(r for r in rows if r["column"] == "person")
        self.assertEqual((person["type"], person["allowed"]), ("text", ""))
        path = os.path.join(self.tmp, "mapping.csv")
        ioc.append_mapping(path, rows)
        bring_in.approve(path, "visits.id")
        for code in ("A|B", " A", "A\t", "A\u00a0", ""):
            with self.assertRaisesRegex(ioc.IORefused, "code"):
                bring_in.approve_codes(path, "visits.person", [{"code": code}])
        for allowed in ("", "A||Z", " A|Z", "A|Z "):
            with self.assertRaisesRegex(ioc.IORefused, "code"):
                bring_in.approve(path, "visits.person", type="code", allowed=allowed)
        bring_in.approve_codes(path, "visits.person", [{"code": "A"}, {"code": "Z"}])
        self.assertEqual(bring_in.load(src, path, self.store_path)[0]["held"], 0)
        later = self.csv_source("id,person\n5,B\n6,A|Z\n7, A\n8,A \n9,a\n10,Z\n", "visits.csv")
        rec = bring_in.load(later, path, self.store_path, "2026-12-04T00:00:00Z")[0]
        self.assertEqual(rec["holds_by_code"], {"HOLD-UNKNOWN-CODE": 5})
        self.assertEqual(rec["admitted"], 1)

    def test_declared_key_approved_inferred_meaning_proposed_and_not_loaded(self):
        src = self.csv_source()
        _u, streams = readers.open_source(src)
        rows = {r["column"]: r for r in bring_in.plan(streams)}
        self.assertEqual((rows["fill_id"]["role"], rows["fill_id"]["status"]), ("key", "proposed"))   # inferred key
        self.assertEqual(rows["paid_amt"]["status"], "proposed")
        self.assertEqual(rows["drug_class"]["type"], "text")
        mpath, rec = self.bring(src, approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        self.assertEqual(sorted(rec[0]["left_out"]), ["days_supply", "drug_class", "fill_date", "member_id"])
        attrs = {r[0] for r in ioc.open_store(self.store_path).execute("SELECT DISTINCT attr FROM current WHERE entity LIKE 'fills:%'")}
        self.assertEqual(attrs, {"paid_amt"})

    def test_a_left_out_column_is_promoted_from_the_recorded_delivery_with_no_reload(self):
        # Intake stages only approved columns. Every column of the delivery stays readable as a view (the minimum
        # level), and "I need that" is one call: approve, admit from the recorded delivery, nothing restated.
        src = self.csv_source()
        mpath, first = self.bring(src, approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        self.assertIn("days_supply", first[0]["left_out"])
        cols, rows = bring_in.view(mpath, "fills", "left_out")
        self.assertIn("days_supply", cols)
        self.assertEqual([r["days_supply"] for r in rows], ["30", "90", "30", "30", "30"])
        self.assertEqual(bring_in.view(mpath, "fills")[0], ["fill_id", "paid_amt"])   # the key comes along
        levels = {c: lv for _s, c, lv in bring_in.column_levels(mpath, self.store_path)}
        self.assertEqual((levels["days_supply"], levels["paid_amt"]), ("virtual", "loaded"))
        got = bring_in.promote(mpath, "fills.days_supply", self.store_path, learned_at="2026-12-02T00:00:00Z")
        self.assertEqual(got[0]["tall_rows_staged"], got[0]["admitted"])   # only the new column (and its term) was staged
        conn = ioc.open_store(self.store_path)
        new = conn.execute("SELECT attr, count(*) FROM store WHERE entity LIKE 'fills:%' AND learned_at >= '2026-12-02' GROUP BY attr").fetchall()
        self.assertEqual(dict(new), {"days_supply": 5})
        self.assertEqual({c: lv for _s, c, lv in bring_in.column_levels(mpath, self.store_path)}["days_supply"], "loaded")
        # the feed keeps the decision: its next delivery carries the column with no further approval
        later = self.csv_source(FILLS + "RX6,M4,statin,2026-03-04,12.50,60\n")
        rec = bring_in.load(later, mpath, self.store_path, "2026-12-03T00:00:00Z")[0]
        self.assertNotIn("days_supply", rec["left_out"])

    def test_a_promotion_refuses_a_delivery_that_changed_since_it_was_recorded(self):
        src = self.csv_source()
        mpath, _ = self.bring(src, approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        write(src, FILLS.replace("12.50,30", "12.50,31"))
        before = self.count()
        with self.assertRaises(ioc.IORefused):
            bring_in.promote(mpath, "fills.days_supply", self.store_path)
        with self.assertRaises(ioc.IORefused):
            bring_in.view(mpath, "fills", "all")
        self.assertEqual(self.count(), before)
        self.assertEqual(ioc.read_mapping(mpath)[("fills", "days_supply")]["status"], "proposed")   # nothing approved either
        with self.assertRaises(ioc.IORefused):
            bring_in.promote(mpath, "fills.nothing_here", self.store_path)
        with self.assertRaises(ioc.IORefused):
            bring_in.promote(mpath, "fills.days_supply", self.store_path, field="measure")         # no aggregation

    def test_io_store_reopens_with_kernel_rules(self):
        c = ioc.open_store(self.store_path)
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], k.STORE_VERSION)
        c.close()
        k.connect(self.store_path).close()

    def test_io_legacy_reopen(self):
        c = sqlite3.connect(self.store_path)
        c.executescript(k.SCHEMA + ioc.INDEXES)
        c.close()
        ioc.open_store(self.store_path).close()
        k.connect(self.store_path).close()

    def test_io_legacy_upgrade_lost_race(self):
        with contextlib.closing(sqlite3.connect(self.store_path)) as c:
            c.executescript(k.SCHEMA + ioc.INDEXES)
        upgrade = ioc._upgrade_io_store

        def other_opener_wins(path):
            # Both saw v0. Let the other connection commit before we take the lock.
            self.assertTrue(upgrade(path))
            return upgrade(path)

        with mock.patch.object(ioc, "_upgrade_io_store", side_effect=other_opener_wins) as attempt:
            with contextlib.closing(ioc.open_store(self.store_path)) as c:
                self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], k.STORE_VERSION)
            attempt.assert_called_once_with(self.store_path)

    def test_io_wal_busy_on_reopen(self):
        with contextlib.closing(k.connect(self.store_path)) as real:
            conn = mock.Mock(wraps=real)
            busy = sqlite3.OperationalError("database is locked")
            busy.sqlite_errorcode = sqlite3.SQLITE_BUSY
            attempts = []

            def execute(sql):
                if sql == "PRAGMA journal_mode=WAL":
                    attempts.append(sql)
                    if len(attempts) == 1:
                        raise busy
                return real.execute(sql)

            conn.execute.side_effect = execute
            with mock.patch.object(k, "connect", return_value=conn):
                ioc.open_store(self.store_path)
            self.assertEqual(len(attempts), 2)
            self.assertEqual(real.execute("PRAGMA journal_mode").fetchone()[0], "wal")

    def test_io_legacy_future_version(self):
        with contextlib.closing(sqlite3.connect(self.store_path)) as c:
            c.executescript(k.SCHEMA + ioc.INDEXES + "PRAGMA user_version = 999;")
        with self.assertRaises(ioc.IORefused):
            ioc.open_store(self.store_path).close()

    def test_io_legacy_unknown_table(self):
        for missing_rules in (False, True):
            path = self.store_path + str(missing_rules)
            c = sqlite3.connect(path)
            c.executescript(k.SCHEMA + ioc.INDEXES + "CREATE TABLE unexpected(x);")
            if missing_rules:
                c.execute("DROP TABLE store_rules")
            c.close()
            with open(path, "rb") as f:
                before = f.read()
            with self.assertRaises(ioc.IORefused):
                ioc.open_store(path).close()
            with open(path, "rb") as f:
                self.assertEqual(f.read(), before)

    def test_io_legacy_before_rules(self):
        c = sqlite3.connect(self.store_path)
        c.executescript(k.SCHEMA + ioc.INDEXES + "DROP TABLE store_rules;")
        c.close()
        c = ioc.open_store(self.store_path)
        self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0], k.STORE_VERSION)
        self.assertEqual(c.approval, k.SETTINGS["approval_rule"])
        c.close()

    def test_promote_missing_measure_contract(self):
        path, _ = self.bring(self.csv_source(), approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        before = ioc.read_mapping(path)
        with self.assertRaises(ioc.IORefused):
            bring_in.promote(path, "fills.days_supply", self.store_path, field="measure", aggregation="sum")
        self.assertEqual(ioc.read_mapping(path), before)

    def test_promote_with_a_field_role_reaches_the_semantic_layer_in_one_step(self):
        import semantic_layer as sl
        src = self.csv_source()
        mpath, _ = self.bring(src, approvals=[("fills.fill_id", {}), ("fills.fill_date", {})])
        sl.install(ioc.open_store(self.store_path), "2026-12-01T00:00:00Z")
        got = bring_in.promote(mpath, "fills.days_supply", self.store_path, learned_at="2026-12-02T00:00:00Z",
                               field="measure", aggregation="sum", grain="one fill", period_anchor="fill_date",
                               additivity="additive", sensitivity="internal")
        self.assertEqual(got[-1]["field"], "days_supply")
        self.assertEqual(got[-1]["held"], 0)
        c = ioc.open_store(self.store_path)
        f = sl.field(c, "days_supply")
        plan = sl.plan(c, {"measures": ["days_supply"], "dimensions": [], "audience": "internal"}, record=False)
        self.assertIn(("Q2 admit", "pass"), [(r["joint"], r["result"]) for r in plan["steps"]])
        self.assertEqual((f["sensitivity"], f["grain"], f["period_anchor"], f["additivity"]),
                         ("internal", "one fill", "fill_date", "additive"))
        self.assertEqual((f["role"], f["entity_kind"], f["source_attr"], f["aggregation"]), ("measure", "fills", "days_supply", "sum"))
        self.assertEqual({c: lv for _s, c, lv in bring_in.column_levels(mpath, self.store_path)}["days_supply"], "field")

    def test_levels_come_from_levels_csv(self):
        mpath, _ = self.bring(self.csv_source(), approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        alt = os.path.join(self.tmp, "levels.csv")
        with open(os.path.join(HERE, "levels.csv"), encoding="utf-8") as f:
            text = f.read()
        write(alt, text.replace("\nvirtual,0,", "\nunread,0,"))
        with self.assertRaises(ioc.IORefused):
            bring_in.column_levels(mpath, self.store_path, levels_path=alt)
        self.assertEqual({c: lv for _s, c, lv in bring_in.column_levels(mpath, self.store_path)}["paid_amt"], "loaded")

    def test_the_levels_are_rows_in_order(self):
        self.assertEqual([r["level"] for r in bring_in.read_levels()], ["virtual", "loaded", "field"])

    def test_unapproved_key_refuses_the_load(self):
        src = self.csv_source()
        with self.assertRaises(ioc.IORefused):
            self.bring(src, approvals=[("fills.paid_amt", {})])
        self.assertEqual(self.count(), 0)

    def test_an_incomplete_approval_is_refused(self):
        src = self.csv_source()
        out = os.path.join(self.tmp, "plan")
        os.makedirs(out)
        _u, streams = readers.open_source(src)
        mpath = os.path.join(out, "mapping.csv")
        ioc.append_mapping(mpath, bring_in.plan(streams))
        with self.assertRaises(ioc.IORefused):
            bring_in.approve(mpath, "fills.paid_amt", type="money")
        with self.assertRaises(ioc.IORefused):
            bring_in.approve(mpath, "fills.paid_amt", meaning=" ")
        with self.assertRaises(ioc.IORefused):
            bring_in.approve(mpath, "nothing.here")

    def test_blank_key_refuses_and_stages_nothing(self):
        src = self.csv_source(FILLS + ",M9,statin,2026-03-02,1.00,30\n")
        with self.assertRaises(ioc.IORefused):
            self.bring(src, approvals=[("fills.fill_id", {"role": "key"}), ("fills", {})])
        self.assertEqual(self.count("intake"), 0)

    def test_wrong_type_rolls_back_the_unit_and_keeps_its_receipt(self):
        src = self.csv_source()
        mpath, _ = self.bring(src)
        n = self.count()
        bad = self.csv_source(FILLS.replace("RX5,M2,statin,2026-03-01,12.50,30", "RX5,M2,statin,2026-03-01,12.5O,30"), "fills.csv")
        with self.assertRaises(k.Refusal):
            bring_in.load(bad, mpath, self.store_path, "2026-12-02T00:00:00Z")
        self.assertEqual(self.count(), n)
        conn = ioc.open_store(self.store_path)
        self.assertTrue(conn.execute("SELECT count(*) FROM receipts WHERE name = 'refuse admission unit'").fetchone()[0])

    def test_identical_reload_admits_nothing(self):
        src = self.csv_source()
        mpath, first = self.bring(src)
        again = bring_in.load(src, mpath, self.store_path, "2026-12-02T00:00:00Z")
        self.assertGreater(first[0]["admitted"], 0)
        self.assertEqual(again[0]["admitted"], 0)
        self.assertEqual(first[0]["batch"], again[0]["batch"])
        conn = ioc.open_store(self.store_path)
        try:
            self.assertEqual(conn.execute("SELECT count(*) FROM admitted_batches").fetchone()[0], 1)
        finally:
            conn.close()

    def test_retry_keeps_one_hold_does_not_reverse_correction_and_repairs_logs(self):
        src = self.csv_source("id,amt,category\n1,10,X\n")
        mp = os.path.join(self.tmp, "mapping.csv")
        ioc.append_mapping(mp, bring_in.plan(readers.open_source(src)[1]))
        bring_in.approve(mp, "fills.id", role="key")
        bring_in.approve(mp, "fills.amt", type="decimal", meaning="Amount")
        bring_in.approve(mp, "fills.category", type="code", meaning="Category", allowed="A|B")
        first = bring_in.load(src, mp, self.store_path, "2026-12-01T00:00:00Z")[0]
        retry = bring_in.load(src, mp, self.store_path, "2026-12-02T00:00:00Z")[0]
        self.assertEqual(retry["batch"], first["batch"])
        self.assertEqual((first["held"], retry["held"]), (1, 0))
        self.csv_source("id,amt,category\n1,20,A\n")
        changed = bring_in.load(src, mp, self.store_path, "2026-12-03T00:00:00Z")[0]
        self.assertNotEqual(changed["batch"], first["batch"])
        self.csv_source("id,amt,category\n1,10,X\n")
        replay = bring_in.load(src, mp, self.store_path, "2026-12-04T00:00:00Z")[0]
        self.assertEqual(replay["batch"], first["batch"])
        conn = ioc.open_store(self.store_path)
        try:
            self.assertEqual(conn.execute("SELECT count(*) FROM admitted_batches").fetchone()[0], 2)
            self.assertEqual(conn.execute("SELECT count(*) FROM holds").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT value FROM current WHERE attr='amt'").fetchall(), [("20",)])
            self.assertEqual(conn.execute("SELECT value FROM current WHERE attr='category'").fetchall(), [("A",)])
        finally:
            conn.close()

        # Post-commit delivery log or receipt write failure followed by repair and retry preserves original batch ID
        for block_name in ("deliveries.csv", "receipt-fills.json"):
            with self.subTest(block=block_name):
                sub = os.path.join(self.tmp, "repair_" + block_name.replace(".", "_"))
                os.makedirs(sub)
                s_src = write(os.path.join(sub, "fills.csv"), "id,amt\n1,10\n")
                s_mp = os.path.join(sub, "mapping.csv")
                s_db = os.path.join(sub, "store.db")
                ioc.append_mapping(s_mp, bring_in.plan(readers.open_source(s_src)[1]))
                bring_in.approve(s_mp, "fills.id", role="key")
                bring_in.approve(s_mp, "fills.amt", type="decimal", meaning="Amount")
                blocker = os.path.join(sub, block_name)
                os.mkdir(blocker)
                with self.assertRaisesRegex(ioc.IORefused, "already committed: fills"):
                    bring_in.load(s_src, s_mp, s_db, "2026-12-01T00:00:00Z", out_dir=sub)
                os.rmdir(blocker)
                repaired = bring_in.load(s_src, s_mp, s_db, "2026-12-02T00:00:00Z", out_dir=sub)[0]
                conn = ioc.open_store(s_db)
                try:
                    ids = [r[0] for r in conn.execute("SELECT batch_id FROM admitted_batches")]
                finally:
                    conn.close()
                self.assertEqual(ids, [repaired["batch"]])
                deliveries = bring_in.read_deliveries(s_mp)
                self.assertEqual([d["batch"] for d in deliveries], [repaired["batch"]])
                with open(os.path.join(sub, "receipt-fills.json"), encoding="utf-8") as f:
                    self.assertEqual(json.load(f)["batch"], repaired["batch"])

    def test_retry_legacy_facts_only_recognition_and_term_change_guards(self):
        # 1. Valid legacy facts-only batch (same timestamp and later timestamp) is recognized; full ID wins if both exist
        for same_ts in (False, True):
            with self.subTest(case="valid_legacy", same_ts=same_ts):
                sub = os.path.join(self.tmp, "leg_ok_%s" % same_ts)
                os.makedirs(sub)
                src = write(os.path.join(sub, "fills.csv"), "id,amt\n0,5\n")
                mp = os.path.join(sub, "mapping.csv")
                db = os.path.join(sub, "store.db")
                ioc.append_mapping(mp, bring_in.plan(readers.open_source(src)[1]))
                bring_in.approve(mp, "fills.id", role="key")
                bring_in.approve(mp, "fills.amt", type="decimal", meaning="Amount")
                t0 = "2026-12-01T00:00:00Z"
                t1 = t0 if same_ts else "2026-12-02T00:00:00Z"
                bring_in.load(src, mp, db, t0)
                write(src, "id,amt\n1,10\n")
                used, streams = readers.open_source(src)
                conn = ioc.open_store(db)
                try:
                    _, plan = bring_in._prepare_stream(conn, streams[0], ioc.read_mapping(mp), used[0])
                    rows = plan["staged"]
                    self.assertFalse(any(r["entity"].startswith("term:") for r in rows))
                    legacy = bring_in._batch_id("fills", rows)
                    full = plan["batch"]
                    self.assertNotEqual(legacy, full)
                    k.stage(conn, legacy, rows)
                    k.admit(conn, legacy, t1)
                finally:
                    conn.close()
                retry = bring_in.load(src, mp, db, "2026-12-03T00:00:00Z")[0]
                self.assertEqual((retry["batch"], retry["admitted"]), (legacy, 0))
                # If both full and legacy exist in admitted_batches, prefer the full batch ID
                conn = ioc.open_store(db)
                try:
                    k.stage(conn, full, rows)
                    k.admit(conn, full, "2026-12-04T00:00:00Z")
                finally:
                    conn.close()
                retry2 = bring_in.load(src, mp, db, "2026-12-05T00:00:00Z")[0]
                self.assertEqual((retry2["batch"], retry2["admitted"]), (full, 0))

        # 2. Term widened AFTER a legacy facts-only batch (later or same timestamp) must NOT alias to legacy
        for same_ts in (False, True):
            with self.subTest(case="term_widened_after_legacy", same_ts=same_ts):
                sub = os.path.join(self.tmp, "leg_widen_%s" % same_ts)
                os.makedirs(sub)
                src = write(os.path.join(sub, "fills.csv"), "id,cat\n0,A\n")
                mp = os.path.join(sub, "mapping.csv")
                db = os.path.join(sub, "store.db")
                ioc.append_mapping(mp, bring_in.plan(readers.open_source(src)[1]))
                bring_in.approve(mp, "fills.id", role="key")
                bring_in.approve(mp, "fills.cat", type="code", meaning="Category", allowed="A|B")
                t0 = "2026-12-01T00:00:00Z"
                t_leg = t0 if same_ts else "2026-12-02T00:00:00Z"
                t_widen = t0 if same_ts else "2026-12-03T00:00:00Z"
                bring_in.load(src, mp, db, t0)
                write(src, "id,cat\n1,X\n")
                used, streams = readers.open_source(src)
                conn = ioc.open_store(db)
                try:
                    _, plan = bring_in._prepare_stream(conn, streams[0], ioc.read_mapping(mp), used[0])
                    rows = plan["staged"]
                    legacy = bring_in._batch_id("fills", rows)
                    k.stage(conn, legacy, rows)
                    res = k.admit(conn, legacy, t_leg)
                    self.assertEqual((res["admitted"], res["held"]), (0, 1))
                finally:
                    conn.close()
                # Widen domain via another delivery, then retry 1,X with the widened mapping
                bring_in.approve(mp, "fills.cat", allowed="A|B|X")
                write(src, "id,cat\n2,X\n")
                bring_in.load(src, mp, db, t_widen)
                write(src, "id,cat\n1,X\n")
                reloaded = bring_in.load(src, mp, db, "2026-12-04T00:00:00Z")[0]
                self.assertNotEqual(reloaded["batch"], legacy)
                self.assertEqual((reloaded["admitted"], reloaded["held"]), (1, 0))
                conn = ioc.open_store(db)
                try:
                    self.assertEqual(conn.execute("SELECT value FROM current WHERE entity='fills:1' AND attr='cat'").fetchall(), [("X",)])
                finally:
                    conn.close()

        # 3. Multi-stream pending_terms widening in stream 1 must NOT let stream 2 alias to its legacy held batch
        sub = os.path.join(self.tmp, "leg_multistream")
        folder = os.path.join(sub, "in")
        os.makedirs(folder)
        fa = write(os.path.join(folder, "a.csv"), "id,cat\n0,A\n")
        fb = write(os.path.join(folder, "b.csv"), "id,cat\n0,A\n")
        mp = os.path.join(sub, "mapping.csv")
        db = os.path.join(sub, "store.db")
        ioc.append_mapping(mp, bring_in.plan(readers.open_source(folder)[1]))
        bring_in.approve(mp, "a.id", role="key")
        bring_in.approve(mp, "a.cat", attr="cat", type="code", meaning="Category", allowed="A|B")
        bring_in.approve(mp, "b.id", role="key")
        bring_in.approve(mp, "b.cat", attr="cat", type="code", meaning="Category", allowed="A|B")
        bring_in.load(fa, mp, db, "2026-12-01T00:00:00Z")
        write(fb, "id,cat\n1,X\n")
        used_b, streams_b = readers.open_source(fb)
        conn = ioc.open_store(db)
        try:
            _, plan_b = bring_in._prepare_stream(conn, streams_b[0], ioc.read_mapping(mp), used_b[0])
            rows_b = plan_b["staged"]
            legacy_b = bring_in._batch_id("b", rows_b)
            k.stage(conn, legacy_b, rows_b)
            res_b = k.admit(conn, legacy_b, "2026-12-02T00:00:00Z")
            self.assertEqual((res_b["admitted"], res_b["held"]), (0, 1))
        finally:
            conn.close()
        bring_in.approve(mp, "a.cat", allowed="A|B|X")
        bring_in.approve(mp, "b.cat", allowed="A|B|X")
        write(fa, "id,cat\n2,X\n")
        recs = {r["stream"]: r for r in bring_in.load(folder, mp, db, "2026-12-03T00:00:00Z")}
        self.assertNotEqual(recs["b"]["batch"], legacy_b)
        self.assertEqual((recs["b"]["admitted"], recs["b"]["held"]), (1, 0))
        conn = ioc.open_store(db)
        try:
            self.assertEqual(conn.execute("SELECT value FROM current WHERE entity='b:1' AND attr='cat'").fetchall(), [("X",)])
        finally:
            conn.close()

    def test_new_code_and_blank_are_held_not_dropped(self):
        src = self.csv_source()
        mpath, _ = self.bring(src, approvals=[("fills", {}),
                                              ("fills.drug_class", {"type": "code", "allowed": "statin|ssri"})])
        later = self.csv_source(FILLS + "RX6,M4,GLP-1 agonist,2026-03-04,40.00,30\nRX7,M5,,2026-03-05,9.00,30\n")
        rec = bring_in.load(later, mpath, self.store_path, "2026-12-02T00:00:00Z")[0]
        self.assertEqual(rec["holds_by_code"], {"HOLD-UNKNOWN-CODE": 1, "HOLD-BLANK": 1})
        # the second delivery doesn't restate (and so re-supersede) dictionary rows the store already holds
        conn = ioc.open_store(self.store_path)
        self.assertEqual(conn.execute("SELECT count(*) FROM store WHERE entity LIKE 'term:%' AND superseded_at IS NOT NULL").fetchone()[0], 0)

    def test_a_known_feed_keeps_its_decisions(self):
        src = self.csv_source()
        self.bring(src)
        _u, streams = readers.open_source(src)
        rows = bring_in.plan(streams, ioc.open_store(self.store_path), previous=ioc.read_mapping(os.path.join(self.tmp, "plan", "mapping.csv")))
        self.assertTrue(all(r["status"] == "approved" for r in rows))

    def test_same_name_different_meaning_gets_its_own_key_and_a_forced_merge_is_refused(self):
        self.bring(self.csv_source())
        other = write(os.path.join(self.tmp, "src2", "claims.jsonl"),
                      '{"claim_id": "C1", "paid_amt": 100.0}\n{"claim_id": "C2", "paid_amt": 50.5}\n')
        _u, streams = readers.open_source(other)
        rows = {r["column"]: r for r in bring_in.plan(streams, ioc.open_store(self.store_path))}
        self.assertEqual(rows["paid_amt"]["attr"], "claims_paid_amt")
        self.assertEqual(rows["paid_amt"]["status"], "proposed")
        self.assertIn("to merge, approve with --attr paid_amt", rows["paid_amt"]["note"])
        # a person forcing a merge with a different meaning: the kernel's C8 refuses the whole unit
        with self.assertRaises(k.Refusal):
            self.bring(other, approvals=[("claims", {}), ("claims.paid_amt", {"attr": "paid_amt", "meaning": "Claim paid amount"})],
                       out="plan2")

    def test_a_merge_a_person_approves_lands_on_the_key_without_restating_it(self):
        self.bring(self.csv_source(), approvals=[("fills", {}), ("fills.paid_amt", {"meaning": "Amount the plan paid (USD)"})])
        extra = write(os.path.join(self.tmp, "src4", "fills_extra.csv"), "fill_id,paid_amt\nRX8,3.00\nRX9,4.50\n")
        _m, rec = self.bring(extra, approvals=[("fills_extra.fill_id", {"role": "key"}), ("fills_extra", {}),
                                               ("fills_extra.paid_amt", {"attr": "paid_amt", "meaning": "Amount the plan paid (USD)"})],
                             out="plan3")
        self.assertEqual(rec[0]["admitted"], 2)
        conn = ioc.open_store(self.store_path)
        self.assertEqual(conn.execute("SELECT count(*) FROM store WHERE entity = 'term:paid_amt'").fetchone()[0], 2)

    def test_ids_already_in_the_store_join_their_kind(self):
        self.bring(self.csv_source())
        upd = write(os.path.join(self.tmp, "src3", "rx_updates.csv"), "fill_id,pharmacy\nRX1,Northgate\nRX2,Northgate\nRX9,Elm\n")
        _u, streams = readers.open_source(upd)
        rows = {r["column"]: r for r in bring_in.plan(streams, ioc.open_store(self.store_path))}
        self.assertEqual((rows["fill_id"]["attr"], rows["fill_id"]["status"]), ("fills", "proposed"))

    def test_composite_key_order_and_completeness_across_deliveries(self):
        def make_stream(folder, proto, cols, key, with_amount=False):
            props = {c: {"type": "string"} for c in cols}
            if with_amount:
                props["amount"] = {"type": "string", "description": "Order total"}
            base_rows = [
                {"tenant": "A", "buyer": "B", "amount": "10"},
                {"tenant": "B", "buyer": "A", "amount": "20"},
            ]
            ordered_cols = list(cols) + (["amount"] if with_amount else [])
            data = [{c: r[c] for c in ordered_cols} for r in base_rows]
            schema = {"type": "object", "properties": props}
            if proto == "singer":
                msgs = [{"type": "SCHEMA", "stream": "orders", "schema": schema, "key_properties": key}]
                msgs += [{"type": "RECORD", "stream": "orders", "record": r} for r in data]
            else:
                st = {"name": "orders", "json_schema": schema,
                      "source_defined_primary_key": [[k] for k in key]}
                msgs = [{"type": "CATALOG", "catalog": {"streams": [st]}}]
                msgs += [{"type": "RECORD", "record": {"stream": "orders", "data": r}} for r in data]
            p = os.path.join(folder, "in.jsonl")
            write(p, "".join(json.dumps(m) + "\n" for m in msgs))
            _u, (s,), holds = readers.open_typed(proto + ":" + p)
            self.assertEqual(holds, [])
            return s

        # 1. Full 20-case Singer/Airbyte matrix: same, reordered, pending, missing, conflict
        pair = ["tenant", "buyer"]
        for proto in ("singer", "airbyte"):
            for declared in (pair, pair[::-1]):
                folder = os.path.join(self.tmp, "k_%s_%s" % (proto, "_".join(declared)))
                os.makedirs(folder, exist_ok=True)
                first = make_stream(folder, proto, declared, declared)
                mp = os.path.join(folder, "mapping.csv")
                ioc.append_mapping(mp, bring_in.plan([first]))
                want_ids = [bring_in._entity(first, declared, r, "orders") for r in first.rows]
                for mode in ("same", "reordered", "pending", "missing", "conflict"):
                    with self.subTest(proto=proto, declared=declared, mode=mode):
                        s = make_stream(folder, proto, declared[::-1] if mode == "reordered" else declared, declared)
                        m = ioc.read_mapping(mp)
                        if mode == "conflict":
                            s = make_stream(folder, proto, declared, declared[::-1])
                        elif mode == "pending":
                            m[("orders", declared[-1])]["status"] = "proposed"
                        elif mode == "missing":
                            s = make_stream(folder, proto, declared[:1], declared[:1])
                        if mode in ("same", "reordered"):
                            rec = bring_in.load_stream(None, s, m, proto)
                            self.assertEqual(rec["keyed_by"], declared)
                            self.assertEqual([bring_in._entity(s, rec["keyed_by"], r, "orders") for r in s.rows], want_ids)
                        elif mode == "pending":
                            with self.assertRaisesRegex(ioc.IORefused, "only part of the mapped key is approved"):
                                bring_in.load_stream(None, s, m, proto)
                        elif mode == "missing":
                            with self.assertRaisesRegex(ioc.IORefused, "mapped key columns absent: %s" % declared[-1]):
                                bring_in.load_stream(None, s, m, proto)
                        else:
                            with self.assertRaisesRegex(ioc.IORefused, "disagrees with declared key"):
                                bring_in.load_stream(None, s, m, proto)

        # 1b. A new declaration switching between two existing single-column keys must refuse for review.
        for proto in ("singer", "airbyte"):
            for old, new in (pair, pair[::-1]):
                with self.subTest(proto=proto, old=old, new=new):
                    folder = os.path.join(self.tmp, "single_%s_%s" % (proto, old))
                    os.makedirs(folder)
                    first = make_stream(folder, proto, pair, [old])
                    mp = os.path.join(folder, "mapping.csv")
                    ioc.append_mapping(mp, bring_in.plan([first]))
                    saved = ioc.read_mapping(mp)
                    same = make_stream(folder, proto, pair[::-1], [old])
                    self.assertEqual(bring_in.load_stream(None, same, saved, proto)["keyed_by"], [old])
                    changed = make_stream(folder, proto, pair, [new])
                    with self.assertRaisesRegex(ioc.IORefused, "disagrees with declared key"):
                        bring_in.load_stream(None, changed, saved, proto)

        # 2. Fresh stream whose physical column order differs from declared key loads cleanly,
        #    displays keys in key_order in review.md, survives mapping row rewrite, and keeps store IDs stable.
        for proto in ("singer", "airbyte"):
            folder = os.path.join(self.tmp, "mismatch_first_" + proto)
            os.makedirs(folder, exist_ok=True)
            s1 = make_stream(folder, proto, ["buyer", "tenant"], ["tenant", "buyer"], with_amount=True)
            rows = bring_in.plan([s1])
            self.assertIn("Key: `tenant` (approved), `buyer` (approved)", bring_in.review_md([s1], rows, proto))
            mp = os.path.join(folder, "mapping.csv")
            ioc.append_mapping(mp, rows)
            conn = ioc.open_store(os.path.join(folder, "store.db"))
            rec1 = bring_in.load_stream(conn, s1, ioc.read_mapping(mp), proto)
            self.assertEqual(rec1["keyed_by"], ["tenant", "buyer"])
            stored = dict(conn.execute("SELECT entity, value FROM current WHERE attr = 'amount'").fetchall())
            self.assertEqual(stored, {"orders:A|B": "10", "orders:B|A": "20"})
            # Reordered delivery + rewritten mapping.csv in reversed row order admit nothing new and keep IDs
            with open(mp, newline="", encoding="utf-8") as f:
                hdr, *body = list(csv.reader(f))
            with open(mp, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(hdr)
                w.writerows(reversed(body))
            s2 = make_stream(folder, proto, ["tenant", "buyer"], ["tenant", "buyer"], with_amount=True)
            rec2 = bring_in.load_stream(conn, s2, ioc.read_mapping(mp), proto)
            self.assertEqual(rec2["keyed_by"], ["tenant", "buyer"])
            self.assertEqual(rec2["admitted"], 0)
            self.assertEqual(dict(conn.execute("SELECT entity, value FROM current WHERE attr = 'amount'").fetchall()), stored)

        # 3. Airbyte nested composite key where schema order != declared primary key order loads cleanly
        ab_folder = os.path.join(self.tmp, "ab_nested_load")
        os.makedirs(ab_folder, exist_ok=True)
        ab_p = write(os.path.join(ab_folder, "ab.jsonl"), "\n".join([
            json.dumps({"type": "CATALOG", "catalog": {"streams": [{
                "name": "orders",
                "json_schema": {"properties": {
                    "tenant": {"type": "string"},
                    "buyer": {"type": "object", "properties": {"id": {"type": "string"}}},
                }},
                "source_defined_primary_key": [["buyer", "id"], ["tenant"]],
            }]}}),
            json.dumps({"type": "RECORD", "record": {"stream": "orders", "data": {"tenant": "T1", "buyer": {"id": "B9"}}}}),
        ]) + "\n")
        _u, (s_ab,), holds = readers.open_typed("airbyte:" + ab_p)
        self.assertEqual(holds, [])
        ab_mp = os.path.join(ab_folder, "mapping.csv")
        ioc.append_mapping(ab_mp, bring_in.plan([s_ab]))
        ab_rec = bring_in.load_stream(None, s_ab, ioc.read_mapping(ab_mp), "airbyte")
        self.assertEqual(ab_rec["keyed_by"], ["buyer__id", "tenant"])
        self.assertEqual(bring_in._entity(s_ab, ab_rec["keyed_by"], s_ab.rows[0], "orders"), "orders:B9|T1")

        # 4. Undeclared CSV composite key: sequential approval sets key_order (not column order),
        #    and invalid/duplicate/gapped key_order or conflicting entity kinds are refused.
        csv_p = self.csv_source("buyer,tenant,amount\nB,A,10\nA,B,20\n", "orders.csv")
        _u, (s_csv,) = readers.open_source(csv_p)
        csv_mp = os.path.join(self.tmp, "csv_comp_mapping.csv")
        ioc.append_mapping(csv_mp, bring_in.plan([s_csv]))
        bring_in.approve(csv_mp, "orders.tenant", role="key")
        bring_in.approve(csv_mp, "orders.buyer", role="key")
        rec_csv = bring_in.load_stream(None, s_csv, ioc.read_mapping(csv_mp), "csv")
        self.assertEqual(rec_csv["keyed_by"], ["tenant", "buyer"])
        self.assertEqual([bring_in._entity(s_csv, rec_csv["keyed_by"], r, "orders") for r in s_csv.rows],
                         ["orders:A|B", "orders:B|A"])
        with self.assertRaisesRegex(ioc.IORefused, "key_order is only allowed"):
            bring_in.approve(csv_mp, "orders.amount", key_order="1")
        with self.assertRaisesRegex(ioc.IORefused, "must be a positive integer"):
            bring_in.approve(csv_mp, "orders.tenant", key_order="0")
        # Duplicate ordinal (1, 1) and gapped ordinal (1, 3) are refused at load
        bring_in.approve(csv_mp, "orders.buyer", key_order="1")
        with self.assertRaisesRegex(ioc.IORefused, "without duplicates or gaps"):
            bring_in.load_stream(None, s_csv, ioc.read_mapping(csv_mp), "csv")
        bring_in.approve(csv_mp, "orders.buyer", key_order="3")
        with self.assertRaisesRegex(ioc.IORefused, "without duplicates or gaps"):
            bring_in.load_stream(None, s_csv, ioc.read_mapping(csv_mp), "csv")
        # Explicit valid swap (buyer=1, tenant=2) succeeds
        bring_in.approve(csv_mp, "orders.buyer", key_order="1")
        bring_in.approve(csv_mp, "orders.tenant", key_order="2")
        self.assertEqual(bring_in.load_stream(None, s_csv, ioc.read_mapping(csv_mp), "csv")["keyed_by"], ["buyer", "tenant"])
        # Conflicting entity kind across key columns is refused
        bad_kind = ioc.read_mapping(csv_mp)
        bad_kind[("orders", "tenant")]["attr"] = "other_kind"
        with self.assertRaisesRegex(ioc.IORefused, "disagree on entity kind"):
            bring_in.load_stream(None, s_csv, bad_kind, "csv")
        # Single remaining key column with stale key_order="2" is refused
        bring_in.approve(csv_mp, "orders.buyer", role="value", attr="buyer", type="text", meaning="Buyer")
        with self.assertRaisesRegex(ioc.IORefused, "invalid key_order '2'"):
            bring_in.load_stream(None, s_csv, ioc.read_mapping(csv_mp), "csv")
        # Narrowed/widened declared composite keys are refused
        bring_in.approve(csv_mp, "orders.tenant", key_order="1")
        s_wide = ioc.Stream("orders", s_csv.columns, s_csv.rows, key=["tenant", "buyer"])
        with self.assertRaisesRegex(ioc.IORefused, "disagrees with declared key"):
            bring_in.load_stream(None, s_wide, ioc.read_mapping(csv_mp), "csv")

        # 5. Adding a new declared key column to an already-mapped stream stays proposed (never auto-approved)
        prev = ioc.read_mapping(os.path.join(self.tmp, "k_singer_tenant_buyer", "mapping.csv"))
        s_added = ioc.Stream("orders", [
            {"name": "tenant", "type": "string", "comment": None},
            {"name": "buyer", "type": "string", "comment": None},
            {"name": "region", "type": "string", "comment": None},
        ], [{"tenant": "A", "buyer": "B", "region": "E"}], key=["tenant", "buyer", "region"])
        planned_added = {r["column"]: r for r in bring_in.plan([s_added], previous=prev)}
        self.assertEqual((planned_added["region"]["role"], planned_added["region"]["status"], planned_added["region"]["key_order"]),
                         ("key", "proposed", ""))
        added_mp = os.path.join(self.tmp, "added_key_mapping.csv")
        ioc.append_mapping(added_mp, list(planned_added.values()))
        with self.assertRaisesRegex(ioc.IORefused, "only part of the mapped key is approved"):
            bring_in.load_stream(None, s_added, ioc.read_mapping(added_mp), "singer")

        # 6. Legacy 12-column mapping.csv (no key_order column): single key stays compatible,
        #    composite key refuses instead of guessing file order, and explicit key_order migrates cleanly.
        legacy_fields = list(ioc.MAPPING_FIELDS[:12])
        leg_single = os.path.join(self.tmp, "legacy_single.csv")
        with open(leg_single, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=legacy_fields, lineterminator="\n")
            w.writeheader()
            w.writerow({"stream": "orders", "column": "tenant", "attr": "orders", "type": "", "role": "key",
                        "meaning": "", "allowed": "", "blank_meaning": "", "status": "approved",
                        "origin": "declared", "note": "", "learned_at": ioc.NOW})
            w.writerow({"stream": "orders", "column": "amount", "attr": "amount", "type": "decimal", "role": "value",
                        "meaning": "Order total", "allowed": "", "blank_meaning": "", "status": "proposed",
                        "origin": "inferred", "note": "", "learned_at": ioc.NOW})
        s_one = ioc.Stream("orders", [
            {"name": "tenant", "type": "string", "comment": None},
            {"name": "amount", "type": "decimal", "comment": None},
        ], [{"tenant": "A", "amount": "10"}], key=["tenant"])
        self.assertEqual(bring_in.load_stream(None, s_one, ioc.read_mapping(leg_single), "csv")["keyed_by"], ["tenant"])
        bring_in.approve(leg_single, "orders.amount")
        with open(leg_single, newline="", encoding="utf-8") as f:
            self.assertEqual(next(csv.reader(f)), list(ioc.MAPPING_FIELDS))
        self.assertEqual(ioc.read_mapping(leg_single)[("orders", "amount")]["status"], "approved")

        leg_comp = os.path.join(self.tmp, "legacy_comp.csv")
        with open(leg_comp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=legacy_fields, lineterminator="\n")
            w.writeheader()
            for col in ("tenant", "buyer"):
                w.writerow({"stream": "orders", "column": col, "attr": "orders", "type": "", "role": "key",
                            "meaning": "", "allowed": "", "blank_meaning": "", "status": "approved",
                            "origin": "declared", "note": "", "learned_at": ioc.NOW})
        s_two = ioc.Stream("orders", [
            {"name": "tenant", "type": "string", "comment": None},
            {"name": "buyer", "type": "string", "comment": None},
        ], [{"tenant": "A", "buyer": "B"}], key=["tenant", "buyer"])
        with self.assertRaisesRegex(ioc.IORefused, "has no saved key_order"):
            bring_in.load_stream(None, s_two, ioc.read_mapping(leg_comp), "singer")
        # Stream-wide re-approval does not fabricate key_order from legacy file order
        bring_in.approve(leg_comp, "orders")
        with self.assertRaisesRegex(ioc.IORefused, "has no saved key_order"):
            bring_in.load_stream(None, s_two, ioc.read_mapping(leg_comp), "singer")
        # Explicit migration via key_order upgrades the legacy file and loads cleanly
        bring_in.approve(leg_comp, "orders.tenant", key_order="1")
        bring_in.approve(leg_comp, "orders.buyer", key_order="2")
        self.assertEqual(bring_in.load_stream(None, s_two, ioc.read_mapping(leg_comp), "singer")["keyed_by"],
                         ["tenant", "buyer"])

    def test_keyless_mapping_refuses_newly_declared_key(self):
        def delivery(proto, folder, keys):
            row = {"tenant": "A", "buyer": "B", "amount": "10"}
            schema = {"type": "object", "properties": {c: {"type": "string"} for c in row}}
            if proto == "singer":
                msgs = [{"type": "SCHEMA", "stream": "orders", "schema": schema, "key_properties": keys},
                        {"type": "RECORD", "stream": "orders", "record": row}]
            else:
                st = {"name": "orders", "json_schema": schema,
                      "source_defined_primary_key": [[k] for k in keys]}
                msgs = [{"type": "CATALOG", "catalog": {"streams": [st]}},
                        {"type": "RECORD", "record": {"stream": "orders", "data": row}}]
            p = os.path.join(folder, "in.jsonl")
            write(p, "".join(json.dumps(m) + "\n" for m in msgs))
            _u, (s,), holds = readers.open_typed(proto + ":" + p)
            self.assertEqual(holds, [])
            return s

        # 1. Previously keyless mapping with skipped key columns: keyless stays content hash,
        #    while single or composite newly declared keys refuse for review.
        for proto in ("singer", "airbyte"):
            for keys in ([], ["tenant"], ["tenant", "buyer"]):
                with self.subTest(proto=proto, keys=keys):
                    folder = os.path.join(self.tmp, "keyless_%s_%s" % (proto, "_".join(keys) or "none"))
                    os.makedirs(folder)
                    mp = os.path.join(folder, "mapping.csv")
                    ioc.append_mapping(mp, bring_in.plan([delivery(proto, folder, [])]))
                    for col in ("tenant", "buyer"):
                        bring_in.approve(mp, "orders." + col, role="skip")
                    s = delivery(proto, folder, keys)
                    ioc.append_mapping(mp, bring_in.plan([s], previous=ioc.read_mapping(mp)))
                    mapping = ioc.read_mapping(mp)
                    self.assertEqual(mapping[("orders", "amount")]["status"], "proposed")
                    if keys:
                        with self.assertRaisesRegex(ioc.IORefused, "disagrees with declared key"):
                            bring_in.load_stream(None, s, mapping, proto)
                    else:
                        self.assertEqual(bring_in.load_stream(None, s, mapping, proto)["keyed_by"], "content hash")

        # 2. Previously keyless mapping with approved value and still-proposed tenant:
        #    replanning with declared key=['tenant'] keeps tenant proposed (not auto-approved)
        #    and load_stream preserves the pending-key diagnostic.
        folder = os.path.join(self.tmp, "keyless_pending")
        os.makedirs(folder)
        mp = os.path.join(folder, "mapping.csv")
        ioc.append_mapping(mp, bring_in.plan([delivery("singer", folder, [])]))
        bring_in.approve(mp, "orders.amount", meaning="Order total")
        s_decl = delivery("singer", folder, ["tenant"])
        replanned = {r["column"]: r for r in bring_in.plan([s_decl], previous=ioc.read_mapping(mp))}
        self.assertEqual((replanned["tenant"]["role"], replanned["tenant"]["status"]), ("key", "proposed"))
        ioc.append_mapping(mp, list(replanned.values()))
        with self.assertRaisesRegex(ioc.IORefused, "isn't approved yet"):
            bring_in.load_stream(None, s_decl, ioc.read_mapping(mp), "singer")

    def test_approval_preserves_entity_id_provenance_and_legacy_history(self):
        cols = [{"name": "id", "type": "string", "comment": None},
                {"name": "amount", "type": "decimal", "comment": "Order amount"}]
        rows_data = [{"id": "A|B", "amount": "10"}]
        marked = ioc.Stream("orders", cols, rows_data, key=["id"], entity_id="id")
        raw = ioc.Stream("orders", cols, rows_data, key=["id"])
        legacy_13 = [f for f in ioc.MAPPING_FIELDS if f != "requires_entity_id"]

        # 1. Fresh approval via all three targets preserves requires_entity_id and refuses unmarked feeds
        #    both directly and after replanning, while marked feeds still admit orders:A|B cleanly.
        for target in (None, "declared", "orders", "orders.id"):
            with self.subTest(target=target):
                path = os.path.join(self.tmp, "fresh_%s.csv" % (target or "none"))
                planned = bring_in.plan([marked])
                ioc.append_mapping(path, planned)
                # Idempotent replanning: plan() initializes requires_entity_id on every column.
                self.assertEqual([r for r in bring_in.plan([marked]) if ioc.read_mapping(path).get((r["stream"], r["column"])) != r], [])
                if target:
                    bring_in.approve(path, target)
                mapping = ioc.read_mapping(path)
                self.assertEqual(mapping[("orders", "id")]["requires_entity_id"], "yes")
                conn = ioc.open_store(":memory:")
                rec = bring_in.load_stream(conn, marked, mapping, "csv")
                self.assertEqual(rec["admitted"], 3)  # 2 term rows (meaning, type) + 1 value row
                self.assertEqual(bring_in._store_kinds(conn), {"orders": {"A|B"}})
                with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
                    bring_in.load_stream(conn, raw, mapping, "csv")
                replanned = {(r["stream"], r["column"]): r for r in bring_in.plan([raw], previous=mapping)}
                self.assertEqual(replanned[("orders", "id")]["requires_entity_id"], "yes")
                with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
                    bring_in.load_stream(conn, raw, replanned, "csv")

        # 2. Legacy 13-column histories (declared, declared+person, repeat approval, inferred+proposed,
        #    and upgrading the file by approving an unrelated column) recover requires_entity_id='yes',
        #    while explicit unmarked --role entity_id still loads unmarked feeds cleanly.
        for case in ("legacy_declared", "legacy_approved", "legacy_repeat", "legacy_other_col",
                     "legacy_inferred", "explicit_unmarked"):
            with self.subTest(case=case):
                path = os.path.join(self.tmp, case + ".csv")
                base = bring_in.plan([raw if case == "explicit_unmarked" else marked])
                if case.startswith("legacy"):
                    if case == "legacy_inferred":
                        base[0].update(origin="inferred", status="proposed")
                    if case in ("legacy_approved", "legacy_repeat", "legacy_other_col"):
                        base.append(dict(base[0], origin="person", note="approved by a person"))
                    with open(path, "w", newline="", encoding="utf-8") as f:
                        w = csv.DictWriter(f, fieldnames=legacy_13, extrasaction="ignore", lineterminator="\n")
                        w.writeheader()
                        w.writerows(base)
                else:
                    ioc.append_mapping(path, base)
                if case == "explicit_unmarked":
                    bring_in.approve(path, "orders.id", role="entity_id")
                elif case == "legacy_other_col":
                    bring_in.approve(path, "orders.amount", meaning="Updated order amount")
                elif case != "legacy_approved":
                    bring_in.approve(path, "orders.id")
                mapping = ioc.read_mapping(path)
                conn = ioc.open_store(":memory:")
                bring_in.load_stream(conn, marked, mapping, "csv")
                replanned = {(r["stream"], r["column"]): r for r in bring_in.plan([raw], previous=mapping)}
                if case == "explicit_unmarked":
                    self.assertEqual(mapping[("orders", "id")]["requires_entity_id"], "")
                    self.assertEqual(bring_in.load_stream(ioc.open_store(":memory:"), raw, mapping, "csv")["admitted"], 3)
                    self.assertEqual(bring_in.load_stream(ioc.open_store(":memory:"), raw, replanned, "csv")["admitted"], 3)
                else:
                    self.assertEqual(mapping[("orders", "id")]["requires_entity_id"], "yes")
                    with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
                        bring_in.load_stream(conn, raw, mapping, "csv")
                    with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
                        bring_in.load_stream(conn, raw, replanned, "csv")

        # 3. Reject -> re-approve preserves requires_entity_id; switching role away from entity_id clears it;
        #    explicit role switch entity_id -> key -> entity_id intentionally opts into unmarked entity_id.
        sw_path = os.path.join(self.tmp, "role_switch.csv")
        ioc.append_mapping(sw_path, bring_in.plan([marked]))
        bring_in.approve(sw_path, "orders.id", status="rejected")
        bring_in.approve(sw_path, "orders.id", status="approved")
        self.assertEqual(ioc.read_mapping(sw_path)[("orders", "id")]["requires_entity_id"], "yes")
        with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
            bring_in.load_stream(None, raw, ioc.read_mapping(sw_path), "csv")
        bring_in.approve(sw_path, "orders.id", role="key")
        switched = ioc.read_mapping(sw_path)
        self.assertEqual((switched[("orders", "id")]["role"], switched[("orders", "id")]["requires_entity_id"]), ("key", ""))
        sw_conn = ioc.open_store(":memory:")
        self.assertEqual(bring_in.load_stream(sw_conn, raw, switched, "csv")["keyed_by"], ["id"])
        self.assertEqual(bring_in._store_kinds(sw_conn), {"orders": {r"A\|B"}})
        bring_in.approve(sw_path, "orders.id", role="entity_id")
        re_eid = ioc.read_mapping(sw_path)
        self.assertEqual((re_eid[("orders", "id")]["role"], re_eid[("orders", "id")]["requires_entity_id"]), ("entity_id", ""))
        re_conn = ioc.open_store(":memory:")
        self.assertEqual(bring_in.load_stream(re_conn, raw, re_eid, "csv")["keyed_by"], ["id"])
        self.assertEqual(bring_in._store_kinds(re_conn), {"orders": {"A|B"}})

        # 4. Invalid requires_entity_id values and stray flags on role='key' are refused fail-closed,
        #    and read_mapping never silently overwrites an invalid non-blank flag.
        bad_path = os.path.join(self.tmp, "bad_req_eid.csv")
        ioc.append_mapping(bad_path, bring_in.plan([marked]))
        with self.assertRaisesRegex(ioc.IORefused, "requires_entity_id 'no' must be 'yes' or blank"):
            bring_in.approve(bad_path, "orders.id", requires_entity_id="no")
        with self.assertRaisesRegex(ioc.IORefused, "requires_entity_id is only allowed when role is 'entity_id'"):
            bring_in.approve(bad_path, "orders.id", role="key", requires_entity_id="yes")
        ioc.append_mapping(bad_path, [dict(ioc.read_mapping(bad_path)[("orders", "id")],
                                           origin="person", requires_entity_id="no")])
        bad_map = ioc.read_mapping(bad_path)
        self.assertEqual(bad_map[("orders", "id")]["requires_entity_id"], "no")
        with self.assertRaisesRegex(ioc.IORefused, "invalid requires_entity_id 'no'"):
            bring_in.load_stream(ioc.open_store(":memory:"), raw, bad_map, "csv")
        bad_key_map = dict(switched)
        bad_key_map[("orders", "id")] = dict(switched[("orders", "id")], requires_entity_id="yes")
        with self.assertRaisesRegex(ioc.IORefused, "requires_entity_id is only allowed on entity_id column"):
            bring_in.load_stream(ioc.open_store(":memory:"), raw, bad_key_map, "csv")

        # 5. Repeated approval with blank/whitespace requires_entity_id on a continuing entity_id
        #    preserves 'yes' in both returned and saved rows; padded ' yes ' in hand-edited history
        #    normalizes to 'yes' and carries across blank/whitespace follow-up approvals, while
        #    padded invalid flags or stray padded flags on role='key' remain refused fail-closed.
        pad_only = os.path.join(self.tmp, "padded_only.csv")
        planned_marked = bring_in.plan([marked])
        ioc.append_mapping(pad_only, [dict(planned_marked[0], requires_entity_id=" yes "), planned_marked[1]])
        self.assertEqual(ioc.read_mapping(pad_only)[("orders", "id")]["requires_entity_id"], "yes")
        routine_pad = bring_in.approve(pad_only, "orders.id")[0]
        self.assertEqual(routine_pad["requires_entity_id"], "yes")
        self.assertEqual(routine_pad, ioc.read_mapping(pad_only)[("orders", "id")])

        history = os.path.join(self.tmp, "padded_history.csv")
        ioc.append_mapping(history, [dict(planned_marked[0], requires_entity_id=" yes "),
                                     planned_marked[1],
                                     dict(planned_marked[0], origin="person", requires_entity_id="")])
        self.assertEqual(ioc.read_mapping(history)[("orders", "id")]["requires_entity_id"], "yes")
        for blank in ("", "  "):
            returned = bring_in.approve(history, "orders.id", role="entity_id", requires_entity_id=blank)[0]
            self.assertEqual(returned["requires_entity_id"], "yes")
            self.assertEqual(returned, ioc.read_mapping(history)[("orders", "id")])
            with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
                bring_in.load_stream(None, raw, {("orders", "id"): returned,
                                                 ("orders", "amount"): planned_marked[1]}, "csv")
        # Rejecting with blank requires_entity_id also preserves 'yes' across re-approval.
        rej_blank = bring_in.approve(history, "orders.id", status="rejected", requires_entity_id="  ")[0]
        self.assertEqual(rej_blank["requires_entity_id"], "yes")
        re_app = bring_in.approve(history, "orders.id", status="approved")[0]
        self.assertEqual(re_app["requires_entity_id"], "yes")
        # Role switch with blank requires_entity_id clears the marker; explicit unmarked entity_id
        # with spaces stays unmarked and loads raw feeds.
        key_blank = bring_in.approve(history, "orders.id", role="key", requires_entity_id="  ")[0]
        self.assertEqual((key_blank["role"], key_blank["requires_entity_id"]), ("key", ""))
        unmarked_sp = bring_in.approve(history, "orders.id", role="entity_id", requires_entity_id="  ")[0]
        self.assertEqual((unmarked_sp["role"], unmarked_sp["requires_entity_id"]), ("entity_id", ""))
        self.assertEqual(unmarked_sp, ioc.read_mapping(history)[("orders", "id")])
        self.assertEqual(bring_in.load_stream(ioc.open_store(":memory:"), raw, ioc.read_mapping(history), "csv")["admitted"], 3)
        # Padded invalid flag on entity_id and padded ' yes ' on role='key' remain refused fail-closed.
        pad_bad = os.path.join(self.tmp, "padded_bad.csv")
        ioc.append_mapping(pad_bad, [dict(planned_marked[0], origin="person", requires_entity_id=" no "), planned_marked[1]])
        self.assertEqual(ioc.read_mapping(pad_bad)[("orders", "id")]["requires_entity_id"], " no ")
        with self.assertRaisesRegex(ioc.IORefused, "invalid requires_entity_id 'no'"):
            bring_in.load_stream(ioc.open_store(":memory:"), raw, ioc.read_mapping(pad_bad), "csv")
        pad_key = os.path.join(self.tmp, "padded_key.csv")
        ioc.append_mapping(pad_key, [dict(planned_marked[0], role="key", key_order="1", requires_entity_id=" yes "), planned_marked[1]])
        with self.assertRaisesRegex(ioc.IORefused, "requires_entity_id is only allowed on entity_id column"):
            bring_in.load_stream(ioc.open_store(":memory:"), raw, ioc.read_mapping(pad_key), "csv")

        # 6. OWN_TABLES plan rows include requires_entity_id='' for idempotent replanning.
        own = ioc.Stream("derpy_dictionary", [{"name": "attr", "type": "string", "comment": None}], [{"attr": "x"}])
        own_mp = os.path.join(self.tmp, "own_plan.csv")
        ioc.append_mapping(own_mp, bring_in.plan([own]))
        self.assertEqual([r for r in bring_in.plan([own]) if ioc.read_mapping(own_mp).get((r["stream"], r["column"])) != r], [])

    def test_wide_export_reimport_preserves_entity_ids_and_raw_escaping(self):
        def seed_singer(store_path, folder, records, keys, out_name="seed", approve_raw=False):
            cols = list(keys) + ["amount"]
            props = {c: {"type": "string", **({"description": "Order amount"} if c == "amount" else {})} for c in cols}
            schema = {"type": "object", "properties": props}
            msgs = [{"type": "SCHEMA", "stream": "orders", "schema": schema, "key_properties": keys}]
            msgs += [{"type": "RECORD", "stream": "orders", "record": r} for r in records]
            src = write(os.path.join(folder, out_name + ".jsonl"), "".join(json.dumps(m) + "\n" for m in msgs))
            _u, streams = readers.open_source("singer:" + src)
            conn = ioc.open_store(store_path)
            mp = os.path.join(folder, out_name + "_map.csv")
            ioc.append_mapping(mp, bring_in.plan(streams, conn))
            if approve_raw:
                for col in keys:
                    bring_in.approve(mp, "orders." + col, role="key")
            for s in streams:
                bring_in.load_stream(conn, s, ioc.read_mapping(mp), "singer-protocol")

        # 1. Full 24-case matrix (csv, jsonl, sqlite, singer x plain, pipe, slash, pair, left, right),
        #    plus whole-source load (including SQLite with skipped derpy_dictionary).
        cases = [("plain", ["A"]), ("pipe", ["A|B"]), ("slash", [r"A\B"]),
                 ("pair", ["A", "B"]), ("left", ["A|B", "C"]), ("right", ["A", "B|C"])]
        for fmt in ("csv", "jsonl", "sqlite", "singer"):
            for case, parts in cases:
                with self.subTest(fmt=fmt, case=case):
                    folder = os.path.join(self.tmp, "re_%s_%s" % (fmt, case))
                    os.makedirs(folder)
                    sp = os.path.join(folder, "store.db")
                    keys = ["tenant", "buyer"][:len(parts)]
                    seed_singer(sp, folder, [dict(zip(keys, parts), amount="10")], keys)
                    before = sorted(bring_in._store_kinds(ioc.open_store(sp))["orders"])
                    base = os.path.join(folder, "wide")
                    target = {"sqlite": "sqlite:///" + base + ".db",
                              "singer": "singer:" + base + ".singer.jsonl"}.get(fmt, fmt + ":" + base)
                    sent = send_out.send(sp, target, out=os.path.join(folder, "receipt"))
                    self.assertEqual(sent["result"], "pass")
                    src = base if fmt in ("csv", "jsonl") else target
                    _u, streams = readers.open_source(src)
                    orders_s = next(s for s in streams if s.name == "orders")
                    self.assertEqual(orders_s.entity_id, "id")
                    mp = os.path.join(folder, "fresh.csv")
                    conn = ioc.open_store(sp)
                    planned = bring_in.plan(streams, conn)
                    self.assertEqual(next(r for r in planned if r["stream"] == "orders" and r["column"] == "id")["role"],
                                     "entity_id")
                    ioc.append_mapping(mp, planned)
                    recs = bring_in.load(src, mp, sp)
                    ord_rec = next(r for r in recs if r["stream"] == "orders")
                    self.assertEqual(ord_rec["held"], 0)
                    self.assertEqual(sorted(bring_in._store_kinds(ioc.open_store(sp))["orders"]), before)
                    self.assertEqual(dict(ioc.open_store(sp).execute(
                        "SELECT entity, value FROM current WHERE attr = 'amount'").fetchall()),
                        {"orders:" + before[0]: "10"})

        # 2. One store containing BOTH orders:A|B (composite) and orders:A\|B (literal pipe) and orders:A\\B:
        #    reimport preserves the exact entity set and updates the exact intended entities without duplicates.
        both_dir = os.path.join(self.tmp, "both_ids")
        os.makedirs(both_dir)
        both_sp = os.path.join(both_dir, "store.db")
        seed_singer(both_sp, both_dir, [{"tenant": "A", "buyer": "B", "amount": "10"}], ["tenant", "buyer"], "seed_comp")
        seed_singer(both_sp, both_dir, [{"tenant": "A|B", "amount": "20"}, {"tenant": r"A\B", "amount": "30"}],
                    ["tenant"], "seed_raw", approve_raw=True)

        def current_amounts(sp):
            return dict(ioc.open_store(sp).execute("SELECT entity, value FROM current WHERE attr = 'amount'").fetchall())

        want_initial = {"orders:A|B": "10", r"orders:A\|B": "20", r"orders:A\\B": "30"}
        self.assertEqual(current_amounts(both_sp), want_initial)

        for fmt in ("csv", "jsonl", "sqlite", "singer"):
            with self.subTest(both_fmt=fmt):
                sub = os.path.join(both_dir, fmt)
                os.makedirs(sub)
                base = os.path.join(sub, "wide")
                target = {"sqlite": "sqlite:///" + base + ".db",
                          "singer": "singer:" + base + ".singer.jsonl"}.get(fmt, fmt + ":" + base)
                self.assertEqual(send_out.send(both_sp, target, out=os.path.join(sub, "r"))["result"], "pass")
                src = os.path.join(base, "orders." + fmt) if fmt in ("csv", "jsonl") else target
                _u, streams = readers.open_source(src)
                mp = os.path.join(sub, "m.csv")
                ioc.append_mapping(mp, bring_in.plan(streams, ioc.open_store(both_sp)))
                bring_in.load(src, mp, both_sp, learned_at="2026-12-04T00:00:00Z")
                self.assertEqual(current_amounts(both_sp), want_initial)

        # Edit exported CSV values for A|B and A\|B and reimport: exact 3 entities, updated values, 0 duplicates
        csv_orders = os.path.join(both_dir, "csv", "wide", "orders.csv")
        rows = list(csv.DictReader(open(csv_orders, newline="", encoding="utf-8")))
        for r in rows:
            if r["id"] == "A|B":
                r["amount"] = "11"
            elif r["id"] == r"A\|B":
                r["amount"] = "22"
        with open(csv_orders, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        bring_in.load(csv_orders, os.path.join(both_dir, "csv", "m.csv"), both_sp, learned_at="2026-12-05T00:00:00Z")
        self.assertEqual(current_amounts(both_sp), {"orders:A|B": "11", r"orders:A\|B": "22", r"orders:A\\B": "30"})

        # 3. Ambiguous un-provenanced input against a store holding both identities must stay proposed;
        #    explicit --role key preserves raw escaping (updates A\|B) while --role entity_id updates A|B.
        amb_p = write(os.path.join(both_dir, "amb.jsonl"), "\n".join([
            json.dumps({"type": "SCHEMA", "stream": "orders",
                        "schema": {"type": "object", "properties": {
                            "id": {"type": "string"},
                            "amount": {"type": "string", "description": "Order amount"},
                        }}, "key_properties": ["id"]}),
            json.dumps({"type": "RECORD", "stream": "orders", "record": {"id": "A|B", "amount": "99"}}),
        ]) + "\n")
        _u, amb_streams = readers.open_source("singer:" + amb_p)
        self.assertIsNone(amb_streams[0].entity_id)
        amb_rows = bring_in.plan(amb_streams, ioc.open_store(both_sp))
        id_row = next(r for r in amb_rows if r["column"] == "id")
        self.assertEqual((id_row["role"], id_row["status"]), ("key", "proposed"))
        self.assertIn("without entity_id provenance", id_row["note"])
        # Raw key approval keeps raw single-key escaping (lands on orders:A\|B, leaving orders:A|B at 11)
        mp_raw = os.path.join(both_dir, "amb_raw.csv")
        ioc.append_mapping(mp_raw, amb_rows)
        bring_in.approve(mp_raw, "orders.id", role="key")
        bring_in.load("singer:" + amb_p, mp_raw, both_sp, learned_at="2026-12-06T00:00:00Z")
        self.assertEqual(current_amounts(both_sp), {"orders:A|B": "11", r"orders:A\|B": "99", r"orders:A\\B": "30"})
        # Explicit entity_id approval lands on orders:A|B, leaving orders:A\|B at 99
        mp_eid = os.path.join(both_dir, "amb_eid.csv")
        ioc.append_mapping(mp_eid, amb_rows)
        bring_in.approve(mp_eid, "orders.id", role="entity_id")
        bring_in.load("singer:" + amb_p, mp_eid, both_sp, learned_at="2026-12-07T00:00:00Z")
        self.assertEqual(current_amounts(both_sp), {"orders:A|B": "99", r"orders:A\|B": "99", r"orders:A\\B": "30"})

        # 4. A column named 'id' with '|' in an empty store without provenance stays raw role='key' (never guessed as entity_id).
        raw_dir = os.path.join(self.tmp, "raw_id_col")
        os.makedirs(raw_dir)
        raw_sp = os.path.join(raw_dir, "store.db")
        raw_p = write(os.path.join(raw_dir, "raw.jsonl"), "\n".join([
            json.dumps({"type": "SCHEMA", "stream": "orders",
                        "schema": {"type": "object", "properties": {
                            "id": {"type": "string"},
                            "amount": {"type": "string", "description": "Order amount"},
                        }}, "key_properties": ["id"]}),
            json.dumps({"type": "RECORD", "stream": "orders", "record": {"id": "X|Y", "amount": "5"}}),
        ]) + "\n")
        _u, raw_streams = readers.open_source("singer:" + raw_p)
        raw_mp = os.path.join(raw_dir, "m.csv")
        ioc.append_mapping(raw_mp, bring_in.plan(raw_streams, ioc.open_store(raw_sp)))
        self.assertEqual(ioc.read_mapping(raw_mp)[("orders", "id")]["role"], "key")
        bring_in.load("singer:" + raw_p, raw_mp, raw_sp)
        self.assertEqual(current_amounts(raw_sp), {r"orders:X\|Y": "5"})

        # 5. Renamed provenanced export matches existing store entities using unescaped IDs (matching == loading)
        #    and stays proposed for kind-join confirmation.
        copy_csv = os.path.join(both_dir, "orders_copy.csv")
        shutil.copyfile(csv_orders, copy_csv)
        shutil.copyfile(csv_orders + "-metadata.json", copy_csv + "-metadata.json")
        _u, copy_streams = readers.open_source(copy_csv)
        copy_plan = {r["column"]: r for r in bring_in.plan(copy_streams, ioc.open_store(both_sp))}
        self.assertEqual((copy_plan["id"]["role"], copy_plan["id"]["attr"], copy_plan["id"]["status"]),
                         ("entity_id", "orders", "proposed"))
        self.assertIn("3 of 3 ids are already orders entities", copy_plan["id"]["note"])

        # 6. Provenance-mode mismatch and structural guards at load_stream / approve
        prov_s = readers.open_source(csv_orders)[1][0]
        # Mapping uses role='key', source declares entity_id -> refused
        key_map = dict(ioc.read_mapping(os.path.join(both_dir, "csv", "m.csv")))
        key_map[("orders", "id")] = dict(key_map[("orders", "id")], role="key", key_order="1", requires_entity_id="")
        with self.assertRaisesRegex(ioc.IORefused, "as an exported entity_id, but mapping uses role 'key'"):
            bring_in.load_stream(None, prov_s, key_map, "csv")
        # Mapping uses declared entity_id, source drops provenance -> refused
        no_prov_s = ioc.Stream("orders", prov_s.columns, prov_s.rows, key=["id"], entity_id=None)
        decl_eid_map = ioc.read_mapping(os.path.join(both_dir, "csv", "m.csv"))
        with self.assertRaisesRegex(ioc.IORefused, "source has no entity_id provenance"):
            bring_in.load_stream(None, no_prov_s, decl_eid_map, "csv")
        # Mixing role='key' and role='entity_id' -> refused
        mixed = dict(decl_eid_map)
        mixed[("orders", "amount")] = dict(mixed[("orders", "amount")], role="key", key_order="1")
        with self.assertRaisesRegex(ioc.IORefused, "cannot mix role 'key' and role 'entity_id'"):
            bring_in.load_stream(None, prov_s, mixed, "csv")
        # key_order is not allowed on role='entity_id'
        with self.assertRaisesRegex(ioc.IORefused, "key_order is only allowed when role is 'key'"):
            bring_in.approve(mp_eid, "orders.id", role="entity_id", key_order="1")

        # 7. Contradictory provenance metadata in CSVW and Singer is refused; unmarked XLSX is not guessed as entity_id
        bad_csv = write(os.path.join(both_dir, "bad.csv"), "id,other,amount\nA|B,X,10\n")
        write(bad_csv + "-metadata.json", json.dumps({
            "@context": "http://www.w3.org/ns/csvw",
            "tableSchema": {
                "columns": [
                    {"name": "id", "datatype": "string", "derpybase:entityId": True},
                    {"name": "other", "datatype": "string"},
                    {"name": "amount", "datatype": "string"},
                ],
                "primaryKey": "other",
            },
        }))
        with self.assertRaisesRegex(ioc.IORefused, "derpybase:entityId 'id' disagrees with primaryKey"):
            readers.open_source(bad_csv)
        bad_sg = write(os.path.join(both_dir, "bad_sg.jsonl"), json.dumps({
            "type": "SCHEMA", "stream": "orders",
            "schema": {"type": "object", "properties": {
                "id": {"type": "string", "x-derpybase-entity-id": True},
                "other": {"type": "string", "x-derpybase-entity-id": True},
            }}, "key_properties": ["id"],
        }) + "\n")
        with self.assertRaisesRegex(ioc.IORefused, "marks multiple properties as x-derpybase-entity-id"):
            readers.open_source("singer:" + bad_sg)

    def test_delivery_append_respects_existing_heading_and_row_boundaries(self):
        src = write(os.path.join(self.tmp, "fills.csv"), "id,amt\n1,10\n")
        stream = readers.open_source(src)[1][0]
        mp = os.path.join(self.tmp, "mapping.csv")
        path = bring_in.deliveries_path(mp)
        header = ",".join(bring_in.DELIVERY_FIELDS)

        def append():
            bring_in.record_delivery(mp, src, stream, {"batch": "b1"}, ioc.NOW)

        for label, text, expected_rows in [
                ("header_no_eol", header, 1),
                ("reordered_and_extra", "note," + header.replace("stream,source", "source,stream") + "\n", 1),
                ("crlf_header", header + "\r\n", 1),
                ("cr_only_header", header + "\r", 1),
                ("row_no_eol", header + "\nold,file,d,file,id,b0,then", 2),
                ("utf8_row_no_eol", header + "\nold,file,d,file,id,b0,caf\u00e9", 2)]:
            with self.subTest(valid=label):
                with open(path, "wb") as f:
                    f.write(text.encode("utf-8"))
                append()
                append()
                rows = bring_in.read_deliveries(mp)
                self.assertEqual(len(rows), expected_rows)
                self.assertEqual((rows[-1]["stream"], rows[-1]["source"], rows[-1]["digest"], rows[-1]["batch"]),
                                 ("fills", os.path.abspath(src), bring_in.source_digest(src), "b1"))

        for label, raw in [
                ("duplicate_column", (header + ",stream\n").encode("utf-8")),
                ("short_row", (header + "\nfills,x").encode("utf-8")),
                ("open_quote", (header + '\n"fills,x\n').encode("utf-8")),
                ("open_quote_full_width", (header + '\nfills,s,d,file,id,b0,"open\n').encode("utf-8")),
                ("bad_mid_quote", (header + '\nfills,"bad"quote,d,file,id,b0,now\n').encode("utf-8")),
                ("open_quote_header", ('"' + header + "\n").encode("utf-8")),
                ("surplus_field", (header + "\na,b,c,d,e,f,g,h").encode("utf-8")),
                ("only_newline", b"\n"),
                ("invalid_utf8", b"\xff\xfe\n")]:
            with self.subTest(malformed=label):
                with open(path, "wb") as f:
                    f.write(raw)
                with self.assertRaises(ioc.IORefused):
                    bring_in.read_deliveries(mp)
                with self.assertRaises(ioc.IORefused):
                    append()
                with open(path, "rb") as f:
                    self.assertEqual(f.read(), raw)

        # Full load() against malformed delivery history reports the committed batch on every attempt
        # and leaves deliveries.csv byte-identical.
        for label, raw in [
                ("duplicate", (header + ",stream\n").encode("utf-8")),
                ("short", (header + "\nfills,x").encode("utf-8")),
                ("open_quote", (header + '\n"fills,x\n').encode("utf-8"))]:
            with self.subTest(load_malformed=label):
                d = os.path.join(self.tmp, "malformed-" + label)
                os.makedirs(d)
                d_mp = os.path.join(d, "mapping.csv")
                d_sp = os.path.join(d, "store.db")
                d_log = bring_in.deliveries_path(d_mp)
                ioc.append_mapping(d_mp, bring_in.plan(readers.open_source(src)[1]))
                bring_in.approve(d_mp, "fills.id", role="key")
                bring_in.approve(d_mp, "fills.amt", type="decimal", meaning="Amount")
                with open(d_log, "wb") as f:
                    f.write(raw)
                for _ in range(2):
                    with self.assertRaisesRegex(ioc.IORefused, "already committed: fills \\(batch in:fills:"):
                        bring_in.load(src, d_mp, d_sp, out_dir=d)
                with open(d_log, "rb") as f:
                    self.assertEqual(f.read(), raw)

        # append_mapping also inserts a missing line boundary on standard mapping.csv files without trailing EOL.
        mhdr = ",".join(ioc.MAPPING_FIELDS)
        mp_noeol = os.path.join(self.tmp, "mapping_noeol.csv")
        with open(mp_noeol, "wb") as f:
            f.write(mhdr.encode("utf-8"))
        ioc.append_mapping(mp_noeol, bring_in.plan(readers.open_source(src)[1]))
        self.assertEqual(sorted(ioc.read_mapping(mp_noeol)), [("fills", "amt"), ("fills", "id")])
        with open(mp_noeol, "rb") as f:
            trimmed = f.read().rstrip(b"\r\n")
        with open(mp_noeol, "wb") as f:
            f.write(trimmed)
        bring_in.approve(mp_noeol, "fills.id", role="key")
        got = ioc.read_mapping(mp_noeol)
        self.assertEqual(got[("fills", "id")]["status"], "approved")
        self.assertEqual(got[("fills", "amt")]["requires_entity_id"], "")

    def test_multistream_load_prevalidates_and_reports_partial_commit(self):
        # 1. Pre-flight refusal on a later stream (reserved kind, blank key, or cross-stream term type conflict)
        #    commits nothing from earlier streams, records no deliveries, and writes no receipts.
        def make_singer(name, streams_spec):
            msgs = []
            for sname, props, kp, recs in streams_spec:
                msgs.append({"type": "SCHEMA", "stream": sname,
                             "schema": {"type": "object", "properties": props}, "key_properties": kp})
                for r in recs:
                    msgs.append({"type": "RECORD", "stream": sname, "record": r})
            return "singer:" + write(os.path.join(self.tmp, name + ".singer.jsonl"),
                                     "".join(json.dumps(m) + "\n" for m in msgs))

        # (a) Later stream has a reserved kind (derpy_custom)
        s_res = make_singer("multi_reserved", [
            ("aaa", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "1", "amt": 10}]),
            ("derpy_custom", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "2", "amt": 20}]),
        ])
        out_res = os.path.join(self.tmp, "out_res")
        os.makedirs(out_res)
        mp_res = os.path.join(out_res, "mapping.csv")
        ioc.append_mapping(mp_res, bring_in.plan(readers.open_source(s_res)[1]))
        sp_res = os.path.join(out_res, "store.db")
        with self.assertRaisesRegex(ioc.IORefused, "reserved"):
            bring_in.load(s_res, mp_res, sp_res, out_dir=out_res)
        self.assertEqual(bring_in._store_kinds(ioc.open_store(sp_res)), {})
        self.assertEqual(bring_in.read_deliveries(mp_res), [])
        self.assertFalse(os.path.exists(os.path.join(out_res, "receipt-aaa.json")))

        # (b) Later stream has a blank key
        s_blank = make_singer("multi_blank", [
            ("aaa", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "1", "amt": 10}]),
            ("bbb", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "", "amt": 20}]),
        ])
        out_blank = os.path.join(self.tmp, "out_blank")
        os.makedirs(out_blank)
        mp_blank = os.path.join(out_blank, "mapping.csv")
        ioc.append_mapping(mp_blank, bring_in.plan(readers.open_source(s_blank)[1]))
        sp_blank = os.path.join(out_blank, "store.db")
        with self.assertRaisesRegex(ioc.IORefused, "blank key"):
            bring_in.load(s_blank, mp_blank, sp_blank, out_dir=out_blank)
        self.assertEqual(bring_in._store_kinds(ioc.open_store(sp_blank)), {})
        self.assertEqual(bring_in.read_deliveries(mp_blank), [])

        # (c) Cross-stream term type conflict (aaa maps shared_amt as decimal, bbb maps shared_amt as int)
        s_type = make_singer("multi_type", [
            ("aaa", {"id": {"type": "string"}, "v": {"type": "number", "description": "Shared"}}, ["id"],
             [{"id": "1", "v": 10.5}]),
            ("bbb", {"id": {"type": "string"}, "v": {"type": "integer", "description": "Shared"}}, ["id"],
             [{"id": "2", "v": 20}]),
        ])
        out_type = os.path.join(self.tmp, "out_type")
        os.makedirs(out_type)
        mp_type = os.path.join(out_type, "mapping.csv")
        ioc.append_mapping(mp_type, bring_in.plan(readers.open_source(s_type)[1]))
        bring_in.approve(mp_type, "aaa.v", attr="shared_amt", type="decimal", meaning="Shared amount")
        bring_in.approve(mp_type, "bbb.v", attr="shared_amt", type="integer", meaning="Shared amount")
        sp_type = os.path.join(out_type, "store.db")
        with self.assertRaisesRegex(ioc.IORefused, "doesn't change a term's type"):
            bring_in.load(s_type, mp_type, sp_type, out_dir=out_type)
        self.assertEqual(bring_in._store_kinds(ioc.open_store(sp_type)), {})
        self.assertEqual(bring_in.read_deliveries(mp_type), [])

        # 2. When a later stream fails inside the kernel gate (k.Refusal on bad cell value) after stream 1 committed,
        #    k.Refusal is preserved and reports the committed stream + batch and the not-started stream.
        s_part = make_singer("multi_partial", [
            ("aaa", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "1", "amt": 10}]),
            ("bbb", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "2", "amt": "not_a_number"}]),
            ("ccc", {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}, ["id"],
             [{"id": "3", "amt": 30}]),
        ])
        out_part = os.path.join(self.tmp, "out_part")
        os.makedirs(out_part)
        mp_part = os.path.join(out_part, "mapping.csv")
        ioc.append_mapping(mp_part, bring_in.plan(readers.open_source(s_part)[1]))
        sp_part = os.path.join(out_part, "store.db")
        with self.assertRaises(k.Refusal) as ctx:
            bring_in.load(s_part, mp_part, sp_part, out_dir=out_part)
        msg = str(ctx.exception)
        self.assertIn("not a valid decimal", msg)
        self.assertIn("partial load: stream 'bbb' failed", msg)
        self.assertIn("already committed: aaa (batch in:aaa:", msg)
        self.assertIn("not started: ccc", msg)
        self.assertEqual(sorted(bring_in._store_kinds(ioc.open_store(sp_part))), ["aaa"])
        self.assertEqual([d["stream"] for d in bring_in.read_deliveries(mp_part)], ["aaa"])
        self.assertTrue(os.path.exists(os.path.join(out_part, "receipt-aaa.json")))
        self.assertFalse(os.path.exists(os.path.join(out_part, "receipt-bbb.json")))
        self.assertFalse(os.path.exists(os.path.join(out_part, "receipt-ccc.json")))

        # 3. Post-commit delivery or receipt filesystem failures translate to IORefused (CLI exit 2)
        #    and report every committed batch ID, the failed step, and all unstarted streams.
        props = {"id": {"type": "string"}, "amt": {"type": "number", "description": "Amount"}}
        src = make_singer("evidence", [(name, props, ["id"], [{"id": "1", "amt": 10}])
                                       for name in ("aaa", "bbb", "ccc")])
        for blocked, step, count, exp_deliveries, exp_receipts, remaining in [
                (None, None, 3, 3, 3, None),
                ("deliveries.csv", "recording delivery", 1, 0, 0, "bbb, ccc"),
                ("receipt-aaa.json", "writing receipt", 1, 1, 0, "bbb, ccc"),
                ("receipt-bbb.json", "writing receipt", 2, 2, 1, "ccc"),
                ("receipt-ccc.json", "writing receipt", 3, 3, 2, "none")]:
            with self.subTest(blocked=blocked or "none"):
                folder = os.path.join(self.tmp, "blocked-" + (blocked or "none"))
                os.makedirs(folder)
                if blocked:
                    os.makedirs(os.path.join(folder, blocked))
                mapping = os.path.join(folder, "mapping.csv")
                store = os.path.join(folder, "store.db")
                ioc.append_mapping(mapping, bring_in.plan(readers.open_source(src)[1]))
                out_buf, err_buf = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                    rc = bring_in.main(["load", src, mapping, store])
                conn = ioc.open_store(store)
                try:
                    batches = [r[0] for r in conn.execute("SELECT batch_id FROM admitted_batches ORDER BY batch_id")]
                finally:
                    conn.close()
                self.assertEqual(len(batches), count)
                deliveries = [] if blocked == "deliveries.csv" else bring_in.read_deliveries(mapping)
                self.assertEqual(len(deliveries), exp_deliveries)
                receipts = [p for p in glob.glob(os.path.join(folder, "receipt-*.json")) if os.path.isfile(p)]
                self.assertEqual(len(receipts), exp_receipts)
                if blocked is None:
                    self.assertEqual(rc, 0)
                    self.assertNotIn("refused:", err_buf.getvalue())
                    self.assertNotIn("Traceback", err_buf.getvalue())
                else:
                    self.assertEqual(rc, 2)
                    err = err_buf.getvalue()
                    self.assertIn("refused: error " + step, err)
                    self.assertNotIn("partial load:", err)
                    for batch in batches:
                        self.assertIn(batch, err)
                    self.assertIn("not started: " + remaining, err)
                    # Removing the blocker and replaying recovers missing evidence without duplicating current rows.
                    os.rmdir(os.path.join(folder, blocked))
                    out2, err2 = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(err2):
                        rc2 = bring_in.main(["load", src, mapping, store])
                    self.assertEqual(rc2, 0)
                    self.assertNotIn("refused:", err2.getvalue())
                    self.assertNotIn("Traceback", err2.getvalue())
                    conn2 = ioc.open_store(store)
                    try:
                        cur = sorted(conn2.execute(
                            "SELECT entity, attr, value FROM current WHERE entity NOT LIKE 'term:%'").fetchall())
                    finally:
                        conn2.close()
                    self.assertEqual(cur, [("aaa:1", "amt", "10"), ("bbb:1", "amt", "10"), ("ccc:1", "amt", "10")])
                    self.assertEqual(len([p for p in glob.glob(os.path.join(folder, "receipt-*.json")) if os.path.isfile(p)]), 3)

        # 4. Corrupt deliveries.csv (bad header or invalid UTF-8) refuses cleanly with committed batch IDs;
        #    an empty 0-byte deliveries.csv gets its header row written.
        for kind_bad, payload in [("bad-header", b"foo,bar\n1,2\n"), ("bad-utf8", b"\xff\xfe\x00\n")]:
            with self.subTest(deliveries=kind_bad):
                folder = os.path.join(self.tmp, "deliveries-" + kind_bad)
                os.makedirs(folder)
                with open(os.path.join(folder, "deliveries.csv"), "wb") as f:
                    f.write(payload)
                mapping = os.path.join(folder, "mapping.csv")
                store = os.path.join(folder, "store.db")
                ioc.append_mapping(mapping, bring_in.plan(readers.open_source(src)[1]))
                with self.assertRaisesRegex(ioc.IORefused, "error recording delivery") as error:
                    bring_in.load(src, mapping, store, out_dir=folder)
                conn = ioc.open_store(store)
                try:
                    batches = [r[0] for r in conn.execute("SELECT batch_id FROM admitted_batches")]
                finally:
                    conn.close()
                self.assertEqual(len(batches), 1)
                self.assertIn(batches[0], str(error.exception))
                self.assertIn("not started: bbb, ccc", str(error.exception))

        empty_dir = os.path.join(self.tmp, "deliveries-empty")
        os.makedirs(empty_dir)
        open(os.path.join(empty_dir, "deliveries.csv"), "wb").close()
        empty_mp = os.path.join(empty_dir, "mapping.csv")
        empty_sp = os.path.join(empty_dir, "store.db")
        ioc.append_mapping(empty_mp, bring_in.plan(readers.open_source(src)[1]))
        bring_in.load(src, empty_mp, empty_sp, out_dir=empty_dir)
        self.assertEqual([d["stream"] for d in bring_in.read_deliveries(empty_mp)], ["aaa", "bbb", "ccc"])

        # 5. Multi-delivery promote() partial commit failure reports already-committed delivery batches.
        prom_dir = os.path.join(self.tmp, "promote-partial")
        f1 = write(os.path.join(prom_dir, "r1", "fills.csv"), "id,amt,extra\n1,10,100\n")
        f2 = write(os.path.join(prom_dir, "r2", "fills.csv"), "id,amt,extra\n2,20,bad_int\n")
        fmap = os.path.join(prom_dir, "fills_map.csv")
        fstore = os.path.join(prom_dir, "fills_store.db")
        ioc.append_mapping(fmap, bring_in.plan(readers.open_source(f1)[1]))
        bring_in.approve(fmap, "fills.id", role="key")
        bring_in.approve(fmap, "fills.amt", type="decimal", meaning="Amount")
        bring_in.load(f1, fmap, fstore, learned_at="2026-12-01T00:00:00Z")
        bring_in.load(f2, fmap, fstore, learned_at="2026-12-02T00:00:00Z")
        with self.assertRaises(k.Refusal) as pctx:
            bring_in.promote(fmap, "fills.extra", fstore, type="integer", meaning="Extra count",
                             learned_at="2026-12-03T00:00:00Z")
        pmsg = str(pctx.exception)
        self.assertIn("partial promote: delivery 2026-12-02T00:00:00Z failed", pmsg)
        self.assertIn("already committed: fills from 2026-12-01T00:00:00Z (batch in:fills:", pmsg)
        self.assertIn("not started: none", pmsg)


# ------------------------------------------------------------------------------------------------ send out

def carried_hold_store(conn):
    """A store whose one held value was carried by a retry (NB67): returns a function that releases it."""
    k.stage(conn, "dict", [{"source_row": a, "entity": "term:colour", "attr": a, "value": v, "source": "t", "origin": "supplied"}
                           for a, v in (("meaning", "colour"), ("type", "code"), ("allowed", "red|blue"))])
    k.admit(conn, "dict", "2026-01-01T00:00:00Z")
    k.stage(conn, "b1", [{"source_row": "r1", "entity": "thing:A", "attr": "colour", "value": "green", "source": "t",
                          "origin": "observed"}])
    k.admit(conn, "b1", "2026-01-02T00:00:00Z")
    k.decide(conn, "D1", "term:colour", "retry", "recheck", "steward", "2026-01-03T00:00:00Z", effect="release")
    k.retry_holds(conn, "b1-retry", "2026-01-03T00:00:00Z", "D1")   # green is held again: the hold is carried

    def release():
        k.stage(conn, "dict2", [{"source_row": "allowed2", "entity": "term:colour", "attr": "allowed", "value": "red|blue|green",
                                 "source": "t", "origin": "supplied"}])
        k.admit(conn, "dict2", "2026-01-04T00:00:00Z")
        k.decide(conn, "D2", "term:colour", "add green", "green is real", "steward", "2026-01-04T00:00:00Z", effect="release")
        k.retry_holds(conn, "b1-retry2", "2026-01-04T00:00:00Z", "D2")
    return release


class SendOutCarriedHolds(unittest.TestCase):   # NB67 follow-up: a carried hold is one open hold, and none once released
    def test_carried_hold_counts_once_and_closes_on_release(self):
        conn = k.connect()
        release = carried_hold_store(conn)

        def held(as_of=None):
            return sum(r["approval"] == "held" for r in send_out.tall_table(conn, as_of=as_of).rows)
        self.assertEqual(held(), 1)
        self.assertEqual(held("2026-01-03T00:00:00Z"), 1)
        release()
        self.assertEqual(held(), 0)
        self.assertEqual(held("2026-01-05T00:00:00Z"), 0)
        self.assertEqual(held("2026-01-03T12:00:00Z"), 1)   # as of between carry and release, still one


class SendOutHoldsCutoff(unittest.TestCase):   # C97-03 (Antigravity): holds read at the cutoff rows are read at
    @staticmethod
    def store(at_dict, at_late, late):
        conn = k.connect()
        k.stage(conn, "dict", [{"source_row": a, "entity": "term:status", "attr": a, "value": v, "source": "t",
                                "origin": "supplied"} for a, v in (("meaning", "status"), ("type", "code"), ("allowed", "OK|DONE"))])
        k.admit(conn, "dict", at_dict, policy={"name": "auto", "auto_approve": ["supplied", "observed"]})
        k.stage(conn, "late", [{"source_row": e, "entity": e, "attr": "status", "value": v, "source": "t", "origin": "supplied"}
                               for e, v in late])
        k.admit(conn, "late", at_late, policy={"name": "auto", "auto_approve": ["supplied", "observed"]})
        return conn

    def test_seconds_store_keeps_a_later_hold_out(self):
        conn = self.store("2026-01-01T00:00:00Z", "2026-01-01T00:00:30Z", [("claim:3", "BAD_CODE")])
        self.assertEqual(send_out._open_holds(conn, "2026-01-01T00:00Z"), [])   # held at 00:00:30Z, after the cutoff
        self.assertEqual(len(send_out._open_holds(conn, "2026-01-01T00:01Z")), 1)

    def test_minutes_store_keeps_its_open_hold(self):
        conn = self.store("2026-01-01T00:00Z", "2026-01-01T00:00Z", [("claim:1", "BAD_CODE")])
        self.assertEqual(len(send_out._open_holds(conn, "2026-01-01T00:00:30Z")), 1)

    def test_empty_as_of_is_refused_not_now(self):
        conn = self.store("2026-01-01T00:00:00Z", "2026-01-01T00:00:30Z", [("claim:3", "BAD_CODE")])
        for fn in (send_out.wide_tables, send_out.tall_table, send_out._open_holds):
            with self.assertRaises((ValueError, k.Refusal), msg=fn.__name__):
                fn(conn, "")


class SendOut(Base):
    def test_wide_export_keeps_the_approved_value_beside_a_waiting_proposal(self):
        self.bring(self.csv_source(), approvals=[("fills.fill_id", {}), ("fills.paid_amt", {})])
        conn = ioc.open_store(self.store_path)
        try:
            k.stage(conn, "ai-guess", [{"source_row": "x1", "entity": "fills:RX1", "attr": "paid_amt", "value": "999.99",
                                        "source": "an AI", "origin": "inferred"}])
            k.admit(conn, "ai-guess", "2026-12-02T00:00:00Z")
            self.assertEqual(sorted(r[0] for r in conn.execute(
                "SELECT approval FROM current WHERE entity = 'fills:RX1' AND attr = 'paid_amt'")), ["approved", "proposed"])
            t = [t for t in send_out.wide_tables(conn) if t.name == "fills"][0]
            with self.assertRaisesRegex(ioc.IORefused, "proposal waiting"):
                send_out.select(conn, approved_only=True)
            original = send_out._rows(conn, None)
            with mock.patch.object(send_out, "_rows", return_value=list(reversed(original))):
                swapped = next(t for t in send_out.wide_tables(conn) if t.name == "fills")
            self.assertEqual(swapped.rows, t.rows)
            for row in original:
                if row["approval"] == "proposed":
                    row["valid_to"] = "2027-01-01"
            with mock.patch.object(send_out, "_rows", return_value=original):
                amended = next(t for t in send_out.wide_tables(conn) if t.name == "fills")
            self.assertEqual(amended.rows, t.rows)
        finally:
            conn.close()
        rx1 = [r for r in t.rows if r["id"] == "RX1"][0]
        self.assertEqual(str(rx1["paid_amt"]), "12.50")
        self.assertIn("paid_amt:proposal waiting", rx1["derpy_status"] or "")

    def loaded(self):
        src = self.csv_source()
        mpath, _ = self.bring(src, approvals=[("fills", {}),
                                              ("fills.drug_class", {"type": "code", "allowed": "statin|ssri"}),
                                              ("fills.paid_amt", {"meaning": "Amount the plan paid (USD)"})])
        later = self.csv_source(FILLS.replace("RX2,M2,ssri,2026-01-03,7.25,90", "RX2,M2,ssri,2026-01-03,8.00,90") +
                                "RX6,M4,GLP-1 agonist,2026-03-04,40.00,30\n")
        bring_in.load(later, mpath, self.store_path, "2026-12-02T00:00:00Z")
        return mpath

    def roundtrip(self, target):
        self.loaded()
        r = send_out.send(self.store_path, target, shape="both", out=os.path.join(self.tmp, "r"))
        self.assertEqual(r["result"], "pass")
        self.assertTrue(all(t["read_back_matches"] for t in r["tables"]), r["tables"])
        return r

    def test_csv_with_csvw(self):
        r = self.roundtrip("csv:" + os.path.join(self.tmp, "csv"))
        meta = json.load(open(os.path.join(self.tmp, "csv", "fills.csv-metadata.json")))
        cols = {c["name"]: c for c in meta["tableSchema"]["columns"]}
        self.assertEqual(cols["paid_amt"]["dc:description"], "Amount the plan paid (USD)")
        self.assertEqual(meta["tableSchema"]["primaryKey"], "id")
        self.assertIn("fills.csv", r["files"])

    def test_jsonl(self):
        self.roundtrip("jsonl:" + os.path.join(self.tmp, "jl"))

    def test_whole_export_skips_store_metadata(self):
        # All 12 combinations (sqlite, singer x wide, both, tall x aaa, fills) complete cleanly,
        # skip derpy_dictionary and derpy_tall without staging/admitting, and load only business kinds.
        for fmt in ("sqlite", "singer"):
            for shape in ("wide", "both", "tall"):
                for table in ("aaa", "fills"):
                    with self.subTest(fmt=fmt, shape=shape, table=table):
                        sub = os.path.join(self.tmp, "meta_%s_%s_%s" % (fmt, shape, table))
                        os.makedirs(sub)
                        self.store_path = os.path.join(sub, "src.db")
                        src_csv = self.csv_source(name=table + ".csv")
                        self.bring(src_csv, approvals=[(table, {})], out=os.path.join(sub, "seed"))
                        target = ("sqlite:///" + os.path.join(sub, "out.db") if fmt == "sqlite"
                                  else "singer:" + os.path.join(sub, "out.singer.jsonl"))
                        rep = send_out.send(self.store_path, target, shape=shape, out=os.path.join(sub, "sent"))
                        self.assertEqual(rep["result"], "pass")
                        self.store_path = os.path.join(sub, "fresh.db")
                        names = [s.name for s in readers.open_source(target)[1]]
                        path, receipts = self.bring(target, approvals=[(table, {})] if table in names else [],
                                                    out=os.path.join(sub, "fresh"))
                        by_name = {r["stream"]: r for r in receipts}
                        if shape == "tall":
                            self.assertEqual(bring_in._store_kinds(ioc.open_store(self.store_path)), {})
                        else:
                            self.assertGreater(by_name[table]["admitted"], 0)
                            self.assertEqual(sorted(bring_in._store_kinds(ioc.open_store(self.store_path))), [table])
                        for own in bring_in.OWN_TABLES:
                            if own in by_name:
                                rec = by_name[own]
                                self.assertEqual((rec["batch"], rec["tall_rows_staged"], rec["admitted"], rec["held"]),
                                                 (None, 0, 0, 0))
                                self.assertTrue(rec["left_out"])
                        # Tampering a skipped metadata column into a value column still refuses on reserved kind,
                        # and whole-source load leaves zero business rows behind even when 'aaa' precedes metadata.
                        if fmt == "sqlite" and shape == "both" and table == "aaa":
                            mapping = ioc.read_mapping(path)
                            for s in readers.open_source(target)[1]:
                                if s.name in bring_in.OWN_TABLES:
                                    row = mapping[(s.name, s.columns[0]["name"])]
                                    row.update(role="value", attr="amount", type="text")
                                    with self.assertRaisesRegex(ioc.IORefused, "reserved"):
                                        bring_in.load_stream(ioc.open_store(self.store_path), s, mapping, "sqlite")
                            tampered_mp = os.path.join(sub, "tampered.csv")
                            ioc.append_mapping(tampered_mp, list(mapping.values()))
                            clean_sp = os.path.join(sub, "clean.db")
                            with self.assertRaisesRegex(ioc.IORefused, "reserved"):
                                bring_in.load(target, tampered_mp, clean_sp)
                            self.assertEqual(bring_in._store_kinds(ioc.open_store(clean_sp)), {})
                            self.assertEqual(bring_in.read_deliveries(tampered_mp), [])
                            # Empty-column metadata stream must also refuse (never silently skip empty schema).
                            with self.assertRaisesRegex(ioc.IORefused, "reserved"):
                                bring_in.load_stream(ioc.open_store(clean_sp),
                                                     ioc.Stream("derpy_dictionary", [], []), {}, "sqlite")

    def test_sqlite_meanings_come_back_through_t1(self):
        db = os.path.join(self.tmp, "out.db")
        self.roundtrip("sqlite:///" + db)
        import dbconnect as dbc
        cat = dbc.catalog(dbc.connect("sqlite:///" + db))
        fills = [t for t in cat["tables"] if t["name"] == "fills"][0]
        self.assertEqual({c["name"]: c["comment"] for c in fills["columns"]}["paid_amt"], "Amount the plan paid (USD)")

    def test_singer(self):
        self.roundtrip("singer:" + os.path.join(self.tmp, "o.singer.jsonl"))

    @unittest.skipUnless(have("pyarrow"), "needs pyarrow")
    def test_parquet_and_arrow_carry_meanings(self):
        self.roundtrip("parquet:" + os.path.join(self.tmp, "pq"))
        import pyarrow.parquet as pq
        f = pq.read_schema(os.path.join(self.tmp, "pq", "fills.parquet")).field("paid_amt")
        self.assertEqual(f.metadata[b"derpybase.meaning"].decode(), "Amount the plan paid (USD)")
        shutil.rmtree(os.path.join(self.tmp, "r"))
        os.remove(self.store_path)
        self.roundtrip("arrow:" + os.path.join(self.tmp, "arrow"))

    @unittest.skipUnless(have("openpyxl"), "needs openpyxl")
    def test_excel(self):
        self.roundtrip("xlsx:" + os.path.join(self.tmp, "x", "d.xlsx"))

    def test_every_file_format_reads_back_with_nothing_to_approve(self):
        self.loaded()
        targets = [("csv", "csv:" + os.path.join(self.tmp, "x_csv"), os.path.join(self.tmp, "x_csv")),
                   ("jsonl", "jsonl:" + os.path.join(self.tmp, "x_jl"), os.path.join(self.tmp, "x_jl")),
                   ("sqlite", "sqlite:///" + os.path.join(self.tmp, "x.db"), "sqlite:///" + os.path.join(self.tmp, "x.db")),
                   ("singer", "singer:" + os.path.join(self.tmp, "x.singer.jsonl"), "singer:" + os.path.join(self.tmp, "x.singer.jsonl"))]
        if have("openpyxl"):
            targets.append(("xlsx", "xlsx:" + os.path.join(self.tmp, "x.xlsx"), os.path.join(self.tmp, "x.xlsx")))
        if have("pyarrow"):
            targets.append(("parquet", "parquet:" + os.path.join(self.tmp, "x_pq"), os.path.join(self.tmp, "x_pq")))
        conn = ioc.open_store(self.store_path)
        for name, target, source in targets:
            send_out.send(self.store_path, target, shape="both", out=os.path.join(self.tmp, "r_" + name))
            _u, streams = readers.open_source(source)
            rows = bring_in.plan(streams, conn)
            self.assertEqual(["%s.%s" % (r["stream"], r["column"]) for r in rows if r["status"] != "approved"], [], name)

    @unittest.skipUnless(have("pyarrow"), "needs pyarrow")
    def test_our_own_export_reads_back_with_nothing_to_approve(self):
        self.loaded()
        out = os.path.join(self.tmp, "pq")
        send_out.send(self.store_path, "parquet:" + out)
        _u, streams = readers.open_source(os.path.join(out, "fills.parquet"))
        rows = bring_in.plan(streams, ioc.open_store(self.store_path))
        self.assertEqual([r["column"] for r in rows if r["status"] != "approved"], [])
        self.assertEqual({r["column"]: r["role"] for r in rows}["derpy_status"], "skip")
        n = self.count()
        mpath = os.path.join(self.tmp, "back.csv")
        ioc.append_mapping(mpath, rows)
        rec = bring_in.load(os.path.join(out, "fills.parquet"), mpath, self.store_path, "2026-12-03T00:00:00Z")[0]
        self.assertEqual(rec["kind"], "fills")
        self.assertEqual(self.count(), n + rec["admitted"])
        conn = ioc.open_store(self.store_path)
        self.assertEqual(conn.execute("SELECT count(*) FROM store WHERE entity LIKE 'term:%' AND superseded_at IS NOT NULL").fetchone()[0], 0)

    def test_held_value_is_flagged_never_silent(self):
        self.loaded()
        wide = {t.name: t for t in send_out.wide_tables(ioc.open_store(self.store_path))}
        rx6 = [r for r in wide["fills"].rows if r["id"] == "RX6"][0]
        self.assertIsNone(rx6["drug_class"])
        self.assertIn("drug_class:held HOLD-UNKNOWN-CODE", rx6["derpy_status"])
        tall = send_out.tall_table(ioc.open_store(self.store_path))
        self.assertTrue(any(r["approval"] == "held" and r["value"] == "GLP-1 agonist" for r in tall.rows))
        with self.assertRaises(ioc.IORefused) as e:
            send_out.send(self.store_path, "csv:" + os.path.join(self.tmp, "ao"), approved_only=True)
        self.assertIn("RX6", str(e.exception))

    def test_as_of_writes_what_the_store_believed_then(self):
        self.loaded()
        conn = ioc.open_store(self.store_path)
        then = {r["id"]: r for r in send_out.wide_tables(conn, as_of="2026-12-01T12:00:00Z")[0].rows}
        now = {r["id"]: r for r in send_out.wide_tables(conn)[0].rows}
        self.assertEqual((then["RX2"]["paid_amt"], now["RX2"]["paid_amt"]), (decimal.Decimal("7.25"), decimal.Decimal("8.00")))
        self.assertNotIn("RX6", then)

    def test_tall_holds_every_store_row_with_both_clocks(self):
        self.loaded()
        conn = ioc.open_store(self.store_path)
        tall = send_out.tall_table(conn)
        n_store = conn.execute("SELECT count(*) FROM store").fetchone()[0]
        n_holds = conn.execute("SELECT count(*) FROM holds WHERE released_at IS NULL").fetchone()[0]
        self.assertEqual(len(tall.rows), n_store + n_holds)
        superseded = [r for r in tall.rows if r["superseded_at"]]
        self.assertTrue(superseded and all(r["learned_at"] for r in superseded))

    def test_a_tampered_file_fails_the_read_back(self):
        self.loaded()
        out = os.path.join(self.tmp, "csv")
        send_out.send(self.store_path, "csv:" + out)
        p = os.path.join(out, "fills.csv")
        rows = list(csv.reader(open(p)))
        i = rows[0].index("paid_amt")
        rows[1][i] = "999.99"
        with open(p, "w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        conn = ioc.open_store(self.store_path)
        tables = send_out.select(conn)
        got = send_out.readback(tables, out, "csv")
        self.assertFalse(send_out.same(send_out.checks(tables[0]), got[tables[0].name]))

    def test_a_blanked_cell_fails_the_read_back(self):
        self.loaded()
        out = os.path.join(self.tmp, "csv")
        send_out.send(self.store_path, "csv:" + out)
        p = os.path.join(out, "fills.csv")
        rows = list(csv.reader(open(p)))
        rows[1][rows[0].index("member_id")] = ""
        with open(p, "w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        tables = send_out.select(ioc.open_store(self.store_path))
        self.assertFalse(send_out.same(send_out.checks(tables[0]), send_out.readback(tables, out, "csv")[tables[0].name]))

    def test_a_mismatch_fails_the_run(self):
        self.loaded()
        real = send_out.readback

        def lying(tables, target, kind):
            got = real(tables, target, kind)
            got[tables[0].name]["rows"] += 1
            return got
        send_out.readback = lying
        try:
            with self.assertRaises(ioc.IORefused):
                send_out.send(self.store_path, "csv:" + os.path.join(self.tmp, "m"))
        finally:
            send_out.readback = real
        self.assertEqual(json.load(open(os.path.join(self.tmp, "m", "receipt.json")))["result"], "fail")

    def test_unknown_target_and_empty_store_are_refused(self):
        with self.assertRaises(ioc.IORefused):
            send_out.target_kind("ftp://somewhere")
        with self.assertRaises(ioc.IORefused):
            send_out.select(ioc.open_store(self.store_path), "wide")

    def test_a_file_that_isnt_a_store_is_refused(self):
        p = os.path.join(self.tmp, "other.db")
        sqlite3.connect(p).execute("CREATE TABLE x (a)")
        with self.assertRaises(ioc.IORefused):
            ioc.open_store(p)



# ------------------------------------------------------------------------------------------------ review fixes

BIG = ("fill_id,paid_amt\nRX1,12345678901234567890.123456789\nRX2,0.000000000000000001\nRX3,0.1\n"
       "RX4,-7.25\nRX5,1000000\n")


class Exactness(Base):
    """Decimals, names, keys and passwords: each check from the code review has a known-bad input here."""

    def test_decimals_travel_exactly_in_every_format(self):
        self.bring(self.csv_source(BIG))
        want = {"RX1": "12345678901234567890.123456789", "RX2": "0.000000000000000001", "RX3": "0.1", "RX4": "-7.25", "RX5": "1000000"}
        targets = {"csv": "csv:" + os.path.join(self.tmp, "c"), "jsonl": "jsonl:" + os.path.join(self.tmp, "j"),
                   "sqlite": "sqlite:///" + os.path.join(self.tmp, "o.db"), "singer": "singer:" + os.path.join(self.tmp, "s.singer.jsonl")}
        if have("pyarrow"):
            targets["parquet"] = "parquet:" + os.path.join(self.tmp, "p")
        if have("openpyxl"):
            targets["xlsx"] = "xlsx:" + os.path.join(self.tmp, "o.xlsx")
        for name, target in targets.items():
            r = send_out.send(self.store_path, target, out=os.path.join(self.tmp, "r-" + name))
            self.assertEqual(r["result"], "pass", name)
            src = {"csv": os.path.join(self.tmp, "c", "fills.csv"), "jsonl": os.path.join(self.tmp, "j", "fills.jsonl"),
                   "parquet": os.path.join(self.tmp, "p", "fills.parquet")}.get(name, target.split(":", 1)[1].lstrip("/") if name != "sqlite" else target)
            if name == "singer":
                src = target
            if name == "xlsx":
                src = target.split(":", 1)[1]
            _u, streams = readers.open_source(src)
            fills = [x for x in streams if x.name == "fills"][0]
            decimal_values = {r["id"]: decimal.Decimal(str(r["paid_amt"])) for r in fills.rows}
            self.assertEqual(decimal_values, {kk: decimal.Decimal(v) for kk, v in want.items()}, name)
        if have("dlt") and have("duckdb"):     # the read-back digest inside send() compares every value
            r = send_out.send(self.store_path, "dlt:duckdb?file=%s&dataset=exact" % os.path.join(self.tmp, "e.duckdb"),
                              out=os.path.join(self.tmp, "r-dlt"))
            self.assertEqual(r["result"], "pass")

    def test_an_export_keeps_the_source_order_and_a_content_id_goes_last(self):
        """Known-bad: alphabetical columns, hash-ordered rows, a hash id as the first column."""
        src = self.csv_source("name,zone,age\nZed,north,40\nAmy,south,31\nMia,east,25\n", "members.csv")
        self.bring(src, approvals=[("members", {})])
        out = os.path.join(self.tmp, "o")
        send_out.send(self.store_path, "csv:" + out)
        rows = list(csv.reader(open(os.path.join(out, "members.csv"))))
        self.assertEqual(rows[0], ["name", "zone", "age", "derpy_record_id", "derpy_status"])
        self.assertEqual([r[0] for r in rows[1:]], ["Zed", "Amy", "Mia"])
        # read back in, the content id is the key, so the records rejoin themselves and nothing new is admitted
        before = self.count()
        _m, rec = self.bring(os.path.join(out, "members.csv"), approvals=[], out="again")
        self.assertEqual((rec[0]["keyed_by"], self.count()), (["derpy_record_id"], before))

    def test_a_keyed_export_leads_with_the_key_in_source_row_order(self):
        src = self.csv_source("fill_id,paid_amt,drug_class\nRX9,1.00,statin\nRX2,2.00,ssri\nRX5,3.00,statin\nRX1,4.00,ssri\n")
        self.bring(src)
        rows = send_out.select(ioc.open_store(self.store_path))[0]
        self.assertEqual(rows.names, ["id", "paid_amt", "drug_class", "derpy_status"])
        self.assertEqual([r["id"] for r in rows.rows], ["RX9", "RX2", "RX5", "RX1"])

    @unittest.skipUnless(have("openpyxl"), "needs openpyxl")
    def test_excel_to_a_folder_is_named_after_what_is_in_it(self):
        self.bring(self.csv_source("name,zone\nZed,north\nAmy,south\n", "members.csv"), approvals=[("members", {})])
        r = send_out.send(self.store_path, "xlsx:" + os.path.join(self.tmp, "x") + os.sep, out=os.path.join(self.tmp, "r"))
        self.assertEqual(list(r["files"]), ["members.xlsx"])

    def test_a_decimal_wider_than_38_digits_is_refused_not_rounded(self):
        with self.assertRaises(ioc.IORefused):
            send_out.decimal_shape([decimal.Decimal("1" * 30 + "." + "1" * 9)])
        self.assertEqual(send_out.decimal_shape([decimal.Decimal("123.45"), decimal.Decimal("0.001")]), (6, 3))

    def test_jsonl_numbers_stay_exact(self):
        p = write(os.path.join(self.tmp, "src", "a.jsonl"), '{"id": "A", "amt": 0.1000000000000000055511}\n')
        self.assertEqual(readers.read_jsonl(p).rows[0]["amt"], "0.1000000000000000055511")

    def test_same_sums_different_values_fail_the_read_back(self):
        t = send_out.Table("x", [("id", "string"), ("amt", "decimal")],
                           [{"id": "a", "amt": decimal.Decimal("10")}, {"id": "b", "amt": decimal.Decimal("20")}])
        swapped = [{"id": "a", "amt": "15"}, {"id": "b", "amt": "15"}]
        self.assertFalse(send_out.same(send_out.checks(t), send_out.checks_from_rows(t, swapped)))
        self.assertTrue(send_out.same(send_out.checks(t), send_out.checks_from_rows(t, [{"id": "a", "amt": 10.0}, {"id": "b", "amt": "20.000"}])))
        # Per-column digest mismatch must also fail same() even if row_digest matches
        base = send_out.checks(t)
        self.assertFalse(send_out.same(base, dict(base, digest=dict(base["digest"], amt="0" * 16))))

    def test_cross_row_swap_fails_read_back_while_reordering_passes(self):
        """B35 file-replay bug: swapping units across revisions preserves per-column sums & digests
        but alters the invoice total; whole-row multiset hashing must catch every swap while allowing
        row reordering and preserving duplicate counts."""
        P, M = 2**53, 2**63 - 1
        cols = [("order", "int64"), ("receipt", "int64"), ("revision", "int64"), ("units", "int64")]
        rows = [
            {"order": 1, "receipt": 1, "revision": P, "units": 3},
            {"order": 1, "receipt": 1, "revision": P + 1, "units": 8},
        ]
        t = send_out.Table("events", cols, rows)
        expected = send_out.checks(t)
        for fmt, writer in (("csv", send_out.write_csv), ("jsonl", send_out.write_jsonl)):
            folder = os.path.join(self.tmp, "swap_" + fmt)
            path = writer([t], folder)[0]
            _u, streams = readers.open_source(path)
            raw = streams[0].rows
            self.assertTrue(send_out.same(expected, send_out.checks_from_rows(t, raw)), fmt)
            self.assertTrue(send_out.same(expected, send_out.checks_from_rows(t, list(reversed(raw)))), fmt)
            # Swap units between the two revisions: per-column digests and sums match, whole-row digest catches it
            swapped = [dict(r, units=s["units"]) for r, s in zip(raw, reversed(raw))]
            got_swapped = send_out.checks_from_rows(t, swapped)
            self.assertEqual(expected["digest"], got_swapped["digest"], fmt)
            self.assertEqual(expected["sums"], got_swapped["sums"], fmt)
            self.assertFalse(send_out.same(expected, got_swapped), fmt)
        # Duplicate row multiplicities are preserved (2x A + 1x B != 1x A + 2x B)
        dup_a = send_out.Table("dups", cols, [rows[0], rows[0], rows[1]])
        dup_b = send_out.Table("dups", cols, [rows[0], rows[1], rows[1]])
        self.assertFalse(send_out.same(send_out.checks(dup_a), send_out.checks(dup_b)))
        self.assertTrue(send_out.same(send_out.checks(dup_a), send_out.checks_from_rows(dup_a, [rows[1], rows[0], rows[0]])))
        # Text cells containing newlines cannot collide across columns
        nl_a = send_out.Table("nl", [("a", "string"), ("b", "string")], [{"a": "x\ny", "b": "z"}])
        nl_b = send_out.Table("nl", [("a", "string"), ("b", "string")], [{"a": "x", "b": "y\nz"}])
        self.assertFalse(send_out.same(send_out.checks(nl_a), send_out.checks(nl_b)))
        # Bounded-batch verification matches whole-table checks regardless of batch split or order
        offset_rows = [
            {"order": 1, "receipt": 1, "revision": 1, "units": M},
            {"order": 1, "receipt": 2, "revision": 1, "units": -M},
            {"order": 1, "receipt": P, "revision": 1, "units": 4},
            {"order": 1, "receipt": P + 1, "revision": 1, "units": 7},
        ]
        t_off = send_out.Table("off", cols, offset_rows)
        batched = send_out.checks_batches(cols, [offset_rows[2:], [offset_rows[1]], [offset_rows[0]]])
        self.assertTrue(send_out.same(send_out.checks(t_off), batched))
        self.assertEqual(batched["sums"]["units"], "11")

    def test_public_typed_reader_adapter_exactness_and_holds(self):
        """Public typed reader adapter converts declared/inferred types without float intermediates
        and retains invalid values with structured hold reasons."""
        P, M = 2**53, 2**63 - 1
        cols = [("order", "int64"), ("receipt", "int64"), ("revision", "int64"), ("units", "int64")]
        data = [
            {"order": 1, "receipt": P, "revision": P, "units": M},
            {"order": 1, "receipt": P + 1, "revision": P + 1, "units": -M},
        ]
        t = send_out.Table("events", cols, data)
        for fmt, writer in (("csv", send_out.write_csv), ("jsonl", send_out.write_jsonl)):
            folder = os.path.join(self.tmp, "typed_" + fmt)
            path = writer([t], folder)[0]
            _u, streams, holds = readers.open_typed(path)
            self.assertEqual(holds, [], fmt)
            got = streams[0].rows
            self.assertEqual(got, data, fmt)
            self.assertTrue(all(type(r[c]) is int for r in got for c, _ in cols), fmt)
            # Distinct adjacent int64 values past 2**53 must never collapse through float
            self.assertNotEqual(got[0]["receipt"], got[1]["receipt"], fmt)
        # Invalid values are held with reasons and retained verbatim (no silent coercion or float fallback)
        bad_rows = [
            {"n": "1.0", "amt": "12.50", "when": "2024-02-30", "ts": "2024-02-30T12:00:00Z", "ok": "true", "note": "ok"},
            {"n": "1e3", "amt": "NaN", "when": "2024-01-01T00:00:00", "ts": "2024-01-01T09:30:00Z", "ok": "yes", "note": ""},
            {"n": "١٢٣", "amt": 1.5, "when": dt.datetime(2024, 1, 1), "ts": None, "ok": "false", "note": None},
            {"n": True, "amt": True, "when": "2024-02-29", "ts": "2024-02-29T00:00:00+00:00", "ok": True, "note": "leap"},
            {"n": 1.0, "amt": "1_000", "when": "2024-03-01", "ts": "bad-ts", "ok": 1, "note": "x"},
        ]
        types = {"n": "int64", "amt": "decimal", "when": "date", "ts": "datetime", "ok": "boolean", "note": "string"}
        out, holds = readers.typed_rows(bad_rows, types=types)
        # Valid conversions succeeded with exact types
        self.assertEqual(out[0]["amt"], decimal.Decimal("12.50"))
        self.assertIs(out[0]["ok"], True)
        self.assertEqual(out[1]["ts"], dt.datetime(2024, 1, 1, 9, 30, tzinfo=dt.timezone.utc))
        self.assertIsNone(out[1]["note"])
        self.assertIs(out[2]["ok"], False)
        self.assertEqual(out[3]["when"], dt.date(2024, 2, 29))
        self.assertIs(out[3]["ok"], True)
        self.assertEqual(out[4]["when"], dt.date(2024, 3, 1))
        # Every invalid cell was retained verbatim and reported with a non-empty reason
        by_cell = {(h["row"], h["column"]): h for h in holds}
        expected_bad = {
            (0, "n"): "1.0", (0, "when"): "2024-02-30", (0, "ts"): "2024-02-30T12:00:00Z",
            (1, "n"): "1e3", (1, "amt"): "NaN", (1, "when"): "2024-01-01T00:00:00", (1, "ok"): "yes",
            (2, "n"): "١٢٣", (2, "amt"): 1.5, (2, "when"): dt.datetime(2024, 1, 1),
            (3, "n"): True, (3, "amt"): True,
            (4, "n"): 1.0, (4, "amt"): "1_000", (4, "ts"): "bad-ts", (4, "ok"): 1,
        }
        self.assertEqual(set(by_cell), set(expected_bad))
        for (row_i, col), raw in expected_bad.items():
            self.assertEqual(out[row_i][col], raw)
            self.assertEqual(by_cell[(row_i, col)]["value"], raw)
            self.assertTrue(by_cell[(row_i, col)]["reason"])
        self.assertIn("float", by_cell[(4, "n")]["reason"])
        self.assertIn("float", by_cell[(2, "amt")]["reason"])
        # Unknown interchange type is held rather than silently passed through
        val, reason = readers.typed_value("42", "made_up_type")
        self.assertEqual(val, "42")
        self.assertIn("unknown", reason)

    def test_jsonl_numeric_spelling_and_int64_bounds_and_oversized_tokens(self):
        """Bare JSONL 1.0/1e0 keep source spelling through int64 validation; signed int64 bounds and
        >4300-digit tokens hold without raising or dropping adjacent rows."""
        # 1. CSVW sidecar int64 spelling parity between CSV and JSONL (bare and quoted)
        for fmt, writer in (("csv", send_out.write_csv), ("jsonl", send_out.write_jsonl)):
            folder = os.path.join(self.tmp, "spell_" + fmt)
            t = send_out.Table("events", [("units", "int64")], [{"units": 1}])
            path = writer([t], folder)[0]
            orig = open(path, encoding="utf-8").read()
            lits = [("1", True), ("1.0", False), ("1e0", False), ("1.5", False)]
            if fmt == "jsonl":
                lits += [('"1.0"', False), ('"1e0"', False)]
            for lit, should_pass in lits:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(orig.replace("1", lit))
                _u, streams, holds = readers.open_typed(path)
                if should_pass:
                    self.assertEqual(holds, [], (fmt, lit))
                    self.assertEqual(streams[0].rows[0]["units"], 1, (fmt, lit))
                else:
                    self.assertEqual(len(holds), 1, (fmt, lit))
                    expected_raw = lit.strip('"')
                    self.assertEqual(streams[0].rows[0]["units"], expected_raw, (fmt, lit))
                    self.assertEqual(holds[0]["value"], expected_raw, (fmt, lit))
        # 2. Standalone files with explicit int64 override: bounds + 4500-digit tokens never crash batch
        before_limit = sys.get_int_max_str_digits() if hasattr(sys, "get_int_max_str_digits") else None
        big_4500 = "9" * 4500
        lead_zero_4500 = "0" * 4500 + "1"
        cases = [
            ("8", 8, 0),
            (str(ioc.INT64_MAX), ioc.INT64_MAX, 0),
            (str(ioc.INT64_MIN), ioc.INT64_MIN, 0),
            ("8.0", "8.0", 1),
            ("8e0", "8e0", 1),
            ("8.5", "8.5", 1),
            ("9223372036854775808", "9223372036854775808", 1),
            ("-9223372036854775809", "-9223372036854775809", 1),
            (big_4500, big_4500, 1),
            ("-" + big_4500, "-" + big_4500, 1),
            (lead_zero_4500, lead_zero_4500, 1),
        ]
        for fmt in ("csv", "jsonl"):
            for i, (tok, expected_val, expected_holds) in enumerate(cases):
                if fmt == "jsonl" and tok == lead_zero_4500:
                    tok_wire = json.dumps(tok)   # JSON forbids leading zeros on bare numbers
                else:
                    tok_wire = tok
                p = os.path.join(self.tmp, "int64_%s_%d.%s" % (fmt, i, fmt))
                body = ("units\n3\n%s\n4\n" % tok_wire) if fmt == "csv" else (
                    '{"units":3}\n{"units":%s}\n{"units":4}\n' % tok_wire)
                write(p, body)
                _u, streams, holds = readers.open_typed(p, types={"units": "int64"})
                rows = streams[0].rows
                self.assertEqual(rows[0]["units"], 3, (fmt, i))
                self.assertEqual(rows[2]["units"], 4, (fmt, i))
                self.assertEqual(rows[1]["units"], expected_val, (fmt, i))
                self.assertEqual(len(holds), expected_holds, (fmt, i))
        # Direct typed_value bounds on Python int and large Decimal
        self.assertEqual(readers.typed_value(ioc.INT64_MAX + 1, "int64")[0], ioc.INT64_MAX + 1)
        self.assertIsNotNone(readers.typed_value(ioc.INT64_MAX + 1, "int64")[1])
        self.assertIsNotNone(readers.typed_value(decimal.Decimal("1E+5000"), "int64")[1])
        if before_limit is not None:
            self.assertEqual(sys.get_int_max_str_digits(), before_limit)

    def test_jsonl_duplicate_keys_refused_in_all_paths(self):
        """Duplicate JSON object keys (both orders, equal repeats, escaped keys, nested) are refused
        with line and field name in read_jsonl and streaming _messages (Singer/Airbyte)."""
        clean = write(os.path.join(self.tmp, "scan_clean.jsonl"), '{"bin":"01","sku":"001","qty":7}\n')
        _u, streams, holds = readers.open_typed(clean, {"bin": "string", "sku": "string", "qty": "int64"})
        self.assertEqual(holds, [])
        self.assertEqual(streams[0].rows, [{"bin": "01", "sku": "001", "qty": 7}])
        bad_lines = [
            ("dup_first", '{"qty":2,"bin":"01","sku":"001","qty":7}\n', "qty"),
            ("dup_last", '{"bin":"01","sku":"001","qty":7,"qty":2}\n', "qty"),
            ("dup_same", '{"qty":7,"bin":"01","sku":"001","qty":7}\n', "qty"),
            ("dup_escaped", '{"\\u0071ty":2,"bin":"01","sku":"001","qty":7}\n', "qty"),
            ("dup_nested", '{"bin":"01","nested":{"a":1,"a":2}}\n', "a"),
        ]
        for label, line, field in bad_lines:
            p = write(os.path.join(self.tmp, label + ".jsonl"), '{"bin":"01","sku":"001","qty":5}\n' + line)
            with self.assertRaises(ioc.IORefused) as ctx:
                readers.open_typed(p, {"bin": "string", "sku": "string", "qty": "int64"})
            self.assertIn("line 2", str(ctx.exception), label)
            self.assertIn(field, str(ctx.exception), label)
        # Streaming _messages path: Singer and Airbyte
        sg = write(os.path.join(self.tmp, "dup.singer.jsonl"),
                   '{"type":"SCHEMA","stream":"s","schema":{"type":"object","properties":{}},"key_properties":[]}\n'
                   '{"type":"RECORD","stream":"s","record":{"\\u0071ty":2,"qty":7}}\n')
        with self.assertRaises(ioc.IORefused) as ctx:
            readers.open_typed("singer:" + sg)
        self.assertIn("line 2", str(ctx.exception))
        self.assertIn("qty", str(ctx.exception))
        ab = write(os.path.join(self.tmp, "dup.airbyte.jsonl"),
                   '{"type":"RECORD","record":{"stream":"s","data":{"qty":7,"qty":2},"emitted_at":0}}\n')
        with self.assertRaises(ioc.IORefused) as ctx:
            readers.open_typed("airbyte:" + ab)
        self.assertIn("line 1", str(ctx.exception))
        self.assertIn("qty", str(ctx.exception))

    def test_flattening_path_collisions_refused_across_protocols_and_schemas(self):
        """Distinct source paths that flatten to the same column name are refused in any member order
        across JSONL, Singer, Airbyte, and declared schemas, while non-colliding mixed paths pass."""
        types = {"route__from": "string", "route__to": "string"}
        # Unambiguous controls including mixed nested + literal coexist cleanly
        controls = [
            {"route__from": "A", "route__to": "B"},
            {"route": {"from": "A", "to": "B"}},
            {"route": {"from": "A"}, "route__to": "B"},
            {"route__to": "B", "route": {"from": "A"}},
        ]
        for feed in ("jsonl", "singer", "airbyte"):
            for idx, obj in enumerate(controls):
                p = os.path.join(self.tmp, "ctl_%s_%d.jsonl" % (feed, idx))
                if feed == "jsonl":
                    write(p, json.dumps(obj) + "\n")
                    spec = p
                elif feed == "singer":
                    write(p, json.dumps({"type": "SCHEMA", "stream": "moves", "schema": {"type": "object", "properties": {}}, "key_properties": []}) + "\n"
                             + json.dumps({"type": "RECORD", "stream": "moves", "record": obj}) + "\n")
                    spec = "singer:" + p
                else:
                    write(p, json.dumps({"type": "RECORD", "record": {"stream": "moves", "data": obj, "emitted_at": 0}}) + "\n")
                    spec = "airbyte:" + p
                _u, streams, holds = readers.open_typed(spec, types)
                self.assertEqual(holds, [], (feed, idx))
                self.assertEqual(streams[0].rows[0], {"route__from": "A", "route__to": "B"}, (feed, idx))
        # Colliding variants (including equal values, reversed order, and deep nesting) refused in every feed
        collisions = [
            ("same", {"route": {"from": "A", "to": "B"}, "route__to": "B"}, "route__to", "route.to"),
            ("same_rev", {"route__to": "B", "route": {"from": "A", "to": "B"}}, "route__to", "route.to"),
            ("conflict", {"route": {"from": "A", "to": "B"}, "route__from": "B", "route__to": "A"}, "route__from", "route.from"),
            ("deep", {"a": {"b__c": 1}, "a__b": {"c": 2}}, "a__b__c", "a.b__c"),
        ]
        for feed in ("jsonl", "singer", "airbyte"):
            for label, obj, col, nested_path in collisions:
                p = os.path.join(self.tmp, "col_%s_%s.jsonl" % (feed, label))
                if feed == "jsonl":
                    write(p, json.dumps(obj) + "\n")
                    spec = p
                elif feed == "singer":
                    write(p, json.dumps({"type": "SCHEMA", "stream": "moves", "schema": {"type": "object", "properties": {}}, "key_properties": []}) + "\n"
                             + json.dumps({"type": "RECORD", "stream": "moves", "record": obj}) + "\n")
                    spec = "singer:" + p
                else:
                    write(p, json.dumps({"type": "RECORD", "record": {"stream": "moves", "data": obj, "emitted_at": 0}}) + "\n")
                    spec = "airbyte:" + p
                with self.assertRaises(ioc.IORefused) as ctx:
                    readers.open_typed(spec, types)
                msg = str(ctx.exception)
                self.assertIn(col, msg, (feed, label))
                self.assertIn(nested_path, msg, (feed, label))
                self.assertIn("line", msg, (feed, label))
        # Schema flattening collisions in _flat_props (Singer SCHEMA and Airbyte CATALOG)
        bad_props = {
            "route": {"type": "object", "properties": {"from": {"type": "string"}, "to": {"type": "string"}}},
            "route__from": {"type": "string"},
        }
        sg_sch = write(os.path.join(self.tmp, "bad_sch.singer.jsonl"),
                       json.dumps({"type": "SCHEMA", "stream": "moves", "schema": {"type": "object", "properties": bad_props}, "key_properties": []}) + "\n"
                       + json.dumps({"type": "RECORD", "stream": "moves", "record": {"route__from": "A"}}) + "\n")
        with self.assertRaises(ioc.IORefused) as ctx:
            readers.read_singer(sg_sch)
        self.assertIn("route__from", str(ctx.exception))
        self.assertIn("route.from", str(ctx.exception))
        ab_cat = write(os.path.join(self.tmp, "bad_cat.json"),
                       json.dumps({"streams": [{"name": "moves", "json_schema": {"properties": dict(reversed(list(bad_props.items())))}}]}))
        ab_rec = write(os.path.join(self.tmp, "bad_cat_rec.jsonl"),
                       json.dumps({"type": "RECORD", "record": {"stream": "moves", "data": {"route__from": "A"}, "emitted_at": 0}}) + "\n")
        with self.assertRaises(ioc.IORefused) as ctx:
            readers.read_airbyte("%s?catalog=%s" % (ab_rec, ab_cat))
        self.assertIn("route__from", str(ctx.exception))
        self.assertIn("route.from", str(ctx.exception))
        # Mixed schema control succeeds
        mixed_props = {"route": {"type": "object", "properties": {"from": {"type": "string"}}}, "route__to": {"type": "string"}}
        self.assertEqual(set(readers._flat_props(mixed_props)), {"route__from", "route__to"})

    def test_csv_lone_cr_quoting_delimiter_detection_and_empty_text_policy(self):
        """CSV writer quotes lone CR so rows never split on replay; reader honors CSVW dialect and
        header/row width consistency over naive tab counts; opt-in keep_empty_text preserves '' vs None."""
        cols = [("rank", "int64"), ("ticket", "string")]
        fixtures = [
            ("digits", ["0012", "12", "012"]),
            ("literals", ["null", "None", "NA"]),
            ("spaces", [" A", "A", "A "]),
            ("unicode", ["\u00e9", "e\u0301", "\u6771\u4eac"]),
            ("quoted", ["a,b", 'a"b', "a\nb"]),
            ("tabs", ["a\tb\tc", "d\te\tf", "g\th\ti"]),
            ("CR", ["a\rb", "c", "d"]),
            ("CR-number", ["a\r4", "c", "d"]),
            ("CRLF", ["a\r\nb", "c", "d"]),
        ]
        for fmt, writer in (("csv", send_out.write_csv), ("jsonl", send_out.write_jsonl)):
            for case, ids in fixtures:
                rows = [{"rank": r, "ticket": tok} for r, tok in zip((3, 1, 2), ids)]
                t = send_out.Table("queue", cols, rows)
                folder = os.path.join(self.tmp, "tick_%s_%s" % (fmt, case))
                path = writer([t], folder)[0]
                _u, streams, holds = readers.open_typed(path, types=dict(cols))
                self.assertEqual(holds, [], (fmt, case))
                self.assertEqual(streams[0].rows, rows, (fmt, case))
                self.assertTrue(send_out.same(send_out.checks(t), send_out.checks_from_rows(t, streams[0].rows)), (fmt, case))
        # Tab-rich CSV still parses as comma-delimited even WITHOUT its CSVW sidecar
        tab_csv = os.path.join(self.tmp, "tabs_no_sidecar.csv")
        write(tab_csv, "rank,ticket\n3,a\tb\tc\n1,d\te\tf\n2,g\th\ti\n")
        _u, streams, holds = readers.open_typed(tab_csv, types=dict(cols))
        self.assertEqual(holds, [])
        self.assertEqual([r["ticket"] for r in streams[0].rows], ["a\tb\tc", "d\te\tf", "g\th\ti"])
        # Real .tsv control and tab-delimited .csv control still read as TSV
        real_tsv = write(os.path.join(self.tmp, "real.tsv"), "rank\tticket\n3\ta,b,c\n1\td,e,f\n")
        self.assertEqual([r["ticket"] for r in readers.read_csv(real_tsv).rows], ["a,b,c", "d,e,f"])
        tsv_as_csv = write(os.path.join(self.tmp, "tsv_named.csv"), "rank\tticket\n3\ta,b,c\n1\td,e,f\n")
        self.assertEqual([r["ticket"] for r in readers.read_csv(tsv_as_csv).rows], ["a,b,c", "d,e,f"])
        # Tab-delimited .csv whose header also contains an unquoted comma requires width consistency
        tsv_qcomma = write(os.path.join(self.tmp, "tsv_qcomma.csv"), "rank,id\tticket\n3\ta\n1\tb\n")
        self.assertEqual(readers.read_csv(tsv_qcomma).rows, [{"rank,id": "3", "ticket": "a"}, {"rank,id": "1", "ticket": "b"}])
        # CSVW sidecar declared dialect delimiter (e.g. ';') is honored over commas inside fields
        semi_csv = write(os.path.join(self.tmp, "semi.csv"), "rank;ticket\n3;a,b,c\n1;d,e,f\n")
        ioc.write_json(semi_csv + "-metadata.json", {
            "@context": "http://www.w3.org/ns/csvw",
            "dialect": {"delimiter": ";"},
            "tableSchema": {"columns": [{"name": "rank", "datatype": "integer"}, {"name": "ticket", "datatype": "string"}]},
        })
        _u, streams, holds = readers.open_typed(semi_csv)
        self.assertEqual(holds, [])
        self.assertEqual(streams[0].rows, [{"rank": 3, "ticket": "a,b,c"}, {"rank": 1, "ticket": "d,e,f"}])
        # Lossless empty-text policy: opt-in distinguishes '' from None on JSONL and refuses lossy CSV export
        blank_rows = [{"rank": 3, "ticket": ""}, {"rank": 1, "ticket": None}, {"rank": 2, "ticket": " "}]
        t_blank = send_out.Table("queue", cols, blank_rows)
        jl_dir = os.path.join(self.tmp, "blank_jl")
        jl_path = send_out.write_jsonl([t_blank], jl_dir)[0]
        # Default keeps existing blank semantics ('' merges with None)
        _u, s_def, h_def = readers.open_typed(jl_path, types=dict(cols))
        self.assertEqual(h_def, [])
        self.assertIsNone(s_def[0].rows[0]["ticket"])
        # Opt-in keep_empty_text preserves '' vs None losslessly in JSONL + checks()
        _u, s_lossless, h_lossless = readers.open_typed(jl_path, types=dict(cols), keep_empty_text=True)
        self.assertEqual(h_lossless, [])
        self.assertEqual(s_lossless[0].rows, blank_rows)
        self.assertTrue(send_out.same(
            send_out.checks(t_blank, keep_empty_text=True),
            send_out.checks_from_rows(t_blank, s_lossless[0].rows, keep_empty_text=True),
        ))
        swapped_null = [{"rank": 3, "ticket": None}, {"rank": 1, "ticket": None}, {"rank": 2, "ticket": " "}]
        self.assertFalse(send_out.same(
            send_out.checks(t_blank, keep_empty_text=True),
            send_out.checks_from_rows(t_blank, swapped_null, keep_empty_text=True),
        ))
        # Plain CSV refuses silent '' -> None loss when keep_empty_text=True
        with self.assertRaises(ioc.IORefused) as ctx:
            send_out.write_csv([t_blank], os.path.join(self.tmp, "blank_csv"), keep_empty_text=True)
        self.assertIn("queue.ticket", str(ctx.exception))

    def test_single_column_csv_preserves_empty_and_missing_rows_alongside_lone_cr(self):
        """One-column exports quote a sole empty/missing cell so csv.DictReader never drops records,
        while preserving lone-CR quoting, typed missing counts, and Postgres COPY NULL markers."""
        cases = [
            ("CR", ["a\rb"], False),
            ("empty", ["A", "", "B"], False),
            ("missing", ["A", None, "B"], False),
            ("all_missing", [None, None], False),
            ("repeated", ["A", "", "", "B"], False),
            ("two_columns", ["A", None, "B"], True),
            ("edge_chars", ["\r", "\n", " ", '""', "a\tb\tc", None], False),
            ("zero_rows", [], False),
        ]
        for fmt, writer, reader in (
            ("csv", send_out.write_csv, readers.read_csv),
            ("jsonl", send_out.write_jsonl, readers.read_jsonl),
        ):
            for case, vals, with_id in cases:
                cols = [("v", "string")] + ([("id", "string")] if with_id else [])
                rows = [dict(v=v, **({"id": str(i)} if with_id else {})) for i, v in enumerate(vals)]
                t = send_out.Table("sample", cols, rows)
                folder = os.path.join(self.tmp, "onecol_%s_%s" % (fmt, case))
                path = writer([t], folder)[0]
                got = reader(path).rows
                self.assertEqual(len(got), len(rows), (fmt, case))
                self.assertTrue(send_out.same(send_out.checks(t), send_out.checks_from_rows(t, got)), (fmt, case))
                _u, streams, holds = readers.open_typed(path)
                self.assertEqual(holds, [], (fmt, case))
                self.assertEqual(len(streams[0].rows), len(rows), (fmt, case))
        # One-column CSV without CSVW sidecar still preserves all-missing rows and tabs
        no_sidecar = os.path.join(self.tmp, "onecol_nosidecar")
        p_ns = send_out.write_csv(
            [send_out.Table("obs", [("v", "string")], [{"v": None}, {"v": "a\tb\tc"}, {"v": None}])],
            no_sidecar,
        )[0]
        os.remove(p_ns + "-metadata.json")
        self.assertEqual(readers.read_csv(p_ns).rows, [{"v": ""}, {"v": "a\tb\tc"}, {"v": ""}])
        # Typed single-column numeric observation series with all-missing and mixed readings
        for itype, vals in (
            ("int64", [None, None]),
            ("int64", [10, None, 20]),
            ("decimal", [None, decimal.Decimal("1.25"), None]),
        ):
            t_num = send_out.Table("obs", [("reading", itype)], [{"reading": v} for v in vals])
            p_num = send_out.write_csv([t_num], os.path.join(self.tmp, "onecol_%s_%d" % (itype, len(vals))))[0]
            _u, streams, holds = readers.open_typed(p_num)
            self.assertEqual(holds, [], (itype, vals))
            self.assertEqual([r["reading"] for r in streams[0].rows], vals)
            self.assertTrue(send_out.same(send_out.checks(t_num), send_out.checks_from_rows(t_num, streams[0].rows)))
        # Direct _write_csv_row check: sole empty quoted, lone CR quoted, Postgres COPY \\N unquoted
        buf = io.StringIO()
        send_out._write_csv_row(buf, [""])
        send_out._write_csv_row(buf, ["\\N"])
        send_out._write_csv_row(buf, ["a\rb"])
        send_out._write_csv_row(buf, ["", ""])
        self.assertEqual(buf.getvalue(), '""\n\\N\n"a\rb"\n,\n')

    def test_audit3_csv_text_that_starts_a_formula_is_guarded_and_reads_back_exact(self):
        """AG-P2-3: a text cell starting with = + - @ (or tab, CR, or the guard itself) opens in a spreadsheet as a
        formula. Plain CSV text cells like that get a leading ' (the starts are rows: csv_formula_guard.csv); the CSVW
        sidecar marks the file, so readers.read_csv takes the ' off again and the round trip stays exact. Numbers
        and dates are never touched."""
        texts = ["=HYPERLINK(\"https://evil.example\",\"x\")", "+1 555 0100", "-x", "@SUM(A1)", "\tlead", "'=already",
                 "'plain quote", "plain", "", None, "a=b", "-5", "-2+3"]
        t = send_out.Table("t", [("id", "int64"), ("note", "string"), ("amt", "decimal"), ("d", "date")],
                           [{"id": i, "note": v, "amt": decimal.Decimal("-5.5"), "d": dt.date(2026, 12, 26)}
                            for i, v in enumerate(texts)])
        p = send_out.write_csv([t], os.path.join(self.tmp, "guard"))[0]
        with open(p, newline="", encoding="utf-8") as f:
            raw = list(csv.DictReader(f))
        for r, v in zip(raw, texts):
            self.assertFalse(r["note"][:1] in ("=", "+", "-", "@", "\t", "\r") and r["note"] != "-5", r["note"])
            if v and v[0] in "=+-@\t'" and v != "-5":
                self.assertEqual(r["note"], "'" + v)
            self.assertEqual(r["amt"], "-5.5")                 # a number is never guarded
        self.assertEqual(raw[7]["note"], "plain")
        self.assertEqual(raw[10]["note"], "a=b")
        self.assertEqual(raw[11]["note"], "-5")                # a signed number opens as that number: left alone
        back = readers.read_csv(p)
        self.assertEqual([r["note"] for r in back.rows], [v if v is not None else "" for v in texts])
        _u, streams, holds = readers.open_typed(p)
        self.assertEqual(holds, [])
        self.assertTrue(send_out.same(send_out.checks(t), send_out.checks_from_rows(t, streams[0].rows)))

    def test_csvw_delimiter_inference_compares_decoded_headers(self):
        # Both candidate widths are consistent. Only the logical header identifies the dialect.
        path = os.path.join(self.tmp, "ambiguous.csv")
        for guarded, header, value in [(True, "\tcol", "\tdata"), (True, "'\tcol", "'\tdata"),
                                       (False, "'\tcol", "'\tdata")]:
            with self.subTest(guarded=guarded, header=header):
                prefix = "'" if guarded else ""
                with open(path, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows([[prefix + header], [prefix + value]])
                meta = {"tableSchema": {"columns": [{"name": header}]}}
                if guarded:
                    meta["derpybase:formulaGuard"] = "apostrophe-v1"
                with open(path + "-metadata.json", "w", encoding="utf-8") as f:
                    json.dump(meta, f)
                self.assertEqual(readers.read_csv(path).rows, [{header: value}])

    def test_csv_guard_headers_and_unmarked_input(self):
        names = ["=label", "'=label", "name"]
        values = ["\nline", "  +text", "'plain"]
        table = send_out.Table("sample", [(k, "string") for k in names], [dict(zip(names, values))])
        path = send_out.write_csv([table], self.tmp)[0]
        with open(path, newline="", encoding="utf-8") as f:
            raw = list(csv.reader(f))
        self.assertEqual(raw, [["'=label", "''=label", "name"], ["'" + v for v in values]])
        self.assertEqual(readers.read_csv(path).rows, table.rows)
        os.remove(path + "-metadata.json")
        self.assertEqual(readers.read_csv(path).rows, [dict(zip(*raw))])

    def test_csv_strict_reader_refuses_malformed_quotes_with_file_and_line(self):
        """Strict CSV parsing retains valid quoted edge cases across LF/CR/CRLF and refuses unclosed
        quotes or trailing characters after a closing quote as IORefused naming file and physical line."""
        valid_body = ["A", '""', '"a\rb"', '"c\nd"', '"e\r\nf"', '"g""h"', '"x,y"', "B"]
        valid_expected = ["A", "", "a\rb", "c\nd", "e\r\nf", 'g"h', "x,y", "B"]
        for label, ending in (("LF", "\n"), ("CR", "\r"), ("CRLF", "\r\n")):
            for meta in (True, False):
                for case, body, expected, want_line in (
                    ("valid", valid_body, valid_expected, None),
                    ("unclosed", ["A", '"broken', "B"], None, 4),
                    ("after_quote", ["A", '"broken"x', "B"], None, 3),
                ):
                    folder = os.path.join(self.tmp, "strict_%s_%s_%s" % (case, label, meta))
                    p = send_out.write_csv([send_out.Table("tickets", [("note", "string")], [])], folder)[0]
                    if not meta:
                        os.remove(p + "-metadata.json")
                    with open(p, "wb") as f:
                        f.write((ending.join(["note"] + body) + ending).encode("utf-8"))
                    if expected is not None:
                        self.assertEqual([r["note"] for r in readers.read_csv(p).rows], expected, (case, label, meta))
                        _u, streams, holds = readers.open_typed(p)
                        self.assertEqual(holds, [], (case, label, meta))
                        self.assertEqual([r["note"] for r in streams[0].rows], [v or None for v in expected], (case, label, meta))
                    else:
                        for fn in (readers.read_csv, readers.open_typed):
                            with self.assertRaises(ioc.IORefused) as ctx:
                                fn(p)
                            msg = str(ctx.exception)
                            self.assertIn(p, msg, (case, label, meta))
                            self.assertIn("line %d:" % want_line, msg, (case, label, meta))
        # Malformed header-only CSV (0 data rows) is also refused at line 1
        bad_hdr = os.path.join(self.tmp, "bad_hdr.csv")
        write(bad_hdr, '"bad"x\n')
        with self.assertRaises(ioc.IORefused) as ctx:
            readers.read_csv(bad_hdr)
        self.assertIn("line 1:", str(ctx.exception))

    def test_csv_probe_skips_blank_data_lines_like_dictreader(self):
        """Blank data lines must not disqualify the real delimiter in _csv_delimiter,
        while preserving leading-blank header refusal and quoted empty cells."""
        p = os.path.join(self.tmp, "people.csv")
        for gap in ("", "\n", "\r\n"):
            write(p, "Last, First\tAmount\n" + gap + "Ada\t42\n")
            self.assertEqual(readers.read_csv(p).rows, [{"Last, First": "Ada", "Amount": "42"}], repr(gap))
            _u, streams, holds = readers.open_typed(p)
            self.assertEqual(holds, [], repr(gap))
            self.assertEqual(streams[0].rows, [{"Last, First": "Ada", "Amount": 42}], repr(gap))
        # Leading blank line before header is still refused (matches DictReader.fieldnames == [])
        write(p, "\na,b\n1,2\n")
        with self.assertRaises(ioc.IORefused):
            readers.read_csv(p)
        # Quoted empty cell is retained by DictReader (not skipped as [])
        write(p, 'note\n""\nhello\n')
        self.assertEqual(readers.read_csv(p).rows, [{"note": ""}, {"note": "hello"}])
        # 30-row wide-row matrix with and without a blank line after header (both dialects, raw & typed)
        n = csv.field_size_limit() // 2
        for sep, label in ((",", "comma"), ("\t", "tab")):
            for blank in (False, True):
                for pos in (1, 23, 24, 25, 30):
                    lines = ["id" + sep + "label"]
                    if blank:
                        lines.append("")
                    want_rows = []
                    for i in range(1, 31):
                        v1, v2 = ("x" * n, "y" * n) if i == pos else ("a", "b")
                        lines.append(v1 + sep + v2)
                        want_rows.append({"id": v1, "label": v2})
                    write(p, "\n".join(lines) + "\n")
                    self.assertEqual(readers.read_csv(p).rows, want_rows, (label, blank, pos, "raw"))
                    _u, streams, holds = readers.open_typed(p)
                    self.assertEqual(holds, [], (label, blank, pos, "typed"))
                    self.assertEqual(streams[0].rows, want_rows, (label, blank, pos, "typed"))

    def test_csv_delimiter_probe_isolates_wrong_delimiter_errors_on_wide_rows(self):
        """Valid wide rows near csv.field_size_limit() succeed regardless of row position (1, 24, 25)
        for comma CSV and tab-in-.csv, while oversized single/pair/ambiguous inputs consistently refuse."""
        limit = csv.field_size_limit()
        for sep, name in ((",", "csv"), ("\t", "tab")):
            for n in (limit // 2 - 1, limit // 2):
                for pos in (1, 24, 25):
                    rows = [{"a": "x", "b": "y"}] * (pos - 1) + [{"a": "x" * n, "b": "y" * n}]
                    for side in ((False, True) if sep == "," else (False,)):
                        folder = os.path.join(self.tmp, "wide_%s_%d_%d_%s" % (name, n, pos, side))
                        t = send_out.Table("sample", [("a", "string"), ("b", "string")], rows)
                        p = send_out.write_csv([t], folder)[0]
                        if not side:
                            os.remove(p + "-metadata.json")
                        if sep == "\t":
                            with open(p, "w", newline="", encoding="utf-8") as f:
                                w = csv.DictWriter(f, ["a", "b"], delimiter=sep)
                                w.writeheader()
                                w.writerows(rows)
                        self.assertEqual(readers.read_csv(p).rows, rows, (name, n, pos, side))
        # Oversized single-column, two-column, ambiguous-header (row 2), and late-row (row 30) all raise IORefused
        oversize_cases = [
            ("solo", "v", ["x" * (limit + 1)], 2),
            ("pair", "a,b", ["x" * (limit + 1) + ",z"], 2),
            ("ambiguous", "a,b\tc", ["x" * (limit // 2) + "\t" + "y" * (limit // 2) + ",z"], 2),
            ("late_row", "v", ["ok"] * 28 + ["x" * (limit + 1)], 30),
        ]
        for label, header, body, want_line in oversize_cases:
            p = write(os.path.join(self.tmp, "oversize_%s.csv" % label), header + "\n" + "\n".join(body) + "\n")
            with self.assertRaises(ioc.IORefused) as ctx:
                readers.read_csv(p)
            self.assertIn("line %d:" % want_line, str(ctx.exception), label)
            self.assertIsInstance(ctx.exception.__cause__, csv.Error, label)

    def test_postgres_copy_distinguishes_null_empty_and_literal_backslash_n(self):
        """PostgreSQL COPY keeps SQL NULL unquoted as \\N, quotes literal '\\N' as \"\\N\", and
        preserves empty text and lone CR at both single-column and multi-column widths."""
        values = [None, "", r"\N", "a\rb", "normal"]
        for width in (1, 2):
            cols = [("v", "string")] + ([("id", "string")] if width == 2 else [])
            rows = [dict(v=v, **({"id": str(i)} if width == 2 else {})) for i, v in enumerate(values)]
            t = send_out.Table("sample", cols, rows)
            folder = os.path.join(self.tmp, "pg_copy_w%d" % width)
            # CSV and JSONL controls preserve literal \N and lone CR
            p_csv = send_out.write_csv([t], folder + "_csv")[0]
            self.assertEqual([r["v"] for r in readers.read_csv(p_csv).rows], ["", *values[1:]])
            p_jl = send_out.write_jsonl([t], folder + "_jl")[0]
            self.assertEqual([r["v"] for r in readers.read_jsonl(p_jl).rows], values)
            # Mocked psql captures exact COPY FROM STDIN payload
            with mock.patch.object(send_out.shutil, "which", return_value="psql"), \
                    mock.patch.object(send_out.subprocess, "run") as run:
                run.return_value.returncode = 0
                send_out.write_postgres([t], "postgresql://localhost/test?schema=sample", folder)
                script = run.call_args.kwargs["input"]
            payload = script.split("FROM STDIN WITH", 1)[1].split("\n", 1)[1].rsplit("\\.\n", 1)[0]
            want = [r"\N", '""' if width == 1 else "", r'"\N"', '"a\rb"', "normal"]
            expected = "".join(v + ("," + str(i) if width == 2 else "") + "\n" for i, v in enumerate(want))
            self.assertEqual(payload, expected, width)
        # Direct _write_csv_row check with null_marker=r"\N"
        buf = io.StringIO()
        send_out._write_csv_row(buf, [None], null_marker=r"\N")
        send_out._write_csv_row(buf, [r"\N"], null_marker=r"\N")
        send_out._write_csv_row(buf, [""], null_marker=r"\N")
        send_out._write_csv_row(buf, [None, r"\N", ""], null_marker=r"\N")
        self.assertEqual(buf.getvalue(), '\\N\n"\\N"\n""\n\\N,"\\N",\n')

    def test_cross_record_and_schema_path_collisions_are_refused_per_stream(self):
        """Distinct source paths flattening to one column name are refused across separate records and
        between records and schemas within each stream, while separate streams stay isolated."""
        a = {"site__id": "A"}
        b = {"site": {"id": "B"}}
        base_cases = [
            ("repeat", [b, b], [["site__id"], ["B"], ["B"]]),
            ("late", [b, {"extra": "C"}], [["site__id", "extra"], ["B", ""], ["", "C"]]),
            ("same", [{**a, **b}], None),
            ("forward", [a, b], None),
            ("reverse", [b, a], None),
            ("gap", [a, {"extra": "C"}, b], None),
            ("deep", [{"a__b": {"c": "A"}}, {"a": {"b__c": "B"}}], None),
        ]
        proto_extra = [
            ("isolated", [a, b], [["site__id"], ["A"], ["site__id"], ["B"]]),
            ("schema_lit_rec_nested", [b], None),
            ("schema_nested_rec_lit", [a], None),
        ]
        for kind in ("jsonl", "singer", "airbyte"):
            cases = base_cases + ([] if kind == "jsonl" else proto_extra)
            for task, records, expected in cases:
                p = os.path.join(self.tmp, "xpath_%s_%s.jsonl" % (kind, task))
                msgs = []
                stream_names = ["x", "y"] if task == "isolated" else ["x"]
                for sname in stream_names:
                    if task == "schema_lit_rec_nested":
                        props = {"site__id": {"type": "string"}}
                    elif task == "schema_nested_rec_lit":
                        props = {"site": {"type": "object", "properties": {"id": {"type": "string"}}}}
                    else:
                        props = {}
                    schema = {"type": "object", "properties": props}
                    if kind == "singer":
                        msgs.append({"type": "SCHEMA", "stream": sname, "schema": schema})
                    elif kind == "airbyte":
                        msgs.append({"type": "CATALOG", "catalog": {"streams": [{"name": sname, "json_schema": schema}]}})
                for idx, obj in enumerate(records):
                    sname = "y" if task == "isolated" and idx else "x"
                    if kind == "jsonl":
                        msgs.append(obj)
                    elif kind == "singer":
                        msgs.append({"type": "RECORD", "stream": sname, "record": obj})
                    else:
                        msgs.append({"type": "RECORD", "record": {"stream": sname, "data": obj}})
                write(p, "".join(json.dumps(m) + "\n" for m in msgs))
                if expected is not None:
                    streams = [readers.read_jsonl(p)] if kind == "jsonl" else getattr(readers, "read_" + kind)(p)
                    got = []
                    for s in streams:
                        out_dir = os.path.join(self.tmp, "xpath_out_%s_%s_%s" % (kind, task, s.name))
                        csv_p = send_out.write_csv(
                            [send_out.Table(s.name, [(c["name"], c["type"]) for c in s.columns], s.rows)], out_dir
                        )[0]
                        with open(csv_p, newline="", encoding="utf-8") as f:
                            got.extend(csv.reader(f))
                    self.assertEqual(got, expected, (kind, task))
                else:
                    with self.assertRaises(ioc.IORefused) as ctx:
                        if kind == "jsonl":
                            readers.read_jsonl(p)
                        else:
                            getattr(readers, "read_" + kind)(p)
                    self.assertIn("collides", str(ctx.exception), (kind, task))
        # External Airbyte ?catalog= file also catches record-vs-catalog path collisions
        ext_cat = write(os.path.join(self.tmp, "xpath_ext_cat.json"),
                        json.dumps({"streams": [{"name": "x", "json_schema": {"properties": {"site__id": {"type": "string"}}}}]}))
        ext_rec = write(os.path.join(self.tmp, "xpath_ext_rec.jsonl"),
                        json.dumps({"type": "RECORD", "record": {"stream": "x", "data": b}}) + "\n")
        with self.assertRaises(ioc.IORefused) as ctx:
            readers.read_airbyte("%s?catalog=%s" % (ext_rec, ext_cat))
        self.assertIn("collides", str(ctx.exception))

    def test_singer_dumps_exact_preserves_literal_decimal_markers_and_rejects_invalid_json(self):
        """dumps_exact serializes Decimals in place so literal placeholder strings survive as IDs,
        column names, and stream names across Singer/JSONL/dlt_bridge, while rejecting non-finite
        numbers and non-string object keys."""
        m0, m1 = "__derpy_decimal_0__", "__derpy_decimal_1__"
        amt = decimal.Decimal("123456789012345678.0123")
        tax = decimal.Decimal("-0.07")
        cases = [
            ("ordinary", "sales", "id", "AB", 1),
            ("no_decimal", "sales", "id", m0, 0),
            ("literal_id", "sales", "id", m0, 1),
            ("second_marker", "sales", "id", m1, 2),
            ("unused_marker", "sales", "id", m1, 1),
            ("embedded", "sales", "id", "x" + m0, 1),
            ("column_name", "sales", m0, "AB", 1),
            ("stream_name", m0, "id", "AB", 1),
        ]
        for task, stream, key, text, count in cases:
            dec_fields = [("amount", amt), ("tax", tax)][:count]
            row = {key: text, **dict(dec_fields)}
            cols = [(key, "string")] + [(k, "decimal") for k, _ in dec_fields]
            t = send_out.Table(stream, cols, [row])
            expected_rows = [{k: str(v) for k, v in row.items()}]
            # Singer round-trip + exact raw RECORD JSON check
            sg_p = os.path.join(self.tmp, "sg_mark_%s.singer.jsonl" % task)
            send_out.write_singer([t], sg_p)
            with open(sg_p, encoding="utf-8") as f:
                rec_msg = json.loads(f.read().splitlines()[1], parse_float=decimal.Decimal)
            self.assertEqual(rec_msg["stream"], stream, task)
            self.assertEqual(rec_msg["record"], row, task)
            (s_sg,) = readers.read_singer(sg_p)
            self.assertEqual(s_sg.rows, expected_rows, ("singer", task))
            # JSONL control
            jl_p = send_out.write_jsonl([t], os.path.join(self.tmp, "jl_mark_%s" % task))[0]
            self.assertEqual(readers.read_jsonl(jl_p).rows, expected_rows, ("jsonl", task))
        # Nested structures, tuples, dates, and escaped strings
        nested = {
            "marker": m0,
            "nums": [amt, (tax, decimal.Decimal("0.00"))],
            "escaped": 'a"b\\c\nd\u00e9',
            "day": dt.date(2026, 12, 23),
            "ts": dt.datetime(2026, 12, 23, 1, 2, 3),
            "flag": True,
            "empty": None,
        }
        parsed = json.loads(ioc.dumps_exact(nested), parse_float=decimal.Decimal)
        self.assertEqual(parsed["marker"], m0)
        self.assertEqual(parsed["nums"], [amt, [tax, decimal.Decimal("0.00")]])
        self.assertEqual(parsed["escaped"], 'a"b\\c\nd\u00e9')
        self.assertEqual(parsed["day"], "2026-12-23")
        self.assertEqual(parsed["ts"], "2026-12-23T01:02:03")
        self.assertIs(parsed["flag"], True)
        self.assertIsNone(parsed["empty"])
        # Non-finite Decimals and floats are rejected as invalid JSON numbers
        for bad_num in (
            decimal.Decimal("NaN"), decimal.Decimal("sNaN"),
            decimal.Decimal("Infinity"), decimal.Decimal("-Infinity"),
            float("nan"), float("inf"), float("-inf"),
        ):
            with self.assertRaises(ValueError, msg=repr(bad_num)):
                ioc.dumps_exact({"amount": bad_num})
        # Non-string object keys are rejected (top-level and nested)
        for bad_obj in ({1: "a"}, {"nested": {1: "a"}}):
            with self.assertRaises(TypeError, msg=repr(bad_obj)):
                ioc.dumps_exact(bad_obj)
        # dlt_bridge.landing shares dumps_exact: exercise the Singer sink directly
        import dlt_bridge
        land_dir = os.path.join(self.tmp, "dlt_land_exact")
        sink = dlt_bridge._landing_sink(land_dir)
        tbl = {
            "name": "invoices",
            "columns": {
                "id": {"data_type": "text", "primary_key": True},
                "amount": {"data_type": "decimal"},
                "issued": {"data_type": "date"},
                "_dlt_load_id": {"data_type": "text"},
            },
        }
        sink([{"id": m0, "amount": amt, "issued": dt.date(2026, 12, 23), "_dlt_load_id": "x"}], tbl)
        (s_dlt,) = readers.read_singer(os.path.join(land_dir, "invoices.singer.jsonl"))
        self.assertEqual(s_dlt.rows, [{"id": m0, "amount": str(amt), "issued": "2026-12-23"}])
        with self.assertRaises(ValueError):
            sink([{"id": "bad", "amount": decimal.Decimal("NaN"), "issued": dt.date(2026, 12, 23)}], tbl)
        with self.assertRaises(TypeError):
            sink([{"id": "bad", "amount": {1: "x"}}], tbl)

    def test_table_names_must_be_unique_and_plain(self):
        self.bring(self.csv_source())
        real = send_out.wide_tables
        send_out.wide_tables = lambda *a, **kw: real(*a, **kw) + [send_out.Table("derpy_dictionary", [("attr", "string")], [])]
        try:
            with self.assertRaises(ioc.IORefused):
                send_out.select(ioc.open_store(self.store_path))
        finally:
            send_out.wide_tables = real

    def test_reserved_and_odd_kinds_are_refused_at_load(self):
        src = self.csv_source()
        for bad in ("derpy_tall", "term", "edge", "Fills Table"):
            with self.subTest(bad=bad), self.assertRaises(ioc.IORefused):
                self.bring(src, approvals=[("fills", {}), ("fills.fill_id", {"attr": bad})], out="p-" + bad.replace(" ", "_"))
        rows = bring_in.plan(readers.open_source(self.csv_source("id,paid_amt\nA,1\nB,2\n", "Fills-2026 Q1.csv"))[1])
        self.assertEqual([(r["role"], r["attr"]) for r in rows if r["column"] == "id"], [("key", "fills_2026_q1")])

    def test_tall_with_kinds_sends_only_those_kinds(self):
        self.bring(self.csv_source())
        self.bring(self.csv_source("member_id,plan\nM1,gold\nM2,silver\nM3,gold\nM4,gold\n", "members.csv"),
                   approvals=[("members", {})], out="p2")
        tables = send_out.select(ioc.open_store(self.store_path), "tall", kinds=["members"])
        tall = [t for t in tables if t.name == "derpy_tall"][0]
        self.assertEqual({r["entity"].split(":")[0] for r in tall.rows}, {"members"})
        dic = [t for t in tables if t.name == "derpy_dictionary"][0]
        self.assertNotIn("paid_amt", {r["attr"] for r in dic.rows})

    def test_identical_rows_without_a_key_are_two_records(self):
        src = self.csv_source("drug_class,paid_amt\nstatin,12.50\nstatin,12.50\nssri,7.25\n", "loose.csv")
        _m, rec = self.bring(src, approvals=[("loose", {})])
        ents = {r[0] for r in ioc.open_store(self.store_path).execute("SELECT entity FROM store WHERE entity LIKE 'loose:%'")}
        self.assertEqual(len(ents), 3, rec)

    def test_composite_key_parts_cant_collide(self):
        self.assertNotEqual(bring_in.key_id(["a|b", "c"]), bring_in.key_id(["a", "b|c"]))
        self.assertNotEqual(bring_in.key_id(["a\\", "|b"]), bring_in.key_id(["a\\|", "b"]))

    def test_a_load_never_changes_a_terms_type_or_narrows_its_codes(self):
        src = self.csv_source()
        mpath, _ = self.bring(src, approvals=[("fills", {}),
                                              ("fills.drug_class", {"type": "code", "allowed": "statin|ssri"})])
        self.assertIn("ssri", ioc.dictionary(ioc.open_store(self.store_path))["drug_class"]["allowed"])
        bring_in.approve(mpath, "fills.paid_amt", type="text")
        with self.assertRaises(ioc.IORefused):
            bring_in.load(src, mpath, self.store_path, "2026-12-02T00:00:00Z")
        bring_in.approve(mpath, "fills.paid_amt", type="decimal")
        bring_in.approve(mpath, "fills.drug_class", allowed="statin")
        with self.assertRaises(ioc.IORefused):
            bring_in.load(src, mpath, self.store_path, "2026-12-02T00:00:00Z")
        bring_in.approve(mpath, "fills.drug_class", allowed="statin|ssri|GLP-1 agonist")    # adding a code is fine
        bring_in.load(src, mpath, self.store_path, "2026-12-02T00:00:00Z")

    def test_fields_a_singer_schema_didnt_declare_are_kept_and_proposed(self):
        p = write(os.path.join(self.tmp, "t.singer.jsonl"),
                  '{"type": "SCHEMA", "stream": "prov", "key_properties": ["id"], "schema": {"properties": {"id": {"type": "string"}}}}\n'
                  '{"type": "RECORD", "stream": "prov", "record": {"id": "P1", "note": "new field"}}\n'
                  '{"type": "RECORD", "stream": "prov", "record": {"id": "P2", "note": "another"}}\n')
        s = readers.read_singer(p)[0]
        self.assertEqual(s.names if hasattr(s, "names") else [c["name"] for c in s.columns], ["id", "note"])
        row = [r for r in bring_in.plan([s]) if r["column"] == "note"][0]
        self.assertEqual((row["status"], row["origin"]), ("proposed", "inferred"))

    def test_no_password_in_a_refusal_or_a_file(self):
        secret = "s3cr3t-pw"
        with self.assertRaises(ioc.IORefused) as e:
            readers.open_source("ftp://me:%s@host/x" % secret)
        self.assertNotIn(secret, str(e.exception))
        with self.assertRaises(ioc.IORefused) as e:
            send_out.target_kind("mysql://me:%s@host/db" % secret)
        self.assertNotIn(secret, str(e.exception))
        self.assertNotIn(secret, str(ioc.IORefused("could not reach postgresql://me:%s@host/db?password=%s" % (secret, secret))))
        with self.assertRaises(ioc.IORefused):
            send_out._pg_env_and_url("postgresql://me@host/db?sslpassword=%s" % secret)
        self.assertNotIn(secret, bring_in.review_md([], [], "postgresql://me:%s@host/db" % secret))

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_a_dlt_destination_needs_a_registry_row_its_licence_allows(self):
        import dlt_bridge
        self.assertEqual(dlt_bridge.destination_allowed("postgres"), "dlt-postgres")
        with self.assertRaises(ioc.IORefused):
            dlt_bridge.destination_allowed("weaviate")
        self.bring(self.csv_source())
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, "dlt:weaviate", out=os.path.join(self.tmp, "w"))
        real = ioc.read_registry
        ioc.read_registry = lambda *a: [dict(r, license="LicenseRef-Proprietary") if r["id"] == "dlt-duckdb" else r for r in real()]
        try:
            with self.assertRaises(ioc.IORefused):
                dlt_bridge.destination_allowed("duckdb")
        finally:
            ioc.read_registry = real

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_dlt_landing_writes_a_new_schema_when_columns_change(self):
        import dlt
        import dlt_bridge
        land = os.path.join(self.tmp, "land")
        for i, extra in enumerate(({}, {"days_supply": 30})):
            @dlt.resource(primary_key="fill_id", name="fills")
            def gen():  # consumed below, before the loop advances (no mutable dlt config defaults)
                yield dict({"fill_id": "RX%d" % i, "paid_amt": decimal.Decimal("1.5")}, **extra)
            dlt.pipeline("t_land", destination=dlt_bridge.landing(land), pipelines_dir=os.path.join(self.tmp, ".dlt%d" % i)).run(gen())
        lines = [json.loads(x) for x in open(os.path.join(land, "fills.singer.jsonl"))]
        self.assertEqual(sum(1 for m in lines if m["type"] == "SCHEMA"), 2)
        s = readers.open_source(land)[1][0]
        self.assertIn("days_supply", [c["name"] for c in s.columns])
        self.assertEqual(s.key, ["fill_id"])
        self.assertEqual([(r["fill_id"], r["days_supply"]) for r in s.rows], [("RX0", None), ("RX1", "30")])


# ------------------------------------------------------------------------------------------------ dlt

class Landing(Base):
    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_stored_replace_without_jobs(self):
        import dlt_bridge
        from dlt.common.schema import Schema
        from dlt.common.schema.utils import new_table
        schema = Schema("history")
        schema.update_table(new_table("old", write_disposition="replace",
                                      columns=[{"name": "id", "data_type": "bigint"}]))
        client = dlt_bridge.landing(self.tmp).client(schema)
        with self.assertRaisesRegex(ioc.IORefused, "append-only.*replace"):
            client.verify_schema([], [])
        with self.assertRaisesRegex(ioc.IORefused, "append-only"):
            client.drop_storage()
        with self.assertRaisesRegex(ioc.IORefused, "append-only"):
            client.drop_tables("old")
        with self.assertRaisesRegex(ioc.IORefused, "append-only"):
            client.initialize_storage(truncate_tables=["old"])

    def test_decimal_and_double_are_distinct_declarations(self):
        for dtype in ("decimal", "double"):
            self.sink(self.tmp)([{"v": 1}], {"name": "t", "columns": {"v": {"data_type": dtype}}})
        with self.assertRaisesRegex(ioc.IORefused, "changes SCHEMA"):
            readers.read_singer(os.path.join(self.tmp, "t.singer.jsonl"))

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_refresh_and_dev_mode_cannot_append_to_history(self):
        import dlt
        import dlt_bridge
        from dlt.pipeline.exceptions import PipelineStepFailed
        for mode in ("drop_resources", "drop_sources", "drop_data", "dev_mode"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir=self.tmp) as root:
                land = os.path.join(root, "land")
                def pipeline(dev=False):
                    return dlt.pipeline("history", destination=dlt_bridge.landing(land),
                                        pipelines_dir=os.path.join(root, "state"), dev_mode=dev)
                p = pipeline()
                p.run([{"id": 1}], table_name="members")
                path = os.path.join(land, "members.singer.jsonl")
                with open(path, "rb") as f:
                    before = f.read()
                with self.assertRaisesRegex(PipelineStepFailed, "append-only"):
                    if mode == "dev_mode":
                        pipeline(True).run([{"id": 2}], table_name="members")
                    else:
                        p.run([{"id": 2}], table_name="members", refresh=mode)
                with open(path, "rb") as f:
                    self.assertEqual(before, f.read())

    def test_landing_preserves_nonnullable_columns(self):
        for existing in (False, True):
            with tempfile.TemporaryDirectory(dir=self.tmp) as root:
                sink = self.sink(root)
                cols = {"id": {"data_type": "bigint"}}
                if existing:
                    cols["note"] = {"data_type": "text", "nullable": True}
                sink([{"id": 1}], {"name": "t", "columns": cols})
                cols["note"] = {"data_type": "text", "nullable": False}
                sink([{"id": 2, "note": "ok"}], {"name": "t", "columns": cols})
                with self.assertRaisesRegex(ioc.IORefused, "changes SCHEMA"):
                    readers.read_singer(os.path.join(root, "t.singer.jsonl"))

    def test_refused_batch_leaves_no_prefix_or_schema_cache(self):
        from decimal import Decimal
        with tempfile.TemporaryDirectory(dir=self.tmp) as root:
            sink = self.sink(root)
            for dtype in (None, "binary", "json", "time", "wei"):
                with self.assertRaises(ioc.IORefused):
                    sink([{"v": None}], {"name": "t", "columns": {"v": {"data_type": dtype}}})
            table = {"name": "t", "columns": {"v": {"data_type": "decimal"}}}
            with self.assertRaises(ioc.IORefused):
                sink([], dict(table, name="../outside"))
            with self.assertRaises(ValueError):
                sink([{"v": 1}, {"v": Decimal("NaN")}], table)
            self.assertEqual(os.listdir(root), [])
            sink([{"v": 2}], table)
            stream, = readers.read_singer(os.path.join(root, "t.singer.jsonl"))
            self.assertEqual(stream.rows, [{"v": "2"}])

    def test_singer_activation_cannot_mix_versions(self):
        path = os.path.join(self.tmp, "t.singer.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write('{"type":"SCHEMA","stream":"t","schema":{"properties":{"v":{"type":"integer"}}}}\n')
            for v in (1, 2):
                f.write(json.dumps(dict(type="RECORD", stream="t", version=v, record={"v": v})) + "\n")
            f.write('{"type":"ACTIVATE_VERSION","stream":"t","version":2}\n')
        with self.assertRaisesRegex(ioc.IORefused, "ACTIVATE_VERSION"):
            readers.read_singer(path)

    def sink(self, directory):
        import dlt_bridge
        return dlt_bridge._landing_sink(directory)

    def test_append_only_hints_before_open(self):
        for hint, value in (("hard_delete", True), ("dedup_sort", "desc")):
            with self.assertRaisesRegex(ioc.IORefused, hint):
                self.sink(self.tmp)([{"v": 1}], {"name": "t", "columns": {"v": {hint: value}}})
            self.assertFalse(os.path.exists(os.path.join(self.tmp, "t.singer.jsonl")))

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_append_only_shared_pipeline(self):
        import dlt
        import dlt_bridge
        from dlt.pipeline.exceptions import PipelineStepFailed
        for mode, ids, key in (("replace", [1], "id"), ("replace", [], "id"),
                               ("replace", [2], None), ("replace", [1, 3], None),
                               ("merge", [1], "id")):
            with self.subTest(mode=mode, ids=ids, key=key), tempfile.TemporaryDirectory(dir=self.tmp) as root:
                land = os.path.join(root, "land")
                pipeline = dlt.pipeline("append_check", destination=dlt_bridge.landing(land),
                                        pipelines_dir=os.path.join(root, "state"))

                def run(values, disposition):
                    members = dlt.resource([{"id": i} for i in values], name="members",
                                           primary_key=key, write_disposition=disposition)
                    if disposition == "append":
                        pipeline.run(members)
                    else:
                        pipeline.run([dlt.resource([{"v": 1}], name="other"), members])

                run([1], "append")
                run([3], "append")
                path = os.path.join(land, "members.singer.jsonl")
                with open(path, "rb") as f:
                    before = f.read()
                self.assertEqual(before.count(b'"RECORD"'), 2)
                with self.assertRaisesRegex(PipelineStepFailed, "append-only.*" + mode):
                    run(ids, mode)
                self.assertFalse(os.path.exists(os.path.join(land, "other.singer.jsonl")))
                with open(path, "rb") as f:
                    self.assertEqual(before, f.read())

    def test_same_names_cannot_hide_a_changed_declaration(self):
        for change in ({"data_type": "bigint"}, {"primary_key": True}, {"description": "new"},
                       {"data_type": "date"}):
            for restart in (False, True):
                with self.subTest(change=change, restart=restart), tempfile.TemporaryDirectory(dir=self.tmp) as d:
                    sink = self.sink(d)
                    spec = {"data_type": "text"}
                    sink([{"v": "old"}], {"name": "t", "columns": {"v": spec}})
                    if restart:
                        sink = self.sink(d)
                    sink([{"v": None}], {"name": "t", "columns": {"v": {**spec, **change}}})
                    path = os.path.join(d, "t.singer.jsonl")
                    with open(path, encoding="utf-8") as f:
                        self.assertEqual([json.loads(line)["type"] for line in f],
                                         ["SCHEMA", "RECORD", "SCHEMA", "RECORD"])
                    with self.assertRaisesRegex(ioc.IORefused, "changes SCHEMA"):
                        readers.read_singer(path)

    def test_growth_and_reordered_restart(self):
        path = os.path.join(self.tmp, "t.singer.jsonl")
        sink = self.sink(self.tmp)
        cols = {"id": {"data_type": "bigint", "primary_key": True}}
        sink([{"id": 1}], {"name": "t", "columns": cols})
        cols["note"] = {"data_type": "text", "description": "都市"}
        sink([{"id": 2, "note": "ok"}], {"name": "t", "columns": cols})
        with open(path, encoding="utf-8") as f:
            lines = [json.loads(line) for line in f]
        with open(path, "w", encoding="utf-8") as f:
            for msg in lines:
                f.write("  " + json.dumps(msg, sort_keys=True) + "\n")
        self.sink(self.tmp)([{"id": 3}], {"name": "t", "columns": dict(reversed(cols.items()))})
        with open(path, encoding="utf-8") as f:
            self.assertEqual(sum(json.loads(line)["type"] == "SCHEMA" for line in f), 2)
        stream, = readers.read_singer(path)
        self.assertEqual([row.get("note") for row in stream.rows], [None, "ok", None])


@unittest.skipUnless(have("dlt"), "needs dlt")
class Dlt(Base):
    def test_a_dlt_pipeline_lands_in_the_gate(self):
        import dlt
        import dlt_bridge

        @dlt.resource(primary_key="fill_id", name="fills", columns={"paid_amt": {"description": "Amount the plan paid (USD)"}})
        def gen():
            for i in range(1, 6):
                yield {"fill_id": "RX%d" % i, "paid_amt": decimal.Decimal("12.25") * i, "fill_date": dt.date(2026, 1, i)}
        land = os.path.join(self.tmp, "land")
        dlt.pipeline("t_in", destination=dlt_bridge.landing(land), pipelines_dir=os.path.join(self.tmp, ".dlt")).run(gen())
        _u, streams = readers.open_source(land)
        s = streams[0]
        self.assertEqual((s.name, s.key), ("fills", ["fill_id"]))
        self.assertEqual(s.col("paid_amt")["comment"], "Amount the plan paid (USD)")
        self.assertEqual(s.rows[1]["paid_amt"], "24.50")
        _m, rec = self.bring(land)
        self.assertEqual(rec[0]["records"], 5)

    @unittest.skipUnless(have("duckdb"), "needs duckdb")
    def test_send_to_duckdb_reads_back(self):
        self.bring(self.csv_source())
        db = os.path.join(self.tmp, "o.duckdb")
        r = send_out.send(self.store_path, "dlt:duckdb?file=%s&dataset=derpy_out" % db, shape="both", out=os.path.join(self.tmp, "r"))
        self.assertTrue(all(t["read_back_matches"] for t in r["tables"]))
        import duckdb
        con = duckdb.connect(db, read_only=True)
        got = dict(con.execute("SELECT column_name, comment FROM duckdb_columns() WHERE schema_name = 'derpy_out' "
                               "AND table_name = 'fills'").fetchall())
        con.close()
        self.assertTrue(got["fill_date"])                       # dlt's descriptions became database comments
        con = duckdb.connect(db)
        con.execute("CREATE SCHEMA theirs; CREATE TABLE theirs.keep_me (a int)")
        con.close()
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, "dlt:duckdb?file=%s&dataset=theirs" % db, out=os.path.join(self.tmp, "r"))
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, "dlt:duckdb?file=%s&dataset=main" % db, out=os.path.join(self.tmp, "r"))


# ------------------------------------------------------------------------------------------------ Singer SDK tap

@unittest.skipUnless(have("singer_sdk"), "needs singer-sdk")
class SingerTap(Base):
    def test_a_real_sdk_tap_pipes_in(self):
        conf = write(os.path.join(self.tmp, "c.json"), "{}")
        p = subprocess.run([sys.executable, os.path.join(HERE, "fixtures", "tap_provider_directory.py"), "--config", conf],
                           capture_output=True, text=True, check=True)
        f = write(os.path.join(self.tmp, "tap.singer.jsonl"), p.stdout)
        s = readers.read_singer(f)[0]
        self.assertEqual((s.name, s.key, len(s.rows)), ("provider_directory", ["provider_name"], 6))
        self.assertEqual(s.col("contracted_since")["type"], "date")
        self.assertEqual(s.col("accepting_new")["type"], "boolean")
        rows = {r["column"]: r for r in bring_in.plan([s])}
        self.assertEqual((rows["contracted_since"]["status"], rows["contracted_since"]["origin"]), ("approved", "declared"))
        self.assertEqual(rows["contracted_since"]["meaning"], "First day of the provider's current contract")


# ------------------------------------------------------------------------------------------------ Postgres

@unittest.skipUnless(PG, "set DERPY_PG_URL to run the Postgres tests")
class Postgres(Base):
    SCHEMA = "derpy_io_test"

    def setUp(self):
        super().setUp()
        self.psql("DROP SCHEMA IF EXISTS %s CASCADE; DROP SCHEMA IF EXISTS derpy_io_foreign CASCADE;" % self.SCHEMA)

    def tearDown(self):
        self.psql("DROP SCHEMA IF EXISTS %s CASCADE; DROP SCHEMA IF EXISTS derpy_io_foreign CASCADE;" % self.SCHEMA)
        super().tearDown()

    def psql(self, sql):
        libpq, env = send_out._pg_env_and_url(PG)
        return subprocess.run(["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-d", libpq, "-c", sql],
                              capture_output=True, text=True, env=env, check=True).stdout

    def url(self, schema=None):
        return PG + ("&" if "?" in PG else "?") + "schema=" + (schema or self.SCHEMA)

    def test_export_reads_back_and_t1_sees_the_meanings(self):
        SendOut.loaded(self)
        r = send_out.send(self.store_path, self.url(), shape="both", out=os.path.join(self.tmp, "r"))
        self.assertTrue(all(t["read_back_matches"] for t in r["tables"]))
        import dbconnect as dbc
        cat = dbc.catalog(dbc.connect(self.url()))
        fills = [t for t in cat["tables"] if t["name"] == "fills"][0]
        self.assertEqual({c["name"]: c["comment"] for c in fills["columns"]}["paid_amt"], "Amount the plan paid (USD)")
        self.assertEqual(fills["primary_key"], ["id"])
        # the password never reaches the receipt
        pw = (PG.split("@")[0].split(":")[-1]) if "@" in PG else None
        if pw:
            self.assertNotIn(pw, open(os.path.join(self.tmp, "r", "receipt.json")).read())
        self.assertFalse(glob.glob(os.path.join(self.tmp, "r", "*.sql")))

    def test_someone_elses_schema_and_public_are_refused(self):
        SendOut.loaded(self)
        self.psql("CREATE SCHEMA derpy_io_foreign; CREATE TABLE derpy_io_foreign.keep_me (a int);")
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, self.url("derpy_io_foreign"), out=os.path.join(self.tmp, "r"))
        self.assertEqual(self.psql("SELECT count(*) FROM derpy_io_foreign.keep_me").strip(), "0")
        for system in ("public", "pg_catalog", "information_schema"):     # refused by name, before anything connects
            with self.assertRaisesRegex(ioc.IORefused, "never writes to public or a system schema"):
                send_out.send(self.store_path, self.url(system), out=os.path.join(self.tmp, "r"))

    def test_an_empty_schema_someone_else_made_and_a_foreign_table_inside_ours_are_refused(self):
        SendOut.loaded(self)
        self.psql("CREATE SCHEMA derpy_io_foreign;")
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, self.url("derpy_io_foreign"), out=os.path.join(self.tmp, "r"))
        send_out.send(self.store_path, self.url(), out=os.path.join(self.tmp, "r"))
        self.psql("DROP TABLE %s.fills; CREATE TABLE %s.fills (theirs int); INSERT INTO %s.fills VALUES (1);" % ((self.SCHEMA,) * 3))
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, self.url(), out=os.path.join(self.tmp, "r"))
        self.assertEqual(self.psql("SELECT theirs FROM %s.fills" % self.SCHEMA).strip(), "1")

    def test_a_failed_export_changes_nothing(self):
        SendOut.loaded(self)
        send_out.send(self.store_path, self.url(), out=os.path.join(self.tmp, "r"))
        before = self.psql("SELECT count(*) FROM %s.fills" % self.SCHEMA)
        bad = send_out.Table("fills", [("id", "string"), ("n", "int64")], [{"id": "a", "n": "not a number"}], key=["id"])
        with self.assertRaises(ioc.IORefused):
            send_out.write_postgres([bad], self.url(), self.tmp)
        self.assertEqual(self.psql("SELECT count(*) FROM %s.fills" % self.SCHEMA), before)
        self.assertFalse(glob.glob(os.path.join(self.tmp, "**", "*.sql"), recursive=True))     # the data never touched disk
        self.assertEqual(self.psql("SELECT count(*) FROM information_schema.columns WHERE table_schema = '%s' "
                                   "AND table_name = 'fills' AND column_name = 'n'" % self.SCHEMA).strip(), "0")

    def test_warehouse_in_read_only(self):
        self.psql("CREATE SCHEMA derpy_io_foreign; CREATE TABLE derpy_io_foreign.fills (fill_id text PRIMARY KEY, paid_amt numeric(12,2));"
                  "COMMENT ON COLUMN derpy_io_foreign.fills.paid_amt IS 'Amount the plan paid (USD)';"
                  "INSERT INTO derpy_io_foreign.fills VALUES ('RX1', 12.50), ('RX2', 7.25);")
        _u, streams = readers.open_source(self.url("derpy_io_foreign"))
        rows = {r["column"]: r for r in bring_in.plan(streams)}
        self.assertEqual((rows["fill_id"]["status"], rows["paid_amt"]["status"]), ("approved", "approved"))   # both declared
        _m, rec = self.bring(self.url("derpy_io_foreign"), approvals=[])
        self.assertEqual(rec[0]["admitted"], 4)      # two values, and the key's meaning and type
        import dbconnect as dbc
        with self.assertRaises(Exception):
            dbc.connect(self.url("derpy_io_foreign"))._raw("INSERT INTO derpy_io_foreign.fills VALUES ('RX3', 1)")

    @unittest.skipUnless(have("dlt") and have("psycopg2"), "needs dlt[postgres]")
    def test_dlt_to_postgres(self):
        self.bring(self.csv_source())
        os.environ["DESTINATION__POSTGRES__CREDENTIALS"] = PG.split("?")[0]
        r = send_out.send(self.store_path, "dlt:postgres?dataset=%s" % self.SCHEMA, out=os.path.join(self.tmp, "r"))
        self.assertTrue(all(t["read_back_matches"] for t in r["tables"]))
        import dbconnect as dbc
        fills = [t for t in dbc.catalog(dbc.connect(self.url()))["tables"] if t["name"] == "fills"][0]
        self.assertTrue({c["name"]: c["comment"] for c in fills["columns"]}["fill_date"])           # meanings reach T1
        send_out.send(self.store_path, "dlt:postgres?dataset=%s" % self.SCHEMA, out=os.path.join(self.tmp, "r"))   # ours: again is fine
        self.psql("CREATE SCHEMA derpy_io_foreign; CREATE TABLE derpy_io_foreign.keep_me (a int);")
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, "dlt:postgres?dataset=derpy_io_foreign", out=os.path.join(self.tmp, "r"))
        with self.assertRaises(ioc.IORefused):
            send_out.send(self.store_path, "dlt:postgres?dataset=public", out=os.path.join(self.tmp, "r"))


class C97Round2(Base):
    """C97R2-09 (Antigravity, master 228d5b77), written from its replay before the fix."""
    t0, t1 = "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"

    def store(self):
        import semantic_layer as sl
        c = ioc.open_store(self.store_path)
        sl.install(c, self.t0)
        for i, (name, typ) in enumerate((("claim_paid_amt", "decimal"), ("id", "text"), ("plan", "text"), ("derpy_status", "text"))):
            sl.admit_rows(c, "t%d" % i, [("term:" + name, "meaning", name + " meaning"), ("term:" + name, "type", typ),
                                         ("term:" + name, "owner", "test")] + ([("term:" + name, "unit", "USD")] if typ == "decimal" else []), self.t0)
        return c, sl

    def test_kinds_keeps_the_dictionary_rows_of_shortened_columns(self):
        c, sl = self.store()
        sl.admit_rows(c, "d1", [("claim:1", "claim_paid_amt", "100")], self.t0, origin="observed", source="s1")
        tabs = send_out.select(c, shape="wide", kinds=["claim"])
        claim = next(t for t in tabs if t.name == "claim")
        self.assertIn("paid_amt", claim.names)
        self.assertIn("claim_paid_amt", [r["attr"] for r in next(t for t in tabs if t.name == "derpy_dictionary").rows])

    def test_an_attribute_named_id_or_derpy_status_keeps_its_value(self):
        c, sl = self.store()
        sl.admit_rows(c, "d1", [("item:1", "id", "ATTR_ID_VAL"), ("item:1", "derpy_status", "mine")], self.t0, origin="observed", source="s1")
        item = next(t for t in send_out.select(c, shape="wide", kinds=["item"]) if t.name == "item")
        self.assertEqual(len(item.names), len(set(item.names)), item.names)
        row = item.rows[0]
        self.assertEqual(row["id"], "1")
        self.assertIn("ATTR_ID_VAL", row.values())
        self.assertIn("mine", row.values())
        self.assertIsNone(row["derpy_status"])
        out = os.path.join(self.tmp, "out.sqlite")
        send_out.write_sqlite(send_out.select(c, shape="wide", kinds=["item"]), out)
        os.remove(out)   # the handle is closed (on Windows an open one refuses this)

    def test_a_failed_sqlite_write_closes_its_handle(self):
        out = os.path.join(self.tmp, "bad.sqlite")
        bad = send_out.Table("t", [("a", "string"), ("a", "string")], [{"a": 1}])
        # PR 142 turns SQLite errors into a refusal at the boundary; the handle must still close either way
        with self.assertRaises((sqlite3.Error, ioc.IORefused)):
            send_out.write_sqlite([bad], out)
        opened = []
        real = sqlite3.connect

        def spy(*a, **kw):
            opened.append(real(*a, **kw))
            return opened[-1]
        with mock.patch.object(sqlite3, "connect", spy):
            with self.assertRaises((sqlite3.Error, ioc.IORefused)):
                send_out.write_sqlite([bad], out)
        with self.assertRaises(sqlite3.ProgrammingError):   # closed
            opened[0].execute("SELECT 1")

    def test_an_undated_value_does_not_silently_replace_a_dated_one(self):
        c, sl = self.store()
        sl.admit_rows(c, "d1", [("claim:1", "plan", "DatedPlan", "2026-06-01", "2026-06-30")], self.t0, origin="observed", source="s1")
        sl.admit_rows(c, "d2", [("claim:1", "plan", "UndatedPlan", None, None)], self.t1, origin="observed", source="s2")
        claim = next(t for t in send_out.select(c, shape="wide", kinds=["claim"]) if t.name == "claim")
        row = claim.rows[0]
        self.assertIn("plan", row["derpy_status"] or "", row)
        with self.assertRaises(ioc.IORefused):
            send_out.select(c, shape="wide", kinds=["claim"], approved_only=True)

    def _terms(self, c, sl, names):
        for i, name in enumerate(names):
            sl.admit_rows(c, "tx%d" % i, [("term:" + name, "meaning", name + " meaning"), ("term:" + name, "type", "text"),
                                          ("term:" + name, "owner", "test")], self.t0)

    def test_pr125_ag02_names_compare_as_the_destination_compares_them(self):
        # PR125-AG-02 (Antigravity; Codex): 'ID', 'DERPY_STATUS', 'item_Id' or 'plan' beside 'PLAN' went out as a
        # second column SQLite reads as the same name: duplicate column name
        for kind, pairs in (("a", [("ID", "v1")]), ("b", [("DERPY_STATUS", "v2")]), ("item", [("item_Id", "v3")]),
                            ("c", [("plan", "Gold"), ("PLAN", "GOLD")])):
            self.store_path = os.path.join(self.tmp, "store-%s.db" % kind)   # a fresh store per case
            c, sl = self.store()
            self._terms(c, sl, [n for n, _ in pairs])
            sl.admit_rows(c, "d-" + kind, [(kind + ":1", n, v) for n, v in pairs], self.t0, origin="observed", source="s1")
            tab = next(t for t in send_out.select(c, shape="wide", kinds=[kind]) if t.name == kind)
            folded = [n.casefold() for n in tab.names]
            self.assertEqual(len(folded), len(set(folded)), tab.names)
            for _, v in pairs:
                self.assertIn(v, tab.rows[0].values())
            out = os.path.join(self.tmp, kind + ".sqlite")
            send_out.write_sqlite([tab], out)
            os.remove(out)
            c.close()

    def test_pr125_ag03_suffixes_go_on_until_one_is_free(self):
        # PR125-AG-03: id, item_id and item_id_2..item_id_99 used every numbered name range(2, 100) offered: KeyError 'id'
        c, sl = self.store()
        names = ["id", "item_id"] + ["item_id_%d" % n for n in range(2, 100)]
        self._terms(c, sl, names)
        sl.admit_rows(c, "d1", [("item:1", n, "v" + n) for n in names], self.t0, origin="observed", source="s1")
        tab = next(t for t in send_out.select(c, shape="wide", kinds=["item"]) if t.name == "item")
        self.assertEqual(len(tab.names), len(set(n.casefold() for n in tab.names)))
        self.assertEqual(sorted(v for kk, v in tab.rows[0].items() if kk not in ("id", "derpy_status")), sorted("v" + n for n in names))


class UTF8LocaleSafety(Base):
    """Non-ASCII UTF-8 round-trips cleanly even when Python's default locale encoding is ASCII or cp1252."""

    def test_utf8_roundtrip_under_non_utf8_default_locale(self):
        script = r"""# -*- coding: utf-8 -*-
import csv, json, os, sys
sys.path.insert(0, sys.argv[1])
tmp = sys.argv[2]
force_ascii_fs = len(sys.argv) > 3 and sys.argv[3] == "ascii-fs"
import bring_in, dlt_bridge, io_core as ioc, readers, send_out

if force_ascii_fs:
    can_utf8_fs = False
else:
    try:
        os.fsencode("データ")
        can_utf8_fs = True
    except UnicodeEncodeError:
        can_utf8_fs = False

# 1. read_levels with non-ASCII UTF-8 text
levels_p = os.path.join(tmp, "levels.csv")
with open(levels_p, "w", encoding="utf-8", newline="") as f:
    f.write("order,level,label,meaning,action\n1,virtual,仮想,意味の説明,操作\n")
lvls = bring_in.read_levels(levels_p)
assert lvls[0]["label"] == "仮想" and lvls[0]["meaning"] == "意味の説明", lvls

# 2. CSV source with Japanese column/values (and Japanese dir when fs encoding allows),
#    CLI plan (writes mapping.csv + review.md), approve, load (records delivery)
src_dir = os.path.join(tmp, "データ" if can_utf8_fs else "data")
os.makedirs(src_dir, exist_ok=True)
src = os.path.join(src_dir, "patients.csv")
with open(src, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["member_id", "city", "患者名"])
    w.writerow(["M1", "東京都", "田中太郎"])
    w.writerow(["M2", "大阪市", "佐藤花子"])

plan_dir = os.path.join(tmp, "plan")
assert bring_in.main(["plan", src, plan_dir]) == 0
mpath = os.path.join(plan_dir, "mapping.csv")
with open(os.path.join(plan_dir, "review.md"), encoding="utf-8") as f:
    rev = f.read()
    assert "患者名" in rev and "city" in rev, rev
    if can_utf8_fs:
        assert "データ" in rev, rev

bring_in.approve(mpath, "patients.member_id", by="tester", role="key")
bring_in.approve(mpath, "patients.city", by="tester", attr="city", meaning="都市名（日本語）", type="text")
bring_in.approve(mpath, "patients.患者名", by="tester", attr="patient_name", meaning="備考・氏名", type="text")

mapping = ioc.read_mapping(mpath)
assert mapping[("patients", "city")]["meaning"] == "都市名（日本語）", mapping
assert mapping[("patients", "患者名")]["meaning"] == "備考・氏名", mapping

store = os.path.join(tmp, "store.db")
load_dir = os.path.join(tmp, "load")
os.makedirs(load_dir, exist_ok=True)
bring_in.load(src, mpath, store, out_dir=load_dir)
deliveries = bring_in.read_deliveries(mpath)
assert len(deliveries) == 1 and deliveries[0]["stream"] == "patients", deliveries
assert "患者名" in deliveries[0]["columns"], deliveries

# 3. Record delivery with non-ASCII source string, column names, and batch
jp_src = os.path.join(tmp, "配信_日本語.csv" if can_utf8_fs else "delivery_jp.csv")
with open(jp_src, "w", encoding="utf-8", newline="") as f:
    f.write("id,患者名\n1,高橋\n")
_u, jp_streams = readers.open_source(jp_src)
recorded_source = jp_src if can_utf8_fs else "https://example.invalid/配信_日本語.csv"
bring_in.record_delivery(mpath, recorded_source, jp_streams[0], {"batch": "b-日本語"}, ioc.NOW)
deliveries2 = bring_in.read_deliveries(mpath)
assert any(
    "配信_日本語.csv" in d["source"] and "患者名" in d["columns"] and d["batch"] == "b-日本語"
    for d in deliveries2
), deliveries2

# 4. CSV, JSONL, and Singer exports + CSVW sidecar read-back
csv_out = os.path.join(tmp, "out_csv")
r_csv = send_out.send(store, "csv:" + csv_out, out=os.path.join(tmp, "r_csv"))
assert all(t["read_back_matches"] for t in r_csv["tables"]), r_csv
csv_files = [p for p in r_csv["files"] if p.endswith(".csv") and not os.path.basename(p).startswith("derpy_")]
assert len(csv_files) == 1, r_csv["files"]
_u2, back_streams = readers.open_source(os.path.join(csv_out, csv_files[0]))
vals = {r["city"] for r in back_streams[0].rows}
assert vals == {"東京都", "大阪市"}, vals
names = {r["patient_name"] for r in back_streams[0].rows}
assert names == {"田中太郎", "佐藤花子"}, names
notes = {c["name"]: c.get("comment") for c in back_streams[0].columns}
assert notes.get("city") == "都市名（日本語）", notes
assert notes.get("patient_name") == "備考・氏名", notes

jl_out = os.path.join(tmp, "out_jl")
r_jl = send_out.send(store, "jsonl:" + jl_out, out=os.path.join(tmp, "r_jl"))
assert all(t["read_back_matches"] for t in r_jl["tables"]), r_jl

singer_p = os.path.join(tmp, "out.singer.jsonl")
r_sg = send_out.send(store, "singer:" + singer_p, out=os.path.join(tmp, "r_sg"))
assert all(t["read_back_matches"] for t in r_sg["tables"]), r_sg
jp_singer = os.path.join(tmp, "jp.singer.jsonl")
with open(jp_singer, "w", encoding="utf-8") as f:
    f.write(json.dumps({"type": "SCHEMA", "stream": "jp", "schema": {"properties": {"都市": {"type": "string", "description": "都市名"}}}}, ensure_ascii=False) + "\n")
assert dlt_bridge._last_schema(jp_singer)["schema"]["properties"]["都市"]["description"] == "都市名"

# 5. Airbyte catalog JSON with non-ASCII description
cat_p = os.path.join(tmp, "catalog.json")
ab_p = os.path.join(tmp, "records.jsonl")
ioc.write_json(cat_p, {"streams": [{"name": "items", "json_schema": {"properties": {"name": {"type": "string", "description": "商品名"}}}}]})
with open(ab_p, "w", encoding="utf-8") as f:
    f.write(json.dumps({"type": "RECORD", "record": {"stream": "items", "data": {"name": "緑茶"}}}, ensure_ascii=False) + "\n")
_u3, ab_streams = readers.open_source("airbyte:" + ab_p + "?catalog=" + cat_p)
assert ab_streams[0].rows[0]["name"] == "緑茶"
ab_notes = {c["name"]: c.get("comment") for c in ab_streams[0].columns}
assert ab_notes.get("name") == "商品名", ab_notes
print("UTF8_OK")
"""
        probe_path = os.path.join(self.tmp, "utf8_locale_probe.py")
        with open(probe_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(script)
        cases = [
            ("c_locale", dict(os.environ, PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C", LANG="C"), []),
            ("c_locale_ascii_fs", dict(os.environ, PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C", LANG="C"), ["ascii-fs"]),
            ("utf8_locale", dict(os.environ, PYTHONUTF8="1"), []),
        ]
        for name, env, extra in cases:
            run_tmp = os.path.join(self.tmp, name)
            os.makedirs(run_tmp, exist_ok=True)
            r = subprocess.run([sys.executable, probe_path, HERE, run_tmp] + extra,
                               env=env, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, "%s failed:\n%s\n%s" % (name, r.stdout, r.stderr))
            self.assertIn("UTF8_OK", r.stdout, name)


# ------------------------------------------------------------------------------------------------ C89 dlt (open)

class C89DltLanding(Base):
    """C89 failing-first tests for the breaks PR 90 (455d1e3d) leaves open: E3 (a type change becomes a new
    variant column the gate auto-approves) and E4 (a failed dlt load still lands rows). PR 90's
    test_append_only_shared_pipeline already covers E1 and E5 (replace and merge). Cases:
    Discussions/2026-12-31-c89-dlt-landing-recheck-claude-derpy.md."""

    VARIANT = "amt▶v_text"     # dlt's own name for the text variant of amt under naming_convention="direct"

    def sink(self, directory):
        import dlt_bridge
        if hasattr(dlt_bridge, "_landing_sink"):
            return dlt_bridge._landing_sink(directory)
        fake = mock.Mock()
        fake.destination.side_effect = lambda fn, **kw: lambda: fn
        with mock.patch.dict(sys.modules, {"dlt": fake}):
            return dlt_bridge.landing(directory)

    @staticmethod
    def files(directory):
        if not os.path.isdir(directory):
            return {}
        out = {}
        for name in sorted(os.listdir(directory)):
            with open(os.path.join(directory, name), "rb") as f:
                out[name] = f.read()
        return out

    def pipeline(self, root):
        import dlt
        import dlt_bridge
        return dlt.pipeline("c89", destination=dlt_bridge.landing(os.path.join(root, "land")),
                            pipelines_dir=os.path.join(root, "state"))

    def test_e1_e5_non_append_dispositions_refused_before_writing(self):
        cols = {"id": {"data_type": "bigint", "primary_key": True}}
        for mode in ("replace", "merge"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir=self.tmp) as d:
                with self.assertRaisesRegex(ioc.IORefused, "append-only.*" + mode):
                    self.sink(d)([{"id": 1}], {"name": "t", "write_disposition": mode, "columns": cols})
                self.assertEqual(self.files(d), {})

    def test_e3_variant_column_is_refused_before_writing(self):
        cols = {"id": {"data_type": "bigint", "primary_key": True, "nullable": False},
                "amt": {"data_type": "bigint", "nullable": True}}
        variant = dict(cols, **{self.VARIANT: {"data_type": "text", "nullable": True, "variant": True,
                                               "description": "Variant of column %s generated by dlt" % self.VARIANT}})
        with tempfile.TemporaryDirectory(dir=self.tmp) as d:
            with self.assertRaisesRegex(ioc.IORefused, "variant"):
                self.sink(d)([{"id": 2, self.VARIANT: "ten"}], {"name": "t", "columns": variant})
            self.assertEqual(self.files(d), {})
        with tempfile.TemporaryDirectory(dir=self.tmp) as d:     # control: a plain new nullable column still lands
            grown = dict(cols, note={"data_type": "text", "nullable": True})
            self.sink(d)([{"id": 2, "note": "ok"}], {"name": "t", "columns": grown})
            stream, = readers.read_singer(os.path.join(d, "t.singer.jsonl"))
            self.assertEqual(stream.rows[0]["note"], "ok")

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e3_a_type_change_is_refused_not_a_new_term(self):
        from dlt.pipeline.exceptions import PipelineStepFailed
        with tempfile.TemporaryDirectory(dir=self.tmp) as root:
            import dlt
            p = self.pipeline(root)
            p.run(dlt.resource([{"id": 1, "amt": 10}], name="t", primary_key="id"))
            land = os.path.join(root, "land")
            before = self.files(land)
            with self.assertRaisesRegex(PipelineStepFailed, "variant"):
                p.run(dlt.resource([{"id": 2, "amt": "ten"}], name="t", primary_key="id"))
            self.assertEqual(self.files(land), before)
            stream, = readers.read_singer(os.path.join(land, "t.singer.jsonl"))
            self.assertEqual([c["name"] for c in stream.columns], ["id", "amt"])
            self.assertEqual(len(stream.rows), 1)

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_a_failed_load_leaves_every_landing_file_as_it_was(self):
        import dlt
        from dlt.pipeline.exceptions import PipelineStepFailed
        big = [{"id": i, "amt": decimal.Decimal(i)} for i in range(1, 601)]     # more than one 500-row batch
        bad_late = [dict(r) for r in big]
        bad_late[-1]["amt"] = decimal.Decimal("NaN")                           # only the second batch fails
        cases = (
            ("later batch fails", lambda: [dlt.resource(bad_late, name="t", primary_key="id")]),
            ("sibling table fails", lambda: [dlt.resource([{"id": 1, "amt": decimal.Decimal(1)}], name="t",
                                                          primary_key="id"),
                                             dlt.resource([{"id": 1, "blob": b"\x00\xff"}], name="b",
                                                          primary_key="id")]),
        )
        for label, resources in cases:
            with self.subTest(label), tempfile.TemporaryDirectory(dir=self.tmp) as root:
                p = self.pipeline(root)
                p.run(dlt.resource([{"id": 0, "amt": decimal.Decimal(0)}], name="t", primary_key="id"))
                land = os.path.join(root, "land")
                before = self.files(land)
                with self.assertRaises(PipelineStepFailed):
                    p.run(resources())
                self.assertEqual(self.files(land), before)
        with tempfile.TemporaryDirectory(dir=self.tmp) as root:                # control: a clean 600-row load lands
            self.pipeline(root).run(dlt.resource(big, name="t", primary_key="id"))
            stream, = readers.read_singer(os.path.join(root, "land", "t.singer.jsonl"))
            self.assertEqual(len(stream.rows), 600)

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_failed_load_never_commits_and_subsequent_clean_load_succeeds(self):
        import dlt
        from dlt.pipeline.exceptions import PipelineStepFailed
        with tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            p.run(dlt.resource([{"id": 1, "amt": decimal.Decimal(10)}], name="t", primary_key="id"))
            land = os.path.join(root, "land")
            before = self.files(land)
            with self.assertRaises(PipelineStepFailed):
                p.run([dlt.resource([{"id": 2, "amt": decimal.Decimal(20)}], name="t", primary_key="id"),
                       dlt.resource([{"id": 1, "blob": b"\x00"}], name="b", primary_key="id")])
            self.assertEqual(self.files(land), before)
            # Re-running load on the failed pending package still leaves landing files byte-identical.
            with self.assertRaises(PipelineStepFailed):
                p.load()
            self.assertEqual(self.files(land), before)
            # Recovery: after aborting the failed pending package, a clean load lands only its own rows.
            (p.abort_packages if hasattr(p, "abort_packages") else p.drop_pending_packages)()
            p.run(dlt.resource([{"id": 3, "amt": decimal.Decimal(30)}], name="t", primary_key="id"))
            stream, = readers.read_singer(os.path.join(land, "t.singer.jsonl"))
            self.assertEqual([(r["id"], r["amt"]) for r in stream.rows], [("1", "10"), ("3", "30")])
            self.assertFalse(os.path.exists(os.path.join(land, "b.singer.jsonl")))

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_commit_retry_delivers_or_refuses(self):
        import dlt
        import dlt_bridge
        from dlt.pipeline.exceptions import PipelineStepFailed
        with tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            before = self.files(land)

            def fail_append(path, mode="r", *args, **kwargs):
                if mode == "ab":
                    raise OSError("synthetic append failure")
                return open(path, mode, *args, **kwargs)

            with mock.patch.object(dlt_bridge, "open", fail_append, create=True):
                with self.assertRaises(PipelineStepFailed):
                    p.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
            self.assertEqual(self.files(land), before)
            pending = p.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            try:
                info = p.load()
            except PipelineStepFailed:
                self.assertEqual(self.files(land), before)
                self.assertEqual(p.list_normalized_load_packages(), pending)
                return
            self.assertEqual(info.loads_ids, pending)
            stream, = readers.read_singer(os.path.join(land, "t.singer.jsonl"))
            self.assertEqual([r["id"] for r in stream.rows], ["0", "1", "2"])

    def test_e4_partial_write_restores_current_target(self):
        import dlt_bridge
        table = {"name": "t", "columns": {"id": {"data_type": "bigint", "primary_key": True}}}

        def partial(path, mode="r", *args, **kwargs):
            f = open(path, mode, *args, **kwargs)
            if mode != "ab":
                return f
            write = f.write

            def interrupt(payload):
                write(payload[:8])
                raise OSError("interrupted append")

            f.write = interrupt
            return f

        for existing in (True, False):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory(dir=self.tmp) as root:
                if existing:
                    self.sink(root)([{"id": 0}], table)
                before = self.files(root)
                stage = dlt_bridge._LoadStage(root)
                stage.add("L", "j", 0, *dlt_bridge._encode_batch([{"id": 1}], table))
                with mock.patch.object(dlt_bridge, "open", partial, create=True):
                    with self.assertRaisesRegex(OSError, "interrupted append"):
                        stage.commit("L")
                self.assertEqual(self.files(root), before)

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_fresh_destination_recovers_pending_package_and_refuses_missing_job(self):
        import dlt
        import dlt_bridge
        from dlt.pipeline.exceptions import PipelineStepFailed

        def fail_append(path, mode="r", *args, **kwargs):
            if mode == "ab":
                raise OSError("synthetic append failure")
            return open(path, mode, *args, **kwargs)

        with self.subTest("restart recovers multi-batch and sibling table"), tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            before = self.files(land)
            with mock.patch.object(dlt_bridge, "open", fail_append, create=True):
                with self.assertRaises(PipelineStepFailed):
                    p.run([
                        dlt.resource([{"id": i} for i in range(1, 601)], name="t", primary_key="id"),
                        dlt.resource([{"id": 10}], name="u", primary_key="id"),
                    ])
            self.assertEqual(self.files(land), before)
            pending = p.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            # Brand-new destination and pipeline instance simulating a full process restart.
            p2 = self.pipeline(root)
            info = p2.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            t_stream, = readers.read_singer(os.path.join(land, "t.singer.jsonl"))
            u_stream, = readers.read_singer(os.path.join(land, "u.singer.jsonl"))
            self.assertEqual([r["id"] for r in t_stream.rows], [str(i) for i in range(601)])
            self.assertEqual([r["id"] for r in u_stream.rows], ["10"])

        with self.subTest("restart refuses when completed job file is missing"), tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            before = self.files(land)
            with mock.patch.object(dlt_bridge, "open", fail_append, create=True):
                with self.assertRaises(PipelineStepFailed):
                    p.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
            pending = p.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            completed_dir = os.path.join(root, "state", "c89", "load", "normalized", pending[0], "completed_jobs")
            for fname in os.listdir(completed_dir):
                if fname.startswith("t."):
                    os.unlink(os.path.join(completed_dir, fname))
            p2 = self.pipeline(root)
            with self.assertRaisesRegex(PipelineStepFailed, "missing staged job data"):
                p2.load()
            self.assertEqual(self.files(land), before)
            self.assertEqual(p2.list_normalized_load_packages(), pending)

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_genuinely_empty_load_succeeds_without_false_refusal(self):
        import dlt
        from dlt.common.storages.load_storage import LoadStorage
        from dlt.pipeline.exceptions import PipelineStepFailed
        with tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            before = self.files(land)
            p.run(dlt.resource([], name="t", primary_key="id"))
            self.assertEqual(self.files(land), before)
            self.assertEqual(p.list_normalized_load_packages(), [])
            p2 = self.pipeline(root)
            p2.run(dlt.resource([], name="empty_tbl", primary_key="id"))
            self.assertEqual(self.files(land), before)
            self.assertFalse(os.path.exists(os.path.join(land, "empty_tbl.singer.jsonl")))
            self.assertEqual(p2.list_normalized_load_packages(), [])
            # State-only empty load actually executes complete_load(load_id) with zero data tables.
            @dlt.resource(name="t", primary_key="id")
            def empty_with_state(cursor):
                dlt.current.resource_state()["cursor"] = cursor
                if False:
                    yield {"id": 0}

            p2.run(empty_with_state(1))
            self.assertEqual(self.files(land), before)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            # Archive failure on a state-only empty load package also recovers cleanly.
            with mock.patch.object(LoadStorage, "complete_load_package",
                                   side_effect=OSError("synthetic archive failure")):
                with self.assertRaisesRegex(PipelineStepFailed, "synthetic archive failure"):
                    p2.run(empty_with_state(2))
            pending = p2.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            p3 = self.pipeline(root)
            info = p3.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p3.list_normalized_load_packages(), [])
            self.assertEqual(self.files(land), before)

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_archive_failure_restart_does_not_duplicate_and_distinct_load_appends(self):
        import dlt
        from dlt.common.storages.load_package import PackageStorage
        from dlt.common.storages.load_storage import LoadStorage
        from dlt.pipeline.exceptions import PipelineStepFailed

        with self.subTest("archive failure after commit does not duplicate on restart"), \
                tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            with mock.patch.object(LoadStorage, "complete_load_package",
                                   side_effect=OSError("synthetic archive failure")):
                with self.assertRaisesRegex(PipelineStepFailed, "synthetic archive failure"):
                    p.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
            pending = p.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            t_path = os.path.join(land, "t.singer.jsonl")
            self.assertEqual([r["id"] for r in readers.read_singer(t_path)[0].rows], ["0", "1", "2"])
            # Brand-new destination and pipeline instance simulating a full process restart.
            p2 = self.pipeline(root)
            info = p2.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            self.assertEqual([r["id"] for r in readers.read_singer(t_path)[0].rows], ["0", "1", "2"])
            # A distinct load with identical rows must still append.
            p2.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
            self.assertEqual(p2.list_normalized_load_packages(), [])
            self.assertEqual([r["id"] for r in readers.read_singer(t_path)[0].rows], ["0", "1", "2", "1", "2"])

        with self.subTest("post-write state save failure verifies committed files without duplicating"), \
                tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            real_save = PackageStorage.save_load_package_state

            def fail_committed_save(storage_self, load_id, state):
                commit = state.get("derpybase_landing_commit")
                if isinstance(commit, dict) and commit.get("status") == "committed":
                    raise OSError("synthetic committed-state save failure")
                return real_save(storage_self, load_id, state)

            with mock.patch.object(PackageStorage, "save_load_package_state", fail_committed_save):
                with self.assertRaisesRegex(PipelineStepFailed, "synthetic committed-state save failure"):
                    p.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
            pending = p.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            t_path = os.path.join(land, "t.singer.jsonl")
            self.assertEqual([r["id"] for r in readers.read_singer(t_path)[0].rows], ["0", "1", "2"])
            p2 = self.pipeline(root)
            info = p2.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            self.assertEqual([r["id"] for r in readers.read_singer(t_path)[0].rows], ["0", "1", "2"])

        with self.subTest("pre-write intent save failure leaves files untouched and recovers cleanly"), \
                tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            before = self.files(land)
            real_save = PackageStorage.save_load_package_state

            def fail_intent_save(storage_self, load_id, state):
                if "derpybase_landing_commit" in state:
                    raise OSError("synthetic intent save failure")
                return real_save(storage_self, load_id, state)

            with mock.patch.object(PackageStorage, "save_load_package_state", fail_intent_save):
                with self.assertRaisesRegex(PipelineStepFailed, "synthetic intent save failure"):
                    p.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
            self.assertEqual(self.files(land), before)
            pending = p.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            p2 = self.pipeline(root)
            info = p2.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            t_path = os.path.join(land, "t.singer.jsonl")
            self.assertEqual([r["id"] for r in readers.read_singer(t_path)[0].rows], ["0", "1", "2"])

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_restart_between_sibling_writes_and_mid_write_partial(self):
        import dlt
        env = dict(os.environ, RUNTIME__DLTHUB_TELEMETRY="false")
        dlt_root = os.path.dirname(os.path.dirname(dlt.__file__))
        py_path = os.pathsep.join(p for p in [HERE, dlt_root, env.get("PYTHONPATH", "")] if p)
        env["PYTHONPATH"] = py_path

        with self.subTest("hard crash between sibling writes with schema growth recovers once"), \
                tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="a", primary_key="id"))
            crash_script = (
                "import os, sys, dlt, dlt_bridge\n"
                "root = sys.argv[1]\n"
                "real_open = open\n"
                "def crash_on_b(path, mode='r', *a, **kw):\n"
                "    if mode == 'ab' and os.path.basename(path) == 'b.singer.jsonl':\n"
                "        os._exit(42)\n"
                "    return real_open(path, mode, *a, **kw)\n"
                "dlt_bridge.open = crash_on_b\n"
                "p = dlt.pipeline('c89', destination=dlt_bridge.landing(os.path.join(root, 'land')), "
                "pipelines_dir=os.path.join(root, 'state'))\n"
                "p.run([\n"
                "    dlt.resource([{'id': 1, 'note': 'grown'}, {'id': 2, 'note': 'ok'}], name='a', primary_key='id'),\n"
                "    dlt.resource([{'id': 10}, {'id': 20}], name='b', primary_key='id'),\n"
                "])\n"
            )
            r = subprocess.run([sys.executable, "-c", crash_script, root], env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 42, r.stderr)
            a_path = os.path.join(land, "a.singer.jsonl")
            b_path = os.path.join(land, "b.singer.jsonl")
            self.assertTrue(os.path.isfile(a_path))
            self.assertFalse(os.path.exists(b_path))
            self.assertEqual([row["id"] for row in readers.read_singer(a_path)[0].rows], ["0", "1", "2"])
            p2 = self.pipeline(root)
            pending = p2.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            info = p2.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            a_stream, = readers.read_singer(a_path)
            b_stream, = readers.read_singer(b_path)
            self.assertEqual([(row["id"], row["note"]) for row in a_stream.rows],
                             [("0", None), ("1", "grown"), ("2", "ok")])
            self.assertEqual([row["id"] for row in b_stream.rows], ["10", "20"])

        with self.subTest("hard crash mid-write truncates partial prefix and commits cleanly"), \
                tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            t_path = os.path.join(land, "t.singer.jsonl")
            old_size = os.path.getsize(t_path)
            crash_script = (
                "import os, sys, dlt, dlt_bridge\n"
                "root = sys.argv[1]\n"
                "real_open = open\n"
                "def partial_crash(path, mode='r', *a, **kw):\n"
                "    f = real_open(path, mode, *a, **kw)\n"
                "    if mode != 'ab':\n"
                "        return f\n"
                "    orig_write = f.write\n"
                "    def boom(data):\n"
                "        orig_write(data[:10])\n"
                "        f.flush()\n"
                "        os._exit(43)\n"
                "    f.write = boom\n"
                "    return f\n"
                "dlt_bridge.open = partial_crash\n"
                "p = dlt.pipeline('c89', destination=dlt_bridge.landing(os.path.join(root, 'land')), "
                "pipelines_dir=os.path.join(root, 'state'))\n"
                "p.run(dlt.resource([{'id': 1}, {'id': 2}], name='t', primary_key='id'))\n"
            )
            r = subprocess.run([sys.executable, "-c", crash_script, root], env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 43, r.stderr)
            self.assertEqual(os.path.getsize(t_path), old_size + 10)
            p2 = self.pipeline(root)
            pending = p2.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            info = p2.load()
            self.assertEqual(info.loads_ids, pending)
            self.assertEqual(p2.list_normalized_load_packages(), [])
            self.assertEqual([row["id"] for row in readers.read_singer(t_path)[0].rows], ["0", "1", "2"])

    @unittest.skipUnless(have("dlt"), "needs dlt")
    def test_e4_ambiguous_commit_intent_is_refused_and_retained(self):
        import dlt
        from dlt.common.storages.load_storage import LoadStorage
        from dlt.pipeline.exceptions import PipelineStepFailed

        for tamper in ("same_size_corrupt", "truncated"):
            with self.subTest("committed intent refuses when landing file was modified", tamper=tamper), \
                    tempfile.TemporaryDirectory(dir=self.tmp) as root:
                p = self.pipeline(root)
                land = os.path.join(root, "land")
                p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
                with mock.patch.object(LoadStorage, "complete_load_package",
                                       side_effect=OSError("synthetic archive failure")):
                    with self.assertRaises(PipelineStepFailed):
                        p.run(dlt.resource([{"id": 1}, {"id": 2}], name="t", primary_key="id"))
                pending = p.list_normalized_load_packages()
                t_path = os.path.join(land, "t.singer.jsonl")
                with open(t_path, "r+b") as f:
                    data = bytearray(f.read())
                    f.seek(0)
                    if tamper == "truncated":
                        f.truncate(len(data) - 4)
                    else:
                        data[-2] = ord("9") if data[-2] != ord("9") else ord("8")
                        f.write(data)
                before = self.files(land)
                p2 = self.pipeline(root)
                with self.assertRaisesRegex(PipelineStepFailed, "persisted commit intent"):
                    p2.load()
                self.assertEqual(self.files(land), before)
                self.assertEqual(p2.list_normalized_load_packages(), pending)

        with self.subTest("committing intent refuses when unexpected bytes were appended"), \
                tempfile.TemporaryDirectory(dir=self.tmp) as root:
            p = self.pipeline(root)
            land = os.path.join(root, "land")
            p.run(dlt.resource([{"id": 0}], name="t", primary_key="id"))
            t_path = os.path.join(land, "t.singer.jsonl")
            env = dict(os.environ, RUNTIME__DLTHUB_TELEMETRY="false")
            dlt_root = os.path.dirname(os.path.dirname(dlt.__file__))
            env["PYTHONPATH"] = os.pathsep.join(x for x in [HERE, dlt_root, env.get("PYTHONPATH", "")] if x)
            crash_script = (
                "import os, sys, dlt, dlt_bridge\n"
                "root = sys.argv[1]\n"
                "real_open = open\n"
                "def crash_before_write(path, mode='r', *a, **kw):\n"
                "    if mode == 'ab':\n"
                "        os._exit(44)\n"
                "    return real_open(path, mode, *a, **kw)\n"
                "dlt_bridge.open = crash_before_write\n"
                "p = dlt.pipeline('c89', destination=dlt_bridge.landing(os.path.join(root, 'land')), "
                "pipelines_dir=os.path.join(root, 'state'))\n"
                "p.run(dlt.resource([{'id': 1}, {'id': 2}], name='t', primary_key='id'))\n"
            )
            r = subprocess.run([sys.executable, "-c", crash_script, root], env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 44, r.stderr)
            with open(t_path, "ab") as f:
                f.write(b'{"type": "RECORD", "stream": "t", "record": {"id": 999}}\n')
            before = self.files(land)
            p2 = self.pipeline(root)
            pending = p2.list_normalized_load_packages()
            self.assertEqual(len(pending), 1)
            with self.assertRaisesRegex(PipelineStepFailed, "ambiguous"):
                p2.load()
            self.assertEqual(self.files(land), before)
            self.assertEqual(p2.list_normalized_load_packages(), pending)

    def test_e4_stage_refuses_failed_load_commit_and_rolls_back_write_error(self):
        import dlt_bridge
        cols = {"id": {"data_type": "bigint", "primary_key": True}}
        with tempfile.TemporaryDirectory(dir=self.tmp) as d:
            stage = dlt_bridge._LoadStage(d)
            name, decl, recs = dlt_bridge._encode_batch([{"id": 1}], {"name": "a", "columns": cols})
            stage.add("L1", "a.1", 0, name, decl, recs)
            stage.fail("L1")
            stage.add("L1", "a.2", 0, name, decl, recs)
            with self.assertRaisesRegex(ioc.IORefused, "failed dlt load"):
                stage.commit("L1")
            self.assertEqual(self.files(d), {})
            # Seed existing table a and stage both existing a and new table b; fail write of b -> roll back a.
            dlt_bridge._landing_sink(d)([{"id": 0}], {"name": "a", "columns": cols})
            before = self.files(d)
            na, da, ra = dlt_bridge._encode_batch([{"id": 2}], {"name": "a", "columns": cols})
            nb, db, rb = dlt_bridge._encode_batch([{"id": 3}], {"name": "b", "columns": cols})
            stage.add("L2", "a.1", 0, na, da, ra)
            stage.add("L2", "b.1", 0, nb, db, rb)
            real_open = open
            def fail_on_b(path, mode="r", *args, **kwargs):
                if mode == "ab" and os.path.basename(path) == "b.singer.jsonl":
                    raise OSError("disk full")
                return real_open(path, mode, *args, **kwargs)
            with mock.patch("builtins.open", side_effect=fail_on_b):
                with self.assertRaises(OSError):
                    stage.commit("L2")
            self.assertEqual(self.files(d), before)
            # Staged batches survive a failed commit so retrying delivers both tables once.
            stage.commit("L2")
            stage.commit("L2")
            sa, = readers.read_singer(os.path.join(d, "a.singer.jsonl"))
            sb, = readers.read_singer(os.path.join(d, "b.singer.jsonl"))
            self.assertEqual([r["id"] for r in sa.rows], ["0", "2"])
            self.assertEqual([r["id"] for r in sb.rows], ["3"])


if __name__ == "__main__":
    unittest.main()
