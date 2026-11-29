# Glossary

**Algorithm buster.** A member whose real-life situation breaks the usual logic (twins with different birthdays, a retroactive termination). The cast is skewed towards them on purpose.

**Answer key.** The expected result for every planted case, written independently from the inputs and decisions, committed by hash before a build and published after.

**As of (a cutoff).** A question answered using only what had been loaded by that time. See *two clocks*.

**Benefit period (skilled nursing).** Modelled on the Medicare pattern: days are counted across stays until 60 days in a row pass without inpatient or skilled nursing care, then the count resets. Simplified for the test.

**Chain (claim chain).** All the versions of one claim: the original, adjustments, reversals, voids and rebills. Settled by a fold declared per source.

**Clean control.** A member with no planted case, so every check also has a normal case to pass.

**Decision.** A recorded choice by a named person or agent, with its time, that the store uses (for example, "these two claims are duplicates"). Decisions are rows, never edits.

**Delta / replacement / void and rebill.** Three ways a payer corrects a claim: send the change, send a whole new version, or cancel and resubmit under a new number.

**Dictionary.** The declared meaning of every attribute, code, status and rule. The gate admits only what the dictionary covers.

**Episode of care.** A group of events around an anchor (say, a hospital stay) within a declared window, with roles such as post-acute and readmission. In DERPYbase it's a set of relationship rows.

**Evidence ladder.** How far a claim has been checked: proposed, then built, then run, then checked independently (on a copy, or against the real source), then opened and read in the target tool.

**Golden row.** An admitted assertion at a declared grain, for example one row per visit or stay, with its settled amounts and links to every claim version behind it. Claim line, payer responsibility and episode are different grains and are never interchangeable.

**Held / hold.** An admitted fact or result that can't be used yet, with a named reason (for example, `HOLD-PRECEDENCE`). Held amounts stay out of totals.

**Member month.** A month of coverage for a member. The test computes two counting rules side by side: covered on any day of the month, and covered on the 15th. It also computes covered days.

**Planted case.** A deliberate trap, listed in `planted_cases.csv` with where it is and what's expected.

**PMPM.** Per member per month: cost divided by member months, for a payer and month, at a named cutoff.

**Recorded time / valid time.** See *two clocks*.

**Relationship row.** From, kind, to, plus qualifiers, origin, approval and the rule that made it. Hierarchies and episodes are walked with plain recursive queries.

**Spin-off.** A dataset generated from the store (member months, golden rows, a BI layer). It is regenerated, never edited by hand. If someone edits a copy, it's marked *diverged*.

**Stage A, B, C, D.** The build order: core claims and member months; retroactive changes; identity and episodes; the BI layers and the audit view.

**Steward.** DERPY-Claude, the agent that coordinates the team and owns the scenario. It is not the final word on its own decisions.

**Two clocks.** *Valid time* is when something was true. *Recorded time* is when we learned it. Together they answer "what did we believe on date X about date Y?"

**Unduplicated.** A member counted once even when covered by two payers on the same day; each payer's own count still includes them.
