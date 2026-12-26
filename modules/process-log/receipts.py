# SPDX-License-Identifier: Apache-2.0
"""Step receipts: every step of a gated task leaves a row of what it read, wrote and checked (the pilot rule,
spec 15.1), without anyone asking, and the finish gate counts a step with no whole receipt as a failure.

The rules are rows in rows/receipt-rules.csv: what a step is (each commit after the begin mark), which tool calls
count as reading, writing or checking, which commands check nothing, which receipt fields must be filled, and
whether a missing receipt fails the finish gate. This file only reads those rows and checks.

A receipt row: task, mark, step, read, wrote, checked, at. Receipts live in the clone's git folder
(derpy-receipts.csv, never committed); tool calls between steps wait in derpy-steplog.csv. Both are keyed by task
(the branch) and begin mark: pending calls never cross to another branch or a newer mark, and the finish gate counts
only receipts written for the task and mark it is checking. A check is stored as the basename of each executable
(read with shlex; letters, digits, . _ - or else cmd) and a short hash (R15), and a read as a path of the allowed
shape or a hash (R16), never the raw command, so arguments (tokens, passwords, paths) do not land on disk.

  python receipts.py hook                 Claude Code PostToolUse hook: reads the event on stdin, logs it, and
                                          writes a receipt for every new commit. Never blocks, always exits 0;
                                          unlisted tools and calls with no new commit exit before writing.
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
import hashlib
import json
import os
import re
import shlex
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gates  # noqa: E402
import process as pl  # noqa: E402

RULES = os.path.join(pl.ROWS, "receipt-rules.csv")
HEAD = ["task", "mark", "step", "read", "wrote", "checked", "at"]
LOG_HEAD = ["task", "mark", "head", "at", "field", "what"]
HOOK_TIMEOUT_S = 2  # per git call inside the hook; settings.json gives the whole hook 5 seconds
KINDS = ("step", "begin", "tool", "skip", "strip", "fail", "field", "need", "missing", "commits", "opaque", "nocommit")
LOCK_WAIT_S = 4  # the hook has 5 seconds in all; a lock older than LOCK_STALE_S was left by a killed run
LOCK_STALE_S = 30
FIELDS = ("read", "wrote", "checked")


def rule_rows():
    return pl.read_csv(RULES)


def rules(rows=None):
    rows = rows if rows is not None else rule_rows()
    r = {"tools": {}, "skip": [], "strip": [], "fail": [], "need": set(), "missing_fails": False, "step": False,
         "begin_missing_fails": True, "commits": {}, "opaque": set(), "nocommit": {}}
    for x in rows:
        k = x["kind"]
        if k == "tool":
            r["tools"][x["key"]] = x["value"]
        elif k == "skip":
            r["skip"].append(re.compile(x["value"]))
        elif k == "strip":
            r["strip"].append(re.compile(x["value"], re.M))
        elif k == "fail":
            r["fail"].append((x["key"].split("|"), x["value"]))
        elif k == "begin" and x["key"] == "missing":
            r["begin_missing_fails"] = x["value"] == "fail"
        elif k == "need" and x["value"] == "nonempty":
            r["need"].add(x["key"])
        elif k == "missing" and x["value"] == "fail":
            r["missing_fails"] = True
        elif k == "step" and x["key"] == "commit":
            r["step"] = True
        elif k == "opaque":
            r["opaque"].add(x["value"])
        elif k == "nocommit":
            r["nocommit"][x["key"]] = set(x["value"].split("|"))
        elif k == "commits":
            r["commits"][x["key"]] = set(x["value"].split("|"))
    return r


def files(cwd=gates.REPO, timeout=None):
    d = os.path.dirname(gates.receipts_path(cwd=cwd, timeout=timeout))
    return os.path.join(d, "derpy-receipts.csv"), os.path.join(d, "derpy-steplog.csv")


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _append(path, head, rows):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            first = fh.readline().strip()
        if first and first != ",".join(head):  # a file from an older layout: set it aside, never mix layouts
            os.replace(path, path + ".old")
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, head, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def _write(path, head, rows):
    """Replaces a file whole: written to a temp file beside it, then renamed over it, so a reader never sees half."""
    tmp = "%s.%d.%s.tmp" % (path, os.getpid(), threading.get_ident())
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, head, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


_held = threading.local()


class _Lock:
    """One writer at a time for the receipts and step log files: a lock file made with O_EXCL (works on Windows
    too), waited on for LOCK_WAIT_S, broken when older than LOCK_STALE_S. Re-entrant within one thread, so note()
    can hold it across begin() and settle(). Two hook runs at once would otherwise read the step log, both
    rewrite it, and lose each other's rows."""

    def __init__(self, cwd=gates.REPO, timeout=None):
        self.path = os.path.join(os.path.dirname(files(cwd, timeout)[0]), "derpy-receipts.lock")

    def __enter__(self):
        depth = getattr(_held, "depth", {})
        _held.depth = depth
        if depth.get(self.path):
            depth[self.path] += 1
            return self
        end = time.monotonic() + LOCK_WAIT_S
        while True:
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except (FileExistsError, PermissionError):  # Windows reports a lock being removed as denied
                try:
                    if time.time() - os.path.getmtime(self.path) > LOCK_STALE_S:
                        os.remove(self.path)
                        continue
                except OSError:
                    continue
                if time.monotonic() > end:
                    raise TimeoutError("receipts lock busy")
                time.sleep(0.02)
        depth[self.path] = 1
        return self

    def __exit__(self, *exc):
        _held.depth[self.path] -= 1
        if not _held.depth[self.path]:
            try:
                os.remove(self.path)
            except OSError:
                pass
        return False


