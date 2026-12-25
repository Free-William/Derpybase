### 1. [Critical] `parse_added_lines` misparses added lines starting with `++` / `++ `, silently bypassing `C03` diff hygiene (including `debugger;`)
- **Where:** `tools/review-prepass/prepass.py:317-340` (`parse_added_lines`), `tools/review-prepass/prepass.py:404-406` (`check_diff_hygiene`)
- **Bug:**
  - `if raw.startswith("+++ "):` runs unconditionally inside diff hunks without checking whether the parser is in a file header. Any added line starting with `++ ` (e.g., JS `++ count;` or Markdown/text `++ ...`) appears in `git diff -U0` as `+++ ...`, which overwrites `cur_file` with `raw[4:].strip()` (or `None` for `++ /dev/null`). Every subsequent added line in that file is recorded under that bogus filename, which is absent from `ctx["live_files"]`, so `check_diff_hygiene` (`if rel not in ctx["live_files"]: continue`) silently discards the entire remainder of the file.
  - Line 335 (`if raw.startswith("+") and not raw.startswith("+++"):`) also drops any added line starting with `++` without a space (e.g., `++i; debugger;`) and fails to increment `cur_line`, shifting all subsequent reported line numbers in that hunk off by 1.
- **Reproduction:**
  ```sh
  # In a temp git repo on branch feat off master:
  printf '++ count;\ndebugger;\neval(x);\n' > app/a.js
  printf '++i; debugger;\nconst ok = 1;\n' > app/b.js
  git add -A && git commit -m "bad js"
  python tools/review-prepass/prepass.py --root . --base master --head HEAD --only C03
  ```
  - **Observed:** `parse_added_lines` produces `{'count;': [(1, 'debugger;'), (2, 'eval(x);')], 'app/b.js': [(1, 'const ok = 1;')]}` (`app/a.js` is absent; `app/b.js` line 1 is dropped and line 2 is misnumbered as 1). `C03` reports `PASS` (`0 block, 0 warn`) and exit code `0` despite blocking `H11` (`debugger;`) and `H03` (`eval(...)`) violations.
  - **Expected:** `C03` reports `FAIL` / `HOLD` on both `app/a.js` (`debugger;`, `eval(x);`) and `app/b.js` (`debugger;`).

---

### 2. [Critical] Invalid `--base`, invalid `--head`, or non-git `--root` silently return `READY FOR AI-EDGE REVIEW` (exit 0)
- **Where:** `tools/review-prepass/prepass.py:194-242` (`detect_base_ref`, `collect_git_context`), `tools/review-prepass/prepass.py:715-727` (`C01`)
- **Bug:**
  - If `--base <nonexistent>` is passed, `detect_base_ref` returns `(requested, "")`. `merge_base` stays `""`, and `diff_base = merge_base or base_sha or "HEAD"` silently falls back to `"HEAD"`. `git diff --name-status HEAD HEAD` returns 0 changed files, `merge_clean` stays `"n/a"`, `C01` returns `PASS`, all other checks return `n/a`, and the verdict is `READY FOR AI-EDGE REVIEW` with exit code `0`.
  - If `--head <nonexistent>` is passed, `head_sha` is `""`, `git diff --name-status <diff_base> ""` exits 128 (`rc_ns != 0`), `status_map` stays empty, `C01` ignores the git failure and returns `PASS`, and the verdict is `READY FOR AI-EDGE REVIEW` (exit `0`).
  - The same silent `READY` (exit `0`) occurs if `--root` points to a non-git directory or a nonexistent path.
- **Reproduction:**
  ```sh
  # On a branch with a blocking `debugger;` committed in app/bad.js:
  python tools/review-prepass/prepass.py --root . --base origin/does-not-exist --head HEAD
  python tools/review-prepass/prepass.py --root . --base master --head typo-ref
  python tools/review-prepass/prepass.py --root /nonexistent/path
  ```
  - **Observed:** All three print `Verdict: READY FOR AI-EDGE REVIEW`, `0 changed`, `C01 PASS`, and exit `0`.
  - **Expected:** `C01` fails (`HOLD`, exit `1`) whenever `--root` is not a git repo, `--base`/`--head` fails to resolve to a commit, or `git diff` returns non-zero.

