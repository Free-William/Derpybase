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
CLAIM_SOURCE_DIRS = (
    "modules/timelines/why-hard",
    "modules/derpish/findings/kernel",
    "modules/terrain/rows",
    "modules/process-log/rows",
    "modules/forks/views",
    "tools/data-in-code/walk/rows",
    "tools/data-in-code/twins/out",
)


def copy_claim_sources(tmp):
    for sub in CLAIM_SOURCE_DIRS:
        shutil.copytree(os.path.join(claims.ROOT, sub), os.path.join(tmp, sub))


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
        self.assertEqual(len({o[0] for o in out}), len(DATA["reproduce"]))  # 16 WH + 44 D5 + 107 D2
        self.assertEqual(len(DATA["reproduce"]), 167)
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
        d["checks"].append(dict(next(c for c in d["checks"] if c["check"] == "K17"), check=claims.next_id(d), verdict="stands",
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
        with tempfile.TemporaryDirectory() as tmp:
            copy_claim_sources(tmp)
            for cid, rel, old, bad in cases:
                p = os.path.join(tmp, rel)
                with open(p, encoding="utf-8") as fh:
                    src = fh.read()
                self.assertIn(old, src)
                try:
                    with open(p, "w", encoding="utf-8", newline="\n") as f:
                        f.write(src.replace(old, bad, 1))
                    errs = claims.check(copy.deepcopy(DATA), root=tmp, stops=True)
                    self.assertTrue(any(code == "CL10" and where == cid for code, where, _ in errs),
                                    "expected CL10 on %s when mutating %s, got %r" % (cid, rel, errs))
                finally:
                    with open(p, "w", encoding="utf-8", newline="\n") as f:
                        f.write(src)

    def test_d5_planted_row_drift_fails(self):
        """Standard D5 measure: changing the underlying rule/count rows without updating code claims fails CL8."""
        for cid, bad in (("D5-20", "13"), ("D5-02", "drifted rule"), ("D5-36", "7"),
                         ("D5-37", "0"), ("D5-38", "0"), ("D5-39", "0")):
            d = copy.deepcopy(DATA)
            next(r for r in d["reproduce"] if r["claim"] == cid)["expect"] = bad
            errs = claims.check(d, stops=True)
            self.assertTrue(any(code == "CL8" and where == cid for code, where, _ in errs),
                            "expected CL8 on %s, got %r" % (cid, errs))


def eval_doc_fact(row, root=claims.ROOT):
    """Row-driven evaluator for modules/timelines/why-hard/rows/doc_facts.csv.
    Every check uses only the row's own source, source_op, source_spec and value (no hardcoded literals)."""
    op = row["source_op"]
    spec = row["source_spec"]
    sources = [s.strip() for s in row["source"].split("|") if s.strip()]
    if not sources:
        return "missing source"
    for rel in sources:
        if not os.path.exists(os.path.join(root, rel)):
            return "source does not exist: %s" % rel

    def parse_kv(text):
        out = {}
        for part in text.split(";"):
            part = part.strip()
            if not part:
                continue
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
        return out

    def filter_rows(rows, kv, skip):
        return [r for r in rows if all(r.get(k) == v for k, v in kv.items() if k not in skip)]

    def contains_bounded(haystack, needle):
        import re
        pat = re.escape(needle)
        if needle and needle[0].isdigit():
            pat = r"(?<!\d)" + pat
        if needle and needle[-1].isdigit():
            pat = pat + r"(?!\d)"
        return re.search(pat, haystack) is not None

    if op == "contains_fmt":
        needle = spec.format(value=row["value"])
        with open(os.path.join(root, sources[0]), encoding="utf-8") as fh:
            if not contains_bounded(fh.read(), needle):
                return "expected %r in %s" % (needle, sources[0])
        return None
    if op == "csv_prefix":
        kv = parse_kv(spec)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col", "len"})
        if not matched:
            return "no matching row in %s for %s" % (sources[0], spec)
        got = matched[0][kv["col"]][:int(kv["len"])]
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_contains":
        kv = parse_kv(spec)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col", "fmt"})
        needle = kv["fmt"].format(value=row["value"])
        if not any(contains_bounded(r.get(kv["col"], ""), needle) for r in matched):
            return "expected %r in %s %s" % (needle, sources[0], spec)
        return None
    if op == "csv_count_ne":
        kv = parse_kv(spec)
        rows = claims.read(os.path.join(root, sources[0]))
        got = str(sum(1 for r in rows if r.get(kv["col"]) != kv["val"]))
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_measure_count":
        measures = set()
        for rel in sources:
            for r in claims.read(os.path.join(root, rel)):
                measures.add(r.get("measure", ""))
        wanted = [m.strip() for m in spec.split("|") if m.strip()]
        present = [m for m in wanted if m in measures]
        got = str(len(present))
        return None if got == row["value"] else "got %r (%r), expected %r" % (got, present, row["value"])
    if op == "csv_split_count":
        kv = parse_kv(spec)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col", "sep"})
        if not matched:
            return "no matching row in %s for %s" % (sources[0], spec)
        sep = {"semi": ";", "pipe": "|", "comma": ","}.get(kv.get("sep", "semi"), kv.get("sep", ";"))
        parts = [p.strip() for p in matched[0][kv["col"]].split(sep) if p.strip()]
        base_dir = os.path.dirname(os.path.dirname(os.path.join(root, sources[0])))
        for p in parts:
            if not os.path.exists(os.path.join(base_dir, p)):
                return "evidence path missing: %s" % p
        got = str(len(parts))
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_join":
        kv = parse_kv(spec)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col"})
        got = "|".join(r[kv["col"]] for r in matched)
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_join_any":
        kv = parse_kv(spec)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col", "in_col", "needles", "lower"})
        needles = [n for n in kv["needles"].split("|") if n]
        use_lower = kv.get("lower") == "1"
        kept = []
        for r in matched:
            hay = r.get(kv["in_col"], "")
            if use_lower:
                hay = hay.lower()
            if any((n.lower() if use_lower else n) in hay for n in needles):
                kept.append(r[kv["col"]])
        got = "|".join(kept)
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_count_diff":
        r0 = claims.read(os.path.join(root, sources[0]))
        r1 = claims.read(os.path.join(root, sources[1]))
        got = str(len(r0) - len(r1))
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_max":
        kv = parse_kv(spec)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col"})
        if not matched:
            return "no matching row in %s for %s" % (sources[0], spec)
        got = max(r[kv["col"]] for r in matched)
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "csv_count_prefix":
        kv = parse_kv(spec)
        rows = claims.read(os.path.join(root, sources[0]))
        got = str(sum(1 for r in rows if r.get(kv["col"], "").startswith(kv["prefix"])))
        return None if got == row["value"] else "got %r, expected %r" % (got, row["value"])
    if op == "snapshot_date_and_token":
        if row["kind"] != "snapshot":
            return "snapshot_date_and_token requires kind=snapshot"
        kv = parse_kv(spec)
        date_part, rest = row["value"].split(" ", 1)
        matched = filter_rows(claims.read(os.path.join(root, sources[0])), kv, {"col", "token"})
        if not any(r.get(kv["col"], "").startswith(date_part) for r in matched):
            return "snapshot date %r not matched in %s" % (date_part, sources[0])
        tok = kv["token"]
        if tok not in rest.split("|"):
            return "token %r missing from snapshot value" % tok
        with open(os.path.join(root, sources[1]), encoding="utf-8") as fh:
            if tok not in fh.read():
                return "token %r missing from %s" % (tok, sources[1])
        return None
    return "unknown source_op: %s" % op


def uncovered_readme_tokens(readme_txt, doc_claims):
    """Return [(lineno, token, line)] for every numeric/date/timestamp/PR/version/ID token in README.md not fully
    covered by a non-aside claim quote (all characters of the token must be covered, never just a prefix)."""
    import re
    covered = [False] * len(readme_txt)
    for c in doc_claims:
        q = c["quote"]
        idx = 0
        while True:
            pos = readme_txt.find(q, idx)
            if pos == -1:
                break
            for j in range(pos, pos + len(q)):
                covered[j] = True
            idx = pos + 1

    aside_span_text = "(under 5 ms against about 0.75 s for the interpreter and 8 ms for the C chain with its lane packing; a note, not a claim)"
    aside_start = readme_txt.index(aside_span_text)
    aside_end = aside_start + len(aside_span_text)

    tok_re = re.compile(
        r"\b(\d{4}-\d{2}-\d{2}|\d{2}:\d{2}Z|\d[\d,\.%-]*|PRs?\s+\d+|v\d+\.\d+\.\d+|"
        r"(?:W|P|R|A|Q|D|U|WH)\d+(?:-(?:W|P|R|A|Q|D|U|WH)?\d+)?)\b"
    )
    uncovered = []
    off = 0
    for lineno, line in enumerate(readme_txt.splitlines(True), 1):
        for m in tok_re.finditer(line):
            s, e = off + m.start(), off + m.end()
            tok = m.group(0)
            if m.start() == 0 and re.match(r"^\d+\.\s", line):
                continue
            if aside_start <= s and e <= aside_end:
                continue
            if tok == "9" and line[max(0, m.start() - 5):m.end()] == "Plan 9":
                continue
            if not all(covered[s:e]):
                uncovered.append((lineno, tok, line.strip()))
        off += len(line)
    return uncovered


def status_prose_contradictions(readme_txt, d, root=claims.ROOT):
    """Guard against live prose drift where a sentence or claim says a met standard is open/cheapest/unstarted or
    vice versa."""
    import re
    resp = {r["id"]: r["ours_today"] for r in claims.read(os.path.join(root, "modules/timelines/why-hard/rows/responsible.csv"))}
    recipes = {r["claim"]: r for r in d["reproduce"]}
    open_phrases = ("neither ", "cheapest new", "first thing to measure", "not started", "remain partly", "partly done", "has a stop")
    met_phrases = (" is met", " are met", ", met)")
    errs = []
    for c in d["claims"]:
        if c["where"] != README or c["stakes_kind"] == "aside":
            continue
        r = recipes.get(c["claim"])
        if not r or r["file"] != "modules/timelines/why-hard/rows/responsible.csv" or r["column"] != "ours_today":
            continue
        ql = c["quote"].lower()
        if r["expect"] == "yes" and any(p in ql for p in open_phrases):
            errs.append((c["claim"], "quote says open/partly for ours_today=yes", c["quote"]))
        if r["expect"] in ("partly", "none") and any(p in ql for p in met_phrases):
            errs.append((c["claim"], "quote says met for ours_today=%s" % r["expect"], c["quote"]))
    # Also scan every README sentence naming a standard ID for stale open phrasing on already-met standards.
    stale_sentence_phrases = ("neither our facts", "cheapest new", "first thing to measure")
    std_re = re.compile(r"\b((?:R|A|Q|D)\d+)\b")
    for sent in re.split(r"(?<=[.!?])\s+", readme_txt):
        sl = sent.lower()
        if not any(p in sl for p in stale_sentence_phrases):
            continue
        for sid in std_re.findall(sent):
            if resp.get(sid) == "yes":
                errs.append((sid, "README sentence uses stale-open phrasing for met standard", sent.strip()))
    return errs


class StandardD2WholeDocument(unittest.TestCase):
    def test_d2_covers_whole_why_hard_readme(self):
        d2 = [c for c in DATA["claims"] if c["set"] == "why-hard-doc"]
        self.assertEqual(len(d2), 107)
        self.assertEqual({c["where"] for c in d2}, {README})
        recipes = {r["claim"] for r in DATA["reproduce"]}
        self.assertTrue(all(c["claim"] in recipes for c in d2))
        checked = {c["claim"] for c in DATA["checks"] if c["verdict"] == "stands" and c["checked_by"] == "tool"}
        self.assertTrue(all(c["claim"] in checked for c in d2))

    def test_d2_doc_facts_match_live_repo_sources(self):
        """Every row in modules/timelines/why-hard/rows/doc_facts.csv declares its own source_op/source_spec and
        resolves cleanly against its named live repo file(s) without hardcoded expected values in test code."""
        rows = claims.read(os.path.join(claims.ROOT, "modules/timelines/why-hard/rows/doc_facts.csv"))
        self.assertGreaterEqual(len(rows), 21)
        for row in rows:
            self.assertTrue(row["why"].strip(), "doc_facts row %s missing why" % row["id"])
            err = eval_doc_fact(row)
            self.assertIsNone(err, "doc_facts row %s failed %s on %s: %s" % (
                row["id"], row["source_op"], row["source"], err))
        # Verify mutating derived rows fails eval_doc_fact (no dead/no-op checks)
        by_id = {r["id"]: r for r in rows}
        for fid, bad in (("pr_host_reasons_walk", "756"), ("p4_machines", "5"), ("p4_levels", "3"),
                         ("per_value_language_standards", "R1|R2|R4"), ("kernel_v038", "v0.3.99")):
            mut = dict(by_id[fid], value=bad)
            self.assertIsNotNone(eval_doc_fact(mut), "mutated doc_facts row %s=%s was not caught" % (fid, bad))

    def test_d2_source_citation_digit_extensions_fail(self):
        """Source-only regression: changing every occurrence of a PR/version/ref citation in its source file by
        appending a digit (e.g. 853->8530, 514->5140, 755->7550) while leaving README, doc_facts.csv and claims
        untouched must fail eval_doc_fact."""
        rows = {r["id"]: r for r in claims.read(os.path.join(claims.ROOT, "modules/timelines/why-hard/rows/doc_facts.csv"))}
        cases = [
            ("pr_tries_eras", "docs/22-the-story-so-far.md", "PR 853)", "PR 8530)", 1),
            ("pr_metal_ladder", "modules/timelines/rows/tries.csv", "PR 514)", "PR 5140)", 3),
            ("pr_host_reasons_walk", "docs/22-the-story-so-far.md", "PR 408, 755", "PR 408, 7550", 1),
            ("kernel_v037", "modules/derpish/findings/kernel/test_dkernel.py", "v0.3.7", "v0.3.70", 1),
            ("kernel_v038", "modules/claims/rows/checks.csv", "v0.3.8", "v0.3.80", 1),
            ("blind_takes_bus_ref", "modules/terrain/rows/walks.csv", "cloud.000458", "cloud.0004580", 1),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for fid, rel, old, bad, min_occ in cases:
                dst = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(os.path.join(claims.ROOT, rel), dst)
                with open(dst, encoding="utf-8") as fh:
                    orig = fh.read()
                self.assertGreaterEqual(orig.count(old), min_occ, "%s expected >=%d of %r in %s" % (fid, min_occ, old, rel))
                self.assertIsNone(eval_doc_fact(rows[fid], root=tmp), "%s clean copy failed" % fid)
                try:
                    with open(dst, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(orig.replace(old, bad))
                    err = eval_doc_fact(rows[fid], root=tmp)
                    self.assertIsNotNone(err, "%s false pass after replacing all %r -> %r in %s" % (fid, old, bad, rel))
                finally:
                    with open(dst, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(orig)

            # Combined source-only mutation: all three PR citation substitutions applied together.
            story = os.path.join(tmp, "docs/22-the-story-so-far.md")
            tries = os.path.join(tmp, "modules/timelines/rows/tries.csv")
            with open(story, encoding="utf-8") as fh:
                s_orig = fh.read()
            with open(tries, encoding="utf-8") as fh:
                t_orig = fh.read()
            with open(story, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(s_orig.replace("PR 853)", "PR 8530)").replace("PR 408, 755", "PR 408, 7550"))
            with open(tries, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(t_orig.replace("PR 514)", "PR 5140)"))
            for fid in ("pr_tries_eras", "pr_metal_ladder", "pr_host_reasons_walk"):
                self.assertIsNotNone(eval_doc_fact(rows[fid], root=tmp),
                                     "combined citation mutation false pass on %s" % fid)

    def test_d2_every_readme_number_date_and_id_is_claimed(self):
        """Whole-document scanner: every number, date, timestamp, PR/version/rule/path/standard ID in
        modules/timelines/why-hard/README.md is fully covered (every character of every token) by a verified claim
        row (only the labelled WH20 timing aside and the OS name 'Plan 9' are excluded)."""
        with open(os.path.join(claims.ROOT, README), encoding="utf-8") as fh:
            readme_txt = fh.read()
        doc_claims = [c for c in DATA["claims"] if c["where"] == README and c["stakes_kind"] != "aside"]
        uncovered = uncovered_readme_tokens(readme_txt, doc_claims)
        self.assertEqual(uncovered, [], "uncovered tokens in why-hard README: %r" % (uncovered,))

        # Also verify every non-tried path in rows/paths.csv appears in the README's Paths table with matching title
        paths = claims.read(os.path.join(claims.ROOT, "modules/timelines/why-hard/rows/paths.csv"))
        for p in paths:
            if p["id"] == "P4":
                continue
            self.assertIn("| %s %s" % (p["id"], p["path"]), readme_txt)

    def test_d2_scanner_and_cl10_catch_numeric_suffix_and_prefix_extensions(self):
        """Regressions for numeric suffix/prefix extensions (e.g. 7->70, 1972->19720, 21,073->121,073, 23->123):
        caught both by the all-character scanner even on bare prefix/suffix quotes and by CL10 on bounded quotes."""
        with open(os.path.join(claims.ROOT, README), encoding="utf-8") as fh:
            orig = fh.read()
        doc_claims = [c for c in DATA["claims"] if c["where"] == README and c["stakes_kind"] != "aside"]

        # Even if a quote is unguarded at its end/start, all(covered[s:e]) rejects extended digits.
        bare_claims = copy.deepcopy(doc_claims)
        next(c for c in bare_claims if c["claim"] == "D2-57")["quote"] = "the same 17 eras plus 7"
        next(c for c in bare_claims if c["claim"] == "D2-61")["quote"] = "review in 1972"
        for old, bad, expected_tok in (
            ("the same 17 eras plus 7", "the same 17 eras plus 70", "70"),
            ("review in 1972", "review in 19720", "19720"),
            ("21,073 host lines", "121,073 host lines", "121,073"),
        ):
            self.assertIn(old, orig)
            mut = orig.replace(old, bad, 1)
            unc = uncovered_readme_tokens(mut, bare_claims)
            self.assertTrue(any(tok == expected_tok for _, tok, _ in unc),
                            "expected scanner to flag %s after %r -> %r, got %r" % (expected_tok, old, bad, unc))

        # On the real bounded quotes, CL10 itself also catches suffix and prefix digit extensions.
        with tempfile.TemporaryDirectory() as tmp:
            copy_claim_sources(tmp)
            p = os.path.join(tmp, README)
            for cid, old, bad in (
                ("D2-57", "the same 17 eras plus 7", "the same 17 eras plus 70"),
                ("D2-61", "review in 1972", "review in 19720"),
                ("D2-42", "34 four-input FPGA lookup tables", "134 four-input FPGA lookup tables"),
            ):
                try:
                    with open(p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(orig.replace(old, bad, 1))
                    errs = claims.check(copy.deepcopy(DATA), root=tmp, stops=True)
                    self.assertTrue(any(code == "CL10" and where == cid for code, where, _ in errs),
                                    "expected CL10 on %s for %r -> %r, got %r" % (cid, old, bad, errs))
                finally:
                    with open(p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(orig)

    def test_d2_standard_status_prose_matches_responsible_rows(self):
        """Standard-status prose in README.md must agree with rows/responsible.csv ours_today (no met standard
        described as open/cheapest/neither, and planted stale prose fails both this guard and CL10)."""
        with open(os.path.join(claims.ROOT, README), encoding="utf-8") as fh:
            orig = fh.read()
        self.assertEqual(status_prose_contradictions(orig, DATA), [])

        # Planted stale prose from before R2/R8/R11 were met must be caught.
        stale_r11 = orig.replace(
            "Facts now check review deadlines (R11, met), while memory recheck (Q4)\n  is partly done with outside-repo stops.",
            "Neither our facts nor our memory know when to be rechecked (R11, Q4).",
            1,
        )
        self.assertTrue(any(who == "R11" for who, _, _ in status_prose_contradictions(stale_r11, DATA)))
        stale_r8 = orig.replace(
            "Programs under the same gate as facts (R8) and fact staleness (R11) are met.",
            "Programs under the same gate as facts (R8) and staleness (R11) are the cheapest new ones.",
            1,
        )
        errs_r8 = status_prose_contradictions(stale_r8, DATA)
        self.assertTrue(any(who == "R8" for who, _, _ in errs_r8))
        self.assertTrue(any(who == "R11" for who, _, _ in errs_r8))

        # A claim whose quote says 'cheapest new' while expecting ours_today=yes must also be caught.
        d_bad = copy.deepcopy(DATA)
        next(c for c in d_bad["claims"] if c["claim"] == "D2-99")["quote"] = "staleness (R11) are the cheapest new ones"
        self.assertTrue(any(who == "D2-99" for who, _, _ in status_prose_contradictions(orig, d_bad)))

    def test_d2_planted_prose_drift_fails(self):
        """Standard D2 measure: mutating any claimed number, date, citation, path or rule in README.md fails CL10."""
        cases = [
            ("D2-01", "Will (2026-12-25):", "Will (2026-12-24):"),
            ("D2-02", "(PR 853)", "(PR 854)"),
            ("D2-09", "The seal (`why-hard`, 107 rows)", "The seal (`why-hard`, 108 rows)"),
            ("D2-10", "Each of the walk's 15 host reasons", "Each of the walk's 14 host reasons"),
            ("D2-11", "twelve paths (9 from the original walk plus 3 from the", "nine paths (9 from the original walk plus 3 from the"),
            ("D2-17", "| 1,038 | 4.9% |", "| 1,039 | 4.9% |"),
            ("D2-22", "The 1962 decision table", "The 1963 decision table"),
            ("D2-42", ". 34 four-input FPGA lookup tables from the folded form,", ". 35 four-input FPGA lookup tables from the folded form,"),
            ("D2-43", ", 43 from the raw lookup (", ", 44 from the raw lookup ("),
            ("D2-107", "(kernel v0.3.8) |", "(kernel v0.3.9) |"),
            ("D2-47", "Check W7 fails if a host reason has\nno gap row.", "Check W7 warns if a host reason has\nno gap row."),
            ("D2-52", "Will (21:02Z):", "Will (21:03Z):"),
            ("D2-54", "covers 124 process\ndocs", "covers 125 process\ndocs"),
            ("D2-55", "(recorded in `rows/documents.csv` on 2026-12-25)", "(recorded in `rows/documents.csv` on 2026-12-24)"),
            ("D2-57", "the same 17 eras plus 7 where", "the same 17 eras plus 70 where"),
            ("D2-61", "Version control gave code history, authors and review in 1972;", "Version control gave code history, authors and review in 19720;"),
            ("D2-66", "Facts now check review deadlines (R11, met),", "Neither our facts nor our memory know when to be rechecked (R11, Q4)."),
            ("D2-75", "Programs under the same gate as facts (R8) and fact staleness (R11) are met.", "Programs under the same gate as facts (R8) and staleness (R11) are the cheapest new ones."),
            ("D2-77", 'W11 refuses "met" without evidence.', 'W11 allows "met" without evidence.'),
            ("D2-79", "(7 of 45 on 2026-12-28:", "(7 of 45 on 2026-12-27:"),
            ("D2-81", "(bus cloud.000458)", "(bus cloud.000459)"),
            ("D2-82", "| P1 Effects as rows, with a replay log |", "| P1 Effects as code |"),
            ("D2-101", "a replay is a re-admission.", "a replay bypasses admission."),
            ("D2-102", "readers should hold what doesn't parse", "readers should discard what doesn't parse"),
            ("D2-103", "and so does held everywhere.", "and held everywhere drops."),
            ("D2-104", "while origin per value (R1) and held everywhere (R3)\nremain partly done.", "while origin per value (R1) and held everywhere (R3)\nare met."),
            ("D2-106", "nothing outside the repo\nis registered or rechecked.", "everything outside the repo\nis registered and rechecked."),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            copy_claim_sources(tmp)
            p = os.path.join(tmp, README)
            with open(p, encoding="utf-8") as fh:
                orig = fh.read()
            for cid, old, bad in cases:
                self.assertIn(old, orig, cid)
                try:
                    with open(p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(orig.replace(old, bad, 1))
                    errs = claims.check(copy.deepcopy(DATA), root=tmp, stops=True)
                    self.assertTrue(any(code == "CL10" and where == cid for code, where, _ in errs),
                                    "expected CL10 on %s when mutating README, got %r" % (cid, errs))
                finally:
                    with open(p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(orig)

    def test_d2_planted_row_drift_fails(self):
        """Standard D2 measure: changing the underlying source rows without updating README claims fails CL8."""
        cases = [
            ("D2-10", "tools/data-in-code/walk/rows/host_reasons.csv", "test,", ""),
            ("D2-17", "modules/timelines/why-hard/views/roots.csv", ",1038,", ",1039,"),
            ("D2-42", "modules/timelines/why-hard/tries/lut/hw.csv", ",34,", ",35,"),
            ("D2-43", "modules/timelines/why-hard/tries/lut/hw.csv", ",43,", ",44,"),
            ("D2-54", "tools/data-in-code/twins/out/summary.csv", "doc,all,124,", "doc,all,125,"),
            ("D2-55", "modules/timelines/why-hard/rows/documents.csv", "(recorded 2026-12-25)", "(recorded 2026-12-24)"),
            ("D2-66", "modules/timelines/why-hard/rows/responsible.csv", 'R11,language,Facts know when they go stale and ask to be rechecked,"Keeping things true over time means re-checking, not only recording",yes,', 'R11,language,Facts know when they go stale and ask to be rechecked,"Keeping things true over time means re-checking, not only recording",partly,'),
            ("D2-79", "modules/timelines/why-hard/rows/doc_facts.csv", ",2026-12-28,", ",2026-12-29,"),
            ("D2-82", "modules/timelines/why-hard/rows/paths.csv", "Effects as rows, with a replay log", "Effects as code"),
            ("D2-101", "modules/timelines/why-hard/rows/lens.csv", "a replay is re-admission", "a replay bypasses admission"),
            ("D2-102", "modules/timelines/why-hard/rows/lens.csv", "Hold what doesn't parse instead of coercing it", "Discard what doesn't parse"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            copy_claim_sources(tmp)
            for cid, rel, old, bad in cases:
                p = os.path.join(tmp, rel)
                with open(p, encoding="utf-8") as fh:
                    src = fh.read()
                self.assertIn(old, src, cid)
                if bad == "":
                    new_src = "".join(ln for ln in src.splitlines(True) if not ln.startswith(old))
                else:
                    new_src = src.replace(old, bad, 1)
                try:
                    with open(p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(new_src)
                    errs = claims.check(copy.deepcopy(DATA), root=tmp, stops=True)
                    self.assertTrue(any(code == "CL8" and where == cid for code, where, _ in errs),
                                    "expected CL8 on %s when mutating %s, got %r" % (cid, rel, errs))
                finally:
                    with open(p, "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(src)

    def test_claims_workflow_covers_all_recipe_and_doc_fact_sources(self):
        """claims.yml must not omit external recipe or doc_facts inputs behind a narrow paths: filter."""
        wf_path = os.path.join(claims.ROOT, ".github/workflows/claims.yml")
        with open(wf_path, encoding="utf-8") as fh:
            wf_txt = fh.read()
        self.assertNotIn("paths:", wf_txt,
                         "claims.yml uses a paths: filter that can miss external recipe/doc_facts source edits")


if __name__ == "__main__":
    unittest.main()
