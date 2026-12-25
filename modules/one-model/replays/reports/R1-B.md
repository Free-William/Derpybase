# R1 review: tools/review-prepass

**Verdict: CHANGES REQUESTED.** Items 1-8 let the tool say `READY FOR AI-EDGE REVIEW` (exit 0) when it should HOLD or fail.

## Setup for the reproductions
Each case runs in a fresh repo (git 2.43.0, Linux): one seed commit on `master`, then branch `feat`, add the file(s), commit, run
`P=/home/user/sm/replay/trees/R1/tools/review-prepass/prepass.py; python3 $P --root .`
Control (observed): `app.js` = `debugger;` gives `HOLD`, H11 at app.js:1, rc=1.
"Observed" means I ran it.

## Findings

1. **A bad `--base` or `--head`, or a non-git `--root`, returns READY with 0 files.**
   Why: a typo in a ref approves everything unchecked. `detect_base_ref` returns an empty SHA and the git failures are ignored (`rc_ns != 0`).
   Repro (observed): `debugger;` committed, then `--base mastr` or `--head nope` gives `READY FOR AI-EDGE REVIEW`, `0 changed`, C01 `PASS`, rc=0. Same for a plain non-git directory holding `app.js`.

2. **User git config or environment silently disables every added-line rule.**
   Why: `diff` is run without `--no-ext-diff`, `--src-prefix` or `--dst-prefix`, and the parser assumes `b/`. All security rules (XSS, eval, shell, secrets, debugger) pass.
   Repro (observed): `git config diff.mnemonicprefix true`, default worktree mode, committed `debugger;` gives C03 `PASS`, READY, rc=0. `GIT_EXTERNAL_DIFF=/bin/true python3 $P --root .` gives the same. (`diff.noprefix true` still held.)

3. **Non-ASCII filenames are skipped by every content check.**
   Why: `--name-status` and `ls-files` C-quote them (`"caf\303\251.js"`), there is no `-z` or `core.quotePath=false`, so the file is never found.
   Repro (observed): `café.js` = `debugger;` and `é.py` = `def f(:` gives C02 `n/a`, C03 `PASS`, READY, rc=0.

4. **An added line starting with `++ ` is read as a file header, and later added lines are filed under a bogus path.**
   Why: the diff line is `+++ i;`. `parse_added_lines` tests `+++ ` before looking at hunk state, so everything after it in that file escapes all rules.
   Repro (observed): `app.js` = `++ i;\ndebugger;\n` gives READY, rc=0. `parse_added_lines` returns `{'i;': [(1, 'debugger;')]}`. (Related, inferred from the `not raw.startswith("+++")` test: a line starting `++x` is dropped and shifts later line numbers.)

5. **The `debugger` rule misses common forms and file types.**
   Why: this is the headline promise ("`debugger;` in added JavaScript"). H11 needs the semicolon and applies only to `*.py|*.js|*.mjs`, case-sensitively.
   Repro (observed), each READY, rc=0: (a) `app.js` with `debugger` on its own line, no semicolon; (b) `a.html` with `<script>debugger;</script>` on separate lines, plus `b.cjs` = `debugger;`; (c) `APP.JS` = `debugger;`. `.ts`, `.jsx` and `.tsx` are not listed either (read from the row, not run).

6. **The test-file exemption also covers production files whose names start with `mutat`.**
   Why: `TEST_FILE_RE` has `mutat[^/]*`, so `mutations.js`, `mutate_state.js` and the like skip every `tests_count=no` security rule.
   Repro (observed): `mutations.js` = `debugger;` gives READY, rc=0.

7. **A NUL byte or a `-diff` attribute hides a source file's added lines, with no warning.**
   Why: git prints "Binary files differ", the parser gets nothing, and C03 counts the file as scanned. The change under review can add the attribute itself.
   Repro (observed): `.gitattributes` = `*.js -diff` plus `app.js` = `debugger;` gives READY. `app.js` = `// \0\ndebugger;\n` also gives READY.

8. **With `--head` equal to the checked-out HEAD, file contents come from the dirty worktree, not the commit.**
   Why: the header and receipt name the commit SHA, but a broken commit passes if it was fixed locally and not committed. No warning appears, because `head_mismatch` is false.
   Repro (observed): commit `a.py` = `def f(:` and `z.md` with byte `\xff`; overwrite both with clean text, uncommitted; `--head HEAD` gives C02 `PASS`, C03 `PASS`, READY, rc=0.

9. **An auto-discovered `test_*.py` that runs no tests is reported as passed.**
   Why: it is executed as a script, so a pytest-style file (or one without `unittest.main()`) exits 0.
   Repro (observed): `p/test_a.py` = `def test_x():\n    assert False` gives C05 `PASS`, `1/1 suites passed`, READY.

10. **`--only` with an unknown ID skips every check and exits 0.**
    Why: a caller or CI job that reads the exit code takes it as a pass.
    Repro (observed): committed `debugger;`, `--only C3` gives `PARTIAL-PASS (13 skipped, 0 warn)`, rc=0.

11. **H10 blocks ordinary Markdown setext headings.**
    Why: `^={7}$` applies to `*` and blocks, so a valid document causes a HOLD.
    Repro (observed): `a.md` = `Heading\n=======\n` gives `BLOCK H10` at a.md:2, rc=1.

12. **H02 blocks a plain comparison.**
    Why: `=` in the pattern also matches the start of `===`, so safe code causes a HOLD.
    Repro (observed): `b.js` = `if (el.innerHTML === x) {}` gives `BLOCK H02`, rc=1.

13. **H08 misses quoted keys and YAML files.**
    Why: the pattern needs `:` or `=` right after the key word, so the JSON/JS-object form passes.
    Repro (observed): `a.js` = `const c = {"password": "hunter2hunter2hunter2"};` and `c.yml` = `password: "hunter2..."` give C03 `PASS`, READY.

14. **A large CSV field crashes the run with a traceback.**
    Why: there is no header or receipt, and `csv.Error` is not turned into a finding.
    Repro (observed): `a.csv` = `a\n` + 140000 `x` gives `_csv.Error: field larger than field limit (131072)` in `check_csv_integrity`.

15. **Output crashes when stdout is not UTF-8.**
    Why: findings echo source text, and Windows redirected output is often cp1252 (that platform claim is inferred).
    Repro (observed): `app.js` = `debugger; // ✓`, `PYTHONIOENCODING=cp1252` gives `UnicodeEncodeError` at the write, so no header.

## What ran, and what did not
- `test_prepass.py`: 15 ran, 0 skipped, OK. `prepass.py check`: ok.
- `tools/mutate/run.py tools/review-prepass`: 14/14 caught, in a `git init` copy at /tmp/r1b/copy. In the tree as given (no `.git`) it stops with "the repository root itself can't be the mutated folder".
- Test the test: deleting row H02, H03, H11 or H16 each turned the suite red.
- dup-scan: 0 new copies. core-line: no new findings.
- Not run: Windows, a shallow clone, the full C05-C13 pass over this commit's own range, a sealed guess, a second fresh-context reviewer.
