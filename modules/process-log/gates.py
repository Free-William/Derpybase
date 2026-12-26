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
                                                             settle before starting, memory notes held as
                                                             stale (recheck.py), then the carry card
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
import math
import os
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process as pl  # noqa: E402
import recheck  # noqa: E402

ROWS = pl.ROWS
REPO = pl.REPO
RECEIPT_HEAD = ["at", "gate", "state", "situations", "item", "result", "task"]
DEFAULT_GIT_TIMEOUT = 120.0
BASE_REFS = ("mirror/master", "origin/master", "master", "mirror/main", "origin/main", "main")


class GitError(RuntimeError):
    """Raised when a required git query times out, exits nonzero, or cannot run."""

    def __init__(self, args, reason):
        self.args_cmd = list(args)
        self.reason = reason
        super().__init__("git %s: %s" % (" ".join(self.args_cmd), reason))


def gate_rows():
    return pl.read_csv(os.path.join(ROWS, "gates.csv"))


def git_timeout(override=None):
    raw = override if override is not None else os.environ.get("DERPY_GATES_GIT_TIMEOUT", "").strip()
    if raw == "":
        return DEFAULT_GIT_TIMEOUT
    try:
        val = float(raw)
    except (TypeError, ValueError):
        raise ValueError("invalid git timeout %r: must be a positive number of seconds" % (raw,))
    if not math.isfinite(val) or val <= 0:
        raise ValueError("invalid git timeout %r: must be a positive number of seconds" % (raw,))
    return val


def _run_git(args, cwd=REPO, timeout=None, binary=False):
    cmd = ["git"] + list(args)
    secs = git_timeout(timeout)
    kw = {"cwd": cwd, "capture_output": True, "timeout": secs}
    if not binary:
        kw.update(text=True, encoding="utf-8", errors="replace")
    try:
        return subprocess.run(cmd, **kw)
    except subprocess.TimeoutExpired:
        raise GitError(args, "timed out after %gs" % secs)
    except (OSError, subprocess.SubprocessError) as e:
        raise GitError(args, str(e))


def _git_detail(r):
    raw = r.stderr or r.stdout or ""
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def git(*args, cwd=REPO, timeout=None, binary=False):
    r = _run_git(args, cwd=cwd, timeout=timeout, binary=binary)
    if r.returncode != 0:
        detail = _git_detail(r)
        msg = "exit %d: %s" % (r.returncode, detail) if detail else "exit %d" % r.returncode
        raise GitError(args, msg)
    return r.stdout


def _optional_merge_base(cwd=REPO, timeout=None):
    for ref in BASE_REFS:
        probe_args = ["rev-parse", "--verify", "--quiet", ref + "^{commit}"]
        probe = _run_git(probe_args, cwd=cwd, timeout=timeout)
        if probe.returncode == 1:
            continue
        if probe.returncode != 0:
            detail = _git_detail(probe)
            raise GitError(probe_args, "exit %d: %s" % (probe.returncode, detail) if detail else "exit %d" % probe.returncode)
        mb_args = ["merge-base", "HEAD", ref]
        mb = _run_git(mb_args, cwd=cwd, timeout=timeout)
        if mb.returncode == 0 and mb.stdout.strip():
            return mb.stdout.strip()
        if mb.returncode == 1:
            continue
        detail = _git_detail(mb)
        raise GitError(mb_args, "exit %d: %s" % (mb.returncode, detail) if detail else "exit %d" % mb.returncode)
    return ""


def changed_files(cwd=REPO, timeout=None):
    """Files this branch changed against master (committed, staged, unstaged or untracked)."""
    base = _optional_merge_base(cwd=cwd, timeout=timeout)
    ref = base or "HEAD"
    work = git("-c", "core.quotePath=false", "diff", "--name-only", "-z", ref, cwd=cwd, timeout=timeout)
    staged = git("-c", "core.quotePath=false", "diff", "--cached", "--name-only", "-z", ref, cwd=cwd, timeout=timeout)
    other = git("-c", "core.quotePath=false", "ls-files", "--others", "--exclude-standard", "-z",
                cwd=cwd, timeout=timeout)
    files = {f for chunk in (work, staged, other) for f in chunk.split("\0") if f}
    return sorted(files)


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


def test_commands(files, cwd=REPO):
    """run:tests -> the unittest files of every module or folder the change touched."""
    cmds, dirs = [], []
    for f in files:
        d = os.path.dirname(f)
        while d and d not in dirs:
            if any(n.startswith("test_") and n.endswith(".py") for n in _ls(os.path.join(cwd, d))):
                dirs.append(d)
                break
            d = os.path.dirname(d)
    for d in dirs:
        for n in sorted(_ls(os.path.join(cwd, d))):
            if n.startswith("test_") and n.endswith(".py"):
                cmds.append("python -m unittest %s" % shlex.quote("%s/%s" % (d, n)))
    return cmds


