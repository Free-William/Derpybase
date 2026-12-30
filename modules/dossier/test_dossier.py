# SPDX-License-Identifier: Apache-2.0
"""Witness checks for the dossier module. Run: python test_dossier.py   (the browser checks need node with Playwright)

1. The invented person's rows build through the gate; each planted bad change is held for its own reason, and
   nothing else is held. A rebuild on a later day holds the same rows (rules about today() mean the batch's day).
2. Documents come from approved rows only: an AI's draft bullet, its reworded summary and the skill link it claimed
   count for nothing until approved, and count once they are.
3. A resume really is tailored: bullets are ordered by what that posting asks for, and two postings differ.
4. The one door: add, set and link save through the gate; a change that breaks a rule is reported and never stored;
   rows of the wrong shape are refused.
5. Top tier: an idea becomes a working starter app with exactly its parts.
6. Nothing in the page can reach a network.
7. In the browser: every view of the example and of a blank dossier draws without error, the browser's computed
   values match Python's, and a new application typed into the page passes or is held by the same rules."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dossier  # noqa: E402
from dossier import rowapp  # noqa: E402

SAMPLE = os.path.join(HERE, "sample")
fails = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def texts(data, doc, subject):
    return [x["text"] for x in data["docs"][doc]["subjects"][subject]]


# ---- 1. the gate
conn, data = rowapp.build(dossier.PACK, SAMPLE)
PLANTED = {("HOLD-CONFLICT", "role:coordinator", "end"): "sources disagree",
           ("HOLD-UNKNOWN-CODE", "application:saffron", "status"): "outside the declared domain",
           ("HOLD-TRANSITION", "application:pinecrest", "status"): "no rule allows status from 'Saved' to 'Interview'",
           ("HOLD-TRANSITION", "application:stonebridge", "status"): "record the offer's pay before accepting",
           ("HOLD-TRANSITION", "application:thistledown", "status"): "give it two weeks",
           ("HOLD-TRANSITION", "application:pinecrest", "status", 2): "record the date you applied"}
reasons = {}
for h in data["holds"]:
    reasons.setdefault((h["code"], h["entity"], h["attr"]), []).append(h["reason"])
for key, why in PLANTED.items():
    check(any(why in r for r in reasons.get(key[:3], [])), "held for its own reason: %s %s (%s)" % (key[1], key[2], why))
stray = [h for h in data["holds"] if (h["code"], h["entity"], h["attr"]) not in {k[:3] for k in PLANTED}
         and not h["reason"].startswith("waits with")]
check(not stray, "nothing held but the planted changes %s" % [(h["entity"], h["attr"]) for h in stray][:3])
ents, _, _ = rowapp.state(conn)
check(ents["role:coordinator"]["end"] == "2023-02-28", "two old files disagreeing about a date leave the date on record alone")
check(ents["application:stonebridge"]["status"] == "Accepted" and ents["application:stonebridge"]["pay"] == "77000",
      "the stale import neither accepted the offer early nor blanked its pay")
later = tempfile.mkdtemp()
shutil.copy(os.path.join(SAMPLE, "rows.csv"), later)
with open(os.path.join(later, "app.csv"), "w") as f:
    f.write("key,value\ntoday,2027-06-01\n")
_, d2 = rowapp.build(dossier.PACK, later)
check(sorted((h["source_row"], h["code"]) for h in d2["holds"]) == sorted((h["source_row"], h["code"]) for h in data["holds"]),
      "a rebuild months later holds exactly the same rows (the too-early 'No reply' included)")

# ---- 2. approved rows only
docs = json.dumps(data["docs"])
check("cross-functional" not in docs and "synergy" not in docs, "an AI's unapproved bullet and summary appear in no document")
check("making slow things faster" in " ".join(texts(data, "resume", "application:marlow")),
      "the resume keeps the approved summary the AI's draft displaced")
check("idea:ledger" not in data["docs"]["blueprint"]["subjects"], "an AI's unapproved idea gets no blueprint")
py = rowapp.compute(ents, dict(zip(("today", "ents", "incoming", "outgoing"), (data["today"], ents) + rowapp.state(conn)[1:])),
                    data["computed"])
check(py[("skill:powerbi", "evidence")] == 0, "a proposed link doesn't count as evidence of a skill")
check(py[("application:osprey", "match")] < 100, "so a posting that needs that skill isn't shown as fully matched")
mine = tempfile.mkdtemp()
os.rmdir(mine)
dossier.new(mine, example=True)
_, held = dossier.save(mine, dossier.proposed(dossier.build(mine)[1], "achievement:ai-oncall"), "approved by me")
c3, d3, _ = dossier.build(mine)
e3 = rowapp.state(c3)[0]
check("cross-functional" not in json.dumps(d3["docs"]["resume"]), "the role link is still proposed")
_, held = dossier.save(mine, dossier.proposed(d3, "edge:achievement:ai-oncall:at:role:analyst"), "approved by me")
c3, d3, _ = dossier.build(mine)
check(not held and "cross-functional" in json.dumps(d3["docs"]["resume"]), "the approved role link places the bullet")
check(dossier.proposed(d3, "edge:achievement:ai-oncall:shows:skill:powerbi"), "a link needs its own approval")
dossier.save(mine, dossier.proposed(d3, "edge:achievement:ai-oncall:shows:skill:powerbi"), "approved by me")
c3, d3, _ = dossier.build(mine)
e3 = rowapp.state(c3)[0]
check(rowapp.compute(e3, dict(zip(("today", "ents", "incoming", "outgoing"), (d3["today"], e3) + rowapp.state(c3)[1:])),
                     d3["computed"])[("skill:powerbi", "evidence")] == 1, "and its link now counts")

# ---- 3. tailoring
approved = rowapp.state(conn, approved=True)
shows = {e: {ed["to"] for ed in eds if ed["kind"] == "shows"} for e, eds in approved[2].items()}
bullet = {e["text"]: e["id"] for e in approved[0].values() if e.get("kind") == "achievement"}


def rank(app, text):
    want = {k: {ed["to"] for ed in approved[2][app] if ed["kind"] == k} for k in ("must", "nice")}
    return 2 * len(shows[bullet[text]] & want["must"]) + len(shows[bullet[text]] & want["nice"])


ordered = True
for app in data["docs"]["resume"]["subjects"]:
    run = []
    for x in data["docs"]["resume"]["subjects"][app] + [{"block": "h2", "text": ""}]:
        if x["block"] == "li" and x["text"] in bullet:
            run.append(rank(app, x["text"]))
        else:
            ordered = ordered and run == sorted(run, reverse=True)
            run = []
check(ordered, "under every job, bullets run from most to least relevant to that posting")
a, b = (texts(data, "resume", "application:" + x) for x in ("marlow", "brightwater"))
check(a != b and [x for x in a if x in bullet] != [x for x in b if x in bullet], "two postings get two different resumes")
gap = [x for s in data["docs"]["letter"]["subjects"].values() for x in s if "learning on the job" in x["text"]]
check(all(py[(x["src"], "evidence")] == 0 for x in gap), "a letter only admits a gap for a skill with no evidence")

# ---- 4. the one door
blank = os.path.join(tempfile.mkdtemp(), "d")
dossier.new(blank)
dossier.save(blank, [("application:acme", "kind", "application"), ("application:acme", "title", "Analyst"),
                     ("application:acme", "status", "Saved")])
_, held = dossier.save(blank, [("application:acme", "status", "Applied")])
check(len(held) == 1 and "record the date you applied" in held[0]["reason"], "applying without a date is held, with the reason")
check(rowapp.state(dossier.build(blank)[0])[0]["application:acme"]["status"] == "Saved", "and the held change never reached the store")
_, held = dossier.save(blank, [("application:acme", "status", "Applied"), ("application:acme", "applied_on", "2026-12-01")])
check(not held, "applying with its date passes")
dossier.save(blank, [("skill:sql", "kind", "skill"), ("skill:sql", "name", "SQL")] + dossier.link_facts("application:acme", "must", "skill:sql"))
check(rowapp.state(dossier.build(blank)[0])[2]["application:acme"][0]["to"] == "skill:sql", "a link is saved as rows")
for bad in ([("../../etc", "name", "x")], [("skill:x", "Bad Attr", "x")], []):
    try:
        dossier.save(blank, bad)
        check(False, "a row of the wrong shape is refused: %r" % (bad,))
    except ValueError:
        check(True, "a row of the wrong shape is refused: %r" % (bad[:1],))
before = open(os.path.join(blank, "rows.csv")).read()
for bad in ([("skill:sql", "nickname", "x")], [("application:acme", "applied_on", "next Tuesday")]):
    try:
        dossier.save(blank, bad)
        check(False, "the gate refuses %r" % (bad[0][1:],))
    except ValueError as e:
        check("nothing saved" in str(e) and open(os.path.join(blank, "rows.csv")).read() == before,
              "the gate refuses %r and the store file is untouched" % (bad[0][1:],))

# ---- 4b. found by the fresh reviews (3 December): each one now has a check
two = os.path.join(tempfile.mkdtemp(), "d")
dossier.new(two, example=True)
for n in (1, 2):
    dossier.save(two, [("person:me", "summary", "AI version %d" % n)], "AI helper (try %d)" % n, "inferred")
c2, dd2, _ = dossier.build(two)
check("making slow things faster" in " ".join(texts(dd2, "resume", "application:marlow")),
      "two AI suggestions in a row still leave the approved summary in every resume")
import threading  # noqa: E402
errs = []


def one(n):
    try:
        dossier.save(two, [("person:me", "location", "Place %d" % n)])
    except Exception as e:   # noqa: BLE001
        errs.append(e)


ts = [threading.Thread(target=one, args=(n,)) for n in range(4)]
[t.start() for t in ts]
[t.join() for t in ts]
saved = [r["value"] for r in dossier.read(two) if r["attr"] == "location" and r["value"].startswith("Place")]
check(not errs and sorted(saved) == ["Place %d" % n for n in range(4)], "four saves at once all land, none lost %s" % errs[:1])
check(not [f for f in os.listdir(two) if f.startswith(".save-") or f == ".saving"], "and they leave no scratch files behind")
before = open(os.path.join(two, "rows.csv")).read()
real = rowapp.write_page
rowapp.write_page = lambda *a, **k: (_ for _ in ()).throw(OSError("disk full"))
try:
    dossier.save(two, [("person:me", "name", "Yan")])
    check(False, "a failure that isn't the gate surfaces as an error")
except OSError:
    check(True, "a failure that isn't the gate surfaces as an error, not as saved")
finally:
    rowapp.write_page = real
check(open(os.path.join(two, "rows.csv")).read() == before, "and a failed save leaves rows.csv exactly as it was")
res = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import dossier, runpy; "
                      "dossier.rowapp.write_page = lambda *a, **k: 1/0; sys.argv = ['dossier.py', 'set', 'person:me', 'name=Yan', '--dir', %r]; "
                      "runpy.run_path(%r, run_name='__main__', init_globals=None)" % (HERE, two, os.path.join(HERE, "dossier.py"))],
                     capture_output=True, text=True)
check(res.returncode == 3 and "nothing was saved" in res.stderr and "Yan" not in open(os.path.join(two, "rows.csv")).read(),
      "the command line never reports a crash with the 'saved' exit codes")
ents2 = rowapp.state(c2)[0]
for t, v in (("f", True), ("g", 2.0)):
    ents2["skill:sql"][t] = v
ctx2 = dict(zip(("today", "ents", "incoming", "outgoing"), (dd2["today"], ents2) + rowapp.state(c2)[1:]))
check([rowapp.Expr(x)(ents2["application:marlow"], ctx2) for x in
       ("count_out('must', 'f', 'true')", "count_out('must', 'g', '2')", "count_out('must', 'g', 2)")] == [1, 1, 1],
      "count_out compares values the way the page shows them (True is 'true', 2.0 is '2')")
check(rowapp.Expr("month('2023-03-13')")({}, ctx2) == "Mar 2023" and rowapp.Expr("month('')")({}, ctx2) == "", "month() writes dates as people do")


def cli(*a, folder=blank):
    r = subprocess.run([sys.executable, os.path.join(HERE, "dossier.py"), *a, "--dir", folder], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


empty = os.path.join(tempfile.mkdtemp(), "d")
dossier.new(empty)
cli("add", "application", "title=Data analyst", "org=Acme", "status=Saved", folder=empty)
rc, out = cli("tailor", folder=empty)
check(rc == 2 and "mostly blank" in out and "set person:me name=" in out, "a blank dossier won't write a blank resume; it says what to add")
check(not os.path.exists(os.path.join(empty, "out", "documents")), "and writes no files")
rc, out = cli("tailor", folder=mine)
check(rc == 0 and len(os.listdir(os.path.join(mine, "out", "documents"))) == 2 * sum(
    1 for e in rowapp.state(dossier.build(mine)[0], approved=True)[0].values()
    if e.get("kind") == "application" and e.get("status") in ("Saved", "Applied", "Screen", "Interview", "Offer")),
      "tailor writes for open applications only")
rc, out = cli("set", "application:data-analyst", "status=Aplied", folder=empty)
check(rc == 1 and "Did you mean 'Applied'?" in out and "Choose one of" in out, "a mistyped status says what it probably meant")
rc, out = cli("set", "application:data-analyst", "applied_on=12/4/2026", folder=empty)
check(rc == 2 and "YYYY-MM-DD" in out, "a date written 12/4/2026 says how to write it")
rc, out = cli("set", "person:me", "colour=red", folder=empty)
check(rc == 2 and "isn't a field" in out and "Fields:" in out, "an unknown field lists the fields there are")
rc, out = cli("add", "widget", "name=x", folder=empty)
check(rc == 2 and "has no 'widget'" in out and "widget" not in open(os.path.join(empty, "rows.csv")).read(),
      "an unknown kind is refused before anything is written")
cli("add", "skill", "name=SQL", folder=empty)
rc, out = cli("add", "skill", "name=sql", folder=empty)
check(rc == 2 and "already have" in out, "adding the same skill twice is caught")
rc, out = cli("take", "/no/such/file.csv", folder=empty)
check(rc == 2 and "no file" in out, "taking a file that isn't there says so, without a traceback")

# ---- 5. top tier
page, parts = dossier.scaffold(mine, "idea:seed-desk")
made = os.path.dirname(os.path.dirname(page))
views = open(os.path.join(made, "views.csv")).read()
check(os.path.exists(os.path.join(made, "README.md")) and "Open it" in open(os.path.join(made, "README.md")).read(),
      "the starter app comes with a README saying what it is and what to do next")
check(sorted(parts) == ["dates", "history", "links", "states"] and all(k in views for k in ("board", "flow", "lanes", "tree")),
      "an idea's starter app has a view for each of its parts")
check(os.path.getsize(page) > 20000 and not rowapp.build(made)[1]["holds"], "and it builds through the gate with nothing held")
check(rowapp.state(dossier.build(mine)[0])[0]["idea:seed-desk"]["stage"] == "Sketched", "the idea moves from Spark to Sketched, by the rules")
try:
    dossier.scaffold(mine, "idea:ledger")
    check(False, "an idea that is still only an AI's proposal can't be scaffolded")
except ValueError:
    check(True, "an idea that is still only an AI's proposal can't be scaffolded")

# ---- 6. nothing can reach a network
shell = open(os.path.join(os.path.dirname(rowapp.__file__), "shell.html"), encoding="utf-8").read()
check(not any(x in shell for x in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "http://", "https://", "//cdn", "import(")),
      "the page has no way to send your rows anywhere")

# ---- 7. the browser
JS = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[1]);
const out=await p.evaluate(async()=>{const S=window.rowappState();const vals={};
 for(const e of Object.values(S.ents))for(const k of Object.keys(e))if(k!='_meta')vals[e.id+'|'+k]=e[k];
 const drawn={};for(const b of document.querySelectorAll('#nav button')){b.click();await new Promise(r=>setTimeout(r,30));drawn[b.dataset.v]=document.getElementById('main').innerText.length}
 const gates=[['application:new','status','Saved'],['application:new','status','Phone screen'],['application:new','pay','lots']].map(x=>window.rowappGate(...x));
 document.querySelector('#nav button[data-v=apps]').click();document.querySelector('[data-new]').click();
 const f=document.getElementById('nf');f.querySelector('input').value='Test analyst';f.requestSubmit();
 const id=window.rowappPending()[0].entity;const early=window.rowappPropose(id,'status','Applied');
 return{vals,drawn,gates,early,pending:window.rowappPending(),strips:document.querySelectorAll('.strip').length}});
console.log(JSON.stringify({...out,errs}));await b.close()})();
"""
if not (shutil.which("node") and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0):
    print("SKIP browser checks (node with Playwright not found)")
