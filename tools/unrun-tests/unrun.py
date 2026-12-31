#!/usr/bin/env python3
"""Run every tracked test_*.py that no CI workflow names (see README.md). Skips come from rows/skip.csv."""
import argparse
import ast
import csv
import json
import os
import posixpath
import re
import shlex
import subprocess
import sys
import tempfile
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SKIP = os.path.join(HERE, "rows", "skip.csv")
SCRIPT_ONLY = os.path.join(HERE, "rows", "script-only.csv")
RUN_FROM_FOLDER = os.path.join(HERE, "rows", "run-from-folder.csv")
WORKFLOW_CD_CASES = os.path.join(HERE, "rows", "workflow-cd-cases.csv")
WORKFLOWS = os.path.join(REPO, ".github", "workflows")


def tracked_tests(repo=REPO):
    out = subprocess.run(["git", "ls-files", "-z", "*test_*.py"], cwd=repo, capture_output=True, check=True)
    return sorted(p for p in os.fsdecode(out.stdout).split("\0") if os.path.basename(p).startswith("test_"))


def workflow_text(folder=WORKFLOWS):
    parts = []
    for fn in sorted(os.listdir(folder)):
        if fn.endswith((".yml", ".yaml")):
            with open(os.path.join(folder, fn), encoding="utf-8") as f:
                parts.append(f.read())
    return "\n---\n".join(parts)


def load_skips(path=SKIP):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if not r["path"] or not r["why"].strip():
            raise ValueError("skip row needs a path and a why: %r" % r)
    return rows


def skip_for(path, skips):
    """The first skip row that covers path: a leading-slash pattern matches anywhere, otherwise a prefix."""
    for r in skips:
        pat = r["path"]
        if (pat.startswith("/") and pat in "/" + path) or path.startswith(pat):
            return r
    return None


# How a step names a test. The reading is deliberately strict: a test counts as run only when a command plainly
# runs the whole file (python path/test_x.py with no trailing script args, python -m pytest a.py b.py,
# python -m unittest test_x), from the folder the step is in at that point (its working-directory, then each cd in
# order). Anything else (trailing script arguments such as -k, Suite.test_one, or --fast, a -k or other option with
# a value, ::name, quoting, loops, variables, a test named only in a step's title or a comment) leaves the file to
# this runner. Reading too little only runs a test twice; reading too much would leave one unrun.
SPLIT = re.compile(r"&&|\|\||[;|\n]")
PYTHON = re.compile(r"python(3(\.\d+)?)?$")
SAFE_FLAGS = {"pytest": {"-q", "-qq", "-v", "-vv", "-x", "-ra", "-rA", "--no-header"},
              "unittest": {"-v", "-q", "-f", "-b", "-c", "--verbose", "--quiet", "--failfast", "--buffer"},
              "script": set()}
ENV = re.compile(r"[A-Za-z_]\w*=\S*$")
PY_FLAGS = {"-u", "-B", "-I", "-E", "-s", "-S", "-P"}
PY_VALUE_FLAGS = {"-W", "-X"}
TEST_FILE = re.compile(r"(?:[\w.-]+/)*test_\w*\.py")
# Only a bare module name: a dotted one may be pkg.test_mod or test_mod.Case.test_method (part of a file).
MODULE_NAME = re.compile(r"test_\w+")


MISSING = object()


def run_default(d, key):
    """defaults.run.<key> of a workflow or job mapping: MISSING when absent, None when present but not a plain
    string (YAML reads `off` as False, for one), else the string."""
    run = ((d.get("defaults") if isinstance(d, dict) else None) or {})
    run = run.get("run") if isinstance(run, dict) else None
    if not isinstance(run, dict) or key not in run:
        return MISSING
    v = run[key]
    return v if isinstance(v, str) and "$" not in v else None


def first(*values):
    for v in values:
        if v is not MISSING:
            return v
    return MISSING


def _step_sets_pytest_addopts(*envs):
    """True when workflow/job/step env sets a non-empty PYTEST_ADDOPTS (or uses a non-mapping env)."""
    effective = None
    for m in envs:
        if m is None:
            continue
        if not isinstance(m, dict):
            return True
        for k, v in m.items():
            if isinstance(k, str) and k.upper() == "PYTEST_ADDOPTS":
                effective = v
    return effective is not None and (not isinstance(effective, str) or effective.strip() != "")


def _step_writes_pytest_addopts_to_github_env(run_script):
    """True when a step's run block mentions PYTEST_ADDOPTS and GITHUB_ENV or github.env (dirtying later steps in the job)."""
    return bool(
        re.search(r"\bPYTEST_ADDOPTS\b", run_script, re.I)
        and ("GITHUB_ENV" in run_script or "github.env" in run_script.lower())
    )


def _condition_kind(obj):
    """Classify a job or step `if:` condition: 'default', 'true', 'success', 'always', or 'other'."""
    if not isinstance(obj, dict) or "if" not in obj:
        return "default"
    cond = obj["if"]
    if cond is True:
        return "true"
    if not isinstance(cond, str):
        return "other"
    s = cond.strip()
    m = re.fullmatch(r"\$\{\{\s*(.*?)\s*\}\}", s, re.S)
    if m:
        s = m.group(1).strip()
    low = s.lower()
    if low == "true":
        return "true"
    if low == "success()":
        return "success"
    if low == "always()":
        return "always"
    return "other"


def _condition_always_true(obj):
    """True only when a job or step omits `if` or sets a provably true condition (true, success(), always())."""
    return _condition_kind(obj) in ("default", "true", "success", "always")


PR_DEFAULT_TYPES = ("opened", "synchronize")  # a pull request's first push and every later one
PR_BRANCHES_OK = ("master", "*", "**")


def _as_list(v):
    return [v] if isinstance(v, str) else v if isinstance(v, list) else None


def _runs_on_pull_request(doc):
    """True when a workflow document's `on:` plainly runs it for every pull request into master (opened and each
    push to it), MISSING when the document declares no `on:` at all (test fixtures; tools/unrun-tests checks that
    every committed workflow declares one), else False. YAML 1.1 reads a bare `on` key as True, so both count.
    pull_request_target runs the base branch's code, not the pull request's, so it never counts. A `types:` list
    must keep opened and synchronize, `branches:` must name master, `*` or `**` after its last negative pattern, and
    `branches-ignore:` leaves
    nothing plain. `paths:` filters are allowed (a narrower known gap, see README)."""
    keys = [k for k in ("on", True) if k in doc]
    if not keys:
        return MISSING
    on = doc[keys[0]]
    if isinstance(on, (str, list)):
        return "pull_request" in _as_list(on)
    if not isinstance(on, dict) or "pull_request" not in on:
        return False
    pr = on["pull_request"]
    if pr is None:
        return True
    if not isinstance(pr, dict):
        return False
    if "branches-ignore" in pr:
        return False
    if "types" in pr:
        types = _as_list(pr["types"])
        if types is None or not all(t in types for t in PR_DEFAULT_TYPES):
            return False
    if "branches" in pr:
        branches = _as_list(pr["branches"])
        if branches is None or not all(isinstance(b, str) for b in branches):
            return False
        # GitHub reads branch patterns in order, so a later exclusion can undo a match (["**", "!master"]).
        # Any negative pattern clears credit until a later master, * or ** restores it; no guessing which globs
        # match master, so an unrelated trailing exclusion costs one extra fallback run (codex-derpy C96 review).
        included = False
        for pattern in branches:
            if pattern.startswith("!"):
                included = False
            elif pattern in PR_BRANCHES_OK:
                included = True
        if not included:
            return False
    return True


def _continues_on_error(obj):
    """True unless a job or step omits `continue-on-error` or sets it to false, either the YAML boolean or the
    constant expression `${{ false }}` (no input can change it): otherwise a failing test fails nothing, so the
    step can't vouch for the file. Any other expression (matrix.experimental, inputs.x) or string (even a quoted
    "false") fails closed to the fallback, as does null or 0 (codex-derpy C96 rows and overlap check)."""
    if not isinstance(obj, dict):
        return False
    val = obj.get("continue-on-error", False)
    if val is False:
        return False
    return not (isinstance(val, str) and re.fullmatch(r"\$\{\{\s*false\s*\}\}", val, re.I))