def _ls(d):
    try:
        return os.listdir(d)
    except OSError:
        return []


def run_check(chk, files, cwd=REPO):
    """('ok'|'fail'|'ask', detail) for one check. ask: checks are listed for the agent, never faked."""
    if chk.startswith("ask:"):
        return "ask", chk[4:]
    cmds = test_commands(files, cwd=cwd) if chk == "run:tests" else [chk[4:]]
    if not cmds:
        return "ok", "no tests near the changed files"
    for cmd in cmds:
        parts = shlex.split(cmd)
        if parts and parts[0] == "python":
            parts[0] = sys.executable
        try:
            r = subprocess.run(parts, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=600)
        except (OSError, subprocess.SubprocessError) as e:
            return "fail", "%s: %s" % (cmd, e)
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
            return "fail", "%s -> %s" % (cmd, " / ".join(tail))
    return "ok", "; ".join(cmds)


def _hash_part(h, tag, data):
    h.update(tag)
    h.update(b":")
    h.update(str(len(data)).encode("ascii"))
    h.update(b"\0")
    h.update(data)
    h.update(b"\0")


def state(cwd=REPO, timeout=None):
    """A fingerprint of the work as it stands: HEAD plus every staged, unstaged, and untracked change."""
    h = hashlib.sha256()
    head = git("rev-parse", "HEAD", cwd=cwd, timeout=timeout).strip().encode("utf-8")
    staged = git("diff", "--cached", "--binary", "HEAD", cwd=cwd, timeout=timeout, binary=True)
    work = git("diff", "--binary", "HEAD", cwd=cwd, timeout=timeout, binary=True)
    other = git("-c", "core.quotePath=false", "ls-files", "--others", "--exclude-standard", "-z",
                cwd=cwd, timeout=timeout)
    _hash_part(h, b"HEAD", head)
    _hash_part(h, b"STAGED", staged)
    _hash_part(h, b"WORK", work)
    for rel in sorted(f for f in other.split("\0") if f):
        _hash_part(h, b"UNTRACKED_PATH", rel.encode("utf-8", "surrogateescape"))
        full = os.path.join(cwd, *rel.split("/"))
        try:
            if os.path.islink(full):
                _hash_part(h, b"UNTRACKED_LINK", os.readlink(full).encode("utf-8", "surrogateescape"))
            elif os.path.isdir(full):
                _hash_part(h, b"UNTRACKED_DIR", b"")
            else:
                with open(full, "rb") as fh:
                    _hash_part(h, b"UNTRACKED_FILE", fh.read())
        except OSError as e:
            raise GitError(["untracked-read", rel], str(e))
    return h.hexdigest()[:16]


def receipts_path(cwd=REPO, timeout=None):
    args = ["rev-parse", "--absolute-git-dir"]
    r = _run_git(args, cwd=cwd, timeout=timeout)
    if r.returncode == 0 and r.stdout.strip():
        return os.path.join(r.stdout.strip(), "derpy-gates.csv")
    err = (r.stderr or r.stdout or "").strip()
    if r.returncode == 128 and "not a git repository" in err.lower():
        return os.path.join(os.path.expanduser("~"), ".derpybase", "gates.csv")
    detail = _git_detail(r)
    raise GitError(args, "exit %d: %s" % (r.returncode, detail) if detail else "exit %d" % r.returncode)


def record(rows, path=None, cwd=REPO, timeout=None):
    path = path or receipts_path(cwd=cwd, timeout=timeout)
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, RECEIPT_HEAD, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def has_receipt(st, path=None, cwd=REPO, timeout=None):
    path = path or receipts_path(cwd=cwd, timeout=timeout)
    if not os.path.exists(path):
        return False
    return any(r["gate"] == "finish" and r["state"] == st and r["item"] == "gate" and r["result"] == "pass"
               for r in pl.read_csv(path))


