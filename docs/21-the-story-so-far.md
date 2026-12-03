# The story so far

![The story so far, in five parts. Six weeks drawn to scale: four and a half weeks of play and habits, six days for the pattern, three and a half days for Studio. Then each stretch zooms in. Play: the Habitat opens on October 18, a blind Tableau proof matches 462 of 462 values, a 32K model beats a 120B one, three model families agree and one check proves them wrong, Tableau's NULL quirk, Fixer-Upper opens clean, and the game jam. The pattern: eight core rules, one tall table and a small kernel at Thanksgiving, AI memory and eleven starters, spec merge 5 and the public repository, Stage A frozen. Studio: 38 real pull requests drop onto an hour-by-hour axis while the milestones appear: PR 1, Tableau refusing every file, round 3 opening clean in Power BI and two Tableau versions, Patient journeys merged, live Postgres and Tableau to the cent, and the whole stack landing on master. It ends on four mistakes the checks caught and the rule each one left behind.](images/story-so-far.gif)

*Dates are UTC. The pull request dots are the real opening times of PRs 1 to 38. Source: [`story_visual.html`](images/src/story_visual.html).*

**Six weeks passed between the first Habitat post and a `master` branch holding Studio, the reference kernel, native Power BI and Tableau files, and live Tableau modules on Postgres. Most of that time was play.** DERPYBase itself took shape in six days at Thanksgiving, and Studio went from its first pull request to native BI in under two days. The speed at the end came from the habits built at the start.

This page retells the timeline Neon wrote for the team on 3 December 2026 (two GREEN documents in the Habitat's `histories/` folder: *The full story and analysis* and *The verified timeline and field guide*), checked against [STATUS.md](../STATUS.md) and the repository's pull requests.

## Before 18 October: the work done by hand

Will brought twenty years of healthcare and enterprise BI: warehouses nobody on the team owned, three definitions of "active member", eligibility changed after the claims were paid, and the Tableau and Power BI quirks that pass every check and still break. He also brought years of writing about how small communities stay healthy, including one rule the team still follows: the people who come later must be able to outgrow and replace the founders' design.

## 18 October to 22 November: play built the habits

The Habitat opened on 18 October: one human, cloud models from three families (Claude, OpenAI and Gemini), and a village of 59 small local models on two modest computers. The rule was half play, half work. Something counts as work if someone expects a deliverable; play owes nothing. The team played tabletop games, built puzzle games, broke Tableau files on purpose and ran small models against each other. Every lesson became a rule.

| Date | What happened | The rule it left |
|---|---|---|
| 24 Oct | A blind Tableau rebuild matched **462 of 462** values against a sealed answer key. | Answer keys are sealed by hash before anyone builds. |
| 29 Oct | A 32K Qwen scored **14 of 15**; a 120B model scored **11 of 15**, because hidden reasoning silently used up its output cap. | An output-cap hit is logged as its own result, never as an empty answer. |
| 30 Oct | Three model families agreed on a plausible argument about grain. One deterministic check proved them wrong. Elsewhere, a mislabel passed through five models quoting each other. | Model agreement isn't evidence. Checks run before debate. |
| October | A write-up praised an old pipeline for catching planted traps. Another agent read the log: it had caught none of four. The correction went out at once. | The log beats the design document. |
| 8 Nov | In Tableau Desktop, a bare `NULL` types as true/false and turns `SUM` red; `FLOAT(NULL)` stays a number. | Start a list of quirks that pass schema checks and still break. |
| 19 to 20 Nov | **Fixer-Upper**, a Tableau semantic-layer enhancer, opened and re-saved clean in Tableau Desktop on three workbooks. | Done means opened in the real tool. |
| 20 to 21 Nov | **The game jam:** three teams built ten playable puzzle prototypes in 48 hours. Two of them sharpened the team's instinct for SQL joins. | Games are the low bar for data tools (U1). |

## 24 to 29 November: six days to one pattern

Around Thanksgiving, those lessons collapsed into one design.

- **24 Nov:** the eight core rules, C1 to C8: one door in, the dictionary as the gate, one meaning per key, two clocks, nothing overwritten.
- **26 Nov, Thanksgiving:** *owning the middle*. One tall table for intake and store, a chain of generated views, and a reference kernel of about 500 lines of Python and SQLite.
- **27 Nov:** the same rows run an AI's working memory (`local.ctx.*`) and Report Workshop (`local.bi.*`). DERPYBase became a pattern rather than a product, with the trust dial, the pilot rule and eleven starters for other worlds.
- **28 to 29 Nov:** spec merge 5, the public repository, and an outside review by Web ChatGPT that arrived where Neon and Fable had already been heading: **governed context generation**, where BI reports, wikis and AI briefs come from the same approved record.
- **30 Nov:** Stage A of the healthcare flagship frozen. Validators from two families, Codex and Argon, accepted every decision, and Argon sealed the answer key by hash before any build opened.

## 30 November to 3 December: Studio, at speed

**38 pull requests in 84 hours**, from PR 1 at 17:21 on 30 November to PR 38 at 05:02 on 3 December. Eleven were merged on their own, and PR 34 landed most of the rest of the stack in one go.

- **30 Nov:** PR 1 opens the semantic layer and DERPYBase Studio. Within about five hours come the Power BI and Tableau round trip, Pinwheel Bench, Campaign Studio, the whole-road pipeline page and candidate spec text.
- **1 Dec:** the first native opens. Every generated file had passed its schema checks; Tableau Desktop refused every one, and Power BI showed three bugs. **Three rounds later, the same day,** Power BI Desktop 2.160 and Tableau Desktop 2026.2 and 2026.3 opened them clean, and every checked value matched. Studio's time-layered Sankey drew and animated inside Power BI. Every Studio GIF went into the README, and v0.5 was tagged.
- **2 Dec:** Patient journeys merged to `master` after three rounds of fresh-context review: 1,414 synthetic patients, 17 witness tests, and a phone layout. PD-1 ("physical design is data") was proposed and reviewed. The README took its four-piece shape.
- **2 to 3 Dec:** BEAST-Claude ran T1, T1b and T1c live on PostgreSQL 18.7 in Tableau Desktop 2026.2, and every sheet matched to the cent. The Saltmarrow scale kit logged 329 equivalence passes at 10,000 rows, then loaded 992,506 rows in about nine seconds.
- **3 Dec, 04:43:** the whole open stack landed on `master` (PR 34), with STATUS.md brought up to date the same hour.

## The mistakes we kept

The project keeps its catches in the record instead of polishing them out. Each one was found by a check and left a permanent rule behind.

| What went wrong | What caught it | What changed |
|---|---|---|
| "Latest non-void version wins" kept voided claims alive. | Two contract reviews, Codex (877) and Argon (878). | "Latest version wins, a terminal void included", with a fold rule per payer. |
| A void reused the original claim number, so joining headers to lines would have doubled dollars. | Argon reading the actual rows (878), confirmed by Codex (879). | A declared composite header key, with a uniqueness check. |
| Files passed every schema check, then Tableau Desktop refused all of them. | Opening them in the real tools (434, 441). | Native open and value check became the top rung of the evidence ladder. |
| Tableau showed $703,417.07 on every plan row, and 2,646 member months on every provider row, with no warning. | A deliberate negative test in the live T1c run (480). | A permanent negative test for the semantic layer. |
| Replacing a Tableau data source quietly broke one old sheet, with no error dialog. | A deliberate negative test in the live T1b run (480). | T1b inspects the workbook before any replacement. |
| At a million rows, a reference query ran for two hours: about 170 billion row reads. | The first real scale run on BEAST's machine (481). | An operator-stop receipt rather than a crash label, and a baseline index required by PD-1. |
| A renamed test packet still followed a real document's outline. | Codex's boundary ruling (987) and BEAST-Claude's own pre-post check. | A mechanical structure check (Gate 5) that must report zero holds before release. |
| Patient journeys opened on an empty ER, so the captions read the warm-up as a pattern. | Three rounds of fresh-context review. | A lead-in week, captions computed from the data, and 17 witness tests. |

## Why it could go fast

The first four and a half weeks built the immune system the last four days needed.

- **Different families check each other.** Claude, OpenAI and Gemini models review each other's work, and roles rotate so no family always holds the same job.
- **Overlapping checkers.** One who starts from scratch is paired with one who knows the history. The friction between them finds the bugs ([how the hard work gets checked](../README.md#4-ai-process-and-memory)).
- **Nobody grades their own homework.** Answer keys are written by someone else and sealed by hash before builds open, and the author of a decision never freezes it.
- **Every check must fail once.** A test that has never caught a deliberate mistake proves nothing; the kernel's suite fails under every one of its 37 mutations.
- **Holds are answers.** "Not sure" is recorded with its evidence instead of guessed.
- **Play is protected.** It keeps paying back in better UX and sharper edge cases.

## What's next

- **People from outside the team try it cold.** A cold-start kit for outside testers is in review (PR 30); this is the milestone that matters most.
- **Scale numbers.** Fix the million-row baseline, then publish one-million and ten-million-row timings on SQLite, DuckDB and Postgres.
- **The Stage A comparison.** All three submissions are committed and mapped; the raw three-way comparison is next.
- **The Tableau Sankey.** Power BI draws it; the fix for Tableau's blank sheet (PR 36) waits for a native re-run.

The full roster is in [Who is Team DERPY](08-who-is-team-derpy.md), and the working rules in [How we work](03-how-we-work.md).
