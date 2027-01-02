# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for P1b, your Power BI semantic model improved (DRAFT). Every check has a known-bad input it must
reject.

  python -m unittest test_pbi_improve -v        (from modules/pbi-improve)

Microsoft's Tabular Object Model loads the written model when DERPY_TOMCHECK is set (tools/bi-check/tomcheck).
The semantic layer we hold comes from the SQLite demo warehouse (modules/bi-blend/demo_warehouse.py).
"""
import csv
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbi_improve as pi  # noqa: E402
import team_model  # noqa: E402

blend, dbc = pi.blend, pi.dbc
sys.path.insert(0, os.path.join(HERE, "..", "bi-blend"))
import demo_warehouse as dw  # noqa: E402

DEFN = team_model.NAME + ".SemanticModel/definition"


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def put(path, s):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def same_tree(a, b):
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    for sub in cmp.common_dirs:
        if not same_tree(os.path.join(a, sub), os.path.join(b, sub)):
            return False
    return all(filecmp.cmp(os.path.join(a, f), os.path.join(b, f), shallow=False) for f in cmp.common_files)


def tom(folder):
    exe = os.environ["DERPY_TOMCHECK"]
    p = subprocess.run(["dotnet", exe, folder] if exe.endswith(".dll") else [exe, folder], capture_output=True, text=True)
    if not p.stdout.strip().startswith("{"):
        raise AssertionError("TOM refused the model: " + (p.stderr.strip().splitlines() or ["?"])[0])
    return json.loads(p.stdout)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="pbi-improve-")
        cls.team = os.path.join(cls.tmp, "team")
        team_model.write(cls.team)
        cls.url = dw.build_sqlite(os.path.join(cls.tmp, "sq"))
        cls.ours = blend.read_rows(os.path.join(cls.tmp, "sq", "metadata.csv"))
        cls.cat = dbc.catalog(dbc.connect(cls.url))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def project(self):
        d = tempfile.mkdtemp(dir=self.tmp)
        shutil.copytree(self.team, os.path.join(d, "p"))
        return os.path.join(d, "p")

    def read(self, project=None, ours=True):
        project = project or self.project()
        out = tempfile.mkdtemp(dir=self.tmp)
        res = pi.run(project, out, self.ours if ours else None, self.cat if ours else None)
        return project, out, res

    def write(self, project, rows_path):
        out = os.path.join(tempfile.mkdtemp(dir=self.tmp), "written")
        rep, rec = pi.publish(project, rows_path, out)
        return out, rep, rec


class Step1Read(Base):
    def test_padded_tokens_in_project(self):
        p = self.project()
        path = os.path.join(p, DEFN, "tables", "dim_payer.tmdl")
        src = text(path).replace("dataType: string", "dataType: string \t").replace(
            "summarizeBy: none", "summarizeBy: none  ").replace(
            "sourceColumn: payer_name", "isHidden \t\n\t\tsourceColumn: payer_name")
        put(path, src.replace("\n", "\r\n"))
        inv = pi.load(p)
        payer = next(t for t in inv["tables"] if t["name"] == "dim_payer")
        cols = {c["name"]: c for c in payer["columns"]}
        self.assertEqual(cols["payer_code"]["datatype"], "string")
        self.assertTrue(cols["payer_name"]["hidden"])
        self.assertFalse(any(i["kind"] == "summed_key" and i["subject"] == "column:dim_payer[payer_code]"
                             for i in pi.issues(inv)))
        self.assertEqual(pi.edit_table(src, "dim_payer", {"column:dim_payer[payer_name]": {"hidden": False}}),
                         src.replace("\t\tisHidden \t\n", ""))

    def test_raw_crlf_properties_keep_text_padding(self):
        lines = "table T\r\n\tcolumn C\r\n\t\tdataType: string\r\n\t\tsourceColumn: C  \r\n\t\tformatString: 0 \r\n".split("\n")
        props = pi.parse_objects(lines)[1]["props"]
        self.assertEqual(props["dataType"], (2, "string"))
        self.assertEqual(props["sourceColumn"], (3, "C  "))
        self.assertEqual(props["formatString"], (4, "0 "))

    def test_inventory(self):
        inv = pi.load(self.team)
        names = [t["name"] for t in inv["tables"]]
        self.assertIn("fct_claim", names)
        self.assertEqual(len(inv["auto_dates"]), 2)                     # Desktop's local date table and its template
        claim = next(t for t in inv["tables"] if t["name"] == "fct_claim")
        self.assertEqual(claim["db_table"], "fct_claim")
        self.assertEqual(claim["mode"], "import")
        self.assertEqual(next(m for m in claim["measures"] if m["name"] == "Total Paid")["expr"], "SUM(fct_claim[paid_amt])")
        self.assertEqual(next(c for c in claim["columns"] if c["name"] == "paid_amt")["summarize"], "sum")
        self.assertIn((("fct_claim", "payer_code"), ("dim_payer", "payer_code")), {(r["from"], r["to"]) for r in inv["relationships"]})
        self.assertIn(("dim_payer", "payer_name"), inv["used"])          # the project's own report uses it

    def test_relationship_activity_padding(self):
        p = self.project()
        path = os.path.join(p, DEFN, "relationships.tmdl")
        src = text(path)
        for flag, expected in [("false  \t", False), ("true \t", True), ("false", False)]:
            with self.subTest(flag=flag):
                put(path, src.replace("\tfromColumn:", "\tisActive: " + flag + "\n\tfromColumn:", 1).replace("\n", "\r\n"))
                rels = pi.load(p)["relationships"]
                self.assertIs(rels[0]["active"], expected)
                self.assertTrue(rels[1]["active"])  # omitted defaults to active

    def test_raw_description_line_endings(self):
        for newline in ("\n", "\r\n"):
            lines = newline.join(["table T", "\t/// First  ", "\t///", "\t/// Last\t", "\tcolumn C", ""]).split("\n")
            self.assertEqual(pi.parse_objects(lines)[1]["description"], "First  \n\nLast\t")

    def test_their_rows_are_theirs_and_approved(self):
        rows = pi.their_rows(pi.load(self.team))
        self.assertTrue(all(r["origin"] == "powerbi" and r["status"] == "approved" for r in rows))
        self.assertFalse([r for r in rows if "LocalDateTable" in r["subject"]])   # Desktop's own, not the team's

    def test_bim_projects_are_named_not_guessed(self):
        d = tempfile.mkdtemp(dir=self.tmp)
        os.makedirs(os.path.join(d, "X.SemanticModel"))
        put(os.path.join(d, "X.SemanticModel", "model.bim"), "{}")
        with self.assertRaisesRegex(ValueError, "TMDL format"):
            pi.load(d)

    def test_names_parse(self):
        self.assertEqual(pi._name("'It''s here' = 1"), ("It's here", " = 1"))
        self.assertEqual(pi._name("fct_claim.payer_code"), ("fct_claim", ".payer_code"))
        self.assertEqual(pi._name("'Member month'.'Paid (row)'")[0], "Member month")
        with self.assertRaises(ValueError):
            pi._name("'never closed")


class Step2Issues(Base):
    def test_what_trips_people_up(self):
        iss = pi.issues(pi.load(self.team))
        kinds = {(i["kind"], i["subject"]) for i in iss}
        self.assertIn(("summed_key", "column:dim_month[cal_year]"), kinds)
        self.assertIn(("row_ratio", "measure:fct_claim[Allowed to Billed]"), kinds)
        self.assertIn(("no_format", "measure:fct_claim[PMPM]"), kinds)
        self.assertIn(("flat", "table:fct_claim"), kinds)
        self.assertIn(("key_twice", "column:fct_claim[payer_code]"), kinds)
        self.assertNotIn(("key_twice", "column:fct_claim[paid_date]"), kinds)   # to Desktop's hidden calendar: not a key shown twice
        self.assertTrue(any(k == "auto_date" for k, _s in kinds))
        self.assertNotIn(("summed_key", "column:fct_claim[paid_amt]"), kinds)  # money is meant to add up


class Step3Propose(Base):
    def test_ours_first_then_rules(self):
        _p, _out, res = self.read()
        prop = {(r["subject"], r["attr"]): r for r in res["rows"] if r["status"] == "proposed"}
        d = prop[("measure:fct_claim[Total Paid]", "description")]
        self.assertEqual(d["origin"], "ours")
        self.assertIn("settled paid position", d["value"])
        self.assertIn("In DERPYBase: Paid amount (settled).", d["value"])
        self.assertEqual(prop[("measure:fct_claim[Total Paid]", "folder")]["value"], "Cost\\Paid")       # nested natively
        self.assertEqual(prop[("column:dim_month[cal_year]", "summarize")]["value"], "none")
        self.assertEqual(prop[("hierarchy:dim_month[Year > Month]", "levels")]["value"], '["cal_year","month_key"]')
        self.assertNotIn(("measure:fct_claim[Allowed to Billed]", "format"), prop)      # "X to Y" could be a ratio or a range
        self.assertNotIn("Held:", d["value"])                                            # true of our file, not of theirs
        self.assertNotIn("DERPY formula", d["value"])
        col = prop.get(("column:fct_claim[paid_amt]", "description"))
        self.assertTrue(col is None or "settled paid position" not in col["value"])      # never a measure's text on a column
        self.assertEqual(prop[("measure:fct_claim[PMPM]", "format")]["origin"], "rule")
        self.assertIn("formula is the team's", prop[("measure:fct_claim[Allowed to Billed]", "description")]["note"])

    def test_without_our_layer_rules_still_help(self):
        _p, _out, res = self.read(ours=False)
        origins = {r["origin"] for r in res["rows"] if r["status"] == "proposed"}
        self.assertEqual(origins, {"rule"})

    def test_the_teams_own_words_are_never_overwritten(self):
        p = self.project()
        f = os.path.join(p, DEFN, "tables", "fct_claim.tmdl")
        put(f, text(f).replace("\tmeasure 'Total Paid'", "\t/// Our own words.\n\tmeasure 'Total Paid'")
               .replace("\tcolumn bill_kind", "\t/// What kind of bill.\n\tcolumn bill_kind"))
        _p, _out, res = self.read(p)
        for s in ("measure:fct_claim[Total Paid]", "column:fct_claim[bill_kind]"):
            self.assertFalse([r for r in res["rows"] if r["subject"] == s and r["attr"] == "description" and r["status"] == "proposed"], s)

    def test_hides_spare_fields_the_report_uses(self):
        _p, _out, res = self.read()
        hides = {r["subject"] for r in res["rows"] if r["attr"] == "hidden" and r["status"] == "proposed"}
        self.assertIn("column:fct_claim[payer_code]", hides)
        self.assertNotIn("column:fct_claim[member_id]", hides)                  # on the report's table visual
        self.assertNotIn("column:fct_claim[paid_date]", hides)


class Step4Fill(Base):
    def test_fill_and_accept_check_every_value(self):
        _p, out, res = self.read()
        self.assertTrue(any(f["subject"] == "column:fct_claim[svc_month]" for f in res["fill"]))
        fp = os.path.join(out, "mine.csv")
        with open(fp, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["subject", "attr", "value"])
            w.writeheader()
            w.writerows([{"subject": "column:fct_claim[svc_month]", "attr": "description", "value": "Month of service, YYYY-MM."},
                         {"subject": "column:fct_claim[svc_month]", "attr": "hidden", "value": "maybe"},
                         {"subject": "column:dim_month[cal_year]", "attr": "summarize", "value": "avg"},
                         {"subject": "column:fct_claim[svc_month]", "attr": "name", "value": "Service month"},
                         {"subject": "column:fct_claim[svc_month]", "attr": "folder", "value": "Time\nTwo lines"}])
        new, skipped = pi.accept(fp, os.path.join(out, "rows.csv"))
        self.assertEqual([(r["attr"], r["status"], r["origin"]) for r in new], [("description", "proposed", "fill")])
        self.assertEqual(len(skipped), 4)

    def test_approve_all_never_hides_unless_asked(self):
        _p, out, _res = self.read()
        rp = os.path.join(out, "rows.csv")
        got = pi.approve_all(rp)
        self.assertFalse([r for r in got if r["attr"] == "hidden"])
        self.assertTrue(pi.approve_all(rp, kinds=("hides",)))


class Step5Write(Base):
    def test_nothing_approved_gives_the_project_back_byte_for_byte(self):
        p, out, _res = self.read()
        # approving what the file already says changes nothing either
        blend.write_rows([blend.row("column:fct_claim[paid_amt]", "summarize", "sum", "person"),
                          blend.row("column:fct_claim[member_id]", "hidden", False, "person")], os.path.join(out, "rows.csv"), append=True)
        w, rep, _rec = self.write(p, os.path.join(out, "rows.csv"))
        self.assertEqual(rep["changed"], [])
        os.remove(os.path.join(w, "change-note.md"))
        os.remove(os.path.join(w, "receipt.json"))
        self.assertTrue(same_tree(p, w))

    def test_approved_metadata_is_written_and_reads_back(self):
        p, out, _res = self.read()
        rp = os.path.join(out, "rows.csv")
        pi.approve_all(rp)
        pi.approve_all(rp, kinds=("hides",))
        w, rep, rec = self.write(p, rp)
        self.assertEqual(rec["refused"], [])
        inv = pi.load(w)
        claim = next(t for t in inv["tables"] if t["name"] == "fct_claim")
        tp = next(m for m in claim["measures"] if m["name"] == "Total Paid")
        self.assertEqual(tp["folder"], "Cost\\Paid")
        self.assertTrue(tp["format"].startswith("\\$#,0.00"))
        self.assertIn("settled paid position", tp["description"])
        self.assertTrue(next(c for c in claim["columns"] if c["name"] == "payer_code")["hidden"])
        month = next(t for t in inv["tables"] if t["name"] == "dim_month")
        self.assertEqual(month["hierarchies"][0]["levels"], ["cal_year", "month_key"])
        cy = text(os.path.join(w, DEFN, "tables", "dim_month.tmdl"))
        block = cy.split("column cal_year", 1)[1].split("\tcolumn ", 1)[0]
        self.assertIn("summarizeBy: none", block)
        self.assertIn("SummarizationSetBy = User", block)        # or Desktop re-infers 'sum' at the next refresh
        self.assertEqual(pi._sig(inv), pi._sig(pi.load(p)))      # every name, expression, type and source kept
        note = text(os.path.join(w, "change-note.md"))
        self.assertIn("`fct_claim[paid_amt]` -> Paid (row, USD)", note)   # the column's caption, not the measure's: suggested, not done
        self.assertIn("`fct_claim[load_batch]` -> Load Batch", note)            # a plain rule where we know nothing
        self.assertIn("Hidden now", note)

    def test_unhide_and_replace_a_description(self):
        p = self.project()
        f = os.path.join(p, DEFN, "tables", "dim_payer.tmdl")
        put(f, text(f).replace("\tcolumn payer_code\n", "\t/// old words\n\t/// on two lines\n\tcolumn payer_code\n\t\tisHidden\n"))
        rp = os.path.join(tempfile.mkdtemp(dir=self.tmp), "rows.csv")
        blend.write_rows(pi.their_rows(pi.load(p)) + [
            blend.row("column:dim_payer[payer_code]", "description", "New words.", "person"),
            blend.row("column:dim_payer[payer_code]", "hidden", False, "person")], rp)
        w, rep, _rec = self.write(p, rp)
        out = text(os.path.join(w, DEFN, "tables", "dim_payer.tmdl"))
        self.assertIn("\t/// New words.\n\tcolumn payer_code\n", out)
        self.assertNotIn("old words", out)
        self.assertNotIn("isHidden", out.split("column payer_code", 1)[1].split("\tcolumn", 1)[0])

    def test_refusals(self):
        p = self.project()
        rp = os.path.join(tempfile.mkdtemp(dir=self.tmp), "rows.csv")
        blend.write_rows(pi.their_rows(pi.load(p)) + [
            blend.row("column:fct_claim[paid_amt]", "name", "Paid", "person"),                 # renames break reports
            blend.row("measure:fct_claim[PMPM]", "expression", "1", "person"),
            blend.row("hierarchy:dim_month[Broken]", "levels", ["cal_year", "nope"], "person"),
            blend.row("column:dim_month[month_key]", "sort_by", "nope", "person"),
            blend.row("measure:fct_claim[PMPM]", "summarize", "none", "person"),
            blend.row("column:fct_claim[no_such]", "description", "x", "person"),
            blend.row("table:fct_claim", "folder", "X", "person"),
            blend.row("hierarchy:dim_month[cal_year]", "levels", ["cal_year"], "person"),
            blend.row("column:dim_month[cal_year]", "summarize", "avg", "person"),
            blend.row("column:fct_claim[paid_amt]", "suggested_name", "Paid amount", "person")], rp)
        w, rep, rec = self.write(p, rp)
        self.assertEqual(rep["changed"], [])
        self.assertEqual(len(rec["refused"]), 10)
        self.assertIn("breaks every report", next(x["why"] for x in rec["refused"] if x["attr"] == "suggested_name"))
        self.assertTrue(same_tree(os.path.join(p, DEFN), os.path.join(w, DEFN)))

    def test_existing_hierarchy_levels_are_left_alone(self):
        p = self.project()
        f = os.path.join(p, DEFN, "tables", "dim_month.tmdl")
        put(f, text(f).replace("\tpartition", "\thierarchy Years\n\t\tlevel cal_year\n\t\t\tcolumn: cal_year\n\n\tpartition", 1))
        rp = os.path.join(tempfile.mkdtemp(dir=self.tmp), "rows.csv")
        blend.write_rows(pi.their_rows(pi.load(p)) + [blend.row("hierarchy:dim_month[Years]", "levels", ["cal_year", "month_key"], "person")], rp)
        _w, rep, _rec = self.write(p, rp)
        self.assertEqual(rep["changed"], [])
        self.assertIn("can break visuals", rep["refused"][0]["why"])

    def test_an_edit_that_would_touch_a_name_writes_nothing(self):
        p, out, _res = self.read()
        rp = os.path.join(out, "rows.csv")
        pi.approve_all(rp)
        real = pi.edit_table

        def sloppy(t, tname, changes):
            return real(t, tname, changes).replace("measure 'Total Paid'", "measure 'Total paid'")
        dest = os.path.join(tempfile.mkdtemp(dir=self.tmp), "written")
        with mock.patch.object(pi, "edit_table", sloppy):
            with self.assertRaisesRegex(RuntimeError, "refused"):
                pi.write_back(p, blend.read_rows(rp), dest)
        self.assertFalse(os.path.exists(dest))

    def test_never_writes_over_the_original(self):
        p, out, _res = self.read()
        with self.assertRaises(ValueError):
            pi.write_back(p, blend.read_rows(os.path.join(out, "rows.csv")), p)

    def test_never_deletes_what_it_did_not_write(self):
        p, out, _res = self.read()
        rows = blend.read_rows(os.path.join(out, "rows.csv"))
        parent = os.path.dirname(p)
        put(os.path.join(parent, "sibling.txt"), "keep me")
        for bad in (parent, os.path.join(p, "inside")):                       # the project's parent, a folder inside it
            with self.assertRaisesRegex(ValueError, "outside the project"):
                pi.write_back(p, rows, bad)
        other = tempfile.mkdtemp(dir=self.tmp)
        put(os.path.join(other, "notes.txt"), "someone's work")
        with self.assertRaisesRegex(ValueError, "didn't write"):
            pi.write_back(p, rows, other)
        self.assertEqual(text(os.path.join(other, "notes.txt")), "someone's work")
        self.assertEqual(text(os.path.join(parent, "sibling.txt")), "keep me")
        self.assertTrue(os.path.isdir(os.path.join(p, DEFN)))
        w, _rep, _rec = self.write(p, os.path.join(out, "rows.csv"))
        pi.publish(p, os.path.join(out, "rows.csv"), w)                           # our own earlier output may be replaced

    def test_a_failed_write_leaves_nothing_behind(self):
        p = self.project()
        rp = os.path.join(tempfile.mkdtemp(dir=self.tmp), "rows.csv")
        blend.write_rows(pi.their_rows(pi.load(p)) + [blend.row("hierarchy:dim_month[Nowhere]", "folder", "Time", "person")], rp)
        w, rep, _rec = self.write(p, rp)
        self.assertEqual(rep["changed"], [])
        self.assertIn("no approved levels", rep["refused"][0]["why"])
        dest = os.path.join(tempfile.mkdtemp(dir=self.tmp), "written")
        with mock.patch.object(pi, "edit_table", side_effect=KeyError("boom")):
            with self.assertRaises(KeyError):
                pi.write_back(p, pi.their_rows(pi.load(p)) + [blend.row("column:dim_payer[payer_name]", "folder", "X", "person")], dest)
        self.assertFalse(os.path.exists(dest))

    def test_another_schema_is_another_table(self):
        p = self.project()
        f = os.path.join(p, DEFN, "tables", "fct_claim.tmdl")
        src = text(f)
        import re as _re
        put(f, _re.sub(r'Schema=\\?"[^"\\]*\\?"', 'Schema="otherpayer"', src))
        inv = pi.load(p)
        claim = next(t for t in inv["tables"] if t["name"] == "fct_claim")
        self.assertEqual(claim["schema"], "otherpayer")
        ours = dict(pi.our_layer(self.ours, self.cat), schema="heronwood")
        rows = pi.propose(inv, ours)
        self.assertFalse([r for r in rows if r["subject"].startswith(("column:fct_claim", "measure:fct_claim")) and r["origin"] == "ours"])
        put(f, src.replace("let", "let\n\t\t\t\tq = Value.NativeQuery(x, \"select 1\"),", 1))
        claim = next(t for t in pi.load(p)["tables"] if t["name"] == "fct_claim")
        self.assertIsNone(claim["db_table"])                                      # a native query is the team's own shape

    def test_windows_line_breaks_in_a_description(self):
        v, err = pi.check_value("description", "one\r\ntwo")
        self.assertIsNone(err)
        self.assertEqual(v, "one\ntwo")

    def test_line_endings_and_bom_are_kept(self):
        p = self.project()
        f = os.path.join(p, DEFN, "tables", "dim_payer.tmdl")
        raw = b"\xef\xbb\xbf" + text(f).replace("\n", "\r\n").encode()
        with open(f, "wb") as fh:
            fh.write(raw)
        rp = os.path.join(tempfile.mkdtemp(dir=self.tmp), "rows.csv")
        blend.write_rows(pi.their_rows(pi.load(p)) + [blend.row("column:dim_payer[payer_name]", "folder", "Coverage", "person")], rp)
        w, _rep, _rec = self.write(p, rp)
        with open(os.path.join(w, DEFN, "tables", "dim_payer.tmdl"), "rb") as fh:
            raw = fh.read()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        self.assertIn(b"displayFolder: Coverage\r\n", raw)

    def test_multi_line_and_fenced_expressions(self):
        src = ("table T\n\tlineageTag: x\n\n"
               "\tmeasure A =\n\t\t\tVAR x = 1\n\t\t\tRETURN\n\n\t\t\t\tx\n\t\tlineageTag: a\n\n"
               "\tmeasure B = ```\n\t\t\tVAR y = 2\n\t\t\tisHidden\n\t\t\tRETURN y\n\t\t\t```\n\t\tformatString: 0\n\n"
               "\tcolumn c\n\t\tdataType: string\n\t\tsourceColumn: c\n\n"
               "\tpartition T = m\n\t\tmode: import\n\t\tsource = x\n")
        objs = pi.parse_objects(src.split("\n"))
        a = next(o for o in objs if o["name"] == "A")
        bb = next(o for o in objs if o["name"] == "B")
        self.assertEqual(a["expr"], "VAR x = 1\nRETURN\n\nx")
        self.assertIn("isHidden", bb["expr"])
        self.assertNotIn("isHidden", bb["props"])                  # a word inside the fence isn't a property
        out = pi.edit_table(src, "T", {"measure:T[A]": {"folder": "F", "description": "d"},
                                       "measure:T[B]": {"format": "#,0", "hidden": True}})
        objs2 = pi.parse_objects(out.split("\n"))
        a2 = next(o for o in objs2 if o["name"] == "A")
        b2 = next(o for o in objs2 if o["name"] == "B")
        self.assertEqual(a2["expr"], a["expr"])
        self.assertEqual(b2["expr"], bb["expr"])
        self.assertEqual(a2["props"]["displayFolder"][1], "F")
        self.assertEqual(a2["description"], "d")
        self.assertEqual(b2["props"]["formatString"][1], "#,0")
        self.assertIn("isHidden", b2["props"])

    def test_expression_bodies_are_not_objects(self):
        src = ("table T\n\tlineageTag: x\n\n"
               "\tpartition T = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n\t\t\t\t\tcolumn = 1\n\t\t\t\tin\n\t\t\t\t\tcolumn\n\n"
               "\tcolumn c\n\t\tdataType: string\n\t\tsourceColumn: c\n")
        names = [(o["kind"], o["name"]) for o in pi.parse_objects(src.split("\n"))]
        self.assertIn(("column", "c"), names)
        self.assertNotIn(("column", "="), names)
        self.assertEqual(len([n for n in names if n[0] == "column"]), 1)
        src2 = ("table T\n\tlineageTag: x\n\n\tmeasure M = ```\n\t\t\tVAR a = 1\n\t\tcolumn ghost\n\t\t\tRETURN a\n\t\t\t```\n\n"
                "\tcolumn c\n\t\tdataType: string\n")              # inside a fence, any line is the expression's
        names2 = [(o["kind"], o["name"]) for o in pi.parse_objects(src2.split("\n"))]
        self.assertNotIn(("column", "ghost"), names2)                 # a line of the measure's expression, not a column


@unittest.skipUnless(os.environ.get("DERPY_TOMCHECK"), "set DERPY_TOMCHECK to run Microsoft's TOM")
class MicrosoftTOM(Base):
    def test_team_model_and_written_model_load(self):
        p, out, _res = self.read()
        before = tom(os.path.join(p, DEFN))
        self.assertEqual(before["errors"], [])
        rp = os.path.join(out, "rows.csv")
        pi.approve_all(rp)
        pi.approve_all(rp, kinds=("hides",))
        w, _rep, _rec = self.write(p, rp)
        after = tom(os.path.join(w, DEFN))
        self.assertEqual(after["errors"], [])
        tb = {t["name"]: t for t in before["tables"]}
        for t in after["tables"]:          # TOM's own view: every column, measure and relationship is the same object
            self.assertEqual([(c["name"], c["dataType"], c["sourceColumn"]) for c in t["columns"]],
                             [(c["name"], c["dataType"], c["sourceColumn"]) for c in tb[t["name"]]["columns"]])
            self.assertEqual([(m["name"], m["expression"]) for m in t["measures"]],
                             [(m["name"], m["expression"]) for m in tb[t["name"]]["measures"]])
        self.assertEqual(sorted(r["name"] for r in after["relationships"]), sorted(r["name"] for r in before["relationships"]))
        month = next(t for t in after["tables"] if t["name"] == "dim_month")
        self.assertEqual(month["hierarchies"][0]["levels"], ["cal_year", "month_key"])
        claim = next(t for t in after["tables"] if t["name"] == "fct_claim")
        self.assertEqual(next(m for m in claim["measures"] if m["name"] == "Total Paid")["displayFolder"], "Cost\\Paid")


class ReviewGroups(unittest.TestCase):
    def test_supported_groups_only(self):
        self.assertEqual(pi.DEFAULT_KINDS, ("descriptions", "pane", "formats"))
        self.assertEqual(set(pi.KINDS), set(pi.WRITABLE))
        self.assertIn("levels", pi.WRITABLE)
        self.assertNotIn("caption", pi.KINDS)


class C118RoundTripFidelity(unittest.TestCase):
    """C118-F01, F02, F04: multi-line DAX on '=' line, same-line M source, partially-refused hierarchy,
    bracketed table/column subjects, and quoted sourceColumn."""

    def test_c118_f01_multiline_dax_on_equals_line_not_split(self):
        src = (
            "table fct_sales\n"
            "\tcolumn amount\n\t\tdataType: double\n\t\tsourceColumn: amount\n\n"
            "\tmeasure 'Net Margin' = DIVIDE(\n"
            "\t\tSUM(fct_sales[amount]),\n"
            "\t\tCOUNTROWS(fct_sales)\n"
            "\t)\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n"
        )
        objs = pi.parse_objects(src.split("\n"))
        m = next(o for o in objs if o["kind"] == "measure")
        self.assertEqual(m["expr"], "DIVIDE(\nSUM(fct_sales[amount]),\nCOUNTROWS(fct_sales)\n)")
        out = pi.edit_table(src, "fct_sales", {"measure:fct_sales[Net Margin]": {"folder": "Finance", "format": "0.0%"}})
        lines = out.split("\n")
        self.assertLess(lines.index("\t)"), lines.index("\t\tdisplayFolder: Finance"))
        m2 = next(o for o in pi.parse_objects(lines) if o["kind"] == "measure")
        self.assertEqual(m2["expr"], m["expr"])
        self.assertEqual(m2["props"]["displayFolder"][1], "Finance")
        self.assertEqual(m2["props"]["formatString"][1], "0.0%")

    def test_c118_v2_bare_dax_words_blank_continuations_ishidden_and_ambiguous_hold(self):
        # 1. Bare DAX words (RETURN / Total) stay intact; displayFolder goes after Total and before lineageTag
        t_ret = (
            "table Sales\n"
            "\tmeasure Margin = VAR Total = SUM(Sales[Amount])\n"
            "\t\tRETURN\n"
            "\t\tTotal\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n"
        )
        out_ret = pi.edit_table(t_ret, "Sales", {"measure:Sales[Margin]": {"folder": "Finance"}})
        self.assertIn("measure Margin = VAR Total = SUM(Sales[Amount])\n\t\tRETURN\n\t\tTotal\n\t\tdisplayFolder: Finance\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111", out_ret)

        # 2. Blank line immediately after opening DIVIDE( stays intact; displayFolder goes after closing ')'
        t_blk = (
            "table Sales\n"
            "\tmeasure Margin = DIVIDE(\n"
            "\n"
            "\t\tSUM(Sales[Amount]),\n"
            "\t\tCOUNTROWS(Sales)\n"
            "\t)\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n"
        )
        out_blk = pi.edit_table(t_blk, "Sales", {"measure:Sales[Margin]": {"folder": "Finance"}})
        self.assertIn("measure Margin = DIVIDE(\n\n\t\tSUM(Sales[Amount]),\n\t\tCOUNTROWS(Sales)\n\t)\n\t\tdisplayFolder: Finance\n\t\tlineageTag: 11111111-1111-1111-1111-111111111111", out_blk)

        # 3. Genuine isHidden flag after multi-line RETURN/Total expression is preserved and parsed as hidden=True
        t_hid = (
            "table Sales\n"
            "\tmeasure Margin = VAR Total = SUM(Sales[Amount])\n"
            "\t\tRETURN\n"
            "\t\tTotal\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n"
        )
        m_hid = next(o for o in pi.parse_objects(t_hid.split("\n")) if o["kind"] == "measure")
        self.assertEqual(m_hid["expr"], "VAR Total = SUM(Sales[Amount])\nRETURN\nTotal")
        self.assertIn("isHidden", m_hid["props"])
        self.assertFalse(m_hid["ambiguous_expr"])
        out_hid = pi.edit_table(t_hid, "Sales", {"measure:Sales[Margin]": {"folder": "Finance"}})
        self.assertIn("\t\tTotal\n\t\tdisplayFolder: Finance\n\t\tisHidden\n\t\tlineageTag:", out_hid)

        # 4. Genuinely ambiguous boundary (VAR isHidden = 1 / RETURN / isHidden) is held cleanly with untouched file
        t_amb = (
            "table Sales\n"
            "\tmeasure Flag = VAR isHidden = 1\n"
            "\t\tRETURN\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n"
        )
        with tempfile.TemporaryDirectory() as d:
            proj = os.path.join(d, "proj")
            sm = os.path.join(proj, "M.SemanticModel", "definition")
            os.makedirs(os.path.join(sm, "tables"))
            with open(os.path.join(sm, "model.tmdl"), "w", encoding="utf-8") as fh:
                fh.write("model Model\n\tculture: en-US\n")
            with open(os.path.join(sm, "tables", "Sales.tmdl"), "w", encoding="utf-8") as fh:
                fh.write(t_amb)
            out_dir = os.path.join(d, "out")
            rep = pi.write_back(proj, [blend.row("measure:Sales[Flag]", "folder", "Finance", "person", "approved")], out_dir)
            self.assertEqual(rep["changed"], [])
            self.assertEqual(len(rep["refused"]), 1)
            self.assertIn("ambiguous", rep["refused"][0]["why"])
            with open(os.path.join(out_dir, "M.SemanticModel", "definition", "tables", "Sales.tmdl"), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), t_amb)

        # 5. Trailing operator (^ / ^ // comment), open brace, or unclosed block comment before bare flag is held cleanly
        for name, t_inc in [
            ("Pow", "table Sales\n\tmeasure Flag = VAR isHidden = 2 RETURN 3 ^\n\t\tisHidden\n\t\tlineageTag: 1111\n"),
            ("PowComment", "table Sales\n\tmeasure Flag = VAR isHidden = 2 RETURN 3 ^ // exponent\n\t\tisHidden\n\t\tlineageTag: 2222\n"),
            ("PowNoVar", "table Sales\n\tmeasure Flag = 3 ^\n\t\tisHidden\n\t\tlineageTag: 3333\n"),
            ("Brace", "table Sales\n\tmeasure Flag = 1 IN {\n\t\tisHidden\n\t\t}\n\t\tlineageTag: 4444\n"),
            ("BlockCmt", "table Sales\n\tmeasure Flag = 1 + /* note\n\t\tisHidden\n\t\t*/ 2\n\t\tlineageTag: 5555\n"),
            ("BrkUnclosed", "table Sales\n\tmeasure Flag = [Profit (est.\n\t\tisHidden\n\t\tlineageTag: 6666\n"),
            ("BrkUnclosedEsc", "table Sales\n\tmeasure Flag = [Profit ]]\n\t\tisHidden\n\t\tlineageTag: 7777\n"),
        ]:
            m_inc = next(o for o in pi.parse_objects(t_inc.split("\n")) if o["kind"] == "measure")
            self.assertTrue(m_inc["ambiguous_expr"], name)

        # 6. Bracketed DAX names with (, ', //, or escaped ]] are complete expressions, so genuine isHidden stays intact
        for name, expr_s in [
            ("BrkOpenParen", "[Profit (est.]"),
            ("BrkApostrophe", "[Bob's Sales]"),
            ("BrkSlashCmt", "[Sales // net]"),
            ("BrkEscClose", "[Profit ]] (est.]"),
            ("BrkVarName", "[VAR isHidden]"),
            ("CmtVar", "1 // VAR isHidden"),
        ]:
            t_brk = f"table Sales\n\tmeasure Flag = {expr_s}\n\t\tisHidden\n\t\tlineageTag: 8888\n"
            m_brk = next(o for o in pi.parse_objects(t_brk.split("\n")) if o["kind"] == "measure")
            self.assertFalse(m_brk["ambiguous_expr"], name)
            self.assertIn("isHidden", m_brk["props"], name)
            out_brk = pi.edit_table(t_brk, "Sales", {"measure:Sales[Flag]": {"folder": "Finance"}})
            self.assertIn(f"\tmeasure Flag = {expr_s}\n\t\tdisplayFolder: Finance\n\t\tisHidden\n", out_brk, name)

        # 7. Kernel and pbi_improve share the exact same TMDL boolean flag set
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kernel"))
        import bi_roundtrip as br
        self.assertEqual(pi.TMDL_BOOL_FLAGS, br._TMDL_BOOL_FLAGS)

    def test_c118_f01b_same_line_m_source_emits_no_fake_objects(self):
        src = (
            "table fct_sales\n"
            "\tcolumn amount\n\t\tdataType: double\n\t\tsourceColumn: amount\n\n"
            "\tpartition fct_sales = m\n\t\tmode: import\n"
            "\t\tsource = let\n\t\t\tSource = Sql.Database(\"srv\", \"db\"),\n"
            "\t\t\ttable = Source{[Schema=\"dbo\",Item=\"fct_sales\"]}[Data]\n\t\tin\n\t\t\ttable\n"
        )
        kinds = [(o["kind"], o["name"]) for o in pi.parse_objects(src.split("\n"))]
        self.assertEqual(kinds, [("table", "fct_sales"), ("column", "amount"), ("partition", "fct_sales")])

    def test_c118_f02_partially_refused_hierarchy_never_crashes(self):
        with tempfile.TemporaryDirectory() as d:
            proj = os.path.join(d, "proj")
            team_model.write(proj)
            rows = [
                blend.row("hierarchy:dim_member[BadHier]", "levels", ["no_such_col"], "person", "approved"),
                blend.row("hierarchy:dim_member[BadHier]", "folder", "People", "person", "approved"),
            ]
            rep = pi.write_back(proj, rows, os.path.join(d, "out"))
            self.assertEqual(rep["changed"], [])
            self.assertEqual(len(rep["refused"]), 2)

    def test_c118_f04_bracketed_table_and_quoted_source_column(self):
        self.assertEqual(pi.parse_subject("table:Sales [2026]"), ("table", "Sales [2026]", None))
        self.assertEqual(pi.parse_subject("column:Sales [2026][Revenue]"), ("column", "Sales [2026]", "Revenue"))
        self.assertEqual(pi.parse_subject("measure:Sales [2026][Total [USD]]"), ("measure", "Sales [2026]", "Total [USD]"))
        with tempfile.TemporaryDirectory() as d:
            proj = os.path.join(d, "proj")
            sm = os.path.join(proj, "M.SemanticModel", "definition")
            os.makedirs(os.path.join(sm, "tables"))
            with open(os.path.join(sm, "model.tmdl"), "w", encoding="utf-8") as fh:
                fh.write("model Model\n\tculture: en-US\n")
            with open(os.path.join(sm, "tables", "Sales.tmdl"), "w", encoding="utf-8") as fh:
                fh.write("table 'Sales [2026]'\n\tcolumn 'Paid Amount'\n\t\tdataType: double\n\t\tsourceColumn: 'Paid Amount'\n")
            inv = pi.load(proj)
            self.assertEqual(inv["tables"][0]["columns"][0]["source_column"], "Paid Amount")
            rows = [
                blend.row("table:Sales [2026]", "description", "2026 sales", "person", "approved"),
                blend.row("column:Sales [2026][Paid Amount]", "description", "Paid USD", "person", "approved"),
            ]
            rep = pi.write_back(proj, rows, os.path.join(d, "out"))
            self.assertEqual(rep["refused"], [])
            self.assertEqual(len(rep["changed"]), 2)


if __name__ == "__main__":
    unittest.main()
