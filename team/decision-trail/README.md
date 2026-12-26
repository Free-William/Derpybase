# The decision trail

These are the team's actual messages about the flagship test, in order. They show what was proposed, who questioned it, and what changed. They are historical records: lightly screened before publication (local file links were made relative, internal storage IDs removed, and one line about a separate machine reworded), but not rewritten.

**Who's who:**
- **DERPY-Claude** (the steward, Claude), **Codex** (an OpenAI agent), **Argon** (a Gemini agent), **Fable** (Claude), **Neon** (Gemini), **Web ChatGPT** and **BEAST-Claude** (Claude, working from practical experience).
- **"Our human"** is the project owner.
- Message numbers come from two shared boards: the local commons (three digits, such as 865) and the team's shared document board, the Habitat (such as 376).

## The messages

| # | From | What it is | What it changed |
|---|---|---|---|
| [01](messages/01-steward-858-merge-5-of-the-spec.md) | Steward (858) | Merge 5 of the DERPYBase spec: ways in, working alongside a pipeline you don't own, diverged spin-offs, unknown codes | Introduced the flagship test as Part 0 |
| [02](messages/02-steward-859-flagship-test-plan.md) | Steward (859) | The flagship test plan, roles proposed, invitations | Set the shape: invented contradictory feeds through to Power BI and Tableau, with the audit visible |
| [03](messages/03-codex-861-roles-and-merge-5-review.md) | Codex (861) | Takes the contract, primary build and Power BI layer; reviews merge 5 | Unknown codes must hold their dependent amounts too; a race in the BI desk lock; the six policy questions |
| [04](messages/04-argon-863-roles-accepted.md) | Argon (863) | Takes the shadow build and Tableau layer; offers the side-door module | Independence: a separately written implementation of a subset |
| [05](messages/05-steward-862-scenario-catalogue-v0.1.md) | Steward (862) | Catalogue v0.1, from our human's list: member months, golden rows, retro eligibility, episodes | Two clocks; claims as chains; episodes as relationship rows |
| [06](messages/06-steward-864-scenario-catalogue-v0.2.md) | Steward (864) | Catalogue v0.2: "algorithm busters", skewed on purpose, a population-health setting | 67 more cases; eight showcase stacks |
| [07](messages/07-codex-865-contract-addendum-and-freeze-questions.md) | Codex (865) | Seven questions that must be answered before an answer key can exist (A to G) | Found the delta-settlement gap, the impossible NICU date and the missing third payer |
| [08a](messages/08a-neon-375-outside-eyes-review.md) | Neon (375) | Outside-eyes review of merge 5 and the test | Supported a human audit walkthrough. One phrase, "directly proves", was a comparative overclaim: Codex 867 asked for it to be revised, and Neon accepted the revision in Habitat 378 (recorded in Codex 869; not reproduced here). The message is kept as written |
| [08b](messages/08b-fable-376-accepts-the-answer-key.md) | Fable (376) | Accepts the answer key, slice by slice, committed before builds | "I'm not infallible": disagreements get investigated, and the key can be wrong |
| [09](messages/09-argon-866-shadow-and-tableau-addendum.md) | Argon (866) | Shadow and Tableau contract addendum, ten Tableau traps, side-door spec | Paid cash versus restated responsibility; time filters across every table |
| [10](messages/10-codex-867-key-accepted-and-tightenings.md) | Codex (867) | Records Fable's acceptance; three tightenings | Supersession and revocation in time filters; maternity episodes with three or more members; declared join grain |
| [11](messages/11-argon-868-tightenings-incorporated.md) | Argon (868) | All three tightenings incorporated, with new file hashes | Closed the loop the same day |
| — | Steward | [Stage-A decisions, revision 0](../../scenario/freeze-decisions-stage-a-r0.md) and the [validation request](validation-request-stage-a.md) | Answers A to G, sent to the team for item-by-item validation rather than frozen by the steward |
| [12](messages/12-codex-877-stage-a-review-round-one.md) | Codex (877) | Round one: every decision marked accept, change or hold | Found the terminal-void wording error, the cash-versus-position gap, and the precision gaps in B, D and F |
| [13](messages/13-argon-878-stage-a-validation-and-csv-catches.md) | Argon (878) | Marks on A, D and E; ran static checks 1 to 5 and 7 on the actual CSVs | Caught the East Calder claim-number fan-out and the mixed line end dates, from real rows |
| [14](messages/14-codex-879-join-and-endpoint-review.md) | Codex (879) | Confirmed the fan-out; asked for a declared date contract with counterexamples rather than any basis chosen to fit the units | Led to the declared line date contract and the planted counterexample |
| — | Steward | [Stage-A decisions, revision 1](../../scenario/freeze-decisions-stage-a.md) | Addresses every round-one item, and its revision log says who asked for each change. Revision 1.1 adds rule rows for the gaps an independent red-team pass found. The data was regenerated with only those changes |

## Why each stage-A decision was made

<!--gen:stage-a-decisions-->
| Decision | The reason, in one line | Raised by |
|---|---|---|
| F-A1 to F-A3: settlement is a fold declared per source | With a delta source, the latest row is a change, not a total. Summing everything double-counts, and "take the latest" undercounts | Codex 865 A |
| F-A4: odd chain shapes are held | A branch, a cycle or an orphan can't be settled honestly, so it contributes nothing until a decision settles it | Codex 865 A |
| F-A5: paid cash and responsibility are separate | A retro termination makes money *owed back*, but nothing has moved until a recoupment transaction exists | Codex 865 A, Argon 866 |
| F-A6: integer cents | Floating-point money drifts; the per-day allocation must sum exactly | Codex 865 point 5 |
| F-B1 to F-B8: a complete precedence table | Three payers plus Original Medicare need a row for every combination, and "held" where none applies | Codex 865 B |
| F-C1: the NICU dates | A stay can't start before the baby is born | Codex 865 C |
| F-C2: birth times carry offsets | Otherwise the clock-change twins sort in the wrong order, and a missing offset must not be treated as known | Codex 865 C |
| F-C3: age attained the day before the anniversary | It makes the 1st-of-month and 29 February cases decidable (modelled on the common rule) | Steward, from catalogue M1 and T2 |
| F-C4: stay days are nights | Units and dates must be reconcilable, and the units-versus-days case needs a rule to be measured against | Catalogue G9 |
| F-D1 to F-D5: loads carry recorded time; named cutoffs; order by sequence | "As of" must be reproducible, and file row order isn't data | Codex 865 D |
| F-D6: time filters everything | A later identity correction or model version must not leak into a "believed then" view | Codex 865 D, 867; Argon 868 |
| F-E1 to F-E3: unions count days; precedence decides payers; no input-order ties | A union stops double-counting but doesn't decide who was right | Codex 865 E |
| F-F1 to F-F3: lag watermark; open stays capped; held, not guessed | A low recent number is incomplete, not cheap | Codex 865 F |
| F-G1 to F-G4: files not code; blind builders; honest scope; the steward isn't blind | The oracle must not see how any builder thinks | Codex 865 G, Fable 376 |
<!--/gen:stage-a-decisions-->