def _job_needs(job):
    """Return list of prerequisite job IDs for a job mapping, or None if `needs` is malformed."""
    if not isinstance(job, dict) or "needs" not in job or job["needs"] is None:
        return []
    raw = job["needs"]
    if isinstance(raw, str):
        return [raw] if raw else None
    if isinstance(raw, list):
        return raw if all(isinstance(x, str) and x for x in raw) else None
    return None


def _live_job_ids(jobs_map):
    """Return the set of job IDs in a workflow document that provably run, checking `if` and transitive `needs`.
    A job with missing, malformed, or cyclic `needs` is conservatively excluded even with `if: always()`.
    A job with explicit `if: always()` and a valid acyclic `needs` graph runs even if a prerequisite is skipped;
    default, `true`, and `success()` jobs require every transitive prerequisite to be live."""
    valid_memo = {}

    def graph_valid(jid, visiting):
        if jid in visiting:
            return False
        if jid in valid_memo:
            return valid_memo[jid]
        job = jobs_map.get(jid)
        if not isinstance(job, dict):
            return False
        deps = _job_needs(job)
        if deps is None:
            valid_memo[jid] = False
            return False
        visiting.add(jid)
        ok = all(graph_valid(dep, visiting) for dep in deps)
        visiting.remove(jid)
        valid_memo[jid] = ok
        return ok

    live_memo = {}

    def is_live(jid):
        if jid in live_memo:
            return live_memo[jid]
        if not graph_valid(jid, set()):
            live_memo[jid] = False
            return False
        job = jobs_map[jid]
        kind = _condition_kind(job)
        if kind == "other":
            live_memo[jid] = False
            return False
        if kind == "always":
            live_memo[jid] = True
            return True
        deps = _job_needs(job)
        ok = all(is_live(dep) for dep in deps)
        live_memo[jid] = ok
        return ok

    return {jid for jid in jobs_map if is_live(jid)}


def workflow_steps(text):
    """(step, folder, shell, pytest_env_dirty) for every unconditional step of every YAML document in text, as a YAML
    parser reads it. Only steps whose job (including its transitive `needs` graph, unless overridden by `if: always()`
    on a valid acyclic graph) and step both omit `if` or set a provably true condition are returned for coverage
    credit; conditional steps still track possible GITHUB_ENV PYTEST_ADDOPTS writes for later steps in the same job.
    A document whose `on:` doesn't plainly run on every pull request into master credits nothing, nor does a job or
    step that sets `continue-on-error` to anything but false (see _runs_on_pull_request, _continues_on_error).
    Each comes from the step, else its job's defaults.run, else the workflow's; the shell, failing those, from the
    runner (bash on a plain non-Windows runs-on). None means this reading can't know it. pytest_env_dirty is True when
    workflow, job, or step env sets a non-empty PYTEST_ADDOPTS (or an opaque env mapping), or when an earlier step in
    the same job wrote PYTEST_ADDOPTS to GITHUB_ENV / github.env. A document that doesn't parse names nothing.
    A bare list of steps, or one step, also reads (for tests), as bash from the repo root."""
    try:
        docs = list(yaml.safe_load_all(text))
    except yaml.YAMLError:
        return []
    out = []
    for doc in docs:
        doc_env = None
        if isinstance(doc, list):
            jobs = [(True, {"runs-on": "ubuntu-latest"}, doc)]
        elif isinstance(doc, dict) and isinstance(doc.get("jobs"), dict):
            doc_env = doc.get("env")
            jobs_map = {k: v for k, v in doc["jobs"].items() if isinstance(k, str) and isinstance(v, dict)}
            live_ids = _live_job_ids(jobs_map) if _runs_on_pull_request(doc) is not False else set()
            jobs = [(jid in live_ids and not _continues_on_error(j), j, j.get("steps") or [])
                    for jid, j in jobs_map.items()]
        elif isinstance(doc, dict) and "run" in doc:
            jobs = [(True, {"runs-on": "ubuntu-latest"}, [doc])]
        else:
            continue
        for job_live, job, job_steps in jobs:
            runs_on = job.get("runs-on")
            if isinstance(runs_on, str) and re.fullmatch(r"\$\{\{\s*matrix\.os\s*\}\}", runs_on.strip()):
                matrix = ((job.get("strategy") or {}).get("matrix") or {}) if isinstance(job.get("strategy"), dict) else {}
                legs = matrix.get("os") if isinstance(matrix, dict) else None
                runs_on = next((o for o in legs if isinstance(o, str) and "$" not in o and "windows" not in o.lower()),
                               None) if isinstance(legs, list) else None  # one plain non-Windows leg is enough
            plain = isinstance(runs_on, str) and "$" not in runs_on and "windows" not in runs_on.lower()
            job_env = job.get("env") if isinstance(job, dict) else None
            job_github_env_dirty = False
            for st in job_steps if isinstance(job_steps, list) else []:
                if not (isinstance(st, dict) and isinstance(st.get("run"), str)):
                    continue
                if job_live and _condition_always_true(st) and not _continues_on_error(st):
                    own = {"defaults": {"run": {k: st[k] for k in ("working-directory", "shell") if k in st}}}
                    folder = first(run_default(own, "working-directory"), run_default(job, "working-directory"),
                                   run_default(doc, "working-directory"))
                    shell = first(run_default(own, "shell"), run_default(job, "shell"), run_default(doc, "shell"))
                    if shell == "bash":
                        shell = "bash-explicit"  # bash --noprofile --norc -eo pipefail {0}
                    pytest_env_dirty = job_github_env_dirty or _step_sets_pytest_addopts(doc_env, job_env, st.get("env"))
                    out.append((st, "" if folder is MISSING else folder,
                                ("bash" if plain else None) if shell is MISSING else shell,
                                pytest_env_dirty))
                if _step_writes_pytest_addopts_to_github_env(st["run"]):
                    job_github_env_dirty = True
    return out


KEYWORDS = {"if", "then", "else", "elif", "fi", "for", "while", "until", "do", "done", "case", "esac", "function",
            "{", "}", "!", "set", "trap", "exec", "eval", "source", ".", "exit", "return", "shopt"}
CONTROL = {"&&", "||", ";", "&", "|", "|&", ";;", "(", ")"}
SHELL_COMMENT = re.compile(r"(^|[\s;&|()])#.*$")  # a word that starts with # runs to the line's end
REDIRECT = re.compile(r"^\d*[<>]")
HEREDOC = re.compile(r"<<(-?)\s*(['\"]?)(\w+)\2")


def heredoc_open(lines, carry):
    """Whether the lines so far leave a here-document open (so the next line is its body)."""
    if carry is not None:
        return False
    open_ = None
    for line in lines:
        if open_ is not None:
            if (line.lstrip("\t") if open_[1] else line) == open_[0]:
                open_ = None
            continue
        m = HEREDOC.search(re.sub(SHELL_COMMENT, "", line))
        if m:
            open_ = (m.group(3), bool(m.group(1)))
    return open_ is not None


def hash_unclear(line):
    """Whether a # on this line might not start a comment: one inside a word ($#, ${#v}, a#b) or after a quote
    (it may sit inside it). Such a line is left to the runner."""
    for i, ch in enumerate(line):
        if ch != "#":
            continue
        if i and not (line[i - 1].isspace() or line[i - 1] in ";&|()"):
            return True
        return any(q in line[:i] for q in "'\"`")  # a clean comment start: the rest of the line is comment
    return False


