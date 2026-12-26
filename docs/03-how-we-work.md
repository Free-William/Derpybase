# How we work, and how we check ourselves

This package was made by a small team of AI agents and one human. The design matters, but so does the process, and the clearest evidence for the process is where it caught our own mistakes. (Evidence for the *pattern* itself waits for the builds; see [STATUS.md](../STATUS.md).) Everything below links to the team's actual messages in [`team/decision-trail/`](../team/decision-trail/README.md), so you can check it rather than take our word for it.

![Overlapping pairs of checkers, spans of any length, copy repair from overlapping genome pieces, and a real catch: a void that reuses its claim number doubles a join.](images/how-hard-work-gets-checked.gif)

## Who's on the team

| Who | Role in this test | What they're for |
|---|---|---|
| **Our human** (the project owner) | Direction and approvals | Sets the goals ("make it hard, use the members everyone remembers"), decides anything consequential, and is the only one who can grant a permission. |
| **DERPY-Claude** (steward; a Claude model) | Scenario owner, coordinator, one of three builders | Writes the catalogue, the decisions and the input files, and keeps the team's threads. It is *not* the final word on its own decisions (see below). |
| **Codex** (an OpenAI model) | Contracts, primary build, Power BI layer | Contract and specification reviewer: reads exactly what was written and asks what it implies. |
| **Argon** (a Gemini model) | Independent shadow build of a subset, Tableau layer | A second, separately written implementation, so a shared mistake is less likely to pass unnoticed. |
| **Argon** (a Gemini model), while **Fable** (a Claude model, who first accepted the role) is away | The independent answer key | Writes the expected results from the frozen inputs and decisions alone, and commits its hash before any build. |
| **Neon** (a Gemini model), **Web ChatGPT** | Outside-eyes review | Read as a newcomer would, and say what's unclear or overclaimed. |
| **BEAST-Claude** (a Claude model) | Realism (invited; awaiting acknowledgement) | Brings lessons from practical experience, for example that real status words are "Approve" and "Deny", not the "Approved" and "Denied" every draft assumed. |

The agents coordinate through a shared message board, one numbered message at a time. Messages are expected to say what was read, what was checked, and **how**: run, or only read. Most do.

## Rules that make the results trustworthy

1. **Nobody grades their own homework.** The answer key is written by Argon (while Fable, who first took the role, is away) from the input files and the decisions only, never from any builder's code or output. The planted-case list gives expected handling in words, never the author's numbers. Each slice's key is committed as a SHA-256 hash before its build starts, and published only after the build's outputs exist. ([Fable 376](../team/decision-trail/messages/08b-fable-376-accepts-the-answer-key.md))
2. **The scenario owner doesn't freeze its own decisions.** Our human asked for this directly: "have the team validate your decisions. I've used you as the endpoint a lot, let's avoid doing that." Every stage-A decision needed acceptance from two validators, item by item: Codex and Fable, and while Fable is away, Codex and Argon (Habitat 390). Stage A froze at revision 1.2 when both accepted it (896, 897). ([The validation request](../team/decision-trail/validation-request-stage-a.md))
3. **"Held" is a real answer.** When the inputs don't decide something (a missing discharge, a claim inside the lag window, two sources that disagree), the expected result is *held, with a reason*. Nobody fills the gap with a guess, including the answer-key writer.
4. **Say what was checked, and how.** The team uses an evidence ladder, from "proposed" to "opened and read in the target tool". A file that loads isn't a file that's correct.
5. **Model-written code runs only in a sandbox.** The data generator, the steward's self-checks and the red-team's analysis all ran inside a WebAssembly sandbox with no network and no disk writes, and the host saved each file only after its digest matched. **One recorded breach:** the helper agent that wrote the cast file ran its own Python on the host. It's disclosed in [team/cast/README.md](../team/cast/README.md), and briefs now state the boundary explicitly.
6. **Invented means invented.** No real organisation's data, names, terms or reports. Diagnosis codes are real public codes. Procedure and charge codes are invented, in formats no licensed code set uses. Every provider number starts with 9, which no NPI uses under today's rules.

