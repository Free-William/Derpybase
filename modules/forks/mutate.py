"""Deliberate breaks of forks.py; the tests must catch every one.  python modules/forks/mutate.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MUTANTS = [
    ("writer not required", 'if not by.strip():', "if False:"),
    ('any time accepted', '            ts(at)\n        except ValueError as e:\n            raise Refused(str(e))', '            pass\n        except ValueError as e:\n            raise Refused(str(e))'),
    ("any item accepted", "        if not k:\n            raise Refused", "        if False:\n            raise Refused"),
    ("unknown attr accepted", "        if not rule:\n", "        if not rule and False:\n"),
    ("empty value accepted", 'if value == "" or value != value.strip()', 'if value != value.strip()'),
    ("untrimmed accepted", 'or value != value.strip() or', "or"),
    ("value list ignored", 'elif allowed and value not in allowed.split("|"):', "elif False:"),
    ('negative minutes', 'if not math.isfinite(x) or x < 0:', 'if not math.isfinite(x):'),
    ("removal on single", 'if value.startswith("-") and rule["many"] != "yes":', "if False:"),
    ("options before open", "            if did not in state[\"decisions\"]:\n                raise Refused(\"%s: open", "            if False:\n                raise Refused(\"%s: open"),
    ("first row not ask", 'if k == "decision" and attr != "ask":', "if False:"),
    ("pick any option", 'if value not in state["decisions"][did]["options"]:', "if False:"),
    ("incident any fork", 'if not m or m.group(1) not in state["decisions"]:', "if False:"),
    ('gate sees no batch', '        trial.append(r)\n        state = fold(trial, many)', '        pass'),
    ('multi becomes single', '        if attr in many:\n', '        if False:\n'),
    ("removal ignored", 'if value[1:] in vals:\n                    vals.remove(value[1:])', 'if False:\n                    pass'),
    ("human_by lost", 'd["human_by"] = r["by"]', "pass"),
    ('K1 off by one', 'if kind == "min_options" and len(at_choice["options"]) < n:', 'if kind == "min_options" and len(at_choice["options"]) < n - 1:'),
    ("stakes filter off", 'if d.get("stakes", "reversible") not in stakes:\n                continue', "if False:\n                continue"),
    ("explored ignores rows", 'return depths.get(o.get("depth", "named"), {}).get("counts_as_explored") == "yes"', "return True"),
    ('K3 off', 'if not d.get("why") or d["_last"]["why"] < d["_last"]["chose"]:', 'if False:'),
    ("K4 off", 'if o.get("verdict") == "saved" and not o.get("revisit_if"):', "if False:"),
    ("K5 off", 'and not o.get("evidence"):', "and False:"),
    ('K6 wrong way', 'if o["added"] > first_choice:', 'if o["added"] < first_choice:'),
    ('K7 off', 'if then.get("human_pick") != then.get("chose"):', 'if False:'),
    ("K8 off", "                    if k < n:\n                        flag(\"incident:\"", "                    if False:\n                        flag(\"incident:\""),
    ('K9 off', 'if (at - d["opened"]).total_seconds() > n * 3600:', 'if False:'),
    ("K10 off", "if d.get(a) and d[a] not in opts:", "if False:"),
    ("threshold hard-coded", 'n = int(c["n"]) if c["n"] else 0', "n = 2"),
    ('swap counts agreement', '"swap": bool(agent) and agent != d["human_pick"]', '"swap": bool(agent)'),
    ('ready ignores timing', 'prior = before(log, t, strict=True, many=many)["decisions"].get(d["id"], {"options": {}})', 'prior = fold(log, many)["decisions"].get(d["id"], {"options": {}})'),
    ("closed still waiting", 'and d.get("status") != "closed"]', "]"),
    ("page unescaped", '.replace("</", "<\\\\/")', ""),
    ("wide drops lists", '("; ".join(r.get(h, [])) if isinstance(r.get(h), list) else r.get(h, ""))', 'r.get(h, "")'),
    ("check exit ignores strict", 'or (getattr(args, "strict", False) and f["severity"] == "warn")', ""),
    # added after Codex's review (PR 184): history, dates, numbers, rule rows
    ("NaN minutes", "if not math.isfinite(x) or x < 0:", "if x < 0:"),
    ("seconds dropped", '"%Y-%m-%dT%H:%M:%SZ" if s.count(":") == 2 else "%Y-%m-%dT%H:%MZ")', '"%Y-%m-%dT%H:%M:%SZ" if False else "%Y-%m-%dT%H:%MZ")'),
    ("bad dates crash", "raise ValueError(\"time %r is not a real UTC date and time\" % s)", "return dt.datetime(2000, 1, 1)"),
    ("log rows unchecked", "    check_log(log)\n    trial = list(log)", "    trial = list(log)"),
    ("K1 uses today", 'at_choice = snap(first_choice)["decisions"][d["id"]] if first_choice else d', "at_choice = d"),
    ("K7 uses today", 'then = snap(d["_last"]["chose"])["decisions"][d["id"]]', "then = d"),
    ("K8 uses today", 'd = snap(i["at"])["decisions"].get(m.group(1))', "d = decisions.get(m.group(1))"),
    ("K8 skips unchosen", '                if d is None:\n                    d = {"id": m.group(1), "options": {}}', '                if d is None:\n                    continue'),
    ("ties count as before", "(ts(r[\"at\"]) < t if strict else ts(r[\"at\"]) <= t)", "ts(r[\"at\"]) <= t"),
    ("K5 back to verdicts", 'if explored(depths, o) and not o.get("evidence"):', 'if explored(depths, o) and o.get("verdict") in ("saved", "chosen", "data") and not o.get("evidence"):'),
    ("reconstructed known", 'if d.get("origin") == "reconstructed":\n        ready = None', 'if False:\n        ready = None'),
    ("rate counts uncompared", '"swap_rate": round(len(swaps) / len(compared), 2) if compared else None', '"swap_rate": round(len(swaps) / len(picked), 2) if picked else None'),
    ("duplicate checks pass", '        if c["id"] in ids:\n', '        if False:\n'),
    ("unknown kinds pass", '        if c["kind"] not in KINDS:\n', '        if False:\n'),
    ("duplicate attrs pass", '        if (r["on"], r["attr"]) in attrs:\n', '        if False:\n'),
    ("many hard-coded", 'return {a for (on, a), r in attrs.items() if r["many"] == "yes"}', 'return {"where", "evidence"}'),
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
