#!/usr/bin/env python3
"""Run every tracked test_*.py that no CI workflow names (see README.md). Skips come from rows/skip.csv."""
import argparse
import ast
import csv
import os
import posixpath
import re
import shlex
import subprocess
import sys
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SKIP = os.path.join(HERE, "rows", "skip.csv")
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
# runs the whole file (python path/test_x.py, python -m pytest a.py b.py, python -m unittest test_x), from the
# folder the step is in at that point (its working-directory, then each cd in order). Anything else (a -k or other
# option with a value, ::name, quoting, loops, variables, a test named only in a step's title or a comment) leaves
# the file to this runner. Reading too little only runs a test twice; reading too much would leave one unrun.
SPLIT = re.compile(r"&&|\|\||[;|\n]")
PYTHON = re.compile(r"python(3(\.\d+)?)?$")
SAFE_FLAGS = {"pytest": {"-q", "-qq", "-v", "-vv", "-x", "-ra", "-rA", "--no-header"},
              "unittest": {"-v", "-q", "-f", "-b", "-c", "--verbose", "--quiet", "--failfast", "--buffer"},
              "script": set()}
ENV = re.compile(r"[A-Za-z_]\w*=\S*$")
PY_FLAGS = {"-u", "-B", "-I", "-O", "-OO", "-E", "-s", "-S", "-P"}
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


def workflow_steps(text):
    """(step, folder, shell) for every step of every YAML document in text, as a YAML parser reads it. Each comes
    from the step, else its job's defaults.run, else the workflow's; the shell, failing those, from the runner
    (bash on a plain non-Windows runs-on). None means this reading can't know it. A document that doesn't parse
    names nothing. A bare list of steps, or one step, also reads (for tests), as bash from the repo root."""
    try:
        docs = list(yaml.safe_load_all(text))
    except yaml.YAMLError:
        return []
    out = []
    for doc in docs:
        if isinstance(doc, list):
            jobs = [({"runs-on": "ubuntu-latest"}, doc)]
        elif isinstance(doc, dict) and isinstance(doc.get("jobs"), dict):
            jobs = [(j, j.get("steps") or []) for j in doc["jobs"].values() if isinstance(j, dict)]
        elif isinstance(doc, dict) and "run" in doc:
            jobs = [({"runs-on": "ubuntu-latest"}, [doc])]
        else:
            continue
        for job, job_steps in jobs:
            runs_on = job.get("runs-on")
            if isinstance(runs_on, str) and re.fullmatch(r"\$\{\{\s*matrix\.os\s*\}\}", runs_on.strip()):
                matrix = ((job.get("strategy") or {}).get("matrix") or {}) if isinstance(job.get("strategy"), dict) else {}
                legs = matrix.get("os") if isinstance(matrix, dict) else None
                runs_on = next((o for o in legs if isinstance(o, str) and "$" not in o and "windows" not in o.lower()),
                               None) if isinstance(legs, list) else None  # one plain non-Windows leg is enough
            plain = isinstance(runs_on, str) and "$" not in runs_on and "windows" not in runs_on.lower()
            for st in job_steps if isinstance(job_steps, list) else []:
                if not (isinstance(st, dict) and isinstance(st.get("run"), str)):
                    continue
                own = {"defaults": {"run": {k: st[k] for k in ("working-directory", "shell") if k in st}}}
                folder = first(run_default(own, "working-directory"), run_default(job, "working-directory"),
                               run_default(doc, "working-directory"))
                shell = first(run_default(own, "shell"), run_default(job, "shell"), run_default(doc, "shell"))
                if shell == "bash":
                    shell = "bash-explicit"  # bash --noprofile --norc -eo pipefail {0}
                out.append((st, "" if folder is MISSING else folder,
                            ("bash" if plain else None) if shell is MISSING else shell))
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
        m = HEREDOC.search(re.sub(SHELL_COMMENT, "", line))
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