---

### 3. [Critical] `git diff` / `git ls-files` omit `-c core.quotepath=false`, `--no-ext-diff`, and `--src-prefix=a/ --dst-prefix=b/`, silently skipping `C02`/`C03`/`C04`
- **Where:** `tools/review-prepass/prepass.py:224-269` (`collect_git_context`), `tools/review-prepass/prepass.py:322-330` (`parse_added_lines`)
- **Bug:**
  1. **Non-ASCII / special paths (default `core.quotepath=true`):** `git diff --name-status` and `git ls-files --others` output quoted octal-escaped paths like `"app/caf\303\251.js"`. Line 234 `.replace("\\", "/")` mangles this into `'"app/caf/303/251.js"'`, while `parse_added_lines` produces `'"b/app/caf\\303\\251.js"'` (fails `target.startswith("b/")` because of the leading `"`). They never match each other and neither exists on disk: `C03` added-line checks are skipped, `read_target_bytes` returns `None` (silently skipping `C02` syntax, `C03` file-byte checks, and `C04` CSV checks), and `compute_receipt` hashes `"MISSING"`.
  2. **`diff.mnemonicPrefix=true` (in default `WORKTREE` mode):** `git diff -U0 --no-color <diff_base>` emits `+++ w/<path>` instead of `+++ b/<path>`. `parse_added_lines` only strips `b/`, leaving `w/<path>`, which never matches `ctx["live_files"]`, silently skipping 100% of `C03` added-line hygiene checks on all tracked changes.
  3. **`diff.noprefix=true` on top-level `b/` paths:** `git diff` emits `+++ b/x.js`, and `target.startswith("b/")` strips the real directory `b/` to `x.js`, never matching `b/x.js` in `live_files` and silently skipping `C03`.
- **Reproduction:**
  ```sh
  # (a) Non-ASCII path (default git config):
  printf 'debugger;\n' > app/café.js
  git add -A && git commit -m "non-ascii"
  python tools/review-prepass/prepass.py --root . --base master --head HEAD --only C03

  # (b) diff.mnemonicPrefix=true in default worktree mode:
  git config diff.mnemonicPrefix true
  printf 'debugger;\n' > app/a.js
  git add app/a.js
  python tools/review-prepass/prepass.py --root . --base master --only C03

  # (c) diff.noprefix=true with file under b/:
  git config diff.noprefix true
  mkdir -p b && printf 'debugger;\n' > b/x.js
  git add -A && git commit -m "b dir"
  python tools/review-prepass/prepass.py --root . --base master --head HEAD --only C03
  ```
  - **Observed:** All three report `C03 PASS` (`0 block, 0 warn`) and exit `0` despite added `debugger;`.
  - **Expected:** Pass `-c core.quotepath=false`, `--no-ext-diff`, `--src-prefix=a/`, `--dst-prefix=b/` (and `-z` for `--name-status` / `ls-files`) so all three cases fail `C03` (`H11`).

---

### 4. [High] `read_target_bytes` reads uncommitted working-tree bytes even when `--head HEAD` is explicitly requested
- **Where:** `tools/review-prepass/prepass.py:344-357` (`read_target_bytes`), `tools/review-prepass/prepass.py:665-672` (`compute_receipt`)
- **Bug:** `if ctx["worktree_mode"] or not ctx["head_mismatch"]:` reads from disk whenever `--head HEAD` (or the current branch/HEAD SHA) is passed, because `head_sha == cur_head` makes `head_mismatch == False`. Meanwhile, `added_lines` comes from committed `HEAD` and `compute_receipt` hardcodes `"worktree_dirty": False` whenever `not worktree_mode`.
  - If `HEAD` has a blocking `SyntaxError`, `SyntaxWarning`, invalid UTF-8 (`H16`), or ragged CSV (`C04`), and the user has an uncommitted fix (or local deletion) in the working tree, `--head HEAD` evaluates the disk file, reports `PASS` / `READY`, and emits a receipt claiming `worktree_dirty: false`.
  - Conversely, uncommitted scratch edits cause `--head HEAD` to fail and change the receipt for the identical `base..HEAD` commit range.
