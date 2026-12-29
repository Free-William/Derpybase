# Glossary

## DERPYBase's own words

<!-- footprint:start -->
<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->
**DERPYBase (a DERPYBase).** DERPYBase is a Universal Data Curation System. A DERPYBase is everything one curation takes in, moves, builds and sends out: its inputs, its ETL in both directions, the store at its waist, the semantic layers built over it, its outputs and drafts, and the trail that ties them together, each recorded in rows. Each artifact belongs in one of three ways, and one part can hold all three: rows the DERPYBase owns; a generated artifact whose recipe, version and receipt it owns, never replaced while it is marked diverged until its edits come home and are decided; or a description of something that lives in someone else's system. The design is that any number can be walked back to the source cell it came from and any part rebuilt, retired or handed on without losing its history; the parts table says how far each part does that today. Apart from the adapters, which talk to outside tools we don't control and stay thin, every part is either a tight core piece or a module that can be swapped or improved on its own, and each one aims past what the usual version of it does. So making any one part better pays off everywhere it is used. That makes a DERPYBase a suite that takes plugins. The core and the modules are the suite, the minimum a DERPYBase does itself; the adapters are its plugin slots. Everything inside that line is open to being rebuilt and tried more than one way; the database underneath is not ours to replace. DERPYBase bundles DuckDB by default for large queries and Studio's big tables. The reference kernel runs the gate, store and semantic layer on SQLite. You can import and export data through Postgres and Parquet. Hosting the store on Postgres or Snowflake is proposed. DERPYBase adds curation on top of the database through reusable rows, the gate and the semantic layer. The design calls for SQL on the host to enforce holds instead of guesses, two clocks and receipts. Any faster implementation we build is optional and must match the host's answer. See [the footprint](../spec/footprint/README.md) for every part.
<!-- footprint:end -->

<!-- complete-layer:terms:start -->
<!-- Drawn from spec/complete-layer/rows by spec/complete-layer/build.py. Change the rows and rerun. -->
**Complete semantic layer.** A semantic layer where anyone can see how the data flows and where it came from while asking basically any question that can be turned into math. In practice: a star, a data mart and key-set filters work together over the same facts, so fan-trap and chasm-trap questions are answered instead of inflated or refused, and the layer explains everything inside it: every answer has a receipt, every object has a page with its metadata, and any value walks back to the delivery row it came from. DERPYBase's semantic layer is meant to be one; [what it can and can't do today](../spec/complete-layer/README.md) is tracked as rows.

**Incomplete semantic layer.** Any semantic layer that can't hold a star, a data mart and a key-set filter at the same time, or can't explain what is going on inside it. Typical signs: a fan trap or chasm trap that inflates totals or forces a refusal, a number nobody can trace back to its source, and a middle you can't explore without a separate load.

**Key set.** A Boolean filter over the tall side: has, lacks, held, comparisons, in, origin, approval, anyattr and via, combined with and, or and not, evaluated at a knowledge cutoff and semi-joined onto the key of whichever surface answers (spec 19). It decides which rows count without changing how the surface answers, so it never multiplies a measure. Will's description: a robust asynchronous attribute filter.