def run_gate(gate, task="", for_ids=(), do_run=False, out=sys.stdout, cwd=REPO, git_timeout_s=None):
    # Nothing is touched yet at the start of a task, so a task in words decides the begin gate alone; an old
    # branch's diff would drag in situations the task doesn't have (round 3 of the A/B caught exactly that).
    try:
        files = changed_files(cwd=cwd, timeout=git_timeout_s) if (gate == "finish" or not task.strip()) else []
    except GitError as e:
        out.write("%s gate held: git query failed (%s). Receipt withheld; fix the cause and run it again.\n"
                  % (gate, e))
        return 1
    live = live_situations(for_ids, task, files)
    p = plan(gate, live)
    out.write(render(p))
    if gate == "begin":
        out.write("\n" + recheck.gate_text())
        out.write("\n" + render(plan("carry", live)))
    if not do_run:
        return 0
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    blocking = {g["id"] for g in p["items"] if g["blocks"] == "yes"}
    rows, failed = [], []
    out.write("\nRunning checks:\n")
    for rid, chk in p["checks"]:
        res, detail = run_check(chk, files, cwd=cwd)
        out.write("- %-4s %s %s  %s\n" % (res, rid, chk, detail))
        rows.append({"item": rid, "result": res, "detail": detail})
        if res == "fail" and (rid in blocking or rid.startswith(("U", "P"))):
            failed.append(rid)
    if gate == "finish":  # Q1: every step since the begin mark needs a receipt (rows/receipt-rules.csv)
        try:
            import receipts
            rnote, rfails = receipts.finish_failures(cwd=cwd, timeout=git_timeout_s)
        except Exception as e:  # fail closed; run as a script, receipts sees a second copy of GitError
            rnote, rfails = "receipts: could not be counted", [("R14", str(e))]
        out.write("- %s\n" % rnote)
        for rid, detail in rfails:
            out.write("- fail %s %s\n" % (rid, detail))
            rows.append({"item": rid, "result": "fail", "detail": detail})
            failed.append(rid)
    try:
        st = state(cwd=cwd, timeout=git_timeout_s)
        rpath = receipts_path(cwd=cwd, timeout=git_timeout_s)
    except GitError as e:
        out.write("\n%s gate held: git query failed (%s). Receipt withheld; fix the cause and run it again.\n"
                  % (gate, e))
        return 1
    sits = "|".join(sorted(p["situations"])) or "any"
    receipts = [{"at": now, "gate": gate, "state": st, "situations": sits, "item": r["item"], "result": r["result"],
                 "task": task[:200]} for r in rows]
    receipts.append({"at": now, "gate": gate, "state": st, "situations": sits, "item": "gate",
                     "result": "fail" if failed else "pass", "task": task[:200]})
    record(receipts, path=rpath)
    if failed:
        out.write("\n%s gate held: %s failed. Fix the cause and run it again.\n" % (gate, ", ".join(failed)))
        return 1
    if gate == "finish":
        out.write("\nFinish gate passed its run checks across %d changed file(s) (receipt %s). The look, tree and "
                  "ask items above are yours to answer in your reply.\n" % (len(files), st))
    return 0


def hook(which, stdin_text="", cwd=REPO, git_timeout_s=None):
    if os.environ.get("DERPY_GATES", "").lower() in ("off", "0", "no"):
        return 0
    if which == "start":
        try:
            files = changed_files(cwd=cwd, timeout=git_timeout_s)
        except GitError as e:
            sys.stderr.write("gates start hook: git query failed (%s); showing base gate.\n" % e)
            files = []
        live = live_situations((), "", files)
        sys.stdout.write(render(plan("begin", live), short_rules=True))
        sys.stdout.write("\n" + recheck.gate_text())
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
    try:
        if not changed_files(cwd=cwd, timeout=git_timeout_s) or has_receipt(
                state(cwd=cwd, timeout=git_timeout_s), cwd=cwd, timeout=git_timeout_s):
            return 0
    except GitError as e:
        sys.stderr.write("Before you finish: git query failed (%s), so changed files and finish receipt could not "
                         "be verified. Run `python modules/process-log/gates.py finish --task \"<what you did>\" "
                         "--run` once git is healthy. (Silence with DERPY_GATES=off.)\n" % e)
        return 2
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
        s.add_argument("--git-timeout", dest="git_timeout", default=None)
        if name != "carry":
            s.add_argument("--run", action="store_true")
    s = sub.add_parser("status")
    s.add_argument("--git-timeout", dest="git_timeout", default=None)
    sub.add_parser("check")
    sub.add_parser("anyone")
    s = sub.add_parser("packet")
    s.add_argument("--task", default="")
    s.add_argument("--team", action="store_true")
    s = sub.add_parser("hook")
    s.add_argument("which", choices=("start", "stop"))
    s.add_argument("--git-timeout", dest="git_timeout", default=None)
    s = sub.add_parser("measure")
    s.add_argument("tasks")
    a = ap.parse_args(argv)
    gt = getattr(a, "git_timeout", None)
    if a.cmd in ("begin", "carry", "finish", "status", "hook"):
        try:
            gt = git_timeout(gt)
        except ValueError as e:
            sys.stderr.write("error: %s\n" % e)
            return 1
    if a.cmd in ("begin", "finish"):
        return run_gate(a.cmd, a.task, a.sits.split(","), a.run, git_timeout_s=gt)
    if a.cmd == "carry":
        try:
            files = changed_files(timeout=gt)
        except GitError as e:
            sys.stderr.write("error: git query failed (%s)\n" % e)
            return 1
        print(render(plan("carry", live_situations(a.sits.split(","), a.task, files))), end="")
        return 0
    if a.cmd == "status":
        try:
            files = changed_files(timeout=gt)
            ok = not files or has_receipt(state(timeout=gt), timeout=gt)
        except GitError as e:
            print("error: git query failed (%s)" % e)
            return 1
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
        return hook(a.which, sys.stdin.read() if a.which == "stop" else "", git_timeout_s=gt)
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