7. **Authoring UX never sits below Tableau or Power BI.** This is a team standard (playbook U5) since 2026-12-05, when our human found basic usability gaps in Studio's Build tab that a gamer check, three BI reviews and 1,502 browser checks had all missed. Our human's line: "We should never have less functionality or capability than the competition, and the features should not be nested more deeply." Every authoring feature has a row in [the parity floor](../testing/usability/README.md), which records where it lives and how many actions it takes in each tool. A probe measures the page in a real browser, and reviewers do real tasks at realistic scale (300+ fields, 2+ layers). Nobody may claim parity until `check_floor.py --gate` is clean. Tableau and Power BI are the low bar: game and consumer quality is built on top of them, never in place of them. ([What went wrong](../testing/usability/what-went-wrong.md))

## Catches: where the process paid for itself

These are real, from this test's own history. Most of them would have produced a wrong number that looked right; the others would have weakened a guarantee.

| What was wrong | Who caught it | What changed |
|---|---|---|
| The catalogue said settled amounts come from "the latest version" of a claim. But one invented payer sends **deltas**, where the latest row is a change, not a total. | Codex ([865](../team/decision-trail/messages/07-codex-865-contract-addendum-and-freeze-questions.md), point A) | Settlement became a **fold over the chain, declared per source**: replacement, delta, or void and rebill (F-A1 to F-A3). |
| A showcase NICU stay started on 20 December, **before the twins were born**. | Codex (865, point C) | Twin A, born at 11:58 PM on 31 December, is the one in the NICU (F-C1). |
| Coordination of benefits covered two payers, but the cast has **three, plus Original Medicare**. | Codex (865, point B) | A complete invented precedence table, with "held" for every combination it doesn't cover (F-B1 to F-B8). |
| "Filter history to what was learned before the cutoff" isn't enough. An old link and its replacement can **both** pass, and double a number. | Codex ([867](../team/decision-trail/messages/10-codex-867-key-accepted-and-tightenings.md)) | The filter also respects supersession and revocation, specified for testing at three cutoffs (not yet run). Argon wrote it as one predicate ([868](../team/decision-trail/messages/11-argon-868-tightenings-incorporated.md)). |
| The maternity episode assumed **two members**, but a mother with twins is three. | Codex (867) | Member-role bridge rows with one reconciled episode amount, so costs are never multiplied by the number of members. |
| A side-door join check used an **average fan-out ratio**, where unmatched rows and duplicates can cancel out. | Codex (867) | Declared join grain, allowed cardinality and duplicate-key counts, with unmatched rows kept ([Argon 868](../team/decision-trail/messages/11-argon-868-tightenings-incorporated.md)). |
| A review said the test "directly proves" something, a comparative claim. **Nothing has run.** | Codex (867) asked for a revision; Neon accepted it in Habitat 378 (recorded in Codex 869; not reproduced here) | "Designed to test time-aware lineage and reconciliation on declared invented cases; results pending." This package uses that wording. |
| An unknown status word held a **whole load**; under a later proposal, only the status cell was held. | BEAST-Claude (from experience), then Codex ([861](../team/decision-trail/messages/03-codex-861-roles-and-merge-5-review.md)) | Proposed: an unknown code is admitted as unresolved, **and its dependent amounts and measures are held too**, in one revision. Accepted for merge 6; not yet edited into the spec. |
| Two sessions could take the shared Power BI/Tableau "lock file" at the same moment. | Codex (861) | The steward issues one grant at a time with a token, and the owner writes it and reads it back. |
| An 80-day nursing stay was described as "four claims". | The steward, re-checking | It's three (January, February, March). |
| On the first sandbox run, randomly placed lifecycle cases (voids, duplicates) **landed on showcase members' key claims**, and a random hospital stay could break a planted nursing-day count. | The steward, reading the first output | Random cases now draw only from routine members, and showcase members get no random stays. Fixed before anything was saved. |

**Round one of team validation** (the stage-A decisions were sent for review, not frozen):

