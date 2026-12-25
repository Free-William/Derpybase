# R1-B findings

Observed with `python3 repro.py` in this directory. Each case starts with an empty Git commit, adds one file in a second commit, then runs prepass with `--base HEAD~1 --head HEAD` unless specified. Control `a.js` containing only `debugger;` returned HOLD, H11 line 1.

1. **Hunk lines confused with headers** (prepass.py 317–341). Add `++ x;` then `debugger;` to a.js. Git emits `+++ x;`, which switches the parser to a nonexistent path. READY. A single line `++x; debugger;` also returns READY. With `++x;` then `debugger;`, H11 reports line 1 instead of 2.
2. **Quoted paths lost** (collect_git_context). Add `é.js` containing `debugger;` with default Git path quoting. READY. The status path becomes `"/303/251.js"`, so C03 misses the file.
3. **Unknown revisions pass** (collect_git_context, C01). Add the control file, then replace either ref with `missing`. Both runs return READY with zero changed files and C01 PASS.
4. **Diff failures silently discard additions** (collect_git_context). In the control case, simulate a timeout by returning `(127, "", "timeout")` from run_git only for `diff -U0`. C03 PASS and READY despite a.js being listed.
5. **Commit checks read dirty disk bytes** (read_target_bytes). Commit `if :` in a.py, then overwrite it locally with `pass` without committing. Explicit `--head HEAD` returns C02 PASS and READY for the broken commit.
6. **Invalid CSV accepted** (check_csv_integrity). Commit a.csv with `a,b` then `1,"foo` (unclosed quote), or `a,` then `1,2` (blank header cell). Both return C04 PASS and READY.
7. **CSV size exception escapes** (check_csv_integrity). Commit a.csv with header `a` and one field of 131073 x characters. The runner raises `_csv.Error: field larger than field limit (131072)` without a verdict.

Expectations SHA-256 `029e0080930fc107f79c10d40013f1d9a44705961330d80dc52948c7873f83ef`. Unverified here: external ratchets and mutation suites absent from the export.
