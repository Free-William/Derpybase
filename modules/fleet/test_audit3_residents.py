# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The residents' setup, run for real in a fixture (audit3 CX-05, CX-13, CW-P1-1).

test_fleet.py checks the generated text. These run the generated shell itself, on Linux (box.py's cloud-init
script) and on Windows (the sh that derpy-box.ps1 hands to WSL), with a stub `ollama`, `curl` and `systemctl` on
PATH and the box's absolute paths moved under a temporary root. Each checks three things:
  success      the customized `derpy` model is built with its standing prompt and num_ctx, then residents.json;
  failure      a failed `ollama create`, a model that doesn't carry the prompt, or a missing preamble leaves no
               residents.json and no "ready" line, and exits non-zero;
  second boot  with no residents.json the setup runs again (and succeeds once the cause is gone); with one, the
               systemd unit's condition skips it.
Needs a POSIX sh; skipped on Windows hosts.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import box  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()

STUB_OLLAMA = r"""#!/bin/sh
# A stand-in for ollama: pull/create/show, with failures chosen by files in $STUB_STATE.
S="$STUB_STATE"
echo "ollama $*" >> "$S/calls"
case "$1" in
  pull) [ -f "$S/fail-pull" ] && { echo "pull failed" >&2; exit 1; }; touch "$S/pulled-$2"; exit 0;;
  create) [ -f "$S/fail-create" ] && { echo "create failed" >&2; exit 1; }
          [ "$3" = "-f" ] || exit 2
          if [ -f "$S/create-drops-prompt" ]; then grep -v '^SYSTEM' "$4" | head -n 1 > "$S/model-$2"; else cp "$4" "$S/model-$2"; fi
          exit 0;;
  show) [ -f "$S/model-$2" ] || { echo "model not found" >&2; exit 1; };
        if [ -f "$S/readback" ]; then cat "$S/readback"
        elif [ -f "$S/reflow" ]; then sed 's/read this first/read   this first/' "$S/model-$2"
        elif [ -f "$S/changed" ]; then awk 'f && !d && /[A-Za-z]/ {$0 = "Changed " $0; d = 1} /^SYSTEM/ {f = 1} {print}' "$S/model-$2"
        elif [ -f "$S/small-context" ]; then sed 's/num_ctx 8192/num_ctx 2048/' "$S/model-$2"
        else cat "$S/model-$2"; fi
        exit 0;;
  serve) exit 0;;
esac
exit 0
"""
STUB_OK = "#!/bin/sh\necho \"$(basename \"$0\") $*\" >> \"$STUB_STATE/calls\"\nexit 0\n"


def linux_script(model=box.RESIDENTS_MODEL):
    """The derpy-residents script exactly as box.py puts it in the seed, and the residents unit."""
    ud = box.Seed("tok", 8765, model).seed("tok")["user-data"]
    def block(path):
        m = re.search(r"^  - path: %s\n(?:    .*\n)*?    content: \|\n((?:      .*\n|\n)*)" % re.escape(path), ud, re.M)
        assert m, path
        return "".join(l[6:] if l.startswith("      ") else l for l in m.group(1).splitlines(True))
    return block("/usr/local/bin/derpy-residents"), block("/etc/systemd/system/derpy-residents.service")


def windows_script(model=box.RESIDENTS_MODEL):
    """The sh that derpy-box.ps1 sends into WSL as the derpy user (its $pull here-string, MODEL filled in)."""
    ps1 = read(os.path.join(HERE, "windows", "derpy-box.ps1"))
    m = re.search(r"\$pull = @'\r?\n(.*?)\r?\n'@\r?\n  \$pull = \$pull\.Replace\(\"MODEL\", \$ResidentsModel\)", ps1, re.S)
    assert m, "derpy-box.ps1's $pull here-string"
    return m.group(1).replace("MODEL", model)