def lists(script):
    """A run: script as a shell would group it: a list of and-or lists, each a list of (operator before, pipeline),
    a pipeline being a list of commands (word lists), plus how the list ends (";", "&" or ""). A line that ends in
    && || or | continues on the next. A list with anything this reading doesn't follow (parentheses, redirects,
    unbalanced quotes) comes back as None. Quoted operators stay words."""
    joined, pending, heredoc, bodies = [], "", None, {}
    if re.search(r"[^\t\n\x20-\x7e]", script):
        return [None]  # beyond printable ASCII, tab and newline, bash's word and line breaks differ from Python's: unsure
    raw, carry = [], None
    for line in script.split("\n"):
        if heredoc_open(raw, carry):
            raw.append(line)  # inside a here-document a backslash-newline is data (quoted) or unsure: kept as is
        elif line.endswith("\\") and "#" in (carry or "") + line:
            return [None]  # is the backslash in a comment or not? bash's rules here are subtle: unsure
        elif line.endswith("\\") and not re.sub(SHELL_COMMENT, "", (carry or "") + line).endswith("\\"):
            raw.append((carry or "") + line)  # the backslash sits in a comment: no continuation
            carry = None
        elif line.endswith("\\"):
            if any(q in (carry or "") + line for q in "'\"`"):
                return [None]  # a quote may hold the backslash literally: unsure
            carry = (carry or "") + line[:-1]  # bash drops a backslash-newline outright
        else:
            raw.append((carry or "") + line)
            carry = None
    if carry is not None:
        raw.append(carry)
    for line in raw:
        if heredoc is not None:  # a here-document's body is data, never commands
            if (line.lstrip("\t") if heredoc[1] else line) == heredoc[0]:
                heredoc = None
            elif not bodies[max(bodies)][1] and (len(line) - len(line.rstrip("\\"))) % 2:
                return [None]  # an unquoted here-document joins a backslash-newline, maybe with its end line
            else:
                bodies[max(bodies)][2].append(line.lstrip("\t") if heredoc[1] else line)
            continue
        if hash_unclear(line):
            return [None]
        code = re.sub(SHELL_COMMENT, "", line)
        m = HEREDOC.search(code)
        # Only one simple delimiter at line end is understood. A partial
        # match can turn data into commands, or a here-string can hide an exit.
        if "<<" in code and ("<<<" in code or code.count("<<") != 1 or not m or code[m.end():].strip()):
            return [None]
        if m:
            if pending:
                return [None]  # a here-document inside a continued line: keep it simple
            heredoc = (m.group(3), bool(m.group(1)))
            bodies[len(joined)] = (heredoc[0], bool(m.group(2)), [])
        pending = (pending + " " + line) if pending else line
        if re.search(r"(&&|\|\||\|)\s*$", re.sub(SHELL_COMMENT, "", pending)):
            continue
        joined.append(pending)
        pending = ""
    if pending:
        joined.append(pending)
    if heredoc is not None:
        return [None]  # an unterminated here-document: nothing in this step is plain
    out = []
    for n, line in enumerate(joined):
        try:
            lex = shlex.shlex(line, posix=False, punctuation_chars=True)
            lex.commenters = "#"
            lex.whitespace_split = True
            toks = list(lex)
        except ValueError:
            out.append(None)
            continue
        cur, op, pipe, words, bad, opaque = [], "", [], [], False, False
        redirects, skip_next = [], False

        def end_pipeline():
            nonlocal pipe, words
            if words:
                pipe.append(words)
            if pipe:
                cur.append((op, pipe))
            pipe, words = [], []

        for t in toks + [";"]:
            if t in ("(", ")"):
                bad = True
            elif skip_next:
                skip_next = False  # a here-document's delimiter word
            elif REDIRECT.match(t):
                opaque = True  # a redirect: this list's commands may not be what they seem; it credits nothing
                redirects.append(t)
                skip_next = t in ("<<", "<<-")
            elif t in ("|", "|&"):
                pipe.append(words)
                words = []
            elif t in ("&&", "||"):
                end_pipeline()
                op = t
            elif t in (";", "&", ";;"):
                end_pipeline()
                if cur or bad:
                    out.append(None if bad else [cur, t, False, opaque, redirects, bodies.get(n)])
                cur, op, bad, opaque, redirects = [], "", False, False, []
            else:
                try:
                    w = shlex.split(t)
                except ValueError:
                    bad = True
                    continue
                words.append(w[0] if len(w) == 1 else t)
    if out and out[-1] is not None:
        out[-1][2] = True  # the script's very last list: its status is the step's
    return out


ENV_ASSIGN_NAME = re.compile(r"^[A-Za-z_]\w*=")


def _is_pytest_addopts_assign(word):
    if "=" not in word:
        return False
    name, val = word.split("=", 1)
    return name.upper() == "PYTEST_ADDOPTS" and val.strip() != ""


def _sets_pytest_addopts_in_shell(words):
    """True when a shell command assigns or exports PYTEST_ADDOPTS for subsequent commands in the step."""
    if not words:
        return False
    if all(ENV_ASSIGN_NAME.match(w) for w in words):
        return any(_is_pytest_addopts_assign(w) for w in words)
    i = 0
    while i < len(words) and ENV.match(words[i]):
        i += 1
    if i < len(words) and words[i] in ("export", "declare", "typeset"):
        for w in words[i + 1:]:
            if w.upper() == "PYTEST_ADDOPTS" or _is_pytest_addopts_assign(w):
                return True
    return False


def runs_with_kind(words, allow_pytest=True):
    """(kind, paths) where kind is 'pytest', 'unittest', or 'script' and paths are the paths (relative to the
    step's folder) a command plainly runs in full; (None, []) if anything is unclear."""
    while words and ENV.match(words[0]):
        if _is_pytest_addopts_assign(words[0]):
            allow_pytest = False
        words = words[1:]  # NAME=value prefixes
    if not words or not PYTHON.match(posixpath.basename(words[0])) and words[0] != "pytest":
        return None, []
    i, kind = 1, "script"
    if words[0] == "pytest":
        kind = "pytest"
    else:
        while i < len(words) and words[i] in PY_FLAGS or words[i:i + 1] and words[i] in PY_VALUE_FLAGS:
            i += 2 if words[i] in PY_VALUE_FLAGS else 1  # the interpreter's own options (-W ignore, -u, ...)
        if words[i:i + 2] in (["-m", "pytest"], ["-m", "unittest"]):
            kind, i = words[i + 1], i + 2
    if kind == "pytest" and not allow_pytest:
        return None, []
    out, rest = [], list(words[i:])
    while rest:
        w = rest.pop(0)
        if kind == "pytest" and w in ("-p", "-pno:cacheprovider") and (w != "-p" or rest[:1] == ["no:cacheprovider"]):
            rest = rest[1:] if w == "-p" else rest  # turning the cache plugin off changes nothing that runs
            continue
        if w.startswith("-"):
            if w in SAFE_FLAGS[kind] or (kind == "pytest" and w.startswith("--tb=")):
                continue
            return None, []  # an option this reading does not know may select part of what runs: count nothing
        if kind == "unittest" and MODULE_NAME.fullmatch(w):
            out.append(w + ".py")
        elif TEST_FILE.fullmatch(w):
            out.append(w)
        elif kind != "script":
            return None, []  # ::name, a folder, a pattern: not plainly whole files
        if kind == "script":
            return (None, []) if rest else (kind, out)  # script arguments may select a subset (e.g. -k, Suite.test_one, --fast)
    return (kind, out) if out else (None, [])


def runs(words, allow_pytest=True):
    """The paths (relative to the step's folder) a command plainly runs in full; none if anything is unclear."""
    return runs_with_kind(words, allow_pytest=allow_pytest)[1]


XARGS_ONE = (["-n", "1"], ["-n1"], ["-L", "1"], ["-L1"])


def xargs_runs(members, body):
    """Test paths run by the one shape this reading trusts with a here-document: a single command
    `xargs [-t] [-r] [-P N] -n 1 python <<'LIST'` whose body is one plain path per line. xargs runs python once
    per line and exits non-zero if any run fails. Anything else in the list, or in the body, credits nothing."""
    if len(members) != 1 or len(members[0][1]) != 1:
        return []
    words = members[0][1][0]
    if words[:1] != ["xargs"] or not words[-1:] or not PYTHON.match(words[-1]):
        return []
    flags, one, i = words[1:-1], False, 0
    while i < len(flags):
        if flags[i:i + 2] in XARGS_ONE or flags[i:i + 1] in XARGS_ONE:
            one, i = True, i + (2 if flags[i:i + 2] in XARGS_ONE else 1)
        elif flags[i] in ("-t", "-r", "--verbose", "--no-run-if-empty"):
            i += 1
        elif flags[i] == "-P" and i + 1 < len(flags) and flags[i + 1].isdigit():
            i += 2
        elif re.fullmatch(r"-P\d+", flags[i]):
            i += 1
        else:
            return []
    delim, quoted, lines = body
    if not one or any(c in "".join(lines) for c in "$`\\\"'"):  # xargs reads quotes and backslashes itself
        return []
    paths = [ln.strip() for ln in lines if ln.strip()]
    if not all(re.fullmatch(r"[\w./-]+", p) for p in paths):
        return []
    return [p for p in paths if TEST_FILE.fullmatch(p)]


