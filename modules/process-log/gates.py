#!/usr/bin/env python3
"""Gates: a before-you-begin and a before-you-finish check, pulled from rows, so the middle of the work carries
only a small card.

Will (2026-12-19): a "consult this and have you done everything" step run right before finalizing, and another
before starting, can hold the whole validation workflow (trees included) without crowding working memory; the
process in the middle just does its job.

The rows (all in rows/):
  gates.csv       an item for one gate (begin, step or finish; step items ride on the carry card and are checked
                  after each step): when (situations), kind (look, run, tree, ask),
                  the item in plain words, its check, whether a failed run blocks, why it exists, and the trial
                  that showed it doesn't make work worse (or pending:<round>); slower is fine, worse is not
  consult.csv     each playbook rule's phase: carry (held during the work), begin, finish, or several
  situations.csv  cue words for a task description and path patterns for changed files

  python gates.py begin  [--task "..."] [--for ux] [--run]   the begin gate: catch-up, reading, trees, rules to
                                                             settle before starting, then the carry card
  python gates.py carry  [--task "..."] [--for ux]           only the carry card: what to hold in the middle
  python gates.py finish [--task "..."] [--for ux] [--run]   the finish gate: validation items, finish-phase rules
                                                             and their checks; --run runs the run: checks and
                                                             records a receipt; exit 1 if a blocking one fails
  python gates.py status                                     exit 0 if nothing changed or the current state has a
                                                             finish receipt, else 1
  python gates.py hook start|stop                            for agent hooks (Claude Code SessionStart/Stop):
                                                             start prints the begin gate; stop blocks once
                                                             (exit 2) while changed work has no finish receipt
  python gates.py anyone                                     the two short checklists any agent can use (no repo
                                                             needed), as GET-DERPY step 1 shows them: a trial condition
  python gates.py packet [--task "..."] [--team]             three pasteable sections for a single-chat trial
                                                             (BEGIN before the task, CORE to carry, FINISH as the last
                                                             step); --team uses the team rows for the task instead
  python gates.py measure TASKS.txt                          characters carried mid-work, today's brief vs gates

Situations come from the task words, --for, and the files changed on this branch, so a hook with no task still
gets the right gates. Receipts are rows in the clone's .git/derpy-gates.csv, never committed. Stdlib only.
Set DERPY_GATES=off to silence the hooks.
"""
import argparse
import csv
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process as pl  # noqa: E402

ROWS = pl.ROWS
REPO = pl.REPO
RECEIPT_HEAD = ["at", "gate", "state", "situations", "item", "result", "task"]


def gate_rows():
    return pl.read_csv(os.path.join(ROWS, "gates.csv"))


def git(*args, cwd=REPO):
    try:
        r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, timeout=30)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def changed_files(cwd=REPO):
    """Files this branch changed against master (committed, staged, unstaged or untracked)."""
    base = ""
    for ref in ("origin/master", "master", "origin/main", "main"):
        base = git("merge-base", "HEAD", ref, cwd=cwd).strip()
        if base:
            break
    files = set(git("diff", "--name-only", base or "HEAD", cwd=cwd).split())
    files |= set(git("ls-files", "--others", "--exclude-standard", cwd=cwd).split())
    return sorted(f for f in files if f)


def path_situations(files, tree):
    hits = []
    for sid, s in tree.items():
        pats = [p for p in s.get("paths", "").split("|") if p]
        if any(fnmatch.fnmatch(f, p) or fnmatch.fnmatch(os.path.basename(f), p) for f in files for p in pats):
            hits.append(sid)
    beaten = {o for h in hits for o in tree[h].get("instead_of", "").split("|") if o}
    return [h for h in hits if h not in beaten]


def live_situations(for_ids=(), task="", files=(), tree=None):
    tree = tree if tree is not None else pl.situations()
    picked = [s for s in for_ids if s] + pl.match_task(task, tree) + path_situations(files, tree)
    strange = [s for s in picked if s not in tree]
    if strange:
        raise ValueError("unknown situations: %s (known: %s)" % (", ".join(strange), ", ".join(tree)))
    live = []
    for s in picked:
        for a in pl.lineage(s, tree):
            if a not in live:
                live.append(a)
    return live or ["any"]