class Fixture:
    """A temporary root standing in for the box: /etc/derpy, /var/log, the derpy user's home, the serial line."""

    def __init__(self, preamble=True):
        self.root = tempfile.mkdtemp(prefix="residents-")
        self.state = os.path.join(self.root, "state")
        self.bin = os.path.join(self.root, "bin")
        for d in ("etc/derpy", "var/log", "home/derpy", "usr/bin", "state", "bin", "root"):
            os.makedirs(os.path.join(self.root, d), exist_ok=True)
        if preamble:
            shutil.copy(os.path.join(HERE, "..", "handover", "DERPY.md"), self.p("etc/derpy/DERPY.md"))
        for name, body in (("ollama", STUB_OLLAMA), ("curl", STUB_OK), ("systemctl", STUB_OK), ("chown", STUB_OK),
                           ("zstd", STUB_OK), ("apt-get", STUB_OK), ("pgrep", STUB_OK), ("useradd", STUB_OK)):
            with open(os.path.join(self.bin, name), "w") as f:
                f.write(body)
            os.chmod(os.path.join(self.bin, name), 0o755)
        shutil.copy(os.path.join(self.bin, "ollama"), self.p("usr/bin/ollama"))

    def p(self, rel):
        return os.path.join(self.root, rel)

    def flag(self, name, on=True):
        f = os.path.join(self.state, name)
        if on:
            open(f, "w").close()
        elif os.path.exists(f):
            os.remove(f)

    def relocate(self, sh):
        for a, b in (("/etc/derpy", "etc/derpy"), ("/var/log", "var/log"), ("/dev/ttyS0", "tty"),
                     ("~derpy/", "home/derpy/"), ("/usr/bin/ollama", "usr/bin/ollama"), ("HOME=/root", "HOME=" + self.p("root"))):
            sh = sh.replace(a, self.p(b) if not a.startswith("HOME") else b)
        return sh

    def run(self, sh, home=None):
        path = os.path.join(self.root, "run.sh")
        with open(path, "w") as f:
            f.write(self.relocate(sh))
        env = {"PATH": self.bin + os.pathsep + "/usr/bin:/bin", "STUB_STATE": self.state,
               "HOME": home or self.p("root")}
        return subprocess.run(["sh", path], capture_output=True, text=True, env=env, timeout=60)

    def tty(self):
        try:
            return read(self.p("tty"))
        except OSError:
            return ""


class ReadbackParity(unittest.TestCase):
    def test_windows_transport(self):
        ps1 = read(os.path.join(HERE, "windows", "derpy-box.ps1"))
        self.assertIn('GetBytes($t.Replace("`r", ""))', ps1)
        script = windows_script("llama3.2:3b")
        self.assertIn("ollama show derpy --modelfile", script)
        self.assertIn('"model": "derpy"', script)
        self.assertIn('"family": "open-models"', script)
        self.assertIn('"base": "llama3.2:3b"', script)

    def test_readback_directly(self):
        # Also exercise the shared validator on hosts without POSIX sh.
        validator = linux_script()[0].split("<<'READBACK'\n", 1)[1].split("\nREADBACK", 1)[0]
        original = read(os.path.join(HERE, "..", "handover", "DERPY.md"))
        with tempfile.TemporaryDirectory() as root:
            expected, actual = [os.path.join(root, name) for name in ("expected", "actual")]

            def check(prompt, show, ready):
                for path, body in ((expected, prompt), (actual, show)):
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(body)
                result = subprocess.run([sys.executable, "-c", validator, expected, actual],
                                        capture_output=True, timeout=10)
                self.assertEqual(result.stderr, b"")
                self.assertEqual(result.returncode, 0 if ready else 1)

            with open(os.path.join(HERE, "resident-readback.csv"), encoding="utf-8", newline="") as rows:
                for row in csv.DictReader(rows):
                    with self.subTest(case=row["case"]):
                        prompt = original if row["prompt"] == "@file" else row["prompt"]
                        prompt = re.sub('"{3,}', '"', prompt)
                        show = row["show"].replace("\\n", "\n").replace("\\r", "\r").replace("@file", original.strip())
                        check('SYSTEM """\n' + prompt + '\n"""', show, row["ready"] == "yes")
            check("SYSTEM one\nSYSTEM two", "PARAMETER num_ctx 8192\nSYSTEM one\nSYSTEM two", False)

    def test_same_validator_in_both_guests(self):
        def validator(script):
            return script.split("<<'READBACK'\n", 1)[1].split("\nREADBACK", 1)[0]
        self.assertEqual(validator(linux_script()[0]), validator(windows_script()))


