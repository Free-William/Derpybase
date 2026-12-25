"""Curation standard R3: every word in rows/words.csv has a held rule and a test where a held input gives held (never falsy).

Verifies all 132/132 words across:
  1. Schema check T11 (held_rules): every word declares a valid held rule; blank/unknown rules fail closed.
  2. Interpreter (dl.run) and direct operator table (dl.OPS) on every value slot of every word.
  3. Compiled Python (compile.load_python and standalone compile.to_python) parity with the interpreter on all 132 words.
  4. Specific falsy-trap and silent-drop regressions (is one of on held choices, first/last group, first/last/nearest/oldest/newest of,
     every where, share where, is allowed, who can, match by, match all by, split at, look up, held when, unsure as, your way).
  5. Documented stops in rows/held-stops.csv.

Standard library only:  python modules/derpish/test_held_rules.py
"""
import csv
import datetime as dt
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402


SAMPLE = {
    "thing": 1,
    "name": "a",
    "text": "2024-01-01",
    "form": "iso",
    "day": dt.date(2024, 1, 15),
    "month": "2024-01",
    "number": 2,
    "list": [1, 2],
    "groups": {"a": 1, "b": 2},
    "yes or no": True,
    "program": "always",
    "rows": [{"a": 1}],
}

# Valid baseline arguments per word for non-held slots.
OVERRIDES = {
    "field": [{"a": 1}, "a"],
    "whole number field": [{"a": 1}, "a"],
    "read date": ["2024-01-01", "iso"],
    "read cents": ["12.34"],
    "put together": [[[1], [2]]],
    "count each": [{"a": [1, 2]}],
    "keys of": [{"a": [1]}],
    "values of": [{"a": 1}],
    "each pile": [{"a": [1, 2]}, "count"],
    "add up each": [{"a": [1, 2]}, "always"],
    "share out": [100, {"a": 1, "b": 2}],
    "first group": [{"a": 1, "b": 2}, 100],
    "last group": [{"a": 1, "b": 2}, 100],
    "divide each": [{"a": 10}, {"a": 2}],
    "rows of file": [os.path.join(HERE, "rows"), "returns.csv"],
    "try each": [["always"], 1, "always"],
    "unsure as": ["missing", "note"],
    "your way": ["make it nice", 1],
    "with": [{"a": 1}, "b", 2],
    "new row": ["a", 1],
    "next after": [["a", "b"], "a"],
    "as it was at": [{"v1": 1}, "v1"],
    "up to n tries": ["always", 1, 2],
    "by": [{"act": "do", "what": "x"}, dt.date(2024, 1, 1)],
    "because": [{"act": "do", "what": "x"}, "why"],
    "came in time": [{"act": "wait for", "what": "x", "within": 2}, 1],
    "lasting": [{"act": "do", "what": "x"}, "2 days"],
    "ahead of": [{"act": "do", "what": "x"}, "ev", "1 bar"],
    "allowed only for": [{"act": "do", "what": "x"}, "boss"],
    "is allowed": ["boss", {"act": "do", "what": "x", "only": "boss"}],
    "who can": [[{"who": "a", "can": "fly"}], "fly"],
    "local time": [dt.date(2024, 1, 15), "09:00", "UTC", 0],
    "every day at": [dt.date(2024, 1, 15), 2, "09:00", "UTC"],
    "day each month": [15, dt.date(2024, 1, 1), dt.date(2024, 2, 1)],
    "match by": [[{"k": 1}], [{"k": 1}], "k"],
    "match all by": [[{"k": 1}], [{"k": 1}], "k"],
    "split at": [[dt.date(2024, 1, 1)], "always", dt.date(2024, 1, 2)],
    "pair up": [[1, 2], "always"],
    "hours between": [dt.datetime(2024, 1, 1, 8, 0), dt.datetime(2024, 1, 1, 10, 0)],
    "not in": [[1, 2], [2]],
    "in order of": [[1, 2], "always"],
    "nearest of": [[1, 2], "always"],
    "oldest of": [[1, 2], "always"],
    "newest of": [[1, 2], "always"],
    "count by": [[1, 2], "always"],
    "group": [[1, 2], "always"],
    "each": [[1, 2], "always"],
    "keep": [[1, 2], "always"],
    "count where": [[1, 2], "always"],
    "any where": [[1, 2], "always"],
    "every where": [[1, 2], "always"],
    "share where": [[1, 2], "always"],
    "set aside": [[1, 2], "always"],
    "first where": [[1, 2], "always"],
    "days after within": [dt.date(2024, 1, 10), dt.date(2024, 1, 1), 30],
    "is between": [5, 1, 10],
    "is within": [5, 6, 2],
    "is one of": [1, [1, 2]],
    "both": [True, True],
    "any of": [False, False],
    "either": [True, "yes branch", "no branch"],
    "held when": [False, "ok value", "held note"],
    "compare": [4, 7],
    "look up": [{"a": 1}, "a"],
}