def plan(gate, live, grows=None, crows=None, rule_text=None):
    """{items, rules, checks} for one gate (begin, carry or finish) and the live situations."""
    grows = grows if grows is not None else gate_rows()
    crows = crows if crows is not None else pl.consult_rows()
    rule_text = rule_text if rule_text is not None else pl.rules()
    live = set(live) | {"any"}
    # Step rows ride on the carry card: the one check done in the middle, after each step, before the next.
    want = ("carry", "step") if gate == "carry" else (gate,)
    items = [g for g in grows if g["gate"] in want and set(g["when"].split("|")) & live]
    rules, checks = [], []
    for c in crows:
        phases = set(c.get("phase", "carry").split("|"))
        if gate not in phases:
            continue
        if c["tier"] == "spine" or set(c["when"].split("|")) & live:
            rules.append(c["rule"])
            if c["check"] and gate != "carry":
                checks.append((c["rule"], c["check"]))
    for g in items:
        if g["check"]:
            checks.append((g["id"], g["check"]))
    seen, uniq = set(), []
    for rid, chk in checks:  # one run of each command, credited to the first row that named it
        if chk not in seen:
            seen.add(chk)
            uniq.append((rid, chk))
    spine = [c["rule"] for c in crows if c["tier"] == "spine"]
    return {"gate": gate, "situations": [s for s in live if s != "any"], "items": items, "rules": rules, "spine": spine,
            "checks": uniq, "text": {r: rule_text.get(r, {}) for r in rules}}


def render(p, short_rules=False):
    head = {"begin": "Begin gate: settle these before you start",
            "carry": "Carry card: hold only this while you work",
            "finish": "Finish gate: check all of this before you call it done"}[p["gate"]]
    out = ["# %s (%s)" % (head, ", ".join(sorted(p["situations"])) or "any"), ""]
    if p["gate"] != "carry":
        out += ["Apply an item only where it fits this task; skip the rest with a few words why (\"n/a: no code "
                "touched\"). A short post or a yes/no answer needs a glance, not a tree.", ""]
    if p["items"]:
        for g in p["items"]:
            out.append("- [%s %s%s] %s" % (g["id"], g["kind"], ", blocks" if g["blocks"] == "yes" else "", g["item"]))
        out.append("")
    if p["rules"]:
        out.append("Rules for this gate:" if p["gate"] != "carry" else "Rules:")
        for rid in p["rules"]:
            t = p["text"][rid]
            spine = p["gate"] == "carry" and rid in p.get("spine", ())
            how = "" if short_rules or spine else (" " + t.get("how", "")).rstrip()
            out.append("- %s %s%s" % (rid, t.get("rule", ""), how))
        out.append("")
    if p["checks"]:
        out.append("Checks (run: a tool this gate runs with --run; ask: an agent from another family):")
        out += ["- %s %s" % (rid, chk) for rid, chk in p["checks"]]
        out.append("")
    if p["gate"] != "carry":
        out.append("Consulted: %s gate(%s) -> %s" % (p["gate"], ", ".join(sorted(p["situations"])) or "any",
                                                   ", ".join([g["id"] for g in p["items"]] + p["rules"]) or "nothing"))
    return "\n".join(out).rstrip() + "\n"


def test_commands(files):
    """run:tests -> the unittest files of every module or folder the change touched."""
    cmds, dirs = [], []
    for f in files:
        d = os.path.dirname(f)
        while d and d not in dirs:
            if any(n.startswith("test_") and n.endswith(".py") for n in _ls(os.path.join(REPO, d))):
                dirs.append(d)
                break
            d = os.path.dirname(d)
    for d in dirs:
        for n in sorted(_ls(os.path.join(REPO, d))):
            if n.startswith("test_") and n.endswith(".py"):
                cmds.append(test_command("%s/%s" % (d, n)))
    return cmds


