# One mutation runner

A module proves its tests can fail by breaking its own code on purpose. Here that proof is data: each deliberate break is a row in the module's `mutants.csv`, and one shared runner applies them.

| File in a module | What it holds |
|---|---|
| `mutants.csv` | `file, old, new, why`, and an optional `suite`: `old` must occur exactly once in `file` (a path from the module, `../` allowed). In `old` and `new`, `\n` is a newline and `\\` a backslash. A row's `suite` runs instead of the folder's, so a folder with several test files runs only the one that covers that row |
| `mutate.csv` | `key,value` rows: `suite` (the command, default `python -m unittest`), `timeout` (seconds), `needs` (what a full run wants from the environment), `skips_ok` (skips known to be harmless, such as a check of a vendor's own schema), `links` (`no` makes the mirror one real copy of the repository, for suites that refuse paths reached through a link) |
| `mutate.py` | A short shim, so `python modules/<id>/mutate.py [--only TEXT ...]` still works |

How [`run.py`](run.py) works:

- Each mutant runs in a fresh temporary tree that mirrors the repository through symbolic links. Only the mutated folders are real copies, so modules that import their neighbours still work, and the real source is never edited, even when a run is killed.
- The unmutated suite runs first. If it fails, nothing can be judged, and the run stops with exit code 2. The hand-written runners didn't check this. On 6 December, bi-improve and pbi-blend reported 36 of 36 and 26 of 26 while their suites were already failing before any mutation.
- The unmutated suite must also run without skipping tests, beyond `skips_ok`. A skipped test can't catch anything, so survivors would only mean a missing service. Without Postgres, pbi-blend skips 6 tests and 6 mutants survive. In that case the run stops with exit code 3 and names the skips. `--allow-skips` runs anyway and labels the score PARTIAL.
- **caught:** a check failed.
- **error:** the suite ran and a test raised from the mutated code. This counts as caught, and it's listed so a reviewer can see which mutants the tests notice only through an exception.
- **crash:** a syntax or import error, or no tests ran. A crash is not a catch.
- **timeout**, **survived** and **stale** (the `old` text has moved) also count as not caught.

```
python tools/mutate/run.py modules/green
python tools/mutate/test_run.py
```

Every `modules/*/mutate.py` must be a shim over this runner (a test checks it). A runner that edits the real source can leave a mutant behind when killed, or hand one to a commit staged while it runs: on 2026-12-30 that put rule R24's mutant on master through PR 170 (PR 186 put it back).

Standard library only.
