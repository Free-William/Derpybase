# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""What the tests of Paper Trail and of every pack stacked on it share: build a sample from its steps, list the holds
it earned in its own right, and open its page in a browser. A page that won't run is a failure, never a skip."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "samples"))
import paper_trail as pt  # noqa: E402
import make_samples  # noqa: E402
from paper_trail import rowapp  # noqa: E402

FAILS = []
TMP = tempfile.mkdtemp(prefix="paper-trail-test-")


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def refused(fn, *a):
    try:
        fn(*a)
    except (SystemExit, ValueError) as e:
        return str(e) or "refused"
    return ""


def built(sample, pack=None, name=None, commands=None):
    """Run a sample's steps through the door into a scratch folder; check the committed rows.csv is what they give.
    Returns (folder, data, entities with computed fields)."""
    pack = pack or pt.PACK
    name = name or os.path.basename(sample)
    out = make_samples.run(sample, os.path.join(TMP, name), pack, commands)
    with open(os.path.join(out, "rows.csv"), encoding="utf-8") as a, open(os.path.join(sample, "rows.csv"), encoding="utf-8") as b:
        check(a.read() == b.read(), "%s: the committed rows.csv is exactly what its steps.csv produces through the door" % name)
    conn, data = rowapp.build(pack, out)
    ents, incoming, outgoing = rowapp.state(conn)
    rowapp.compute(ents, {"today": data["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing}, data["computed"])
    return out, data, ents


def own_holds(data, prefix=""):
    """(entity, attr, reason) for every change held in its own right, not the rows waiting with one."""
    return sorted((h["entity"], h["attr"], h["reason"]) for h in data["holds"]
                  if not h["reason"].startswith("waits") and h["entity"].startswith(prefix))


JS = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const out = {};
  for (const [name, file, evals, gates] of JSON.parse(process.argv[2])) {
    const p = await b.newPage(); const errs = [];
    p.on('pageerror', e => errs.push(String(e)));
    await p.goto('file://' + file); await p.waitForTimeout(300);
    out[name] = {errs, rows: await p.locator('tbody tr, .card').count(),
      evals: await p.evaluate(cs => cs.map(([src, ent]) => window.rowappEval(src, ent, {})), evals),
      state: await p.evaluate(() => Object.fromEntries(Object.values(window.rowappState().ents).map(e => [e.id, Object.fromEntries(Object.entries(e).filter(([k, v]) => typeof v != 'object'))]))),
      gates: await p.evaluate(gs => gs.map(x => window.rowappGate(x[0], x[1], x[2])), gates)};
    await p.close();
  }
  console.log(JSON.stringify(out)); await b.close();
})();
"""


def pages(jobs):
    """jobs: [(name, folder, [(expression, entity), ...], [(entity, attr, value), ...])]. Returns {name: {errs, rows,
    evals, state, gates}} from the real page, or None (and a failed check) when no browser could be run."""
    js = os.path.join(TMP, "page.js")
    with open(js, "w", encoding="utf-8") as f:
        f.write(JS)
    env, r = dict(os.environ), None
    try:
        env["NODE_PATH"] = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        r = subprocess.run(["node", js, json.dumps([[n, os.path.join(d, "out", "app.html"), e, g] for n, d, e, g in jobs])],
                           capture_output=True, text=True, env=env, timeout=180)
        got = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        got = None
    if got is None:
        check(False, "the pages ran in a browser (node with Playwright is needed): %s" % ((r.stderr or r.stdout)[-300:] if r else "node not found"))
    return got


def done():
    import shutil
    shutil.rmtree(TMP, ignore_errors=True)
    print("\n%s" % ("all checks passed" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
