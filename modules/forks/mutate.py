"""Deliberate breaks of forks.py; the tests must catch every one.  python modules/forks/mutate.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MUTANTS = [
    ("writer not required", 'if not by.strip():', "if False:"),
    ("any time accepted", "if not AT_RE.match(at):", "if False:"),
    ("any item accepted", "        if not k:\n            raise Refused", "        if False:\n            raise Refused"),
    ("unknown attr accepted", "        if not rule:\n", "        if not rule and False:\n"),
    ("empty value accepted", 'if value == "" or value != value.strip()', 'if value != value.strip()'),
    ("untrimmed accepted", 'or value != value.strip() or', "or"),
    ("value list ignored", 'elif allowed and value not in allowed.split("|"):', "elif False:"),
    ("negative minutes", "if float(value) < 0:", "if float(value) < -1e9:"),
    ("removal on single", 'if value.startswith("-") and rule["many"] != "yes":', "if False:"),
    ("options before open", "            if did not in state[\"decisions\"]:\n                raise Refused(\"%s: open", "            if False:\n                raise Refused(\"%s: open"),
    ("first row not ask", 'if k == "decision" and attr != "ask":', "if False:"),
    ("pick any option", 'if value not in state["decisions"][did]["options"]:', "if False:"),
    ("incident any fork", 'if not m or m.group(1) not in state["decisions"]:', "if False:"),
    ("gate sees no batch", "        trial.append(r)\n        state = fold(trial)", "        pass"),
    ("multi becomes single", 'many = attr in ("where", "evidence")', "many = False"),
    ("removal ignored", 'if value[1:] in vals:\n                    vals.remove(value[1:])', 'if False:\n                    pass'),
    ("human_by lost", 'd["human_by"] = r["by"]', "pass"),
    ("K1 off by one", "if kind == \"min_options\" and len(opts) < n:", "if kind == \"min_options\" and len(opts) < n - 1:"),
    ("stakes filter off", 'if d.get("stakes", "reversible") not in stakes:\n                continue', "if False:\n                continue"),
    ("explored ignores rows", 'return depths.get(o.get("depth", "named"), {}).get("counts_as_explored") == "yes"', "return True"),
    ("K3 off", 'elif kind == "chose_needs_why" and d.get("chose") and not d.get("why"):', "elif False:"),
    ("K4 off", 'if o.get("verdict") == "saved" and not o.get("revisit_if"):', "if False:"),
    ("K5 off", 'and not o.get("evidence"):', "and False:"),
    ("K6 wrong way", 'if o["added"] > chose_at:', 'if o["added"] < chose_at:'),
    ("K7 off", 'elif kind == "irreversible_needs_human" and d.get("chose") and not d.get("human_pick"):', "elif False:"),
    ("K8 off", "                    if k < n:\n                        flag(\"incident:\"", "                    if False:\n                        flag(\"incident:\""),
    ("K9 off", "if hours_between(d[\"opened\"], at) > n:", "if False:"),
    ("K10 off", "if d.get(a) and d[a] not in opts:", "if False:"),
    ("threshold hard-coded", 'n = int(c["n"]) if c["n"] else 0', "n = 2"),
    ("swap counts agreement", 'd["human_pick"] != d["chose"]]', 'True]'),
    ("ready ignores timing", 'return o.get("added", "~") < d["_first"]["human_pick"] and (', "return ("),
    ("closed still waiting", 'and d.get("status") != "closed"]', "]"),
    ("page unescaped", '.replace("</", "<\\\\/")', ""),
    ("wide drops lists", '("; ".join(r.get(h, [])) if isinstance(r.get(h), list) else r.get(h, ""))', 'r.get(h, "")'),
    ("check exit ignores strict", 'or (getattr(args, "strict", False) and f["severity"] == "warn")', ""),
]


def main():
    src = open(os.path.join(HERE, "forks.py"), encoding="utf-8").read()
    caught = 0
    for name, old, new in [("baseline (unchanged)", "", "")] + MUTANTS:
        assert not old or src.count(old) == 1, "mutant no longer applies exactly once: " + name
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("test_forks.py", "page.html", "index.html"):
                shutil.copy(os.path.join(HERE, f), tmp)
            shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
            shutil.copytree(os.path.join(HERE, "views"), os.path.join(tmp, "views"))
            open(os.path.join(tmp, "forks.py"), "w", encoding="utf-8").write(src.replace(old, new, 1) if old else src)
            r = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_forks"], cwd=tmp,
                               capture_output=True, text=True)
        if not old:  # the unchanged code must pass, or every "caught" below means nothing
            if r.returncode != 0:
                print("baseline FAILS; fix the tests first\n" + r.stderr[-2000:])
                return 1
            print("%-28s passes" % name)
            continue
        ok = r.returncode != 0
        caught += ok
        print("%-28s %s" % (name, "caught" if ok else "MISSED"))
    print("%d/%d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