def plain_cd(words):
    return words[0] == "cd" and len(words) == 2 and re.fullmatch(r"[\w./-]+", words[1])


def workflow_runners(path, text):
    """Set of runner kinds ('pytest', 'unittest', 'script') in live steps of text that plainly run the whole
    test file at path so that its failure fails the step. Paths compare in git's forward-slash form on every OS."""
    found = set()
    for step, here, shell, pytest_env_dirty in workflow_steps(text):
        if shell not in ("bash", "sh", "bash-explicit") or here is None:
            continue  # another shell, or a folder or shell this reading can't know
        here = posixpath.normpath(here) if here else ""
        items = lists(step["run"])
        cmds = [c for it in items if it is not None for _, p in it[0] for c in p]
        heads = [next((w for w in c if not ENV.match(w)), "") for c in cmds]
        if None in items or any(h in KEYWORDS for h in heads) or any("(" in w for c in cmds for w in c):
            continue  # control flow, functions, heredocs, redirects or anything unclear: the whole step is unsure
        for item in items:
            members, ending, last, opaque, redirects, body = item
            if opaque and here is not None and ending != "&" and redirects in (["<<"], ["<<-"]) and body:
                for t in xargs_runs(members, body):
                    if posixpath.normpath(posixpath.join(here, t)) == path:
                        found.add("script")
            if opaque:
                if any(c and c[0] in ("cd", "pushd", "popd") for _, p in members for c in p):
                    here = None
                if any(_sets_pytest_addopts_in_shell(c) for _, p in members for c in p):
                    pytest_env_dirty = True
                continue
            if ending == "&" or any(op not in ("", "&&") for op, _ in members):
                if any(w and w[0] in ("cd", "pushd", "popd") for _, p in members for w in p):
                    here = None
                if any(_sets_pytest_addopts_in_shell(w) for _, p in members for w in p):
                    pytest_env_dirty = True
                continue  # || or a background job: a failure may be swallowed or never seen
            # A failed && prefix (even cd) can skip the rest without triggering
            # errexit. Only a final list must succeed for the step to pass.
            decides = last or len(members) == 1
            for _, pipe in members:
                if any(_sets_pytest_addopts_in_shell(w) for w in pipe if w):
                    pytest_env_dirty = True
                if len(pipe) == 1 and pipe[0] and pipe[0][0] in ("cd", "pushd", "popd"):
                    here = posixpath.normpath(posixpath.join(here, pipe[0][1])) if decides and here is not None and plain_cd(pipe[0]) else None
                    continue
                if any(w and (w[0] in KEYWORDS) for w in pipe):
                    here = None
                    break
                if here is None or not decides:
                    continue
                for k, words in enumerate(pipe):
                    if not words or any(c in "".join(words) for c in "$`*?["):
                        continue  # variables and globs: not plain
                    if k < len(pipe) - 1 and shell != "bash-explicit":
                        continue
                    kind, targets = runs_with_kind(words, allow_pytest=not pytest_env_dirty)
                    for t in targets:
                        if posixpath.normpath(posixpath.join(here, t)) == path:
                            found.add(kind)
    return found


def _iter_module_scope_stmts(stmts):
    """Yield statements at module/class scope, recursing into control-flow blocks (excluding `if __name__ == '__main__':`)."""
    for stmt in stmts:
        if _is_main_guard(stmt):
            continue
        yield stmt
        if isinstance(stmt, ast.If):
            yield from _iter_module_scope_stmts(stmt.body)
            yield from _iter_module_scope_stmts(stmt.orelse)
        elif isinstance(stmt, (ast.For, ast.AsyncFor, ast.While)):
            yield from _iter_module_scope_stmts(stmt.body)
            yield from _iter_module_scope_stmts(stmt.orelse)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            yield from _iter_module_scope_stmts(stmt.body)
        elif isinstance(stmt, ast.Try) or (hasattr(ast, "TryStar") and isinstance(stmt, ast.TryStar)):
            yield from _iter_module_scope_stmts(stmt.body)
            for h in stmt.handlers:
                yield from _iter_module_scope_stmts(h.body)
            yield from _iter_module_scope_stmts(stmt.orelse)
            yield from _iter_module_scope_stmts(stmt.finalbody)
        elif hasattr(ast, "Match") and isinstance(stmt, ast.Match):
            for case in stmt.cases:
                yield from _iter_module_scope_stmts(case.body)


def _assigned_names(target):
    """Yield bound identifier names from an assignment target."""
    if isinstance(target, ast.Name):
        yield target.id
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            yield from _assigned_names(elt)
    elif isinstance(target, ast.Starred):
        yield from _assigned_names(target.value)


def _unittest_covers_file(file_path):
    """True only when `python -m unittest` provably covers the pytest-discoverable tests in file_path:
    no standalone test* functions, no module-level test_* bindings/imports, no non-TestCase Test* classes,
    no nested Test* classes, no unawaited async test* methods on plain TestCase, and at least one TestCase
    test* method (fails closed on read/parse errors or star imports)."""
    try:
        with open(file_path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=file_path)
    except (OSError, UnicodeError, SyntaxError):
        return False

    # unittest lets load_tests replace the entire suite. Even a pure TestCase
    # module can return zero tests. Keep fallback for possible hook bindings.
    match_as = getattr(ast, "MatchAs", None)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == "load_tests":
            return False
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id == "load_tests":
            return False
        if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store) and node.attr == "load_tests":
            return False
        if isinstance(node, ast.alias) and (node.asname or node.name.split(".")[0]) == "load_tests":
            return False
        if match_as is not None and isinstance(node, match_as) and node.name == "load_tests":
            return False

    ut_mods = set()
    tc_names = set()
    async_tc_names = set()
    classes = []

    for stmt in _iter_module_scope_stmts(tree.body):
        if isinstance(stmt, ast.Import):
            for a in stmt.names:
                bn = a.asname or a.name.split(".")[0]
                if bn.startswith("test_"):
                    return False
                if a.name in ("unittest", "unittest.case", "unittest.async_case"):
                    ut_mods.add(bn)
        elif isinstance(stmt, ast.ImportFrom):
            mod = stmt.module or ""
            for a in stmt.names:
                if a.name == "*":
                    return False
                bn = a.asname or a.name
                if bn.startswith("test_"):
                    return False
                if mod == "unittest" and a.name in ("case", "async_case"):
                    ut_mods.add(bn)
                elif mod in ("unittest", "unittest.case") and a.name == "TestCase":
                    tc_names.add(bn)
                elif mod in ("unittest", "unittest.async_case") and a.name == "IsolatedAsyncioTestCase":
                    tc_names.add(bn)
                    async_tc_names.add(bn)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if stmt.name.startswith("test"):
                return False
        elif isinstance(stmt, ast.ClassDef):
            classes.append(stmt)
        elif isinstance(stmt, ast.Assign):
            for t in stmt.targets:
                if any(nm.startswith("test_") for nm in _assigned_names(t)):
                    return False
        elif isinstance(stmt, ast.AnnAssign):
            if any(nm.startswith("test_") for nm in _assigned_names(stmt.target)):
                return False

    def _is_base_in(base, direct_names, attr_names):
        parts = _dotted_name(base)
        if not parts:
            return False
        if len(parts) == 1:
            return parts[0] in direct_names
        return parts[0] in ut_mods and parts[-1] in attr_names

    tc_classes = set()
    async_tc_classes = set()
    changed = True
    while changed:
        changed = False
        for c in classes:
            if c.name not in async_tc_classes and any(
                _is_base_in(b, async_tc_names | async_tc_classes, {"IsolatedAsyncioTestCase"}) for b in c.bases
            ):
                async_tc_classes.add(c.name)
                tc_classes.add(c.name)
                changed = True
            elif c.name not in tc_classes and any(
                _is_base_in(b, tc_names | tc_classes, {"TestCase", "IsolatedAsyncioTestCase"}) for b in c.bases
            ):
                tc_classes.add(c.name)
                changed = True

    tc_methods = 0
    for c in classes:
        if c.name.startswith("Test") and c.name not in tc_classes:
            return False
        for node in ast.walk(c):
            if node is not c and isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                return False
        if c.name in tc_classes:
            for item in _iter_module_scope_stmts(c.body):
                if isinstance(item, ast.AsyncFunctionDef) and item.name.startswith("test"):
                    if c.name not in async_tc_classes:
                        return False
                    tc_methods += 1
                elif isinstance(item, ast.FunctionDef) and item.name.startswith("test"):
                    tc_methods += 1

    return tc_methods > 0


