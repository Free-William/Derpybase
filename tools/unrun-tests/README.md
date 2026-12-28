# Tests no workflow runs (`tools/unrun-tests`)

A test file that no CI workflow names never runs after its pull request merges, so it can go red on master
unseen. On 2026-12-26 that was over 100 of about 180 `test_*.py` files outside sealed evidence; the fork revival replay had been
failing for five days, and more fail on master today (both in `rows/skip.csv` as known-red, with why).

`unrun.py` finds every tracked `test_*.py` whose path no file in `.github/workflows/` mentions (by repo path, by
folder/file, or by a bare name under a step's `working-directory`), leaves out the paths in `rows/skip.csv` (each with
its kind and why), and runs the rest from the repository root (and, if that fails, once more from the test's own
folder, for older suites that open rows by a relative path): a file with a `__main__` block, or one that runs its
checks at import, runs as a script; a file of bare test functions or TestCases with no runner of its own goes
through pytest. A new test file is picked up with no edit here; naming it in its own module's workflow moves it there.
Checks with other names (mutation runners, `check_*.py` scripts) that no workflow names join through
`rows/extra.csv`, one row each with a why; a row naming a file that's gone is an error.

```bash
python tools/unrun-tests/unrun.py --list     # what would run, and why each skipped file is skipped
python tools/unrun-tests/unrun.py            # run them; exit 1 if any fails, with each failure's log
python tools/unrun-tests/test_unrun.py
```

Rows first: the skip list is the only configuration, and the file list is derived from the repository and the
workflows each time, so there is no second copy to drift.

Some of these suites also run in the site's evidence run (`site/evidence.py`), which a box does by hand; this job
runs them on every pull request and master push.