else:
    for name, folder in (("example", SAMPLE), ("blank", blank)):
        c, d = rowapp.build(dossier.PACK, folder)
        page = rowapp.write_page(dossier.PACK, d, os.path.join(tempfile.mkdtemp(), "out"))
        res = subprocess.run(["node", "-e", JS, page], capture_output=True, text=True, timeout=180)
        try:
            got = json.loads(res.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError):
            check(False, "%s: page did not run: %s" % (name, (res.stderr or "no output")[-300:]))
            continue
        check(not got["errs"], "%s: every view draws without a script error %s" % (name, got["errs"][:1]))
        check(all(n > 20 for n in got["drawn"].values()) and len(got["drawn"]) >= 19, "%s: all %d views show something" % (name, len(got["drawn"])))
        e = rowapp.state(c)[0]
        want = rowapp.compute(e, dict(zip(("today", "ents", "incoming", "outgoing"), (d["today"], e) + rowapp.state(c)[1:])), d["computed"])
        diffs = [(k, v, got["vals"].get("%s|%s" % k)) for k, v in want.items()
                 if str(v) != str(got["vals"].get("%s|%s" % k)) and not (
                     isinstance(v, (int, float)) and abs(v - float(got["vals"].get("%s|%s" % k) or 0)) < 1e-6)]
        check(not diffs, "%s: browser and Python agree on %d computed values %s" % (name, len(want), diffs[:2]))
        check([g.get("code") for g in got["gates"]] == [None, "HOLD-UNKNOWN-CODE", "REFUSED"], "%s: the page's gate knows the dictionary" % name)
        check({p["attr"] for p in got["pending"]} >= {"kind", "title", "status"} and got["pending"][0]["entity"] == "application:test-analyst",
              "%s: a new application typed into the page becomes rows waiting to be saved" % name)
        check(got["early"].get("code") == "HOLD-TRANSITION", "%s: and marking it applied without a date is held in the page too" % name)
    check(got["strips"] > 0, "table rows carry their own history strip")

print("\n%d failed" % len(fails) if fails else "\nall checks passed")
sys.exit(1 if fails else 0)