- **Reproduction:**
  ```sh
  # Commit a broken Python file on feat:
  printf 'def broken(:\n' > app/bad.py
  git add -A && git commit -m "broken commit"
  # Fix locally WITHOUT committing:
  printf 'def ok():\n    return 1\n' > app/bad.py
  python tools/review-prepass/prepass.py --root . --base master --head HEAD --only C02
  ```
  - **Observed:** `C02 PASS` (`1/1 Python files clean`), `ok: true`, exit `0` — even though committed `HEAD` fails to parse.
  - **Expected:** When `not ctx["worktree_mode"]`, always read committed bytes via `git show <head_sha>:<rel_path>`, not from the working tree.

---

### 5. [High] `C06` (`path_mutants`) always fails with `ValueError` on any PR touching `modules/door/` or `modules/pocket/`
- **Where:** `tools/review-prepass/rows/suites.csv:8,10` (`S07`, `S09`), `tools/review-prepass/prepass.py:570-571,603-611,763-774`
- **Bug:** Both `rows/suites.csv` (`S07` -> `mutant_dir=modules/door`, `S09` -> `mutant_dir=modules/pocket`) and `route_suites_and_mutants` auto-discovery (`os.path.isfile(..., "mutants.csv")`) route `modules/door` and `modules/pocket` to `tools/mutate/run.py`. However, `modules/door/mutants.csv` and `modules/pocket/mutants.csv` use a legacy custom schema (`id,file,find,replace,what_breaks[,needs]`) executed by their own `test_door.py` / `test_pocket.py`, whereas `tools/mutate/run.py:67` requires `file,old,new,why` and raises `ValueError: mutant row ... is missing old, why`.
- **Reproduction:**
  ```sh
  # Touch any file under modules/door/ or modules/pocket/ (or invoke run.py directly as C06 does):
  python tools/mutate/run.py modules/door
  python tools/mutate/run.py modules/pocket
  ```
  - **Observed:** Both exit non-zero with `ValueError: mutant row ... is missing old, why`, causing blocking check `C06` to `FAIL` (`HOLD`) on every change to `modules/door/*` or `modules/pocket/*`.
  - **Expected:** Remove `modules/door` and `modules/pocket` from `mutant_dir` in `rows/suites.csv`, and verify the `mutants.csv` header contains `file,old,new,why` before auto-routing a folder to `tools/mutate/run.py`.

---

### 6. [High] `H11` misses valid JS `debugger` statements without a semicolon (ASI) and `debugger;` in `.html` `<script>` tags
- **Where:** `tools/review-prepass/rows/hygiene.csv:12` (`H11`)
- **Bug:**
  - `H11` matches `\b(?:breakpoint|pdb\.set_trace)\s*\(|\bdebugger\s*;` on `*.py|*.js|*.mjs`.
  - In JavaScript, bare `debugger` (without `;`, terminated by newline or `}`) is valid via Automatic Semicolon Insertion and triggers breakpoints in browsers/Node, yet does not match `\bdebugger\s*;`.
  - `H11` omits `*.html` from `applies_to` (unlike `H02`, `H03`, `H04` which all include `*.html`), so `<script>debugger;</script>` in HTML files is never checked.
- **Reproduction:**
  ```sh
  printf 'function f() {\n  debugger\n}\n' > app/asi.js
  printf '<script>debugger;</script>\n' > app/page.html
  git add -A && git commit -m "debugger bypass"
  python tools/review-prepass/prepass.py --root . --base master --head HEAD --only C03
  ```
  - **Observed:** `C03 PASS` (`0 block, 0 warn`), exit `0`.
  - **Expected:** Both `app/asi.js` and `app/page.html` fail `C03` (`H11`).

---

