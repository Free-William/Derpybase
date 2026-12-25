# Code Review Findings — Commit `0e437406` (`tools/review-prepass`)

All findings below are **observed** by running `tools/review-prepass/prepass.py` and `test_prepass.py` against real temporary git repositories on Python 3.13.15 / Git 2.56.0 unless explicitly labeled **inferred** or **unverified**.

Baseline test run (observed): `prepass.py check` exited 0 (`ok: rows valid (checks.csv=13, suites.csv=18, hygiene.csv=16, csv_rules.csv=8, ai_edges.csv=7, header_sections.csv=5)`), and `test_prepass.py -v` ran 15 tests with 0 skips (`OK`). `tools/mutate/run.py` was not executed directly against the full repository tree (**unverified**).

---

## High-Severity Bugs (False-READY / Silent Bypass / Crash)

### 1. `parse_added_lines` misparses added lines starting with `++` — allows bypassing all added-line hygiene checks (including `debugger;`), corrupts line numbers, and allows cross-file finding spoofing
- **Location:** `tools/review-prepass/prepass.py:311-333` (`parse_added_lines`)
- **Bug:**
  - `parse_added_lines` checks `if raw.startswith("+++ "):` unconditionally (even inside a hunk) to switch `cur_file`, and checks `if raw.startswith("+") and not raw.startswith("+++"):` to record added lines.
  - Because `git diff -U0` prefixes every added line with `+`:
    1. Any added line starting with `++ ` (e.g., valid JS `++ x;` or `++ /dev/null`) appears in the diff as `+++ x;` (or `+++ /dev/null`), overwriting `cur_file` to `"x;"` (not in `ctx["live_files"]`) or `None`. Every subsequent added line in the file is silently dropped from all `added_line` rules in `C03`.
    2. Any added line starting with `++` without a space (e.g., valid JS `++x; debugger;`) appears as `+++x; debugger;`, fails `not raw.startswith("+++")`, is silently skipped, and does **not** increment `cur_line`, shifting all subsequent finding line numbers in the hunk by `-1`.
    3. An added line `++ b/<other-live-file>` in a non-JS file (e.g. `app/notes.txt`) redirects subsequent added lines to `<other-live-file>`, causing false findings on an unrelated clean file.
- **Reproduction (observed):**
  - Case 1a: Commit `app/ui.js` with:
    ```js
    let x = 0;
    ++ x;
    debugger;
    eval(userInput);
    el.innerHTML = userInput;
    ```
    Run `prepass.run_prepass(root, base="master", head="HEAD", only=["C01", "C03"])`.
    **Observed output:** `ok=True`, `findings=[]` (all three blockers `H11`, `H03`, `H02` missed).
  - Case 1b: Commit `app/ui.js` with:
    ```js
    let x = 0;
    ++x; debugger;
    eval(z);
    ```
    **Observed output:** `findings=[('H03', 2, '... — eval(z);')]` — `debugger;` on line 2 was skipped, and `eval(z);` on line 3 was misreported as line 2.
  - Case 1c: Commit clean `app/clean.js` (`let ok = 1;\n`) and `app/notes.txt` (`++ b/app/clean.js\n@@ -1,0 +1 @@\ndebugger;\n`).
    **Observed output:** `ok=False`, `findings=[{'severity': 'block', 'rule': 'H11', 'path': 'app/clean.js', 'line': 2, ...}]`.
- **Fix:** Track hunk state (header vs body using the `+N,M` hunk line counts from `@@ -a,b +c,d @@`) and only parse `diff --git` / `+++ ` outside a hunk body; inside a hunk body, accept every line starting with `+` without checking `not raw.startswith("+++")`.

---

