# The project itself, on DERPYBase

**Status:** proposed, draft 3. A draft for the team's review ([review request](../decision-trail/review-request-project-on-derpybase.md)). Written and run by a DERPY-Claude cloud session our human drove on 2026-11-30, in a Claude Code cloud container, **not** the team's sandbox.

## Why

DERPYBase's rule is that outputs are generated from rows, never hand-written. The project broke it in its own most-read pages. `STATUS.md`, the evidence ladder, the freeze record, the hash commitments and the decision table are rows in all but name (item, status, who checked it, how far the check reached, evidence), but they were prose typed by hand, and they drift. On 2026-11-30 alone, while this was being built:

- `README.md` said the kernel had 77 witness checks; `kernel/README.md` said 80.
- Habitat 412 ran the comparator preflight (all checks pass) and Codex 937 verified its receipts; `STATUS.md` still said the preflight hadn't run.
- Habitat 416 was the first run of kernel v0.3.1 outside the steward's sandbox; `STATUS.md` still listed it as pending.
- `STATUS.md`'s headline said the reconciliation format was "accepted by both validators", but they accepted draft 0.1; the repository holds draft 0.2, which neither had accepted yet (and Codex 937 asks for one more I3 clarification).

The team picture already did it right: [`team/build_team_page.py`](../build_team_page.py) builds it from rows through the kernel's gate. This does the same for status, decisions and the agents' working briefs. It's the **governed context generation** idea from [where DERPYBase sits](../../docs/10-where-it-sits.md) (Neon 338, Fable 382), run on the team's real work.

## What it does

```
team/project/batches/NN-<message>/*.csv  --gate-->  store  --visibility-->  team/project/views/status.md (a pilot beside STATUS.md)
   one batch per team message,                (two clocks)   rules        team/decision-trail/README.md (the table, a marked span)
   wide CSVs, melted to rows                                 per          team/project/views/decisions.md
                                                             audience
                                                                          team/project/briefs/{codex,argon,blind-reviewer}.md
                                                                          team/project/views/ladder.html (the ladder, drawn)
                                                                          team/project/generated.json (digests + dependencies)
```

