# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witnesses for pipeline_bridge.py (DRAFT). Run: python -m unittest test_pipeline_bridge   (from this folder)

They check that the page shows what the kernel did, not what we hoped it did: the refusal is a real refusal, holds
carry the kernel's codes, the two-clock counts come from the kernel's own believed(), and the page reuses Studio's
stylesheet and chart functions instead of copies.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline_bridge as pb  # noqa: E402

k = pb.k


class PipelineBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pb.export.truth = cls.truth = pb.truth_runs()
        cls.conn, cls.it, cls.log, cls.manifest = pb.run()
        cls.data = pb.export(cls.conn, cls.it, cls.log, cls.manifest)
        cls.by = {x["batch"]: x for x in cls.log}

    def test_east_calder_first_attempt_is_refused_and_leaves_nothing(self):
        refused = self.by["ELIG-A-EC"]
        self.assertFalse(refused["ok"])
        self.assertTrue(all("is not a valid date" in r or "isn't a calendar date" in r for r in refused["reasons"]))
        n = self.conn.execute("SELECT COUNT(*) FROM store WHERE admitted_in = 'ELIG-A-EC'").fetchone()[0]
        self.assertEqual(n, 0, "a refused unit must leave no store rows (C7)")
        steps = k.receipts(self.conn, "run:ELIG-A-EC")
        self.assertEqual(steps[-1][1], "refuse admission unit", "the refusal receipt survives")

    def test_re_admission_is_a_new_batch_after_a_recorded_decision(self):
        self.assertTrue(self.by["ELIG-A-EC.r2"]["ok"])
        d = self.conn.execute("SELECT decided_by FROM decisions WHERE decision_id = 'D-PIPE-01'").fetchone()
        self.assertIn("not a person", d[0], "a scripted rule must never be presented as a person's decision")

    def test_every_other_unit_is_admitted(self):
        self.assertEqual([x["batch"] for x in self.log if not x["ok"]], ["ELIG-A-EC"])

    def test_holds_use_kernel_codes_and_keep_evidence(self):
        codes = {h[6] for h in self.data["holds"]}
        self.assertTrue(codes <= {"HOLD-UNKNOWN-CODE", "HOLD-BLANK", "HOLD-CONFLICT", "HOLD-REVERSED-SPAN"}, codes)
        self.assertTrue(all(h[2] and h[3] for h in self.data["holds"]), "every hold names its source row and entity")

    def test_two_meanings_stay_two_keys(self):
        heron = self.conn.execute("SELECT COUNT(*) FROM current WHERE attr = 'paid_total' AND source LIKE 'HW %'").fetchone()[0]
        others = self.conn.execute("SELECT COUNT(*) FROM current WHERE attr = 'paid_delta' AND source NOT LIKE 'HW %'").fetchone()[0]
        self.assertEqual((heron, others), (0, 0), "Heronwood deltas and other payers' totals must not share a key (C8)")

    def test_two_clock_counts_come_from_believed(self):
        for c in self.data["cutoffs"]:
            n = sum(1 for r in k.believed(self.conn, c["as_of_utc"]) if r[0].startswith("clm:") and r[1] == "svc_from")
            self.assertEqual(n, sum(self.data["known"][c["cutoff_id"]].values()))
        ye, final = self.data["known"]["CUT-2024-YE"], self.data["known"]["CUT-FINAL"]
        self.assertLess(sum(ye.values()), sum(final.values()), "later loads add claim versions")

    def test_unparsed_span_dates_are_held_not_opened(self):
        """A coverage span whose start or end doesn't parse is held at intake, never admitted as an open-ended span."""
        held = [h for h in self.it.pre_holds if h["code"] == "HOLD-UNPARSED-DATE"]
        self.assertTrue(held and all(h["attr"] == "coverage" for h in held), held)
        n = self.conn.execute("SELECT COUNT(*) FROM store WHERE attr = 'coverage' AND valid_from IS NULL").fetchone()[0]
        self.assertEqual(n, 0, "no coverage span may start at 'always'")

    def test_export_keeps_one_copy_of_a_repeated_row(self):
        staged = self.conn.execute("SELECT COUNT(*) FROM intake WHERE entity NOT LIKE 'term:%'").fetchone()[0]
        self.assertEqual(len(self.data["intake"]), staged, "the page's gate sees what the kernel staged, once")

    def test_never_reads_the_planted_list(self):
        src = open(os.path.join(HERE, "pipeline_bridge.py")).read()
        self.assertNotIn("planted_cases", src)
        self.assertNotIn('"planted"', src)

    def test_page_reuses_studio(self):
        page = open(os.path.join(HERE, "pipeline_app.html")).read()
        self.assertIn("/*STUDIO_CSS*/", page)
        self.assertNotIn("function vizSankey(", page, "the Sankey comes from app.html at build time, not a copy")
        app = open(os.path.join(HERE, "app.html")).read()
        js = app[app.index("<script>", app.index('id="bi-export"')) + 8: app.rindex("</script>")]
        for name in ("vizSankey", "vizSankey3D", "s3dLayout", "s3dStep", "heatCol", "s3dWake", "s3armPaint"):
            self.assertTrue(pb.studio_function(js, name).startswith("function " + name))
        self.assertTrue(pb.studio_function(js, "aiPoint").startswith("async function aiPoint"))
        self.assertTrue(pb.studio_const(js, "LAYERS").startswith("const LAYERS = {"))
        self.assertNotIn("async function aiPoint(", page, "the AI pointer comes from app.html, not a copy")

    def test_speedup_changes_nothing(self):
        """The index and case-sensitive LIKE in run() are for speed only: a plain run gives the same results.
        (Slow: the plain kernel takes about 40 seconds.)"""
        plain_conn, _it, plain_log, _m = pb.run(fast=False)
        self.assertEqual(pb.summary(plain_conn, plain_log), pb.summary(self.conn, self.log))
        q = "SELECT entity, attr, value, valid_from, valid_to, approval, admitted_in FROM store ORDER BY stmt_id"
        self.assertEqual(plain_conn.execute(q).fetchall(), self.conn.execute(q).fetchall())

    def test_truth_covers_every_choice(self):
        self.assertEqual(set(self.data["truth"]), set(pb.ADJUSTMENTS) | {"all_fixes"})
        allf = self.truth["all_fixes"]
        # the five fixes release every stage-A hold but two that no curation choice can fix:
        # - the planted reversed span (OCC-011): its last valid day comes before its first; F-F3 holds it until the
        #   source corrects it
        # - BBM001063-01's two coverage periods, PPO through 2024-06-20 and HMO from 2024-06-15: they overlap with
        #   different plans and different starts, which the kernel holds as a conflict since the 2026-12-25 cold read
        #   (break 7, _overlaps); a person decides which plan held on the shared days
        self.assertEqual(allf["holds"], {"HOLD-REVERSED-SPAN": 3, "HOLD-CONFLICT": 2},
                         "the five fixes release every other stage-A hold")
        self.assertEqual(self.truth["strict_policy"]["approved"], 0, "a strict policy approves no data row")
        refused = [b for b, x in self.truth["no_ec_format"]["batches"].items() if not x[0]]
        self.assertTrue(all("EC" in b for b in refused) and len(refused) > 1, refused)

    @unittest.skipUnless(shutil.which("node"), "needs node to run the page's gate")
    def test_page_gate_matches_the_kernel(self):
        """Runs the page's own gate (pipeline_app.html, PAGE-GATE section) on the exported staged values, for the
        recorded run, every single choice, all five fixes, and mixes the page never showed the kernel."""
        mixes = [["no_ec_format", "zip_pad"], ["strict_policy", "aid_blank"], ["sex_u", "bb_susp", "strict_policy"]]
        truth = dict(self.truth)
        for m in mixes:
            c, _i, l, _m = pb.run(frozenset(m))
            truth["mix:" + ",".join(m)] = pb.summary(c, l)
        page = open(os.path.join(HERE, "pipeline_app.html")).read()
        gate = page[page.index("// PAGE-GATE-START"):page.index("// PAGE-GATE-END")]
        d = dict(self.data, truth=truth)
        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "d.json"), "w").write(json.dumps(d))
            open(os.path.join(tmp, "gate.js"), "w").write(gate)
            script = r"""
const fs = require('fs'), dir = process.argv[1];
const D = JSON.parse(fs.readFileSync(dir + '/d.json', 'utf8'));
const S = D.strings, str = i => i < 0 ? null : S[i];
const ROWS = D.store.map(r => ({e:str(r[1]), a:str(r[2]), ap:str(r[6]), sup:str(r[10])}));
const LOG = D.log, HOLDS = D.holds.map(h => ({code:h[6]}));
eval(fs.readFileSync(dir + '/gate.js', 'utf8') + `
const out = {recorded: sameResult(simulate([]), RECORDED)};
Object.entries(D.truth).forEach(([n, t]) => out[n] = sameResult(simulate(n.startsWith('mix:') ? n.slice(4).split(',') : truthAdj(n)), t));
// every staged value's own verdict (R.oc, drawn by the Every row tab) must add up to the per-unit counts above
const rowsAddUp = sim => { const per = {}; INTAKE.forEach(r => { const o = sim.oc[r.i], x = per[r.b] = per[r.b] || [0, 0, 0, 0];
  if (o.startsWith('admitted')) x[0]++; else if (o.startsWith('held')) x[1]++; else if (o.startsWith('refused')) x[2]++; else if (o === 'not staged') x[3]++; });
  const why = []; Object.entries(sim.batches).forEach(([b, [ok, adm, held]]) => { const x = per[b] || [0, 0, 0, 0];
    if (ok ? (x[0] !== adm || x[1] !== held || x[2]) : (x[0] || x[1] || x[2] !== (IBY[b] || []).length)) why.push(b + ': rows ' + x.join('/') + ', unit ' + [ok, adm, held].join('/')); });
  return why; };
out['rows:recorded'] = rowsAddUp(simulate([]));
Object.keys(D.truth).forEach(n => out['rows:' + n] = rowsAddUp(simulate(n.startsWith('mix:') ? n.slice(4).split(',') : truthAdj(n))));
console.log(JSON.stringify(out));`);
"""
            res = subprocess.run(["node", "-e", script, tmp], capture_output=True, text=True, timeout=120)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout)
        self.assertEqual(len(out), 2 * (len(truth) + 1))
        for name, why in out.items():
            self.assertEqual(why, [], "page gate and kernel differ for %s: %s" % (name, why[:3]))


if __name__ == "__main__":
    unittest.main()