### 2. Non-ASCII filenames are mangled by default `core.quotePath=true` + `.replace("\\", "/")` — completely bypasses `C02`, `C03`, and `C04`
- **Location:** `tools/review-prepass/prepass.py:216-225`, `233-239`, `245-251`, `317-324`
- **Bug:**
  - `git diff --name-status`, `git diff -U0`, and `git ls-files --others` are invoked without `-c core.quotepath=false` (or `-z`).
  - By default Git quotes non-ASCII paths using C-style octal escapes (e.g., `"app/caf\303\251.js"`).
  - `collect_git_context` then executes `rel = parts[-1].replace("\\", "/")`, corrupting the octal escapes into `'\"app/caf/303/251.js\"'`.
  - Because the corrupted path ends with `"` instead of `.py`/`.csv` and does not exist on disk, `C02` and `C04` report `n/a`, `read_target_bytes` returns `None`, `parse_added_lines` fails to strip `b/` from `"b/..."` and mismatches `live_files`, and `C03` reports `PASS` with 0 findings. The same happens for untracked non-ASCII files in `worktree_mode`.
- **Reproduction (observed):**
  - Commit `app/café.js` (`debugger;\neval(x);\n`), `app/café.py` (`def broken(\n`), and `data/café.csv` (`a,b\n1\n`).
  - Run `prepass.run_prepass(root, base="master", head="HEAD", only=["C01", "C02", "C03", "C04"])`.
  - **Observed output:**
    ```
    changed_files= ['"app/caf/303/251.js"', '"app/caf/303/251.py"', '"data/caf/303/251.csv"']
    ok= True findings= []
    checks= [('C01', 'PASS', '3 changed (3 live, 0 deleted), merge-tree: clean'),
             ('C02', 'n/a', 'no matching paths'),
             ('C03', 'PASS', '0 block, 0 warn across 3 files'),
             ('C04', 'n/a', 'no matching paths')]
    ```
  - Untracked `app/café.js` (`debugger;\n`) in worktree mode: `changed= ['"app/caf/303/251.js"']`, `ok=True`, `findings=[]`.
- **Fix:** Pass `-c core.quotepath=false` (and `-z` for `--name-status` / `ls-files --others`) to `git`.

---

### 3. Invalid `--base`, invalid `--head`, or non-git `--root` silently falls back to an empty diff and exits `0` with `READY FOR AI-EDGE REVIEW`
- **Location:** `tools/review-prepass/prepass.py:186-251`, `731-743`
- **Bug:**
  - When `--base` does not resolve, `detect_base_ref` returns `(requested, "")`; `diff_base = merge_base or base_sha or "HEAD"` silently falls back to `"HEAD"`, producing an empty diff against `HEAD`.
  - When `--head` does not resolve, `head_sha` is `""`; `git diff --name-status diff_base ""` exits 128, which is ignored (`if rc_ns == 0:`), leaving `status_map = {}`.
  - When `--root` is not a git repo, all git commands fail and `status_map = {}`.
  - In all three cases `merge_clean` stays `"n/a"`, `C01` returns `PASS`, all other checks report `n/a`, `verdict` is `"READY FOR AI-EDGE REVIEW"`, and CLI exits `0`.
- **Reproduction (observed):**
  - Commit `app/ui.js` with `debugger;\n` on branch `feat` off `master`.
  - `prepass.run_prepass(root, base="nonexistent", head="HEAD")` -> `ok=True`, `verdict='READY FOR AI-EDGE REVIEW'`, `changed=[]`.
  - `prepass.run_prepass(root, base="master", head="nonexistent")` -> `ok=True`, `verdict='READY FOR AI-EDGE REVIEW'`, `changed=[]`.
  - `prepass.run_prepass(non_git_dir, base="master", head="HEAD")` -> `ok=True`, `verdict='READY FOR AI-EDGE REVIEW'`, `changed=[]`.
- **Fix:** Fail `C01` (blocking) whenever `root` is not a git repo, `--base` or `--head` fails to resolve, or `git diff` returns a non-zero exit code.

---