### 7. [Medium] Hygiene bypasses via `TEST_FILE_RE` (`mutat[^/]*`) and regex flaws in `H02`, `H05`, and `H12`
- **Where:** `tools/review-prepass/prepass.py:42` (`TEST_FILE_RE`), `tools/review-prepass/rows/hygiene.csv:3,6,13`
- **Bugs & Reproductions:**
  1. **`TEST_FILE_RE` over-matches production filenames:** `(^|/)(test_[^/]*|[^/]*[._]test\.[a-z]+|mutat[^/]*|e2e\.js)$` classifies any file whose basename starts with `mutat` (e.g., `app/mutations.js`, `app/mutate.py`, `app/mutator.js`) as a test file (`is_test = True`), silently exempting it from all 13 `tests_count=no` rules (`H01`–`H09`, `H11`–`H13`) including `debugger;`, `eval`, `innerHTML`, `shell=True`, SQL injection, and hardcoded secrets.
     - *Repro:* Add `debugger;\neval(x);` to `app/mutations.js` and run `--only C03` -> `PASS` (`0 block`).
  2. **`H02` (`unless` missing `\b` on `esc\(`):** `unless` is `esc\(|escapeHtml|DOMPurify|prepass:allow-html`. Any identifier ending in `esc` (e.g., `unesc(...)`, `desc(...)`) suppresses the blocking XSS finding.
     - *Repro:* Add `el.innerHTML = unesc(userInput);` to `app/ui.js` -> `H02` matches, `unless` matches `esc(` inside `unesc(`, `C03` returns `PASS`.
  3. **`H05` SQL interpolation misses triple-quoted strings and `rf`/`fr`/`F` f-strings:** `\.execute(?:many|script)?\s*\(\s*(?:f['"]|['"][^'"]*['"]\s*(?:%|\+|\.format\())` fails on `cur.execute("""SELECT * FROM t WHERE id=%s""" % x)` (because `['"][^'"]*['"]` matches the opening `""` and then hits `"` instead of `%`) and on `cur.execute(rf"SELECT {x}")` / `F"..."`.
     - *Repro:* Add both lines to `app/db.py` -> `C03` returns `PASS`.
  4. **`H12` binary-mode negative lookahead matches filenames composed of `[rwxat+b]`:** `(?!.*['"][rwxat+]*b[rwxat+]*['"])` matches `"bar"`, `"tab"`, `"bat"`, `"ab"`, etc., anywhere on the line.
     - *Repro:* Add `open("bar").read()` to `app/io.py` -> `C03` returns `PASS` (no `H12` warning).

---

### 8. [Medium] Uncaught `csv.Error` crashes `check_csv_integrity`; ragged rows crash `validate_rows` (`KeyError`) or are silently truncated
- **Where:** `tools/review-prepass/prepass.py:62-141` (`load_table`, `validate_rows`), `tools/review-prepass/prepass.py:478-496` (`check_csv_integrity`)
- **Bug:**
  1. `check_csv_integrity` calls `list(csv.reader(io.StringIO(text)))` without catching `csv.Error`. A touched CSV with a field exceeding `csv.field_size_limit()` (131,072 bytes) crashes `prepass.py` with an unhandled `_csv.Error: field larger than field limit (131072)` instead of emitting a `C04` finding and `HOLD` report.
  2. `load_table` builds rows via `dict(zip(header, r))`, silently truncating extra columns and omitting missing keys. In `validate_rows`:
     - A short/truncated row in `checks.csv`, `hygiene.csv`, or `header_sections.csv` crashes `prepass.py check` with an unhandled `KeyError` (e.g., `row["kind"]` at line 106).
     - A row with extra unescaped columns is silently truncated instead of flagged as ragged.
     - An empty `match` cell in `hygiene.csv` passes `validate_rows` (`if pat:` skips it) and then compiles `re.compile("")`, matching every added line in every file.
- **Reproduction:**
  ```python
  # 1) C04 crash: commit data/big.csv containing "a,b\n1," + "x"*140000 + "\n"
  #    run prepass.py --only C04 -> unhandled _csv.Error: field larger than field limit (131072)
  # 2) validate_rows crash: append "C99,99,git\n" to a copy of rows/checks.csv
  #    run prepass.py check --rows <copy> -> unhandled KeyError: 'kind'
  ```

---