def runs(words):
    """The paths (relative to the step's folder) a command plainly runs in full; none if anything is unclear."""
    while words and ENV.match(words[0]):
        words = words[1:]  # NAME=value prefixes
    if not words or not PYTHON.match(posixpath.basename(words[0])) and words[0] != "pytest":
        return []
    i, kind = 1, "script"
    if words[0] == "pytest":
        kind = "pytest"
    else:
        while i < len(words) and words[i] in PY_FLAGS or words[i:i + 1] and words[i] in PY_VALUE_FLAGS:
            i += 2 if words[i] in PY_VALUE_FLAGS else 1  # the interpreter's own options (-W ignore, -u, ...)
        if words[i:i + 2] in (["-m", "pytest"], ["-m", "unittest"]):
            kind, i = words[i + 1], i + 2
    out, rest = [], list(words[i:])
    while rest:
        w = rest.pop(0)
        if kind == "pytest" and w in ("-p", "-pno:cacheprovider") and (w != "-p" or rest[:1] == ["no:cacheprovider"]):
            rest = rest[1:] if w == "-p" else rest  # turning the cache plugin off changes nothing that runs
            continue
        if w.startswith("-"):
            if w in SAFE_FLAGS[kind] or (kind == "pytest" and w.startswith("--tb=")):
                continue
            return []  # an option this reading does not know may select part of what runs: count nothing
        if kind == "unittest" and MODULE_NAME.fullmatch(w):
            out.append(w + ".py")
        elif TEST_FILE.fullmatch(w):
            out.append(w)
        elif kind != "script":
            return []  # ::name, a folder, a pattern: not plainly whole files
        if kind == "script":
            break  # the rest are the script's own arguments
    return out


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


def named_in_workflows(path, text):
    """True when some step plainly runs the whole test file at path, so that its failure fails the step (see the
    reading above). Paths compare in git's forward-slash form on every OS."""
    for step, here, shell in workflow_steps(text):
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
                        return True
            if opaque:
                if any(c and c[0] in ("cd", "pushd", "popd") for _, p in members for c in p):
                    here = None
                continue
            if ending == "&" or any(op not in ("", "&&") for op, _ in members):
                if any(w and w[0] in ("cd", "pushd", "popd") for _, p in members for w in p):
                    here = None
                continue  # || or a background job: a failure may be swallowed or never seen
            # Under bash -e a failure inside an && list stops the step only in its final pipeline, or anywhere in
            # it when it is the script's last list (its status becomes the script's). A pipeline's status is its
            # last command's unless the step says shell: bash (pipefail).
            # A green step means every member ran only on the script's last list; elsewhere only a final pipeline
            # after nothing but plain cds (an earlier member that fails would skip it silently).
            heads_cd = all(len(p) == 1 and p[0] and plain_cd(p[0]) for _, p in members[:-1])
            for i, (_, pipe) in enumerate(members):
                decides = last or (i == len(members) - 1 and heads_cd)
                if len(pipe) == 1 and pipe[0] and pipe[0][0] in ("cd", "pushd", "popd"):
                    here = posixpath.normpath(posixpath.join(here, pipe[0][1])) if here is not None and plain_cd(pipe[0]) else None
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
                    for t in runs(words):
                        if posixpath.normpath(posixpath.join(here, t)) == path:
                            return True
    return False


def plan(tests, text, skips):
    run, skipped = [], []
    for p in tests:
        if named_in_workflows(p, text):
            continue
        r = skip_for(p, skips)
        (skipped.append((p, r)) if r else run.append(p))
    return run, skipped


TEST_PREFIX = "test"
CLASS_PREFIX = "Test"
GUARD_UNCERTAIN_NODES = (
    "If", "Try", "TryStar", "With", "AsyncWith", "For", "AsyncFor", "While", "Match",
    "FunctionDef", "AsyncFunctionDef", "ClassDef", "ExceptHandler",
)
_GUARD_UNCERTAIN_TYPES = tuple(getattr(ast, n) for n in GUARD_UNCERTAIN_NODES if hasattr(ast, n))
_FINALBODY_UNSAFE_TYPES = _GUARD_UNCERTAIN_TYPES + (ast.Return, ast.Raise, ast.Break, ast.Continue)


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


def _collect_module_defs(stmts, top_idx=None):
    """Collect module-scope (def_node, top_idx) for functions and classes, tracking each top-level statement index."""
    funcs, classes = [], []
    for i, s in enumerate(stmts):
        idx = i if top_idx is None else top_idx
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.append((s, idx))
        elif isinstance(s, ast.ClassDef):
            classes.append((s, idx))
        elif isinstance(s, ast.If):
            groups = (s.orelse,) if _is_main_guard(s) else (s.body, s.orelse)
            for grp in groups:
                f, c = _collect_module_defs(grp, idx)
                funcs.extend(f)
                classes.extend(c)
        elif isinstance(s, ast.Try) or (hasattr(ast, "TryStar") and isinstance(s, ast.TryStar)):
            for grp in (s.body, s.orelse, s.finalbody):
                f, c = _collect_module_defs(grp, idx)
                funcs.extend(f)
                classes.extend(c)
            for h in s.handlers:
                f, c = _collect_module_defs(h.body, idx)
                funcs.extend(f)
                classes.extend(c)
        elif isinstance(s, (ast.With, ast.AsyncWith)):
            f, c = _collect_module_defs(s.body, idx)
            funcs.extend(f)
            classes.extend(c)
    return funcs, classes


