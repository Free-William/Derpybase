# Copies, checked

DERPYBase aims to be as close to a pure data-driven application as it can: rows, plus one shared runner for each job. When separate tasks each write their own near-identical runner, page filler or helper, this check notices. It is a ratchet, like [the core line](../core-line/README.md). Today's copies are listed with their reasons. A new copy, or more of an existing one, fails the check. A copy that goes away is reported so its baseline row can be lowered. Every cleanup ratchets the count down, and nothing raises it quietly.

| File | What it is |
|---|---|
| [`patterns.csv`](patterns.csv) | Known scaffolding that has, or should have, one shared home. Each row gives the files it applies to, a regex, an `unless` regex that clears a file, where the shared piece lives (`allowed_in`), whether tests count, and why it matters |
| [`skip.csv`](skip.csv) | Folders left out, each with its reason: the kernel, and the sealed row-app experiment builds |
| [`generated.csv`](generated.csv) | Built pages committed beside the template they are built from. A copy between the two is the build working. Folders named `out`, `dist`, `downloads` and `vendor` count as built output too |
| [`check.py`](check.py) | Three checks. **P** counts the patterns per file. **I** finds byte-identical source files. **F** finds functions with the same body (comments and whitespace aside, 6 lines or more) in two or more files, Python by AST and JavaScript by brace matching, including scripts inside pages |
| [`baseline.csv`](baseline.csv) | The known copies, each with a count and a reason |
| [`test_check.py`](test_check.py) | Every check with a known-bad input it must catch, the ratchet, and the real tree passing on its baseline |
| [`fat.py`](fat.py) | Where we get fat: one row per part outside the kernel with its code lines, test lines, CSV rows, lines that are only literals (data written as code), copies and its biggest file |
| [`mutants.csv`](mutants.csv) | Deliberate breaks of `check.py`, as rows. The shared runner ([`tools/mutate`](../mutate/run.py)) must see every one caught |

```
python tools/dup-scan/check.py                     # report; exit 1 on a copy that isn't in the baseline
python tools/dup-scan/check.py --write-baseline    # after a cleanup: rewrite the baseline (each row keeps its reason)
python tools/dup-scan/test_check.py
python tools/mutate/run.py tools/dup-scan          # suite from mutate.csv
python tools/dup-scan/fat.py > /tmp/fat.csv        # where we get fat: code vs rows per part
```

**When it fails on your change**, use the shared piece that the finding names. If one of your files is built from another, add the pair to `generated.csv`. If the copy is deliberate, run `--write-baseline` and write the reason into its row, so a reviewer sees the choice.

**The shared mutation runner** ([`tools/mutate/run.py`](../mutate/run.py)) is the first shared piece. Mutants are rows (`file, old, new, why`). Each mutant runs in a fresh temporary copy, so a killed run never leaves a broken source file behind. The verdict is as strict as Studio's `mut_verdict.js`: a mutant counts as caught only when a check fails. A crash or a timeout is reported, but it doesn't count. Fourteen modules' runners now use it (decision forks and the dataset library joined on 12 December): their `mutate.py` is a short shim, the breaks are `mutants.csv` rows and the suite is in `mutate.csv`. bi-blend follows once PR 90 lands.

**The one page filler** ([`semantic-layer/ux/pagekit`](../../semantic-layer/ux/pagekit/README.md)) is the second. A builder that uses it is cleared by the `page-fill` row. Studio's page recipe is rows there.

**Built pages are not copies.** A page that inlines its sources (Groovy, its studio, the library, the forks page, the blocks demo) is listed in `generated.csv` with its builder. On 12 December, 435 of 467 new findings were unlisted built pages; 32 were real copies.

**Left for a box with a browser** (each row kept in the baseline with its reason): the `esc-helper`, `audio-engine` and `accent-token` copies. Their variants behave differently (some `esc` skip the single quote; each audio engine keeps its own mute), so merging them changes what pages do, and the browser suites that would show it don't run in a cloud session.

Standard library only. Known limits:
- Copies are found by exact body after normalising. A copy with renamed variables shows up only through a pattern row.
- JavaScript arrow functions are matched by patterns, not by the function check.
- Tracked files only: the checker uses `git ls-files` when it can.