def named_in_workflows(path, text, repo=REPO):
    """True when some step plainly runs the whole test file at path, so that its failure fails the step (see the
    reading above). Paths compare in git's forward-slash form on every OS. When `-m unittest` is the only
    matching runner and the file exists under repo, credit requires pure unittest.TestCase coverage so standalone
    pytest functions, non-TestCase Test* classes, or zero-test files keep pytest fallback."""
    runners = workflow_runners(path, text)
    if not runners:
        return False
    if runners == {"unittest"} and UNITTEST_CREDIT_REQUIRES_PURE_TESTCASE and repo is not None:
        full = os.path.join(repo, path)
        if os.path.isfile(full):
            return _unittest_covers_file(full)
    return True


def plan(tests, text, skips, repo=REPO):
    run, skipped = [], []
    for p in tests:
        if named_in_workflows(p, text, repo=repo):
            continue
        r = skip_for(p, skips)
        (skipped.append((p, r)) if r else run.append(p))
    return run, skipped


SCRIPT_ONLY_KINDS = ("import_exit", "main_only")


def load_script_only(path=SCRIPT_ONLY):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        has_kind_col = reader.fieldnames is not None and "kind" in reader.fieldnames
        rows = list(reader)
    seen = set()
    for r in rows:
        p = (r.get("path") or "").strip()
        kind = (r.get("kind") or "").strip() if has_kind_col else "import_exit"
        if (
            not p
            or p != r.get("path")
            or "\\" in p
            or kind not in SCRIPT_ONLY_KINDS
            or (has_kind_col and kind != r.get("kind"))
            or not (r.get("why") or "").strip()
            or not (r.get("until") or "").strip()
        ):
            raise ValueError("script-only row needs exact forward-slash path, valid kind, why, and until: %r" % r)
        if p in seen:
            raise ValueError("duplicate script-only path: %r" % p)
        seen.add(p)
        r["kind"] = kind
    return rows


def script_only_for(path, rows):
    """Exact forward-slash path match in rows/script-only.csv."""
    for r in rows:
        if r["path"] == path:
            return r
    return None


def _default_script_only(repo):
    p = os.path.join(repo, "tools", "unrun-tests", "rows", "script-only.csv")
    return load_script_only(p) if os.path.isfile(p) else []


def load_run_from_folder(path=RUN_FROM_FOLDER):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    seen = set()
    for r in rows:
        p = (r.get("path") or "").strip()
        parts = p.split("/") if p else []
        if (
            not p
            or p != r.get("path")
            or "\\" in p
            or p.startswith("/")
            or "/" not in p
            or any(seg in ("", ".", "..") for seg in parts)
            or not (r.get("why") or "").strip()
            or not (r.get("until") or "").strip()
        ):
            raise ValueError(
                "run-from-folder row needs exact forward-slash subfolder path, why, and until: %r" % r
            )
        if p in seen:
            raise ValueError("duplicate run-from-folder path: %r" % p)
        seen.add(p)
    return rows


def run_from_folder_for(path, rows):
    """Exact forward-slash path match in rows/run-from-folder.csv."""
    for r in rows:
        if r["path"] == path:
            return r
    return None


def _default_run_from_folder(repo):
    p = os.path.join(repo, "tools", "unrun-tests", "rows", "run-from-folder.csv")
    return load_run_from_folder(p) if os.path.isfile(p) else []


def working_dir_for(path, repo=REPO, run_from_folder=None):
    """Choose working directory BEFORE execution from explicit rows/run-from-folder.csv (no blind retry)."""
    rows = _default_run_from_folder(repo) if run_from_folder is None else run_from_folder
    folder = os.path.dirname(path)
    if folder and run_from_folder_for(path, rows) is not None:
        return os.path.join(repo, folder), " (from its folder)"
    return repo, ""


PYTEST_ASYNC_WARNING_FILTER = "error:async def functions are not natively supported"
PYTEST_ZERO_COLLECTED_REQUIRES_ROW = True
PYTEST_RECEIPT_REQUIRED = True
PYTEST_SUBTESTS_SEPARATED = True
PYTEST_ZERO_DESELECTED_REQUIRED = True
PYTEST_MODULE_SKIP_FAILS_CLOSED = True
PYTEST_ADDOPTS_STRIPPED = True
WORKFLOW_CONDITION_CHECK = True
CONTINUE_ON_ERROR_CHECK = True
DIRECT_SCRIPT_NO_ARGS = True
UNITTEST_CREDIT_REQUIRES_PURE_TESTCASE = True
LINT_RULES = ("import_time_exit", "forced_process_exit", "stale_script_only_row", "stale_run_from_folder_row")


def _is_main_guard(node):
    """True for `if __name__ == "__main__":` (or reversed operands) as an actual AST If node."""
    if not isinstance(node, ast.If):
        return False
    t = node.test
    if not (isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Eq) and len(t.comparators) == 1):
        return False
    a, b = t.left, t.comparators[0]
    return (
        (isinstance(a, ast.Name) and a.id == "__name__" and isinstance(b, ast.Constant) and b.value == "__main__")
        or (isinstance(b, ast.Name) and b.id == "__name__" and isinstance(a, ast.Constant) and a.value == "__main__")
    )


def _dotted_name(node):
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        prefix = _dotted_name(node.value)
        return prefix + [node.attr] if prefix else []
    return []


def _has_main_guard(body):
    """True when body parses and has a real top-level `if __name__ == '__main__':` AST guard."""
    try:
        tree = ast.parse(body)
    except SyntaxError:
        return False
    return any(_is_main_guard(n) for n in tree.body)


def _has_pytest_defs(body):
    """Advisory helper used only by --lint to flag stale main_only rows that gained test* / Test* / TestCase defs.
    Never used to skip pytest."""
    try:
        tree = ast.parse(body)
    except SyntaxError:
        return False
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            return True
        if isinstance(node, ast.ClassDef):
            if node.name.startswith("Test"):
                return True
            for base in node.bases:
                parts = _dotted_name(base)
                if parts and parts[-1] in ("TestCase", "IsolatedAsyncioTestCase"):
                    return True
    return False


