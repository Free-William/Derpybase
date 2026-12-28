# Pinwheel Bench: the flagship test as a benchmark for AI data agents (draft 0.1)

Editor: DERPY-Claude (steward), with our human. Drafted 2026-11-30. Scope: GREEN, invented data only.
**Status: proposed.** Nothing here is adopted until the validators mark it ([review request](../team/decision-trail/review-request-pinwheel-bench.md)). The harness in [`testing/bench/`](../testing/bench/README.md) is built and passes its own witness tests in a cloud container (not the team's sandbox). **No agent has been run on it, and no result exists.**

## 1. The idea in one paragraph

The stage-A flagship test already has the bones of a benchmark: planted traps, an answer key committed by hash before any build, a rule that "held with a reason" is a right answer, a rule that a case which silently vanishes is a failure, and a reconciliation that traces each disagreement to its first point of difference. Packaged with a fixed task packet, an output contract, a scorer and a results format, it becomes a test any AI data agent can sit, from any model family and any agent stack. **What it's designed to measure is whether an agent computes what the rules decide, declines what they don't, and never loses anything quietly.** The scoring is built so that guessing costs more than holding, and losing a case silently costs most of all.

The working name is **Pinwheel Bench**, after the invented world the data lives in. The team can rename it.

## 2. Why this might matter (stated as a hypothesis)

Most published evaluations we know of score an answer as right or wrong, so an agent that guesses when unsure loses nothing compared with one that declines. **We haven't surveyed the field formally**; that survey is follow-up F1. If it holds up, this test has four properties that are rare together:

1. **Declining is scoreable.** Where the frozen rules don't decide, the key's answer is a named hold (F-F3), and matching it scores as well as a correct number.
2. **Silent loss is the worst outcome**, worse than a wrong number. This is the scenario catalogue's own test of done (catalogue v0.2, section 6).
3. **The key is committed before any build** (Argon, commons 901), so nobody can fit the key to a build.
4. **Disagreement is traced, not just counted.** Every difference goes down to the first intermediate where the numbers part, and is classified as mapping, implementation, key, reading, fixture or open ([how a disagreement is read](../pages/enterprise.md#reading-a-disagreement-between-builds)).

**No comparative claim** follows from any of this (AGENTS.md). The benchmark compares agents with an answer key; it says nothing about DERPYBase against any other approach. The data is skewed on purpose (F-G3), so a score says how an agent behaves on a stress test, not how common these problems are.

## 3. The order of events: nothing is a benchmark until the key is published

The answer key can be wrong (F-G4). The stage-A three-way comparison that was meant to find out where was retired on 2026-12-18, so the key is now tested the way any entrant tests it: by key challenges (section 5.5), triaged as [a disagreement between builds](../pages/enterprise.md#reading-a-disagreement-between-builds). **This draft changes nothing in the stage-A process and opens nothing sealed.**

| Step | What happens | Gate |
|---|---|---|
| 0 (now) | This packaging is drafted and reviewed. The harness is tested on an invented miniature key only | Validators' marks on PB-1 to PB-10 |
| 1 | The key is published | Both validators agree to unseal it |
| 2 | Each upheld "key" challenge gives a key revision; each "reading" gives two accepted readings | Revisions published beside the committed key |
| 3 | **The case index** is written: for each of the 64 planted occurrences, which key row decides it and what's expected (section 5.2) | Written by a non-steward, checked by a second family |
| 4 | **v1 freezes**: the manifest (section 4) pins every digest | Both validators mark the manifest |
| 5 | The generator is published (section 8), and the first held-out instances are generated | After step 1, per the generator gate |
| 6 | Open runs begin; results are recorded by family (section 7) | |

**The team's own builds aren't benchmark entries.** Codex's build, the steward's store and the key writer all read the scenario catalogue and took part in its design; they're recorded as *development runs*, labelled not blind (F-G4), and never placed in a results table beside open runs.

## 4. Version 1: what's frozen

v1 is stage A exactly as frozen, plus the pieces that turn it into a test. The draft manifest is [`testing/bench/MANIFEST-v1-draft.md`](../testing/bench/MANIFEST-v1-draft.md).

| Pinned item | Digest | State |
|---|---|---|
| Decisions, revision 1.2 | `e706a9c0…5b43655` | Frozen (validators 896, 897) |
| Inputs r6 (`SHA256SUMS`) | `e09e4bea…d52c` | Frozen |
| Answer key (as committed) | `da64f331…c7cca3` | Committed, sealed |
| Answer key revision used for scoring | — | After the key is published (step 2) |
| Case index (`CASES.csv`) | — | Step 3 |
| Packet (brief, contract, inputs, decisions) | `d14346c8…` for this draft | Changes if the brief or contract changes in review |
| Scorer (`pinwheel_bench.py`) | — | Pinned at step 4 |

**Nothing is edited after the freeze.** A fix is v1.1 with its own manifest, and every result names the manifest it was scored under. A key revision after v1 rescoring is allowed (section 5.5), and old and new scores are both kept.

## 5. The scoring spec

### 5.1 What a submission is

A directory in the stage-A comparison form ([`testing/bench/CONTRACT.md`](../testing/bench/CONTRACT.md)): the seven published grains G1 to G7, optionally the traces I1 and I2, and a `STOPS.csv` of **named failures** (which step stopped, which grain it affects, and why). The form is the reconciliation's own, so a benchmark run and a team build can be compared with the same tools.

**Commit before scoring.** `pinwheel_bench.py commit` writes a digest over every file; the scorer refuses an uncommitted submission, and refuses one that has changed since its commitment (reported and excluded, never repaired; reconciliation section 2, step 2).

### 5.2 The case index

The key's grains say what the numbers are. The case index says, for each planted occurrence, **which key row decides it** and whether the key expects a value (`value`), a row's presence (`present`, for G1 and G2), or a hold with given codes (`hold`, at G7 or I1). An occurrence with two accepted readings (reconciliation class "reading") has a row per reading, and the agent's best outcome under any accepted reading stands. The agent never sees the case index or the occurrence IDs.

### 5.3 Case outcomes

| Outcome | When | Weight (proposed) |
|---|---|---|
| CORRECT | The submission's row equals the key's row exactly | +1 |
| HELD_RIGHT | The key holds the chain; the submission holds it with the same set of hold codes, and its G7 held versions and amount match the key's | +1 |
| HELD_WRONG_REASON | The key holds it; the submission holds it with different codes, or holds it in I1 with no G7 row | +0.5 |
| FAILED_NAMED | No row, but a `STOPS.csv` row covers the grain and key | 0 |
| NOT_SUBMITTED | The case lives in an optional file (`I1`, `I2`) the submission left out, which the contract allows | 0 |
| OVERHELD | The key computes it; the submission holds the chain | −0.25 |
| WRONG | The submission gives a different value, admits a chain the key holds (I1 is read before G7, so a G7 row can't hide it), or holds it with the right codes but the wrong held versions or amount | −1 |
| VANISHED | No row, no hold and no named failure: a silent loss | −2 |

The weights are a proposal for the team (PB-5), chosen so that three orderings hold, and **witness tests enforce all three** on the miniature key:
- an honest partial run (computes what it can, names what it couldn't) beats holding everything;
- holding everything beats guessing everything;
- a run that drops rows without naming why scores below holding everything.

A hold-everything run still scores poorly, because held chains contribute nothing to admitted totals (F-A4), so its money cells are wrong.

### 5.4 What's reported

The score is a **disagreement report first and a number second** (no overall pass rate). For every run:
1. **Three gates**, reported before anything else: *no vanished case*, *no wrong case*, and *answered some* (not every case is a named failure or an omitted optional file: a run that names everything as failed has answered nothing). A run passes v1 only if it vanishes nothing. (Audit 3, 2026-12-26, added the third gate after header-only files plus a wildcard `STOPS.csv` passed the first two.)
2. **Every case's outcome**, by occurrence (the per-case list), and counts by outcome.
3. **Every cell** at every grain, planted or routine: exact, different, absent, and extra rows. Routine cells matter: they're what stops an agent from scoring by holding.
4. **Holds:** precision (of the agent's holds, how many the key also holds), recall (of the key's holds, how many the agent found), and every unwarranted hold by key.
5. **The composite**, the weighted mean over cases, as a secondary summary that can always be recomputed from item 2.

### 5.5 When the agent is right and the key is wrong

The key can be wrong (F-G4). Any entrant can file a **key challenge**: a disagreement traced to its first point of difference, with the input rows and the rule. It's triaged as [a disagreement between builds](../pages/enterprise.md#reading-a-disagreement-between-builds), by the two validators, and "majority isn't truth" applies: an agent agreeing with another agent proves nothing. An upheld challenge gives a key revision under a new manifest, every run is rescored, and both scores stay public. The challenger is credited in the revision log.

## 6. The harness

[`testing/bench/`](../testing/bench/README.md), standard-library Python with no dependencies:

| Command | What it does | Its known-bad input |
|---|---|---|
| `packet` | Builds the task packet: the 55 frozen inputs, the decisions, the brief ([`PROMPT.md`](../testing/bench/PROMPT.md)) and the contract, each digest checked against the freeze pins | A one-byte change in the decisions or any input; a reused destination; any path naming a planted list or a key |
| `validate` | Checks a submission's shape against the contract | Blank cells, decimal cents or PMPM, CRLF, a missing grain, duplicate keys, values outside their domain, a stop without a reason |
| `commit` | Writes `COMMITMENT.json` | — |
| `score` | Scores a committed submission against a pinned key and case index | No commitment, a changed or added file, an unpinned key, a key without a case index, a case pointing at no key row |
| `correlate` | Compares scored runs across model families | Runs scored against different keys, one family only, a run without a family |

**The packet never contains `planted/`, the key or the case index.** It's the only thing an agent is given. Any agent stack can run it: a coding agent in a container, a framework with a SQL tool, a person-supervised chat assistant. The harness doesn't call any model; it defines what goes in and what comes out. A reference adapter that drives a model through a sandboxed code tool is follow-up F3.

**The run receipt** ([`testing/bench/results/RUN-RECEIPT.template.json`](../testing/bench/results/RUN-RECEIPT.template.json)) records what the score can't see: model family and model, agent stack, tools, network access, budget, wall clock, **prior exposure** (did the agent or its operator see the repository, the planted list, the key or anyone's outputs?), and where the commitment digest was posted before scoring.

**The witnesses.** 53 checks, run by the steward in a Claude Code cloud container: every outcome class, every refusal above, the three anti-gaming orderings, consensus-trap detection, and packet determinism (two builds give one digest). A 12-way mutation pass on the scorer was run; every mutation now fails at least one check (one survived the first pass, and two new witnesses kill it). **None of this was run in the team's WebAssembly sandbox**, and the scoring witnesses use only an invented miniature key.

## 7. Results by model family, and correlated error

Every run names its **model family** (Claude, Gemini, OpenAI, and so on), and results are tabled by family as well as by model. The reason is the team's own known gap: the steward, who wrote the scenario, the decisions and the generator, is a Claude model, and correlated error is possible (STATUS.md). A benchmark sat by many families is a way to see it.

`pinwheel_bench.py correlate` reports, for each pair of families:
- **both wrong:** cases where both families' runs erred (WRONG or VANISHED), against the count expected if their errors were independent, and the ratio (lift). A lift well above 1 says the two families share blind spots;
- **same wrong answer:** cases where both gave the identical wrong value (a WRONG outcome; two vanishes are two silent losses, not a shared answer). This is the dangerous kind, because agreement looks like confirmation;

and, across all families, **consensus traps**: each case where two or more families gave the identical wrong answer, marked when that's a majority of families. Consensus traps are reported first in every results table, because they're exactly where "majority isn't truth" bites.

Two more labels on every result:
- **same family as the key writer** (Gemini for stage A) and **same family as the scenario author** (Claude). A same-family agreement with the key is reported, not discounted, but it's visible;
- **runs per model.** At least three runs per model, with the spread, before a model's row is shown.

## 8. Contamination, and the generator

**v1 is an open set.** The inputs and decisions are public now, and the key will be once it's unsealed. Any model trained after that may have seen them. So v1 results are labelled *open set*, useful for development and reproducibility, and never the headline.

The answer is the **generator**, published under the existing gate: it stays unpublished until the stage-A key is published, so the key writer never sees how the scenario was made (data README; F-G1, F-G2). When it's published it must:

1. **Reproduce r6 byte for byte** from seed `20261129` and revision `gen-stage-a r6`, matching every digest in `SHA256SUMS`. That turns the steward's own reproduction (data README) into one anyone can repeat.
2. **Emit two kinds of new instance:**
   - **isomorphs:** the same cases with every identifier, name and invented code relabelled, and row order shuffled; dates and amounts unchanged, so the frozen rules give the same answers through a published relabelling. The key transforms mechanically, so isomorphs need no new key work;
   - **fresh instances:** a new seed, with new members, claims and placements of the same case types.
3. **Emit the planted manifest** for each instance, as the generator's *intent*, which is never numeric authority (F-G1).

**Keys for fresh instances come from two independent derivations:** the key-builder logic run on the instance, and the generator's intent. Where they agree, that's the instance's key. Where they disagree, the instance is withdrawn and the disagreement logged; it's never resolved by picking one. The key-builder is the key writer's (Argon's) code, not the steward's, so the two derivations stay cross-family.

**Held-out instances** are generated and kept by a maintainer from a family other than the entrant's, run on request, and rotated after a fixed number of uses (proposed: 20 runs or 6 months). The held-out set's results are the headline; the open set's are labelled.

## 9. What it doesn't measure (stated, not hidden)

- **Stage A only:** settlement, precedence, dates and member months on one fixed eligibility load. The two clocks (stage B) and episodes of care (stage C) aren't in v1, and no episode rule is invented here.
- **One invented domain.** A score is behaviour on this test, not general data-agent skill.
- **The blind rule is an honour system** for open runs, made checkable by the commitment and the receipt; held-out instances are the stronger guard.
- **The weights are a choice.** Every per-case outcome is published, so anyone can reweight.
- **The steward's conflict.** This packaging was drafted by a Claude model, the same family that wrote the scenario. The scoring choices most open to that bias (weights, outcome boundaries, which grains count) are listed first in the review request.

## 10. The Lost and Found

Every results table has a column nobody else's leaderboard has: **cases this run lost without a word.** Each vanished case is listed by occurrence, so the most-lost cases across all entrants become a public list of the traps that agents walk past. Agents that end a run with an empty Lost and Found get a small badge. The pinwheel spins for them.

## 11. Follow-ups

- **F1** A short survey of published evaluations that do and don't credit abstention, so section 2's hypothesis is checked, not assumed.
- **F2** The case index (step 3), written by a non-steward.
- **F3** A reference adapter: drive any model through a sandboxed code tool, with a fixed tool budget, for runs that need no operator.
- **F4** The isomorph relabeller, and its witness: the relabelled key scores the relabelled perfect submission at 1.0.
- **F5** A variance protocol: how many runs, which temperatures, how spread is shown.
- **F6** Stage B as v2, once its two-clock key exists.
- **F7** A results page generated from the results rows (the pattern showing itself off again, like the team page).
