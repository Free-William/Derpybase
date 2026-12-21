# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the three helpers beside the savant: hunches, questions, explain. Run: python test_helpers.py"""
import csv
import json
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("", "hunches", "questions", "explain", "tree", "fallback"):
    sys.path.insert(0, os.path.join(HERE, d))
import distill as D  # noqa: E402
import faithful as F  # noqa: E402
import hunches as H  # noqa: E402
import questions as Q  # noqa: E402
import savant  # noqa: E402


def read(p):
    with open(os.path.join(HERE, p), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def table(n=120, seed=1):
    rnd = random.Random(seed)
    region = [rnd.choice(["North", "South", "East", "West"]) for _ in range(n)]
    sales = ["%.2f" % (rnd.uniform(80, 120) * (3 if r == "North" else 1)) for r in region]
    day = ["2025-%02d-%02d" % (1 + i % 12, 1 + i % 28) for i in range(n)]
    return {"name": "shop", "columns": [{"name": "region", "values": region}, {"name": "sales", "values": sales},
                                        {"name": "day", "values": day}]}


class Explain(unittest.TestCase):
    def setUp(self):
        self.rows = read("explain/case_rows.csv")
        self.paid = [r for r in self.rows if r["subject"] == "column:fct_claim.paid_amt"]

    def test_templates_pass_their_own_check(self):
        by = {}
        for r in read("explain/sample_proposals.csv") + read("explain/sample_holds.csv"):
            by.setdefault(r["subject"], []).append(r)
        for s, rs in by.items():
            t = F.explain(rs)
            self.assertTrue(F.check(t, rs)[0], (s, t, F.check(t, rs)[1]))

    def test_templates_copy_values(self):
        t = F.explain(self.paid)
        for v in ("measure", "0.99", "Paid amount", "Claims"):
            self.assertIn(v, t)

    def test_dotted_identifiers_do_not_supply_fractions(self):
        rows = [{"subject": "column:fct.2026_amt", "origin": "v1.2.3", "value": ""}]
        for number in ("2026", "3"):
            self.assertTrue(F.check(number, rows)[0])
        for number in ("20.26%", "30%"):
            self.assertFalse(F.check(number, rows)[0])

    def test_hand_cases(self):
        for rows, cases in (("explain/case_rows.csv", "explain/cases.csv"),):
            rs = read(rows)
            for c in read(cases):
                ok, bad = F.check(c["text"], [r for r in rs if r["subject"] == c["subject"]])
                self.assertEqual("pass" if ok else "fail", c["expect"], (c["case"], bad))

    def test_blind_cases_after_fix(self):
        rs = read("explain/blind_rows.csv")
        miss = [c["case"] for c in read("explain/blind_cases.csv")
                if ("pass" if F.check(c["text"], [r for r in rs if r["subject"] == c["subject"]])[0] else "fail")
                != c["expect"]]
        self.assertEqual(miss, ["b16"])        # the one we know it can't see: a true number in a false relation

    def test_each_kind_of_invention(self):
        for text in ("It is 97% sure.", "Average 412.50.", "Pair with allowed_amt.", 'Call it "Net spend".',
                     "Rule HOLD-12 applies.", "Since 2024-07.", "About ten times bigger.", "Seventy percent sure.",
                     "Probably in thousands.", "It is a dimension.", "Roughly 0.9 sure."):
            self.assertFalse(F.check(text, self.paid)[0], text)

    def test_percent_and_plain_numbers_differ(self):
        rows = [{"subject": "x", "attr": "a", "value": "12", "note": ""}]
        self.assertTrue(F.check("12 of them", rows)[0])
        self.assertFalse(F.check("12% of them", rows)[0])
        self.assertTrue(F.check("1200% of them", rows)[0])

    def test_quoted_caption_is_not_a_value_word(self):
        rows = [{"subject": "column:f.visits", "attr": "caption", "value": "Visit count", "note": "confidence 1.00; x"},
                {"subject": "column:f.visits", "attr": "summarize", "value": "sum", "note": "confidence 0.90; y"}]
        self.assertTrue(F.check('Sum it and show it as "Visit count".', rows)[0])
        self.assertFalse(F.check('Show it as "Visit count" and count it.', rows)[0])

    def test_unset_attribute_named(self):
        mk = [r for r in read("explain/blind_rows.csv") if r["subject"] == "column:fct_member_month.month_key"]
        self.assertFalse(F.check("Summarize it as a count.", mk)[0])

    def test_words_are_rows(self):
        self.assertEqual(F.spelled("ninety-seven percent"), "97%")
        self.assertEqual(F.spelled("two hundred"), "200")
        self.assertIn("thousands", F.MULWORDS)


class Hunches(unittest.TestCase):
    def setUp(self):
        self.hz = H.Hunches()

    def test_proposes_only(self):
        t = table()
        t["columns"][1]["values"][7] = "-%s" % t["columns"][1]["values"][7]
        before = [list(c["values"]) for c in t["columns"]]
        out = self.hz.propose(t)
        self.assertEqual([c["values"] for c in t["columns"]], before)
        self.assertTrue(out)
        for r in out:
            self.assertEqual((r["attr"], r["status"], r["origin"]), ("hunch", "proposed", "hunches"))
            self.assertRegex(r["note"], r"^p [\d.]+; ")

    def test_finds_planted_scale_and_sign(self):
        t = table()
        t["columns"][1]["values"][10] = "%.2f" % (float(t["columns"][1]["values"][10]) * 1000)
        t["columns"][1]["values"][20] = "-%s" % t["columns"][1]["values"][20]
        got = {r["subject"]: r["value"] for r in self.hz.propose(t)}
        self.assertIn("cell:shop.sales#10", got)
        self.assertIn("cell:shop.sales#20", got)
        self.assertEqual(got["cell:shop.sales#20"], "sign")

    def test_dotted_table_name(self):
        t = table()
        t["name"] = "T02.02"
        t["columns"][1]["values"][10] = "%.2f" % (float(t["columns"][1]["values"][10]) * 1000)
        self.assertIn("cell:T02.02.sales#10", {r["subject"] for r in self.hz.propose(t)})

    def test_quiet_on_clean(self):
        self.assertLessEqual(len(self.hz.propose(table(seed=3))), 4)

    def test_weights_are_rows_and_round_trip(self):
        rows = savant.read_csv(os.path.join(HERE, "hunches", "hunch_weights.csv"))
        kind = [r for r in rows if r["model"] == "kind"]
        m = savant.Logit.from_rows(kind, "kind")
        again = {(r["feature"], r["label"]): float(r["weight"]) for r in m.rows("kind")}
        for r in kind:
            self.assertAlmostEqual(again.get((r["feature"], r["label"]), 0.0), float(r["weight"]), places=5)

    def test_plant_truth_matches_cells(self):
        defects = [dict(d, share=str(float(d["share"]) * 20)) for d in H.load_defects()]   # small table: plant more
        pt, truth = H.plant(table(), random.Random(5), defects)
        self.assertTrue(truth)
        for r in truth:
            self.assertRegex(r["subject"], r"^(cell:shop\.\w+#\d+|row:shop#\d+)$")


class Questions(unittest.TestCase):
    LAYER = {"fields": [
        {"subject": "measure:sales", "kind": "measure", "caption": "Sales amount"},
        {"subject": "measure:units", "kind": "measure", "caption": "Units sold"},
        {"subject": "column:region", "kind": "dimension", "caption": "Region", "values": ["North", "South"]},
        {"subject": "column:product", "kind": "dimension", "caption": "Product name", "values": ["Tea", "Cake"]}]}

    def setUp(self):
        self.a = Q.Asker()

    def test_total_by(self):
        s = self.a.ask(self.LAYER, "total sales amount by region")
        self.assertEqual((s["measure"], s["by"]), ("measure:sales", "column:region"))

    def test_top_n(self):
        s = self.a.ask(self.LAYER, "top 3 product names by units sold")
        self.assertEqual((s["measure"], s["by"], s["top"]), ("measure:units", "column:product", "3"))

    def test_known_miss_short_plural_after_top(self):
        # 'top 3 products' for Product name: the model leaves 'by' empty (a known miss, README). It must never pick
        # the wrong field instead.
        s = self.a.ask(self.LAYER, "top 3 products by units sold")
        self.assertIn(s["by"], ("", "column:product"))

    def test_short_caption_after_by(self):
        # 'product' for Product name scores about 0.2: kept because the 'by' threshold is learned (0.15), not 0.5
        self.assertEqual(self.a.ask(self.LAYER, "units sold by product")["by"], "column:product")

    def test_filter_from_value(self):
        s = self.a.ask(self.LAYER, "units sold in North")
        self.assertEqual(s["filter"], "column:region=North")

    def test_refuses_what_the_layer_lacks(self):
        self.assertEqual(self.a.ask(self.LAYER, "average patient wait time")["measure"], "refuse")

    def test_only_names_layer_fields(self):
        names = {f["subject"] for f in self.LAYER["fields"]}
        for q in ("sales by product", "how many units in South", "top 2 regions", "weather tomorrow"):
            s = self.a.ask(self.LAYER, q)
            for k in ("measure", "by"):
                self.assertIn(s[k], names | {"", "refuse"}, q)

    def test_rules_baseline_shape(self):
        s = Q.rules_ask(self.LAYER, "sales amount by region")
        self.assertEqual(set(s) >= {"measure", "by", "filter", "top"}, True)


class Tree(unittest.TestCase):
    def setUp(self):
        self.tree = read("tree/tree.csv")

    def test_tree_is_rows_that_walk_to_a_leaf(self):
        by = {int(r["node"]): r for r in self.tree}
        for r in self.tree:
            if r["feature"]:
                self.assertIn(int(r["if_yes"]), by)
                self.assertIn(int(r["if_no"]), by)
            else:
                self.assertIn(r["label"], savant.ROLES)
        lab, path, leaf = D.walk(self.tree, {"table_points_at_2plus": 1.0, "contained_in_other_key": 1.0, "uniq=>.1": 1.0})
        self.assertEqual((lab, leaf), ("fk", 3))
        self.assertEqual([p[2] for p in path], ["yes", "yes", "yes"])

    def test_explanation_is_the_path(self):
        t = D.explain(self.tree, {"table_points_at_2plus": 1.0, "contained_in_other_key": 1.0, "uniq=>.1": 1.0})
        self.assertTrue(t.startswith("fk, because table_points_at_2plus yes, contained_in_other_key yes"), t)

    def test_an_edited_leaf_changes_only_its_columns(self):
        edited = [dict(r, label="fk") if r["node"] == "6" else dict(r) for r in self.tree]
        a = {"table_points_at_2plus": 1.0, "contained_in_other_key": 1.0}          # reaches leaf 6
        b = {"table_points_at_2plus": 1.0, "val:is_num": 1.0}                       # elsewhere
        self.assertEqual(D.walk(edited, a)[0], "fk")
        self.assertEqual(D.walk(edited, b)[0], D.walk(self.tree, b)[0])

    def test_grow_follows_the_weights_not_the_truth(self):
        cases = [({"x": 1.0}, "measure", "key", "a")] * 30 + [({}, "key", "measure", "b")] * 30
        tree = D.grow(cases, depth=2, min_leaf=5, min_count=5)
        self.assertEqual(D.walk(tree, {"x": 1.0})[0], "key")


class Fallback(unittest.TestCase):
    PROMPT = """You answer with one JSON object.
Fields (id | role | name | grain | approval | meaning):
sales | measure | Sales amount | derived | approved | money in
units | measure | Units sold | derived | approved | items
region | dimension | Region | one row per region | approved | where values: North|South
product | dimension | Product name | one row per product | approved | what was sold
paid_only | filter | Paid only | | approved | a saved filter
"""

    def setUp(self):
        import serve
        self.serve = serve

    def ask(self, q):
        body = {"messages": [{"role": "system", "content": self.PROMPT}, {"role": "user", "content": q}]}
        return json.loads(self.serve.completion(body)["choices"][0]["message"]["content"])

    def test_tile_contract(self):
        a = self.ask("top 3 product names by units sold")
        t = a["tiles"][0]
        self.assertEqual((t["vals"], t["rows"], t["topN"], t["sort"], t["viz"]), (["units"], ["product"], 3, "desc", "bars"))
        self.assertTrue(t["why"].startswith("savant: "))

    def test_refuses_with_no_tiles(self):
        a = self.ask("average patient wait time")
        self.assertEqual(a["tiles"], [])
        self.assertTrue(a["refusals"])

    def test_filter_is_said_not_dropped(self):
        a = self.ask("units sold in North by product")
        self.assertEqual(a["tiles"][0]["vals"], ["units"])
        self.assertTrue(any("North" in r for r in a["refusals"]))

    def test_five_column_lines_and_filters_left_out(self):
        layer = self.serve.fields_from_prompt(self.PROMPT)
        self.assertEqual([f["subject"] for f in layer["fields"]], ["sales", "units", "region", "product"])
        self.assertEqual(layer["fields"][2]["values"], ["North", "South"])
        five = self.serve.fields_from_prompt("sales | measure | Sales amount | | money in")
        self.assertEqual(five["fields"][0]["description"], "money in")

    def test_avoid_with_pairs_are_not_grouped(self):
        prompt = ("Never group a number by a field the dictionary says to avoid it with:\n"
                  "- units by region: units are counted nationally\n\n" + self.PROMPT)
        body = {"messages": [{"role": "system", "content": prompt}, {"role": "user", "content": "units sold by region"}]}
        a = json.loads(self.serve.completion(body)["choices"][0]["message"]["content"])
        self.assertEqual(a["tiles"][0]["rows"], [])
        self.assertTrue(any("counted nationally" in r for r in a["refusals"]))
        self.assertEqual(self.ask("units sold by region")["tiles"][0]["rows"], ["region"])

    def test_held_grouping_drops_the_ranking_too(self):
        prompt = ("Never group a number by a field the dictionary says to avoid it with:\n"
                  "- units by product: units are counted per order\n\n" + self.PROMPT)
        body = {"messages": [{"role": "system", "content": prompt},
                             {"role": "user", "content": "top 3 product names by units sold"}]}
        a = json.loads(self.serve.completion(body)["choices"][0]["message"]["content"])
        t = a["tiles"][0]
        self.assertEqual((t["rows"], t.get("topN"), t.get("sort")), ([], None, None))
        self.assertTrue(t["title"].startswith("Total "), t["title"])
        self.assertNotIn("Top", a["title"])
        self.assertTrue(any("Top 3" in r for r in a["refusals"]))

    def test_only_listed_fields(self):
        ids = {"sales", "units", "region", "product"}
        for q in ("sales by product", "top 2 regions by sales", "weather tomorrow", "units"):
            for t in self.ask(q)["tiles"]:
                self.assertLessEqual(set(t["rows"]) | set(t["vals"]), ids, q)

    def test_http_round_trip(self):
        import threading
        import urllib.request
        srv = self.serve.serve(0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            body = json.dumps({"model": "savant", "messages": [{"role": "system", "content": self.PROMPT},
                                                               {"role": "user", "content": "sales by region"}]}).encode()
            req = urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions" % port, data=body,
                                         headers={"Content-Type": "application/json"})
            out = json.loads(urllib.request.urlopen(req, timeout=10).read())
            tile = json.loads(out["choices"][0]["message"]["content"])["tiles"][0]
            self.assertEqual((tile["vals"], tile["rows"]), (["sales"], ["region"]))
            models = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/v1/models" % port, timeout=10).read())
            self.assertEqual(models["data"][0]["id"], "savant")
        finally:
            srv.shutdown()

    def test_explain_requests_get_faithful_templates(self):
        rows = read("explain/case_rows.csv")
        paid = [r for r in rows if r["subject"] == "column:fct_claim.paid_amt"]
        user = "\n".join("%s | %s | %s | %s" % (r["subject"], r["attr"], r["value"], r["note"]) for r in paid)
        out = self.serve.completion({"messages": [{"role": "system", "content": "Explain these rows."},
                                                  {"role": "user", "content": user}]})
        text = out["choices"][0]["message"]["content"]
        self.assertIn("measure", text)
        self.assertTrue(F.check(text, paid)[0], text)

    def test_support_levels_shape_the_prompt(self):
        import bench
        sup = bench.support_rows()
        self.assertEqual(list(sup)[:5], ["bare", "names", "meanings", "rich", "rich+savant"])
        self.assertTrue(all(k.endswith("+docs1") and sup[k]["docs"] == "v1" for k in list(sup)[5:]))
        L = {"fields": [{"subject": "units", "kind": "measure", "caption": "Units sold", "description": "items"},
                        {"subject": "region", "kind": "dimension", "caption": "Region", "description": "where",
                         "values": ["North", "South"]}]}
        bare = bench.system_prompt(L, sup["bare"])
        self.assertIn("units | measure\n", bare)
        self.assertNotIn("Units sold", bare)
        self.assertIn("Units sold | | approved | items", bench.system_prompt(L, sup["meanings"]))
        self.assertNotIn("North", bench.system_prompt(L, sup["meanings"]))
        self.assertIn("values: North|South", bench.system_prompt(L, sup["rich"]))
        # the savant reads every level, bare included, and ignores context after a blank line
        # docs v1 (the descriptions rewritten from BEAST's misses): ids quoted in the shape, fields grouped by role
        d1 = bench.system_prompt(L, sup["meanings+docs1"])
        self.assertIn('"rows": ["<dimension id>"]', d1)
        self.assertNotIn("[0-3", d1)
        self.assertLess(d1.index("MEASURES"), d1.index("units | measure | Units sold | items"))
        self.assertLess(d1.index("DIMENSIONS"), d1.index("region | dimension | Region | where"))
        self.assertIn("values: North|South", bench.system_prompt(L, sup["rich+docs1"]))
        for lv in ("bare", "meanings", "rich", "bare+docs1", "meanings+docs1", "rich+docs1"):
            body = {"messages": [{"role": "system", "content": bench.system_prompt(L, sup[lv])},
                                 {"role": "user", "content": "units by region\n\nA rules model suggests: top 5 sales by product"}]}
            t = json.loads(self.serve.completion(body)["choices"][0]["message"]["content"])["tiles"][0]
            self.assertEqual((t["vals"], t["rows"], t.get("topN")), (["units"], ["region"], None), lv)

    def test_worked_examples_never_give_away_the_asked_pair(self):
        import bench
        L = {"fields": [{"subject": "units", "kind": "measure", "caption": "Units sold", "description": ""},
                        {"subject": "sales", "kind": "measure", "caption": "Sales", "description": ""},
                        {"subject": "region", "kind": "dimension", "caption": "Region", "description": "", "values": ["North", "South"]},
                        {"subject": "product", "kind": "dimension", "caption": "Product", "description": "", "values": ["Tea", "Cake"]}]}
        for seed in range(20):
            ex = bench.worked_examples(L, 3, ("units", "region"), seed)
            self.assertEqual(len(ex), 6)
            for m in ex[1::2]:
                t = json.loads(m["content"])["tiles"][0]
                self.assertNotEqual((t["vals"][0], (t["rows"] or [""])[0]), ("units", "region"))

    def test_bench_parse_and_score(self):
        import bench
        self.assertEqual(bench.parse('Sure! ```json\n{"tiles": []}\n``` hope that helps'), {"tiles": []})
        self.assertIsNone(bench.parse("I think sales by region"))
        want = {"measure": "sales", "by": "region", "top": ""}
        ok, why = bench.score_tile({"tiles": [{"vals": ["sales"], "rows": ["region"]}]}, want, {"sales", "region"})
        self.assertTrue(ok)
        ok, why = bench.score_tile({"tiles": [{"vals": ["revenue"], "rows": []}]}, want, {"sales", "region"})
        self.assertFalse(ok)
        self.assertIn("not in the list", why)
        refuse = {"measure": "refuse", "by": "", "top": ""}
        self.assertTrue(bench.score_tile({"tiles": []}, refuse, set())[0])
        for missing in ({}, {"tiles": None}):
            self.assertFalse(bench.score_tile(missing, refuse, set())[0])
        primary = {"vals": ["sales"], "rows": ["region"]}
        for tiles in ([dict(primary, vals=["sales", "made_up"])], [primary, {"vals": ["made_up"]}]):
            ok, why = bench.score_tile({"tiles": tiles}, want, {"sales", "region"})
            self.assertFalse(ok)
            self.assertEqual(why, "field not in the list: made_up")
        self.assertFalse(bench.score_tile({"tiles": [{"vals": ["sales"], "rows": []}]}, refuse, {"sales"})[0])
        # replies of the wrong shape are misses, not crashes (BEAST, Habitat 596)
        for odd in ({"tiles": [[1]]}, {"tiles": [{"rows": [{"id": "region"}], "vals": ["sales"]}]}, {"tiles": [{"rows": [19], "vals": [2]}]}, [1, 2], {"tiles": "x"}):
            ok, why = bench.score_tile(odd, want, {"sales", "region"})
            self.assertFalse(ok)
            self.assertIn("not a plan", why)
        self.assertEqual(bench.norm("phi4"), "phi4:latest")
        self.assertEqual(bench.norm("qwen3:14b"), "qwen3:14b")


if __name__ == "__main__":
    unittest.main()