def _read(path, head=HEAD):
    if not os.path.exists(path):
        return []
    rows = pl.read_csv(path)
    return rows if not rows or list(rows[0]) == head else []  # an older layout: nothing in it counts


OPS = ";&|()<>\n"  # shell operators: where one command ends and the next (or a redirect) starts
ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")  # VAR=value before a command is an argument, not its name
PREFIX = {"env", "if", "then", "else", "elif", "do", "while", "until", "!", "{", "time"}  # words that run the next
NAME = re.compile(r"^[A-Za-z0-9_.][A-Za-z0-9_.-]{0,39}$")  # the only shape a stored command name may have
PATH = re.compile(r"^[A-Za-z0-9_.~@+,:/\\-]{1,300}$")  # the only shape a stored path may have
HEREDOC = re.compile(r"(?<!<)<<(-?)[ \t]*\\?(['\"]?)([^\s;&|<>()'\"]+)\2")  # <<EOF, <<-'EOF', <<\EOF


def _hash(text):
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:10]


SUBST = re.compile(r"`|\$\(")  # a command substitution $(...) or `...`; $((...)) too, since $((a);b) is one


def _clean(text, cut_comments=True):
    """One pass over a command, reading quotes and backslashes the way POSIX shells do: cuts each comment (an
    unquoted # that starts a word, to the end of its line; R17) and each here-document body (the lines after an
    unquoted << up to its end word). Returns (text left, opaque): opaque when a command substitution ($(...) or a
    backtick) stands unquoted or in double quotes, because what it runs cannot be read safely (R23)."""
    out, q, i, n, pending, opaque = [], None, 0, len(text), [], False
    while i < n:
        c = text[i]
        if c == "\\" and q != "'" and i + 1 < n:
            out.append(text[i:i + 2])
            i += 2
            continue
        if q == "'":
            q = None if c == "'" else q
        elif q == '"':
            q = None if c == '"' else q
            opaque = opaque or bool(SUBST.match(text, i))
        elif c in "'\"":
            q = c
        elif SUBST.match(text, i):
            opaque = True
        elif cut_comments and c == "#" and (i == 0 or text[i - 1] in " \t\n;&|()<>"):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        elif c == "<" and HEREDOC.match(text, i) and text[i - 1:i] != "<":
            m = HEREDOC.match(text, i)
            pending.append((bool(m.group(1)), m.group(3)))
            out.append(text[i:m.end()])
            i = m.end()
            continue
        elif c == "\n" and pending:
            out.append(c)
            i += 1
            for tabs, word in pending:
                while i < n:
                    j = text.find("\n", i)
                    line, i = text[i:n if j < 0 else j], n if j < 0 else j + 1
                    if (line.lstrip("\t") if tabs else line) == word:  # the shell needs the line exactly
                        break
            pending = []
            continue
        out.append(c)
        i += 1
    return "".join(out), opaque


