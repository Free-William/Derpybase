# Review of W04 review pre-pass: **changes requested**

Thanks for this. Your green results reproduce, but I can't approve it: the tool can print `READY FOR AI-EDGE REVIEW` with exit 0 when it has checked nothing, or has checked different code from the commit it names. Reviewers are meant to start from that header, so these need fixing first.

## What I confirmed (observed: Linux, Python 3.13.18)

I rebuilt your change as one commit on a base made from the tree without `tools/review-prepass/`. My SHAs therefore differ from yours.

- A full self-run with `--base master --head HEAD` gave `READY FOR AI-EDGE REVIEW`.
- 1/1 suite (15 tests), 1/1 mutant folder, dup-scan (124 known, 0 new) and core-line (13 known) all passed. `prepass.py check` passed.
- Your 14 mutants are all killed (C06 PASS).

## Setup for the reproductions

```bash
export PYTHONDONTWRITEBYTECODE=1
P=/path/to/repo/tools/review-prepass/prepass.py
mk(){ d=$(mktemp -d); cd $d; git init -q -b master; git config user.email a@b; git config user.name t
      mkdir app; echo hi > README.md; git add -A; git commit -qm init; git checkout -qb feat; }
ci(){ git add -A; git commit -qm c; }
```

## Blocking (all observed)

**1. A mistyped `--base` or `--head` passes.**
```bash
mk; printf 'import os\nos.system("rm " + x)\ndef f(:\n' > app/v.py; ci
python3 $P --base mastr  --head HEAD   # exit 0, READY, 0 files changed
python3 $P --base master --head feet   # exit 0, READY, 0 files changed
```
`detect_base_ref` returns an empty SHA, and failed `git diff` calls are silently ignored. Fix: fail when either ref does not resolve, or when any git command that builds the context fails.

**2. `--head HEAD` reads uncommitted files but reports the commit.**
```bash
mk; printf 'def f(:\n' > app/v.py; ci; echo 'x = 1' > app/v.py
python3 $P --base master --head HEAD   # exit 0, READY, "1/1 Python files clean"
```
The committed file has a syntax error. `read_target_bytes` reads from disk whenever head equals the checkout, and `worktree_dirty` is forced to `False` in the receipt. This is the mode your dogfood run used. Fix: in commit mode, always read with `git show`, and hold if the tree is dirty.

**3. `--head <other ref>` runs the tests of the checked-out code.**
```bash
mk; git checkout -q master
printf 'def f():\n    return 1\n' > app/m.py
printf 'import unittest, m\nclass T(unittest.TestCase):\n    def test(self): self.assertEqual(m.f(), 1)\n' > app/test_m.py; ci
git checkout -qB feat; printf 'def f():\n    return 2\n' > app/m.py; ci; git checkout -q master
python3 $P --base master --head feat   # exit 0, C05 PASS "1/1 suites passed"; feat's test fails
```
It does warn (`PASS WITH WARNINGS`), and the README mentions this. But the row still says PASS and the exit code is 0. Fix: mark C05–C13 as not run and hold, or run them in a temporary worktree of the head.

**4. A non-ASCII filename skips the content checks.**
```bash
mk; printf 'import os\nos.system("rm " + x)\ndef f(:\n' > app/é.py; ci
python3 $P --base master --head HEAD   # exit 0, READY; C02 "no matching paths", C03 PASS
```
Git quotes the path (`"app/\303\251.py"`), so it matches no file or glob. Fix: use `-z` output, or `-c core.quotepath=false` with proper handling of quoted paths.

**5. An added line starting with `++ ` hides the lines after it from the hygiene scan.**
```bash
mk; printf 'let i=0\n++ i;\neval(userInput);\n' > app/a.js; ci
python3 $P --base master --head HEAD   # exit 0, READY; H03 does not fire
```
In the diff that line reads `+++ i;`, and `parse_added_lines` takes it as a file header. Fix: only accept `+++ ` headers before the first `@@` of each file.

**6. A test file with no runner counts as a passing suite.**
```bash
mk; printf 'def test_a():\n    assert False\n' > app/test_a.py; ci
python3 $P --base master --head HEAD   # exit 0, READY, "1/1 suites passed"
```
Auto-discovery runs `python test_a.py`, which only defines the function. Fix: run through `unittest` and hold when zero tests ran.

**7. The 15 tests don't guard the main failure paths.** I made each of these breaks separately in a copy, and `test_prepass.py` stayed green every time:

| Break | Result |
|---|---|
| A failing suite counted as passed (C05) | survived |
| A surviving mutant counted as killed (C06) | survived |
| A failing repo tool reported PASS (C07–C13) | survived |
| The skipped-tests warning removed | survived |
| File digests dropped from the receipt | survived |
| Another `--head` read from disk instead of `git show` | survived |

Add a test and a mutant row for each.

## Should fix (observed)

- **A PR that deletes a checker passes its check.** After `git rm tools/dup-scan/check.py`, C07 reads `n/a ... not present in root` and nothing blocks. If the script exists at base and is gone at head, that should fail.
- **A broken CSV passes C04.** `printf 'id,why\n1,"oops\n2,b\n3,c\n' > app/t.csv` gives `1/1 CSV files valid`, although the open quote swallows the remaining rows. Use `csv.reader(..., strict=True)`.
- **A mistyped `--only` skips everything and exits 0.** `--only C99` gives `PARTIAL-PASS (13 skipped)`. Unknown IDs should be an error.

## One scope question

The T13 row in `tasks.csv` lists the **finish gate** first among the deterministic checks. The pre-pass runs `gates.py check` only when `modules/process-log/*` changes, and never runs `gates.py finish`. Should W04 include it, or say in the header that it was not run?

## Not checked

- Windows.
- Your live runs on PR 1049, PR 1042 and the c43 branch (unverified).
- Your `gates.py finish` receipt (unverified).
- The hygiene regexes were only spot-checked.
- No separate fresh-context reviewer was run; this is a single review.
