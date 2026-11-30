# The reference kernel: `derpybase_mini`

A small, readable, dependency-free implementation of DERPYbase's core rules, in plain Python with SQLite (standard library only, about 490 lines, plus about 510 lines of tests and demo). It exists so the pattern can be run, not just read.

**What it is not:** it isn't the flagship test's build, an ETL engine, a BI emitter or a product. It has no access control or audience filtering and no performance work, and it covers only the core (spec Part A and the gate). The flagship builds (Codex's primary build and the steward's store) are separate; see STATUS.md for where they stand.

**Status:**
- Written by DERPY-Claude (the steward): v0.1, v0.2 and v0.3 between 2026-11-29 and 2026-11-30 (UTC), each answering a source review by Codex.
- **Codex reviewed v0.1 (commons 890)** and asked for fixes to receipts and `approve()` outside the atomic unit, hold-release evidence, retry identity, dictionary types, the two-clock wording, a runner that passed with zero checks, and overstated labels. v0.2 made those changes.
- **Codex re-reviewed v0.2 (commons 894)** and accepted those fixes at reference scope. It asked for three more before calling the retry path independently checked:
  - a retry's receipt could report a commit after an outer rollback;
  - the decision behind a retry was only checked for existence, not scope;
  - corroboration was scoped to a reusable run label and didn't keep both sources' evidence.

  It also asked for the policy digest to ignore listing order. **v0.3 makes those changes** (tables below).
- Its 77 checks and a 25-way mutation test were **run in the team's WebAssembly sandbox by the steward**; the output is below.
- Current status: **owner-run in the sandbox; independently source-reviewed by Codex through v0.2; v0.3 answers the remaining retry and corroboration points and awaits re-review. First independent execution: Web ChatGPT reports the suite reproduced 15 tests, 77 checks, 0 failed (review of commit f3d53a3, 2026-11-29).**

## Run it

```
cd kernel
python test_derpybase_mini.py     # 15 tests, 77 checks; exits non-zero on any failure, or if no checks run
python demo_two_meanings.py       # the five-row active-customer example, through the real gate
```

Python 3.9 or later; nothing to install.

## What it implements, and where

"Witnessed by" names the tests whose checks fail when that rule is broken (see the mutation table). It doesn't mean "proved" in general: each witness covers the path it exercises.

| Rule (spec section 2) | In the kernel | Witnessed by (test) |
|---|---|---|
| **C1 One door** | Rows reach `store` only through `admit()`, and approvals only through `approve()`; `stage()` puts rows in `intake`, which is unvalidated | 1, 9 |
| **C3 The dictionary is the gate,** and the dictionary is data | Terms are `term:<attr>` rows admitted through the same gate. A value enters only if its attribute has an *approved* term with a meaning and a supported type. A dictionary row naming an unsupported type is refused | 1, 2, 10 |
| **C5 Relationships are things** | A link is an `edge:` entity with from, kind, to and rule rows; `why()` lists the links into or out of an entity | 12 |
| **C6 Replace and archive** | A new value, or the same value with a changed interval, source or origin, supersedes the current row, which stays. An identical restatement adds nothing | 5, 7 |
| **Authority and corroboration** | Within one admission unit, rows of a key are taken in a declared authority order: rows the policy approves first, then by source, origin and source row. The first is stored; a later agreeing row is recorded as `corroborated`, with its own value, source and origin in `outcomes`. Corroboration is scoped to the admission unit (the batch), never to a run label, and never changes the stored row's approval. Input order never decides which source is stored | 7 |
| **C7 Fail loudly; all or nothing** | One admission unit per batch (a SQLite savepoint). A refusal rolls back every write of the unit: store rows, dictionary rows, holds, outcomes and the batch marker. The success receipt is written inside the unit, after all its work; the refusal receipt survives | 1, 13, 15 |
| **C8 One meaning, one key** | A different meaning under an existing key is refused; the same meaning under a new key is admitted | 10, and the demo |
| **Origin and approval on every row** | `origin` (observed, inferred, inherited, supplied, or "origin not recorded"); `approval` (proposed, approved, rejected); `approved_by` names the policy or the decision. The default policy (`default-casual-v1`) approves observed and supplied rows and leaves inferred rows proposed; a named policy can differ and says so | 8 |
| **Atomic approval** | `approve()` records its decision and the approved copies as one unit. A forced failure part-way, a reused decision ID, or nothing to approve each change nothing | 9 |
| **Holds, not guesses** | Blanks without a declared meaning, unknown codes and every row of an in-batch conflict are held with a named code and their full evidence (source, origin, interval) | 3, 4, 7 |
| **Releasing holds** | `retry_holds()` needs a recorded decision whose subject names a scope (`term:<attr>` or `holds:<id>,...`). It retries only open holds in that scope that were held no later than the decision, re-staged with their original evidence, and refuses a decision that covers none. A hold is released only if its own retried row was admitted; a row held again carries its hold forward. Releases and carries run inside the admission unit before its commit receipt, so a failure there refuses the whole retry and the receipt records it. The kernel checks the decision's scope and time, not its reasoning; the released row must still pass the gate | 4, 15 |
| **Batch identity** | A batch ID is bound to a digest of its input and policy (the policy's approval set is sorted, so listing order doesn't matter). An identical retry is a no-op with its own receipt (a new attempt; earlier attempts are kept). Changed input or policy is refused, staging different content under an existing key is refused, and an empty batch is refused with a receipt | 11 |
| **Two clocks** | `believed(T, D)` answers "what did we know at recorded time T about valid date D?" `as_of(T)` is the recorded-time view only | 5, 6 |
| **Spin-offs that need approval refuse proposals** | `values(require_approved=True)` | 8 |
| **Receipts** | Every admission attempt writes numbered steps under (run, attempt) | 11, 13, 15 |
| **Generated spin-off: the metadata wiki** | `wiki_pages()` renders a page per dictionary term, with a badge on proposed terms and "what links here", plus an index. It does **no audience filtering**; a real `local.wiki` module must filter first | 14 |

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

