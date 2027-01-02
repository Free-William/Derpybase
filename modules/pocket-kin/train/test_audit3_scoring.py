# SPDX-License-Identifier: Apache-2.0
"""Audit 3 (2026-12-26, Codex 02, 07, 08, 09): the High bench and the kits' checkers score exactly the questions
asked, once each; identical questions get one consistent answer set; resume refuses a changed run; a backend that
answered worse on any model in the window is never promoted."""
import csv
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench_high as B  # noqa: E402
import hearth as H  # noqa: E402
import translator as TR  # noqa: E402

P = os.path.join(HERE, "bench", "high-611", "prompts.jsonl")
with open(P, encoding="utf-8") as source:
    PROMPTS = list(map(json.loads, source))


def write(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    return path


class Coverage(unittest.TestCase):
    """Codex 07: missing, duplicate and extra answers are refused, not zipped."""
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def high(self, rows):
        return B.check(P, write(os.path.join(self.dir, "a.jsonl"), rows))

    def test_high_check_refuses_missing_duplicate_and_extra_ids(self):
        gold = [{"id": p["id"], "answer": p["gold"]} for p in PROMPTS]
        with self.assertRaises(ValueError):
            self.high(gold[:-1])                                       # one missing
        with self.assertRaises(ValueError):
            self.high(gold + [gold[0]])                                # one duplicate
        with self.assertRaises(ValueError):
            self.high(gold + [{"id": "bh999", "answer": "x"}])         # one extra
        got = self.high(list(reversed(gold)))                          # reordered: joined on id, all right
        self.assertEqual(got["all | high right"], {"of": len(PROMPTS), "right": len(PROMPTS)})

    def test_two_copies_of_one_right_answer_are_not_two_of_two(self):
        two = os.path.join(self.dir, "p.jsonl")
        write(two, PROMPTS[:2])
        with self.assertRaises(ValueError):
            B.check(two, write(os.path.join(self.dir, "a.jsonl"), [{"id": PROMPTS[0]["id"], "answer": PROMPTS[0]["gold"]}] * 2))

    def test_kit_checkers_refuse_a_short_or_long_positional_file(self):
        held = write(os.path.join(self.dir, "held.jsonl"), [
            {"kind": "word", "check": "exact", "messages": [{"role": "system", "content": "s"},
             {"role": "user", "content": "q%d" % i}, {"role": "assistant", "content": "a%d" % i}]} for i in range(2)])
        one = write(os.path.join(self.dir, "one.jsonl"), [{"answer": "a0"}])
        three = write(os.path.join(self.dir, "three.jsonl"), [{"answer": "a0"}, {"answer": "a1"}, {"answer": "a1"}])
        for chk in (H.check, TR.check):
            with self.assertRaises(ValueError):
                chk(held, one)        # used to score 1 of 1
            with self.assertRaises(ValueError):
                chk(held, three)
        ided = write(os.path.join(self.dir, "ided.jsonl"), [{"id": "1", "answer": "a1"}, {"id": "0", "answer": "a0"}])
        self.assertEqual(TR.check(held, ided)["word"], {"of": 2, "right": 2})
        dup = write(os.path.join(self.dir, "dup.jsonl"), [{"id": "0", "answer": "a0"}, {"id": "0", "answer": "a0"}])
        with self.assertRaises(ValueError):
            TR.check(held, dup)


class IdenticalQuestions(unittest.TestCase):
    """Codex 02: the same card and user text must get one consistent result."""
    def test_one_answer_scores_the_same_on_every_copy_of_a_question(self):
        groups = {}
        for p in PROMPTS:
            groups.setdefault(p["user"], []).append(p)
        big = max(groups.values(), key=len)
        self.assertGreaterEqual(len(big), 2)
        d = tempfile.mkdtemp()
        try:
            ps = write(os.path.join(d, "p.jsonl"), big)
            one = big[0]["gold"]
            got = B.check(ps, write(os.path.join(d, "a.jsonl"), [{"id": p["id"], "answer": one} for p in big]))
            self.assertEqual(got["all | high right"], {"of": len(big), "right": len(big)})
            self.assertEqual(got["questions | high right"], {"of": 1, "right": 1})
        finally:
            shutil.rmtree(d)

    def test_questions_are_counted_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = B.check(P, write(os.path.join(tmp, "answers.jsonl"), [{"id": p["id"], "answer": p["gold"]} for p in PROMPTS]))
        self.assertEqual(got["questions | high right"]["of"], len({p["user"] for p in PROMPTS}))


class Resume(unittest.TestCase):
    """Codex 08: a partial run resumes only under the same model, backend, prompts, card and budget."""
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        shutil.copy(os.path.join(HERE, "bench", "high-611", "card.md"), self.dir)
        self.p = write(os.path.join(self.dir, "prompts.jsonl"), PROMPTS[:2])
        self.out = os.path.join(self.dir, "answers.jsonl")
        self.calls = []
        self.old = B._post
        B._post = lambda opener, url, body, timeout=900: self.calls.append(body) or {
            "message": {"content": "x"}, "choices": [{"message": {"content": "x"}}]}

    def tearDown(self):
        B._post = self.old
        shutil.rmtree(self.dir)

    def partial(self):
        B.run(self.p, "m1", self.out)
        with open(self.out, encoding="utf-8") as f:
            first = f.readline()
        with open(self.out, "w", encoding="utf-8") as f:
            f.write(first)   # as if it stopped after one answer

    def test_repeated_prompt_or_partial_answer_id_is_refused(self):
        self.partial()
        before = len(self.calls)  # includes the backend unload request
        with open(self.out, encoding="utf-8") as src:
            line = src.readline()
        with open(self.out, "a", encoding="utf-8") as dst:
            dst.write(line)
        with self.assertRaises(ValueError):
            B.run(self.p, "m1", self.out)
        self.assertEqual(len(self.calls), before)
        write(self.p, [PROMPTS[0]] * 2)
        with self.assertRaises(ValueError):
            B.check(self.p, write(self.out, [{"id": PROMPTS[0]["id"], "answer": ""}]))

    def test_same_settings_resume(self):
        self.partial()
        B.run(self.p, "m1", self.out)
        with open(self.out) as answers:
            self.assertEqual(len(answers.readlines()), 2)

    def test_changed_settings_refuse(self):
        self.partial()
        for kw in ({"model": "m2"}, {"api": "llamacpp"}, {"ctx": 4096}, {"max_new": 600}, {"think": True}):
            args = dict(model="m1")
            args.update(kw)
            m = args.pop("model")
            with self.assertRaises(SystemExit, msg=kw):
                B.run(self.p, m, self.out, **args)
        with open(os.path.join(self.dir, "card.md"), "a") as f:
            f.write("\nchanged")
        with self.assertRaises(SystemExit):
            B.run(self.p, "m1", self.out)

    def test_changed_prompts_refuse(self):
        self.partial()
        write(self.p, PROMPTS[:3])
        with self.assertRaises(SystemExit):
            B.run(self.p, "m1", self.out)

    def test_answers_with_no_manifest_refuse(self):
        write(self.out, [{"id": PROMPTS[0]["id"], "answer": "x"}])
        with self.assertRaises(SystemExit):
            B.run(self.p, "m1", self.out)


class Promotion(unittest.TestCase):
    """Codex 09: 'answers no worse' holds for every model in the window, and the window must be full."""
    def run_rows(self, rows):
        runs, defs = tempfile.mktemp(), tempfile.mktemp()
        old = B.RUNS, B.DEFAULTS
        B.RUNS, B.DEFAULTS = runs, defs
        try:
            with open(defs, "w") as f:
                f.write("profile,memory_gb,backend,runs,why\n")
            with open(runs, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["at", "profile", "memory_gb", "model", "backend", "answers", "read_tps", "write_tps",
                            "high_right", "gpu_gb", "answers_sha256", "notes"])
                for i, vk_score in enumerate(rows):
                    w.writerow(["2026-12-%02dT00:00:00Z" % (10 + i), "DERPY", "32", "m%d" % i, "ollama", 153, 100, 50, 40, "", "", ""])
                    w.writerow(["2026-12-%02dT00:00:01Z" % (10 + i), "DERPY", "32", "m%d" % i, "llamacpp-vulkan", 153, 90, 70, vk_score, "", "", ""])
            return B.defaults()
        finally:
            B.RUNS, B.DEFAULTS = old

    def test_five_wins_of_six_with_a_ten_answer_loss_do_not_promote(self):
        self.assertEqual(self.run_rows([30, 40, 40, 40, 40, 40]), [])

    def test_four_clean_comparisons_are_not_a_full_window(self):
        self.assertEqual(self.run_rows([40, 40, 40, 40]), [])

    def test_a_full_clean_window_promotes(self):
        got = self.run_rows([30, 40, 40, 40, 40, 40, 40])   # the loss on m0 has left the window of 6
        self.assertEqual([(c["to"], c["runs"]) for c in got], [("llamacpp-vulkan", 6)])


if __name__ == "__main__":
    unittest.main()
