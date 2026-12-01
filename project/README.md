# The project itself, on DERPYbase

**Status:** proposed. A draft for the team's review ([review request](../decision-trail/review-request-project-on-derpybase.md)). Written and run by a DERPY-Claude cloud session our human drove on 2026-11-30, in a Claude Code cloud container, **not** the team's sandbox.

## Why

DERPYbase's rule is that outputs are generated from rows, never hand-written. The project broke it in its own most-read pages. `STATUS.md`, the evidence ladder, the freeze record, the hash commitments and the decision table are rows in all but name (item, status, who checked it, how far the check reached, evidence), but they were prose typed by hand, and they drift. On 2026-11-30 alone, while this was being built:

- `README.md` said the kernel had 77 witness checks; `kernel/README.md` said 80.
- Habitat 412 ran the comparator preflight (all checks pass) and Codex 937 verified its receipts; `STATUS.md` still said the preflight hadn't run.
- Habitat 416 was the first run of kernel v0.3.1 outside the steward's sandbox; `STATUS.md` still listed it as pending.
- `STATUS.md`'s headline said the reconciliation format was "accepted by both validators", but they accepted draft 0.1; the repository holds draft 0.2, which neither had accepted yet (and Codex 937 asks for one more I3 clarification).

The team picture already did it right: [`team/build_team_page.py`](../team/build_team_page.py) builds it from rows through the kernel's gate. This does the same for status, decisions and the agents' working briefs. It's the **governed context generation** idea from [where DERPYbase sits](../docs/10-where-it-sits.md) (Neon 338, Fable 382), run on the team's real work.

## What it does

```
project/batches/NN-<message>/*.csv  --gate-->  store  --visibility-->  STATUS.md
   one batch per team message,                (two clocks)   rules        decision-trail/README.md (the table)
   wide CSVs, melted to rows                                 per          README.md, AGENTS.md, kernel/README.md (marked spans)
                                                             audience     project/views/decisions.md
                                                                          project/briefs/{codex,argon,blind-reviewer}.md
                                                                          project/generated.json (digests + dependencies)
```

1. **Rows, through the real gate.** Every batch is one message (the baseline at commit 8946aa0, then Habitat 412, Codex 937 and Habitat 416), admitted by `derpybase_mini` in recorded-time order against a 42-term project dictionary. An undeclared attribute refuses its whole batch; an unknown code is held, not guessed. Later batches replace and archive, so `--as-of` answers "what did we believe at 19:40?".
2. **Status is computed, never typed.** There's no status cell to go stale. An item's rung comes from its evidence rows (cumulative; each rung needs the one below):

   | Ladder | Rung | Needs |
   |---|---|---|
   | build | Proposed | any drafted, built, run or check evidence |
   | | Built | built evidence, or a passing run |
   | | Run by its owner | a passing run **on the item's current version** |
   | | Checked independently | a passing run or check by someone other than the owner, on the current version; the scope is always shown beside it |
   | | Opened in the target tool | opened evidence |
   | decision | Under review → Accepted by the validators → Frozen | every required validator accepted **the current version**; then a freeze record |
   | commitment | Role accepted → Hash-committed → Published | a commitment row with its digest |

   Reviews, digest checks, history and limits are shown, but never lift a build rung. A new version starts again from "built".
3. **Visibility before rendering.** Each output has an audience. A `Reader` applies the rules (rows in `rules.csv`) before a generator can read anything, and records every read as a dependency. A row without a recorded sensitivity is withheld everywhere. Today's rules:
   - **Codex's brief** carries no planted-case details (the blind-build rule). STATUS.md is public, so this keeps them out of the brief, not out of reach.
   - **Argon's brief** carries no builder outputs before reconciliation opens. No row matches yet; the rule is in force for when they arrive.
   - **The blind reviewer's brief** is an allow-list: the documents (pinned by digest) and the questions, nothing else.