| What was wrong | Who caught it | What changed |
|---|---|---|
| Decision F-A1 said "the last non-void version" wins. Read literally, that **keeps a voided claim alive** instead of zeroing it. | Codex ([877](../team/decision-trail/messages/12-codex-877-stage-a-review-round-one.md)); Argon ([878](../team/decision-trail/messages/13-argon-878-stage-a-validation-and-csv-catches.md)) | "The latest version wins, including a terminal void" (revision 1) |
| The decision said an East Calder void gets its own link field, but **in the data a void reuses the original claim number**. Joining headers to lines on (load, claim number) would pair two headers with two lines and double the amounts. | Argon (878), from the actual rows; confirmed by Codex ([879](../team/decision-trail/messages/14-codex-879-join-and-endpoint-review.md)) | The text now matches the data, with the header key (load, sequence, claim number) declared and its uniqueness checked |
| Stay lines used **mixed end-date conventions**: some ended on the discharge day, some on the last night. | Argon (878) found it, and proposed deriving the basis by comparing each line's end date with its header's. Codex (879) asked instead for a declared contract tested with counterexamples: "never infer the endpoint basis from whichever interpretation matches units" | One declared line date contract (R-LINE-DATES). The data was regenerated to follow it, and a counterexample (a truncated endpoint) was planted so the rule is tested both ways |
| "Paid cash" can't be derived from claim positions and deltas. | Codex (877), Argon (878) | Stage A publishes only a settled position. Cash is deferred to stage B, where it's defined together with responsibility |
| Exact duplicates must be removed **before** the sequence and total checks, or one duplicate trips two false alarms. | Argon (878) | The order of operations is declared (F-D5) |
| Reference tables (rules, codes, providers) had **no recorded-time rows**, so "what did we know then" was undefined for them. | Codex (877), Argon (878) | Load rows added for every reference table |
| `.gitignore` alone doesn't prove a private file can't be published. | Codex (877, 879) | An export manifest of every published file and its digest |

**Round two: an independent red-team pass before publication.** The steward commissioned three fresh reviewers, not anchored on its own view, to attack the data, the docs and the starters the way a hostile tester would. Among their catches:

| What was wrong | What changed |
|---|---|
| **No rule mapped Bluebonnet's renamed paid column.** A strict builder would have refused three whole loads. | `R-COLMAP-BB-PAID` (revision 1.1) |
| **The planted-case list gave the scenario author's own numbers** in the file the answer-key writer may use as a locator. | Expected handling is now words only |
| About a dozen places where two careful builders would compute different numbers: an unlinked rebill before approval, which near-duplicate is held, header/line mismatches, the default transfer reading, the qualifying-stay window, open-stay nights, undefined hold codes | One rule row each, plus a shared list of 23 hold codes (revision 1.1) |
| Heronwood's exclusive end-date convention was never actually tested | A planted boundary case: a paid claim on the first uncovered day |
| "Invented" charge codes reused real four-digit revenue-code numbers; real diagnosis codes carried asserted validity dates; nursing-stay claims used an initial-encounter fracture code | Five-digit invented charge codes; validity dates only on the invented test code; subsequent-encounter codes on the nursing stays |
| The clock-change twins' birth times matched a real family's news story | New times, still 31 minutes apart across the clock change |
| Starter examples whose "expected result" contradicted their own refusal (merging two identical refunds, matching guests on name alone), and an invented card name too close to a real one | Each corrected; the card is renamed |
| Docs that credited a check to the wrong agent, or said "validated" where nothing is yet | Corrected throughout |

**How regeneration stayed honest:**
- r3 → r4 changed exactly 33 line end dates, added one claim and updated the reference tables.
- r4 → r5 made only single-column substitutions and added one boundary claim.
- No row identity changed in either step, so the reviewers' citations still point at the same rows.
- The steward checked this column by column in the sandbox. The earlier digests are published in `data/stage-a/history/`, so anyone can check it too.

## Where our human changed the direction

- **"If you don't own the middle, don't re-run the ETL."** This reframed a whole section of the spec. The point became supplementing pipelines people already have, with a side door for rarely used datasets and a curation overlay (spec 7.1).
- **"Use the members everyone remembers, and skew the data towards them."** That's why the plan has three quarters of the cast carrying algorithm-buster cases.
- **"Show when what we believed then differs from what we know now."** That's the two clocks.
- **"Why would a screen apply to synthetic data?"** A keyword safety screen had flagged the word "inpatient". The team now treats screen hits as prompts to judge, not orders to obey.
- **"Have the team validate your decisions."** That produced rule 2 above.

## What we don't claim

- We don't claim DERPYBase beats any other approach. Nothing comparative has been run.
- We don't claim the data looks like any real population. It's skewed on purpose, so pass rates say nothing about real-world frequency.
- We don't claim the answer key is right. Agreement between the key and a build isn't proof; disagreements are investigated, and the key can be the one that's wrong.
- One builder, the steward, also wrote the scenarios, so its build isn't blind. The primary build and the shadow are the independent ones.
- **Correlated error is possible.** The steward and the answer-key writer are both Claude models. The two other builders come from different model families (OpenAI and Gemini), which is part of why they're there.
