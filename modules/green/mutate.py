"""Deliberate breaks of green.py; the tests must catch every one.  python modules/green/mutate.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MUTANTS = [
    ("low<=mid<=high skipped", "if not (0 <= lo <= mid <= hi):", "if False:"),
    ("unknown source passes", "if x not in src:", "if False:"),
    ("clean ceiling ignored", 'if r["kind"] == "clean" and num(r["grid_g_per_kwh_high"]) > CLEAN_CEILING_G:', "if False:"),
    ("training gate ignored", 'if t.get("kind") == "train" and (not t.get("gate", "").strip() or t["gate"] not in gated):', "if False:"),
    ("cached input full price", "cached * share", "cached * 1"),
    ("carbon uses mid grid for all", "wh[i] / 1000 * g[i]", "wh[i] / 1000 * g[1]"),
    ("meter range collapsed", "(w * 0.8, w, w * 1.25)", "(w, w, w)"),
    ("local share counts premium", 'e["kind"] == "local") / n', 'e["kind"] != "clean") / n'),
    ("deferrable rule off", "if deferrable and est_wh >= HEAVY_WH:", "if False:"),
    ("train refused never", 'if not gate_ok:', "if False:"),
    ("window no wrap", "vals[(s + k) % len(vals)]", "vals[min(s + k, len(vals) - 1)]"),
    ("same family allowed", 'a.get("checker_family", "").strip().lower() == a.get("builder_family", "").strip().lower()', "False"),
    ("Will not required", 'a["checker"].strip().lower() != "will"', "False"),
    ("op ignored", 'if c["op"] == ">="', 'if True'),
    ("missing limit passes", 'if not s["limit"].strip():', "if False:"),
    ("extra field passes", "if None in r:", "if False:"),
    ("non-numbers pass", "if v and (num(v, -1) < 0):", "if False:"),
    ("blank gate id passes", 'if a.get("passed") == "1" and a.get("gate_id", "").strip()}', 'if a.get("passed") == "1"}'),
    ("gate ignores passed", 'if a.get("passed") == "1" and', "if"),
    ("training anywhere", '["kind"] != "clean":', '["kind"] == "nowhere":'),
    ("heavy boundary moved", "if deferrable and est_wh >= HEAVY_WH:", "if deferrable and est_wh > HEAVY_WH:"),
    ("window gaps allowed", "!= list(range(len(hs))):", "!= list(range(len(hs))) and False:"),
    ("G4 counts light jobs", 'and e["wh"][1] >= HEAVY_WH]', "]"),
    ("G6 hard-coded", "all(e[k][0] <= e[k][1] <= e[k][2]", "all(True"),
    ("G1 counts unmetered", 'm["method_known"] = sum(1 for e in ests if e["method"] != "unmetered") / n', 'm["method_known"] = 1.0'),
    ("replay out of order", "key=lambda i: (num(d[\"tasks\"][i][\"day\"]), i)", "key=lambda i: i"),
]


def main():
    src = open(os.path.join(HERE, "green.py"), encoding="utf-8").read()
    caught = 0
    for name, old, new in MUTANTS:
        assert src.count(old) >= 1, "mutant no longer applies: " + name
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("test_green.py", "page.html", "ledger.html"):
                shutil.copy(os.path.join(HERE, f), tmp)
            shutil.copytree(os.path.join(HERE, "rows"), os.path.join(tmp, "rows"))
            open(os.path.join(tmp, "green.py"), "w", encoding="utf-8").write(src.replace(old, new, 1))
            r = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_green"], cwd=tmp,
                               capture_output=True, text=True)
        ok = r.returncode != 0
        caught += ok
        print("%-30s %s" % (name, "caught" if ok else "MISSED"))
    print("%d/%d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
