# R1 second review: findings R1-A did not report

Method: throwaway git repos under `/tmp/r1-second/c`, running the tree's `tools/review-prepass/prepass.py --root <repo> --base master` (Python 3.13.18, git 2.43.0, Linux). Helper `/tmp/r1-second/h.py`; cases in `/tmp/r1-second/{a,b,d,e,f,g}.py`. "READY" means `READY FOR AI-EDGE REVIEW`, exit 0. Where the steps say "commit", it is on a branch off `master`. Windows was not available; item 9 simulates its stdout encoding.

## False READY / PASS

1. **A touched test file can "pass" without running a test.** Auto-discovery runs `python m/test_a.py` as a script. Without a `__main__` block, or with pytest-style functions, nothing executes and it exits 0.
   Repro: commit `m/test_a.py` with a `unittest.TestCase` whose test calls `self.fail()`, no `__main__` → READY, "1/1 suites passed" (`unittest discover -s m` on the same repo: FAILED). `def test_a(): assert False` → same READY.
   In the tree, an AST scan flags 11 `test_*.py` files that look like this (e.g. `modules/timelines/test_bi_studio_score.py`, `data/examples/gearwell/test_recoupment.py`). I ran `test_bi_studio_score.py` and `test_caption_trial.py` as scripts: exit 0, no output.

2. **Line separators inside a line hide the rest of it.** `run_git` uses text mode (bare `\r` becomes `\n`) and `parse_added_lines` uses `splitlines()` (also splits on `\f`, U+2028, etc.). The tail has no `+` prefix and is dropped.
   Repro, each committed as `a.js`: `x = 1;\rdebugger;` → READY; `x = 1;\fdebugger;` → READY; `var s="a<U+2028>b"; debugger;` → READY. Control `x = 1;\ndebugger;` → HOLD (H11).

3. **One NUL byte disables every added-line rule for a committed file.** git treats it as binary and emits no hunks.
   Repro: commit `a.js` = `debugger;\n// \x00\n` → READY, "0 block, 0 warn across 1 files". Same remedy (`--text`) as R1-A #3, but no config or attribute is needed.

4. **A slow `git diff` is read as "no added lines".** `run_git` turns the 30 s timeout into rc 127, and the caller ignores it.
   Repro: a `git` shim on `PATH` that sleeps 40 s when given `-U0`; commit `a.js` = `debugger;` → after 30 s, READY, "1 changed", C03 `PASS`. Same family as R1-A #1, but here the refs are good and the file list looks right.

5. **Staged content is not checked.** The default mode diffs the base against the working tree, never the index.
   Repro: `git add a.js` containing `debugger;`, then overwrite the file with `ok();` without adding → READY. `git show :a.js` still prints `debugger;`, which is what the next commit records. (R1-A #5 is the `--head` case.)

6. **A path that is deleted in the index but present on disk is never scanned.** The `D` status wins over the untracked `?` (`setdefault`).
   Repro: `a.js` tracked on master; `git rm --cached a.js`, then write `debugger;` into it → READY, "0 live, 1 deleted".

7. **With no `origin`, committing on `master` compares HEAD with itself.** The default base resolves to `master` = HEAD.
   Repro: commit `a.js` = `debugger;` directly on master, run without `--base` → READY, "0 changed". By the code, a checkout where none of the four candidate refs exists also falls back to `HEAD` (not run).

8. **An unterminated quote in a CSV swallows the rest of the file and passes.** `csv.reader` is not strict.
   Repro: `d.csv` = `id,v\n1,"a\n1,b\n2,c,EXTRA\n` → READY, "1/1 CSV files valid". The duplicate key and ragged row are inside one field.

## Environment: crashes, leaks, leftovers

9. **A cp1252 stdout crashes the report** when a finding or path has a character outside cp1252. This is the usual encoding for piped output on Windows.
   Repro: `PYTHONIOENCODING=cp1252`, `a.js` = `debugger; // → next` → `UnicodeEncodeError` traceback at `sys.stdout.write(rendered)`, no header.

10. **The pasteable header prints the secret it caught.**
    Repro: `a.py` = `password = "Zq8rT2mN4vB6xK1p"` → the H08 line ends with the full assignment.
    This also reaches outside the repo: an untracked symlink `notes.py` → `../outside.env` gets the target's `password = "..."` line printed into the header.

11. **`--out` inside the repo makes the tool flag its own report.**
    Repro: with the secret in `a.py`, run `--out review.md`; fix `a.py`; run again → still HOLD, `[BLOCK H08] review.md:27`, quoting the old secret. A third run is READY because the second overwrote the report.

12. **A suite timeout leaves grandchildren running.** Only the direct child is killed.
    Repro (copy of the rows with C05 timeout 3 s): the test script starts a child that sleeps 8 s and writes a marker → HOLD "timed out after 3s" at 3.3 s; the marker appears afterwards.

13. **A mutant timeout leaves a temporary mirror behind.** The pre-pass kills `tools/mutate/run.py`, so its cleanup never runs.
    Repro (C06 timeout 3 s, mutant suite sleeps 20 s) → a new `/tmp/mutate-*` directory remains, holding the mirror of the repo (`m`, `README.md`, `tools`).

14. **An inherited `GIT_DIR` (as in some git hooks) gives a false HOLD.** The environment is passed to suites, and `test_prepass.py`'s temp repos then resolve to the outer repo.
    Repro: branch touching `tools/review-prepass/README.md`: plain run → READY; `GIT_DIR=<repo>/.git` → HOLD, `test_prepass.py` "FAILED (errors=12)". In my run the outer repo's HEAD, commit count and branches were unchanged.

## Routing and paths

15. **Moving a file out of a routed folder runs none of that folder's tests.** Only the new path of a rename is kept.
    Repro: `git mv kernel/q.py lib/q.py`, commit, `--dry-run` → "Suites routed: (none)".

16. **Spaces or quotes in a test path break C05**, because the path goes unquoted into a string that `shlex` splits.
    Repro: `my mod/test_a.py` (valid, passing) → HOLD, "can't open file '.../my'". `sam's/test_a.py` → traceback, `ValueError: No closing quotation`.

17. **`--head` on a branch that is not checked out can give a false HOLD.** Suites are routed from the diff but run against the working tree. The README and the C01 warning say subprocess checks use the working tree; the block for a file that is only on the branch is the new part.
    Repro: branch adds `mod/test_a.py` and `mod/a.py`; on master, `--head feat` → HOLD, C05 "can't open file '.../mod/test_a.py'".

## Smaller

18. **Uppercase extensions are not checked on Linux.** `A.JS` = `debugger;` plus `B.PY` = `def (:` → READY. From the code (`fnmatch`), the hygiene globs would match on Windows, so verdicts would differ by platform.
19. **An untracked file with a leading space is never read** (`line.strip()`). ` a.js` = `debugger;` → READY, listed as `a.js`.
20. **A UTF-8 BOM on a keyed CSV gives a misleading block.** BOM + `id,v` in `tools/dup-scan/patterns.csv` → "missing key column 'id'".
21. **A mistyped `--only` runs nothing and exits 0.** `--only C3` on a branch with `debugger;` → `PARTIAL-PASS (13 skipped, 0 warn)`, rc 0. A caller that reads only the exit code sees success.

## Verdict
Agrees with R1-A: changes requested. The most urgent additions are 1 (tests reported as passed that never ran), 2–3 (bytes that switch off the headline rule) and 10 (secrets copied into a header meant for pasting).