class ModelReadback:
    def test_show_formats(self):
        with open(os.path.join(HERE, "resident-readback.csv"), encoding="utf-8", newline="") as rows:
            for row in csv.DictReader(rows):
                with self.subTest(case=row["case"]):
                    prompt = self.fx.p("etc/derpy/DERPY.md")
                    original = read(prompt)
                    try:
                        if row["prompt"] != "@file":
                            with open(prompt, "w", encoding="utf-8") as f:
                                f.write(row["prompt"])
                        with open(self.fx.p("state/readback"), "w", encoding="utf-8") as f:
                            f.write(row["show"].replace("\\n", "\n").replace("\\r", "\r").replace("@file", original.strip()))
                        r = self.fx.run(self.script, home=getattr(self, "home", None))
                        ready = row["ready"] == "yes"
                        self.assertEqual(r.returncode == 0, ready, r.stderr)
                        self.assertEqual(os.path.exists(self.res), ready)
                        if row["case"] == "trailing quote":
                            self.assertTrue(read(self.fx.p("state/model-derpy")).endswith('one " two"\n"""\n'))
                    finally:
                        with open(prompt, "w", encoding="utf-8") as f:
                            f.write(original)
                        if os.path.exists(self.res):
                            os.remove(self.res)


    def test_reformatted_prompt_is_ready(self):
        self.fx.flag("reflow")
        r = self.fx.run(self.script, home=getattr(self, "home", None))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(self.res))

    def test_changed_body_or_wrong_context_is_not_ready(self):
        for flag in ("changed", "small-context"):
            with self.subTest(flag=flag):
                self.fx.flag(flag)
                r = self.fx.run(self.script, home=getattr(self, "home", None))
                self.assertNotEqual(r.returncode, 0)
                self.assertFalse(os.path.exists(self.res))
                self.fx.flag(flag, False)


