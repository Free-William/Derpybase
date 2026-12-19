# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Challenge C09 real-project test suite: untouched dbt-labs/jaffle_shop_duckdb (Apache-2.0 @ 20cc9043) on real DuckDB,
10 planted data defects (rows/jaffle_defects.csv), v2 data_tests: + source() macros, kernel admission, and U9 Fanout Firewall."""
import csv
import filecmp
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
JAFFLE = os.path.join(HERE, "fixtures", "jaffle_shop_duckdb")
sys.path.insert(0, HERE)
import dbt_side as ds  # noqa: E402


FANOUT_CUSTOMERS_SQL = """with customers as (
    select * from {{ ref('stg_customers') }}
),
orders as (
    select * from {{ ref('stg_orders') }}
),
payments as (
    select * from {{ ref('stg_payments') }}
),
-- Classic unaggregated join fanout bug: joining orders to multi-row payments AND a payment-method lookup fanout
-- before aggregating inflates multi-payment orders while keeping final customer_id 100% unique!
order_fanout as (
    select
        o.customer_id,
        o.order_id,
        o.order_date,
        p1.amount
    from orders o
    inner join payments p1 on o.order_id = p1.order_id
    inner join payments p2 on o.order_id = p2.order_id
),
final as (
    select
        c.customer_id,
        c.first_name,
        c.last_name,
        min(f.order_date) as first_order,
        max(f.order_date) as most_recent_order,
        count(f.order_id) as number_of_orders,
        sum(f.amount) as customer_lifetime_value
    from customers c
    left join order_fanout f on c.customer_id = f.customer_id
    group by c.customer_id, c.first_name, c.last_name
)
select * from final
"""


def apply_defect(proj_dir, defect_row):
    if defect_row["action"] == "replace_sql":
        with open(os.path.join(proj_dir, defect_row["target_file"]), "w", encoding="utf-8") as f:
            f.write(FANOUT_CUSTOMERS_SQL)
    elif defect_row["action"] == "append_seed":
        spec = json.loads(defect_row["payload"])
        for seed_name, row_dict in spec.items():
            ds.append_row(proj_dir, seed_name, row_dict)
    else:
        raise ValueError("Unknown defect action: %s" % defect_row["action"])


def run_defect_benchmark(project_dir):
    """Run all 10 planted defects from rows/jaffle_defects.csv against PROJECT_DIR in real DuckDB."""
    defects = ds.rows("jaffle_defects.csv")
    report = []
    for d in defects:
        tmp = tempfile.mkdtemp(prefix="derpy-c09-%s-" % d["id"].lower())
        proj = os.path.join(tmp, "proj")
        try:
            shutil.copytree(project_dir, proj, ignore=shutil.ignore_patterns("target", "logs", "*.duckdb"))
            apply_defect(proj, d)
            _man, _cat, rres = ds.duckdb_build(proj)
            failing = [r["unique_id"] for r in rres["results"] if r["status"] in ("fail", "error", "warn") and r["unique_id"].startswith("test.")]
            report.append({"id": d["id"], "name": d["name"], "caught": bool(failing), "caught_by": failing})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return report


def _sha256(p):
    with open(p, "rb") as fb:
        return hashlib.sha256(fb.read()).hexdigest()


class JaffleShopRealDbtTests(unittest.TestCase):
    def test_upstream_fixture_is_untouched_sha256_verified(self):
        with open(os.path.join(JAFFLE, "UPSTREAM.csv"), newline="", encoding="utf-8") as f:
            manifest_rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(manifest_rows), 14)
        for row in manifest_rows:
            self.assertEqual(row["repo"], "https://github.com/dbt-labs/jaffle_shop_duckdb")
            self.assertEqual(row["commit"], "20cc904370818ceab08cf19f8fd196e9e81def88")
            self.assertEqual(row["license"], "Apache-2.0")
            full = os.path.join(JAFFLE, row["path"].replace("\\", "/"))
            self.assertTrue(os.path.exists(full), row["path"])
            self.assertEqual(_sha256(full), row["sha256"], "Upstream file modified: %s" % row["path"])

    def test_balanced_payment_swap(self):
        """A cross-customer swap preserves the total. Freeze inference before injecting it."""
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "enriched"
            ds.write_inferred(JAFFLE, str(project))
            name = "jaffle_customer_value"
            shutil.copyfile(Path(HERE) / "rows" / "tests" / (name + ".sql"),
                            project / "tests" / (name + ".sql"))

            def failures(expected_rows):
                manifest, _, report, con = ds.duckdb_build(str(project), keep_conn=True, write_target=False)
                try:
                    query = manifest["nodes"]["test.jaffle_shop." + name]["compiled_code"]
                    self.assertEqual(sorted(con.execute(query).fetchall()), expected_rows)
                finally:
                    con.close()
                tests = [r for r in report["results"] if r["unique_id"].startswith("test.")]
                self.assertTrue(any(r["unique_id"].endswith("." + name) for r in tests))
                return [(r["unique_id"].split(".")[-1], r["status"], r["failures"])
                        for r in tests if r["status"] != "pass"]

            self.assertEqual(failures([]), [])
            model = project / "models" / "customers.sql"
            sql = model.read_text(encoding="utf-8")
            join = "payments.order_id = orders.order_id"
            self.assertEqual(sql.count(join), 1)
            swapped = "(case orders.order_id when 1 then 2 when 2 then 1 else orders.order_id end)"
            model.write_text(sql.replace(join, "payments.order_id = " + swapped), encoding="utf-8")
            self.assertEqual(failures([(1, 33, 43), (3, 65, 55)]), [(name, "fail", 2)])

    def test_untouched_upstream_baseline_vs_challenger_10_defects(self):
        tmp = tempfile.mkdtemp(prefix="derpy-c09-suite-")
        try:
            # 1. Clean untouched upstream project builds 100% green in DuckDB (25 upstream tests + 5 models):
            clean_copy = os.path.join(tmp, "upstream_clean")
            shutil.copytree(JAFFLE, clean_copy)
            man0, _cat0, res0 = ds.duckdb_build(clean_copy)
            fails0 = [r for r in res0["results"] if r["status"] in ("fail", "error")]
            self.assertEqual(fails0, [])
            upstream_tests = [u for u, n in man0["nodes"].items() if n["resource_type"] == "test"]
            self.assertEqual(len(upstream_tests), 20)

            # 2. Score untouched upstream jaffle_shop_duckdb on the 10 realistic data defects:
            base_rep = run_defect_benchmark(JAFFLE)
            base_caught = {x["id"] for x in base_rep if x["caught"]}
            self.assertEqual(base_caught, {"D02", "D04", "D09"})  # Exactly 3/10 caught by upstream YAML alone!

            # 3. Run Challenger write_inferred() on untouched jaffle_shop_duckdb:
            before_hashes = {
                os.path.relpath(os.path.join(d, fn), JAFFLE): _sha256(os.path.join(d, fn))
                for d, _, fs in os.walk(JAFFLE) for fn in fs
            }
            enriched_dir = os.path.join(tmp, "jaffle_enriched")
            inf, rec = ds.write_inferred(JAFFLE, enriched_dir)
            after_hashes = {
                os.path.relpath(os.path.join(d, fn), JAFFLE): _sha256(os.path.join(d, fn))
                for d, _, fs in os.walk(JAFFLE) for fn in fs
            }
            self.assertEqual(before_hashes, after_hashes, "Input fixture directory must never be modified!")

            # Every SQL file in enriched_dir is byte-for-byte identical to upstream:
            for rel_p in before_hashes:
                if rel_p.endswith(".sql"):
                    self.assertTrue(filecmp.cmp(os.path.join(JAFFLE, rel_p), os.path.join(enriched_dir, rel_p), shallow=False))

            # Verify YAML drift finding on upstream customers.total_order_amount vs customer_lifetime_value:
            drift = [a for a in inf["assumptions"] if a["verdict"] == "conflicts" and "total_order_amount" in a["statement"]]
            self.assertEqual(len(drift), 1)

            # Verify U9 Fanout Firewall singular tests were automatically emitted for orders and customers joins:
            ff_tests = sorted(k for k in inf["sql_tests"] if k.startswith("fanout_firewall_"))
            self.assertIn("fanout_firewall_orders_amount", ff_tests)
            self.assertIn("fanout_firewall_customers_customer_lifetime_value", ff_tests)
            self.assertIn("fanout_firewall_customers_number_of_orders", ff_tests)

            # Verify YAML round-trip validity: no column in any YAML file has BOTH legacy `tests` and v2 `data_tests`!
            import yaml
            for yrel in ("models/schema.yml", "models/staging/schema.yml"):
                with open(os.path.join(enriched_dir, yrel), encoding="utf-8") as fy:
                    ydoc = yaml.safe_load(fy)
                for m in ydoc.get("models") or []:
                    for col in m.get("columns") or []:
                        self.assertFalse("tests" in col and "data_tests" in col,
                                         "Column %s.%s has conflicting tests and data_tests keys!" % (m["name"], col["name"]))

            # 4. Clean build on enriched project passes 100% green (0 false positives!):
            man1, _cat1, res1 = ds.duckdb_build(enriched_dir)
            fails1 = [r for r in res1["results"] if r["status"] in ("fail", "error")]
            self.assertEqual(fails1, [], "False positive on clean data: %s" % fails1)
            new_tests = [u for u, n in man1["nodes"].items() if n["resource_type"] == "test"]
            self.assertGreater(len(new_tests), len(upstream_tests) + 15)

            # 5. Kernel gate admission of read artifacts from enriched jaffle_shop_duckdb (0 held rows!):
            art = ds.read_artifacts(os.path.join(enriched_dir, "target"))
            tall = ds.to_rows(art)
            cov = ds.coverage(art)
            self.assertTrue(any(c["model"] == "customers" and c["column"] == "customer_lifetime_value" and c["described"] == "yes" for c in cov))
            adm = ds.admit(os.path.join(tmp, "jaffle_store.db"), tall, "2026-12-13T05:55:00Z")
            self.assertEqual(adm["held"], 0)
            self.assertEqual(adm["admitted"], len(tall))

            # 6. Score Challenger enriched jaffle_shop_duckdb on all 10 planted defects:
            chal_rep = run_defect_benchmark(enriched_dir)
            chal_caught = {x["id"] for x in chal_rep if x["caught"]}
            self.assertEqual(len(chal_caught), 10, "Missed defects: %s" % [x for x in chal_rep if not x["caught"]])
            # Specifically verify Fanout Firewall caught D01 (fanout double-count) and D10 (silent join drop):
            d01_by = next(x["caught_by"] for x in chal_rep if x["id"] == "D01")
            d10_by = next(x["caught_by"] for x in chal_rep if x["id"] == "D10")
            self.assertTrue(any("fanout_firewall" in t for t in d01_by), d01_by)
            self.assertTrue(any("fanout_firewall" in t for t in d10_by), d10_by)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v2_data_tests_source_macros_and_quotes_whitespace(self):
        """Verify dbt v1.8+/v2 `data_tests:`, `__sources.yml`, `source( "ecom" , 'raw_orders' )`, `cents_to_dollars`,
        and `dbt.date_trunc` macros compile, infer, write back to `data_tests:`, and admit source lineage cleanly."""
        tmp = tempfile.mkdtemp(prefix="derpy-c09-v2src-")
        try:
            proj = os.path.join(tmp, "v2_proj")
            shutil.copytree(JAFFLE, proj)
            os.remove(os.path.join(proj, "models", "staging", "schema.yml"))
            os.remove(os.path.join(proj, "models", "schema.yml"))
            with open(os.path.join(proj, "models", "staging", "__sources.yml"), "w", encoding="utf-8") as f:
                f.write(
                    "version: 2\nsources:\n  - name: ecom\n    schema: raw\n    description: Raw Jaffle e-commerce feed\n"
                    "    tables:\n      - name: customers_src\n        identifier: raw_customers\n"
                    "      - name: orders_src\n        identifier: raw_orders\n        config:\n          loaded_at_field: order_date\n"
                    "      - name: payments_src\n        identifier: raw_payments\n"
                )
            with open(os.path.join(proj, "models", "staging", "_v2_models.yml"), "w", encoding="utf-8") as f:
                f.write(
                    "version: 2\nmodels:\n  - name: stg_orders\n    columns:\n      - name: order_id\n"
                    "        data_tests: [unique, not_null]\n      - name: status\n        data_tests:\n"
                    "          - accepted_values:\n              arguments:\n"
                    "                values: ['placed', 'shipped', 'completed', 'return_pending', 'returned']\n"
                )
            with open(os.path.join(proj, "models", "staging", "stg_customers.sql"), "w", encoding="utf-8") as f:
                f.write('select id as customer_id, first_name, last_name from {{ source("ecom", \'customers_src\') }}\n')
            with open(os.path.join(proj, "models", "staging", "stg_orders.sql"), "w", encoding="utf-8") as f:
                f.write("select id as order_id, user_id as customer_id, "
                        "cast({{ dbt.date_trunc('day', 'order_date') }} as date) as order_date, status "
                        "from {{ source( 'ecom' , \"orders_src\" ) }}\n")
            with open(os.path.join(proj, "models", "staging", "stg_payments.sql"), "w", encoding="utf-8") as f:
                f.write("select id as payment_id, order_id, payment_method, "
                        "{{ cents_to_dollars('amount') }} as amount from {{- source('ecom', 'payments_src') -}}\n")

            out_dir = os.path.join(tmp, "v2_enriched")
            inf, _rec = ds.write_inferred(proj, out_dir)
            man, _cat, rres = ds.duckdb_build(out_dir)
            self.assertEqual([r for r in rres["results"] if r["status"] in ("fail", "error")], [])

            # Written tests on v2 _v2_models.yml use `data_tests:` and preserve `[unique, not_null]`:
            with open(os.path.join(out_dir, "models", "staging", "_v2_models.yml"), encoding="utf-8") as fv2:
                v2_txt = fv2.read()
            self.assertIn("data_tests:", v2_txt)
            self.assertNotIn("\n        tests:\n", v2_txt)

            # Artifact rows capture `source.jaffle_shop.ecom.*` nodes and `depends_on` edges:
            tall = ds.to_rows(ds.read_artifacts(os.path.join(out_dir, "target")))
            src_ents = {r["entity"] for r in tall if r["entity"].startswith("dbt:source.jaffle_shop.ecom.")}
            self.assertEqual(len(src_ents), 3)
            src_edges = [r for r in tall if r["entity"].startswith("edge:dbt:model.jaffle_shop.stg_orders->dbt:source.jaffle_shop.ecom.orders_src")]
            self.assertTrue(src_edges)
            adm = ds.admit(os.path.join(tmp, "v2_store.db"), tall, "2026-12-13T05:56:00Z")
            self.assertEqual(adm["held"], 0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def score_defects():
    base_rep = run_defect_benchmark(JAFFLE)
    tmp = tempfile.mkdtemp(prefix="derpy-c09-score-")
    try:
        out = os.path.join(tmp, "enriched")
        inf, _ = ds.write_inferred(JAFFLE, out)
        chal_rep = run_defect_benchmark(out)
        b_score = sum(x["caught"] for x in base_rep)
        c_score = sum(x["caught"] for x in chal_rep)
        print("UPSTREAM BASELINE: %d / %d defects caught (Incumbent dbt-side added: 0 / 10)" % (b_score, len(base_rep)))
        print("CHALLENGER DBT-SIDE: %d / %d defects caught (%d assumptions, %d checks inferred)" % (
            c_score, len(chal_rep), len(inf["assumptions"]), len(inf["checks"])))
        for b, c in zip(base_rep, chal_rep):
            print("  %s %-36s  upstream=%-4s  challenger=%-4s  by=%s" % (
                b["id"], b["name"], "PASS" if b["caught"] else "MISS", "PASS" if c["caught"] else "MISS",
                ",".join(t.split(".")[-1] for t in c["caught_by"][:3])))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if "--score" in sys.argv:
        score_defects()
    else:
        unittest.main()
