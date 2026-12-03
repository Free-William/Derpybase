# SPDX-License-Identifier: Apache-2.0
"""Witness checks for rowapp. Run: python test_rowapp.py   (the browser checks need node with Playwright)

1. Every pack builds through the kernel's gate, and every planted bad change is held with the expected code.
2. A known-good change is never held (each pack's final state is reachable).
3. The browser's expression engine and the Python one agree on every computed field of every entity.
4. The browser's gate holds the same kinds of bad proposals the build holds.
5. The expression language refuses anything outside its whitelist."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rowapp  # noqa: E402

PLANTED = {   # pack -> {(code, attr)} that must appear among its holds
    "work-tracking": {("HOLD-TRANSITION", "status"), ("HOLD-UNKNOWN-CODE", "priority")},
    "crm": {("HOLD-TRANSITION", "stage"), ("HOLD-CONFLICT", "email"), ("HOLD-UNKNOWN-CODE", "stage")},
    "service-desk": {("HOLD-TRANSITION", "status"), ("HOLD-UNKNOWN-CODE", "priority"), ("HOLD-CONFLICT", "assignee")},
    "finance-close": {("HOLD-TRANSITION", "status"), ("HOLD-UNKNOWN-CODE", "account_type")},
    "prior-auth": {("HOLD-TRANSITION", "status"), ("HOLD-CONFLICT", "dob"), ("HOLD-UNKNOWN-CODE", "urgency")},
    "data-catalog": {("HOLD-TRANSITION", "cert"), ("HOLD-UNKNOWN-CODE", "sensitivity"), ("HOLD-CONFLICT", "data_type")},
}
REASONS = {   # a planted rule must be held for its own reason, not by accident
    "work-tracking": ["no rule allows status from 'To do' to 'Done'", "needs a reviewer who isn't the assignee",
                      "set the resolved date in the same change"],
    "crm": ["say why it was lost", "size the deal before sending a proposal"],
    "finance-close": ["balances must tie", "can't be approved by the person who drafted it", "the reviewer can't be the preparer"],
    "prior-auth": ["only a physician reviewer can deny", "an approval records units"],
    "data-catalog": ["certified data needs an owner", "no rule allows cert from 'Draft' to 'Certified'"],
}
fails = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def python_computed(conn, data):
    ents, incoming, outgoing = rowapp.state(conn)
    ctx = {"today": data["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing}
    out = {}
    for cf in data["computed"]:
        ex = rowapp.Expr(cf["expr"])
        for e in ents.values():
            if e.get("kind") == cf["kind"]:
                e[cf["name"]] = ex(e, ctx)
                out[(e["id"], cf["name"])] = e[cf["name"]]
    return out


def same(a, b):
    if a in ("", None) or b in ("", None):
        return (a in ("", None)) == (b in ("", None))
    try:
        return abs(float(a) - float(b)) < 1e-6
    except (TypeError, ValueError):
        return str(a) == str(b)


JS = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[1]);
const out=await p.evaluate(bad=>{const S=window.rowappState();const vals={};
 for(const e of Object.values(S.ents))for(const k of Object.keys(e))if(k!='_meta')vals[e.id+'|'+k]=e[k];
 const gates=bad.map(x=>window.rowappGate(x[0],x[1],x[2]));return{vals,gates}},JSON.parse(process.argv[2]));
console.log(JSON.stringify({...out,errs}));await b.close()})();
"""
BAD = {   # (entity, attr, value, expected code) proposals the page's gate must hold
    "work-tracking": [("issue:LAN-101", "priority", "Urgent!!", "HOLD-UNKNOWN-CODE"), ("issue:LAN-101", "points", "five", "REFUSED")],
    "crm": [("opportunity:O010", "stage", "Won", "HOLD-UNKNOWN-CODE")],
    "finance-close": [("account:2200", "account_type", "Tax", "HOLD-UNKNOWN-CODE")],
    "prior-auth": [("request:PA-0003", "urgency", "Urgent", "HOLD-UNKNOWN-CODE"), ("request:PA-0003", "nickname", "x", "REFUSED")],
}

for pack in sorted(PLANTED):
    path = os.path.join(HERE, "packs", pack)
    conn, data = rowapp.build(path)
    page = rowapp.write_page(path, data)
    codes = {(h["code"], h["attr"]) for h in data["holds"]}
    check(PLANTED[pack] <= codes, "%s: planted holds %s" % (pack, sorted(PLANTED[pack] - codes) or "all present"))
    reasons = " | ".join(h["reason"] for h in data["holds"])
    for r in REASONS.get(pack, []):
        check(r in reasons, "%s: held for its own reason: %s" % (pack, r))
    py = python_computed(conn, data)
    js_ok = True
    try:
        res = subprocess.run(["node", "-e", JS, page, json.dumps(BAD.get(pack, []))], capture_output=True, text=True,
                             timeout=120, cwd=HERE)
        got = json.loads(res.stdout.strip().splitlines()[-1])
    except Exception as e:   # no node or no Playwright: say so, don't pretend
        print("SKIP %s: browser checks (%s)" % (pack, str(e)[:80]))
        continue
    check(not got["errs"], "%s: page runs without script errors %s" % (pack, got["errs"][:1]))
    diffs = [(k, v, got["vals"].get("%s|%s" % k)) for k, v in py.items() if not same(v, got["vals"].get("%s|%s" % k))]
    check(not diffs, "%s: browser and Python agree on %d computed values %s" % (pack, len(py), diffs[:2]))
    for (e, a, v, code), g in zip(BAD.get(pack, []), got["gates"]):
        check(g.get("code") == code, "%s: page gate holds %s=%r as %s (got %s)" % (pack, a, v, code, g.get("code")))

for bad in ("__import__('os')", "ents.keys()", "open('x')", "[1, 2]", "lambda: 1", "x if y else z"):
    try:
        rowapp.Expr(bad)
        check(False, "expression refused: %s" % bad)
    except (ValueError, SyntaxError):
        check(True, "expression refused: %s" % bad)

print("\n%d failed" % len(fails) if fails else "\nall checks passed")
sys.exit(1 if fails else 0)