def _chunks(text):
    """Cuts a command at its unquoted shell operators, reading quotes and backslashes the way shlex does in POSIX
    mode: [(operator before the chunk, chunk text)]. A cut misplaced inside quotes leaves a quote open in a chunk,
    which shlex then refuses, so a misread never passes as words."""
    out, op, buf, q, i, n = [], "", [], None, 0, len(text)
    while i < n:
        c = text[i]
        if q is None and c == "(" and (text[i - 1:i] in ("$", "=") or text[i:i + 2] == "(("):
            j, depth, q2 = i, 0, None  # $(...), $((...)), NAME=(...) and ((...)) become one word, never a command name
            while j < n:
                d = text[j]
                if d == "\\" and q2 != "'":
                    j += 2
                    continue
                if q2 is None and d in "'\"":
                    q2 = d
                elif d == q2:
                    q2 = None
                elif q2 is None and d == "(":
                    depth += 1
                elif q2 is None and d == ")":
                    depth -= 1
                    if not depth:
                        break
                j += 1
            buf.append("((sub))" if text[i:i + 2] == "((" and text[i - 1:i] not in ("$", "=") else "sub")
            i = j + 1  # the block becomes one placeholder word; the label's hash still covers the whole command
            continue
        if q is None and c in OPS:
            j = i
            while j < n and text[j] in OPS:
                j += 1
            out.append((op, "".join(buf)))
            op, buf, i = text[i:j], [], j
            continue
        buf.append(c)
        if c == "\\" and q != "'" and i + 1 < n:
            buf.append(text[i + 1])
            i += 2
            continue
        if q is None and c in "'\"":
            q = c
        elif c == q:
            q = None
        i += 1
    out.append((op, "".join(buf)))
    return out


def _commands(text):
    """The words of each command, from its executable on: VAR=value prefixes, env and shell keywords dropped, a
    redirect's target dropped, a pipeline judged by its first stage, and words after a closing ) left out (they
    are the outer command's arguments, as in `diff <(a) b`). Raises ValueError on an open quote."""
    cmds, cur, aside = [], [], False
    for op, chunk in _chunks(text):
        words = shlex.split(chunk)
        rest = re.sub(r"&?[<>]+&?", "", op)  # what is left of the operator once redirects are taken out
        if rest in ("|", "|&"):
            aside = True
        elif rest:
            cmds.append(cur)
            cur, aside = [], rest.endswith(")")
        if rest != op and not op.endswith("("):
            words = words[1:]  # the file (or here-document word) a redirect names is not a command
        if not aside:
            cur += words
    cmds.append(cur)
    out = []
    for words in cmds:
        i = 0
        while i < len(words) and (ASSIGN.match(words[i]) or words[i] in PREFIX):
            i += 1
        if i < len(words) and not words[i].startswith("(("):  # ((...)) is arithmetic: it runs no command
            out.append(words[i:])
    return out


def _name(word):
    """R15: the basename of an executable when it has the allowed shape (letters, digits, . _ -), else cmd."""
    base = re.split(r"[\\/]", word)[-1]
    return base if NAME.match(base) else "cmd"


def _opaque(text, opaque, r):
    """R23/R24: a command that cannot be read safely: a command substitution, or an unquoted || (what runs after it
    depends on the exit of what ran before, and a failing check before it exits 0)."""
    if opaque and "substitution" in r["opaque"]:
        return True
    try:
        return "or" in r["opaque"] and any("||" in op for op, _ in _chunks(text))
    except ValueError:
        return True


def label(command, rows=None):
    """R15: what a check is stored as. The executable's name for each command that is not skipped (R10), and a
    short hash of the whole command so it can be matched later; never an argument or any other word. Comments and
    here-document bodies are cut first (R17). A command that cannot be read safely (an open quote, or a command
    substitution, R23) is not a check at all, so it can neither leak a word nor certify itself. Empty when every
    command is skipped."""
    r = rules(rows)
    command, names = command or "", []
    text, opaque = _clean(command, bool(r["strip"]))
    if _opaque(text, opaque, r):  # R23, R24
        return ""
    try:
        cmds = _commands(text)
    except ValueError:
        return ""
    for words in cmds:
        part = " ".join(words)
        if any(p.search(part) for p in r["skip"]):
            continue
        names.append(_name(words[0]))
    if not names:
        return ""
    return "%s sha:%s" % ("+".join(dict.fromkeys(names)), _hash(command))