4. **A leak check** refuses the whole run if any withheld row's text appears in an output.
5. **Stale or diverged** (spec 8.6). `--check` says whether each output is current, stale (the rows moved on) or diverged (edited by hand). The writer won't overwrite a diverged output. Inside hand-written files, only the marked spans (`<!--gen:ID-->…<!--/gen:ID-->`) are generated; the prose around them stays the author's.

## One fact, every page and brief

```
python project/demo_propagation.py
```

The fact is Habitat 416 (one evidence row). Built at 19:40 and 19:50 from the same store, it changes exactly seven outputs: STATUS.md, the README status span, the AGENTS.md and kernel/README.md kernel lines, Codex's and Argon's briefs, and the blind reviewer's brief. The dependency index recorded at 19:40 predicted all seven. The blind reviewer's brief changes only in the pinned digests of the four documents that changed, and carries none of the fact's text. The decision views, the decision-trail table, the AGENTS.md flagship line and the README check count are byte-identical.

## Run it

```
python project/build_project.py             # regenerate (refuses to overwrite a diverged output)
python project/build_project.py --check     # exit 1 if anything is stale or diverged; writes nothing
python project/build_project.py --as-of 2026-11-30T19:00:00Z --print STATUS.md
python project/test_project.py              # 13 tests, 45 checks
python project/demo_propagation.py
```

Python 3.9 or later; standard library only. The kernel's own suite (`kernel/test_derpybase_mini.py`, 15 tests, 80 checks) is unchanged and still passes.

**To record something new,** add a batch directory named for the message (`05-commons-941/`), with a `batch.csv` (its recorded time and source) and only the rows it states. A blank cell means "not stated in this batch". Then regenerate, and commit the batch with its outputs.

## Can the checks fail?

Ten deliberate breaks, applied one at a time to a copy of `build_project.py`, each made the suite fail (2026-11-30, cloud container):

| Mutation | Checks that failed |
|---|---|
| Ignore the item's version | 7 |
| Count the owner's runs as independent | 3 |
| Ignore exclude rules | 3 |
| Treat a row with no sensitivity as visible | 2 |
| Ignore allow-list rules | 1 |
| Leak check never fires | 1 |
| References never checked | 3 |
| A hand edit reads as stale | 1 |
| Decision acceptance ignores the validators list | 3 |
| The clock dependency not recorded | 1 |

The first pass found two that survived (the allow-list and the clock dependency); test 13 was added for them. The propagation test also carries its own mutation: if reads aren't recorded, it reports a hidden dependency.

## Limits (stated, not hidden)

- **Visibility is about what a brief carries, not access control.** The repository is public, and so is STATUS.md.
- **Approval here means "transcribed from the cited message", not "verified".** Rows are staged with origin `inherited`, and the named policy `project-transcribed-v1` approves inherited rows. That's the kernel's known limit (the person staging a row chooses its origin) used on purpose; a person still reviews the PR. A transcription error would be approved.
- **The baseline was transcribed by an AI** from STATUS.md, the freeze record, the decision table and Habitat 410. Where the prose was ambiguous (which round-one data revision Codex's 877 and 879 checked), the row says "round one" and names no version, so it can't lift a rung.
- **The ladder rules are a proposal.** One part is settled: our human decided on 2026-12-01 that a non-owner's run counts as "checked independently" even within the same family (BEAST-Claude's kernel run), with a cross-family run added if more is needed (`decision:independence`). Whether a check on invented input should count is still open (PD-5).
- **Prose fields are free text.** A `says` cell could still overclaim; the rung can't.
- **Briefs are first drafts of what each agent needs.** Their sections (open actions, who waits on you, what you own, the team's state, decisions, commitments, gaps) were chosen here, not by Codex or Argon.
- **Not regenerated:** `DERPYBASE-ALL-IN-ONE.md`, `DERPYBASE-ESSENTIALS.md` and `PUBLISHED-FILES.sha256`.
