# Tests no workflow runs (`tools/unrun-tests`)

A test file that no CI workflow names never runs after its pull request merges, so it can go red on master
unseen. On 2026-12-26 that was over 100 of about 180 `test_*.py` files outside sealed evidence; the fork revival replay had been
failing for five days, and more fail on master today (both in `rows/skip.csv` as known-red, with why).

`unrun.py` finds every tracked `test_*.py` that no step in `.github/workflows/` plainly runs in full. The reading is
strict on purpose, and it reads each workflow with a YAML parser (PyYAML), taking only steps' `run:` scripts in `bash`/`sh`: a file counts only when a command runs the whole of it (`python path/test_x.py` with no trailing script arguments,
`python -m pytest -q a.py b.py`, `python -m unittest test_x`, with `NAME=value` prefixes and interpreter flags such as
`-W ignore` allowed), from the folder the step is in at that point (its `working-directory`, then each `cd` in order,
a subshell's `cd` ending with it). Lines are split the way a shell does (quotes,
comments, operators). The shell comes from the step, its job's or the workflow's `defaults.run`, or the runner
(bash on a plain non-Windows `runs-on`, or one such leg of a `matrix.os`), and the folder the same way; a value
it can't know (an expression, or YAML's `off` read as false) leaves the step out. A command counts only when a green
step proves it ran and passed under bash's `-e`: no `||` or `&` in its list, not early in a pipe unless the step says
`shell: bash` (pipefail), and in an `&&` chain only when the chain ends the script. A failed or skipped
`cd` in an earlier chain leaves the following working directory unknown. Interpreter flags `-O` and `-OO`
are excluded from workflow credit because optimized Python strips `assert` statements. Quoted operators stay words, a line ending in `&&`, `||` or `|` continues on the next, a
backslash-newline joins words as bash does, here-document bodies are data, and a list with a redirect credits
nothing. Control flow, functions, subshells or anything unparseable anywhere in a step leave the whole step out.
`-p no:cacheprovider` is the one pytest option with a value it accepts. One here-document shape counts: a lone
`xargs [-t] [-r] [-P N] -n 1 python <<'LIST'` whose body is one plain path per line (xargs fails if any run fails). Any trailing arguments after a direct `python path/test_x.py` script (such as `-k`, `Suite.test_one`, `--fast`, or positional counts), a `-k` or any other
option it doesn't know, `::name`, loops, `if`, subshells, variables, globs, redirects, a step's title and comments all name
nothing, and after a `cd` it can't follow nothing more in that step counts, so those files stay here. Runner kind (`pytest`, `unittest`, `script`) is preserved through workflow discovery: when `-m unittest` is the only matching runner for an existing file, coverage credit requires pure `unittest.TestCase` coverage (at least one `TestCase` `test*` method, no standalone `test*` functions, module-level `test_*` bindings/imports, non-`TestCase` or nested `Test*` classes, star imports, or unawaited `async def test*` methods on a plain `TestCase`), so mixed or pytest-only files keep pytest fallback while pure `TestCase` suites and separate complete `pytest` steps still get credit. Reading too little only runs a test twice;
reading too much would leave one unrun. Paths compare in git's forward-slash form on every OS.

Workflow/job/step `env`, shell exports/assignments, inline `PYTEST_ADDOPTS`, and earlier-step `GITHUB_ENV` or
`${{ github.env }}` writes of `PYTEST_ADDOPTS` within a job withhold pytest coverage credit during discovery (this
conservative check can match comments and misses indirect writes), and the runner strips any inherited `PYTEST_ADDOPTS`
from its own pytest subprocess. Job and step `if:` conditions withhold coverage credit unless both levels omit `if:` or specify a provably true
condition (`true`, `success()`, or `always()`, with or without `${{ ... }}`), and — keeping job IDs within each
workflow document — every scalar or list `needs:` prerequisite is transitively live (an explicit `if: always()`
overrides skipped prerequisites only on a valid acyclic `needs:` graph; missing, malformed, or cyclic `needs:` are
conservatively excluded). Conditional steps still track possible `GITHUB_ENV` `PYTEST_ADDOPTS` writes for later steps
while independent unconditional steps keep coverage credit.

