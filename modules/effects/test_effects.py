# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for effects.py: the adapter serves the kinds its rows name, a replay answers from the log and never from the
world, and the converted script (rows/converted.csv) replays byte-identical after its inputs, clock and seed change.

    python -m unittest modules/effects/test_effects.py
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import effects  # noqa: E402

# What the converted script needs to run, copied into a sandbox that stands in for the repository.
DEADENDS_TREE = ["modules/deadends", "modules/effects", "semantic-layer/ux/pagekit", "semantic-layer/ux/feel",
                 "modules/forks/rows/log.csv", "modules/terrain/rows/nodes.csv"]
OUTPUTS = ["modules/deadends/views/calls.csv", "modules/deadends/DEADENDS.md", "modules/deadends/index.html"]


def rows(name):
    with open(os.path.join(HERE, "rows", name), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def sandbox(where):
    for p in DEADENDS_TREE:
        src, dst = os.path.join(REPO, p), os.path.join(where, p)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
    return where


def run(box, env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("DERPY_EFFECTS")}
    e.update(env)
    return subprocess.run([sys.executable, os.path.join(box, "modules", "deadends", "deadends.py"), "build"],
                          env=e, capture_output=True, text=True)


def slurp(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return fh.read()


def spit(p, text):
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def read(base, rel):
    with open(os.path.join(base, rel), "rb") as fh:
        return fh.read()


class Adapter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.f = os.path.join(self.tmp, "in.txt")
        with open(self.f, "w") as fh:
            fh.write("first\n")
        self.log = os.path.join(self.tmp, "run.csv")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def live(self, **kw):
        fx = effects.Effects("live", self.log, clock="2026-12-25T10:00:00Z", seed=7, **kw)
        got = (fx.read_text(self.f), fx.now(), fx.random())
        fx.write_text(os.path.join(self.tmp, "out.txt"), "made " + got[0])
        return got

    def replay(self):
        fx = effects.Effects("replay", self.log, root=os.path.join(self.tmp, "again"), clock="1999-01-01T00:00:00Z", seed=1)
        got = (fx.read_text(self.f), fx.now(), fx.random())
        fx.write_text(os.path.join(self.tmp, "out.txt"), "made " + got[0])
        fx.close()
        return got

    def test_every_kind_is_served_by_the_rows(self):
        self.assertEqual(set(effects.KINDS), {"read", "now", "random", "write", "append", "say"})
        for k in effects.KINDS.values():
            self.assertTrue(k["why"].strip() and k["kept"] in ("inline", "by-hash"), k["kind"])
        with self.assertRaises(effects.EffectError) as e:
            effects.Effects("off")._effect("network", "", lambda: (b"", None, ""))
        self.assertEqual(e.exception.id, "EF1")

    def test_off_is_the_old_behaviour(self):
        fx = effects.Effects()
        self.assertEqual(fx.read_text(self.f), "first\n")
        self.assertEqual(len(fx.now()), 20)
        self.assertFalse(os.path.exists(self.log))

    def test_log_holds_a_request_and_a_response_per_effect(self):
        self.live()
        log = effects.read_log(self.log)
        self.assertEqual([r["role"] for r in log], ["request", "response"] * 4)
        self.assertEqual([r["kind"] for r in log[::2]], ["read", "now", "random", "write"])
        for r in log[1::2]:
            self.assertTrue(r["source"] and r["learned_at"] and r["sha256"], r)
        self.assertEqual(log[3]["value"], "2026-12-25T10:00:00Z")
        self.assertEqual(log[5]["value"], "7")

    def test_replay_answers_from_the_log_not_the_world(self):
        want = self.live()
        spit(self.f, "changed\n")
        self.assertEqual(self.replay(), want)
        self.assertEqual(read(self.tmp, "again/_abs" + os.path.join(self.tmp, "out.txt")), b"made first\n")

    def test_unpinned_chance_and_clock_replay_too(self):
        fx = effects.Effects("live", self.log)
        a = (fx.now(), fx.random())
        fx = effects.Effects("replay", self.log, root=self.tmp)
        self.assertEqual((fx.now(), fx.random()), a)
        fx.close()

    def test_an_edited_value_is_caught(self):
        self.live()
        text = slurp(self.log).replace("2026-12-25T10:00:00Z", "2026-12-26T10:00:00Z")
        spit(self.log, text)
        with self.assertRaises(effects.EffectError) as e:
            self.replay()
        self.assertEqual(e.exception.id, "EF4")

    def test_a_swapped_body_is_caught(self):
        self.live()
        sha = effects.read_log(self.log)[1]["sha256"]
        with open(os.path.join(self.log + ".blobs", sha), "wb") as fh:
            fh.write(b"other\n")
        with self.assertRaises(effects.EffectError) as e:
            self.replay()
        self.assertEqual(e.exception.id, "EF3")

    def test_a_dropped_row_is_caught(self):
        self.live()
        lines = slurp(self.log).splitlines(True)
        spit(self.log, "".join(lines[:3] + lines[5:]))
        with self.assertRaises(effects.EffectError) as e:
            self.replay()
        self.assertEqual(e.exception.id, "EF4")

    def test_a_different_run_is_caught(self):
        self.live()
        fx = effects.Effects("replay", self.log, root=self.tmp)
        with self.assertRaises(effects.EffectError) as e:
            fx.now()                      # the log's first effect is a read
        self.assertEqual(e.exception.id, "EF2")
        fx = effects.Effects("replay", self.log, root=self.tmp)
        fx.read_text(self.f)
        with self.assertRaises(effects.EffectError) as e:
            fx.close()                    # three logged effects never asked for
        self.assertEqual(e.exception.id, "EF6")
        fx = effects.Effects("replay", self.log, root=os.path.join(self.tmp, "x"))
        fx.read_text(self.f), fx.now(), fx.random()
        with self.assertRaises(effects.EffectError) as e:
            fx.write_text(os.path.join(self.tmp, "out.txt"), "made something else\n")
        self.assertEqual(e.exception.id, "EF8")

    def test_replay_never_writes_over_the_world(self):
        self.live()
        with self.assertRaises(effects.EffectError) as e:
            effects.Effects("replay", self.log)
        self.assertEqual(e.exception.id, "EF7")

    def test_a_log_is_one_run(self):
        self.live()
        with self.assertRaises(ValueError):
            self.live()


# A tiny script on the adapter that relies on the atexit backstop (no close or finish): live it reads a file and says
# a line; with STOP_EARLY set it stops after the read, leaving the logged say unused.
TINY = """import os, sys
sys.path.insert(0, sys.argv[1])
import effects
FX = effects.from_env()
FX.read_text(sys.argv[2])
if not os.environ.get("STOP_EARLY"):
    FX.say("done")
"""


def tiny_stops_early(effects_dir, tmp):
    """Live run of the tiny script, then a replay that stops early. Returns the replay (refused means non-zero, EF6)."""
    script, data, log = (os.path.join(tmp, n) for n in ("tiny.py", "in.txt", "tiny-run.csv"))
    spit(script, TINY)
    spit(data, "x\n")
    base = {k: v for k, v in os.environ.items() if not k.startswith("DERPY_EFFECTS") and k != "STOP_EARLY"}
    go = lambda env: subprocess.run([sys.executable, script, effects_dir, data], env=dict(base, **env),  # noqa: E731
                                    capture_output=True, text=True)
    live = go({"DERPY_EFFECTS": "live", "DERPY_EFFECTS_LOG": log})
    assert live.returncode == 0, live.stderr
    return go({"DERPY_EFFECTS": "replay", "DERPY_EFFECTS_LOG": log, "DERPY_EFFECTS_ROOT": os.path.join(tmp, "again"),
               "STOP_EARLY": "1"})


def refused(proc, cid):
    return proc.returncode != 0 and cid in proc.stderr


class Refusals(unittest.TestCase):
    """Every refusal in checks.csv ends a replay with a non-zero exit, EF6 included (it is found only at the end)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_every_refusal_is_fatal_and_raised_through_its_row(self):
        src = slurp(os.path.join(HERE, "effects.py"))
        self.assertNotIn("raise EffectError(", src)
        for r in rows("checks.csv"):
            self.assertEqual(r["fatal"], "yes", "%s: a run must not go on past a refusal" % r["id"])
            self.assertTrue(r["why"].strip(), r["id"])
            self.assertIn('refuse("%s"' % r["id"], src, r["id"])

    def test_a_script_that_stops_early_in_replay_fails(self):
        rep = tiny_stops_early(HERE, self.tmp)
        self.assertTrue(refused(rep, "EF6"), (rep.returncode, rep.stderr))

    def test_mutants_that_make_ef6_non_fatal_are_caught(self):
        """Mutant 1: checks.csv says EF6 is not fatal. Mutant 2: the old wiring, atexit.register(fx.close), where
        Python prints the refusal and exits 0. Either way the stopped-early replay exits 0, which the check catches."""
        for name, path, old, new in (
                ("row", "rows/checks.csv", "EF6,replay finished with effects left in the log,yes,",
                 "EF6,replay finished with effects left in the log,no,"),
                ("atexit", "effects.py", "atexit.register(_close_at_exit, fx)", "atexit.register(fx.close)")):
            copy = os.path.join(self.tmp, name, "effects")
            shutil.copytree(HERE, copy, ignore=shutil.ignore_patterns("__pycache__"))
            p = os.path.join(copy, path)
            text = slurp(p)
            self.assertIn(old, text, name)
            spit(p, text.replace(old, new))
            rep = tiny_stops_early(copy, os.path.join(self.tmp, name))
            self.assertFalse(refused(rep, "EF6"), "mutant %s was not caught: %s" % (name, rep.stderr))
            self.assertEqual(rep.returncode, 0, name)


class ConvertedScripts(unittest.TestCase):
    def test_no_effect_bypasses_the_adapter(self):
        """Every converted script reaches files, the clock, chance and the console only through the adapter."""
        for c in rows("converted.csv"):
            self.assertTrue(c["why"].strip())
            self.assertEqual(bypasses(slurp(os.path.join(REPO, c["script"]))), [], c["script"])

    def test_a_planted_bypass_is_caught(self):
        src = slurp(os.path.join(REPO, "modules", "deadends", "deadends.py"))
        for planted in ("today = today or FX.today()", "    at = FX.now()"):
            self.assertIn(planted, src)
        self.assertEqual(bypasses(src.replace("FX.today()", "datetime.date.today()")), [("now", 1)])
        self.assertEqual(bypasses(src.replace("FX.say(", "print(", 1)), [("say", 1)])


def bypasses(src):
    found = {}
    for r in rows("bypass.csv"):
        n = len(re.findall(r["regex"], src))
        if n:
            found[r["kind"]] = found.get(r["kind"], 0) + n
    return sorted(found.items())


class DeadendsReplay(unittest.TestCase):
    """The measure (R13): one module script's files, clock and chance come in as intake; replay gives byte-identical
    outputs. Live run in a sandbox, then change its input files, clock and seed, replay from the log: same bytes."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.box = sandbox(os.path.join(cls.tmp, "box"))
        cls.log = os.path.join(cls.tmp, "run.csv")
        cls.live = run(cls.box, {"DERPY_EFFECTS": "live", "DERPY_EFFECTS_LOG": cls.log,
                                 "DERPY_EFFECTS_CLOCK": "2026-12-20T09:00:00Z", "DERPY_EFFECTS_SEED": "11"})
        cls.got = {p: read(cls.box, p) for p in OUTPUTS}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def change_the_world(self, box):
        """New input bytes in three files the script reads (rows, the forks log, the page's stylesheet)."""
        for rel in ("modules/deadends/rows/causes.csv", "modules/forks/rows/log.csv", "semantic-layer/ux/feel/feel.css"):
            p = os.path.join(box, rel)
            text = slurp(p)
            if rel.endswith("causes.csv"):
                text = text.replace("\n", "\nchanged-cause,ours,added after the live run\n", 1)
            elif rel.endswith("log.csv"):
                text = text.rstrip("\n").rsplit("\n", 1)[0] + "\n"     # drop the forks log's last row
            else:
                text = "/* changed after the live run */\n" + text
            spit(p, text)

    def test_live_matches_the_repo_build(self):
        """Live mode does not change what the script makes: the outputs equal the committed views."""
        self.assertEqual(self.live.returncode, 0, self.live.stderr)
        for p in OUTPUTS:
            self.assertEqual(self.got[p], read(REPO, p), p)
        kinds = {r["kind"] for r in effects.read_log(self.log)}
        self.assertEqual(kinds, {"read", "now", "write", "say"})

    def test_replay_is_byte_identical_after_the_world_changed(self):
        self.change_the_world(self.box)
        again = os.path.join(self.tmp, "again")
        rep = run(self.box, {"DERPY_EFFECTS": "replay", "DERPY_EFFECTS_LOG": self.log, "DERPY_EFFECTS_ROOT": again,
                             "DERPY_EFFECTS_CLOCK": "2031-06-01T00:00:00Z", "DERPY_EFFECTS_SEED": "99"})
        self.assertEqual(rep.returncode, self.live.returncode, rep.stderr)
        self.assertEqual(rep.stdout, self.live.stdout)
        for p in OUTPUTS:
            self.assertEqual(read(again, p), self.got[p], p)
        # and the changes were real: a fresh live run on the changed world, at the new clock, gives other bytes
        fresh = run(self.box, {"DERPY_EFFECTS": "live", "DERPY_EFFECTS_LOG": os.path.join(self.tmp, "fresh.csv"),
                               "DERPY_EFFECTS_CLOCK": "2031-06-01T00:00:00Z"})
        self.assertNotEqual(fresh.stdout, self.live.stdout)
        self.assertNotEqual([read(self.box, p) for p in OUTPUTS], [self.got[p] for p in OUTPUTS])

    def test_a_bypassing_read_is_caught_by_replay(self):
        """Mutant: the script reads its dead-end rows with open(), past the adapter. The replay sees the changed
        world and its outputs differ, so the replay check fails."""
        box = sandbox(os.path.join(self.tmp, "mutant"))
        p = os.path.join(box, "modules", "deadends", "deadends.py")
        src = slurp(p)
        src = src.replace("text = FX.read_text(os.path.join(rows, name + \".csv\"))",
                          "text = open(os.path.join(rows, name + \".csv\"), encoding=\"utf-8\", newline=\"\").read()")
        spit(p, src)
        self.assertNotEqual(bypasses(src), [])
        log = os.path.join(self.tmp, "mutant.csv")
        live = run(box, {"DERPY_EFFECTS": "live", "DERPY_EFFECTS_LOG": log, "DERPY_EFFECTS_CLOCK": "2026-12-20T09:00:00Z"})
        before = [read(box, q) for q in OUTPUTS]
        self.change_the_world(box)
        again = os.path.join(self.tmp, "mutant-again")
        rep = run(box, {"DERPY_EFFECTS": "replay", "DERPY_EFFECTS_LOG": log, "DERPY_EFFECTS_ROOT": again})
        same = rep.returncode == live.returncode and rep.stdout == live.stdout and \
            all(os.path.exists(os.path.join(again, q)) and read(again, q) == b for q, b in zip(OUTPUTS, before))
        self.assertFalse(same, "a read past the adapter replayed as if it were intake")
        self.assertIn("EF8", rep.stderr)

    def stop_early(self, name, checks=None):
        """A replay of the live log by a copy of deadends.py that stops before its last line (one logged say unused)."""
        box = sandbox(os.path.join(self.tmp, name))
        p = os.path.join(box, "modules", "deadends", "deadends.py")
        last = "        FX.say(f\"deadends: {len(data['deadends'])} rows, {len(calls(data))} branches drawn.\")\n"
        src = slurp(p)
        self.assertIn(last, src)
        spit(p, src.replace(last, ""))
        if checks:
            c = os.path.join(box, "modules", "effects", "rows", "checks.csv")
            spit(c, checks(slurp(c)))
        return run(box, {"DERPY_EFFECTS": "replay", "DERPY_EFFECTS_LOG": self.log,
                         "DERPY_EFFECTS_ROOT": os.path.join(self.tmp, name + "-again")})

    def test_a_replay_that_stops_early_fails(self):
        rep = self.stop_early("short")
        self.assertTrue(refused(rep, "EF6"), (rep.returncode, rep.stderr))

    def test_a_non_fatal_ef6_mutant_is_caught(self):
        rep = self.stop_early("short-mutant", lambda t: t.replace("left in the log,yes,", "left in the log,no,"))
        self.assertFalse(refused(rep, "EF6"), "EF6 made non-fatal still failed the run")
        self.assertEqual(rep.returncode, 0, rep.stderr)


if __name__ == "__main__":
    unittest.main()