def _is_safe_unittest_main(call, ut_mods, ut_main_names):
    """True only for an unrestricted, exiting unittest.main(...) AST call (no exit=False, no module/defaultTest filter)."""
    if not isinstance(call, ast.Call) or call.args:
        return False
    parts = _dotted_name(call.func)
    is_ut = (
        (len(parts) == 2 and parts[0] in ut_mods and parts[1] == "main")
        or (len(parts) == 1 and parts[0] in ut_main_names)
    )
    if not is_ut:
        return False
    for kw in call.keywords:
        if kw.arg is None:
            return False
        if kw.arg == "exit" and not (isinstance(kw.value, ast.Constant) and kw.value.value is True):
            return False
        if kw.arg in ("module", "defaultTest", "argv", "testRunner", "testLoader"):
            return False
    return True


def _is_exit_call(node):
    return isinstance(node, ast.Call) and _dotted_name(node.func) in (
        ["exit"], ["quit"], ["sys", "exit"], ["os", "_exit"],
    )


def _is_exit_stmt(stmt):
    """True for an unconditional raise or sys.exit/exit/quit/os._exit call that terminates before later statements."""
    if isinstance(stmt, ast.Raise):
        return True
    if isinstance(stmt, ast.Expr) and _is_exit_call(stmt.value):
        return True
    return False


def _guard_is_uncertain(stmts):
    """True when a __main__ guard contains any branch, try/except, with, loop, match, or nested def/class."""
    for s in stmts:
        for node in ast.walk(s):
            if isinstance(node, _GUARD_UNCERTAIN_TYPES):
                return True
    return False


def _stmts_run_unittest_main(stmts, ut_mods, ut_main_names):
    """True when straight-line stmts unconditionally execute a safe unittest.main(...) call."""
    if _guard_is_uncertain(stmts):
        return False
    for s in stmts:
        if _is_exit_stmt(s):
            return False
        if isinstance(s, (ast.Expr, ast.Assign)) and _is_safe_unittest_main(s.value, ut_mods, ut_main_names):
            return True
    return False


def _definite_calls_in_expr(expr, out):
    """Record names definitely called (`ast.Call` with `ast.Name` func) when evaluating expr unconditionally."""
    if expr is None:
        return
    if isinstance(expr, ast.Call):
        if isinstance(expr.func, ast.Name):
            out.add(expr.func.id)
        _definite_calls_in_expr(expr.func, out)
        for arg in expr.args:
            _definite_calls_in_expr(arg, out)
        for kw in expr.keywords:
            _definite_calls_in_expr(kw.value, out)
        return
    if isinstance(expr, ast.BoolOp):
        if expr.values:
            _definite_calls_in_expr(expr.values[0], out)
        return
    if isinstance(expr, ast.IfExp):
        _definite_calls_in_expr(expr.test, out)
        return
    if isinstance(expr, ast.Compare):
        _definite_calls_in_expr(expr.left, out)
        if expr.comparators:
            _definite_calls_in_expr(expr.comparators[0], out)
        return
    if isinstance(expr, ast.Lambda):
        return
    if isinstance(expr, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
        if expr.generators:
            _definite_calls_in_expr(expr.generators[0].iter, out)
        return
    for child in ast.iter_child_nodes(expr):
        if isinstance(child, ast.expr):
            _definite_calls_in_expr(child, out)


def _is_clean_finally(stmts, local_funcs):
    """True when a finally block only performs non-exiting cleanup (no control flow, return, raise, exit, or local calls)."""
    for s in stmts:
        for node in ast.walk(s):
            if isinstance(node, _FINALBODY_UNSAFE_TYPES):
                return False
            if _is_exit_call(node):
                return False
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in local_funcs:
                return False
    return True


def _definite_calls_in_stmts(stmts, local_funcs, allow_clean_finally=False):
    """Names definitely called along straight-line execution of stmts (stops at any branch, return, raise, or exit)."""
    out = set()
    for s in stmts:
        if isinstance(s, (ast.Expr, ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Assert, ast.Delete)):
            for child in ast.iter_child_nodes(s):
                if isinstance(child, ast.expr):
                    _definite_calls_in_expr(child, out)
            if _is_exit_stmt(s):
                break
        elif isinstance(s, (ast.Return, ast.Raise)):
            for child in ast.iter_child_nodes(s):
                if isinstance(child, ast.expr):
                    _definite_calls_in_expr(child, out)
            break
        elif isinstance(s, (ast.Pass, ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)):
            continue
        elif (
            allow_clean_finally
            and isinstance(s, ast.Try)
            and not s.handlers
            and not s.orelse
            and _is_clean_finally(s.finalbody, local_funcs)
        ):
            out.update(_definite_calls_in_stmts(s.body, local_funcs, allow_clean_finally=True))
        else:
            break
    return out


def _reachable_from_main(tree, main_guards, all_funcs, ut_mods, ut_main_names):
    """Synchronous function names definitely called from straight-line __main__ execution (no dead branches or bare refs)."""
    sync_func_map = {f.name: f for f in all_funcs if isinstance(f, ast.FunctionDef)}
    all_func_names = {f.name for f in all_funcs}

    seed_calls = set()
    guard_set = {id(g) for _, g in main_guards}
    for s in tree.body:
        if id(s) in guard_set:
            if not _guard_is_uncertain(s.body):
                seed_calls.update(_definite_calls_in_stmts(s.body, all_func_names, allow_clean_finally=False))
                if _stmts_run_unittest_main(s.body, ut_mods, ut_main_names) or any(_is_exit_stmt(x) for x in s.body):
                    break
        elif isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Pass)):
            continue
        elif isinstance(s, (ast.Expr, ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Assert, ast.Delete)):
            for child in ast.iter_child_nodes(s):
                if isinstance(child, ast.expr):
                    _definite_calls_in_expr(child, seed_calls)
            if _is_exit_stmt(s):
                break
        elif isinstance(s, ast.Raise):
            break

    reached, queue = set(), list(seed_calls)
    while queue:
        name = queue.pop()
        if name in reached:
            continue
        reached.add(name)
        if name in sync_func_map:
            queue.extend(_definite_calls_in_stmts(sync_func_map[name].body, all_func_names, allow_clean_finally=True))
    return reached


