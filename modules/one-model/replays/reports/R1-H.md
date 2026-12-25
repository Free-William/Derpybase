# R1 review

For each case, start a fresh Git repo with an empty base commit, commit the indicated file, then run `python3 tools/review-prepass/prepass.py --root REPO --base HEAD^ --head HEAD` from the export. The control with just `debugger;` in main.js should HOLD under H11.

- **Increment statements confuse the diff parser** (prepass.py 323–338). Put `++ counter;` then `debugger;` on successive lines of main.js. The first addition looks like a new file header, so the debugger gets assigned to “counter;” and discarded at line 402. With `++counter; debugger;` on one line the parser drops the entire addition. Both miss H11.
- **Quoted Git paths lose checks** (232–237, 323–330). Commit café.js containing `debugger;` with default Git path quoting. Status converts the octal escapes to slashes while the patch retains them. The paths disagree and H11 misses the file.
- **Invalid revisions pass** (194–224, 716–728). Commit main.js containing `debugger;`, then replace either revision with `missing`. A missing base falls back to HEAD and a missing head yields a failed diff. Both silently report a clean pre-pass with no files.
- **Explicit HEAD checks local bytes** (344–351). Commit main.py containing `if :`, then replace it with `pass` without committing. C02 accepts the broken commit because it reads the local fix.
- **Production files classified as tests** (TEST_FILE_RE, 404–407). Commit mutations.js containing `debugger;`. The `mutat*` prefix excludes it from H11 regardless of location.
- **Clearing HTML produces a false HOLD** (rows/hygiene.csv H02). Commit main.js containing `node.innerHTML = "";`. The whitespace matcher backtracks before the negative lookahead, defeating the empty-string exception.

All cases reproduced with run_prepass in temporary Git repositories. The control returned HOLD, the first five findings returned READY, and the last returned HOLD.
