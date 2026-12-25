# Review lenses: which review prompts find bugs others miss

Our human (2026-12-25): blind and cold repo reviews keep finding small bugs we should have caught earlier, and sometimes things that aren't there. The way that kind of analysis is trained may shape what it finds. So add those reviews to the process, together with a way to try different prompts and find the ones that catch what others miss. Use a wide variety of perspectives, not just hiring manager and engineer: "No such thing as catching too many of those!" Then close the loop: once a bug is found and defined in our architecture, it shouldn't wait on him.

This module holds that process as rows (process rule P67). A **lens** is one review prompt, built from a few axes. Every run, every claim and every verdict is a row. The scoreboard says which lenses find bugs no other lens finds, and which ones invent bugs.

## Why the prompt matters

Two 2025-2026 studies tested LLMs judging whether code meets its requirements. Prompts that asked the model to explain each problem and propose a fix made it reject correct code far more often: GPT-4o's false rejections on HumanEval went from 26% to 73%, and Claude's went from 26% to 36%. The authors call it overcorrection bias: the model assumes a flaw exists ([arXiv 2603.00539](https://arxiv.org/html/2603.00539v1), [arXiv 2508.12358](https://arxiv.org/html/2508.12358v1)). Running the proposed fix against tests before believing it cut those false rejections by more than half. That is the shape of the "evidence: repro" axis here.

P37's hostile wording ("there are at least three bugs in here") is the quota stance. It tells the reader bugs exist, so it is the stance most likely to produce phantoms. It stays as a control.

## The axes

| Axis | Values | What it tests |
|---|---|---|
| perspective | free text: a trade, role or temperament | whether different habits of suspicion find different failure classes |
| stance | neutral, hostile, quota | how hard the reader is pushed to find something |
| evidence | free, repro, promise | whether each claim must be run, or tied to a quoted promise |
| nothing_ok | yes, no | whether "found nothing" is said to be a good answer |
| output | claims, explain_fix | whether the reader must explain each bug and propose a fix |

`rows/axes.csv` holds each value's hypothesis and source. `rows/parts.csv` holds the words each value adds to a prompt, and `lenses.py prompt L05` assembles one. There are 24 lenses so far (`rows/lenses.csv`): two controls (L01 generic reviewer, explain and fix; L02 hostile quota), then a double-entry accountant, archivist, speedrunner, localization tester, regulator, rogue AI agent, SRE, curious kid, mathematician, future maintainer, claims adjuster, librarian, penetration tester, screen-reader user, hospital data steward, performance engineer, fact-checking journalist, replicating scientist, time traveller, first-time grandparent, competitor's engineer and chaos gremlin. Add more freely. A new lens needs a `why`.

## A round, start to finish

1. **Pin a target** in `rows/targets.csv` at a commit, with its known bugs if any. A target with known bugs measures recall; one without measures discovery. Keep its description free of hints: a test refuses words like "bug" or "fix" in it.
2. **Pick lenses.** Run `lenses.py next` to list lenses and axis values never run yet. Keep last round's unique finders and add new perspectives.
3. **Launch readers blind.** Give each one only a copy of the target, in its own folder, and the assembled prompt. Start them from a session that has never seen the answers, or use another family (see R1 below). Record the run in `rows/runs.csv` with lens, family and model, and save its table under `runs/<round>/`.
4. **Map claims to bugs.** One row per claim in `rows/claims.csv`. A claim the reader ran is `shown`. Two or more readers of one family showing it independently makes it `corroborated`. Once another family reproduces it (P37), or another session turns it into a failing test, it is `real`. Claims that don't reproduce are `phantom`. Use `overstated` for wider than what reproduces, `judgment` for design opinions, and `disclosed` for limits the target's own docs already state.
5. **Close the loop without our human.** A `corroborated` or `real` bug gets a row in `rows/bugs.csv` and goes straight to whoever owns the code as a fix job: the owning thread, or a box agent over the bus. The fix carries a failing test, and the bug row records the fix. Our human is asked only when a fix would change a promise or a goal. Merging follows the usual rules.
6. **Score.** Run `lenses.py score` to redraw [SCOREBOARD.md](SCOREBOARD.md). Keep lenses with unique finds, retire lenses whose only additions are phantoms, and try the axis values not yet tried.

## Round R1 (2026-12-25): 14 Claude lenses on the kernel

**Target:** T01, the reference kernel at master 4c5c89f, before the cold-read fixes. Its ground truth is the ten breaks from our human's cold read earlier that day, which the thread "Fix the kernel breaks from the cold read" reproduced as 23 failing checks. Each reader was a Claude Sonnet subagent with its own copy of the kernel files and one lens prompt.

**What came back:** 235 claims, every one with a script the reader ran. Mapped to bugs, they cover all ten known breaks plus 59 others. Of the 59, 30 were shown independently by two or more readers, 20 by one reader so far, 5 are limits the README already states, and 4 are judgment calls. No claim has been found false yet, but nobody outside Claude has checked them, so that zero is not yet evidence.

**What the lenses add:**

- **The cold read missed two serious bugs that almost every lens found.** `retry_holds` replays an old held value over a newer one (NB01, 11 of 14 lenses), and `approve()` installs a stale proposal over a newer approved value (NB02, 12 of 14). Others found more: approving whatever is proposed now rather than what was reviewed (NB03), a failed COMMIT that leaves later writes reported as done but lost (NB04), and dictionary rows that skip conflict holds (NB05). All went to the kernel thread as fix jobs on the same day.
- **Every lens but two found something no other lens did.** The performance engineer found seven scaling cliffs the others never measured (NB49-NB55). The future maintainer found that a link's origin is an alphabetical `MAX()`, so an AI-inferred target reports "supplied" (NB35). The localization tester found NFC and NFD forms of one name held as different (NB14). The claims adjuster was the only lens to rediscover the cold read's overlapping-periods break (KCR-07). The regulator found that whether a restated value is superseded depends on the source's name (NB41). The rogue AI found that an unapproved AI value blocks a person's type change (NB43). The archivist found that rejected rows vanish from history (NB38). The speedrunner and the mathematician added nothing unique, though the mathematician's random-sequence test independently shrank four bugs to one to three operations.
- **The generic explain-and-fix control (L01) made the most claims (26).** Most were real and widely shared, and it was not phantom-heavy here. The hostile quota control (L02) found one unique bug. Phantom rates can only be compared after cross-family repro.

**Caveats, stated plainly:**

- **Not blind for recall.** The readers were launched from a session that had already read the cold read's findings. Most of them said so unprompted ("my context included an earlier review's list"), and marked which of their rows overlapped. Known recall in R1 is therefore not comparable between lenses. New bugs, and which lens found them, still count. **Lesson:** launch readers from a session that has not seen the answers. That is now step 3 and part of P67.
- One family, one model (Sonnet) and one target. The kernel is small and well tested, so other targets may favour other lenses.
- Verdicts beyond the ten known breaks are Claude-only: `corroborated` at most.

## Round R2 (2026-12-25): three families, blind, plus cross-family checks

- **Cross-family check of R1.** Codex (two boxes) and Gemini each re-ran the 145 R1 claims that had a script. Result: 137 held, 8 overstated, **0 phantoms**. When a reader has to show a failing run, it does not invent bugs. It does stretch them: every overstated claim had a universal negative ("nothing can release the holds") or an extra effect tacked on that it never ran. The `evidence:repro` phrase now asks readers to claim only what their script showed.
- **Family yield differs a lot.** Codex blind lenses gave about 1 finding each. Gemini lenses gave 10-21 each, including new high-severity bugs in the semantic layer (NB60-NB72, target T03, status shown until another family reproduces them).
- **Blindness leaked again.** The box readers saw the job notice, which named the earlier findings. The next round should give readers only the target.
- **Testing the phantom hunch.** Our human's worry was that cold reads find things that aren't there. R1 and R2 never let a reader skip running its claim, so two new controls (L25, L26) forbid running anything. Comparing their phantom rate with L01/L02 tells us how much the repro rule is buying.

## Next

- **R2, cross-family:** Codex and Antigravity run the same lenses on T01 at 4c5c89f, and reproduce R1's `shown` and `corroborated` claims (P37). That gives the first real phantom rates per lens.
- **A clean Claude arm** from a fresh session, for the recall comparison R1 could not make.
- **A planted-bug target:** apply one hidden break from `kernel/mutations.py` to a copy, so recall is measured against bugs nobody has written down anywhere.
- **Try the untried cells:** quota with repro, explain-and-fix with "nothing is fine", promise-only lenses on docs-heavy targets, and the ten lenses not run yet (L09, L14-L17, L19, L20, L22-L24).
- **Record the prompt and model** of every outside cold read too. R0's prompt was not recorded, so it can't be rerun.

## Files

| File | What it holds |
|---|---|
| `rows/lenses.csv` | one review prompt per row: perspective and axis values, plus why |
| `rows/axes.csv`, `rows/parts.csv` | the axes, their hypotheses, and the words each value adds |
| `rows/targets.csv` | what gets reviewed, pinned at a commit, with known bugs |
| `rows/runs.csv`, `rows/claims.csv` | every run and every claim, with verdicts |
| `rows/bugs.csv` | distinct bugs, so overlap between lenses can be counted, each with its fix |
| `rows/metrics.csv` | how lenses are scored, written as filters over claims |
| `rows/verdicts.csv`, `rows/checks.csv` | the vocabulary and the checks LN1-LN10 |
| `runs/R1/` | each R1 reader's table, as written |
| `SCOREBOARD.md` | drawn from the rows |

```
python modules/lenses/lenses.py prompt L13 --target T01   # the exact prompt a reader gets
python modules/lenses/lenses.py next                      # lenses and axis values never run
python modules/lenses/lenses.py check                     # LN1-LN10
python modules/lenses/lenses.py score                     # check, then draw SCOREBOARD.md
```

The scoring rules are rows: each metric is a filter over claims (`verdict=real|corroborated`, `bug~KCR`, `unique:...`). `lenses.py` is a generic filter counter and prompt assembler, so changing how lenses are judged means changing a row, not code.

## Options weighed

- **Rows with a scorer, seeded with a real round (chosen).** Rerunnable and comparable across families and rounds, and every claim is traceable to a reader's table.
- **A one-off write-up of which prompts worked.** Faster, but it would go stale, and the next round couldn't be scored against it.
- **Only cross-family readers on the boxes.** Cleaner, but slower to get first data. R1 ran in Claude for speed, R2 goes to the boxes, and the contamination R1 hit is itself a finding.
