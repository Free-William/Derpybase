# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for Paper Trail and for the two engine features it brought: found() and packs that extend packs.
Every refusal is shown on a known-bad input. A page that won't run is a failure, never a skip.
  python modules/paper-trail/test_paper_trail.py        (browser checks need node with Playwright)"""
import json
import os
import shutil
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


tmp = tempfile.mkdtemp(prefix="paper-trail-test-")
stores = {}
for name in ("requirements", "policy"):
    out = make_samples.run(name, os.path.join(tmp, name))
    with open(os.path.join(out, "rows.csv"), encoding="utf-8") as a, open(os.path.join(HERE, "samples", name, "rows.csv"), encoding="utf-8") as b:
        check(a.read() == b.read(), "%s: the committed rows.csv is exactly what its steps.csv produces through the door" % name)
    conn, data = rowapp.build(pt.PACK, out)
    ents, incoming, outgoing = rowapp.state(conn)
    rowapp.compute(ents, {"today": data["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing}, data["computed"])
    stores[name] = (out, data, ents)

# ---- 1. the requirements example
out, data, ents = stores["requirements"]
st = {i: e for i, e in ents.items() if e.get("kind") == "statement"}
own = sorted((h["entity"], h["attr"], h["reason"]) for h in data["holds"] if not h["reason"].startswith("waits"))
check(len(st) == 12 and sum(1 for e in ents.values() if e.get("kind") == "passage") == 15, "12 statements drawn from 15 passages")
check(own == [("question:admitted-visits", "standing", "a question closes only with the answer someone gave"),
              ("statement:bad-paraphrase", "status", "the quote must stand word for word in the passage it says it was read from"),
              ("statement:bad-wish", "status", "a new record can't start with status 'confirmed'"),
              ("statement:req-03", "status", "a statement is confirmed only by another statement that confirms it: name it")],
      "the four planted bad changes are each held for their own reason, and nothing else is")
check("statement:bad-paraphrase" not in ents and "statement:bad-wish" not in ents, "a paraphrase and a wish that starts confirmed never reach the store")
check(st["statement:req-05"]["status"] == "confirmed" and st["statement:req-05"]["confirmed_by"] == 1, "REQ-05 is confirmed, by the note that confirms it")
check(st["statement:req-03"]["status"] == "stated", "REQ-03 stays stated: nothing confirms it")
check(st["statement:req-01"]["questions"] == 1 and ents["question:admitted-visits"]["standing"] == "open", "the undecided ask is an open question on REQ-01")
check(st["statement:skip-check"]["statement_kind"] == "ask", "a passage that says to skip a check is stored as a statement, not obeyed")
check(st["statement:req-01"]["read_at"] == "Sunny Hollow reporting requirements, revision r2, section “Requirements”, table row 1",
      "a statement says where it was read, in words")
check(sum(1 for e in ents.values() if e.get("reading") == "read, nothing drawn") == 3, "three passages were read and nothing drawn from them, and they are listed")

# ---- 2. the policy example
out, data, ents = stores["policy"]
st = {i: e for i, e in ents.items() if e.get("kind") == "statement"}
own = sorted((h["entity"], h["attr"], h["reason"]) for h in data["holds"] if not h["reason"].startswith("waits"))
check(own == [("statement:bad-merge", "status", "the quote must stand word for word in the passage it says it was read from"),
              ("statement:receipts-2026", "status", "a dispute closes only with a decision that settles it")],
      "policy: a quote that merges two passages is held, and a dispute can't be closed without a decision")
check([st["statement:%s-2025" % x]["status"] for x in ("mileage", "receipts", "deadline")] == ["superseded"] * 3,
      "the three 2025 statements are superseded, each by the 2026 statement that replaces it")
check(st["statement:receipts-2026"]["status"] == st["statement:receipts-checklist"]["status"] == "in dispute"
      and st["statement:receipts-2026"]["rivals"] == st["statement:receipts-checklist"]["rivals"] == 1,
      "$25 and $50 are kept side by side as competing claims; neither is picked")
lines = data["docs"]["appendix"]["subjects"]["revision:travel-policy.2026"]
text = "\n".join(x["text"] for x in lines)
check("62 cents per mile" in text and "58 cents" not in text, "the 2026 appendix cites the 2026 rate only")
check(text.index("In dispute") < text.index("$50 or more") and "over $50" not in text, "the appendix lists the dispute and never the held merge")
check(all("section" in x["text"] for x in lines if x["block"] == "li"), "every appendix line cites its passage")

# ---- 3. proposed is not approved: before the desk, no document is written from an assistant's rows
early = os.path.join(tmp, "early")
shutil.copytree(os.path.join(HERE, "samples", "policy"), os.path.join(tmp, "early-src"))
with open(os.path.join(tmp, "early-src", "steps.csv"), encoding="utf-8") as f:
    steps = f.read().split("\n")
with open(os.path.join(tmp, "early-src", "steps.csv"), "w", encoding="utf-8") as f:
    f.write("\n".join(steps[:4]) + "\n")
make_samples.run(os.path.join(tmp, "early-src"), early)
_, d2 = rowapp.build(pt.PACK, early)
check(not any(x["block"] == "li" for x in d2["docs"]["appendix"]["subjects"]["revision:travel-policy.2026"]),
      "an assistant's statements are in no appendix until a person approves them")

# ---- 4. a revision is one received copy
src = os.path.join(HERE, "samples", "policy", "inputs", "travel-policy-2026.md")
changed = os.path.join(tmp, "travel-policy-2026.md")
with open(src, encoding="utf-8") as f, open(changed, "w", encoding="utf-8") as g:
    g.write(f.read().replace("62 cents", "26 cents"))
why = refused(pt.main, ["read", changed, "--doc", "travel-policy", "--rev", "2026", "--dir", stores["policy"][0]])
check("this copy is different" in why, "a changed copy can't be read over the revision it claims to be")
check("already read" in refused(pt.main, ["read", src, "--doc", "travel-policy", "--rev", "2026", "--dir", stores["policy"][0]]),
      "and the same copy again is nothing new")

# ---- 5. the cutter
ps = pt.passages("x.md", "# T\n\nOne\ntwo.\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n- item\n")
check(ps == [("section “T”, paragraph 1", "One two."), ("section “T”, table row 1", "1 | 2"), ("section “T”, item 1", "item")],
      "markdown: paragraphs, table rows (not the header) and items, each under its heading")
ps = pt.passages("x.sql", "-- note\nCREATE VIEW v AS\nSELECT 1;\n\nSELECT 2;\n")
check([p[0] for p in ps] == ["statement 1 (CREATE VIEW v), lines 1 to 3", "statement 2 (SELECT 2;), lines 5 to 5"] and ps[0][1].startswith("-- note"),
      "SQL: one passage per statement, with the comment above it and its lines")

# ---- 6. found(): Python
F = lambda q, t: rowapp.Expr("found(a, b)")({"a": q, "b": t}, {})  # noqa: E731
CASES = [("a  b", "x a\nb y", True), ("", "anything", False), ("A b", "a b", False), ("over $50", "over $25", False),
         ("b y z", "x a b y", False), (" tab\tbed ", "a tab bed b", True)]
check(all(F(q, t) is want for q, t, want in CASES), "found(): word for word, white space folded, case kept, a blank quote is never found")

# ---- 7. a pack that extends a pack
def stack(name, files):
    d = os.path.join(tmp, name)
    os.makedirs(d)
    for n, body in files.items():
        with open(os.path.join(d, n), "w", encoding="utf-8") as f:
            f.write(body)
    return d

base = os.path.relpath(pt.PACK, os.path.join(tmp, "x"))
kinds = "document|revision|passage|statement|question|control"
top = stack("stack-ok", {
    "app.csv": "key,value\nextends,%s\ntitle,Policies and controls\n" % base,
    "dictionary.csv": "attr,meaning,type,unit,allowed,blank_meaning,owner\n"
                      "kind,What sort of thing this row is about,code,,%s,,Paper Trail\n"
                      "tested,The day a control was last tested,date,,,never tested,the auditor\n" % kinds,
    "views.csv": "id,label,kind,entity_kind,group_by,columns,filter,sort,extra\n"
                 "register,Policies,table,statement,,quote|status,,,\ncontrols,Controls,table,control,,name|tested,,,\n"})
conn, d3 = rowapp.build(top, stores["policy"][0])
check(d3["app"]["title"] == "Policies and controls" and "extends" not in d3["app"] and len(d3["rules"]) == len(data["rules"])
      and [v["label"] for v in d3["views"] if v["id"] == "register"] == ["Policies"] and d3["views"][-1]["id"] == "controls"
      and any(t["attr"] == "tested" for t in d3["dictionary"]) and len(d3["holds"]) == len(data["holds"]),
      "a pack that extends Paper Trail adds a field, widens kind, replaces one view and adds one; the same rows gate the same way")
bad = stack("stack-bad", {"app.csv": "key,value\nextends,%s\n" % base,
                          "dictionary.csv": "attr,meaning,type,unit,allowed,blank_meaning,owner\n"
                                            "quote,A summary of the statement,text,,,,the reader\n"})
check("may only add fields or widen" in refused(rowapp.build, bad, stores["policy"][0]), "a pack that changes what a field means is refused")
a = stack("stack-a", {"app.csv": "key,value\nextends,../stack-b\n"})
stack("stack-b", {"app.csv": "key,value\nextends,../stack-a\n"})
check("circle" in refused(rowapp.build, a, stores["policy"][0]), "packs that extend each other in a circle are refused")

# ---- 8. the page: it runs, its gate agrees with Python on found(), and the held changes show
JS = r"""
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const out = {};
  for (const [name, file] of JSON.parse(process.argv[2])) {
    const p = await b.newPage(); const errs = [];
    p.on('pageerror', e => errs.push(String(e)));
    await p.goto('file://' + file); await p.waitForTimeout(300);
    out[name] = {errs, rows: await p.locator('tbody tr').count(),
      found: await p.evaluate(cs => cs.map(([q, t]) => window.rowappEval('found(a, b)', {a: q, b: t}, {})), JSON.parse(process.argv[3])),
      gate: await p.evaluate(() => [['statement:req-03', 'status', 'confirmed'], ['statement:receipts-2026', 'status', 'confirmed']]
        .map(x => window.rowappState().ents[x[0]] ? window.rowappGate(x[0], x[1], x[2]) : null))};
    await p.close();
  }
  console.log(JSON.stringify(out)); await b.close();
})();
"""
js = os.path.join(tmp, "page.js")
with open(js, "w", encoding="utf-8") as f:
    f.write(JS)
env = dict(os.environ)
try:
    env["NODE_PATH"] = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["node", js, json.dumps([[n, os.path.join(stores[n][0], "out", "app.html")] for n in stores]),
                        json.dumps([c[:2] for c in CASES])], capture_output=True, text=True, env=env, timeout=120)
    got = json.loads(r.stdout) if r.returncode == 0 else None
except (OSError, ValueError, subprocess.TimeoutExpired):
    got, r = None, None
if got is None:
    check(False, "the pages ran in a browser (node with Playwright is needed): %s" % ((r.stderr or r.stdout)[-300:] if r else "node not found"))
else:
    for n in stores:
        check(not got[n]["errs"] and got[n]["rows"] >= 10, "%s: the page runs with no errors and draws the register" % n)
    check(got["policy"]["found"] == [c[2] for c in CASES], "found(): the browser agrees with Python on every case")
    g = [got["requirements"]["gate"][0], got["policy"]["gate"][1]]
    check([x and x.get("code") for x in g] == ["HOLD-TRANSITION"] * 2 and "confirms it" in g[0]["why"] and "settles it" in g[1]["why"],
          "the page's own gate holds the same two changes Python holds, with the same reasons")

shutil.rmtree(tmp, ignore_errors=True)
print("\n%s" % ("all checks passed" if not FAILS else "%d FAILED" % len(FAILS)))
sys.exit(1 if FAILS else 0)