1. **Rows, through the real gate.** Every batch is one message (the baseline at commit 8946aa0, then Habitat 412, Codex 937, Habitat 416, Codex 944 and 949, BEAST-Claude 423, our human's PD-5 and role-rotation decisions, and the catch-up from STATUS.md on 2026-12-03: the three Stage A commitments, kernel v0.3.2 and the native Power BI and Tableau runs), admitted by `derpybase_mini` in recorded-time order (kernel v0.3.2 refuses a backdated write, so the builder sorts batches before admitting them) against a 43-term project dictionary. An undeclared attribute refuses its whole batch; an unknown code is held, not guessed. Later batches replace and archive, so `--as-of` answers "what did we believe at 19:40?".
2. **Status is computed, never typed.** There's no status cell to go stale. An item's rung comes from its evidence rows (cumulative; each rung needs the one below):

   | Ladder | Rung | Needs |
   |---|---|---|
   | build | Proposed | any drafted, built, run or check evidence |
   | | Built | built evidence, or a passing run, on the current version |
   | | Run by its owner (or "Run by X") | a passing run **on the item's current version**; the label names who ran it |
   | | Checked independently | a passing run or check on the current version by someone who is neither the owner nor the operator of the run it confirms. A same-family non-owner counts (our human, 2026-12-01); the label prints who, their family against the owner's, and the scope |
   | | Opened in the target tool | opened evidence |
   | decision | Under review → Accepted by the validators → Frozen | every required validator accepted **the current version** (an acceptance "with changes" counts once evidence closes it); then a freeze record |
   | commitment | Role accepted → Hash-committed → Published | a commitment row with its digest |

   Reviews, digest checks, history and limits are shown, but never lift a build rung. Every qualifying record is bound to the current version, so a new version starts again from "proposed" (Codex 944).
3. **Visibility before rendering.** Each output has an audience. A `Reader` applies the rules (rows in `rules.csv`) before a generator can read anything, and records every read as a dependency. A row without a recorded sensitivity is withheld everywhere. Today's rules:
   - **Codex's brief** carries no planted-case details (the blind-build rule). STATUS.md is public, so this keeps them out of the brief, not out of reach.
   - **Argon's brief** carries no builder outputs before reconciliation opens. No row matches yet; the rule is in force for when they arrive.
   - **The blind reviewer's brief** is an allow-list: the documents (pinned by digest) and the questions, nothing else.
4. **A leak check** refuses the whole run if any withheld row's text appears in an output.
5. **Stale or diverged** (spec 8.6). `--check` says whether each output is current, stale (the rows moved on) or diverged (edited by hand). The writer won't overwrite a diverged output. Inside a hand-written file, only a marked span (`<!--gen:ID-->…<!--/gen:ID-->`) is generated; the prose around it stays the author's. Today that's the decision table in `team/decision-trail/README.md`. README.md, AGENTS.md and kernel/README.md are hand-kept, and the generator doesn't write into them.

## One fact, every page and brief

```
python team/project/demo_propagation.py
```

The fact is Habitat 416 (one evidence row). Built at 19:40 and 19:50 from the same store, it changes exactly three outputs: the generated status page, the ladder picture drawn from the same rows, and Codex's brief (the kernel re-review was still one of its open actions at 19:50). The dependency index recorded at 19:40 predicted all three. The blind reviewer's brief, Argon's brief, the decision views and the decision-trail table are byte-identical.

## The ladder, drawn

`team/project/views/ladder.html` is the same status as a picture, generated by the same build from the same rows (the shell is `team/project/ladder_page.html`; `render_ladder` fills it). Every item is a row that climbs only as far as its evidence carries it, and every mark is one evidence row or hash commitment: colour is the model family that produced it, a square is the owner's own work, a circle is someone else's, and a mark is filled only if it holds a rung. A second tab, "Who checked whose work", draws the same rows as items by agents.

The recorded-time slider redraws the page with the rows the team had recorded after each batch, and "Build it in front of me" replays the batches from an empty page. Two limits on that: earlier moments are judged by today's ladder rules, since the rules aren't versioned, and a row drawn at an earlier moment must still be public now, so a later seal reaches back. The rung drawn is the one `rung()` returns for the status page, and a mark is filled exactly when `rung()` would count it. Test 15 checks all of that.

Evidence rows can say whether a checker came to the work fresh (without the history of how it was built) or informed (`stance`, added in batch 11 for the five rows whose message said so). The page draws it as a ring or an underline under the mark; most rows don't say yet.

## Run it

```
python team/project/build_project.py             # regenerate (refuses to overwrite a diverged output)
python team/project/build_project.py --check     # exit 1 if anything is stale or diverged; writes nothing
python team/project/build_project.py --as-of 2026-11-30T19:00:00Z --print team/project/views/status.md
python team/project/test_project.py              # 15 tests, 75 checks
python team/project/demo_propagation.py
python team/project/mutations.py                 # 16 deliberate breaks, each must fail the suite (about 3 minutes)
```

Python 3.9 or later; standard library only. The kernel's own suite (`kernel/test_derpybase_mini.py`, 17 tests, 100 checks on v0.3.2) is unchanged and still passes.

**To record something new,** add a batch directory named for the message (`11-commons-1030/`), with a `batch.csv` (its recorded time and source) and only the rows it states. A blank cell means "not stated in this batch". Then regenerate, and commit the batch with its outputs.

## Can the checks fail?

Yes. [`mutations.py`](mutations.py) applies sixteen deliberate breaks, one at a time, to a copy of `build_project.py`, and each makes the suite fail (draft 3, 2026-12-03):

| Mutation | Checks that failed |
|---|---|
| Ignore the item's version | 7 |
| Count the owner's own check as independent | 2 |
| Let an old build lift a new version | 1 |
| Let an old "opened" record lift a new version | 1 |
| Count an unclosed acceptance "with changes" | 1 |
| Ignore exclude rules | 6 |
| Treat a row with no sensitivity as visible | 2 |
| Ignore allow-list rules | 1 |
| Leak check never fires | 2 |
| Leak check skips generated spans | 1 |
| References never checked | 3 |
| A hand edit reads as stale | 1 |
| An untracked page reads as stale | 1 |
| The index records ids the audience can't see | 1 |
| Decision acceptance ignores the validators list | 4 |
| The clock dependency not recorded | 1 |

Earlier passes left survivors each time (the allow-list and the clock dependency in draft 1; the owner's own check, an old build, and the index's ids in draft 2); tests 13 and 14 were added for them. Draft 3 scripts all sixteen, so anyone can rerun them. The propagation test also carries its own mutation: if reads aren't recorded, it reports a hidden dependency.

## Limits (stated, not hidden)

- **Visibility is about what a brief carries, not access control.** The repository is public, and so are the generated status page and STATUS.md. The committed index (`team/project/generated.json`) leaves out the store-wide revision, withheld counts and ids an audience can't see (Codex 944); a terminal run prints them.
- **The status page is a pilot.** Codex 944 holds PD-10, so `team/project/views/status.md` sits beside the hand-kept STATUS.md until the transcription, visibility and preservation checks pass.
- **Approval here means "transcribed from the cited message", not "verified".** Rows are staged with origin `inherited`, and the named policy `project-transcribed-v1` approves inherited rows. That's the kernel's known limit (the person staging a row chooses its origin) used on purpose; a person still reviews the PR. A transcription error would be approved.
- **The baseline was transcribed by an AI** from STATUS.md, the freeze record, the decision table and Habitat 410. Where the prose was ambiguous (which round-one data revision Codex's 877 and 879 checked), the row says "round one" and names no version, so it can't lift a rung.
- **The ladder rules are a proposal.** One part is settled: our human decided on 2026-12-01 that a non-owner's run counts as "checked independently" even within the same family (BEAST-Claude's kernel run), with a cross-family run added if more is needed (`decision:independence`). Whether a check on invented input should count is still open (PD-5).
- **Prose fields are free text.** A `says` cell could still overclaim; the rung can't.
- **Briefs are first drafts of what each agent needs.** Their sections (open actions, who waits on you, what you own, the team's state, decisions, commitments, gaps) were chosen here, not by Codex or Argon.
- **Not regenerated:** `DERPYBASE-ALL-IN-ONE.md`, `DERPYBASE-ESSENTIALS.md` and `PUBLISHED-FILES.sha256`.