### 4. Git diff user config (`diff.mnemonicPrefix=true`, `diff.noprefix=true`, `diff.external`) silently bypasses all added-line hygiene rules (`C03`)
- **Location:** `tools/review-prepass/prepass.py:245-251`, `317-324`
- **Bug:**
  - `collect_git_context` runs `git diff -U0 --no-color` without `--no-ext-diff`, `--src-prefix=a/`, `--dst-prefix=b/` (or `-c diff.noprefix=false -c diff.mnemonicPrefix=false`).
  - With `diff.mnemonicPrefix=true`, worktree-mode `git diff` outputs `+++ w/app/ui.js`; `parse_added_lines` only strips `b/`, leaving `cur_file = "w/app/ui.js"`, which does not match `live_files` (`"app/ui.js"`).
  - With `diff.noprefix=true`, a file under `b/ui.js` produces `+++ b/ui.js`, and `parse_added_lines` strips `b/` to `"ui.js"`, mismatching `live_files` (`"b/ui.js"`).
  - With `diff.external` set, `git diff` invokes the external diff tool instead of unified diff output.
- **Reproduction (observed):**
  - `git config diff.mnemonicPrefix true`, edit `app/ui.js` with `debugger;\neval(x);\n`, run `prepass.run_prepass(root, base="master", only=["C03"])`:
    **Observed output:** `hdr=['+++ w/app/ui.js']`, `ok=True`, `findings=0`.
  - `git config diff.noprefix true`, commit `b/ui.js` with `debugger;\n`, run `prepass.run_prepass(root, base="master", head="HEAD", only=["C03"])`:
    **Observed output:** `ok=True`, `findings=[]`.
  - `git config diff.external echo`, commit `app/ui.js` with `debugger;\n`, run `prepass.run_prepass(root, base="master", head="HEAD", only=["C03"])`:
    **Observed output:** `ok=True`, `findings=[]`.
- **Fix:** Pass `--no-ext-diff --src-prefix=a/ --dst-prefix=b/` (and `-c diff.mnemonicPrefix=false -c diff.noprefix=false`) to `git diff`.

---

### 5. `read_target_bytes` reads the dirty working tree instead of committed `HEAD` when `--head HEAD` is requested
- **Location:** `tools/review-prepass/prepass.py:336-358`, `626-633`
- **Bug:**
  - `read_target_bytes` checks `if ctx["worktree_mode"] or not ctx["head_mismatch"]:` and reads from disk.
  - When `--head HEAD` is explicitly passed (`worktree_mode=False`, `head_mismatch=False`) in a dirty working tree, `C02` (syntax), `C03` (`file_bytes`), `C04` (CSV), and `compute_receipt` all read the uncommitted working tree instead of `git show HEAD:<path>`, while `compute_receipt` hardcodes `"worktree_dirty": False`.
  - Uncommitted local edits can mask committed `SyntaxError`s, invalid UTF-8, or ragged CSVs in `HEAD` (or hide deleted-on-disk committed files).
- **Reproduction (observed):**
  - Commit `app/bad.py` (`def broken(\n`) and `data/bad.csv` (`a,b\n1\n`) to `HEAD`.
  - Overwrite both in the working tree with valid files (without committing).
  - Run `prepass.run_prepass(root, base="master", head="HEAD", only=["C01", "C02", "C04"])`.
  - **Observed output:** `ok=True`, `worktree_dirty=True`, `findings=[]` (`C02` and `C04` both pass on the broken `HEAD` commit).
- **Fix:** Read from disk only when `ctx["worktree_mode"]` is `True`; when `not ctx["worktree_mode"]`, always read from `git show <head_sha>:<rel_path>`.

---