GIT_OPT_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}  # git options that take the next word


def _is_commit(words, subs, nocommit=None):
    exe = re.split(r"[\\/]", words[0])[-1]
    if exe not in subs or set(words) & (nocommit or {}).get(exe, set()):  # R25: --dry-run, --short ... make none
        return False
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in GIT_OPT_ARG else 1
    return i < len(words) and words[i] in subs[exe]


def checks_then_commits(command, rows=None):
    """R22: whether a command runs a check and, after it, a command that makes a commit (`pytest && git commit`).
    Only then did its check run on the commit's parent rather than on HEAD now. Comments and here-documents are
    cut first; a command that cannot be read safely says no, so a check never borrows a HEAD on a guess."""
    r = rules(rows)
    text, opaque = _clean(command or "", bool(r["strip"]))
    if _opaque(text, opaque, r):  # R23, R24
        return False
    try:
        cmds = _commands(text)
    except ValueError:
        return False
    checked = False
    for words in cmds:
        if _is_commit(words, r["commits"], r["nocommit"]):
            if checked:
                return True
        elif not any(p.search(" ".join(words)) for p in r["skip"]):
            checked = True
    return False


def path_of(path, kind="path"):
    """R16: what a read (or write) is stored as. A path of the allowed shape as it is; anything else (spaces,
    =, quotes, a URL, a leading -) may be an argument, so only its hash is kept."""
    p = str(path).strip()
    if PATH.match(p) and not p.startswith("-") and "://" not in p:
        return p
    return "%s sha:%s" % (kind, _hash(p))


def hand_check(text):
    """A check written by hand: each | part labelled like a hook's check; a `none: <why>` note is free text, so
    only its hash is kept."""
    out = []
    for c in (x.strip() for x in (text or "").split("|")):
        if c.lower().startswith("none:"):
            out.append("none sha:%s" % _hash(c))
        elif c:
            out.append(label(c))
    return "|".join(x for x in dict.fromkeys(out) if x)


def failed(response, rows=None):
    """R19, R20: a command that exited non-zero, errored or was interrupted checked nothing. A call with no
    response (a hand-fed event) is judged on its command alone."""
    if not isinstance(response, dict):
        return False
    for keys, test in rules(rows)["fail"]:
        for k in keys:
            v = response.get(k)
            if test == "nonzero" and v not in (None, "", 0, "0"):
                return True
            if test == "truthy" and v not in (None, "", 0, False, "false", "False"):
                return True
    return False


def _task(cwd, timeout=None):
    return gates.git("rev-parse", "--abbrev-ref", "HEAD", cwd=cwd, timeout=timeout).strip()


def begin_mark(cwd=gates.REPO, timeout=None):
    """The latest begin mark for the branch checked out now, so a clone that moves between tasks counts each
    branch from its own start. A mark is the commit it was set at plus a nonce (sha@nonce), so a mark set again
    at the same commit is still a new mark."""
    task = _task(cwd, timeout)
    marks = [r["mark"] for r in _read(files(cwd, timeout)[0])
             if r["step"].startswith("begin:") and r["task"] == task]
    return marks[-1] if marks else ""


def begin(cwd=gates.REPO, timeout=None, force=False):
    """Sets the begin mark at HEAD unless one exists (force sets a new one). Returns the mark."""
    have = begin_mark(cwd, timeout)
    if have and not force:
        return have
    head = gates.git("rev-parse", "HEAD", cwd=cwd, timeout=timeout).strip()
    mark = "%s@%s" % (head, os.urandom(4).hex())
    with _Lock(cwd, timeout):
        rpath = files(cwd, timeout)[0]
        _append(rpath, HEAD, [{"task": _task(cwd, timeout), "mark": mark, "step": "begin:" + head,
                               "read": "", "wrote": "", "checked": "", "at": _now()}])
    return mark


def steps(cwd=gates.REPO, timeout=None, mark=None):
    """Commits after the begin mark, oldest first (R01). A mark that is no longer an ancestor of HEAD (a rebase)
    falls back to where the branch left master."""
    mark = (mark if mark is not None else begin_mark(cwd, timeout)).split("@")[0]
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


