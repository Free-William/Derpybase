# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""audit3 AG-P0-5a/5b/5c and AG-P1-07c (Antigravity on 1abf99e1, still open on master 0e816ab).

5a open_store made stores the kernel refuses (user_version 0) and its callers never closed their connections.
5b send_out.wide_tables exported a waiting proposal over the approved value beside it.
5c promote --field wrote a field row plan() refused (no sensitivity), and approved in mapping.csv before checking.
07c levels.csv was never read by column_levels, and a dictionary attribute ('type' on term:*) counted as loaded data.
Run: python -m unittest test_audit3_data_io   (from this folder)
"""
import gc
import os
import shutil
import sqlite3
import sys
import unittest
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402
import bring_in  # noqa: E402
import send_out  # noqa: E402
from test_data_io import Base, FILLS, write  # noqa: E402

k = ioc.k
KEY_AND_PAID = [("fills.fill_id", {}), ("fills.paid_amt", {})]


class StoreContract(Base):
    def test_a_data_io_store_opens_in_the_kernel(self):
        self.bring(self.csv_source(), approvals=KEY_AND_PAID)
        conn = k.connect(self.store_path)   # refused before: "not a derpybase_mini store (schema version 0)"
        try:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], k.STORE_VERSION)
            self.assertEqual(conn.execute("PRAGMA busy_timeout").fetchone()[0], k.BUSY_MS)
            self.assertEqual(conn.execute("SELECT count(*) FROM current WHERE entity LIKE 'fills:%'").fetchone()[0], 5)
        finally:
            conn.close()

    def test_an_older_data_io_store_is_upgraded_not_refused(self):
        old = sqlite3.connect(self.store_path)   # what open_store used to write: the schema, user_version 0
        old.executescript(k.SCHEMA)
        old.close()
        conn = ioc.open_store(self.store_path)
        conn.close()
        conn = k.connect(self.store_path)
        try:
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], k.STORE_VERSION)
        finally:
            conn.close()

    def test_a_foreign_sqlite_file_is_still_refused(self):
        other = sqlite3.connect(self.store_path)
        other.execute("CREATE TABLE something_else (x)")
        other.close()
        with self.assertRaises((ioc.IORefused, k.Refusal)):
            ioc.open_store(self.store_path)

    def test_load_promote_levels_and_send_close_their_connections(self):
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always", ResourceWarning)
            mpath, _ = self.bring(self.csv_source(), approvals=KEY_AND_PAID)
            gc.collect()
            seen.clear()   # the test harness's own bring() keeps one open on purpose; count only the module's calls
            bring_in.load(write(os.path.join(self.tmp, "src2", "fills.csv"), FILLS + "RX6,M4,statin,2026-03-04,12.50,60\n"),
                          mpath, self.store_path,
                          "2026-12-02T00:00:00Z")
            bring_in.promote(mpath, "fills.days_supply", self.store_path, learned_at="2026-12-03T00:00:00Z")
            bring_in.column_levels(mpath, self.store_path)
            send_out.send(self.store_path, "csv:" + os.path.join(self.tmp, "out"))
            gc.collect()
        leaks = [str(w.message) for w in seen if issubclass(w.category, ResourceWarning) and "unclosed database" in str(w.message)]
        self.assertEqual(leaks, [])


class ApprovedWins(Base):
    def test_wide_export_keeps_the_approved_value_beside_a_waiting_proposal(self):
        self.bring(self.csv_source(), approvals=KEY_AND_PAID)
        conn = ioc.open_store(self.store_path)
        try:
            k.stage(conn, "ai-guess", [{"source_row": "x1", "entity": "fills:RX1", "attr": "paid_amt", "value": "999.99",
                                        "source": "an AI", "origin": "inferred"}])
            k.admit(conn, "ai-guess", "2026-12-02T00:00:00Z")
            self.assertEqual(sorted(r[0] for r in conn.execute(
                "SELECT approval FROM current WHERE entity = 'fills:RX1' AND attr = 'paid_amt'")), ["approved", "proposed"])
            t = [t for t in send_out.wide_tables(conn) if t.name == "fills"][0]
        finally:
            conn.close()
        rx1 = [r for r in t.rows if r["id"] == "RX1"][0]
        self.assertEqual(str(rx1["paid_amt"]), "12.50")
        self.assertIn("paid_amt:proposal waiting", rx1["derpy_status"] or "")


class PromoteField(Base):
    def setUp(self):
        super().setUp()
        import semantic_layer as sl
        self.sl = sl
        self.mpath, _ = self.bring(self.csv_source(), approvals=KEY_AND_PAID)
        conn = ioc.open_store(self.store_path)
        sl.install(conn, "2026-12-01T00:00:00Z")
        # the tall store as surface S0, registered the way build_surfaces registers it (no other surface is needed)
        s0 = ("S0", "tall", "store", "*", "*", "live", "both", "approved", "yes", "restricted", "", "passed")
        keys = ("tier", "form", "sql_object", "covers", "covers_kinds", "built_at", "clocks", "approval_filter",
                "keeps_holds", "audience", "assumes", "witness")
        sl.admit_rows(conn, "s0", [("surface:tall", kk, v) for kk, v in zip(keys, s0)], "2026-12-01T00:00:00Z",
                      origin="observed", source="surface-generator")
        conn.close()
        bring_in.promote(self.mpath, "fills.fill_date", self.store_path, learned_at="2026-12-01T12:00:00Z")

    def test_a_promoted_measure_is_answerable_at_once(self):
        bring_in.promote(self.mpath, "fills.days_supply", self.store_path, learned_at="2026-12-02T00:00:00Z",
                         field="measure", aggregation="sum", period_anchor="fill_date")
        conn = ioc.open_store(self.store_path)
        try:
            r = self.sl.plan(conn, {"measures": ["days_supply"]}, record=False)
            self.assertEqual(r["status"], "answered")
            self.assertEqual(r["rows"], [{"days_supply": 210}])
            f = self.sl.field(conn, "days_supply")
            self.assertEqual((f["sensitivity"], f["additivity"], f["grain"], f["period_anchor"]),
                             ("internal", "additive", "fills", "fill_date"))
        finally:
            conn.close()

    def test_a_promoted_dimension_is_answerable_and_sensitivity_is_a_choice(self):
        bring_in.promote(self.mpath, "fills.days_supply", self.store_path, learned_at="2026-12-02T00:00:00Z",
                         field="measure", aggregation="sum", period_anchor="fill_date")
        bring_in.promote(self.mpath, "fills.drug_class", self.store_path, learned_at="2026-12-03T00:00:00Z",
                         field="dimension", sensitivity="restricted")
        conn = ioc.open_store(self.store_path)
        try:
            self.assertEqual(self.sl.field(conn, "drug_class")["sensitivity"], "restricted")
            r = self.sl.plan(conn, {"measures": ["days_supply"], "dimensions": ["drug_class"], "audience": "restricted"}, record=False)
            self.assertEqual(r["status"], "answered", r["status"])
            self.assertEqual({x["drug_class"]: x["days_supply"] for x in r["rows"]}, {"statin": 90, "ssri": 120})
            inner = self.sl.plan(conn, {"measures": ["days_supply"], "dimensions": ["drug_class"]}, record=False)
            self.assertTrue(inner["status"].startswith("refused"), inner["status"])   # internal can't read it
        finally:
            conn.close()

    def test_promote_refuses_before_touching_mapping_csv(self):
        with open(self.mpath, "rb") as f:
            before = f.read()
        for target, kw in (("fills.member_id", {"role": "key"}), ("fills.days_supply", {"type": "money"}),
                           ("fills.days_supply", {"field": "dimension", "sensitivity": "top-secret"}),
                           ("fills.days_supply", {"field": "measure", "aggregation": "sum"}),   # no anchor: not guessed
                           ("fills.days_supply", {"field": "measure", "aggregation": "sum", "period_anchor": "drug_class"})):
            with self.assertRaises(ioc.IORefused, msg=(target, kw)):
                bring_in.promote(self.mpath, target, self.store_path, learned_at="2026-12-02T00:00:00Z", **kw)
            with open(self.mpath, "rb") as f:
                self.assertEqual(f.read(), before, (target, kw))


class Levels(Base):
    def test_levels_come_from_levels_csv(self):
        mpath, _ = self.bring(self.csv_source(), approvals=KEY_AND_PAID)
        alt = os.path.join(self.tmp, "levels.csv")
        with open(os.path.join(HERE, "levels.csv"), encoding="utf-8") as f:
            text = f.read()
        write(alt, text.replace("\nvirtual,0,", "\nunread,0,"))
        with self.assertRaises(ioc.IORefused):
            bring_in.column_levels(mpath, self.store_path, levels_path=alt)
        self.assertEqual({c: lv for _s, c, lv in bring_in.column_levels(mpath, self.store_path)}["paid_amt"], "loaded")

    def test_a_dictionary_attribute_name_is_not_a_loaded_column(self):
        # 'type' is an attribute of every term:* row; an unloaded column called type must stay virtual
        src = self.csv_source(FILLS.replace("days_supply\n", "days_supply,type\n").replace(",30\n", ",30,A\n")
                              .replace(",90\n", ",90,B\n"))
        mpath, _ = self.bring(src, approvals=KEY_AND_PAID)
        bring_in.approve(mpath, "fills.type", learned_at="2026-12-02T00:00:00Z")   # approved after the load: not in the store
        levels = {c: lv for _s, c, lv in bring_in.column_levels(mpath, self.store_path)}
        self.assertEqual((levels["type"], levels["paid_amt"]), ("virtual", "loaded"))


if __name__ == "__main__":
    unittest.main()