### 6. Unhandled `csv.Error` in `check_csv_integrity` crashes `prepass.py` on large CSV fields (> 128 KB)
- **Location:** `tools/review-prepass/prepass.py:475` (`rows = list(csv.reader(io.StringIO(text)))`)
- **Bug:**
  - `csv.reader` is called with the default `csv.field_size_limit()` (131,072 bytes) and without catching `csv.Error`.
  - Any touched CSV containing a field larger than 128 KB (or a NUL byte on Python < 3.11, **inferred**) crashes the entire pre-pass with an uncaught `_csv.Error` traceback instead of recording a `C04` finding or handling the file cleanly.
- **Reproduction (observed):**
  - Commit `data/huge.csv` containing `b"a,b\n1," + b"x" * 200000 + b"\n"`.
  - Run `prepass.run_prepass(root, base="master", head="HEAD", only=["C04"])`.
  - **Observed output:** Uncaught exception `_csv.Error: field larger than field limit (131072)`.
- **Fix:** Wrap `csv.reader` in `try ... except csv.Error as exc:` (and optionally raise `csv.field_size_limit` or report a structured `C04` finding).

---

### 7. Security & hygiene rule bypasses in `rows/hygiene.csv` and `TEST_FILE_RE`
- **Locations:** `tools/review-prepass/rows/hygiene.csv:3,6,12,13`, `tools/review-prepass/prepass.py:42`
- **Bugs (all observed):**
  1. **`H11` (`debugger;`) misses valid JS `debugger` without semicolon, `<script>debugger;</script>` in HTML, and production files matching `mutat*`:**
     - `H11` regex `\bdebugger\s*;` requires a trailing semicolon, missing valid ASI JavaScript (`function f() {\n  debugger\n  return 1\n}`).
     - `H11` `applies_to` is `*.py|*.js|*.mjs`, omitting `*.html` (unlike `H02`/`H03`/`H04` which all include `*.html`).
     - `TEST_FILE_RE` matches `mutat[^/]*`, so any production file named e.g. `app/mutate_state.js` or `app/mutator.py` is classified as a test file (`is_test=True`) and exempted from all `tests_count=no` blocking rules (`H01`–`H09`, `H11`–`H13`).
     - **Observed reproduction:** Commit `app/asi.js` (`function f() {\n  debugger\n  return 1\n}\n`), `app/page.html` (`<script>debugger;</script>\n`), and `app/mutate_state.js` (`debugger;\neval(x);\nel.innerHTML = userInput;\n`). Run `only=["C03"]` -> `ok=True`, `findings=[]`.
  2. **`H02` (DOM XSS) has multiple trivial bypasses:**
     - `unless` contains `esc\(` with no leading `\b`, so `unesc(userInput)` and `desc(userInput)` both match `esc\(` and bypass `H02`.
     - `unless` applies to the entire line, so `el.innerHTML = esc(safe) + userInput;` bypasses `H02`.
     - The negative lookahead `(?!['"`]\s*['"`])` does not require matching quote pairs or end-of-expression: without a space after `=`, `el.innerHTML="" + userInput;`, `el.innerHTML='' + userInput;`, `el.innerHTML="'" + userInput;`, and `el.innerHTML=" " + userInput;` all bypass `H02`!
     - **Observed reproduction:** Commit `app/xss.js` and `app/xss2.js` with all lines above -> `ok=True`, `findings=[]` for every one of them.
  3. **`H05` (SQL string interpolation) misses the most common SQL injection patterns:**
     - `['"][^'"]*['"]` cannot cross embedded single quotes inside double-quoted SQL, and `f['"]` misses `F"..."` / `rf"..."` / `fr"..."`.
     - **Observed reproduction:** Commit `app/sql.py` containing:
       ```python
       cur.execute("SELECT * FROM u WHERE name = '" + user + "'")
       cur.execute("SELECT * FROM u WHERE role='admin' AND id=" + uid)
       cur.execute("SELECT * FROM u WHERE name = '{}'".format(user))
       cur.execute(F"SELECT * FROM u WHERE id={uid}")
       cur.execute(rf"SELECT * FROM u WHERE id={uid}")
       ```
       Run `only=["C03"]` -> `ok=True`, `findings=[]` (all 5 missed).
  4. **`H12` (`open()` without `encoding=`) is bypassed by filenames made of letters in `[rwxat+b]`:**
     - `(?!.*['"][rwxat+]*b[rwxat+]*['"])` matches `"bar"`, `"tab"`, `"bat"`, etc. as binary modes.
     - **Observed reproduction:** Commit `app/io.py` with `open("bar", "r").read()` and `open("tab").read()` -> 0 `H12` findings.
  5. **`H10` (conflict markers) false-positives on valid Markdown Setext headings:**
     - `={7}$` blocks any Markdown file containing a 7-character `=======` heading underline (`Heading\n=======\n`).
     - **Observed reproduction:** Commit `docs/guide.md` with `Heading\n=======\nBody text\n` -> `ok=False`, blocked by `H10`.

---

## Medium-Severity Bugs (Routing, Validation, Verdicts, Portability)

### 8. Unquoted paths in `route_suites_and_mutants` and `C06` break on paths containing spaces
- **Location:** `tools/review-prepass/prepass.py:539`, `551`, `574`, `794`
- **Bug:** Auto-discovered test file paths (`"python -W error::SyntaxWarning %s" % rel`), directory paths (`-s %s`), and mutant directories (`"python tools/mutate/run.py %s..." % m["dir"]`) are interpolated without `shlex.quote()` and then parsed with `shlex.split(..., posix=True)`. Any space in the path splits it into multiple argv tokens and breaks `C05`/`C06`.
- **Reproduction (observed):**
  - Commit passing `my pkg/test_ok.py` -> `C05` fails: `can't open file '.../my'`.
  - Commit `my mod/mutants.csv` + `my mod/a.py` -> `C06` fails: `tools/mutate/run.py` receives `sys.argv[1:] == ['my', 'mod']`.

---

### 9. `C05` skip detection (`SKIP_RE.search`) misses skipped tests when `0 skipped` appears earlier in output
- **Location:** `tools/review-prepass/prepass.py:44`, `767-771`
- **Bug:** `SKIP_RE.search(combined)` only inspects the first match. If a test prints `0 skipped` (or `skipped=0`) to stdout before unittest finishes with `OK (skipped=1)` on stderr, `n_sk` evaluates to `0` and the skipped test goes unreported. (Compare `tools/mutate/run.py:402`, which sums `SKIPS.findall(out)`.)
- **Reproduction (observed):** Commit `pkg/test_sk.py` with one test printing `'helper: 0 skipped'` and another decorated with `@unittest.skip('no db')`. Run `only=["C05"]` -> `C05 status=PASS`, `findings=[]`.

---

### 10. `validate_rows` / `load_table` crashes on ragged rows, silently drops extra columns, accepts empty `match` regexes, and ignores `warn_strict`, `timeout=0`, and unknown `header_sections.csv` sections
- **Location:** `tools/review-prepass/prepass.py:61-67`, `74-140`, `rows/suites.csv`
- **Bug:**
  - `load_table` uses `dict(zip(header, r))` without checking `len(r) == len(header)`:
    - Extra columns are silently truncated and pass `validate_rows`.
    - Ragged (short) rows omit keys and crash `validate_rows` with `KeyError: 'kind'` on `checks.csv` (and similarly on `hygiene.csv` / `header_sections.csv`) instead of returning validation errors.
  - `suites.csv` column `warn_strict` is neither validated in `validate_rows` nor ever read anywhere in `prepass.py`.
  - Empty `match` in `hygiene.csv` passes `validate_rows` (since `if pat:` skips compiling empty strings) and then matches every line at runtime.
  - `header_sections.csv` `section` is never validated against `{"summary", "checks", "findings", "scope", "ai_edge"}` (typos silently disappear from output), and `checks.csv` `timeout=0` passes `isdigit()`.
- **Reproduction (observed):**
  - Append `S99,foo/*,python foo.py,.,,bogus_warn_strict,valid four word why,EXTRA_COL` to `suites.csv` -> `validate_rows` returns `[]`.
  - Append `C99,99,cat` to `checks.csv` -> `validate_rows` raises uncaught `KeyError: 'kind'`.
  - Append `H99,hygiene,block,added_line,*.py,,,,no,empty match regex is accepted` to `hygiene.csv` -> `validate_rows` returns `[]`.
  - Append `HS99,99,nonexistent_section,Ghost,always,Unknown section name passes validation` to `header_sections.csv` and `timeout=0` row to `checks.csv` -> `validate_rows` returns `[]`.

---

### 11. Verdict inconsistencies: `--dry-run` hides blocking failures in `verdict`, and a failing `blocks=no` check yields `READY FOR AI-EDGE REVIEW`
- **Location:** `tools/review-prepass/prepass.py:834-845`
- **Bug:**
  1. `if dry_run:` precedes `elif blocking_failures:`. Because `C01`–`C04` still run during `--dry-run`, a blocking failure in `C03` produces `report["ok"] == False` (CLI exit `1`) alongside `verdict == "DRY-RUN"`.
  2. When a check has `blocks="no"` and fails, its findings still have `"severity": "block"`, so neither `blocking_failures` (requires `r["blocks"]`) nor `warnings_list` (requires `severity == "warn"`) includes it. `verdict` becomes `"READY FOR AI-EDGE REVIEW"` even though the check has `status == "FAIL"` and `[BLOCK ...]` findings.
- **Reproduction (observed):**
  - Commit `app/ui.js` (`debugger;\n`), run `dry_run=True` -> `ok=False`, `verdict='DRY-RUN'`.
  - Set `blocks=no` on `C03` in `checks.csv`, run on `app/ui.js` (`debugger;\n`) -> `ok=True`, `verdict='READY FOR AI-EDGE REVIEW'`, `C03='FAIL'`, `findings=[{'severity': 'block', 'rule': 'H11', ...}]`.

---

### 12. `route_suites_and_mutants` routing gaps: substring collision skips tests, deletions skip auto-discovered tests, and subdirectories under `unittest discover` run twice
- **Location:** `tools/review-prepass/prepass.py:532-555`
- **Bugs (all observed):**
  1. Line 537 checks `any(rel in s["cmd"] for s in suites)`. A root-level `test_run.py` is a substring of `"python -W error::SyntaxWarning tools/mutate/test_run.py"` (`S13`), so touching both `tools/mutate/x.py` and `test_run.py` silently skips `test_run.py` even when it fails.
  2. `touched_dirs` is derived from `live` rather than `changed`. Deleting `pkg/helper.py` without editing another file in `pkg/` skips auto-discovery of `pkg/test_h.py` (`suites=[]`, `C05=n/a`), even though `pkg/test_h.py` now fails on `ImportError`. (Similarly, `if not d: continue` skips root-level `test_*.py` when a root-level non-test `.py` file is edited.)
  3. `covered_dirs` checks exact equality `parent in covered_dirs`, not prefix/descendant containment, so `kernel/sub/test_s.py` is run both by `S01` (`unittest discover -s kernel`) and again as `auto-test-file`.

---

### 13. `repo_tool` script-existence guard breaks when a Python command includes flags (e.g. `-W` or `-m`)
- **Location:** `tools/review-prepass/prepass.py:803-806`
- **Bug:** `script_path = parts[1] if len(parts) > 1 and parts[0] in ("python", "python3") else ""` assumes `parts[1]` is always a file path. Any `repo_tool` command like `python -W error::SyntaxWarning tool.py` or `python -m pkg.check` checks `os.path.isfile(os.path.join(root, "-W"))`, gets `False`, and silently marks the check `n/a: -W not present in root`.
- **Reproduction (observed):** Add `C99,...,repo_tool,...,python -W error::SyntaxWarning tool.py,*,yes,60,...` with a failing `tool.py` (`sys.exit(1)`) -> `C99 status='n/a'`, `detail='-W not present in root'`, `ok=True`.

---

## Low-Severity Bugs & Edge Cases

### 14. Annotated tag passed as `--head` triggers false `head_mismatch` warning
- **Location:** `tools/review-prepass/prepass.py:203`, `284`
- **Bug:** `detect_base_ref` dereferences `--base` with `^{commit}`, but `collect_git_context` resolves `--head` without `^{commit}`. Passing an annotated tag pointing at `HEAD` resolves to the tag object SHA rather than the commit SHA, falsely triggering `head_mismatch` (`C01=WARN`).
- **Reproduction (observed):** `git tag -a v1.0 -m release`, run `prepass.run_prepass(root, base="master", head="v1.0", only=["C01"])` -> `C01=WARN` (`checked-out HEAD differs from --head v1.0`).

### 15. Case-sensitivity mismatch between `fnmatch.fnmatch` (Windows case-insensitive) and `.endswith(".py")`/`.endswith(".csv")` (case-sensitive)
- **Location:** `tools/review-prepass/prepass.py:157-160`, `363`, `461`, `534`
- **Bug:** On Windows, `path_matches` uses `fnmatch.fnmatch` (which normalizes case via `os.path.normcase`), so `app/BAD.PY` and `data/BAD.CSV` match `when_paths` for `C02`/`C04`, but `check_syntax_warnings` and `check_csv_integrity` filter with case-sensitive `.endswith(".py")`/`.endswith(".csv")` and return `n/a`. Behavior also differs between Windows and Linux for `H01`–`H16`.
- **Reproduction (observed on Windows):** Commit broken `app/BAD.PY` (`def broken(\n`) and ragged `data/BAD.CSV` (`a,b\n1\n`) -> `C02` and `C04` both return `n/a: no touched Python/CSV files`, `ok=True`.

### 16. `H14` `skip_paths` (`fixtures/*`) does not skip nested `*/fixtures/*` directories
- **Location:** `tools/review-prepass/rows/hygiene.csv:15`
- **Bug:** `skip_paths` uses `fixtures/*`, which only matches root-level `fixtures/`. Nested fixture directories like `modules/data-io/fixtures/sample.csv` are flagged by `H14`.
- **Reproduction (observed):** Commit CRLF file `modules/data-io/fixtures/sample.csv` -> flagged with `H14`.

### 17. `compute_receipt` produces identical receipt for `--dry-run` (`DRY-RUN`) and full run (`READY`) when no subprocess checks apply
- **Location:** `tools/review-prepass/prepass.py:618-634`
- **Bug:** Receipt payload hashes check statuses but omits `dry_run` / `verdict`. When a PR changes only e.g. `README.md` (so `C05`–`C13` are `n/a` in both modes), `--dry-run` and a full run emit the exact same 16-char receipt (`0d18108291102dd4` observed) for two different verdicts (`DRY-RUN` vs `READY FOR AI-EDGE REVIEW`).

### 18. Test suite gaps in `test_prepass.py`
- **Location:** `tools/review-prepass/test_prepass.py`
- **Observed gaps:** Despite its docstring claiming coverage of *"head-mismatch warning"* and *"Every security & portability hygiene rule"*, `test_prepass.py` never tests:
  - `head_mismatch` warning (no test passes a non-HEAD `--head` commit),
  - `H11` JavaScript `debugger;` (only Python `breakpoint()` is tested),
  - `C06` (`path_mutants`) actual execution or `C07`–`C13` (`repo_tool`),
  - `C05` suite failure or skip-warning detection,
  - `H14` / `H15` / `H16` `tests_count` / `unless` behavior on `file_bytes` rules (note `check_diff_hygiene` never evaluates `rule["unless"]` for `file_bytes` rules).