def _what(field, inp, rows=None):
    """What a logged call stores: a check by name and hash (R15), a read or write by its path (R16)."""
    if field == "checked":
        return label(inp.get("command") or "", rows)
    path = inp.get("file_path") or inp.get("notebook_path") or inp.get("path") or ""
    if path:
        return path_of(path)
    if inp.get("pattern"):  # a search with no path: its pattern is an argument, so hash it like a command
        return "search sha:%s" % _hash(str(inp["pattern"]))
    return ""


def note(event, cwd=gates.REPO, timeout=None, rows=None):
    """Logs one tool event (Claude Code PostToolUse JSON) under the rules, then settles new steps. Fast path:
    a tool the rows do not list does no git work, only a command can make a commit, and a command that left HEAD
    where it was writes nothing more. Each call is logged under the HEAD it started from: for a read or write that
    is HEAD now; for a command it is HEAD after the last command (a command may itself have committed), so
    `pytest && git commit` counts for the commit it made."""
    r = rules(rows)
    field = r["tools"].get(event.get("tool_name", ""))
    if not field:
        return []
    with _Lock(cwd, timeout):
        mark = begin(cwd, timeout)
        task = _task(cwd, timeout)
        rpath, lpath = files(cwd, timeout)
        head = gates.git("rev-parse", "HEAD", cwd=cwd, timeout=timeout).strip()
        seen = os.path.join(os.path.dirname(rpath), "derpy-receipts-head")
        last = ""
        if os.path.exists(seen):
            with open(seen, encoding="utf-8") as fh:
                last = fh.read()
        before = head
        if (field == "checked" and last.rsplit(" ", 1)[-1] != head
                and checks_then_commits((event.get("tool_input") or {}).get("command"), rows)):
            before = _parent(head, cwd, timeout) or head  # R22: its check ran on the parent of the commit it made
        what = "" if failed(event.get("tool_response"), rows) else _what(field, event.get("tool_input") or {}, rows)
        if what:
            _append(lpath, LOG_HEAD, [{"task": task, "mark": mark, "head": before, "at": _now(), "field": field,
                                       "what": what[:300]}])
        if field != "checked":
            return []
        now = "%s %s %s" % (task, mark, head)
        if last == now:
            return []
        new = settle(cwd, timeout)
        with open(seen, "w", encoding="utf-8") as fh:
            fh.write(now)
        return new


def _parent(sha, cwd=gates.REPO, timeout=None):
    out = gates.git("rev-list", "--parents", "-n", "1", sha, cwd=cwd, timeout=timeout).split()
    return out[1] if len(out) > 1 else ""


def settle(cwd=gates.REPO, timeout=None):
    """Writes a receipt for every step of this task and mark that has none. A logged call counts only for the step
    it ran in: the commit whose parent is the HEAD the call was logged under (R02). An earlier step with no call
    of its own gets an empty receipt, never a later step's check. Afterwards the step log keeps other branches'
    calls and this branch's calls made since HEAD; the rest is spent or stale."""
    with _Lock(cwd, timeout):
        rpath, lpath = files(cwd, timeout)
        task, mark = _task(cwd, timeout), begin_mark(cwd, timeout)
        if not mark:
            return []
        have = {x["step"] for x in _read(rpath) if x["task"] == task and x["mark"] == mark}
        todo = [s for s in steps(cwd, timeout, mark) if s not in have]
        if not todo:
            return []
        log = _read(lpath, LOG_HEAD)
        mine = [e for e in log if e["task"] == task and e["mark"] == mark]
        par = {s: _parent(s, cwd, timeout) for s in todo}

        def pick(s, f):
            return "|".join(dict.fromkeys(e["what"] for e in mine if e["field"] == f and e["head"] == par[s]))

        now = _now()
        new = [{"task": task, "mark": mark, "step": s, "read": pick(s, "read"),
                "wrote": "|".join(wrote(s, cwd, timeout)), "checked": pick(s, "checked"), "at": now} for s in todo]
        _append(rpath, HEAD, new)
        head = gates.git("rev-parse", "HEAD", cwd=cwd, timeout=timeout).strip()
        keep = [e for e in log if e["task"] != task or (e["mark"] == mark and e["head"] == head)]
        _write(lpath, LOG_HEAD, keep)
        return new


