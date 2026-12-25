# R1 review: tools/review-prepass (commit 0e437406)

Method: throwaway git repos under /tmp/r1a running the tree's `prepass.py --root <repo> --base master` (git 2.43.0); helper `/tmp/r1a/h.py`, cases in `/tmp/r1a/{a,b,c,d}.py`. "READY" below means `READY FOR AI-EDGE REVIEW`, exit 0.

Baseline on a copy of the tree: 15/15 tests pass, 14/14 mutants caught, `prepass.py check` ok, and the pre-pass on its own change (all checks incl. dup-scan and core-line) says READY. The problems are in cases the tests don't cover.

## Findings (most severe first)

1. **An unresolvable `--base` or `--head` gives READY with 0 files checked.** `detect_base_ref` returns an empty SHA, git diff failures are ignored (`if rc_ns == 0`), and C01 is hard-coded to PASS.
   *Why:* a typo, or a ref not fetched in CI, approves anything.
   *Repro:* branch commits `a.js` = `debugger;`. `--base master` → HOLD (H11). `--base mastre` → READY, "0 changed". `--base master --head nosuch` → READY, "0 changed".

2. **Non-ASCII filenames are never scanned.** `--name-status`, `ls-files` and `+++` headers are read without `-z` / `core.quotePath=false`, so the path is a quoted octal string; `read_target_bytes` finds no file and every check silently `continue`s.
   *Why:* blocking hygiene, syntax and CSV checks are all bypassed, and the file is still counted as scanned.
   *Repro:* `café.js` = `debugger;`, committed or untracked → READY, C03 "0 block, 0 warn across 1 files".

3. **The user's git diff config, or the repo's attributes, turns off added-line rules.** The diff is run without `--src-prefix/--dst-prefix`, `--no-ext-diff`, `--no-textconv` or `--text`; `parse_added_lines` assumes `b/`.
   *Why:* `diff.mnemonicprefix=true` is a common setting; with it, no added-line rule fires in worktree mode.
   *Repro:* `git config diff.mnemonicprefix true`, `a.js` = `debugger;` → READY. `diff.noprefix=true` with `b/a.js` → READY. `.gitattributes` `*.js -diff` added with the file → READY.

4. **Added lines starting with `++` are misparsed.** `+++x` is skipped as if it were a header, and `++ x` (diff line `+++ x`) is taken as a new file name, so every later added line in that file is attributed to a non-existent path and dropped.
   *Why:* blocking sinks pass.
   *Repro:* `a.js` = ``++i; debugger;`` → READY. `a.js` = "let s = `\n++ x\n`;\ndebugger;\n" → READY.

5. **`--head <checked-out commit>` checks the dirty working tree, not that commit.** `read_target_bytes` reads from disk whenever `head_sha == HEAD`.
   *Why:* the header names the commit SHA, but syntax, byte and CSV results (and receipt file hashes) come from uncommitted edits. Tests also run on the dirty tree, and no dirty flag or warning is shown.
   *Repro:* commit `a.py` = `def (:` and a ragged `d.csv`, fix both without committing, `--base master --head HEAD` → READY, "1/1 Python files clean", "1/1 CSV files valid".

6. **`debugger` is missed in ordinary JavaScript.** H11 requires `;` and applies only to `*.py|*.js|*.mjs`.
   *Why:* this is the headline example in the brief. A semicolon-less statement is valid JS, and inline scripts in `.html` are common here (H02/H03 do cover `.html`).
   *Repro:* each of these alone → READY: `a.js` `debugger`; `a.js` `debugger // x`; `p.html` `<script>debugger;</script>`; `c.cjs` `debugger;`; `a.ts` `debugger;`.

7. **The test-file exemption is too broad.** `TEST_FILE_RE` includes `mutat[^/]*`, so any file whose name starts with "mutat" skips every `tests_count=no` rule (XSS, eval, secrets, SQL, debugger).
   *Why:* `mutations.js` is a normal name for production code (e.g. GraphQL).
   *Repro:* `mutations.js` = `debugger;` → READY.

8. **False positives that block.** (a) H02: the `\s*` before the empty-string lookahead backtracks, so `el.innerHTML = '';` (with spaces) is flagged, while `el.innerHTML='';` is not. (b) H02 also matches the comparison `el.innerHTML === x`. (c) H10 `^={7}$` treats a Markdown setext underline as a merge conflict marker.
   *Why:* HOLD on correct code pushes people to skip the check.
   *Repro:* those three lines in `a.js`, `b.js`, `c.md` → HOLD, 3 blocks (H02, H02, H10).

9. **H02's `unless` `esc\(` matches inside other identifiers.**
   *Why:* an unescaped sink passes.
   *Repro:* `el.innerHTML = desc(x);` → READY.

10. **A suites.csv route suppresses discovery of sibling tests, even when it runs only one file.** `routed_dirs` blocks auto-discovery for that directory.
    *Why:* S02 runs only `modules/derpish/test_derpish.py`, so `test_booking_merge.py`, `test_receipt_replay.py`, `test_ticketing.py` and the other top-level tests there never run when `derpish.py` changes. This contradicts the README's "plus auto-discovery of local test_*.py". S15 (apps/rowapp) is single-file too.
    *Repro:* append a line to `modules/derpish/derpish.py`, `--dry-run` → "1 suite(s): ... test_derpish.py".

11. **A merge check that could not run is reported as PASS.** Any `merge-tree` exit code other than 0 or 1 sets "unavailable", and C01 stays PASS with no warning.
    *Why:* READY even though conflict status is unknown (unrelated histories here; git older than 2.38 should behave the same, not tested).
    *Repro:* `--base master --head <orphan branch>` → READY, "Merge-tree vs base: unavailable".

12. **A large CSV field crashes the tool.** `csv.reader` errors are not caught.
    *Why:* no review header is produced for a legitimate data row.
    *Repro:* touched `a.csv` with a 140,000-character field → traceback, `_csv.Error: field larger than field limit (131072)`, exit 1.

## Verdict
**Changes requested.** 1–5 let the gate say READY (or vouch for a commit) without having checked the content; 6 misses the named target case.