def base_args(word, slots):
    return list(OVERRIDES.get(word, [SAMPLE.get(sl, 1) for sl in slots]))


def make_probe_program(lang, word, slots):
    """Register a 1-step Derpish program invoking core `word` over value inputs."""
    takes, step_args, val_positions = [], [], []
    for i, sl in enumerate(slots):
        if sl == "program":
            step_args.append("always")
        else:
            pname = "arg%d" % i
            takes.append(pname)
            step_args.append(pname)
            val_positions.append((i, pname))
    key = ("r3 probe " + word, "tables")
    lang.programs[key] = dict(
        program=key[0], scope=key[1], takes="|".join(takes), gives="answer",
        says="r3 probe " + word + " {1}", about="R3 held-rule probe", source="std-R3",
    )
    lang.steps[key] = [dict(
        program=key[0], scope=key[1], step="1", name="answer",
        word=word, args="|".join(step_args),
    )]
    return key, val_positions


def norm(v):
    if isinstance(v, dl.Held) or type(v).__name__ == "Held":
        return ("HELD", v.note, v.kind)
    if isinstance(v, dict):
        return {norm(k): norm(val) for k, val in v.items()}
    if isinstance(v, list):
        return [norm(x) for x in v]
    return v


class HeldRulesTests(unittest.TestCase):
    def setUp(self):
        self.lang = dl.Language()

    def test_t11_every_word_declares_valid_held_rule_and_fails_closed(self):
        with open(os.path.join(HERE, "rows", "words.csv"), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), len(self.lang.words))
        self.assertGreaterEqual(len(rows), 132)
        for r in rows:
            self.assertIn(r.get("held"), dl.HELD_RULES, "word %r missing/invalid held rule" % r["word"])
        res = {cid: (ok, bad) for cid, ok, bad in dl.check(self.lang)}
        self.assertIn("T11", res)
        self.assertTrue(res["T11"][0], res["T11"][1])

        # Fail closed when a word's held rule is blank or unknown.
        for bad_val in ("", "sometimes"):
            broken = dl.Language()
            broken.words["count"] = dict(broken.words["count"], held=bad_val)
            broken_res = {cid: (ok, bad) for cid, ok, bad in dl.check(broken)}
            self.assertFalse(broken_res["T11"][0], "T11 must reject held=%r" % bad_val)
            self.assertTrue(any("'count'" in msg for msg in broken_res["T11"][1]))

    def test_every_word_interpreter_and_ops_obey_held_rule(self):
        h1 = dl.Held("sensor offline", "missing")
        h2 = dl.Held("cannot verify", "cannot judge")
        runner = dl.Run(self.lang, "tables")

        for word, row in self.lang.words.items():
            rule = row["held"]
            op = row["op"]
            slots = row["takes"].split("|")
            key, val_positions = make_probe_program(self.lang, word, slots)
            base = base_args(word, slots)

            for pos, pname in val_positions:
                with self.subTest(word=word, rule=rule, slot=pos):
                    for h in (h1, h2):
                        args = list(base)
                        args[pos] = h
                        inputs = {p: args[i] for i, p in val_positions}

                        # For held_when slot 2 (note), test with condition=True so note is evaluated.
                        if word == "held when" and pos == 2:
                            inputs["arg0"] = True
                            args[0] = True
                        # For either slot 2 (false branch), test with condition=False so false branch is evaluated.
                        if word == "either" and pos == 2:
                            inputs["arg0"] = False
                            args[0] = False

                        got_run = dl.run(self.lang, *key, inputs)

                        if rule == "propagate":
                            self.assertIsInstance(got_run, dl.Held, "%s slot %d returned %r" % (word, pos, got_run))
                            self.assertEqual(got_run, h, "%s slot %d altered Held reason/kind" % (word, pos))
                            if op not in dl.LAZY:
                                got_ops = dl.OPS[op](runner, *args)
                                self.assertEqual(got_ops, h, "OPS[%s] slot %d altered Held" % (op, pos))
                        elif rule == "known_decides":
                            # Baseline non-held slots for both=(True,True), any of=(False,False), is one of=(1,[1,2])
                            # are all non-decisive when replaced with Held!
                            self.assertEqual(got_run, h)
                            self.assertEqual(dl.OPS[op](runner, *args), h)
                        elif rule == "chosen_branch":
                            self.assertEqual(got_run, h)
                        elif rule == "creates_hold":
                            self.assertEqual(got_run, h)
                            if op not in dl.LAZY:
                                self.assertEqual(dl.OPS[op](runner, *args), h)
                        elif rule == "in_place":
                            if word == "with" and pos in (0, 1):
                                self.assertEqual(got_run, h)
                                self.assertEqual(dl.OPS[op](runner, *args), h)
                            elif word == "with" and pos == 2:
                                self.assertEqual(got_run, {"a": 1, "b": h})
                                self.assertEqual(got_run["b"], h)
                            elif word == "new row" and pos == 0:
                                self.assertEqual(got_run, h)
                                self.assertEqual(dl.OPS[op](runner, *args), h)
                            elif word == "new row" and pos == 1:
                                self.assertEqual(got_run, {"a": h})
                                self.assertEqual(got_run["a"], h)
                            elif word == "compare":
                                self.assertIsInstance(got_run, dict)
                                self.assertEqual(got_run["change"], h)
                                self.assertEqual(got_run["this" if pos == 0 else "that"], h)
                        elif rule == "always_yes":
                            self.assertIs(got_run, True)
                            self.assertIs(dl.OPS[op](runner, *args), True)
                        elif rule == "type_guard":
                            self.assertIs(got_run, False)
                            self.assertIs(dl.OPS[op](runner, *args), False)

    def test_every_word_compiled_python_matches_interpreter_on_held(self):
        h = dl.Held("missing reading", "missing")
        for word, row in self.lang.words.items():
            slots = row["takes"].split("|")
            key, val_positions = make_probe_program(self.lang, word, slots)
            base = base_args(word, slots)
            loaded = cp.load_python(self.lang, *key)
            ns = {}
            exec(cp.to_python(self.lang, *key), ns)
            standalone = ns["answer"]
            standalone_held = ns["Held"]("missing reading", "missing")

            for pos, _pname in val_positions:
                with self.subTest(word=word, slot=pos):
                    args_interp = list(base)
                    args_interp[pos] = h
                    args_standalone = list(base)
                    args_standalone[pos] = standalone_held
                    if word == "held when" and pos == 2:
                        args_interp[0] = True
                        args_standalone[0] = True
                    if word == "either" and pos == 2:
                        args_interp[0] = False
                        args_standalone[0] = False

                    inputs = {p: args_interp[i] for i, p in val_positions}
                    want = dl.run(self.lang, *key, inputs)
                    call_vals = [args_interp[i] for i, _ in val_positions]
                    call_standalone = [args_standalone[i] for i, _ in val_positions]

                    got_loaded = loaded(*call_vals)
                    got_standalone = standalone(*call_standalone)
                    self.assertEqual(norm(got_loaded), norm(want), "load_python diverged for %s slot %d" % (word, pos))
                    self.assertEqual(norm(got_standalone), norm(want), "to_python diverged for %s slot %d" % (word, pos))

    def test_previously_broken_falsy_and_silent_drop_cases(self):
        h1 = dl.Held("alpha", "missing")
        h2 = dl.Held("beta", "cannot judge")
        r = dl.Run(self.lang, "tables")
        O = dl.OPS

        # is one of on held choices (called out explicitly in R3)
        self.assertEqual(O["is_one_of"](r, 2, [1, h1]), h1)
        self.assertEqual(O["is_one_of"](r, 2, [1, h1, h2]), dl.Held.join([h1, h2]))
        self.assertIs(O["is_one_of"](r, 1, [1, h1]), True)
        self.assertEqual(O["is_one_of"](r, h1, [1, 2]), h1)
        self.assertEqual(O["is_one_of"](r, 1, h1), h1)

        # any of joins two holds symmetrically with both
        self.assertEqual(O["any_of"](r, h1, h2), dl.Held.join([h1, h2]))
        self.assertEqual(O["both"](r, h1, h2), dl.Held.join([h1, h2]))
        self.assertIs(O["any_of"](r, True, h1), True)
        self.assertIs(O["both"](r, False, h1), False)

        # Falsy-trap words that used to return {}, False, [], or overwrite Held reason
        self.assertEqual(O["first_group"](r, h1, 100), h1)
        self.assertEqual(O["last_group"](r, h1, 100), h1)
        self.assertEqual(O["first_of"](r, h1), h1)
        self.assertEqual(O["last_of"](r, h1), h1)
        self.assertEqual(O["nearest_of"](r, h1, "always"), h1)
        self.assertEqual(O["oldest_of"](r, h1, "always"), h1)
        self.assertEqual(O["newest_of"](r, h1, "always"), h1)
        self.assertEqual(O["share_where"](r, h1, "always"), h1)
        self.assertEqual(O["every_where"](r, h1, "always"), h1)
        self.assertEqual(O["is_allowed"](r, h1, {"act": "do", "only": "boss"}), h1)
        self.assertEqual(O["who_can"](r, [{"who": "a", "can": "fly"}], h1), h1)
        self.assertEqual(O["match_by"](r, [{"k": 1}], [{"k": 1}], h1), h1)
        self.assertEqual(O["match_all_by"](r, [{"k": 1}], [{"k": 1}], h1), h1)
        self.assertEqual(O["split_at"](r, [], "always", h1), h1)
        self.assertEqual(O["look_up"](r, h1, "a"), h1)
        self.assertEqual(O["look_up"](r, {"a": 1}, h1), h1)

        # Lazy either must not evaluate unchosen branch when test is Held
        key = ("r3 lazy either", "tables")
        self.lang.programs[key] = dict(program=key[0], scope=key[1], takes="t", gives="answer",
                                       says="lazy {1}", about="test", source="std-R3")
        self.lang.steps[key] = [
            dict(program=key[0], scope=key[1], step="1", name="boom", word="read date", args='"not-a-date"|"iso"'),
            dict(program=key[0], scope=key[1], step="2", name="answer", word="either", args="t|boom|boom"),
        ]
        self.assertEqual(dl.run(self.lang, *key, {"t": h1}), h1)
        self.assertEqual(cp.load_python(self.lang, *key)(h1), h1)

    def test_held_stops_csv_accounts_for_non_propagating_stops(self):
        stops_path = os.path.join(HERE, "rows", "held-stops.csv")
        with open(stops_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, ["stop", "scope", "what_stays_open", "why"])
            stops = list(reader)
        text = " ".join(r["scope"] + " " + r["what_stays_open"] for r in stops)
        for expected in ("Held.__bool__", "is whole number", "always", "compare"):
            self.assertIn(expected, text)


if __name__ == "__main__":
    unittest.main()
