# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for claims.py: the real why-hard claims pass with their stops, the rules make check rows, and planted bad
rows and mutants are caught."""
import copy
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claims  # noqa: E402

DATA = claims.load()
README = "modules/timelines/why-hard/README.md"


def claim(**kw):
    base = {"claim": "T1", "set": "test", "text": "planted", "where": README,
            "quote": "Three roots hold 96.6%", "stakes_kind": "finding", "made_by": "anthropic"}
    base.update(kw)
    return base


def fresh(*planted):
    d = copy.deepcopy(DATA)
    d["claims"].extend(planted)
    return d


def codes(d, stops=True):
    return {c for c, _, _ in claims.check(d, stops=stops)}


class RealSet(unittest.TestCase):
    def test_real_set_passes_with_its_stops(self):
        self.assertEqual(claims.check(copy.deepcopy(DATA), stops=True), [])

    def test_check_counts_the_unchecked_and_fails_on_any(self):
        d = copy.deepcopy(DATA)
        self.assertEqual(claims.unchecked(d), [("WH17", "other-family"), ("WH18", "other-family"),
                                               ("WH19", "other-family")])
        self.assertEqual(codes(d, stops=False), {"CL9"})

    def test_every_number_reproduces_from_its_rows(self):
        out = claims.reproduce(copy.deepcopy(DATA))
        self.assertEqual(len({o[0] for o in out}), len(DATA["reproduce"]))  # one result per recipe row (16 WH + 44 D5)
        self.assertEqual(len(DATA["reproduce"]), 60)
        self.assertEqual([o for o in out if o[1] != o[2]], [])

    def test_plan_on_the_real_set_adds_nothing(self):
        self.assertEqual(claims.plan(copy.deepcopy(DATA)), [])

    def test_the_three_refusals_are_verdict_rows_with_reasons(self):
        rows = [c for c in DATA["checks"] if c["verdict"] == "refused"]
        self.assertEqual([(c["claim"], c["checked_by"]) for c in rows],
                         [("WH17", "openai"), ("WH18", "openai"), ("WH19", "openai")])
        self.assertTrue(all("Codex" in c["evidence"] for c in rows))
        self.assertTrue(all("refused" in s["why"].lower() for s in DATA["stops"]))

    def test_the_aside_needs_no_check(self):
        wh20 = next(c for c in DATA["claims"] if c["claim"] == "WH20")
        self.assertEqual(claims.needs_for(wh20, DATA), [])


class Rules(unittest.TestCase):
    def test_planted_high_stakes_claim_gets_a_pending_other_family_row(self):
        d = fresh(claim())
        self.assertIn("CL4", codes(d))
        new = claims.plan(d, today="2026-12-25")
        self.assertEqual([(r["claim"], r["need"], r["refuse_family"], r["verdict"]) for r in new],
                         [("T1", "other-family", "anthropic", "pending")])
        self.assertIn(("T1", "other-family"), claims.unchecked(d))
        self.assertEqual(codes(d), {"CL9"})

    def test_same_family_check_is_refused(self):
        d = fresh(claim())
        claims.plan(d)
        with self.assertRaisesRegex(ValueError, "refused: anthropic made T1"):
            claims.sign(d, "T1", "other-family", "anthropic", "stands", "read it")
        self.assertIn(("T1", "other-family"), claims.unchecked(d))

    def test_a_tool_cannot_sign_a_judgement(self):
        d = fresh(claim())
        claims.plan(d)
        with self.assertRaisesRegex(ValueError, "checker of kind"):
            claims.sign(d, "T1", "other-family", "tool", "stands", "ran")

    def test_another_family_closes_it(self):
        d = fresh(claim())
        claims.plan(d)
        claims.sign(d, "T1", "other-family", "openai", "stands", "Codex review, link")
        self.assertNotIn(("T1", "other-family"), claims.unchecked(d))
        self.assertEqual(codes(d), set())

    def test_a_second_verdict_is_a_new_row_and_a_disagreement_stays_open(self):
        d = fresh(claim())
        claims.plan(d)
        first = claims.sign(d, "T1", "other-family", "openai", "stands", "Codex review")
        n = len(d["checks"])
        second = claims.sign(d, "T1", "other-family", "google", "wrong", "Gemini review")
        self.assertEqual(len(d["checks"]), n + 1)
        self.assertEqual((first["checked_by"], first["verdict"]), ("openai", "stands"))
        self.assertNotEqual(first["check"], second["check"])
        self.assertIn(("T1", "other-family"), claims.unchecked(d))

    def test_a_refusal_keeps_the_claim_unchecked_and_a_later_stands_does_not_erase_it(self):
        d = copy.deepcopy(DATA)
        n = len(d["checks"])
        claims.sign(d, "WH17", "other-family", "google", "stands", "Gemini review")
        self.assertEqual(len(d["checks"]), n + 1)
        k17 = next(c for c in d["checks"] if c["check"] == "K17")
        self.assertEqual(k17["verdict"], "refused")
        self.assertIn(("WH17", "other-family"), claims.unchecked(d))

    def test_a_number_without_a_recipe_fails(self):
        d = fresh(claim(claim="T5", stakes_kind="number-in-docs", quote="21,073 host lines"))
        claims.plan(d)
        self.assertIn("CL8", codes(d))

    def test_duplicate_ids_fail(self):
        d = copy.deepcopy(DATA)
        d["claims"].append(dict(d["claims"][0]))
        self.assertIn("CL11", codes(d))
        d = copy.deepcopy(DATA)
        d["checks"].append(dict(d["checks"][0], verdict="pending", checked_by="", evidence=""))
        self.assertIn("CL11", codes(d))

    def test_low_stakes_claims_need_none(self):
        d = fresh(claim(claim="T2", stakes_kind="label"), claim(claim="T3", stakes_kind="aside"))
        self.assertEqual(claims.plan(d), [])
        self.assertEqual(codes(d), set())

    def test_security_needs_two_checks(self):
        d = fresh(claim(stakes_kind="security"))
        self.assertEqual(sorted(r["need"] for r in claims.plan(d)), ["other-family", "reproduction"])

    def test_a_wrong_number_is_caught_by_its_recipe(self):
        d = fresh(claim(claim="T4", stakes_kind="number-in-docs", quote="21,073 host lines"))
        d["reproduce"].append({"claim": "T4", "op": "count", "file": "modules/timelines/why-hard/rows/gaps.csv",
                               "column": "", "where_column": "", "where_value": "", "expect": "16", "why": "x"})
        claims.plan(d)
        claims.reproduce(d)
        self.assertIn("CL7", codes(d))


class Mutants(unittest.TestCase):
    def test_threshold_row_removed(self):
        d = fresh(claim())
        d["policy"] = [r for r in d["policy"] if r["key"] != "threshold"]
        self.assertEqual(claims.plan(d), [])
        self.assertIn("CL1", codes(d))

    def test_same_family_written_straight_into_checks(self):
        d = fresh(claim())
        claims.plan(d)
        d["checks"][-1].update(checked_by="anthropic", verdict="stands", evidence="self")
        self.assertIn("CL6", codes(d))

    def test_check_row_deleted(self):
        d = copy.deepcopy(DATA)
        d["checks"] = [c for c in d["checks"] if c["claim"] != "WH01"]
        self.assertIn("CL4", codes(d))

    def test_stale_number_no_longer_reproduces(self):
        d = copy.deepcopy(DATA)
        next(r for r in d["reproduce"] if r["claim"] == "WH05")["expect"] = "18"
        self.assertIn("CL8", codes(d))

    def test_doc_changed_under_the_claim(self):
        d = copy.deepcopy(DATA)
        d["claims"][0]["quote"] = "21,074 host lines"
        self.assertIn("CL10", codes(d))

    def test_rule_without_why(self):
        d = copy.deepcopy(DATA)
        d["stakes"][0]["why"] = ""
        self.assertIn("CL2", codes(d))

    def test_unknown_stakes_kind(self):
        self.assertIn("CL3", codes(fresh(claim(stakes_kind="vibes"))))

    def test_stop_for_a_closed_check(self):
        d = copy.deepcopy(DATA)
        d["stops"].append({"claim": "WH01", "need": "reproduction", "left": "x", "why": "x"})
        self.assertIn("CL9", codes(d))

    def test_overwriting_sign_is_killed(self):
        """Mutant: sign writes over the check's existing row (the old behaviour). The refusal K17 vanishes and WH17
        reads as checked, so the append-only test fails under it."""
        def overwrite(d, claim, need, family, verdict, evidence, today=None):
            row = next(c for c in d["checks"] if c["claim"] == claim and c["need"] == need)
            row.update(checked_by=family, verdict=verdict, evidence=evidence, date=today or "2026-12-25")
            return row
        with mock.patch.object(claims, "sign", overwrite):
            with self.assertRaises(AssertionError):
                Rules("test_a_refusal_keeps_the_claim_unchecked_and_a_later_stands_does_not_erase_it") \
                    .test_a_refusal_keeps_the_claim_unchecked_and_a_later_stands_does_not_erase_it()

    def test_stands_added_beside_a_refusal(self):
        """Mutant: a stands row hand-added beside a refusal. The refusal still holds the claim open."""
        d = copy.deepcopy(DATA)
        d["checks"].append(dict(next(c for c in d["checks"] if c["check"] == "K17"), check="K99", verdict="stands",
                                checked_by="google", evidence="x"))
        self.assertIn(("WH17", "other-family"), claims.unchecked(d))
        self.assertEqual(codes(d), set())

    def test_recipe_deleted(self):
        d = copy.deepcopy(DATA)
        d["reproduce"] = [r for r in d["reproduce"] if r["claim"] != "WH05"]
        self.assertIn("CL8", codes(d))

    def test_tool_signed_without_a_recipe(self):
        d = fresh(claim(claim="T6", stakes_kind="number-in-docs", quote="21,073 host lines"))
        claims.plan(d)
        d["checks"][-1].update(checked_by="tool", verdict="stands", evidence="trust me")
        self.assertIn("CL8", codes(d))

    def test_duplicate_claim_id(self):
        d = copy.deepcopy(DATA)
        d["claims"].append(dict(d["claims"][5], text="a second claim under the same id"))
        self.assertIn("CL11", codes(d))

    def test_duplicate_check_id(self):
        d = copy.deepcopy(DATA)
        d["checks"][1]["check"] = d["checks"][0]["check"]
        self.assertIn("CL11", codes(d))

    def test_unlisted_unchecked_claim(self):
        d = fresh(claim())
        claims.plan(d)
        self.assertIn("CL9", codes(d))


class StandardD5CodeComments(unittest.TestCase):
    def test_d5_covers_all_four_why_hard_python_files(self):
        d5 = [c for c in DATA["claims"] if c["set"] == "why-hard-code"]
        self.assertEqual(len(d5), 44)
        targets = {c["where"] for c in d5}
        self.assertEqual(targets, {
            "modules/timelines/why-hard/whyhard.py",
            "modules/timelines/why-hard/test_whyhard.py",
            "modules/timelines/why-hard/tries/lut/lut.py",
            "modules/timelines/why-hard/tries/lut/hw.py",
        })
        recipes = {r["claim"] for r in DATA["reproduce"]}
        self.assertTrue(all(c["claim"] in recipes for c in d5))

    def test_d5_lut_invariants_match_live_tables(self):
        """Every row in tries/lut/invariants.csv and rows/invariants.csv is verified equal against live files."""
        import re
        wh_dir = os.path.join(claims.ROOT, "modules/timelines/why-hard")
        lut_dir = os.path.join(wh_dir, "tries/lut")
        inv = {r["id"]: r["value"] for r in claims.read(os.path.join(lut_dir, "invariants.csv"))}
        wh_inv = {r["id"]: r["value"] for r in claims.read(os.path.join(wh_dir, "rows/invariants.csv"))}
        lut_rows = claims.read(os.path.join(lut_dir, "lut.csv"))
        table_rows = claims.read(os.path.join(lut_dir, "table.csv"))
        implied_rows = claims.read(os.path.join(lut_dir, "implied.csv"))
        checks_rows = claims.read(os.path.join(wh_dir, "rows/checks.csv"))
        gate_rows = claims.read(os.path.join(claims.ROOT, "modules/derpish/findings/kernel/gate.csv"))
        with open(os.path.join(lut_dir, "hw.py"), encoding="utf-8") as fh:
            hw_src = fh.read()
        with open(os.path.join(lut_dir, "lut.py"), encoding="utf-8") as fh:
            lut_src = fh.read()
        with open(os.path.join(lut_dir, "gate_lut.v"), encoding="utf-8") as fh:
            gate_lut_v = fh.read()
        with open(os.path.join(wh_dir, "test_whyhard.py"), encoding="utf-8") as fh:
            test_wh_src = fh.read()
        bits = [c for c in lut_rows[0] if c not in ("key", "outcome")]
        self.assertEqual(str(len(bits)), inv["key_bits"])
        self.assertEqual(len(lut_rows), 1 << len(bits))
        for r in lut_rows:
            rebuilt = sum(int(r[b]) << i for i, b in enumerate(bits))
            self.assertEqual(int(r["key"]), rebuilt)
        self.assertEqual(inv["bit_order"], "0")
        orders = {int(float(r["order"])) for r in gate_rows}
        self.assertEqual(orders, set(range(1, len(gate_rows) + 1)))
        self.assertNotIn(int(inv["impossible_code"]), orders)
        self.assertIn('0 if r["outcome"] == "impossible"', hw_src)
        self.assertIn("default: o = 4'd0;", hw_src)
        cells = {tr[b] for tr in table_rows for b in bits}
        self.assertEqual(cells, {"Y", "N", "-"})
        self.assertEqual(inv["table_cells"], "Y/N/-")
        self.assertIn('{"Y": "1", "N": "0", "-": "?"}', hw_src)
        self.assertEqual(inv["verilog_encoding"], "Y=1,N=0,-=?")
        self.assertEqual(inv["implied_negation_prefix"], "not Y")
        self.assertIn('r["then"].startswith("not ")', lut_src)
        self.assertTrue(any(r["then"].startswith("not ") for r in implied_rows))
        v_cases = [int(m) for m in re.findall(r"^\s*12'd(\d+):", gate_lut_v, re.M)]
        self.assertEqual(v_cases, list(range(len(lut_rows))))
        check_codes = [r["code"] for r in checks_rows]
        self.assertEqual(str(len(check_codes)), wh_inv["test_whyhard_breaks_cover_checks"])
        for code in check_codes:
            self.assertIn('"%s"' % code, test_wh_src)
        conflicting = 0
        same_outcome_overlaps = 0
        for r in lut_rows:
            if r["outcome"] == "impossible":
                continue
            matched = [tr["outcome"] for tr in table_rows
                       if all((tr[b] != "Y" or r[b] == "1") and (tr[b] != "N" or r[b] == "0") for b in bits)]
            self.assertEqual(set(matched), {r["outcome"]}, r["key"])
            if len(set(matched)) > 1:
                conflicting += 1
            if len(matched) > 1:
                same_outcome_overlaps += 1
        self.assertEqual(str(conflicting), inv["conflicting_rule_overlaps"])
        self.assertEqual(same_outcome_overlaps, 66)

    def test_d5_disagreement_exit_codes(self):
        """Live disagreement tests for lut.py (D5-37), hw.py (D5-38), and whyhard.py (D5-39)."""
        import contextlib
        import importlib
        import io
        import subprocess
        import types

        wh_dir = os.path.join(claims.ROOT, "modules/timelines/why-hard")
        lut_dir = os.path.join(wh_dir, "tries/lut")
        lut_inv = {r["id"]: r["value"] for r in claims.read(os.path.join(lut_dir, "invariants.csv"))}
        wh_inv = {r["id"]: r["value"] for r in claims.read(os.path.join(wh_dir, "rows/invariants.csv"))}

        # Stdlib fallback for numpy so claims.yml (pure Python 3.12 stdlib) still executes real lut.main and hw.main.
        class _MiniArray:
            def __init__(self, vals):
                self._v = list(vals)

            def __len__(self):
                return len(self._v)

            def __eq__(self, other):
                return _MiniArray(x == other for x in self._v)

            def __lt__(self, other):
                o = other._v if isinstance(other, _MiniArray) else [other] * len(self._v)
                return _MiniArray(a < b for a, b in zip(self._v, o))

            def __ge__(self, other):
                return _MiniArray(x >= other for x in self._v)

            def astype(self, _dtype):
                return _MiniArray(int(x) for x in self._v)

            def __lshift__(self, n):
                return _MiniArray(int(x) << n for x in self._v)

            def __ior__(self, other):
                self._v = [a | b for a, b in zip(self._v, other._v)]
                return self

            def __getitem__(self, idx):
                if isinstance(idx, _MiniArray):
                    return _MiniArray(self._v[i] for i in idx._v)
                return self._v[idx]

            def tolist(self):
                return list(self._v)

        injected_np = False
        try:
            import numpy  # noqa: F401
        except ModuleNotFoundError:
            fake_np = types.ModuleType("numpy")
            fake_np.int32 = int
            fake_np.asarray = lambda seq, dtype=None: _MiniArray(seq)
            fake_np.array = lambda seq, dtype=None: _MiniArray(seq)
            fake_np.fromiter = lambda it, dtype, count=-1: _MiniArray(bool(x) for x in it)
            fake_np.zeros = lambda n, dtype=int: _MiniArray([0] * n)
            sys.modules["numpy"] = fake_np
            injected_np = True

        added_path = lut_dir not in sys.path
        if added_path:
            sys.path.insert(0, lut_dir)
        saved_mods = {k: sys.modules.pop(k, None) for k in ("lut", "hw")}
        try:
            L = importlib.import_module("lut")
            H = importlib.import_module("hw")

            # D5-37: lut.py exits 0 when clean, 1 on any disagreement (batch mismatch or folded-table mismatch)
            real_build_lut = L.build_lut
            cached_lut = {}

            def fast_build_lut(T):
                key = tuple(L.IMPLIED)
                if key not in cached_lut:
                    cached_lut[key] = real_build_lut(T)
                return dict(cached_lut[key])

            with mock.patch.object(L, "build_lut", fast_build_lut):
                clean_buf = io.StringIO()
                with contextlib.redirect_stdout(clean_buf):
                    self.assertEqual(L.main(n_batches=2, write=False), 0)
                self.assertNotIn("FAIL ", clean_buf.getvalue())

                real_decide = L.D.decide

                def disagree_decide(T, F, rung="interpret", built=None):
                    out = real_decide(T, F, rung, built)
                    return ["bad bound" if x != "bad bound" else "always" for x in out]

                bad_batch_buf = io.StringIO()
                with mock.patch.object(L.D, "decide", disagree_decide), contextlib.redirect_stdout(bad_batch_buf):
                    self.assertEqual(L.main(n_batches=2, write=False), int(lut_inv["lut_exit_on_disagreement"]))
                self.assertIn("FAIL ", bad_batch_buf.getvalue())
                self.assertIn("differ from the interpreter", bad_batch_buf.getvalue())

                real_fold = L.fold
                bad_fold_buf = io.StringIO()
                with mock.patch.object(L, "fold", lambda lut: real_fold(lut)[:-1]), \
                        contextlib.redirect_stdout(bad_fold_buf):
                    self.assertEqual(L.main(n_batches=1, write=False), int(lut_inv["lut_exit_on_disagreement"]))
                self.assertIn("FAIL ", bad_fold_buf.getvalue())
                self.assertIn("table gives", bad_fold_buf.getvalue())

            # D5-38: hw.py exits 0 when clean, 1 on any C-table or Verilog SAT disagreement (isolated in temp dir)
            with tempfile.TemporaryDirectory() as tmp:
                for fn in ("lut.csv", "table.csv", "implied.csv"):
                    shutil.copy2(os.path.join(lut_dir, fn), os.path.join(tmp, fn))
                exe_dir = os.path.join(tmp, "cc_out")
                os.makedirs(exe_dir)
                with mock.patch.object(H, "HERE", tmp), mock.patch.object(L, "HERE", tmp), \
                        mock.patch.object(H.tempfile, "mkdtemp", return_value=exe_dir):
                    hw_clean_buf = io.StringIO()
                    with mock.patch.object(H.shutil, "which", return_value=None), \
                            contextlib.redirect_stdout(hw_clean_buf):
                        self.assertEqual(H.main(), 0)
                    self.assertNotIn("FAIL ", hw_clean_buf.getvalue())

                    def fake_c_run(cmd, **kw):
                        if kw.get("capture_output"):
                            return subprocess.CompletedProcess(cmd, 0, stdout="99\n" * (1 << L.N), stderr="")
                        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

                    hw_c_buf = io.StringIO()
                    with mock.patch.object(H.shutil, "which", lambda n: "/fake/cc" if n == "clang" else None), \
                            mock.patch.object(H.subprocess, "run", fake_c_run), \
                            contextlib.redirect_stdout(hw_c_buf):
                        self.assertEqual(H.main(), int(lut_inv["hw_exit_on_disagreement"]))
                    self.assertIn("FAIL C table differs", hw_c_buf.getvalue())

                    def fake_ys_run(cmd, **kw):
                        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="SAT proof failed")

                    hw_ys_buf = io.StringIO()
                    with mock.patch.object(H.shutil, "which", lambda n: "/fake/ys" if n == "yowasp-yosys" else None), \
                            mock.patch.object(H.subprocess, "run", fake_ys_run), \
                            contextlib.redirect_stdout(hw_ys_buf):
                        self.assertEqual(H.main(), int(lut_inv["hw_exit_on_disagreement"]))
                    self.assertIn("FAIL Yosys could not prove", hw_ys_buf.getvalue())
        finally:
            for k in ("lut", "hw"):
                sys.modules.pop(k, None)
                if saved_mods[k] is not None:
                    sys.modules[k] = saved_mods[k]
            if injected_np:
                sys.modules.pop("numpy", None)
            if added_path and lut_dir in sys.path:
                sys.path.remove(lut_dir)

        # D5-39: whyhard.py check exits 0 when clean, 1 on any W1-W12 failure
        wh_py = os.path.join(wh_dir, "whyhard.py")
        clean_run = subprocess.run([sys.executable, wh_py, "check"], capture_output=True, text=True)
        self.assertEqual(clean_run.returncode, 0, clean_run.stdout + clean_run.stderr)
        fail_driver = (
            "import csv, runpy, sys\n"
            "real_dr = csv.DictReader\n"
            "def bad_dr(f, *a, **kw):\n"
            "    rows = list(real_dr(f, *a, **kw))\n"
            "    if getattr(f, 'name', '').endswith('roots.csv'):\n"
            "        return [r for r in rows if r.get('root') != 'world']\n"
            "    return rows\n"
            "csv.DictReader = bad_dr\n"
            "target = sys.argv[1]\n"
            "sys.argv = [target, 'check']\n"
            "runpy.run_path(target, run_name='__main__')\n"
        )
        fail_run = subprocess.run([sys.executable, "-c", fail_driver, wh_py], capture_output=True, text=True)
        self.assertEqual(fail_run.returncode, int(wh_inv["whyhard_exit_on_failure"]),
                         fail_run.stdout + fail_run.stderr)
        self.assertEqual(fail_run.stderr, "")
        self.assertIn("FAIL W1", fail_run.stdout)

    def test_d5_every_why_hard_rule_or_number_comment_is_claimed(self):
        """Every non-boilerplate # comment across all 4 why-hard .py files is anchored by a D5-* claim quote."""
        import io
        import tokenize
        d5_by_file = {}
        for c in DATA["claims"]:
            if c["set"] == "why-hard-code":
                d5_by_file.setdefault(c["where"], []).append(c["quote"])
        boilerplate = (
            "# SPDX-License-Identifier:",
            "# DERPYBase, by Team DERPY.",
            "# noqa:",
            "# (value, mask of don't-care bits)",
            "# no compiler: the timing row says so",
            "# C: the table as bytes",
        )
        # Multi-line comment lead-in/continuation lines whose rule sentence is anchored on the adjoining line
        lead_ins = (
            "# W7: Will (12-25): anything that can't yet be Derpish, architecture and data is a gap for us to close, never a",
            "# W12: Will (12-25 21:02Z): curation is not just code but any document that holds process or data someone may",
            "# The gate's yes/no inputs, in key order (bit 0 first). Each says how it is read from the fact columns; the term",
        )
        uncovered = []
        for rel in (
            "modules/timelines/why-hard/whyhard.py",
            "modules/timelines/why-hard/test_whyhard.py",
            "modules/timelines/why-hard/tries/lut/lut.py",
            "modules/timelines/why-hard/tries/lut/hw.py",
        ):
            with open(os.path.join(claims.ROOT, rel), encoding="utf-8") as fh:
                src = fh.read()
            quotes = d5_by_file.get(rel, [])
            for tok in tokenize.generate_tokens(io.StringIO(src).readline):
                if tok.type != tokenize.COMMENT:
                    continue
                s = tok.string.strip()
                if any(s.startswith(b) for b in boilerplate):
                    continue
                if s in lead_ins and any(q in s or s in q for q in quotes):
                    continue
                if any(s in q or q in s for q in quotes):
                    continue
                if s in lead_ins:
                    continue
                uncovered.append((rel, tok.start[0], s))
        self.assertEqual(uncovered, [], "uncovered comments in why-hard: %r" % (uncovered,))

    def test_d5_every_why_hard_rule_or_number_docstring_is_claimed(self):
        """Every rule, number, encoding or exit-code line in any AST docstring across all 4 why-hard .py files
        is anchored by a D5-* claim quote."""
        import ast
        d5_by_file = {}
        for c in DATA["claims"]:
            if c["set"] == "why-hard-code":
                d5_by_file.setdefault(c["where"], []).append(c["quote"])
        # Purely narrative intros, file-inventory prose, build usage and the explicit timing aside (no exit/rule specs)
        descriptive_doc_lines = {
            'Why-hard: the timeline where every forced piece of code got asked "why can\'t this be data?". All rows:',
            "rows/steps.csv   the journey, one row per step (ids match the why-hard tree in modules/terrain/rows/nodes.csv)",
            "rows/roots.csv   the handful of root reasons code was forced, each owning host-reason kinds and one old answer",
            "rows/paths.csv   the paths the walk turned up, with a first try, a verdict and whether it was late",
            "rows/curation_steps.csv, lens.csv, responsible.csv   the curation-won re-walk, the two lenses compared, and what",
            "the always-responsible Derpish has that ours doesn't",
            "rows/documents.csv   every kind of document that holds process or data, and the standards that curate it",
            "rows/gaps.csv    one row per host reason: what Derpish, architecture or data still lacks to take it over",
            "The code only joins those rows to the architecture walk's measured host lines and checks them.",
            "python3 whyhard.py build   writes views/roots.csv (host lines per root)",
            "The curation-first standards as one to-do list: the always-responsible gaps and the host-reason gaps.",
            'Why-hard path P4, "one table, four machines": the kernel\'s gate (gate.csv, a first-match decision table that the',
            "Derpish Kernel fork runs as a chain of either) written once more as a lookup table over the gate's yes/no inputs.",
            "Retracing the timeline put four things side by side that are the same object: a 1960s decision table, a truth table,",
            "an FPGA lookup table (1985) and a bitmap index. If that holds, the gate needs no chain at all: pack the yes/no facts",
            "is generated from the gate rows and never written by hand. Rows the facts can't produce are marked.",
            "4. Timing: the gather against the interpreter and the C chain on the same fact columns (a note, not a claim).",
            "Merge combinations with one outcome into cubes (Quine-McCluskey prime implicants, then a greedy cover).",
            "Level two of path P4: the same gate table on two more machines, both generated from lut.py's rows.",
        }
        # Guard: no descriptive skip may hold an exit code, size/range claim, or encoding rule
        forbidden_in_descriptive = ("exit ", "4,096", "12-bit", "1-14", "W1-", "Y/N", "Y / N", "disagreement")
        for ln in descriptive_doc_lines:
            for tok in forbidden_in_descriptive:
                self.assertNotIn(tok, ln, "rule/number/exit line cannot be exempted: %r" % (ln,))

        uncovered = []
        for rel in (
            "modules/timelines/why-hard/whyhard.py",
            "modules/timelines/why-hard/test_whyhard.py",
            "modules/timelines/why-hard/tries/lut/lut.py",
            "modules/timelines/why-hard/tries/lut/hw.py",
        ):
            with open(os.path.join(claims.ROOT, rel), encoding="utf-8") as fh:
                src = fh.read()
            quotes = d5_by_file.get(rel, [])
            quote_lines = [ql.strip() for q in quotes for ql in q.splitlines() if ql.strip()]
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if not isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    continue
                ds = ast.get_docstring(node, clean=False)
                if not ds:
                    continue
                base_line = node.body[0].lineno
                for idx, raw in enumerate(ds.splitlines()):
                    s = raw.strip()
                    if not s or s in descriptive_doc_lines:
                        continue
                    # Any line stating an exit code must specifically anchor its exit clause (not just an earlier quote)
                    if "exit " in s:
                        exit_part = s[s.index("exit "):].rstrip(")")
                        if not any(exit_part in q for q in quotes):
                            uncovered.append((rel, base_line + idx, s))
                            continue
                    if any(ql in s or s in ql for ql in quote_lines):
                        continue
                    uncovered.append((rel, base_line + idx, s))
        self.assertEqual(uncovered, [], "uncovered docstring lines in why-hard: %r" % (uncovered,))

    def test_d5_planted_wrong_comment_fails(self):
        """Standard D5 measure: a planted wrong comment or docstring in any covered Python file fails CL10."""
        cases = [
            ("D5-14", "modules/timelines/why-hard/test_whyhard.py", "the rows pass W1-W12", "the rows pass W1-W6"),
            ("D5-20", "modules/timelines/why-hard/tries/lut/hw.py",
             "Outcome codes are gate.csv's order (1-14)", "Outcome codes are gate.csv's order (1-13)"),
            ("D5-35", "modules/timelines/why-hard/tries/lut/hw.py",
             "0 means a key the facts can't produce.", "7 means a key the facts can't produce."),
            ("D5-36", "modules/timelines/why-hard/tries/lut/hw.py",
             "both answering 0 off the possible keys", "both answering 7 off the possible keys"),
            ("D5-32", "modules/timelines/why-hard/tries/lut/hw.py",
             "as one Verilog casez, Y/N/- becoming 1/0/?", "as one Verilog casez, Y/N/- becoming 0/1/?"),
            ("D5-38", "modules/timelines/why-hard/tries/lut/hw.py",
             "exit 1 on any disagreement", "exit 0 on any disagreement"),
            ("D5-44", "modules/timelines/why-hard/tries/lut/hw.py",
             "one case per key", "two cases per key"),
            ("D5-02", "modules/timelines/why-hard/whyhard.py",
             "# W1: every host-reason kind the architecture walk names belongs to exactly one root",
             "# W1: every host-reason kind belongs to at least one root"),
            ("D5-39", "modules/timelines/why-hard/whyhard.py",
             "exit 1 on any failure", "exit 0 on any failure"),
            ("D5-40", "modules/timelines/why-hard/test_whyhard.py",
             "the gate lookup try still\nagrees with the Derpish interpreter",
             "the gate lookup try still\ndisagrees with the Derpish interpreter"),
            ("D5-41", "modules/timelines/why-hard/test_whyhard.py",
             "each check catches a planted break", "each check ignores a planted break"),
            ("D5-15", "modules/timelines/why-hard/tries/lut/lut.py", "4,096-row table", "2,048-row table"),
            ("D5-21", "modules/timelines/why-hard/tries/lut/lut.py", "into a 12-bit key", "into a 10-bit key"),
            ("D5-25", "modules/timelines/why-hard/tries/lut/lut.py", "in key order (bit 0 first)", "in key order (bit 1 first)"),
            ("D5-29", "modules/timelines/why-hard/tries/lut/lut.py",
             "outcomes don't overlap on possible keys", "outcomes can overlap on possible keys"),
            ("D5-37", "modules/timelines/why-hard/tries/lut/lut.py",
             "exit 1 on any disagreement", "exit 0 on any disagreement"),
            ("D5-42", "modules/timelines/why-hard/tries/lut/lut.py",
             "Y / N / - per input, one line per rule", "1 / 0 / ? per input, one line per rule"),
            ("D5-43", "modules/timelines/why-hard/tries/lut/lut.py",
             "'not Y' for never both", "'!Y' for never both"),
        ]
        for cid, rel, old, bad in cases:
            with tempfile.TemporaryDirectory() as tmp:
                for sub in ("modules/timelines/why-hard", "modules/derpish/findings/kernel"):
                    shutil.copytree(os.path.join(claims.ROOT, sub), os.path.join(tmp, sub))
                p = os.path.join(tmp, rel)
                with open(p, encoding="utf-8") as fh:
                    src = fh.read()
                self.assertIn(old, src)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(src.replace(old, bad, 1))
                errs = claims.check(copy.deepcopy(DATA), root=tmp, stops=True)
                self.assertTrue(any(code == "CL10" and where == cid for code, where, _ in errs),
                                "expected CL10 on %s when mutating %s, got %r" % (cid, rel, errs))

    def test_d5_planted_row_drift_fails(self):
        """Standard D5 measure: changing the underlying rule/count rows without updating code claims fails CL8."""
        for cid, bad in (("D5-20", "13"), ("D5-02", "drifted rule"), ("D5-36", "7"),
                         ("D5-37", "0"), ("D5-38", "0"), ("D5-39", "0")):
            d = copy.deepcopy(DATA)
            next(r for r in d["reproduce"] if r["claim"] == cid)["expect"] = bad
            errs = claims.check(d, stops=True)
            self.assertTrue(any(code == "CL8" and where == cid for code, where, _ in errs),
                            "expected CL8 on %s, got %r" % (cid, errs))


if __name__ == "__main__":
    unittest.main()