### 9. [Medium] Unquoted paths in `route_suites_and_mutants` / `C06` break on spaces and crash `shlex.split` on apostrophes; `auto-test-file` substring collision
- **Where:** `tools/review-prepass/prepass.py:576-599` (`route_suites_and_mutants`), `tools/review-prepass/prepass.py:615` (`run_command_spec`), `tools/review-prepass/prepass.py:765` (`C06`)
- **Bug:**
  1. `route_suites_and_mutants` and `C06` interpolate `rel`, `d`, and `m["dir"]` directly into command strings (`"python -W error::SyntaxWarning %s" % rel`, `"-s %s" % d`, `"run.py %s" % m["dir"]`), which `run_command_spec` then parses with `shlex.split(cmd_str, posix=True)`. A space in a folder or test filename splits the path into broken argv tokens (failing `C05`/`C06`), and an apostrophe (`'`) raises an unhandled `ValueError: No closing quotation`, crashing `prepass.py`.
  2. Line 576 (`already = any(rel in s["cmd"] for s in suites)`) uses substring matching: if a PR touches both `tools/review-prepass/prepass.py` (routing `S14`: `... tools/review-prepass/test_prepass.py`) and a root-level `test_prepass.py`, `"test_prepass.py" in s["cmd"]` is `True`, so the root-level `test_prepass.py` is silently never executed.
- **Reproduction:**
  ```sh
  # (a) Path with space or quote:
  mkdir -p "my pkg" && printf 'import unittest\nclass T(unittest.TestCase):\n  def test_ok(self): pass\nif __name__=="__main__": unittest.main()\n' > "my pkg/test_a.py"
  # shlex.split("python -W error::SyntaxWarning my pkg/test_a.py", posix=True)
  # -> ['python', '-W', 'error::SyntaxWarning', 'my', 'pkg/test_a.py'] -> C05 FAIL (can't open file 'my')
  # With directory "bob's": shlex.split raises ValueError: No closing quotation (crash)
  ```

---

### 10. [Low] `C05` skip detection stops at first `SKIP_RE` match; `blocks=no` check failures misreport `[BLOCK]` while yielding `READY`
- **Where:** `tools/review-prepass/prepass.py:44,741-754,772,789,806-816`
- **Bug:**
  1. `SKIP_RE.search(combined)` only inspects the first match. If a suite prints `skipped=0` (or `0 skipped`) in log output before `unittest` prints `OK (skipped=3)`, `n_sk` is `0` and the 3 skipped tests are silently ignored. Conversely, any passing test that prints literal `"1 skipped"` or `"skipped=1"` in stdout triggers a false `WARN`.
  2. In `path_tests` (line 754), `path_mutants` (line 772), and `repo_tool` (line 789), failure findings hardcode `"severity": "block"` regardless of `crow["blocks"]`. If a check row has `blocks=no` and fails, `blocking_failures` is empty and `warnings_list` (which checks `f["severity"] == "warn"`) is also empty — so the verdict says `READY FOR AI-EDGE REVIEW` while the Findings section prints `[BLOCK Cxx]`.
- **Reproduction:**
  - `C05` skip miss: a passing test prints `print("skipped=0")` and another test has `@unittest.skip("wip")`; `SKIP_RE.search` matches `skipped=0`, so `C05` reports `PASS` instead of `WARN`.
  - `blocks=no` contradiction: set `blocks=no` on a failing `repo_tool` row in a copy of `rows/checks.csv` and run `prepass.py`; verdict is `READY FOR AI-EDGE REVIEW` while Findings lists `- [BLOCK ...]`.

---

### 11. [Low] `check_syntax_warnings` blocks UTF-8-BOM `.py` files as `SyntaxError`, contradicting `H15` (`warn`)
- **Where:** `tools/review-prepass/prepass.py:371-383` (`check_syntax_warnings`), `tools/review-prepass/rows/hygiene.csv:16` (`H15`)
- **Bug:** `check_syntax_warnings` decodes `raw.decode("utf-8")` (preserving leading `\ufeff`) and passes the `str` to `compile(src, rel, "exec")`. CPython's `compile()` accepts UTF-8 BOM on `bytes` (and Python executes BOM-prefixed `.py` files normally), but raises `SyntaxError: invalid non-printable character U+FEFF` on a `str` starting with `\ufeff`. Thus `C02` blocks BOM `.py` files as a syntax error even though `H15` explicitly classifies UTF-8 BOM as `severity=warn`.
- **Reproduction:**
  ```python
  # Commit app/bom.py with bytes b"\xef\xbb\xbfx = 1\n" (valid Python when run with `python app/bom.py`):
  # Run prepass.py --only C02 -> FAIL: SyntaxError: invalid non-printable character U+FEFF (line 1)
  ```