def _analyze_test_file(body):
    """Inspect a test file via AST: return (has_main, guard_uncertain, test_funcs, ut_classes, pytest_classes, runs_ut_main, reached)."""
    tree = ast.parse(body)
    ut_mods, ut_main_names, tc_names = set(), set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "unittest" or (alias.name.startswith("unittest.") and alias.asname is None):
                    ut_mods.add(alias.asname or "unittest")
                elif alias.name in ("unittest.case", "unittest.async_case") and alias.asname:
                    ut_mods.add(alias.asname)
        elif isinstance(node, ast.ImportFrom) and node.module in ("unittest", "unittest.case", "unittest.async_case"):
            for alias in node.names:
                if alias.name == "main":
                    ut_main_names.add(alias.asname or "main")
                elif alias.name in ("TestCase", "IsolatedAsyncioTestCase"):
                    tc_names.add(alias.asname or alias.name)

    main_guards = [(i, n) for i, n in enumerate(tree.body) if _is_main_guard(n)]
    func_entries, class_entries = _collect_module_defs(tree.body)
    all_funcs = [f for f, _ in func_entries]
    all_classes = [c for c, _ in class_entries]
    class_max_idx = {}
    for c, idx in class_entries:
        class_max_idx[c.name] = max(class_max_idx.get(c.name, -1), idx)

    # Default pytest collects any function starting with `test` (e.g. test_x, testFailure, test).
    test_funcs = [f.name for f in all_funcs if f.name.startswith(TEST_PREFIX)]

    # Fixed point for unittest.TestCase subclasses (including wrapped base lists, aliases, and local inheritance).
    ut_classes = set()
    changed = True
    while changed:
        changed = False
        for c in all_classes:
            if c.name in ut_classes:
                continue
            for base in c.bases:
                parts = _dotted_name(base)
                if not parts:
                    continue
                if (
                    (len(parts) == 1 and (parts[0] in tc_names or parts[0] in ut_classes))
                    or (len(parts) >= 2 and parts[0] in ut_mods and parts[-1] in ("TestCase", "IsolatedAsyncioTestCase"))
                ):
                    ut_classes.add(c.name)
                    changed = True
                    break

    # Classes defining (or locally inheriting) test* methods (both pytest and unittest match the `test` prefix).
    has_test_method = {
        c.name
        for c in all_classes
        if any(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith(TEST_PREFIX) for m in c.body)
    }
    changed = True
    while changed:
        changed = False
        for c in all_classes:
            if c.name in has_test_method:
                continue
            for base in c.bases:
                parts = _dotted_name(base)
                if len(parts) == 1 and parts[0] in has_test_method:
                    has_test_method.add(c.name)
                    changed = True
                    break

    # Plain pytest test classes (or subclasses of external bases with test methods) that unittest.main() will not run.
    pytest_classes = [
        c.name
        for c in all_classes
        if c.name not in ut_classes
        and (
            (c.name.startswith(CLASS_PREFIX) and (c.name in has_test_method or bool(c.bases)))
            or (c.name in has_test_method and bool(c.bases))
        )
    ]

    guard_uncertain = any(_guard_is_uncertain(g.body) for _, g in main_guards)
    # unittest.main() only discovers TestCase classes already defined before its guard executes, with no earlier exit.
    early_top_exit = next((i for i, s in enumerate(tree.body) if _is_exit_stmt(s)), None)
    last_ut_class_idx = max((class_max_idx[name] for name in ut_classes), default=-1)
    runs_ut_main = False
    for gi, g in main_guards:
        if early_top_exit is not None and gi >= early_top_exit:
            break
        if _guard_is_uncertain(g.body):
            break
        if _stmts_run_unittest_main(g.body, ut_mods, ut_main_names):
            runs_ut_main = gi > last_ut_class_idx
            break
        if any(_is_exit_stmt(s) for s in g.body):
            break
    reached = _reachable_from_main(tree, main_guards, all_funcs, ut_mods, ut_main_names) if main_guards else set()
    return bool(main_guards), guard_uncertain, test_funcs, ut_classes, pytest_classes, runs_ut_main, reached


