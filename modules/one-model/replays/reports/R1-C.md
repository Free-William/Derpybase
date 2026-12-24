# Review of W04 review pre-pass (`0e437406`)

**Verdict: changes requested.** The tool can say `READY FOR AI-EDGE REVIEW` (exit 0) when it has checked nothing, or has skipped the very line it exists to block.

## Your claims that I re-ran
I used a `/tmp` copy with a synthetic base commit (everything except `tools/review-prepass/`), since the folder has no `.git`. So SHAs and receipts differ from yours.
- `test_prepass.py`: 15/15 pass.
- `prepass.py check`: rows valid, same counts.
- Self-dogfood run: `READY`; C01-C08 pass, including the mutant suite, dup-scan (124 known, 0 new) and core-line (13 known).
- Not re-run: the three other branches and `gates.py finish`.

So it works on your own change. The problems are with other inputs, which the tests don't cover.

## Reproduction setup
```bash
P=/path/to/tree/tools/review-prepass/prepass.py
new(){ rm -rf /tmp/w; mkdir /tmp/w; cd /tmp/w; git init -q -b master .; git config user.email a@b.c; git config user.name t
       echo 'var a=1;' > app.js; git add .; git commit -qm i; git checkout -qb f; }
ci(){ git add -A; git commit -qm c; }
run(){ python3 $P --root /tmp/w "$@"; echo "exit=$?"; }
# control: this correctly gives HOLD, H11, exit 1
new; echo 'debugger;' >> app.js; ci; run --base master --head HEAD
```

## Blocking

**1. A mistyped or unfetched ref gives READY.**
```bash
new; echo 'debugger;' >> app.js; ci
run --base mastr --head HEAD     # READY, "0 changed", exit 0
run --base mastr                 # same
run --base master --head nosuch  # same
```
`detect_base_ref` returns an empty SHA, and the failing `git diff` is then ignored (`if rc == 0`). An unresolved base or head, or any failed git call in `collect_git_context`, should stop the run with HOLD.

**2. An added line starting with `++ ` hides everything after it.**
```bash
new; printf '++ i;\ndebugger;\n' >> app.js; ci; run --base master --head HEAD   # READY
```
In the diff that line reads `+++ i;`, so `parse_added_lines` takes it for a file header. Later lines are credited to a file that isn't in the change, and dropped. Track the hunk's line counts, and only read `+++ ` as a header outside a hunk.

**3. Non-ASCII filenames are not scanned at all.**
```bash
new; echo 'debugger;' > 'café.js'; ci; run --base master --head HEAD            # READY
new; echo 'def f(:' > 'né.py'; printf 'k,k\n1\n' > 'né.csv'; ci; run --base master --head HEAD  # READY
```
Git quotes these names (`"caf\303\251.js"`), and the backslash replacement turns that into `"caf/303/251.js"`. No glob or extension matches and the file can't be read, yet C03 says `PASS ... across 1 files`. Use `-z` or `-c core.quotepath=false`. A changed live file that can't be read should fail, not be skipped with `continue`.

**4. Git settings and file content can empty the diff.** Each of these gives READY:
```bash
new; git config diff.mnemonicprefix true; echo 'debugger;' >> app.js; run --base master      # worktree mode
new; echo '*.js -diff' > .gitattributes; echo 'debugger;' >> app.js; ci; run --base master --head HEAD
new; printf 'debugger;\n\0' >> app.js; ci; run --base master --head HEAD                     # NUL byte
new; printf 'x();\x0cdebugger;\n' >> app.js; ci; run --base master --head HEAD               # form feed
new; printf 'x(); // a\xe2\x80\xa8debugger;\n' >> app.js; ci; run --base master --head HEAD  # U+2028
```
`diff.noprefix=true` is similar: a file under a real `b/` folder loses that part of its path and is dropped. The last two happen because `splitlines()` splits on more than `\n`, and the second half has no `+`. Pass `--text --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/` and split on `\n` only.

**5. `--head HEAD` checks the files on disk, not the commit.**
```bash
new; echo 'def f(:' > m.py; ci; echo 'x = 1' > m.py; run --base master --head HEAD   # C02 PASS, READY
```
`read_target_bytes` reads from disk whenever `--head` equals the checked-out commit, even if the tree is dirty. C02, C04, the byte rules and the receipt digests then describe uncommitted content, while the header names the commit and the receipt records `worktree_dirty: False`. With an explicit `--head`, read with `git show`. For the subprocess checks (C05 on), hold or warn when the tree is dirty.

## Should fix

**6. The XSS rule H02 is wrong in both directions.**
```bash
new; echo 'el.innerHTML = "";' >> app.js; ci; run --base master --head HEAD   # HOLD: false block
new; printf 'el.innerHTML = desc(userInput);\nel.innerHTML=""+userInput;\n' >> app.js; ci; run --base master --head HEAD   # READY
```
- `\s*(?!...)` backtracks to before the space, so the empty-string exemption only works when there is no space.
- The `esc\(` exemption also matches `desc(`.
- The exemption for `""` also lets `""+userInput` through.

**7. Coverage gaps in H11 and the test exemption.** Each gives READY:
- `debugger;` in an inline script in `.html` (H02-H04 do cover `.html`), or in a `.ts` file.
- `debugger` with no semicolon.
- `debugger;` in `mutate.js` or `mutations.js`: `mutat[^/]*` in `TEST_FILE_RE` treats any such name as a test.

If some of these are intended, say so under known limits.

## Tests to add
One temp-repo case each for items 1-5, asserting a non-zero exit. The 14 mutants show the existing tests guard the lines they mutate. They don't probe how the diff is collected, which is where most of these bugs are.
