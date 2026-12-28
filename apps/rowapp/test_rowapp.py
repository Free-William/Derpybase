# SPDX-License-Identifier: Apache-2.0
"""Witness checks for rowapp. Run: python test_rowapp.py   (the browser checks need node with Playwright)

1. Every pack builds through the kernel's gate, and every planted bad change is held with the expected code.
2. Nothing else is held: every hold is a planted one, or waits with one.
3. The browser's expression engine and the Python one agree on every computed field of every entity, and on a set
   of deliberately tricky expressions.
4. The browser's gate holds the same kinds of bad proposals the build holds, and agrees with the kernel on types.
5. The expression language refuses anything outside its whitelist.
6. Adversarial packs: a ruled change can't lean on a value the kernel holds; pack text can't inject script or
   break the page."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rowapp  # noqa: E402

PLANTED = {   # pack -> {(code, attr)} that must appear among its holds
    "work-tracking": {("HOLD-TRANSITION", "status"), ("HOLD-UNKNOWN-CODE", "priority")},
    "crm": {("HOLD-TRANSITION", "stage"), ("HOLD-CONFLICT", "email"), ("HOLD-UNKNOWN-CODE", "stage")},
    "service-desk": {("HOLD-TRANSITION", "status"), ("HOLD-UNKNOWN-CODE", "priority"), ("HOLD-CONFLICT", "assignee")},
    "finance-close": {("HOLD-TRANSITION", "status"), ("HOLD-UNKNOWN-CODE", "account_type")},
    "equipment-loans": {("HOLD-TRANSITION", "status"), ("HOLD-CONFLICT", "email"), ("HOLD-UNKNOWN-CODE", "loan_term")},
    "data-catalog": {("HOLD-TRANSITION", "cert"), ("HOLD-UNKNOWN-CODE", "sensitivity"), ("HOLD-CONFLICT", "data_type")},
}
REASONS = {   # a planted rule must be held for its own reason, not by accident
    "work-tracking": ["no rule allows status from 'To do' to 'Done'", "needs a reviewer who isn't the assignee",
                      "set the resolved date in the same change"],
    "crm": ["say why it was lost", "size the deal before sending a proposal"],
    "finance-close": ["balances must tie", "can't be approved by the person who drafted it", "the reviewer can't be the preparer"],
    "equipment-loans": ["items worth over 1000 need a desk lead", "a return records the day and the item's condition"],
    "data-catalog": ["certified data needs an owner", "no rule allows cert from 'Draft' to 'Certified'"],
}
fails = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def python_computed(conn, data):
    ents, incoming, outgoing = rowapp.state(conn)
    return rowapp.compute(ents, {"today": data["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing},
                          data["computed"])


def same(a, b):
    if a in ("", None) or b in ("", None):
        return (a in ("", None)) == (b in ("", None))
    try:
        return abs(float(a) - float(b)) < 1e-6
    except (TypeError, ValueError):
        return str(a) == str(b)


BROWSER = bool(shutil.which("node")) and subprocess.run(["node", "-e", "require('playwright')"], cwd=HERE,
                                                       capture_output=True).returncode == 0


def run_page(page, bad, exprs=()):
    """Open a built page in Chromium; return its computed values, gate verdicts, expression results and errors.
    A page that won't run is a failure, never a skip."""
    res = subprocess.run(["node", "-e", JS, page, json.dumps(bad), json.dumps(list(exprs))], capture_output=True,
                         text=True, timeout=120, cwd=HERE)
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return {"vals": {}, "gates": [], "exprs": [], "errs": ["page did not run: " + (res.stderr or "no output")[-200:]]}