def lint_test_file(body):
    """Advisory AST lint returning [(rule, lineno, detail), ...]. Never used to skip pytest.
    Flags:
    - import_time_exit: module-scope exit/SystemExit outside if __name__ == '__main__' (suggests rows/script-only.csv or main guard)
    - forced_process_exit: os._exit usage (including atexit/Thread) that can force exit 0 after test failure."""
    try:
        tree = ast.parse(body)
    except SyntaxError as e:
        return [("import_time_exit", e.lineno or 1, "SyntaxError: %s" % e.msg)]

    sys_mods, os_mods, builtin_mods = {"sys"}, {"os"}, {"builtins"}
    exit_funcs, os_exit_funcs, se_names = {"exit", "quit"}, set(), {"SystemExit"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                b = a.asname or a.name.split(".")[0]
                if a.name == "sys":
                    sys_mods.add(b)
                elif a.name == "os":
                    os_mods.add(b)
                elif a.name == "builtins":
                    builtin_mods.add(b)
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                b = a.asname or a.name
                if node.module == "sys" and a.name == "exit":
                    exit_funcs.add(b)
                elif node.module == "os" and a.name == "_exit":
                    exit_funcs.add(b)
                    os_exit_funcs.add(b)
                elif node.module == "builtins":
                    if a.name in ("exit", "quit"):
                        exit_funcs.add(b)
                    elif a.name == "SystemExit":
                        se_names.add(b)

    def _is_exit_ref(n):
        parts = _dotted_name(n)
        if len(parts) == 1:
            return parts[0] in exit_funcs
        if len(parts) == 2:
            m, attr = parts
            return (
                (m in sys_mods and attr == "exit")
                or (m in os_mods and attr == "_exit")
                or (m in builtin_mods and attr in ("exit", "quit"))
            )
        return False

    def _is_os_exit_ref(n):
        parts = _dotted_name(n)
        return (len(parts) == 1 and parts[0] in os_exit_funcs) or (
            len(parts) == 2 and parts[0] in os_mods and parts[1] == "_exit"
        )

    def _walk_eval_at_import(node):
        """Yield AST nodes evaluated at module import (skipping function/lambda bodies, keeping defaults/decorators/class bodies)."""
        stack = [node]
        while stack:
            cur = stack.pop()
            yield cur
            if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                stack.extend(cur.decorator_list)
                stack.extend(cur.args.defaults)
                stack.extend(d for d in cur.args.kw_defaults if d is not None)
                continue
            if isinstance(cur, ast.Lambda):
                stack.extend(cur.args.defaults)
                stack.extend(d for d in cur.args.kw_defaults if d is not None)
                continue
            stack.extend(ast.iter_child_nodes(cur))

    findings = []
    seen = set()

    def _add(rule, node, detail):
        key = (rule, getattr(node, "lineno", 1))
        if key not in seen:
            seen.add(key)
            findings.append((rule, key[1], detail))

    for stmt in tree.body:
        if _is_main_guard(stmt):
            continue
        for sub in _walk_eval_at_import(stmt):
            if isinstance(sub, ast.Call) and _is_exit_ref(sub.func):
                _add("import_time_exit", sub, "module-scope exit call (%s)" % ".".join(_dotted_name(sub.func)))
            elif isinstance(sub, ast.Raise) and sub.exc is not None:
                exc = sub.exc.func if isinstance(sub.exc, ast.Call) else sub.exc
                parts = _dotted_name(exc)
                if (len(parts) == 1 and parts[0] in se_names) or (
                    len(parts) == 2 and parts[0] in builtin_mods and parts[1] == "SystemExit"
                ):
                    _add("import_time_exit", sub, "module-scope SystemExit raise")

    for node in ast.walk(tree):
        if _is_os_exit_ref(node):
            _add("forced_process_exit", node, "references os._exit (can bypass test failure exit status)")

    findings.sort(key=lambda x: (x[1], x[0]))
    return findings


def _has_import_time_exit(body):
    """True when lint_test_file reports an import_time_exit finding (required for a script-only.csv row to stay active)."""
    return any(rule == "import_time_exit" for rule, _, _ in lint_test_file(body))


def run_commands(path, repo=REPO, script_only=None):
    """How to run a file from the repository root (replaces PR 3's static __main__ reading).
    Always runs pytest, except exact rows in rows/script-only.csv with kind=import_exit whose file still
    lints import_time_exit (a stale row loses exemption and runs pytest too). Files with a real top-level
    AST `if __name__ == '__main__':` guard ALSO run as a script first, and both runs must pass."""
    rostered = _default_script_only(repo) if script_only is None else script_only
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        body = f.read()
    so = script_only_for(path, rostered)
    if so is not None and so.get("kind", "import_exit") == "import_exit" and _has_import_time_exit(body):
        return [[sys.executable, path]]
    pytest_cmd = [
        sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
        "-W", PYTEST_ASYNC_WARNING_FILTER, path,
    ]
    if _has_main_guard(body):
        return [[sys.executable, path], pytest_cmd]
    return [pytest_cmd]


_PYTEST_HARNESS = r"""
def _unrun_main():
    import json, os, sys, pytest

    globals().pop("_unrun_main", None)
    receipt_path = os.environ.pop("_UNRUN_PYTEST_RECEIPT", "")
    args = sys.argv[1:]
    target = args[-1] if args else ""
    sys.argv = [target] if target else [""]

    _subtest_types = []
    for _mod_name, _attr in (("_pytest.subtests", "SubtestReport"), ("pytest", "SubtestReport")):
        try:
            _cls = getattr(__import__(_mod_name, fromlist=[_attr]), _attr, None)
            if isinstance(_cls, type) and _cls not in _subtest_types:
                _subtest_types.append(_cls)
        except Exception:
            pass
    _subtest_types = tuple(_subtest_types)

    def _is_subtest_report(report):
        if _subtest_types and isinstance(report, _subtest_types):
            return True
        return type(report).__name__ in ("SubtestReport", "SubTestReport")

    class _ReceiptPlugin:
        def __init__(self):
            self.collected = None
            self.deselected = 0
            self.collection_skipped = 0
            self.interrupted = False
            self.passed = 0
            self.failed = 0
            self.skipped = 0
            self.errors = 0
            self.xfailed = 0
            self.xpassed = 0
            self.subtests_passed = 0
            self.subtests_failed = 0
            self.subtests_skipped = 0
            self.subtests_xfailed = 0
            self.subtests_xpassed = 0
            self._finished = set()

        def pytest_keyboard_interrupt(self, excinfo):
            self.interrupted = True

        def pytest_deselected(self, items):
            self.deselected += len(items)

        def pytest_collectreport(self, report):
            if report.failed:
                self.errors += 1
            if report.skipped:
                self.collection_skipped += 1

        def pytest_collection_finish(self, session):
            self.collected = len(session.items)

        def pytest_runtest_logreport(self, report):
            if _is_subtest_report(report):
                wasxfail = hasattr(report, "wasxfail")
                if report.failed:
                    self.subtests_failed += 1
                elif report.skipped:
                    if wasxfail:
                        self.subtests_xfailed += 1
                    else:
                        self.subtests_skipped += 1
                elif report.passed:
                    if wasxfail:
                        self.subtests_xpassed += 1
                    else:
                        self.subtests_passed += 1
                return
            if report.when == "call":
                self._finished.add(report.nodeid)
                wasxfail = hasattr(report, "wasxfail")
                if report.failed:
                    self.failed += 1
                elif report.skipped:
                    if wasxfail:
                        self.xfailed += 1
                    else:
                        self.skipped += 1
                elif report.passed:
                    if wasxfail:
                        self.xpassed += 1
                    else:
                        self.passed += 1
            elif report.when == "setup":
                if report.failed:
                    self._finished.add(report.nodeid)
                    self.errors += 1
                elif report.skipped:
                    self._finished.add(report.nodeid)
                    if hasattr(report, "wasxfail"):
                        self.xfailed += 1
                    else:
                        self.skipped += 1
            elif report.when == "teardown" and report.failed:
                self.errors += 1

    plugin = _ReceiptPlugin()
    rc = int(pytest.main(args, plugins=[plugin]))
    if receipt_path:
        payload = {
            "rc": rc,
            "collected": plugin.collected,
            "deselected": plugin.deselected,
            "collection_skipped": plugin.collection_skipped,
            "interrupted": plugin.interrupted,
            "finished": len(plugin._finished),
            "passed": plugin.passed,
            "failed": plugin.failed,
            "skipped": plugin.skipped,
            "errors": plugin.errors,
            "xfailed": plugin.xfailed,
            "xpassed": plugin.xpassed,
            "subtests_passed": plugin.subtests_passed,
            "subtests_failed": plugin.subtests_failed,
            "subtests_skipped": plugin.subtests_skipped,
            "subtests_xfailed": plugin.subtests_xfailed,
            "subtests_xpassed": plugin.subtests_xpassed,
        }
        with open(receipt_path, "w", encoding="utf-8") as _f:
            json.dump(payload, _f)
    sys.stdout.flush()
    sys.stderr.flush()
    sys.exit(rc)

_unrun_main()
"""


def _run_pytest_with_receipt(cmd, cwd, timeout, allow_zero_collected=False):
    """Run a single pytest invocation in an isolated subprocess with a private temp receipt file (kept out of
    stdout and __main__ globals; fails closed on accidental forced exits, deselection, module-level collection
    skips, receipt mismatches, and truncation). Inherited PYTEST_ADDOPTS is stripped from the subprocess env.
    collected == 0 (exit 5 or overridden exit 0) passes ONLY when allow_zero_collected is True (a passing script
    run on a file explicitly rostered as kind=main_only in rows/script-only.csv) with deselected == 0,
    collection_skipped == 0, failed == 0, errors == 0, and interrupted is False."""
    idx = cmd.index("pytest")
    pytest_args = cmd[idx + 1:]
    with tempfile.TemporaryDirectory() as td:
        receipt_file = os.path.join(td, "receipt.json")
        if PYTEST_ADDOPTS_STRIPPED:
            env = {k: v for k, v in os.environ.items() if k.upper() != "PYTEST_ADDOPTS"}
        else:
            env = dict(os.environ)
        env["_UNRUN_PYTEST_RECEIPT"] = receipt_file
        run_cmd = [cmd[0], "-c", _PYTEST_HARNESS] + pytest_args
        try:
            res = subprocess.run(
                run_cmd, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL,
                text=True, timeout=timeout, env=env,
            )
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            proc = subprocess.CompletedProcess(cmd, 124, out, "timed out after %ss" % timeout)
            proc.receipt = None
            return proc
        receipt = None
        if os.path.isfile(receipt_file):
            try:
                with open(receipt_file, encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    receipt = data
            except (OSError, ValueError):
                receipt = None

    rc = res.returncode
    stderr = res.stderr or ""
    collected = receipt.get("collected") if isinstance(receipt, dict) else None
    deselected = receipt.get("deselected") if isinstance(receipt, dict) else None
    collection_skipped = receipt.get("collection_skipped") if isinstance(receipt, dict) else None
    finished = receipt.get("finished") if isinstance(receipt, dict) else None
    passed_count = receipt.get("passed") if isinstance(receipt, dict) else None
    failed_count = receipt.get("failed") if isinstance(receipt, dict) else None
    skipped_count = receipt.get("skipped") if isinstance(receipt, dict) else None
    errors_count = receipt.get("errors") if isinstance(receipt, dict) else None
    xfailed_count = receipt.get("xfailed") if isinstance(receipt, dict) else None
    xpassed_count = receipt.get("xpassed") if isinstance(receipt, dict) else None
    subtests_failed = receipt.get("subtests_failed") if isinstance(receipt, dict) else None
    interrupted = receipt.get("interrupted") if isinstance(receipt, dict) else None

    if rc == 5:
        if (
            PYTEST_ZERO_COLLECTED_REQUIRES_ROW
            and allow_zero_collected
            and isinstance(receipt, dict)
            and receipt.get("rc") == 5
            and type(collected) is int
            and collected == 0
            and (not PYTEST_ZERO_DESELECTED_REQUIRED or (type(deselected) is int and deselected == 0))
            and (not PYTEST_MODULE_SKIP_FAILS_CLOSED or (type(collection_skipped) is int and collection_skipped == 0))
            and type(failed_count) is int and failed_count == 0
            and (not PYTEST_SUBTESTS_SEPARATED or (type(subtests_failed) is int and subtests_failed == 0))
            and type(errors_count) is int and errors_count == 0
            and interrupted is False
        ):
            rc = 0
        elif isinstance(deselected, int) and deselected > 0:
            note = "[unrun] pytest exited 5 with deselected=%d (collected=%r, allow_zero_collected=%s)" % (
                deselected, collected, allow_zero_collected,
            )
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif isinstance(collection_skipped, int) and collection_skipped > 0:
            note = "[unrun] pytest exited 5: module skipped at collection (collection_skipped=%d, collected=%r, allow_zero_collected=%s)" % (
                collection_skipped, collected, allow_zero_collected,
            )
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif (
            interrupted is True
            or (isinstance(failed_count, int) and failed_count > 0)
            or (isinstance(subtests_failed, int) and subtests_failed > 0)
            or (isinstance(errors_count, int) and errors_count > 0)
        ):
            note = "[unrun] pytest exited 5 with failed=%r subtests_failed=%r errors=%r interrupted=%r (collected=%r, allow_zero_collected=%s)" % (
                failed_count, subtests_failed, errors_count, interrupted, collected, allow_zero_collected,
            )
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif type(collected) is int and collected == 0 and not allow_zero_collected:
            note = "[unrun] pytest exited 5: collected=0 requires a rows/script-only.csv (kind=main_only) or rows/skip.csv row"
            stderr = (stderr + "\n" + note).lstrip("\n")
        else:
            note = "[unrun] pytest exited 5 with collected=%r (allow_zero_collected=%s)" % (collected, allow_zero_collected)
            stderr = (stderr + "\n" + note).lstrip("\n")
    elif rc == 0 and PYTEST_RECEIPT_REQUIRED:
        if receipt is None:
            rc = 1
            note = "[unrun] pytest exited 0 without writing receipt (possible forced os._exit)"
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif receipt.get("rc") != 0:
            rec_rc = receipt.get("rc")
            rc = int(rec_rc) if isinstance(rec_rc, int) and rec_rc != 0 else 1
            note = "[unrun] pytest recorded rc=%r before process exited 0 (possible atexit os._exit)" % (rec_rc,)
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif PYTEST_ZERO_DESELECTED_REQUIRED and (type(deselected) is not int or deselected > 0):
            rc = 1
            note = "[unrun] pytest exited 0 with deselected=%r items (filtered run)" % (deselected,)
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif PYTEST_MODULE_SKIP_FAILS_CLOSED and (type(collection_skipped) is not int or collection_skipped > 0):
            rc = 1
            note = "[unrun] pytest exited 0 with collection_skipped=%r (module skipped at collection)" % (collection_skipped,)
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif type(collected) is not int or not isinstance(finished, int) or finished < collected:
            rc = 1
            note = "[unrun] pytest exited 0 after %r/%r collected items (truncated run)" % (finished, collected)
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif (
            type(failed_count) is not int
            or (PYTEST_SUBTESTS_SEPARATED and (type(subtests_failed) is not int or subtests_failed > 0))
            or type(errors_count) is not int
            or type(interrupted) is not bool
            or failed_count > 0
            or errors_count > 0
            or interrupted
        ):
            rc = 1
            note = "[unrun] pytest exited 0 with failed=%r subtests_failed=%r errors=%r interrupted=%r" % (
                failed_count, subtests_failed, errors_count, interrupted,
            )
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif PYTEST_ZERO_COLLECTED_REQUIRES_ROW and collected == 0 and not allow_zero_collected:
            rc = 1
            note = "[unrun] pytest exited 0 with collected=0 (requires a rows/script-only.csv kind=main_only or rows/skip.csv row)"
            stderr = (stderr + "\n" + note).lstrip("\n")
        elif (
            type(passed_count) is not int
            or type(skipped_count) is not int
            or type(xfailed_count) is not int
            or type(xpassed_count) is not int
            or (passed_count + skipped_count + xfailed_count + xpassed_count) != collected
        ):
            rc = 1
            note = "[unrun] pytest receipt mismatch: collected=%r != passed=%r + skipped=%r + xfailed=%r + xpassed=%r" % (
                collected, passed_count, skipped_count, xfailed_count, xpassed_count,
            )
            stderr = (stderr + "\n" + note).lstrip("\n")

    proc = subprocess.CompletedProcess(cmd, rc, res.stdout, stderr)
    proc.receipt = receipt
    return proc


def format_receipt(receipt):
    """Short human-readable per-file receipt for CLI output so shrinking suites are visible even when green."""
    if not isinstance(receipt, dict):
        return "[no-receipt]"
    if receipt.get("script_only"):
        return "[script-only]"
    c = receipt.get("collected")
    parts = ["collected=%s" % ("?" if c is None else c), "passed=%d" % receipt.get("passed", 0)]
    for k in (
        "failed", "skipped", "errors", "xfailed", "xpassed", "deselected", "collection_skipped",
        "subtests_passed", "subtests_failed", "subtests_skipped", "subtests_xfailed", "subtests_xpassed",
    ):
        v = receipt.get(k, 0)
        if v:
            parts.append("%s=%d" % (k, v))
    if receipt.get("interrupted"):
        parts.append("interrupted=1")
    return "[" + " ".join(parts) + "]"


def attempt(path, cwd, timeout, repo=REPO, script_only=None):
    """Run each command for path in cwd; the first failure is the result.
    Pytest runs through the collection-count and receipt hook so collected == 0 passes ONLY when a file
    is explicitly rostered as kind=main_only in rows/script-only.csv and its script run passed; missing,
    clobbered, mismatched, or truncated receipts fail closed."""
    rostered = _default_script_only(repo) if script_only is None else script_only
    cmds = run_commands(path, repo, script_only=rostered)
    ran_script = any("pytest" not in cmd for cmd in cmds)
    has_pytest = any("pytest" in cmd for cmd in cmds)
    so = script_only_for(path, rostered)
    allow_zero_collected = bool(ran_script and so is not None and so.get("kind", "import_exit") == "main_only")
    res = None
    for cmd in cmds:
        if cwd != repo:
            cmd = cmd[:-1] + [os.path.basename(path)]
        if "pytest" in cmd:
            res = _run_pytest_with_receipt(cmd, cwd, timeout, allow_zero_collected=allow_zero_collected)
        else:
            try:
                res = subprocess.run(cmd, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, text=True, timeout=timeout)
            except subprocess.TimeoutExpired as e:
                out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
                res = subprocess.CompletedProcess(cmd, 124, out, "timed out after %ss" % timeout)
            res.receipt = {"script_only": True} if (not has_pytest and res.returncode == 0) else None
        if res.returncode:
            return res
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="print the plan and exit")
    ap.add_argument("--lint", action="store_true", help="run advisory AST lint for import-time/forced exits and exit")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    skips = load_skips()
    script_only = load_script_only()
    run_from_folder = load_run_from_folder() if os.path.isfile(RUN_FROM_FOLDER) else []
    run, skipped = plan(tracked_tests(), workflow_text(), skips)
    if a.list:
        n_ie = 0
        n_mo = 0
        n_rf = 0
        for p in run:
            cmds = run_commands(p, REPO, script_only)
            kinds = "+".join("pytest" if "pytest" in c else "script" for c in cmds)
            notes = []
            so = script_only_for(p, script_only)
            if so is not None:
                so_kind = so.get("kind", "import_exit")
                if so_kind == "import_exit":
                    if kinds == "script":
                        n_ie += 1
                        notes.append("script-only (import_exit): %s; until: %s" % (so["why"], so["until"]))
                    else:
                        notes.append("STALE script-only row (import_exit): no import_time_exit; remove from rows/script-only.csv")
                elif so_kind == "main_only":
                    if kinds == "script+pytest":
                        n_mo += 1
                        notes.append("main_only (collected=0 ok): %s; until: %s" % (so["why"], so["until"]))
                    else:
                        notes.append("STALE script-only row (main_only): no __main__ guard; remove from rows/script-only.csv")
            rf = run_from_folder_for(p, run_from_folder)
            if rf is not None:
                n_rf += 1
                notes.append("from its folder: %s; until: %s" % (rf["why"], rf["until"]))
            note = ("  (" + "; ".join(notes) + ")") if notes else ""
            print("run   %-13s %s%s" % (kinds, p, note))
        for p, r in skipped:
            print("skip  %s  (%s: %s)" % (p, r["kind"], r["why"]))
        print(
            "%d to run (%d import_exit + %d main_only via rows/script-only.csv, %d from folder via rows/run-from-folder.csv), %d skipped by rows/skip.csv"
            % (len(run), n_ie, n_mo, n_rf, len(skipped))
        )
        return 0
    if a.lint:
        unrostered = 0
        total = 0
        for p in run:
            with open(os.path.join(REPO, p), encoding="utf-8") as f:
                findings = lint_test_file(f.read())
            so = script_only_for(p, script_only)
            for rule, lineno, detail in findings:
                total += 1
                if rule == "import_time_exit" and so is not None and so.get("kind", "import_exit") == "import_exit":
                    tag = "rostered"
                else:
                    tag = "WARN"
                    unrostered += 1
                print("%s  %s:%d  %s  %s" % (tag, p, lineno, rule, detail))
        for so in script_only:
            full = os.path.join(REPO, so["path"])
            so_kind = so.get("kind", "import_exit")
            if not os.path.isfile(full):
                total += 1
                unrostered += 1
                print("WARN  %s:1  stale_script_only_row  rostered file missing (kind: %s; until: %s)" % (so["path"], so_kind, so["until"]))
                continue
            with open(full, encoding="utf-8") as f:
                src = f.read()
            if so_kind == "import_exit":
                if not _has_import_time_exit(src):
                    total += 1
                    unrostered += 1
                    print(
                        "WARN  %s:1  stale_script_only_row  rostered import_exit in rows/script-only.csv has no import_time_exit (until: %s)"
                        % (so["path"], so["until"])
                    )
            elif so_kind == "main_only":
                if _has_import_time_exit(src) or not _has_main_guard(src) or _has_pytest_defs(src):
                    total += 1
                    unrostered += 1
                    print(
                        "WARN  %s:1  stale_script_only_row  rostered main_only in rows/script-only.csv is stale (requires __main__ guard, no import_time_exit, no pytest defs; until: %s)"
                        % (so["path"], so["until"])
                    )
        for rf in run_from_folder:
            full = os.path.join(REPO, rf["path"])
            if not os.path.isfile(full):
                total += 1
                unrostered += 1
                print("WARN  %s:1  stale_run_from_folder_row  rostered file missing (until: %s)" % (rf["path"], rf["until"]))
        print("%d lint findings across %d scheduled files (%d unrostered)" % (total, len(run), unrostered))
        return 1 if unrostered else 0
    failed = []
    totals = {
        "collected": 0, "passed": 0, "failed": 0, "skipped": 0, "errors": 0,
        "deselected": 0, "collection_skipped": 0, "subtests_passed": 0, "subtests_failed": 0, "script_only": 0,
    }
    for p in run:
        t0 = time.time()
        so = script_only_for(p, script_only)
        if so is not None and so.get("kind", "import_exit") == "import_exit":
            with open(os.path.join(REPO, p), encoding="utf-8") as f:
                if not _has_import_time_exit(f.read()):
                    print("WARN  stale rows/script-only.csv import_exit entry %s (no import_time_exit; running pytest too)" % p)
        cwd, where = working_dir_for(p, REPO, run_from_folder)
        res = attempt(p, cwd, a.timeout, REPO, script_only)
        rec = getattr(res, "receipt", None)
        if isinstance(rec, dict):
            if rec.get("script_only"):
                totals["script_only"] += 1
            else:
                if isinstance(rec.get("collected"), int):
                    totals["collected"] += rec["collected"]
                    if so is not None and so.get("kind") == "main_only" and rec["collected"] > 0:
                        print("WARN  stale rows/script-only.csv main_only entry %s (collected=%d; remove row)" % (p, rec["collected"]))
                for k in ("passed", "failed", "skipped", "errors", "deselected", "collection_skipped", "subtests_passed", "subtests_failed"):
                    totals[k] += rec.get(k, 0)
        tail = (res.stdout + res.stderr).strip().splitlines()[-1:] or [""]
        print(
            "%s %5.1fs  %-28s  %s%s  %s"
            % ("ok  " if res.returncode == 0 else "FAIL", time.time() - t0, format_receipt(rec), p, where, tail[0][:120])
        )
        if res.returncode:
            failed.append((p, res.stdout + res.stderr))
    for p, log in failed:
        print("\n==== %s\n%s" % (p, log[-4000:]))
    extra = ""
    if totals["deselected"]:
        extra += " deselected=%d" % totals["deselected"]
    if totals["collection_skipped"]:
        extra += " collection_skipped=%d" % totals["collection_skipped"]
    if totals["subtests_passed"]:
        extra += " subtests_passed=%d" % totals["subtests_passed"]
    if totals["subtests_failed"]:
        extra += " subtests_failed=%d" % totals["subtests_failed"]
    print(
        "\n%d run, %d failed, %d skipped by rows/skip.csv (%d script-only; pytest totals: collected=%d passed=%d skipped=%d failed=%d errors=%d%s)"
        % (
            len(run), len(failed), len(skipped), totals["script_only"],
            totals["collected"], totals["passed"], totals["skipped"], totals["failed"], totals["errors"], extra,
        )
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
