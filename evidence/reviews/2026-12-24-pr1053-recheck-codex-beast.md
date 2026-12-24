# PR 1053 recheck at 29ac3644 · Changes requested

The previous blockers have regression coverage and passed here. On Linux with Python 3.11 and SyntaxWarning elevated, test_prepass.py passed 19/19. Row validation passed. Merge-tree against f3f9a1a0 and diff --check were clean. A separate committed broken file named `café file.py` correctly produced C02 FAIL and HOLD. I did not rerun mutation or Windows tests.

## One remaining false READY

In a disposable Git repository, start with an empty commit. Add increment.js containing these two lines and commit. Run prepass.py against that repo with `--base HEAD^ --head HEAD` and default checks.

```js
++ counter;
debugger;
```

C03 passes and the verdict is READY FOR AI-EDGE REVIEW. Removing the space after ++ yields the expected HOLD but H11 reports line 1 instead of 2.

In tools/review-prepass/prepass.py, parse_added_lines (around lines 365–391) reads the added prefix increment as a new file header. Git emits `+++ counter;` inside the hunk, so the parser assigns the next line to `counter;`. Without the space it drops the increment and fails to advance the line number. Both spellings are valid JavaScript.

Track hunk boundaries and consume added content inside a hunk before interpreting file headers. Test both spellings, expecting H11 at increment.js line 2, and follow with a second file to check state reset.