JS = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[1]);
const out=await p.evaluate(([bad,exprs])=>{const S=window.rowappState();const vals={};
 for(const e of Object.values(S.ents))for(const k of Object.keys(e))if(k!='_meta')vals[e.id+'|'+k]=e[k];
 const gates=bad.map(x=>window.rowappGate(x[0],x[1],x[2]));
 const ex=exprs.map(x=>{try{return window.rowappEval(x,{id:'none'},S)}catch(err){return 'ERROR'}});
 return{vals,gates,exprs:ex,drawn:window.rowappDrawn(),marks:[...document.querySelectorAll('nav button')].map(b=>b.dataset.v).filter(v=>['_flow','_feed','_dict'].includes(v)).map(v=>{location.hash=v.slice(1);document.querySelector(`nav button[data-v="${v}"]`).click();return[v,document.querySelectorAll('#main svg').length]}),pwn:window.PWN===undefined?null:window.PWN}},[JSON.parse(process.argv[2]),JSON.parse(process.argv[3])]);
console.log(JSON.stringify({...out,errs}));await b.close()})();
"""
BAD = {   # (entity, attr, value, expected code) proposals the page's gate must hold
    "work-tracking": [("issue:LAN-101", "priority", "Urgent!!", "HOLD-UNKNOWN-CODE"), ("issue:LAN-101", "points", "five", "REFUSED"),
                      ("issue:LAN-101", "points", " 5", "REFUSED"), ("issue:LAN-101", "points", "--5", "REFUSED"), ("issue:LAN-101", "points", "\u00b2", "REFUSED"),
                      ("issue:LAN-101", "due", "2026-1-5", "REFUSED"), ("issue:LAN-101", "due", "2026-13-40", "REFUSED"),
                      ("issue:LAN-101", "title", "   ", "HOLD-BLANK"), ("issue:LAN-101", "status", "Backlog", "HOLD-TRANSITION")],
    "service-desk": [("ticket:INC-1001", "priority", "P0", "HOLD-UNKNOWN-CODE")],
    "data-catalog": [("dataset:raw_orders", "cert", "Certified", "HOLD-TRANSITION")],
    "crm": [("opportunity:O010", "stage", "Won", "HOLD-UNKNOWN-CODE")],
    "finance-close": [("account:2200", "account_type", "Tax", "HOLD-UNKNOWN-CODE")],
    "equipment-loans": [("loan:EL-0003", "loan_term", "Fortnight", "HOLD-UNKNOWN-CODE"), ("loan:EL-0003", "nickname", "x", "REFUSED")],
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
    stray = [h for h in data["holds"] if (h["code"], h["attr"]) not in PLANTED[pack]
             and not h["reason"].startswith("waits with")]
    check(not stray, "%s: nothing held but the planted changes %s" % (pack, [(h["code"], h["attr"]) for h in stray][:3]))
    py = python_computed(conn, data)
    if not BROWSER:   # a missing browser fails the run (audit3 AG-P1-14a); it used to print SKIP and exit 0
        check(False, "%s: browser checks need node with Playwright (not found)" % pack)
        continue
    got = run_page(page, BAD.get(pack, []))
    check(not got["errs"], "%s: page runs without script errors %s" % (pack, got["errs"][:1]))
    diffs = [(k, v, got["vals"].get("%s|%s" % k)) for k, v in py.items() if not same(v, got["vals"].get("%s|%s" % k))]
    check(not diffs, "%s: browser and Python agree on %d computed values %s" % (pack, len(py), diffs[:2]))
    for (e, a, v, code), g in zip(BAD.get(pack, []), got["gates"]):
        check(g.get("code") == code, "%s: page gate on %s=%r: expected %s, got %s" % (pack, a, v, code or "pass", g.get("code") or "pass"))
    # 3a. the drawn views: what "Rules, drawn" shows must be the store's own history, recounted here from the rows
    ruled = {r["attr"] for r in data["rules"]}
    hist, now = {}, {}
    for r in data["store"]:
        if r["attr"] in ruled and not r["entity"].startswith("edge:"):
            hist.setdefault((r["attr"], r["entity"]), []).append(r["value"])
            if r["superseded_at"] is None:
                now[(r["attr"], r["entity"])] = r["value"]
    want = {}
    for (a, _), vs in hist.items():
        for x, y in zip(vs, vs[1:]):
            if x != y:
                want[(a, x, y)] = want.get((a, x, y), 0) + 1
    drawn = {(w["attr"], f, t): n for w in got["drawn"] for f, t, n, _, _ in w["arcs"] if n}
    check(drawn == want, "%s: every change of a ruled field is drawn once on its rule (%d changes) %s"
          % (pack, sum(want.values()), sorted(set(drawn.items()) ^ set(want.items()))[:2]))
    check(all(ok for w in got["drawn"] for _, _, n, _, ok in w["arcs"] if n), "%s: no drawn change lacks a rule" % pack)
    held_drawn = sum(h for w in got["drawn"] for _, _, _, h, _ in w["arcs"]) + sum(w["stubs"] for w in got["drawn"])
    held_want = sum(1 for h in data["holds"] if h["attr"] in ruled)
    check(held_drawn == held_want, "%s: every held change of a ruled field is drawn (%d) got %d" % (pack, held_want, held_drawn))
    here = {(w["attr"], s): n for w in got["drawn"] for s, n in w["here"].items() if n}
    want_here = {}
    for (a, _), v in now.items():
        want_here[(a, v)] = want_here.get((a, v), 0) + 1
    check(here == want_here, "%s: the dots in each state match the store now %s" % (pack, sorted(set(here.items()) ^ set(want_here.items()))[:2]))
    check(all(n > 0 for _, n in got["marks"]) and len(got["marks"]) == 3, "%s: rules, changes and fields each draw charts %s" % (pack, got["marks"]))

# 3b. tricky expressions: the browser and Python must agree
TRICKY = ["1 < 3 < 2", "num('12abc')", "num('2026-01-05')", "num(' 7 ')", "concat(4 / 2)", "concat(True)",
          "days('2026-02-31', '2026-03-01')", "days('2026-02-28', '2026-03-01')", "1e3", "not 1 == 2 and 3 > 2",
          "-2 * 3 + 1", "10 / 0", "'' == 0", "coalesce('', 'x')", "hours('2026-11-02T09:15', '2026-11-03T10:45')"]
# 4b. the kernel's own type check, for the same values the page is asked about
for t, v, ok in (("integer", " 5", False), ("integer", "--5", False), ("integer", "\u00b2", False), ("date", "2026-1-5", False),
                 ("date", "2026-13-40", False), ("decimal", "1.", True), ("decimal", "-.5", True), ("decimal", ".-14", False)):
    check(rowapp.k._type_ok(t, v) == ok, "kernel type check: %s %r -> %s" % (t, v, ok))


def adversarial():
    tmp = tempfile.mkdtemp()
    crm = os.path.join(tmp, "crm")
    shutil.copytree(os.path.join(HERE, "packs", "crm"), crm, ignore=shutil.ignore_patterns("out"))
    with open(os.path.join(crm, "rows.csv"), "a", newline="") as f:
        f.write("90-adv,2026-11-28T09:00,opportunity:O010,stage,Closed Lost,rep A,observed,\n"
                "90-adv,2026-11-28T09:00,opportunity:O010,loss_reason,Bogus,rep A,observed,\n"
                "90-adv,2026-11-28T09:00,opportunity:O021,stage,Closed Won,rep B,observed,\n"
                "90-adv,2026-11-28T09:00,opportunity:O021,close_date,2026-11-28,source A,observed,\n"
                "90-adv,2026-11-28T09:00,opportunity:O021,close_date,2026-11-27,source B,observed,\n")
    conn, data = rowapp.build(crm)
    held = {(h["entity"], h["attr"]) for h in data["holds"] if h["batch"] == "90-adv"}
    check(("opportunity:O010", "stage") in held, "adversarial: a lost deal whose reason is held doesn't close")
    check(("opportunity:O021", "stage") in held, "adversarial: a won deal whose close dates conflict doesn't close")
    wt = os.path.join(tmp, "wt")
    shutil.copytree(os.path.join(HERE, "packs", "work-tracking"), wt, ignore=shutil.ignore_patterns("out"))
    v = open(os.path.join(wt, "views.csv")).read().replace("wip=In progress:4", "wip=In progress:<img src=x onerror=window.PWN=1>")
    open(os.path.join(wt, "views.csv"), "w").write(v)
    with open(os.path.join(wt, "rows.csv"), "a", newline="") as f:
        f.write('91-adv,2026-11-24T12:00,issue:LAN-101,title,"<!--<script>",import,observed,\n')
    _, d2 = rowapp.build(wt)
    page = rowapp.write_page(wt, d2)
    if BROWSER:
        got = run_page(page, [], ["1 + 1"])
        check(not got["errs"] and got["exprs"] == [2], "adversarial: a '<!--<script>' value doesn't stop the page %s" % got["errs"][:1])
        check(got.get("pwn") is None, "adversarial: pack text can't run script in the page")


def extensions():
    """Engine extensions folded in from the blend test: guard rules, (new) rules, param(), and rules that read
    computed fields of the state after the change. Python and the page's gate must agree."""
    tmp = tempfile.mkdtemp()
    wt = os.path.join(tmp, "wt")
    shutil.copytree(os.path.join(HERE, "packs", "work-tracking"), wt, ignore=shutil.ignore_patterns("out"))
    rules = open(os.path.join(wt, "rules.csv")).read().strip().splitlines()
    rules = [rules[0] + ",mode"] + [r + "," for r in rules[1:]] + [
        "status,(new),*,created != '' and created < '2026-11-20',,", "status,(new),To do,,,", "status,(new),Backlog,,,",
        "status,(new),In progress,age >= 1,new work can start in progress only after a day,",
        "status,To do,In progress,points <= param('max_points'),too big to start: split it first,guard"]
    open(os.path.join(wt, "rules.csv"), "w").write("\n".join(rules) + "\n")
    with open(os.path.join(wt, "app.csv"), "a") as f:
        f.write("max_points,5\n")
    rows = []
    for i, (st, pts, created) in {"T1": ("Done", 1, "2026-11-24"), "T2": ("To do", 8, "2026-11-24"),
                                  "T3": ("In progress", 2, "2026-11-22"), "T4": ("In progress", 2, "2026-11-24"),
                                  "T5": ("To do", 3, "2026-11-24")}.items():
        for a, v in (("kind", "issue"), ("title", "Ext " + i), ("status", st), ("points", pts), ("created", created),
                     ("assignee", "person:ana")):
            rows.append("92-ext,2026-11-24T10:00,issue:LAN-%s,%s,%s,test,observed," % (i, a, v))
    rows += ["93-ext,2026-11-24T11:00,issue:LAN-T2,status,In progress,test,observed,",
             "93-ext,2026-11-24T11:00,issue:LAN-T5,status,In progress,test,observed,"]
    # two batches: made without a status, then given one. The first status is still a start (Habitat 576, F1).
    for i in ("T6", "T7"):
        for a, v in (("kind", "issue"), ("title", "Ext " + i), ("points", 1), ("created", "2026-11-24"), ("assignee", "person:ana")):
            rows.append("92-ext,2026-11-24T10:00,issue:LAN-%s,%s,%s,test,observed," % (i, a, v))
    rows += ["93-ext,2026-11-24T11:00,issue:LAN-T6,status,Done,test,observed,",
             "93-ext,2026-11-24T11:00,issue:LAN-T7,status,To do,test,observed,"]
    with open(os.path.join(wt, "rows.csv"), "a", newline="") as f:
        f.write("\n".join(rows) + "\n")
    conn, data = rowapp.build(wt)
    held = {(h["entity"], h["attr"]): h["reason"] for h in data["holds"] if h["batch"] in ("92-ext", "93-ext")}
    check("can't start" in held.get(("issue:LAN-T1", "status"), ""), "extensions: a new record can't be born Done")
    check(("issue:LAN-T3", "status") not in held, "extensions: a (new) rule can read a computed field (age 2)")
    check(("issue:LAN-T4", "status") in held, "extensions: the same rule holds age 0")
    check(held.get(("issue:LAN-T2", "status")) == "too big to start: split it first",
          "extensions: a guard holds with its own message, reading param() from app.csv")
    check(("issue:LAN-T5", "status") not in held, "extensions: the guard passes a small story")
    check("can't start" in held.get(("issue:LAN-T6", "status"), ""), "extensions: a record made without a status can't be given Done as its first status")
    check(("issue:LAN-T7", "status") not in held, "extensions: positive control: its first status To do is a start the rules allow")
    if BROWSER:
        ents, incoming, outgoing = rowapp.state(conn)
        ctx = {"today": data["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing, "app": data["app"]}
        ex = ["abs(-3.5)", "param('max_points') + 1", "concat(me())"]
        got = run_page(rowapp.write_page(wt, data), [("issue:LAN-T2", "status", "In progress", "HOLD-TRANSITION"),
                                                     ("issue:LAN-NEW", "status", "Done", "HOLD-TRANSITION"),
                                                     ("issue:LAN-NEW", "status", "To do", None),
                                                     ("issue:LAN-T6", "status", "Done", "HOLD-TRANSITION"),
                                                     ("issue:LAN-T6", "status", "To do", None)], ex)
        check(not got["errs"], "extensions: page runs %s" % got["errs"][:1])
        g = got["gates"]
        check(g[0].get("why") == "too big to start: split it first", "extensions: page gate holds the guard with its message")
        check(g[1].get("code") == "HOLD-TRANSITION" and g[2].get("ok"), "extensions: page gate applies (new) rules")
        check(g[3].get("code") == "HOLD-TRANSITION" and g[4].get("ok"), "extensions: page gate treats a record's first status as a start too")
        for src, js in zip(ex, got["exprs"]):
            py = rowapp.Expr(src)({"id": "none"}, ctx)
            check(same(py, js), "extensions: expression parity %s -> python %r, browser %r" % (src, py, js))


def depth():
    """Synthetic sample depth: *.depth.csv files add fields and views beside the pack's own sample rows only. The app
    definition itself (the five pack files) stays as measured, and depth may add fields or widen allowed values,
    never change a field's meaning."""
    defs = ("app", "dictionary", "rules", "computed", "views")
    for pack in sorted(PLANTED):
        path = os.path.join(HERE, "packs", pack)
        has = [n for n in ("app", "dictionary", "computed", "views") if os.path.exists(os.path.join(path, n + ".depth.csv"))]
        _, data = rowapp.build(path)
        extra = rowapp.read_csv(os.path.join(path, "dictionary.depth.csv"), required=False)
        attrs = {d["attr"] for d in data["dictionary"]}
        check(has and all(d["attr"] in attrs for d in extra), "%s: the sample's depth fields reach the gate (%s)" % (pack, ", ".join(has)))
        check("synthetic depth" in data["app"].get("subtitle", ""), "%s: the page says its sample has synthetic depth" % pack)
        new = {d["attr"] for d in extra} - {d["attr"] for d in rowapp.read_csv(os.path.join(path, "dictionary.csv"))}
        tmp = tempfile.mkdtemp()   # someone's own rows: here, the sample without its depth-only fields
        with open(os.path.join(path, "rows.csv"), newline="") as f, open(os.path.join(tmp, "rows.csv"), "w", newline="") as g:
            g.writelines(line for i, line in enumerate(f) if i == 0 or line.split(",")[3] not in new)
        _, own = rowapp.build(path, tmp)
        check(not new & {d["attr"] for d in own["dictionary"]} and "synthetic depth" not in own["app"].get("subtitle", ""),
              "%s: someone's own rows get the app definition without the sample's depth" % pack)
    tmp = tempfile.mkdtemp()
    crm = os.path.join(tmp, "crm")
    shutil.copytree(os.path.join(HERE, "packs", "crm"), crm, ignore=shutil.ignore_patterns("out"))
    with open(os.path.join(crm, "dictionary.depth.csv"), "a") as f:
        f.write("amount,Expected contract value,decimal,EUR,,not sized yet,owner\n")
    try:
        rowapp.build(crm)
        check(False, "depth: a depth file can't change a field's meaning (unit USD -> EUR)")
    except SystemExit as e:
        check("depth may only add fields" in str(e), "depth: a depth file can't change a field's meaning (unit USD -> EUR)")


def blind_review():
    """Blind review run 2 (2026-12-12): findings 6, 7, 8 and 13 in the row-app engine."""
    import tempfile, shutil
    pack = os.path.join(HERE, "packs", "work-tracking")
    conn, data = rowapp.build(pack)
    ents = rowapp.state(conn)[0]
    issue = sorted(e for e in ents if ents[e].get("kind") == "issue")[0]
    terms = {d["attr"]: d for d in data["dictionary"]}
    target = next(a.strip() for a in terms["status"]["allowed"].split("|") if a.strip() != ents[issue]["status"])
    rules = [{"attr": "status", "from": "(new)", "to": "*", "requires": "", "mode": "", "message": ""},
             {"attr": "status", "from": "*", "to": target, "requires": "count_out('evidence') > 0", "mode": "", "message": ""}]
    def staged(origin):
        at = "2099-01-01T00:00Z"
        return [dict(source_row="s1", entity="edge:t1", attr="from", value=issue, source="ai", origin=origin, valid_from=None, learned_at=at),
                dict(source_row="s2", entity="edge:t1", attr="kind", value="evidence", source="ai", origin=origin, valid_from=None, learned_at=at),
                dict(source_row="s3", entity="edge:t1", attr="to", value="doc:x", source="ai", origin=origin, valid_from=None, learned_at=at),
                dict(source_row="s4", entity=issue, attr="status", value=target, source="crm", origin="observed", valid_from=None, learned_at=at)]
    _keep, held = rowapp.transition_gate(conn, staged("inferred"), rules, "2099-01-01", terms)
    check(any(r["source_row"] == "s4" for r, _w in held), "run 2.7: a proposed (inferred) link can't satisfy a rule in its own batch")
    _keep, held = rowapp.transition_gate(conn, staged("observed"), rules, "2099-01-01", terms)
    check(not any(r["source_row"] == "s4" for r, _w in held), "run 2.7, positive control: an approved link in the batch does")
    tmp = tempfile.mkdtemp()
    shutil.copytree(pack, os.path.join(tmp, "p"))
    with open(os.path.join(tmp, "p", "docs.csv"), "w", encoding="utf-8") as fh:
        fh.write("doc,label,subject_kind,id,under,block,kind,filter,rank,limit,text\n"
                 "d,D,issue,top,,h1,,,,,{title}\nd,D,issue,top,top,p,,,,,again\n")
    try:
        rowapp.build(os.path.join(tmp, "p"))
        check(False, "run 2.6: a cycle in docs.csv is refused")
    except SystemExit as e:
        check("under itself" in str(e) or "under" in str(e), "run 2.6: a cycle in docs.csv is refused, not recursed forever")
    with open(os.path.join(tmp, "p", "docs.csv"), "w", encoding="utf-8") as fh:
        fh.write("doc,label,subject_kind,id,under,block,kind,filter,rank,limit,text\n"
                 "d,D,issue,top,,img src=x onerror=alert(1),,,,,{title}\n")
    try:
        rowapp.build(os.path.join(tmp, "p"))
        check(False, "run 2.13: a docs.csv block that isn't a known tag is refused")
    except SystemExit as e:
        check("block" in str(e), "run 2.13: a docs.csv block that isn't a known tag is refused")
    shell = open(os.path.join(HERE, "shell.html"), encoding="utf-8").read()
    check("rows:PENDING" in shell and "},'*')" not in shell.split("rowapp-save", 1)[1][:400],
          "run 2.13: the page posts saved rows to its host's origin, not to '*'")


def hostile_hunt():
    """Hostile hunt (P37, 2026-12-13): GEMINI-HH-08 and BEAST-DEC13-01, each reproduced by a second model family."""
    k = rowapp.k
    def store():
        c = k.connect()
        k.stage(c, "d", [dict(source_row="t1", entity="term:name", attr="meaning", value="a name", source="s", origin="supplied"),
                         dict(source_row="t2", entity="term:name", attr="type", value="text", source="s", origin="supplied")])
        k.admit(c, "d", "2026-01-01T00:00Z")
        k.stage(c, "b1", [dict(source_row="1", entity="acct:1", attr="name", value="Oak", source="crm", origin="observed")])
        k.admit(c, "b1", "2026-01-02T00:00Z")
        k.stage(c, "b2", [dict(source_row="1", entity="acct:1", attr="name", value="Pine", source="ai", origin="inferred")])
        k.admit(c, "b2", "2026-01-03T00:00Z")
        return c
    name = lambda c, **kw: rowapp.state(c, approved=True, **kw)[0].get("acct:1", {}).get("name")
    c = store()
    check(name(c) == "Oak" and name(c, at="2026-01-03T00:00Z") == "Oak",
          "GEMINI-HH-08: approved=True holds at a past time too: Oak while Pine waits, now and on day 3")
    k.reject(c, "acct:1", "owner", "D-R", "2026-01-04T00:00Z")
    check(name(c) == "Oak" and [r[2] for r in k.values(c, True)] == ["Oak"],
          "BEAST-DEC13-01: rejecting Pine keeps Oak in the approved Rowapp view, as in the kernel")
    check(name(c, at="2026-01-03T00:00Z") == "Oak" and name(c, at="2026-01-02T00:00:30Z") == "Oak",
          "BEAST-DEC13-01: day 3 still reads Oak after the rejection (and a seconds time reads its minute)")
    c = store()
    k.approve(c, "acct:1", "owner", "D-A", "2026-01-04T00:00Z")
    check(name(c) == "Pine" and name(c, at="2026-01-03T00:00Z") == "Oak",
          "BEAST-DEC13-01, control: approving Pine shows Pine now and Oak on day 3")
    check(rowapp.state(c, at="2026-01-03T00:00Z")[0]["acct:1"]["name"] == "Pine",
          "control: without approved=True, day 3 shows the waiting proposal")


def audit3():
    """Antigravity audit 2026-12-26 (AG-P1-14a): held-only batches in the receipts, every write path through the gate,
    the save message pinned to its host's origin, and no silent pass without a browser."""
    import tempfile, shutil
    tmp = tempfile.mkdtemp()
    wt = os.path.join(tmp, "wt")
    shutil.copytree(os.path.join(HERE, "packs", "work-tracking"), wt, ignore=shutil.ignore_patterns("out"))
    with open(os.path.join(wt, "rows.csv"), "a", encoding="utf-8") as f:   # a batch whose only row a rule holds
        f.write("99-held-only,2026-11-30T09:00,issue:LAN-101,status,Backlog,standup 2026-11-30,observed,\n")
    conn, data = rowapp.build(wt)
    got = [b for b in data["batches"] if b["batch"] == "99-held-only"]
    check(got == [{"batch": "99-held-only", "learned_at": "2026-11-30T09:00Z", "admitted": 0, "held": 1}],
          "audit3: a batch the rules hold whole still shows in the page's receipts %s" % got)
    check(any(r["run"] == "run:99-held-only" for r in data["receipts"]), "audit3: ...and has its kernel receipt")
    shell = open(os.path.join(HERE, "shell.html"), encoding="utf-8").read()
    save = shell.split("type:'rowapp-save'", 1)[1].split("toast(", 1)[0]
    check("'*'" not in save and save.rstrip().endswith("HOST);"), "audit3: the save message goes to the pinned host origin only")
    check("e.origin!=='null'" in shell, "audit3: a host with no origin of its own is never trusted with saves")
    check(shell.count("PENDING.push(") == 1 and "function stage(" in shell,
          "audit3: one place adds rows to the pending batch, and it runs the gate (new item, propose, approve, link)")
    if not BROWSER:
        check(False, "audit3: the browser checks need node with Playwright (npm install playwright; npx playwright"
                     " install chromium); a missing browser is a failure, not a pass")
        shutil.rmtree(tmp)
        return
    page = rowapp.write_page(wt, data)
    js = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[1]);
const out=await p.evaluate(()=>{const n0=window.rowappPending().length;
 const held=window.rowappStage([{entity:'issue:LAN-101',attr:'status',value:'Backlog'}],'t1');
 const badName=window.rowappStage([{entity:'edge:x​',attr:'from',value:'issue:LAN-101'}],'t2');
 const badLink=window.rowappStage([{entity:'edge:ok',attr:'from',value:' issue:LAN-101'}],'t3');
 const n1=window.rowappPending().length;
 const good=window.rowappStage([{entity:'edge:ok',attr:'from',value:'issue:LAN-101'},{entity:'edge:ok',attr:'kind',value:'blocks'},
   {entity:'edge:ok',attr:'to',value:'issue:LAN-102'},{entity:'edge:ok',attr:'rule',value:'set on this page'}],'t4');
 return{n0,n1,n2:window.rowappPending().length,held,badName,badLink,good,name:[window.rowappGate('issue:LAN-101','kind','issue')]}});
console.log(JSON.stringify({...out,errs}));await b.close()})();
"""
    res = subprocess.run(["node", "-e", js, page], capture_output=True, text=True, timeout=120, cwd=HERE)
    try:
        out = json.loads(res.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        out = {"errs": ["page did not run: " + (res.stderr or "no output")[-300:]]}
    check(not out.get("errs"), "audit3: page runs %s" % out.get("errs", [])[:1])
    check(out.get("held") == [["status", "HOLD-TRANSITION"]] and out.get("badName") == [["from", "REFUSED"]]
          and out.get("badLink") == [["from", "REFUSED"]] and out.get("n1") == out.get("n0"),
          "audit3: a held value, an invisible character in a link ID and a padded link end stage nothing %s" % out)
    check(out.get("good") == [] and out.get("n2") == out.get("n0", 0) + 4, "audit3: positive control: a clean link stages its 4 rows")
    shutil.rmtree(tmp)


hostile_hunt()


blind_review()


depth()

extensions()

adversarial()
audit3()
if BROWSER:
    conn, data = rowapp.build(os.path.join(HERE, "packs", "work-tracking"))
    ents, incoming, outgoing = rowapp.state(conn)
    ctx = {"today": data["today"], "ents": ents, "incoming": incoming, "outgoing": outgoing}
    got = run_page(rowapp.write_page(os.path.join(HERE, "packs", "work-tracking"), data), [], TRICKY)
    for src, js in zip(TRICKY, got["exprs"]):
        py = rowapp.Expr(src)({"id": "none"}, ctx)
        check(same(py, js) and type(py) is not bool or py == js, "expression parity: %s -> python %r, browser %r" % (src, py, js))

for bad in ("__import__('os')", "ents.keys()", "open('x')", "[1, 2]", "lambda: 1", "x if y else z"):
    try:
        rowapp.Expr(bad)
        check(False, "expression refused: %s" % bad)
    except (ValueError, SyntaxError):
        check(True, "expression refused: %s" % bad)

print("\n%d failed" % len(fails) if fails else "\nall checks passed")
sys.exit(1 if fails else 0)
