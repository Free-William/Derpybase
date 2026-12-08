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
    ('K1 off by one', 'if t.get("stakes", "reversible") in stakes and len(t["options"]) < n]', 'if t.get("stakes", "reversible") in stakes and len(t["options"]) < n - 1]'),
    ('stakes filter off', 'if t.get("stakes", "reversible") in stakes and n_explored(depths, t) < n]', 'if n_explored(depths, t) < n]'),
    ("explored ignores rows", 'return depths.get(o.get("depth", "named"), {}).get("counts_as_explored") == "yes"', "return True"),
    ('K3 off', 'if not d.get("why") or d["_last"]["why"] < d["_last"]["chose"]:', 'if False:'),
    ("K4 off", 'if o.get("verdict") == "saved" and not o.get("revisit_if"):', "if False:"),
    ("K5 off", 'and not o.get("evidence"):', "and False:"),
    ('K6 wrong way', 'if o["added_i"] > first_choice:', 'if o["added_i"] < first_choice:'),
    ('K7 off', '                    if not ps:\n                        flag(item, "chose %s with no human pick first" % then["chose"])', '                    if False:\n                        flag(item, "chose %s with no human pick first" % then["chose"])'),
    ('K8 off', 'if base.get("stakes", "reversible") in stakes and n_explored(depths, base) < n:', 'if False:'),
    ('K9 off', 'if (at - d["opened"]).total_seconds() > n * 3600:', 'if False:'),
    ("K10 off", "if d.get(a) and d[a] not in opts:", "if False:"),
    ("threshold hard-coded", 'n = int(c["n"]) if c["n"] else 0', "n = 2"),
    ('swap counts agreement', '"swap": bool(agent) and agent != then["human_pick"]', '"swap": bool(agent)'),
    ('ready ignores timing', 'prior = upto(log, i, strict=True, many=many)["decisions"][d["id"]]', 'prior = fold(log, many)["decisions"][d["id"]]'),
    ("closed still waiting", 'and d.get("status") != "closed"]', "]"),
    ("page unescaped", '.replace("</", "<\\\\/")', ""),
    ("wide drops lists", '("; ".join(r.get(h, [])) if isinstance(r.get(h), list) else r.get(h, ""))', 'r.get(h, "")'),
    ("check exit ignores strict", 'or (getattr(args, "strict", False) and f["severity"] == "warn")', ""),
    # added after Codex's review (PR 184): history, dates, numbers, rule rows
    ("NaN minutes", "if not math.isfinite(x) or x < 0:", "if x < 0:"),
    ("seconds dropped", '"%Y-%m-%dT%H:%M:%SZ" if s.count(":") == 2 else "%Y-%m-%dT%H:%MZ")', '"%Y-%m-%dT%H:%M:%SZ" if False else "%Y-%m-%dT%H:%MZ")'),
    ("bad dates crash", "raise ValueError(\"time %r is not a real UTC date and time\" % s)", "return dt.datetime(2000, 1, 1)"),
    ("log rows unchecked", "    check_log(log)\n    trial = list(log)", "    trial = list(log)"),
    ('K1 uses today', 'for ci, t in (at_each or [(None, d)])', 'for ci, t in [(None, d)]'),
    ('K7 uses today', 'then = snap(ci)["decisions"][d["id"]]', 'then = d'),
    ('K8 uses today', 'then = snap(li)["decisions"].get(m.group(1)) if m else None', 'then = fold(log, many)["decisions"].get(m.group(1)) if m else None'),
    ('ties count as before', 'return fold(log[:i] if strict else log[:i + 1], many)', 'return fold(log[:i + 1], many)'),
    ("K5 back to verdicts", 'if explored(depths, o) and not o.get("evidence"):', 'if explored(depths, o) and o.get("verdict") in ("saved", "chosen", "data") and not o.get("evidence"):'),
    ('reconstructed known', 'if then.get("origin") == "reconstructed":\n        ready = None', 'if False:\n        ready = None'),
    ("rate counts uncompared", '"swap_rate": round(len(swaps) / len(compared), 2) if compared else None', '"swap_rate": round(len(swaps) / len(picked), 2) if picked else None'),
    ("duplicate checks pass", '        if c["id"] in ids:\n', '        if False:\n'),
    ("unknown kinds pass", '        if c["kind"] not in KINDS:\n', '        if False:\n'),
    ("duplicate attrs pass", '        if (r["on"], r["attr"]) in attrs:\n', '        if False:\n'),
    ("many hard-coded", 'return {a for (on, a), r in attrs.items() if r["many"] == "yes"}', 'return {"where", "evidence"}'),
    # added after Codex's second review: order as the clock, stakes at each choice, human picks need receipts
    ('history by time', '    return fold(log[:i] if strict else log[:i + 1], many)', '    t = ts(log[i]["at"])\n    return fold([r for r in log if (ts(r["at"]) < t if strict else ts(r["at"]) <= t)], many)'),
    ('K6 by time', 'if o["added_i"] > first_choice:', 'if o["added"] > ts(log[first_choice]["at"]):'),
    ('stakes from today', 'if t.get("stakes", "reversible") in stakes and n_explored(depths, t) < n]', 'if d.get("stakes", "reversible") in stakes and n_explored(depths, t) < n]'),
    ('K7 only latest choice', 'for ci in d.get("_all", {}).get("chose", []):', 'for ci in d.get("_all", {}).get("chose", [])[-1:]:'),
    ('K7 stakes from today', '                    if then.get("stakes", "reversible") not in stakes:\n                        continue', '                    if d.get("stakes", "reversible") not in stakes:\n                        continue'),
    ('K7 any receipt', 'elif ps["strength"] < n or not ps["verifiable"]:', 'elif False:'),
    ('K7 unverified ok', 'elif ps["strength"] < n or not ps["verifiable"]:', 'elif ps["strength"] < n:'),
    ('K7 pick mismatch ok', 'elif then["human_pick"] != then["chose"]:', 'elif False:'),
    ('K8 only last link', 'for li in inc.get("_all", {}).get("decision", []):', 'for li in inc.get("_all", {}).get("decision", [])[-1:]:'),
    ('K8 stakes from today', 'if base.get("stakes", "reversible") in stakes and n_explored(depths, base) < n:', 'if decisions[then["id"]].get("stakes", "reversible") in stakes and n_explored(depths, base) < n:'),
    ('K8 ignores choice', 'base = snap(fc)["decisions"][then["id"]] if fc is not None else then', 'base = then'),
    ('origin from today', 'if then.get("origin") == "reconstructed":', 'if d.get("origin") == "reconstructed":'),
    ('pick needs no receipt', 'if not d.get("picked_by") or not d.get("pick_receipt"):', 'if False:'),
    ('anyone picks', 'if people.get(value, {}).get("kind") != "human":', 'if False:'),
    ('any receipt kind', 'if value.split(":", 1)[0] not in receipts or ":" not in value', 'if ":" not in value'),
    ('receipt strength ignored', 'return {"strength": int(r.get("strength", 0) or 0)', 'return {"strength": 9'),
    # added after Codex's third review: every choice, the choice in force, append-only
    ("K2 only first choice", 'at_each = [(ci, snap(ci)["decisions"][d["id"]]) for ci in d.get("_all", {}).get("chose", [])]', 'at_each = [(ci, snap(ci)["decisions"][d["id"]]) for ci in d.get("_all", {}).get("chose", [])[:1]]'),
    ("K8 first choice", 'fc = then.get("_last", {}).get("chose")', 'fc = then.get("_first", {}).get("chose")'),
    ("reorder allowed", '        if [a.get(h) for h in LOG_HEAD] != [b.get(h) for h in LOG_HEAD]:\n', '        if False:\n'),
    ("lost rows allowed", '    if len(new_log) < len(old_log):\n', '    if False:\n'),
    # added after Codex's confirm pass: seals pin the order where the base branch has no log
    ("seal digest ignores order", 'csv.writer(f, lineterminator="\\n").writerows([[r.get(h, "") for h in LOG_HEAD] for r in log[:n]])', 'csv.writer(f, lineterminator="\\n").writerows(sorted([[r.get(h, "") for h in LOG_HEAD] for r in log[:n]]))'),
    ("seals unchecked", '        if prefix_digest(log, k) != s["sha256"]:\n', '        if False:\n'),
    ("seals may shrink", '        if k < last:\n', '        if False:\n'),
    ("seal past the log", '        if k > len(log):\n', '        if False:\n'),
    ("append skips seals", '    check_seals(log, load_seals(rows))\n    gate(new_rows', '    gate(new_rows'),
    ("base seals ignored", '                if seals[:len(old)] != old:\n', '                if False:\n'),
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
