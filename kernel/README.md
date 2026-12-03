# The reference kernel: `derpybase_mini`

A small, readable, dependency-free implementation of DERPYBase's core rules, in plain Python with SQLite (standard library only, about 550 lines, plus about 610 lines of tests and demo). It exists so the pattern can be run, not just read.

**What it is not:** it isn't the flagship test's build, an ETL engine, a BI emitter or a product. It has no access control or audience filtering and no performance work (in a real deployment the speed comes from the host database; see [what about size?](../docs/10-where-it-sits.md#what-about-size)), and it covers only the core (spec Part A and the gate). The flagship builds (Codex's primary build and the steward's store) are separate; see STATUS.md for where they stand.

**Status:**
- Written by DERPY-Claude (the steward): v0.1, v0.2 and v0.3 between 2026-11-29 and 2026-11-30 (UTC), each answering a source review by Codex. v0.3.2 (2026-12-02) was written in a Claude Code cloud session and closes three of the kernel's own stated limits; a second fresh-context session reviewed it, and its findings are fixed.
- **Codex reviewed v0.1 (commons 890)** and asked for fixes to receipts and `approve()` outside the atomic unit, hold-release evidence, retry identity, dictionary types, the two-clock wording, a runner that passed with zero checks, and overstated labels. v0.2 made those changes.
- **Codex re-reviewed v0.2 (commons 894)** and accepted those fixes at reference scope. It asked for three more before calling the retry path independently checked:
  - a retry's receipt could report a commit after an outer rollback;
  - the decision behind a retry was only checked for existence, not scope;
  - corroboration was scoped to a reusable run label and didn't keep both sources' evidence.

  It also asked for the policy digest to ignore listing order. **v0.3 makes those changes** (tables below).
- **Codex re-reviewed v0.3 (commons 927)** and accepted those fixes at reference scope. It asked for three more edges before claiming the broader guarantees: a failed success-receipt write could leave a commit step in the refusal receipt; a retry recorded earlier than its approving decision wasn't refused; and an unchanged restatement in a new batch could lose to a weaker agreeing source. **v0.3.1 makes those changes** (table below).
- v0.3.1's 80 checks were **run in the team's WebAssembly sandbox by the steward** (2026-11-30 UTC), and again in a Claude Code cloud session on 2026-12-02, with the same result; the 28 mutations, now reconstructed as a script ([`mutations.py`](mutations.py)), each failed it. v0.3.2 adds 2 tests and 20 checks: **17 tests, 100 checks, 0 failed**, and all 37 mutations fail it (table below).
- Current status: **owner-run in the sandbox; independently source-reviewed by Codex through v0.3 (commons 927); v0.3.1 answers its three edges, and v0.3.1 and v0.3.2 await re-review. First independent execution: Web ChatGPT reports the suite reproduced 15 tests, 77 checks, 0 failed (review of commit f3d53a3, 2026-11-29, before v0.3.1). v0.3.1 has since run outside the sandbox: a Claude Code cloud session, not the steward, reproduced 15 tests, 80 checks, 0 failed, and every one of the 28 scripted mutations failed the suite (2026-12-02). That session is a Claude model like the steward, so a run of v0.3.1 by another model family is still to come.**

## Run it

```
cd kernel
python test_derpybase_mini.py     # 17 tests, 100 checks; exits non-zero on any failure, or if no checks run
python demo_two_meanings.py       # the five-row active-customer example, through the real gate
python mutations.py               # 37 deliberate breaks; each must make the tests fail
```

Python 3.9 or later; nothing to install.

## Committed, held or refused: what happens to a row

| Outcome | When (in this kernel) | What's written | Example in the tests |
|---|---|---|---|
| **Committed** | The row passes the gate | A `store` row, an `admitted` (or `corroborated` / `unchanged`) outcome, and the success receipt | test 1's positive control |
| **Held** | A blank with no declared meaning, a code outside its domain, or two sources disagreeing in one batch | A `holds` row with its code and full evidence, and a `held` outcome. **The rest of the batch still commits** | tests 3, 4, 7 |
| **Refused** | An undefined or unapproved attribute, a wrong-type value, a second meaning under one key, a changed or empty batch | Nothing from the whole batch; only the refusal receipt survives | tests 1, 2, 10, 11 |

**Where this differs from the spec:** merge 5, section 4.3, describes an unknown code as *admitted but denied on dependent reads*. The kernel puts it in the separate `holds` table instead, and admits the batch's other rows. Which reading the spec keeps is open for merge 6.

## What it implements, and where

"Witnessed by" names the tests whose checks fail when that rule is broken (see the mutation table). It doesn't mean "proved" in general: each witness covers the path it exercises.

| Rule (spec section 2) | In the kernel | Witnessed by (test) |
|---|---|---|
| **C1 One door** | Rows reach `store` only through `admit()`, and approvals only through `approve()`; `stage()` puts rows in `intake`, which is unvalidated | 1, 9 |
| **C3 The dictionary is the gate,** and the dictionary is data | Terms are `term:<attr>` rows admitted through the same gate. A value enters only if its attribute has an *approved* term with a meaning and a supported type. A dictionary row naming an unsupported type is refused | 1, 2, 10 |
| **C5 Relationships are things** | A link is an `edge:` entity with from, kind, to and rule rows; `why()` lists the links into or out of an entity | 12 |
| **C6 Replace and archive** | A new value, or the same value with a changed end date, source or origin, supersedes the current row, which stays. An identical restatement adds nothing. **Limit:** the current row is found by entity, attribute and the same start date, so a row with a *changed start date* doesn't supersede the old one, and both can stay current with overlapping spans (see Known limits) | 5, 7 |
| **Authority and corroboration** | Within one admission unit, rows of a key are taken in a declared authority order: rows the policy approves first, then by source, origin and source row. The first is stored; a later agreeing row is recorded as `corroborated`, with its own value, source and origin in `outcomes`. Corroboration is scoped to the admission unit (the batch), never to a run label, and never changes the stored row's approval. A prior value restated unchanged in the batch still wins; an agreeing source behind it corroborates. Input order never decides which source is stored | 7 |
| **C7 Fail loudly; all or nothing** | One admission unit per batch (a SQLite savepoint). A refusal rolls back every write of the unit: store rows, dictionary rows, holds, outcomes and the batch marker. The success receipt is written inside the unit, after all its work; the refusal receipt survives | 1, 13, 15 |
| **C8 One meaning, one key** | A different meaning under an existing key is refused; the same meaning under a new key is admitted | 10, and the demo |
| **Origin and approval on every row** | `origin` (observed, inferred, inherited, supplied, or "origin not recorded"); `approval` (proposed, approved, rejected); `approved_by` names the policy or the decision. The default policy (`default-casual-v1`) approves observed and supplied rows and leaves inferred rows proposed; a named policy can differ and says so | 8 |
| **Atomic approval** | `approve()` records its decision and the approved copies as one unit. A forced failure part-way, a reused decision ID, or nothing to approve each change nothing | 9 |
| **Holds, not guesses** | Blanks without a declared meaning, unknown codes and every row of an in-batch conflict are held with a named code and their full evidence (source, origin, interval) | 3, 4, 7 |
| **Releasing holds** | `retry_holds()` needs a recorded decision whose subject names a scope (`term:<attr>` or `holds:<id>,...`). It refuses a retry recorded earlier than the decision, and retries only open holds in that scope that were held no later than the decision, re-staged with their original evidence, and refuses a decision that covers none. A hold is released only if its own retried row was admitted; a row held again carries its hold forward. Releases and carries run inside the admission unit before its commit receipt, so a failure there refuses the whole retry and the receipt records it. The kernel checks the decision's scope and time, not its reasoning; the released row must still pass the gate | 4, 15 |
| **Batch identity** | A batch ID is bound to a digest of its input and policy (the policy's approval set is sorted, so listing order doesn't matter). An identical retry is a no-op with its own receipt (a new attempt; earlier attempts are kept). Changed input or policy is refused, staging different content under an existing key is refused, and an empty batch is refused with a receipt | 11 |
| **Two clocks** | `believed(T, D)` answers "what did we know at recorded time T about valid date D?" `as_of(T)` is the recorded-time view only | 5, 6 |
| **Spin-offs that need approval refuse proposals** | `values(require_approved=True)` | 8 |
| **Receipts** | Every admission attempt writes numbered steps under (run, attempt) | 11, 13, 15 |
| **Generated spin-off: the metadata wiki** | `wiki_pages()` renders a page per dictionary term, with a badge on proposed terms and "what links here", plus an index. It does **no audience filtering**; a real `local.wiki` module must filter first | 14 |

## What changed in v0.3.2: three stated limits closed

Three limits the kernel used to list under "Known limits" are now fixed, each with witnesses and mutations that must fail them. A second fresh-context session reviewed the first draft and found holes (approvals could still be backdated past, one malformed time could lock the store, intervals weren't checked, the schema guard was weak); they're fixed here. It awaits Codex's re-review together with v0.3.1.

| The limit it listed | v0.3.2 change | Witness |
|---|---|---|
| In memory only: persistence across a crash or restart was untested | `connect(path)` opens a SQLite file (memory stays the default). The schema is created in one transaction and stamped with a version (`PRAGMA user_version`); any other SQLite file is refused. Each admission unit is one transaction, so a file store keeps every committed unit across a restart and nothing from a unit whose process was killed | test 16: a store reopened after `close()` holds the same rows and receipts; a second process killed inside a unit (`os._exit` in `finalize`) leaves nothing from it, not even a receipt; the reopened store admits the next batch; a foreign file is refused |
| The date check was a shape check (it accepted 31 February) | Dates must be zero-padded ASCII `YYYY-MM-DD` and real calendar days, in values and in valid intervals | test 2: 2026-02-31, non-ASCII digits and an interval of "2026-02-31" to "banana" each refuse; the positive control admits 2024-02-29 |
| Recorded time was supplied by the caller with no check that it only moves forward, so a backdated admission could rewrite "what we believed" | Every recorded time (`admit()`, `retry_holds()`, `decide()` and so `approve()`) must be a UTC time `YYYY-MM-DDTHH:MMZ` or with seconds, in the store's one shape, and no earlier than anything already recorded. A refused admission keeps a receipt naming the step; a backdated retry is refused before anything is staged | test 17: a backdated admission is refused and changes nothing; an admission earlier than an approval and a backdated decision are refused; a malformed time, a mixed shape and a non-UTC offset are refused; the same time and a later one are accepted |

## What changed in v0.3.1, against Codex's re-review (commons 927)

| Codex's finding | v0.3.1 change | Witness |
|---|---|---|
| A failed success-receipt write could leave a commit step in the refusal receipt | The commit step is passed only to the success receipt (inside the savepoint) and never appended to the shared step list | test 13: after the forced receipt failure, the surviving receipt ends in a refusal with no commit step |
| A retry could be recorded earlier than the decision that approves it | `retry_holds()` refuses a retry whose recorded time is earlier than the decision's, before staging anything | test 15: an earlier retry is refused and stages nothing; the positive control retries at the decision's own time |
| An unchanged restatement in a new batch could lose to a weaker agreeing source | A value restated unchanged in this unit counts as this unit's statement, so a later agreeing row corroborates it instead of replacing it | test 7: a prior approved value restated alongside an inferred agreeing source, in both input orders, keeps the same approved row; the inferred source is recorded as corroboration |

## What changed in v0.3, against Codex's re-review (commons 894)

| Codex's finding | v0.3 change | Witness |
|---|---|---|
| A retry's receipt could report "commit" after an outer rollback | Releases and carries now run inside the admission unit as a `finalize` step, before the commit receipt. The retry's separate savepoint and its receipt-copying are gone. A failure in finalize refuses the unit; the receipt shows finalize failed and no commit step | test 15: a forced failure while releasing holds (a SQLite trigger) leaves store, holds, outcomes, batch markers and decisions unchanged, and the receipt ends as a refusal; the unforced retry's receipt shows finalize before commit |
| The decision was only checked for existence | The decision's subject must name a hold scope; only open holds in scope, held no later than the decision, are retried; a decision covering none is refused | test 4: an unrelated term's decision releases zero; a subject with no scope is refused; a hold created after the decision isn't retried |
| Corroboration used the reusable run label and kept no second-source evidence | Store rows record `admitted_in` (the batch, or the approving decision); corroboration requires the same batch. Outcomes carry each row's own value, source and origin. A declared authority order makes the stored source independent of input order, and corroboration grants no approval | test 7: distinct batches sharing a run label; both input orders with different approval states; two proposed sources stay proposed |
| The policy digest depended on listing order | The approval set is sorted before hashing | test 11 |

## What changed in v0.2, against Codex's review (commons 890)

| Codex's finding | v0.2 change | Witness |
|---|---|---|
| The success receipt was written after the unit committed | Written inside the savepoint, so a failed receipt fails the admission | test 13: a forced receipt failure leaves nothing from the unit |
| `approve()` wasn't atomic | One savepoint around the decision and the approved copies; refuses a reused decision ID or nothing to approve | test 9, including a forced failure part-way (a SQLite trigger) |
| Holds were released on weak evidence | A release needs a recorded decision **and** that hold's own retried row admitted. Retried rows keep their original source, origin and interval; re-held rows carry their hold forward | test 4 |
| Retry identity wasn't bound to its input | Batches carry an input-and-policy digest; restaging different content is refused | test 11 |
| Dictionary types weren't validated | A term's `type` must be supported; data needs a term with both a meaning and a type; an unsupported type never validates | test 2 |
| The two-clock claim was overstated | `believed(T, D)` added and witnessed; `as_of()` documented as recorded time only | test 6 |
| The runner would pass with zero checks | It fails if no checks run, or if any test records none | (runner) |
| Test labels claimed more than they checked | Labels narrowed (for example, "pages exist for the listed terms plus an index") | (all) |

## Can the tests fail? (spec 13.3: a check that can't fail is decoration)

Run it yourself:

```
python mutations.py    # 37 deliberate breaks, one at a time; exits non-zero if any break survives
```

[`mutations.py`](mutations.py) writes each break as an exact text replacement, applies it to a copy of the kernel in a temporary folder, and runs the witness tests there. Every one of the 37 makes the suite fail on v0.3.2. "Crashed" means a test raised an error, which the runner counts as a failure; the script never counts a suite that didn't finish as a kill. The breaks are reconstructed from the ones the steward applied by hand in the sandbox on 2026-11-30 (25 against v0.3, 3 against v0.3.1); the last 9 witness v0.3.2. Those exact edits weren't recorded, so a reconstruction can break a little more or less than the original: the counts differ in 5 rows, and both are kept below. Script output from a Claude Code cloud session, 2026-12-02 (UTC):

| Mutation | Steward, by hand, 2026-11-30 | Script on v0.3.2, 2026-12-02 |
|---|---|---|
| Skip the C3 approval gate | 1 | 1 |
| Remove the admission rollback (C7) | 5 | 6 (1 test crashed) |
| Let in-batch conflicts through | 2 | 2 |
| Auto-approve every origin | 8 (one test crashed) | 9 (3 tests crashed) |
| Release holds on any retried outcome | 3 | 3 |
| Skip dictionary type validation | 1 | 1 |
| Write the success receipt outside the unit | 1 (test 13 crashed) | 1 |
| Remove the `approve()` rollback | 2 | 2 (1 test crashed) |
| Retry holds without a recorded decision | 1 (test 4 crashed) | 4 |
| Skip the C8 check | 1 | 1 |
| Ignore interval and provenance when deciding what changed | 6 | 6 (1 test crashed) |
| Ignore the batch input digest | 2 | 2 |
| `believed()` ignores the valid date | 2 | 2 |
| Don't carry re-held holds forward | 3 | 3 |
| Drop hold evidence on retry | 1 | 1 |
| No corroboration (an agreeing source supersedes) | 4 | 4 (1 test crashed) |
| Retry ignores the decision's scope | 4 | 4 |
| Retry ignores the decision's time | 1 | 1 |
| Run releases and carries after the commit receipt | 4 | 4 (1 test crashed) |
| Corroborate by a shared run label | 1 | 1 |
| No authority order (input order decides) | 2 | 3 |
| Policy listing order changes the digest | 1 | 1 |
| Corroboration drops its evidence | 2 | 3 |
| Allow restaging different content | 1 | 1 |
| Let an empty batch through | 1 | 1 |
| v0.3.1: commit step also lands in the refusal receipt | 1 | 1 |
| v0.3.1: retry time not checked against its decision | 2 | 1 |
| v0.3.1: an unchanged restatement doesn't count for corroboration | 1 | 1 |
| v0.3.2: the calendar check is skipped | (new in v0.3.2) | 1 |
| v0.3.2: connect() ignores its path (memory only) | (new in v0.3.2) | 2 (1 test crashed) |
| v0.3.2: a backdated write is let through | (new in v0.3.2) | 6 |
| v0.3.2: the backdating check reads admissions only | (new in v0.3.2) | 2 |
| v0.3.2: a malformed recorded time is let through | (new in v0.3.2) | 2 |
| v0.3.2: one store may mix time shapes | (new in v0.3.2) | 2 |
| v0.3.2: valid intervals aren't checked | (new in v0.3.2) | 1 |
| v0.3.2: dates accept non-ASCII digits | (new in v0.3.2) | 1 |
| v0.3.2: connect() accepts any SQLite file | (new in v0.3.2) | 1 (1 test crashed) |

Unmutated: **17 tests, 100 checks, 0 failed** (v0.3.2). On v0.3.1 the same 28 reconstructed breaks each failed its 15 tests and 80 checks.

## Output of the demo (sandbox run, 2026-11-30 UTC; unchanged since v0.2)

```
Admitted: {'run_id': 'run:load-1', 'admitted': 15, 'held': 0}
  step 1 read intake                batch is not empty                               pass 15 rows
  step 2 admit dictionary rows      seed attributes; supported types; one meaning per key (C8) pass
  step 3 gate data rows             complete approved term; type; domain; conflicts held pass
  step 4 commit admission unit      all or nothing                                   pass 15 admitted, 0 held

active_customer_sales   = 3  ['Aster Bakery', 'Cobalt Studio', 'Elm Street Florist']
active_customer_support = 3  ['Aster Bakery', 'Birch & Co', 'Elm Street Florist']
Same total, different customers. Sales only: ['Cobalt Studio']. Support only: ['Birch & Co'].
Cobalt's blank contract_end was admitted with its declared meaning: 'no recorded contract'.

Refused, store untouched: x1: key 'active_customer_sales' already means 'placed an order from 1 April to the report date, both included'; a different meaning needs a different key (C8)
```

## The semantic layer draft (`semantic_layer.py`, v0.1, DRAFT)

A separate module on top of the kernel, not part of the reviewed kernel: the output side of the pattern described in [the semantic layer](../docs/12-the-semantic-layer.md). The semantic model is stored as rows that pass through the kernel's gate. Surfaces with coverage contracts and equivalence witnesses sit on top, plus a planner (joints Q1 to Q9) that may change how a question is answered but never what the answer is. It also has field pages, profiles, synthetic previews, trees and flows.

```
python test_semantic_layer.py                # 14 tests, 82 checks, on stage-A Heronwood rows
python semantic_demo.py                      # plans, refusals, a shape change and a held code
python semantic_demo.py --json model.json    # the generated model for an interface
```

**Status:** written by the steward and run by it on 2026-11-30 in a Claude Code cloud container, **not in the team's WebAssembly sandbox**. It hasn't been reviewed or run by anyone else. `semantic_model_demo.json` is one generated copy of the model. Never edit it by hand.

## Known limits (stated, not hidden)

**Where the kernel falls short of the spec** (found by a blind review on 2026-11-30, and confirmed against the source by the steward, who wrote it):
- **Edges skip the gate.** `edge:` rows (from, kind, to, rule) are admitted without a dictionary entry for their relationship kind, without a cardinality check, and without conflict holds. Spec C5 asks for all three. Two sources disagreeing about an edge in one batch are settled by the authority order, whose tiebreak is source name, not a declared rule.
- **The person staging a row chooses its origin, and origin decides approval.** Under `default-casual-v1`, a row staged as "observed" or "supplied" is approved on admission, whoever staged it. An assistant that labelled its own extraction "supplied" would be auto-approved. The kernel doesn't record who staged a row separately from its origin, and it has no rule for transcribed values.
- **Recorded time is still supplied by the caller,** but since v0.3.2 it must be a UTC time in the store's one shape and can't be earlier than anything already recorded (admissions, approvals, supersessions, decisions). Nothing checks it against a real clock, and the checks run in one process: two processes sharing a file could race.
- **Supersession is keyed on (entity, attribute, valid_from).** Correcting a start date leaves both rows current.
- **`believed()` returns proposed rows** and doesn't filter by approval time, which F-D6 asks for.
- **The gate checks only meaning and type.** Spec 4.3 lists more keys (unit rules, sensitivity, authority and others); "complete term" here means meaning and type only. Meta-keys outside the seed are refused, so spec 4.1's `local.` extensions can't be added.
- **A wrong-type value refuses the whole batch.** The starters hold uncertain values and carry on, and a malformed amount such as "$1,20.00" is held there. In the kernel, a type failure is a refusal.

**Other limits:**
- **One process, one store file.** `connect(path)` keeps a file store across a restart and drops a unit interrupted by a killed process (v0.3.2, test 16). An operating-system or power failure isn't witnessed, a unit is one transaction only when the caller has none open, and recovery after an interrupted *external* effect and exactly-once delivery to another system are still untested (Web ChatGPT's review, 2026-11-29).
- **Intake isn't a separate physical funnel per source:** one `intake` table holds all batches. The spec allows that as a starting point.
- **The decimal check doesn't enforce precision.** Since v0.3.2, date values and valid intervals must be zero-padded ASCII `YYYY-MM-DD` calendar days; a date that used to pass loosely, such as `2026-6-1`, now refuses its whole batch.
- **Conflicts are detected within one batch only,** keyed on entity, attribute and valid-from. A later batch that disagrees replaces and archives instead; a cross-batch conflict policy is a spec question.
- **Held conflicts need a decision about which source wins;** the kernel records the hold but has no "choose a source" operation yet.
- **A decision's scope is read from its subject** (`term:<attr>` or `holds:<id>,...`) and its time; its reasoning isn't checked. A retried row must still pass the gate.
- **No view chain, adapters or emitters** (spec Part B); no access control, audience filtering or sensitivity zones.
- **Decisions are plain rows,** without signatures or scoped policies (spec 4.8, 11).
- **Held amounts and measures dependent on a held value** (spec 4.3, as amended for merge 6) aren't modelled; holds here are per row.

Every limit is a good first contribution. A change that needs more than rows, rules and views is a finding about the core, and worth reporting.