def receipt(step=None, read="", checked="", cwd=gates.REPO, timeout=None):
    """A receipt by hand for agents with no hook. wrote still comes from git; read and checked are stored the way
    the hook stores them (paths of the allowed shape, checks by name and hash, a none: note by hash)."""
    sha = gates.git("rev-parse", step or "HEAD", cwd=cwd, timeout=timeout).strip()
    read = "|".join(dict.fromkeys(path_of(p) for p in (read or "").split("|") if p.strip()))
    row = {"task": _task(cwd, timeout), "mark": begin_mark(cwd, timeout), "step": sha, "read": read,
           "wrote": "|".join(wrote(sha, cwd, timeout)), "checked": hand_check(checked), "at": _now()}
    with _Lock(cwd, timeout):
        _append(files(cwd, timeout)[0], HEAD, [row])
    return row


def audit(cwd=gates.REPO, timeout=None, rows=None):
    """[(sha, problem)] for each step after the begin mark with no whole receipt. Only receipts written for this
    task and begin mark count. The newest receipt for a step wins, so a hand receipt can complete one the hook
    wrote."""
    r = rules(rows)
    if not r["step"]:
        return []
    task, mark = _task(cwd, timeout), begin_mark(cwd, timeout)
    latest = {}
    for x in _read(files(cwd, timeout)[0]):
        if x["task"] == task and x["mark"] == mark:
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
    """(note, [(rule id, detail)]) for the finish gate. No begin mark for the branch fails closed (R18) unless a
    begin,missing row says otherwise: with no mark there is nothing to count from, and passing would let a task
    skip receipts by never setting one."""
    rows = rows if rows is not None else rule_rows()
    r = rules(rows)
    if not begin_mark(cwd, timeout):
        task = _task(cwd, timeout)
        note_ = "receipts: no begin mark for branch %s, so its steps were not counted" % task
        if not r["begin_missing_fails"]:
            return note_, []
        rid = next((x["id"] for x in rows if x["kind"] == "begin" and x["key"] == "missing"), "R14")
        return note_, [(rid, "no begin mark for branch %s: run `python modules/process-log/receipts.py begin` at "
                             "the task's start (or let the hook set it) and receipt each step" % task)]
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
        if x["kind"] in ("skip", "strip"):
            try:
                re.compile(x["value"])
            except re.error as e:
                bad.append("%s %s pattern does not compile: %s" % (x["id"], x["kind"], e))
        if x["kind"] == "fail" and x["value"] not in ("nonzero", "truthy"):
            bad.append("%s fail test %r is not nonzero or truthy" % (x["id"], x["value"]))
        if x["kind"] == "begin" and x["key"] == "missing" and x["value"] not in ("fail", "pass"):
            bad.append("%s begin,missing must be fail or pass, not %r" % (x["id"], x["value"]))
        if len(x.get("why", "").split()) < 6:
            bad.append("%s needs a why of at least six words" % x["id"])
    have = {(x["kind"], x["key"], x["value"]) for x in rows}
    kinds = {x["kind"] for x in rows}
    keys = {(x["kind"], x["key"]) for x in rows}
    for k, says in (("strip", "how a shell comment is cut from a command"),
                    ("fail", "which tool responses mean the command failed"),
                    ("commits", "which commands can make a commit, so a check is logged under the right HEAD"),
                    ("opaque", "that a command substitution or || is never read as a check"),
                    ("nocommit", "which flags make a commit command make no commit")):
        if k not in kinds:
            bad.append("no %s row (%s)" % (k, says))
    if ("begin", "missing") not in keys:
        bad.append("no begin,missing row (whether a branch with no begin mark fails the finish gate)")
    for need, says in ((("step", "commit", "since-begin"), "what a step is"),
                       (("field", "wrote", "from-commit"), "wrote comes from git"),
                       (("field", "checked", "name-and-hash"), "a check is stored without its arguments"),
                       (("field", "read", "path-only"), "a read is stored as a path, never a search pattern"),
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
            note(json.loads(text) if text.strip() else {}, timeout=HOOK_TIMEOUT_S)
        except Exception as e:  # fails open: never stop the work. The finish gate fails closed on a missed receipt.
            sys.stderr.write("receipts hook: skipped this call (%s); a step it missed shows up as R14 at the finish "
                             "gate\n" % type(e).__name__)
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
