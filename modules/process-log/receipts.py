# SPDX-License-Identifier: Apache-2.0
"""Step receipts: every step of a gated task leaves a row of what it read, wrote and checked (the pilot rule,
spec 15.1), without anyone asking, and the finish gate counts a step with no whole receipt as a failure.

The rules are rows in rows/receipt-rules.csv: what a step is (each commit after the begin mark), which tool calls
count as reading, writing or checking, which commands check nothing, which receipt fields must be filled, and
whether a missing receipt fails the finish gate. This file only reads those rows and checks.

A receipt row: task, step, read, wrote, checked, at. Receipts live in the clone's git folder
(derpy-receipts.csv, never committed); tool calls between steps wait in derpy-steplog.csv.

  python receipts.py hook                 Claude Code PostToolUse hook: reads the event on stdin, logs it, and
                                          writes a receipt for every new commit. Never blocks, always exits 0.
  python receipts.py begin                set the begin mark at HEAD (agents with no hook)
  python receipts.py receipt [--step SHA] --checked "cmd|cmd" [--read "a|b"]
                                          write a receipt by hand (non-Claude agents); wrote comes from git
  python receipts.py status               steps since the begin mark and which lack a whole receipt; exit 1 if any
  python receipts.py check                the rule rows are well formed

gates.py finish --run calls finish_failures(). Stdlib only. DERPY_GATES=off silences the hook.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gates  # noqa: E402
import process as pl  # noqa: E402

RULES = os.path.join(pl.ROWS, "receipt-rules.csv")
HEAD = ["task", "step", "read", "wrote", "checked", "at"]
LOG_HEAD = ["at", "field", "what"]
KINDS = ("step", "begin", "tool", "skip", "field", "need", "missing")
FIELDS = ("read", "wrote", "checked")


def rule_rows():
    return pl.read_csv(RULES)


def rules(rows=None):
    rows = rows if rows is not None else rule_rows()
    r = {"tools": {}, "skip": [], "need": set(), "missing_fails": False, "step": False}
    for x in rows:
        k = x["kind"]
        if k == "tool":
            r["tools"][x["key"]] = x["value"]
        elif k == "skip":
            r["skip"].append(re.compile(x["value"]))
        elif k == "need" and x["value"] == "nonempty":
            r["need"].add(x["key"])
        elif k == "missing" and x["value"] == "fail":
            r["missing_fails"] = True
        elif k == "step" and x["key"] == "commit":
            r["step"] = True
    return r


def files(cwd=gates.REPO, timeout=None):
    d = os.path.dirname(gates.receipts_path(cwd=cwd, timeout=timeout))
    return os.path.join(d, "derpy-receipts.csv"), os.path.join(d, "derpy-steplog.csv")


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _append(path, head, rows):
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, head, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def _read(path):
    return pl.read_csv(path) if os.path.exists(path) else []


def _task(cwd, timeout=None):
    return gates.git("rev-parse", "--abbrev-ref", "HEAD", cwd=cwd, timeout=timeout).strip()


def begin_mark(cwd=gates.REPO, timeout=None):
    """The latest begin mark for the branch checked out now, so a clone that moves between tasks counts each
    branch from its own start."""
    task = _task(cwd, timeout)
    marks = [r["step"][6:] for r in _read(files(cwd, timeout)[0])
             if r["step"].startswith("begin:") and r["task"] == task]
    return marks[-1] if marks else ""


def begin(cwd=gates.REPO, timeout=None, force=False):
    """Sets the begin mark at HEAD unless one exists (force sets a new one). Returns the mark."""
    have = begin_mark(cwd, timeout)
    if have and not force:
        return have
    head = gates.git("rev-parse", "HEAD", cwd=cwd, timeout=timeout).strip()
    _append(files(cwd, timeout)[0], HEAD, [{"task": _task(cwd, timeout), "step": "begin:" + head, "read": "",
                                            "wrote": "", "checked": "", "at": _now()}])
    return head


def steps(cwd=gates.REPO, timeout=None, mark=None):
    """Commits after the begin mark, oldest first (R01). A mark that is no longer an ancestor of HEAD (a rebase)
    falls back to where the branch left master."""
    mark = mark if mark is not None else begin_mark(cwd, timeout)
    if not mark:
        return []
    anc = gates._run_git(["merge-base", "--is-ancestor", mark, "HEAD"], cwd=cwd, timeout=timeout)
    if anc.returncode != 0:
        mark = gates._optional_merge_base(cwd=cwd, timeout=timeout)
        if not mark:
            return []
    out = gates.git("rev-list", "--reverse", "--no-merges", mark + "..HEAD", cwd=cwd, timeout=timeout)
    return [s for s in out.split() if s]


def wrote(sha, cwd=gates.REPO, timeout=None):
    """R11: the files the commit changed, from git."""
    out = gates.git("-c", "core.quotePath=false", "diff-tree", "--no-commit-id", "--name-only", "-r", "-z",
                    "--root", sha, cwd=cwd, timeout=timeout)
    return [f for f in out.split("\0") if f]


def note(event, cwd=gates.REPO, timeout=None, rows=None):
    """Logs one tool event (Claude Code PostToolUse JSON) under the rules, then settles new steps."""
    r = rules(rows)
    begin(cwd, timeout)
    field = r["tools"].get(event.get("tool_name", ""))
    inp = event.get("tool_input") or {}
    what = ""
    if field == "checked":
        what = (inp.get("command") or "").strip()
        parts = [x for x in re.split(r"&&|\|\||;", what) if x.strip()]
        if all(any(p.search(x) for p in r["skip"]) for x in parts):
            what = ""
    elif field:
        what = inp.get("file_path") or inp.get("notebook_path") or " ".join(
            str(inp[k]) for k in ("pattern", "path") if inp.get(k))
    if field and what:
        _append(files(cwd, timeout)[1], LOG_HEAD, [{"at": _now(), "field": field, "what": what[:300]}])
    return settle(cwd, timeout)


def settle(cwd=gates.REPO, timeout=None):
    """Writes a receipt for every step that has none, from the tool calls logged since the last one."""
    rpath, lpath = files(cwd, timeout)
    have = {x["step"] for x in _read(rpath)}
    todo = [s for s in steps(cwd, timeout) if s not in have]
    if not todo:
        return []
    log = _read(lpath)
    pick = lambda f: "|".join(dict.fromkeys(e["what"] for e in log if e["field"] == f))  # noqa: E731
    task, now = _task(cwd, timeout), _now()
    new = [{"task": task, "step": s, "read": pick("read"), "wrote": "|".join(wrote(s, cwd, timeout)),
            "checked": pick("checked"), "at": now} for s in todo]
    _append(rpath, HEAD, new)
    with open(lpath, "w", encoding="utf-8", newline="") as fh:
        csv.DictWriter(fh, LOG_HEAD, lineterminator="\n").writeheader()
    return new


def receipt(step=None, read="", checked="", cwd=gates.REPO, timeout=None):
    """A receipt by hand for agents with no hook. wrote still comes from git."""
    sha = gates.git("rev-parse", step or "HEAD", cwd=cwd, timeout=timeout).strip()
    row = {"task": _task(cwd, timeout), "step": sha, "read": read, "wrote": "|".join(wrote(sha, cwd, timeout)),
           "checked": checked, "at": _now()}
    _append(files(cwd, timeout)[0], HEAD, [row])
    return row


def audit(cwd=gates.REPO, timeout=None, rows=None):
    """[(sha, problem)] for each step after the begin mark with no whole receipt. The newest receipt for a step
    wins, so a hand receipt can complete one the hook wrote."""
    r = rules(rows)
    if not r["step"]:
        return []
    latest = {}
    for x in _read(files(cwd, timeout)[0]):
        latest[x["step"]] = x
    out = []
    for s in steps(cwd, timeout):
        x = latest.get(s)
        if x is None:
            out.append((s, "no receipt"))
            continue
        empty = [f for f in FIELDS if f in r["need"] and not x.get(f, "").strip()]
        if empty:
            out.append((s, "receipt has no %s" % " or ".join(empty)))
    return out


def finish_failures(cwd=gates.REPO, timeout=None, rows=None):
    """(note, [(rule id, detail)]) for the finish gate. No begin mark means the task was not gated: no failures."""
    rows = rows if rows is not None else rule_rows()
    r = rules(rows)
    if not begin_mark(cwd, timeout):
        return "receipts: no begin mark, so steps were not counted (run receipts.py begin)", []
    gaps = audit(cwd, timeout, rows)
    n = len(steps(cwd, timeout))
    note_ = "receipts: %d step(s) since the begin mark, %d without a whole receipt" % (n, len(gaps))
    if not r["missing_fails"]:
        return note_, []
    rid = next(x["id"] for x in rows if x["kind"] == "missing")
    return note_, [(rid, "step %s: %s" % (s[:9], why)) for s, why in gaps]


def problems(rows=None):
    rows = rows if rows is not None else rule_rows()
    bad, ids = [], [x["id"] for x in rows]
    bad += ["receipt rule %s repeats" % i for i in sorted(set(ids)) if ids.count(i) > 1]
    for x in rows:
        if x["kind"] not in KINDS:
            bad.append("%s kind %r is not one of %s" % (x["id"], x["kind"], ", ".join(KINDS)))
        if x["kind"] == "tool" and x["value"] not in FIELDS:
            bad.append("%s maps a tool to %r, not read, wrote or checked" % (x["id"], x["value"]))
        if x["kind"] == "skip":
            try:
                re.compile(x["value"])
            except re.error as e:
                bad.append("%s skip pattern does not compile: %s" % (x["id"], e))
        if len(x.get("why", "").split()) < 6:
            bad.append("%s needs a why of at least six words" % x["id"])
    have = {(x["kind"], x["key"], x["value"]) for x in rows}
    for need, says in ((("step", "commit", "since-begin"), "what a step is"),
                       (("field", "wrote", "from-commit"), "wrote comes from git"),
                       (("need", "wrote", "nonempty"), "a receipt names what it wrote"),
                       (("need", "checked", "nonempty"), "a receipt names what it checked"),
                       (("missing", "step", "fail"), "the finish gate fails a step with no receipt")):
        if need not in have:
            bad.append("no rule row for %s (%s)" % (says, ",".join(need)))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hook")
    sub.add_parser("begin")
    s = sub.add_parser("receipt")
    s.add_argument("--step", default=None)
    s.add_argument("--read", default="")
    s.add_argument("--checked", default="")
    sub.add_parser("status")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    if a.cmd == "hook":
        if os.environ.get("DERPY_GATES", "").lower() in ("off", "0", "no"):
            return 0
        try:
            text = sys.stdin.read()
            note(json.loads(text) if text.strip() else {})
        except Exception as e:  # a hook must never stop the work; say why and carry on
            sys.stderr.write("receipts hook: %s\n" % e)
        return 0
    if a.cmd == "begin":
        print("begin mark: %s" % begin())
        return 0
    if a.cmd == "receipt":
        row = receipt(a.step, a.read, a.checked)
        print("receipt for %s: wrote %s; checked %s" % (row["step"][:9], row["wrote"] or "-", row["checked"] or "-"))
        return 0
    if a.cmd == "status":
        note_, fails = finish_failures()
        print(note_)
        print("\n".join("- %s %s" % f for f in fails))
        return 1 if fails else 0
    if a.cmd == "check":
        bad = problems()
        print("\n".join(bad) or "ok: %d receipt rule rows" % len(rule_rows()))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