def test_style(path):
    """unittest (has a TestCase); script (checks in a __main__ block or at top level, ending in sys.exit, so the
    exit code says pass or fail); or none (nothing would run)."""
    try:
        with open(os.path.join(REPO, path), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return "none"
    if re.search(r"\bunittest\b", text) and "TestCase" in text:
        return "unittest"
    if re.search(r"""__name__\s*==\s*["']__main__["']""", text) or re.search(r"^sys\.exit\(", text, re.M):
        return "script"
    return "none"


def test_command(path):
    # A script-style check under `python -m unittest` collects zero tests and, before Python 3.12, still exits 0:
    # the box agents found test_m38 and test_metal passing that way without running a single check.
    return {"unittest": "python -m unittest %s", "script": "python %s"}.get(test_style(path), "none %s") % path


def _ls(d):
    try:
        return os.listdir(d)
    except OSError:
        return []


ZERO_TESTS = re.compile(r"^Ran 0 tests\b|^NO TESTS RAN", re.M)


def run_check(chk, files):
    """('ok'|'fail'|'ask', detail) for one check. ask: checks are listed for the agent, never faked."""
    if chk.startswith("ask:"):
        return "ask", chk[4:]
    cmds = test_commands(files) if chk == "run:tests" else [chk[4:]]
    if not cmds:
        return "ok", "no tests near the changed files"
    for cmd in cmds:
        if cmd.startswith("none "):
            return "fail", "%s has no TestCase and no __main__ block, so it runs nothing" % cmd[5:]
        parts = cmd.split()
        if parts and parts[0] == "python":
            parts[0] = sys.executable
        try:
            r = subprocess.run(parts, cwd=REPO, capture_output=True, text=True, timeout=600)
        except (OSError, subprocess.SubprocessError) as e:
            return "fail", "%s: %s" % (cmd, e)
        if " -m unittest" in " " + cmd and ZERO_TESTS.search(r.stdout + r.stderr):
            return "fail", "%s collected zero tests: a suite that runs nothing is not a pass" % cmd
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
            return "fail", "%s -> %s" % (cmd, " / ".join(tail))
    return "ok", "; ".join(cmds)


def state(cwd=REPO):
    """A fingerprint of the work as it stands: HEAD plus every uncommitted change."""
    h = hashlib.sha256()
    for part in (git("rev-parse", "HEAD", cwd=cwd), git("diff", "HEAD", cwd=cwd),
                 git("ls-files", "--others", "--exclude-standard", cwd=cwd)):
        h.update(part.encode("utf-8", "replace"))
    return h.hexdigest()[:16]


def receipts_path(cwd=REPO):
    gd = git("rev-parse", "--absolute-git-dir", cwd=cwd).strip()
    return os.path.join(gd, "derpy-gates.csv") if gd else os.path.join(os.path.expanduser("~"), ".derpybase",
                                                                         "gates.csv")


def record(rows, path=None):
    path = path or receipts_path()
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, RECEIPT_HEAD, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def has_receipt(st, path=None):
    path = path or receipts_path()
    if not os.path.exists(path):
        return False
    return any(r["gate"] == "finish" and r["state"] == st and r["item"] == "gate" and r["result"] == "pass"
               for r in pl.read_csv(path))


def run_gate(gate, task="", for_ids=(), do_run=False, out=sys.stdout):
    # Nothing is touched yet at the start of a task, so a task in words decides the begin gate alone; an old
    # branch's diff would drag in situations the task doesn't have (round 3 of the A/B caught exactly that).
    files = changed_files() if (gate == "finish" or not task.strip()) else []
    live = live_situations(for_ids, task, files)
    p = plan(gate, live)
    out.write(render(p))
    if gate == "begin":
        out.write("\n" + render(plan("carry", live)))
    if not do_run:
        return 0
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    blocking = {g["id"] for g in p["items"] if g["blocks"] == "yes"}
    rows, failed = [], []
    out.write("\nRunning checks:\n")
    for rid, chk in p["checks"]:
        res, detail = run_check(chk, files)
        out.write("- %-4s %s %s  %s\n" % (res, rid, chk, detail))
        rows.append({"item": rid, "result": res, "detail": detail})
        if res == "fail" and (rid in blocking or rid.startswith(("U", "P"))):
            failed.append(rid)
    st = state()
    sits = "|".join(sorted(p["situations"])) or "any"
    receipts = [{"at": now, "gate": gate, "state": st, "situations": sits, "item": r["item"], "result": r["result"],
                 "task": task[:200]} for r in rows]
    receipts.append({"at": now, "gate": gate, "state": st, "situations": sits, "item": "gate",
                     "result": "fail" if failed else "pass", "task": task[:200]})
    record(receipts)
    if failed:
        out.write("\n%s gate held: %s failed. Fix the cause and run it again.\n" % (gate, ", ".join(failed)))
        return 1
    if gate == "finish":
        out.write("\nFinish gate passed its run checks (receipt %s). The look, tree and ask items above are yours "
                  "to answer in your reply.\n" % st)
    return 0


def hook(which, stdin_text=""):
    if os.environ.get("DERPY_GATES", "").lower() in ("off", "0", "no"):
        return 0
    if which == "start":
        files = changed_files()
        live = live_situations((), "", files)
        sys.stdout.write(render(plan("begin", live), short_rules=True))
        sys.stdout.write("\n" + render(plan("carry", live), short_rules=True))
        sys.stdout.write("\nWhen you have the task in words, run: python modules/process-log/gates.py begin "
                         "--task \"<task>\". Before you call it done: gates.py finish --task \"<task>\" --run.\n")
        return 0
    try:
        data = json.loads(stdin_text) if stdin_text.strip() else {}
    except ValueError:
        data = {}
    if data.get("stop_hook_active"):
        return 0  # we already held this stop once; never loop
    if not changed_files() or has_receipt(state()):
        return 0
    sys.stderr.write("Before you finish: this branch has changes with no finish-gate receipt. Run "
                     "`python modules/process-log/gates.py finish --task \"<what you did>\" --run`, fix anything it "
                     "holds, and answer its look/tree/ask items in your reply. (Silence with DERPY_GATES=off.)\n")
    return 2


def packet(task="", team=False):
    """BEGIN / CORE / FINISH as plain text for a chat with no repo and no hooks (the hooks' order, simulated)."""
    if team:
        live = live_situations((), task, ())
        parts = [render(plan(g, live)) for g in ("begin", "carry", "finish")]
    else:
        rows = [g for g in gate_rows() if g.get("for") == "anyone"]
        now = pl.read_csv(os.path.join(REPO, "modules", "get-derpy", "rows", "now.csv"))
        parts = ["\n".join("- " + g["item"] for g in rows if g["gate"] == "begin") + "\n",
                 "\n".join(["- %s: %s" % (n["habit"], n["what_you_do"]) for n in now if n["id"] != "N10"]
                           + ["- Step check: %s" % g["item"] for g in rows if g["gate"] == "step"]) + "\n",
                 "\n".join("- [%s] %s" % (g["output"], g["item"]) for g in rows if g["gate"] == "finish") + "\n"]
    heads = ("=== BEGIN: do this before you start (skip for a one-step answer; when the ask is explicit and has one "
             "reading, BEGIN is one line: your reading) ===",
             "=== CORE: carry only this while you work ===",
             "=== FINISH: do this last, in your working notes or log; skip what doesn't fit. The answer carries only the "
             "result and any part skipped, changed or held: no restated ask, visible checklist or closing summary ===")
    return "\n".join("%s\n%s" % (h, p) for h, p in zip(heads, parts))


def measure(tasks, crows=None, tree=None, rule_text=None, grows=None):
    """Per task: characters an agent carries mid-work today (the full brief) vs with gates (the carry card),
    and what each gate costs at its moment."""
    tree = tree if tree is not None else pl.situations()
    out = []
    for t in tasks:
        today = pl.render_brief(pl.brief((), t, tree, crows, rule_text))
        live = live_situations((), t, (), tree)
        parts = {g: render(plan(g, live, grows, crows, rule_text)) for g in ("begin", "carry", "finish")}
        out.append({"task": t, "today_carried": len(today), "carry": len(parts["carry"]),
                    "begin": len(parts["begin"]), "finish": len(parts["finish"]),
                    "finish_items": len(plan("finish", live, grows, crows, rule_text)["items"])})
    return out


def problems(grows=None, crows=None, tree=None):
    """Every gate row is well formed; every consult row has a known phase."""
    grows = grows if grows is not None else gate_rows()
    crows = crows if crows is not None else pl.consult_rows()
    tree = tree if tree is not None else pl.situations()
    bad, ids = [], [g["id"] for g in grows]
    bad += ["gate id %s repeats" % i for i in sorted(set(ids)) if ids.count(i) > 1]
    for g in grows:
        if g["gate"] not in ("begin", "step", "finish"):
            bad.append("%s gate %r is not begin, step or finish" % (g["id"], g["gate"]))
        if g["gate"] == "step" and g.get("output") == "answer":
            bad.append("%s is a step check, so it stays in the notes, never the answer" % g["id"])
        if g["kind"] not in ("look", "run", "tree", "ask"):
            bad.append("%s kind %r is not look, run, tree or ask" % (g["id"], g["kind"]))
        bad += ["%s names unknown situation %r" % (g["id"], w) for w in g["when"].split("|") if w not in tree]
        if g["kind"] in ("run", "ask") and not g["check"].startswith(g["kind"] + ":"):
            bad.append("%s is kind %s but its check does not start %s:" % (g["id"], g["kind"], g["kind"]))
        if g.get("for") not in ("anyone", "team"):
            bad.append("%s for must be anyone or team" % g["id"])
        if g.get("output") not in ("notes", "log", "answer"):
            bad.append("%s output must be notes, log or answer" % g["id"])
        if g.get("for") == "anyone" and g.get("output") == "answer" and g["gate"] != "finish":
            bad.append("%s puts begin-gate text in the answer; judges scored answer-side process text worse" % g["id"])
        if g["blocks"] not in ("yes", "no"):
            bad.append("%s blocks must be yes or no" % g["id"])
        if not g.get("trial", "").strip():
            bad.append("%s needs a trial: where it was shown not to make work worse, or pending:<round>" % g["id"])
        if len(g["why"].split()) < 6:
            bad.append("%s needs a why of at least six words" % g["id"])
    for c in crows:
        for ph in c.get("phase", "").split("|"):
            if ph not in ("begin", "carry", "finish"):
                bad.append("%s phase %r is not begin, carry or finish" % (c["rule"], ph))
        if c["tier"] == "spine" and "carry" not in c.get("phase", ""):
            bad.append("%s is spine, so it must be carried" % c["rule"])
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("begin", "carry", "finish"):
        s = sub.add_parser(name)
        s.add_argument("--task", default="")
        s.add_argument("--for", dest="sits", default="")
        if name != "carry":
            s.add_argument("--run", action="store_true")
    sub.add_parser("status")
    sub.add_parser("check")
    sub.add_parser("anyone")
    s = sub.add_parser("packet")
    s.add_argument("--task", default="")
    s.add_argument("--team", action="store_true")
    s = sub.add_parser("hook")
    s.add_argument("which", choices=("start", "stop"))
    s = sub.add_parser("measure")
    s.add_argument("tasks")
    a = ap.parse_args(argv)
    if a.cmd in ("begin", "finish"):
        return run_gate(a.cmd, a.task, a.sits.split(","), a.run)
    if a.cmd == "carry":
        print(render(plan("carry", live_situations(a.sits.split(","), a.task, changed_files()))), end="")
        return 0
    if a.cmd == "status":
        files = changed_files()
        ok = not files or has_receipt(state())
        print("clean: nothing changed" if not files else ("finish receipt found" if ok else "no finish receipt"))
        return 0 if ok else 1
    if a.cmd == "anyone":
        rows = [g for g in gate_rows() if g.get("for") == "anyone"]
        for gate, title in (("begin", "Before you begin (work with several steps only):"),
                            ("finish", "Before you call it done:")):
            print(title)
            print("\n".join("- " + g["item"] for g in rows if g["gate"] == gate))
            print()
        return 0
    if a.cmd == "packet":
        print(packet(a.task, a.team), end="")
        return 0
    if a.cmd == "check":
        bad = problems()
        print("\n".join(bad) or "ok: %d gate rows, phases placed" % len(gate_rows()))
        return 1 if bad else 0
    if a.cmd == "hook":
        return hook(a.which, sys.stdin.read() if a.which == "stop" else "")
    if a.cmd == "measure":
        with open(a.tasks, encoding="utf-8") as fh:
            tasks = [t.strip() for t in fh if t.strip() and not t.startswith("#")]
        rows = measure(tasks)
        w = csv.DictWriter(sys.stdout, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