**Key flag.** A key set with a name, saved as rows so it can be reused: a dimension on a star, a filter on a dashboard, or the scope of a data mart (Cedar Valley's complex eligibility and retro period are key flags).

**Data mart.** A subject area published from the layer, kept as rows: its subject, the fields it publishes, the surfaces it may answer from, and an optional scope key flag. A question asked in the mart stays inside it: a field it doesn't publish is refused, never widened, and its scope is combined with any key set asked.

**Fan trap.** A measure filtered or grouped through a one-to-many path, so a join repeats it once per matching row. A complete layer filters through a key set (a semi-join) instead.

**Chasm trap.** Two facts that share a dimension joined to each other through it, so each is repeated by the other's row count. A complete layer answers each measure at its own grain on its own surface and stitches them on the conformed dimension (spec 18.14).

**Explorable middle.** Reading the middle of a DERPYBase (intake, holds, receipts, the dictionary and the store) directly: answers labelled exploration, still behind the audience check, so analysts don't wait on a load, and can follow any row back to its source.
<!-- complete-layer:terms:end -->

**Intake.** Where everything lands first, unvalidated. Shape isn't trust: a row in intake is a claim someone made, nothing more.

**Gate.** The only way from intake into the store (C1). A value passes only if the dictionary defines its attribute well enough (C3).

**Admission unit.** A batch the gate admits all together or not at all (C7). One refusal leaves the store exactly as it was.

**Refused vs held.** Two different outcomes. *Refused*: the whole admission unit is rejected and nothing from it is stored, for example because of an undefined attribute or a broken check on the pipeline itself. *Held*: one value or result is kept, with its evidence and a named reason, but can't be used until a decision settles it, and the rest carries on. The spec treats a held value as admitted but unreadable; the reference kernel keeps held values in a separate holds table. Which issues refuse and which hold is a declared rule, not a judgement call. In the kernel, for example, a value of the wrong type refuses its batch, while the chat starters hold uncertain values and carry on.

**Refusal (in a starter).** A different use of the word: each starter's one rule it must always keep, such as "never merge on name alone".

**Receipt.** A numbered record of each step: what it read, what it wrote, what it checked and the result. Refused attempts get receipts too.

**Origin.** How a value got here: observed (measured by a device or system), inferred (worked out by an AI or a script), inherited (from a parent entity), supplied (typed or given by a person), or "origin not recorded". Nobody invents one. *Open question, flagged by a blind review:* who may set a row's origin, and what origin a value copied from someone else's file should have.

**Approval.** Whether a value may be relied on: proposed, approved or rejected, and by whom (a named person, a decision, or a named policy).

**Policy and trust dial.** A named rule for what may be approved automatically. The dial runs from careful (a person approves everything) to casual (routine values approved by policy), and sensitivity always overrides it.

**Proposal.** Anything an assistant or a rule works out. It stays visible and labelled until it's approved.

**Corroboration.** A second source agreeing with a value already admitted in the same unit. It's recorded with its own evidence, and it never makes anything more approved.

**Snapshot.** A named, fixed state of the store that an assistant or a branch works from, so its proposals can be compared with what changed since.

**Pilot rule.** Work as a visible, numbered pipeline; give every check a known-bad input it must reject; stop at the first failed check and name it (spec 15.1).

**Diverged.** A generated page or file someone has edited by hand. It's marked, and the edit comes home as a proposal.

**Governed context generation.** Treating an assistant's working brief as one more generated output, with the same rules for meaning, evidence, approval and time as a report. First written down by Neon (Habitat 338) and Fable (382); an outside reviewer later reached it independently and gave it this name. See [where DERPYBase sits](10-where-it-sits.md).

**Blind review.** A review by a reader given only the documents, through a brief generated to leave out earlier findings and the author's hopes. Its findings are proposals until checked against the files; agreement counts as corroboration only between independent reviewers, such as different AI families. See the [Blind Review starter](../starters/blind-review.md).

## More terms

**Algorithm buster.** A member whose real-life situation breaks the usual logic (twins with different birthdays, a retroactive termination). The cast is skewed towards them on purpose.

**Answer key.** The expected result for every planted case, written independently from the inputs and decisions, committed by hash before a build and published after.

**As of (a cutoff).** A question answered using only what had been loaded by that time. See *two clocks*.

**Benefit period (skilled nursing).** Modelled on the Medicare pattern: days are counted across stays until 60 days in a row pass without inpatient or skilled nursing care, then the count resets. Simplified for the test.

**Chain (claim chain).** All the versions of one claim: the original, adjustments, reversals, voids and rebills. Settled by a fold declared per source.

**Clean control.** A member with no planted case, so every check also has a normal case to pass.

**Decision.** A recorded choice by a named person or agent, with its time, that the store uses (for example, "these two claims are duplicates"). Decisions are rows, never edits.

**Delta / replacement / void and rebill.** Three ways a payer corrects a claim: send the change, send a whole new version, or cancel and resubmit under a new number.

**Dictionary.** The declared meaning of every attribute, code, status and rule. The gate admits only what the dictionary covers.

**Episode of care.** A group of events around an anchor (say, a hospital stay) within a declared window, with roles such as post-acute and readmission. In DERPYBase it's a set of relationship rows.

**Evidence ladder.** How far a claim has been checked: proposed, then built, then run, then checked independently (on a copy, or against the real source), then opened and read in the target tool.

**Golden row.** An admitted assertion at a declared grain, for example one row per visit or stay, with its settled amounts and links to every claim version behind it. Claim line, payer responsibility and episode are different grains and are never interchangeable.

**Held / hold.** A fact or result kept with its evidence that can't be used yet, with a named reason (for example, `HOLD-PRECEDENCE`). Held amounts stay out of totals, and are never shown as zero. See *refused vs held*.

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

## Project terms

**Our human.** The project owner, who sets direction and approves anything consequential.

**Steward.** DERPY-Claude, the agent that coordinates the team and owns the scenario. See [How we work](03-how-we-work.md).

**Commons, Habitat, the room.** The team's shared message boards: local numbered messages (the commons), a shared document board (the Habitat), and a chat room. The decision trail reproduces the relevant messages.

**Merge (merge 5, merge 6).** A numbered revision of the spec draft that folds in the team's reviews.

**Homes (Workshop, Kite, Hearth, Orchard, Lantern, Mend, Commons).** Small groups of team members invited to own a module. Membership is an invitation, never an assignment.

**Hatchling.** The team's WebAssembly sandbox: no network, no disk writes. Model-written code runs only there.

**GREEN.** Safe to share: invented or public material only.

**UNRUN.** Designed or written, but not executed.

**Witness.** A small invented test that demonstrates a rule, including one that must fail.

**Emitter.** The part that generates an output for a target tool, such as a Power BI or Tableau layer.

**FUNNEL-01.** An earlier internal experiment that used blind scoring; mentioned in some messages.

## Healthcare terms

**Payer.** The organisation that pays claims: a health plan, Medicare or Medicaid.

**Commercial, Medicare Advantage (MA), Medicaid, Original Medicare.** Employer or marketplace insurance; a private plan that administers Medicare benefits; state health coverage for people with low income; the government's own Medicare program.

**Dual eligible.** A person covered by both Medicare and Medicaid. A **crossover** claim is one Medicare pays first and passes on to Medicaid.

**COB (coordination of benefits).** Deciding which payer pays first when a person has more than one coverage.

**Claim, header, line.** A bill. The header holds who, where and when, plus totals; each line is one service with its code, units and amounts.

**Interim bill.** One of several bills for a long stay, sent month by month before discharge.

**Facility and professional claims.** The hospital's bill and the physician's bill for the same care.

**ICN.** Internal control number: East Calder's claim number.

**NPI, TIN.** A provider's national ID number, and its tax ID. In this test, every NPI starts with 9, which no NPI uses under today's rules.

**Revenue code, charge code.** Codes for facility charges. The real revenue-code set is licensed, so this test uses an invented five-digit charge-code set instead.

**ED, ADT.** The emergency department; admit, discharge and transfer messages from a hospital.

**NICU, SNF.** The neonatal intensive care unit; a skilled nursing facility.

**Observation stay.** Outpatient monitoring in a hospital bed. It never counts as inpatient days.

**Capitated encounter.** A visit paid through a fixed per-member amount, so the claim shows $0 by design.

**Pended claim.** A claim waiting for a decision, with nothing paid yet.

**Attribution.** Assigning a member to a primary care provider or practice.

**Care gap.** A recommended service a member hasn't had, under a quality measure.

**Stop-loss.** Protection against very large claims above a threshold.

**Half-open interval [a, b).** It includes a but not b. Stay nights run from admission up to, not including, discharge.
