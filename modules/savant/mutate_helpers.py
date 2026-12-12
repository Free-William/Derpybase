# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks in the three helpers: each must fail test_helpers. Run: python mutate_helpers.py"""
import os
import shutil
import subprocess
import sys

M = [
 ("explain/faithful.py", '            if n is not None and n not in (nums[1] if c.endswith("%") else nums[0]):',
  '            if n is not None and n not in (nums[0] | nums[1]):'),
 ("explain/faithful.py", '                pcts.add("%.6g" % (float(n) * 100))', '                pass'),
 ("explain/faithful.py", '        elif kind in ("code", "name", "date"):\n            if c not in raw:',
  '        elif kind in ("code", "date"):\n            if c not in raw:'),
 ("explain/faithful.py", '        elif kind == "quoted" and c.lower() not in low:', '        elif False:'),
 ("explain/faithful.py", '        if "%.6g" % x not in conf:', '        if False:'),
 ("explain/faithful.py", '            elif have[attr] not in v.split("|"):', '            elif False:'),
 ("explain/faithful.py", '                if attr in UNSET_STRICT:', '                if False:'),
 ("explain/faithful.py", '    plain = QUOTED.sub(" ", text.lower())', '    plain = text.lower()'),
 ("explain/faithful.py", '        if m.lower() != "one":', '        if False:'),
 ("hunches/hunches.py", '            if p < self.th.get(fam, 0.5):', '            if p < 0.999:'),
 ("hunches/hunches.py", '            if p < self.th.get(fam, 0.5):', '            if p < 0.0:'),
 ("hunches/hunches.py", '"value": k, "origin": "hunches", "status": "proposed",', '"value": k, "origin": "hunches", "status": "approved",'),
 ("questions/questions.py", '        if pm < self.th_m:', '        if False:'),
 ("questions/questions.py", '        if flt and not set(toks(flt[2])) <= mcap:', '        if False:'),
 ("questions/questions.py", '        if pd >= self.th_d and (not flt or d != flt[0]):', '        if pd >= 0.5 and (not flt or d != flt[0]):'),
 ("fallback/serve.py", '    if spec["filter"]:\n        out["refusals"].append(', '    if False:\n        out["refusals"].append('),
 ("fallback/serve.py", '        tile["sort"] = "desc"', '        pass'),
 ("fallback/serve.py", '    if system.lower().startswith("explain"):', '    if False:'),
 ("fallback/bench.py", '        return (not tiles), ("answered a question the layer can\'t" if tiles else "")', '        return True, ""'),
 ("fallback/bench.py", '"measure" if f["kind"] == "measure" else "dimension"] + ([f["caption"]]', '"dimension"] + ([f["caption"]]'),
 ("fallback/bench.py", '        return False, "not a plan: tiles must be objects whose rows and vals are lists of field ids"', '        pass'),
 ("fallback/bench.py", '    bad = [x for t in tiles for x in (t.get("rows") or []) + (t.get("vals") or []) if x not in ids]', '    bad = []'),
 ("fallback/serve.py", '    if spec["by"] and (spec["measure"], spec["by"]) in (avoid or {}):', '    if False:'),
 ("fallback/bench.py", '          and (x["spec"]["measure"], x["spec"]["by"]) != avoid_pair]', '          ]'),
 ("fallback/bench.py", '    if sup["names"] != "1":\n        return "%s | %s" % (f["subject"], role)', '    if False:\n        return "%s | %s" % (f["subject"], role)'),
 ("fallback/serve.py", '        question = user.strip().split("\\n\\n")[0]', '        question = user'),
]
# a same-size edit within one second leaves a stale .pyc that looks fresh, so never write or read bytecode here
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
for root, dirs, _ in os.walk("."):
    for d in dirs:
        if d == "__pycache__":
            shutil.rmtree(os.path.join(root, d))
# a mutation run means nothing unless the unmutated code passes first (a missing NumPy once "caught" everything)
base = subprocess.run([sys.executable, "test_helpers.py"], capture_output=True, text=True, env=ENV)
if base.returncode != 0:
    print("BASELINE FAILS: fix the tests or the environment first, no mutations run")
    print((base.stdout + base.stderr)[-1500:])
    sys.exit(2)
caught = 0
for f, old, new in M:
    src = open(f).read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(f, f + ".bak")
    open(f, "w").write(src.replace(old, new))
    r = subprocess.run([sys.executable, "test_helpers.py"], capture_output=True, text=True, env=ENV)
    shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:70].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