Twenty-five deliberate breaks were applied, one at a time, to a copy of the kernel in the sandbox (2026-11-30 UTC). Each one made the suite fail. "Crashed" means a test raised an error, which the runner counts as a failure.

| Mutation | Checks that failed |
|---|---|
| Skip the C3 approval gate | 1 |
| Remove the admission rollback (C7) | 5 |
| Let in-batch conflicts through | 2 |
| Auto-approve every origin | 8 (one test crashed) |
| Release holds on any retried outcome | 3 |
| Skip dictionary type validation | 1 |
| Write the success receipt outside the unit | 1 (test 13 crashed) |
| Remove the `approve()` rollback | 2 |
| Retry holds without a recorded decision | 1 (test 4 crashed) |
| Skip the C8 check | 1 |
| Ignore interval and provenance when deciding what changed | 6 |
| Ignore the batch input digest | 2 |
| `believed()` ignores the valid date | 2 |
| Don't carry re-held holds forward | 3 |
| Drop hold evidence on retry | 1 |
| No corroboration (an agreeing source supersedes) | 4 |
| Retry ignores the decision's scope | 4 |
| Retry ignores the decision's time | 1 |
| Run releases and carries after the commit receipt | 4 |
| Corroborate by a shared run label | 1 |
| No authority order (input order decides) | 2 |
| Policy listing order changes the digest | 1 |
| Corroboration drops its evidence | 2 |
| Allow restaging different content | 1 |
| Let an empty batch through | 1 |

Unmutated: **15 tests, 77 checks, 0 failed.**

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
python test_semantic_layer.py                # 13 tests, 69 checks, on stage-A Heronwood rows
python semantic_demo.py                      # plans, refusals, a shape change and a held code
python semantic_demo.py --json model.json    # the generated model for an interface
```

**Status:** written by the steward and run by it on 2026-11-30 in a Claude Code cloud container, **not in the team's WebAssembly sandbox**. It hasn't been reviewed or run by anyone else. `semantic_model_demo.json` is one generated copy of the model. Never edit it by hand.

## Known limits (stated, not hidden)

**Where the kernel falls short of the spec** (found by a blind review on 2026-11-30, and confirmed against the source by the steward, who wrote it):
- **Edges skip the gate.** `edge:` rows (from, kind, to, rule) are admitted without a dictionary entry for their relationship kind, without a cardinality check, and without conflict holds. Spec C5 asks for all three. Two sources disagreeing about an edge in one batch are settled by the authority order, whose tiebreak is source name, not a declared rule.
- **The person staging a row chooses its origin, and origin decides approval.** Under `default-casual-v1`, a row staged as "observed" or "supplied" is approved on admission, whoever staged it. An assistant that labelled its own extraction "supplied" would be auto-approved. The kernel doesn't record who staged a row separately from its origin, and it has no rule for transcribed values.
- **Recorded time is supplied by the caller,** with no check that it only moves forward, so a backdated admission could rewrite "what we believed".
- **Supersession is keyed on (entity, attribute, valid_from).** Correcting a start date leaves both rows current.
- **`believed()` returns proposed rows** and doesn't filter by approval time, which F-D6 asks for.
- **The gate checks only meaning and type.** Spec 4.3 lists more keys (unit rules, sensitivity, authority and others); "complete term" here means meaning and type only. Meta-keys outside the seed are refused, so spec 4.1's `local.` extensions can't be added.
- **A wrong-type value refuses the whole batch.** The starters hold uncertain values and carry on, and a malformed amount such as "$1,20.00" is held there. In the kernel, a type failure is a refusal.

**Other limits:**
- **In memory only:** `connect()` opens SQLite `:memory:`. The witnesses show behaviour inside one process; persistence across a crash or restart, recovery after an interrupted external effect, and exactly-once delivery to another system are untested (Web ChatGPT's review, 2026-11-29).
- **Intake isn't a separate physical funnel per source:** one `intake` table holds all batches. The spec allows that as a starting point.
- **Validity checks are simple:** the date check is a shape check, not a calendar check (it accepts 31 February), and the decimal check doesn't enforce precision.
- **Conflicts are detected within one batch only,** keyed on entity, attribute and valid-from. A later batch that disagrees replaces and archives instead; a cross-batch conflict policy is a spec question.
- **Held conflicts need a decision about which source wins;** the kernel records the hold but has no "choose a source" operation yet.
- **A decision's scope is read from its subject** (`term:<attr>` or `holds:<id>,...`) and its time; its reasoning isn't checked. A retried row must still pass the gate.
- **No view chain, adapters or emitters** (spec Part B); no access control, audience filtering or sensitivity zones.
- **Decisions are plain rows,** without signatures or scoped policies (spec 4.8, 11).
- **Held amounts and measures dependent on a held value** (spec 4.3, as amended for merge 6) aren't modelled; holds here are per row.

Every limit is a good first contribution. A change that needs more than rows, rules and views is a finding about the core, and worth reporting.
