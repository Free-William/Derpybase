# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks: each must fail test_savant. Run: python mutate.py"""
import os
import shutil
import subprocess
import sys

M = [
 ("savant.py", 'out.append({"subject": s, "attr": a, "value": v, "origin": "savant", "status": "proposed",',
  'out.append({"subject": s, "attr": a, "value": v, "origin": "savant", "status": "approved",'),
 ("savant.py", '            if lab in ("measure", "technical"):\n                continue', '            pass'),
 ("savant.py", '                if on == tn:\n                    continue\n                for ok in oc["unique_cols"]:\n                    lf =',
  '                for ok in oc["unique_cols"]:\n                    lf ='),
 ("savant.py", '            m.W[m.feat[r["feature"]], labels.index(r["label"])] = float(r["weight"])',
  '            m.W[m.feat[r["feature"]], labels.index(r["label"])] = float(r["weight"]) if r["weight"][0] in "-0123456789" else 0'),
 ("savant.py", '    rnd = np.random.default_rng(seed)', '    rnd = np.random.default_rng()'),
 ("savant.py", '        if s in DROPPABLE or len(s) <= 2 and not w:', '        if False:'),
 ("savant.py", '        if w is None or n < 2:\n            w = t', '        if w is None or n < 2:\n            w = ""'),
 ("features.py", '    while len(t) > 1 and t[0] in PREFIXES:', '    while t and t[0] in PREFIXES:'),
 ("features.py", '    s = re.sub(r"([a-z0-9])([A-Z])", r"\\1_\\2", name)', '    s = name'),
 ("features.py", '                return [word[:j]] + (segment(tail, known) if tail not in known else [tail])', '                return [word]'),
 ("bridge.py", '        if r.get("status") != "proposed" or r.get("origin") != "savant":', '        if False:'),
 ("bridge.py", '        if have.get("value") not in (None, ""):', '        if False:'),
 ("savant.py", '    pairs = [(a, b) for a, b in zip(vc, vp) if a not in (None, "") and b not in (None, "")]',
  '    pairs = list(zip(vc, vp))'),
 ("savant.py", '            rows = con.execute("select %s from %s limit %d"', '            rows = con.execute("select %s from %s order by random() limit %d"'),
 ("evaluate.py", '                    ok = p.get(attr) == a[attr]', '                    ok = attr in p'),
]
# a same-size edit within one second leaves a stale .pyc that looks fresh, so never write or read bytecode here
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
for root, dirs, _ in os.walk("."):
    for d in dirs:
        if d == "__pycache__":
            shutil.rmtree(os.path.join(root, d))
# a mutation run means nothing unless the unmutated code passes first (a missing NumPy once "caught" everything)
base = subprocess.run([sys.executable, "test_savant.py"], capture_output=True, text=True, env=ENV)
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
    r = subprocess.run([sys.executable, "test_savant.py"], capture_output=True, text=True, env=ENV)
    shutil.move(f + ".bak", f)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:70].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
