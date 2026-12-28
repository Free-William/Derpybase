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
`rows/skip.csv` (each with its kind and why) and chooses each file's working directory **before** execution:
every file runs from the repository root except exact legacy subfolder paths explicitly rostered in
`rows/run-from-folder.csv` (with `why` and `until`), which run once from their own folder (no blind failure-triggered
retry that could drop failing parameters, skip an empty parameter set, or mask a first-run failure). Static AST inspection never suppresses pytest: only exact paths explicitly rostered in `rows/script-only.csv`
(each with a `why` and an `until` column pointing at moving its import-time exit behind `if __name__ == "__main__":`)
whose file still lints `import_time_exit` run script-only; stale rows lose exemption at runtime and fail CI/lint.
Workflow/job/step `env`, shell exports/assignments, and inline `PYTEST_ADDOPTS` withhold pytest coverage credit during
discovery, and the runner strips any inherited `PYTEST_ADDOPTS` from its own pytest subprocess. Every other
file runs pytest once in an isolated subprocess with a private temp receipt file (kept out of stdout and `__main__`
globals; hooks `pytest_keyboard_interrupt`, `pytest_deselected`, `pytest_collectreport`, `pytest_collection_finish`,
and `pytest_runtest_logreport`)
and clean `sys.argv = [target]`, plus `-W error:async def functions are not natively supported`.
Unrostered files with a `__main__` guard or without static pytest symbols run as a script first and then via pytest;
pure-pytest files (test symbols with no `__main__` guard) run pytest only so uncollectable classes fail closed on exit 5.
Pytest exit code 5 ("no tests collected") counts as a pass **only** after a passing script run **and** when the
collection hook recorded `collected == 0`, `deselected == 0`, `collection_skipped == 0`, `failed == 0`, `errors == 0`,
and `interrupted == False` (distinct from
`None`/unknown or `> 0`, so `pytest.exit(returncode=5)` after partial collection, `pytest.ini` deselection filters, and
module-level `pytest.skip(allow_module_level=True)` / `pytest.importorskip` fail closed with explicit diagnostics).
Exit code 0 also requires a complete, unfiltered, clean receipt (`receipt["rc"] == 0`, `deselected == 0`,
`collection_skipped == 0`, `finished >= collected`, `failed == 0`, `errors == 0`, and `interrupted == False`, failing
closed on accidental `atexit`/`Thread` `os._exit(0)`, deselection filters, `pytest.exit(returncode=0)` truncation,
and `pytest.exit(returncode=0)` during teardown or fixture finalizers while preserving the original pytest `rc` in the
receipt). Every run line and the final summary print per-file
and total `collected` / `passed` counts (and any `deselected` / `collection_skipped` / `interrupted`) so shrinking suites are visible
even when green. An advisory AST lint (`--lint`) flags import-time exits (suggesting `rows/script-only.csv` or a
`__main__` guard), `os._exit` calls, stale `rows/script-only.csv` entries, and missing `rows/run-from-folder.csv`
entries without ever trusting AST to skip pytest. The runner's rules and regression cases live as rows in
`rows/runner-rules.csv`, `rows/script-only.csv`, `rows/run-from-folder.csv`, and `rows/runner-cases.csv`, checked equal against `unrun.py` by `test_unrun.py`.
A new test file is picked up with no edit here; naming it in its own module's workflow moves it there.

```bash
python tools/unrun-tests/unrun.py --list     # what would run (with mode and script-only rows), and why each skipped file is skipped
python tools/unrun-tests/unrun.py --lint     # advisory AST lint for import-time exits and os._exit calls
python tools/unrun-tests/unrun.py            # run them; exit 1 if any fails, printing per-file collected/passed receipts
python tools/unrun-tests/test_unrun.py
```

Rows first: `rows/skip.csv`, `rows/script-only.csv`, and `rows/run-from-folder.csv` are the only suite configuration, and the file list is derived
from the repository and the workflows each time, so there is no second copy to drift.

Some of these suites also run in the site's evidence run (`site/evidence.py`), which a box does by hand; this job
runs them on every pull request and master push.