Only a workflow that runs on pull requests can vouch for a test, because this runner runs on every pull request: a
workflow document whose `on:` lacks `pull_request` (push-only, schedule, `workflow_dispatch`, or
`pull_request_target`, which runs the base branch's code) credits nothing. A `pull_request` `types:` list must keep
`opened` and `synchronize`, a `branches:` filter must name `master`, `*` or `**` after its last negative pattern (even
an unrelated exclusion such as `!release/**` withholds credit until one follows), and any `branches-ignore:` withholds
credit. `paths:` filters still credit: a change outside the paths can break such a test unseen (a known, narrower gap).
A job or step with `continue-on-error` set to anything but `false` or the constant `${{ false }}` credits nothing
either, since a failing test there fails nothing; other expressions, strings (even `"false"`), null and 0 leave the test to fallback
(cases in `rows/continue-on-error.csv`). Steps with tolerated failures still count as possible environment writers. Every committed workflow must declare `on:`; a fixture with no `on:` reads as before.
These rules are rows in `rows/runner-rules.csv` (`pull_request_event_credit`, `pull_request_branches_credit`,
`continue_on_error_withholds_credit`).

It leaves out the paths in `rows/skip.csv` (each with its `kind` and `why`) and chooses each file's working directory
**before** execution: every file runs from the repository root except exact legacy subfolder paths explicitly rostered
in `rows/run-from-folder.csv` (with `why` and `until`), which run once from their own folder (no blind failure-triggered
retry that could drop failing parameters, skip an empty parameter set, swap parameter contents with identical filenames,
or mask a first-run failure).

`run_commands` replaces PR 3's static `__main__` reading with a direct rule:
- **Always run pytest** in an isolated subprocess with a private temp receipt file (kept out of stdout and `__main__`
  globals; hooks `pytest_keyboard_interrupt`, `pytest_deselected`, `pytest_collectreport` for both failed and skipped
  collection reports, `pytest_collection_finish`, and `pytest_runtest_logreport`), clean `sys.argv = [target]`, and
  `-W error:async def functions are not natively supported`.
- **Also run the script** for files with a real top-level AST `if __name__ == "__main__":` guard, and require **both**
  runs to pass (because some files test only inside `__main__`).
- **Explicit `rows/script-only.csv` rows** (`path,kind,why,until`) have two kinds:
  - `import_exit` (the 7 module-scope `sys.exit` files that crash pytest on import with internal error 3): run
    script-only while `lint_test_file` still reports `import_time_exit`; a stale row loses its exemption at runtime and
    fails `--lint` and CI.
  - `main_only` (the 4 `__main__`-only files that run their checks inside `__main__` and collect 0 pytest items): run
    both script and pytest, and authorize pytest `collected == 0` (exit 5) only after the script passes with
    `deselected == 0`, `collection_skipped == 0`, `failed == 0`, `errors == 0`, and `interrupted == False`. A stale
    `main_only` row (missing `__main__` guard, `import_time_exit`, or pytest tests collected) fails `--lint` and CI.
- **Receipt integrity:** exit 0 requires a complete, unfiltered, clean receipt where `receipt["rc"] == 0`,
  `deselected == 0`, `collection_skipped == 0`, `finished >= collected`, `failed == 0`, `subtests_failed == 0`,
  `errors == 0`, `interrupted == False`, `collected == passed + skipped + xfailed + xpassed`, and `collected > 0`
  (unless rostered `main_only` after a passing script run). Pytest 9+ `SubtestReport` and `pytest-subtests`
  `SubTestReport` outcomes are tallied separately (`subtests_passed`, `subtests_failed`, `subtests_skipped`,
  `subtests_xfailed`, `subtests_xpassed`) so subtests never inflate top-level `passed` or `finished` counts, while any
  failed subtest (`subtests_failed > 0`) still fails closed on both exit 0 and exit 5. `"collected 0"` (whether pytest
  exit 5 or a hook-overridden exit 0) fails closed unless a `rows/skip.csv` or `rows/script-only.csv` (`kind=main_only`)
  row explicitly authorizes it.

Every run line and the final summary print per-file and total `collected` / `passed` counts (and any `deselected` /
`collection_skipped` / `interrupted`) so shrinking suites are visible even when green. An advisory AST lint (`--lint`)
flags import-time exits, `os._exit` calls, stale `rows/script-only.csv` entries (both `import_exit` and `main_only`),
and missing `rows/run-from-folder.csv` entries without ever trusting AST to skip pytest. The runner's rules and
regression cases live as rows in `rows/runner-rules.csv`, `rows/script-only.csv`, `rows/run-from-folder.csv`,
`rows/runner-cases.csv`, and `rows/collection-error-cases.csv`, checked equal against `unrun.py` by `test_unrun.py`.
A new test file is picked up with no edit here; naming it in its own module's workflow moves it there.

```bash
python tools/unrun-tests/unrun.py --list     # what would run (with mode and roster rows), and why each skipped file is skipped
python tools/unrun-tests/unrun.py --lint     # advisory AST lint for import-time exits, os._exit calls, and stale rows
python tools/unrun-tests/unrun.py            # run them; exit 1 if any fails, printing per-file collected/passed receipts
python tools/unrun-tests/test_unrun.py
```

Rows first: `rows/skip.csv`, `rows/script-only.csv`, and `rows/run-from-folder.csv` are the only suite configuration, and the file list is derived
from the repository and the workflows each time, so there is no second copy to drift.

Some of these suites also run in the site's evidence run (`site/evidence.py`), which a box does by hand; this job
runs them on every pull request and master push.