@unittest.skipIf(os.name == "nt" or not shutil.which("sh"), "needs a POSIX sh")
class LinuxResidents(ModelReadback, unittest.TestCase):
    def setUp(self):
        self.script, self.unit = linux_script()
        self.fx = Fixture()
        self.res = self.fx.p("home/derpy/.derpybase/residents.json")

    def tearDown(self):
        shutil.rmtree(self.fx.root, ignore_errors=True)

    def condition_lets_it_run(self):
        m = re.search(r"^ConditionPathExists=!(\S+)$", self.unit, re.M)
        self.assertEqual(m.group(1), "/home/derpy/.derpybase/residents.json")
        return not os.path.exists(self.res)   # the same file, under the fixture's root

    def test_success_builds_the_customized_model_then_says_ready(self):
        r = self.fx.run(self.script)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr + read(self.fx.p("var/log/derpy-residents.log")))
        mf = read(os.path.join(self.fx.state, "model-derpy"))
        self.assertIn("FROM %s" % box.RESIDENTS_MODEL, mf)
        self.assertIn("PARAMETER num_ctx 8192", mf)              # CW-P1-1: the 8.7 KB prompt fits the context
        self.assertIn("# DERPY: read this first", mf)            # the standing prompt is in the model
        got = json.loads(read(self.res))
        self.assertEqual(got["model"], "derpy")
        self.assertEqual(got["base"], box.RESIDENTS_MODEL)
        self.assertIn("residents ready", self.fx.tty())
        self.assertFalse(self.condition_lets_it_run())           # second boot: the unit skips the setup

    def test_a_failed_customization_is_not_ready_and_runs_again(self):
        self.fx.flag("fail-create")
        r = self.fx.run(self.script)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(self.res))
        self.assertNotIn("residents ready", self.fx.tty())
        self.assertIn("could not be set up", self.fx.tty())
        self.assertTrue(self.condition_lets_it_run())            # second boot tries again
        self.fx.flag("fail-create", False)
        r = self.fx.run(self.script)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(read(self.res))["model"], "derpy")

    def test_a_model_without_its_prompt_is_not_ready(self):
        self.fx.flag("create-drops-prompt")
        r = self.fx.run(self.script)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(self.res))
        self.assertNotIn("residents ready", self.fx.tty())

    def test_a_missing_preamble_is_not_ready(self):
        os.remove(self.fx.p("etc/derpy/DERPY.md"))
        r = self.fx.run(self.script)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(self.res))
        self.assertNotIn("create", read(os.path.join(self.fx.state, "calls")).split("ollama pull")[-1])
        self.assertIn("could not be set up", self.fx.tty())
        self.assertTrue(self.condition_lets_it_run())

    def test_no_model_named_does_nothing(self):
        script, _ = linux_script(model="")
        r = self.fx.run(script)
        self.assertEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(self.res))
        self.assertFalse(os.path.exists(os.path.join(self.fx.state, "calls")))


@unittest.skipIf(os.name == "nt" or not shutil.which("sh"), "needs a POSIX sh")
class WindowsResidents(ModelReadback, unittest.TestCase):
    """derpy-box.ps1 runs its sh as the derpy user, writing under that user's HOME; it sets up again on the next
    run while ~/.derpybase/residents.json is missing ($hasRes)."""

    def setUp(self):
        self.script = windows_script()
        self.fx = Fixture()
        self.home = self.fx.p("home/derpy")
        self.res = os.path.join(self.home, ".derpybase", "residents.json")

    def tearDown(self):
        shutil.rmtree(self.fx.root, ignore_errors=True)

    def test_success(self):
        r = self.fx.run(self.script, home=self.home)
        self.assertEqual(r.returncode, 0, r.stderr)
        mf = read(os.path.join(self.fx.state, "model-derpy"))
        self.assertIn("PARAMETER num_ctx 8192", mf)
        self.assertIn("# DERPY: read this first", mf)
        self.assertEqual(json.loads(read(self.res))["model"], "derpy")

    def test_failed_customization_writes_nothing_and_retries(self):
        self.fx.flag("fail-create")
        r = self.fx.run(self.script, home=self.home)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(self.res))               # so $hasRes is false and the next run tries again
        self.fx.flag("fail-create", False)
        self.assertEqual(self.fx.run(self.script, home=self.home).returncode, 0)
        self.assertTrue(os.path.exists(self.res))

    def test_prompt_dropped_or_preamble_missing_writes_nothing(self):
        self.fx.flag("create-drops-prompt")
        self.assertNotEqual(self.fx.run(self.script, home=self.home).returncode, 0)
        self.assertFalse(os.path.exists(self.res))
        self.fx.flag("create-drops-prompt", False)
        os.remove(self.fx.p("etc/derpy/DERPY.md"))
        self.assertNotEqual(self.fx.run(self.script, home=self.home).returncode, 0)
        self.assertFalse(os.path.exists(self.res))

    def test_the_ps1_checks_for_the_same_file(self):
        ps1 = read(os.path.join(HERE, "windows", "derpy-box.ps1"))
        self.assertIn("test -f ~/.derpybase/residents.json", ps1)


if __name__ == "__main__":
    unittest.main(verbosity=1)