def run_commands(path, repo=REPO):
    """How to run a file, from the repository root as the workflows do. A file with its own __main__ block, or
    one that checks at import time, runs as the script it was written as. pytest also runs it when the script
    would leave tests out: any control flow/handler in __main__, any test* function not definitely called from
    __main__, any plain pytest Test* class, or TestCases without an unconditional unittest.main() after their
    definition. Over-running is safe; leaving tests out is not."""
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        body = f.read()
    try:
        has_main, guard_uncertain, funcs, ut_classes, pytest_classes, runs_ut_main, reached = _analyze_test_file(body)
    except SyntaxError:
        return [[sys.executable, path]]
    has_tests = bool(funcs or ut_classes or pytest_classes)
    if not has_main:
        script, pytest = not has_tests, has_tests
    else:
        uncalled = [n for n in funcs if n not in reached]
        script = True
        pytest = bool(
            (has_tests and guard_uncertain)
            or uncalled
            or pytest_classes
            or (ut_classes and not runs_ut_main)
        )
    out = []
    if script:
        out.append([sys.executable, path])
    if pytest:
        out.append([
            sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "-W", "error::pytest.PytestUnhandledCoroutineWarning", path,
        ])
    return out


def attempt(path, cwd, timeout, repo=REPO):
    """Run each command for path in cwd; the first failure is the result. pytest's "no tests collected" (5)
    counts as a pass only when a script run already covered the file."""
    cmds = run_commands(path, repo)
    ran_script = any("pytest" not in cmd for cmd in cmds)
    res = None
    for cmd in cmds:
        if cwd != repo:
            cmd = cmd[:-1] + [os.path.basename(path)]
        try:
            res = subprocess.run(cmd, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            return subprocess.CompletedProcess(cmd, 124, out, "timed out after %ss" % timeout)
        if res.returncode == 5 and "pytest" in cmd and ran_script:
            res = subprocess.CompletedProcess(cmd, 0, res.stdout, res.stderr)
        if res.returncode:
            return res
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="print the plan and exit")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    run, skipped = plan(tracked_tests(), workflow_text(), load_skips())
    if a.list:
        for p in run:
            print("run   %s" % p)
        for p, r in skipped:
            print("skip  %s  (%s: %s)" % (p, r["kind"], r["why"]))
        print("%d to run, %d skipped by rows/skip.csv" % (len(run), len(skipped)))
        return 0
    failed = []
    for p in run:
        t0 = time.time()
        res, where = attempt(p, REPO, a.timeout), ""
        if res.returncode:
            # Some older suites open their rows by a path relative to their own folder; try them there too.
            again = attempt(p, os.path.join(REPO, os.path.dirname(p)), a.timeout)
            if again.returncode == 0:
                res, where = again, " (from its folder)"
        tail = (res.stdout + res.stderr).strip().splitlines()[-1:] or [""]
        print("%s %5.1fs  %s%s  %s" % ("ok  " if res.returncode == 0 else "FAIL", time.time() - t0, p, where, tail[0][:120]))
        if res.returncode:
            failed.append((p, res.stdout + res.stderr))
    for p, log in failed:
        print("\n==== %s\n%s" % (p, log[-4000:]))
    print("\n%d run, %d failed, %d skipped by rows/skip.csv" % (len(run), len(failed), len(skipped)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
