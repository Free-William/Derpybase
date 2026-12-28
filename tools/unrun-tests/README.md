# Tests no workflow runs (`tools/unrun-tests`)

A test file that no CI workflow names never runs after its pull request merges, so it can go red on master
unseen. On 2026-12-26 that was over 100 of about 180 `test_*.py` files outside sealed evidence; the fork revival replay had been
failing for five days, and more fail on master today (both in `rows/skip.csv` as known-red, with why).

`unrun.py` finds every tracked `test_*.py` that no step in `.github/workflows/` plainly runs in full. The reading is
strict on purpose, and it reads each workflow with a YAML parser (PyYAML), taking only steps' `run:` scripts in `bash`/`sh`: a file counts only when a command runs the whole of it (`python path/test_x.py`,
`python -m pytest -q a.py b.py`, `python -m unittest test_x`, with `NAME=value` prefixes and interpreter flags such as
`-W ignore` allowed), from the folder the step is in at that point (its `working-directory`, then each `cd` in order,
a subshell's `cd` ending with it). Lines are split the way a shell does (quotes,
comments, operators). The shell comes from the step, its job's or the workflow's `defaults.run`, or the runner
(bash on a plain non-Windows `runs-on`, or one such leg of a `matrix.os`), and the folder the same way; a value
it can't know (an expression, or YAML's `off` read as false) leaves the step out. A command counts only when a green
step proves it ran and passed under bash's `-e`: no `||` or `&` in its list, not early in a pipe unless the step says
`shell: bash` (pipefail), and in an `&&` list either the script's last list or the final command after nothing but
plain `cd`s. Quoted operators stay words, a line ending in `&&`, `||` or `|` continues on the next, a
backslash-newline joins words as bash does, here-document bodies are data, and a list with a redirect credits
nothing. Control flow, functions, subshells or anything unparseable anywhere in a step leave the whole step out.
`-p no:cacheprovider` is the one pytest option with a value it accepts. One here-document shape counts: a lone
`xargs [-t] [-r] [-P N] -n 1 python <<'LIST'` whose body is one plain path per line (xargs fails if any run fails). A `-k` or any other
option it doesn't know, `::name`, loops, `if`, subshells, variables, globs, redirects, a step's title and comments all name
nothing, and after a `cd` it can't follow nothing more in that step counts, so those files stay here. Reading too little only runs a test twice;
reading too much would leave one unrun. Paths compare in git's forward-slash form on every OS. It leaves out the paths in
`rows/skip.csv` (each with its kind and why) and runs the rest from the repository root (and, if that fails, once
more from the test's own folder, for older suites that open rows by a relative path). A file with an
`if __name__ == "__main__":` guard (parsed as Python AST, never regex), or one that checks at import, runs as a
script. A file of `test*` functions (sync, async, imported `test*` names, or top-level callable assignments, matching pytest's default `test` prefix
including camelCase like `testFailure`), `unittest.TestCase` subclasses (including multi-line base lists, imported
aliases, and local subclasses), or plain pytest `Test*` classes (including nested `Test*` classes and imported/assigned `Test*` bindings) trusts the
script-only run **only** when there is a single final `__main__` guard, no star imports, no extra `__name__` references, no unallowed top-level
`Expr` calls before the guard (only docstrings/constants and the row-backed `TOP_LEVEL_ALLOWED_EXPR_CALLS` setup allow list), no unsafe
top-level exits/mutations (including aliased `sys.exit`/`os._exit`/`SystemExit`/`argv`/`excepthook`/`modules`, local helper calls, `NamedExpr`,
meta calls, or rebinds via assignment/deletion/unpacking/import), every statement in its `__main__` guard is a plain top-level
call (an `Expr` whose value is a `Call`), with no prior call that can exit or mutate state (not even `print(...)`
before a test or `unittest.main()`), and each unconditional top-level `test*` function (undecorated, non-generator,
non-exiting including aliases) is called directly by its exact name with constant args (and zero args when callable with zero args), or
every unconditional top-level `TestCase` subclass precedes an exiting, unfiltered, constant-kwarg `unittest.main()`
call. In every other case—bare names, `if`/`try`/`with`/loops/assigns/asserts, lists, helper indirection, comments,
strings, `exit=False`, `pytest.main()`, early exits, `sys.argv` narrowing, late/conditional redefinitions, or plain
pytest `Test*` classes—pytest also runs. Pytest's exit code 5 ("no tests collected") counts as a pass only when a script run
already covered the file. The AST runner's rules and regression cases live as rows in `rows/runner-rules.csv` and
`rows/runner-cases.csv`, checked equal against `unrun.py` by `test_unrun.py`.
A new test file is picked up with no edit here; naming it in its own module's workflow moves it there.

```bash
python tools/unrun-tests/unrun.py --list     # what would run, and why each skipped file is skipped
python tools/unrun-tests/unrun.py            # run them; exit 1 if any fails, with each failure's log
python tools/unrun-tests/test_unrun.py
```

Rows first: the skip list is the only configuration, and the file list is derived from the repository and the
workflows each time, so there is no second copy to drift.

Some of these suites also run in the site's evidence run (`site/evidence.py`), which a box does by hand; this job
runs them on every pull request and master push.
