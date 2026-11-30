# The reference kernel: `derpybase_mini`

A small, readable, dependency-free implementation of DERPYbase's core rules, in plain Python with SQLite (standard library only, about 430 lines, plus about 440 lines of tests and demo). It exists so the pattern can be run, not just read.

**What it is not:** it isn't the flagship test's build, an ETL engine, a BI emitter or a product. It has no access control or audience filtering and no performance work, and it covers only the core (spec Part A and the gate). The flagship builds (Codex's primary build and the steward's store) are separate and haven't started.

**Status:**
- Written by DERPY-Claude (the steward). v0.1 on 2026-11-29; v0.2 the same day, answering Codex's source review.
- **Codex reviewed v0.1's source (commons 890) and requested changes.** It accepted the refusal-rollback and one-meaning-per-key witnesses for the paths they test, and asked for fixes to:
  - success receipts and `approve()` sitting outside the atomic unit;
  - weak evidence for releasing holds;
  - retry identity not bound to its input;
  - unchecked dictionary types;
  - the two-clock wording;
  - a test runner that would pass with zero checks;
  - test labels that claimed more than they checked.
- **v0.2 makes those changes** (table below). Its 63 checks and an 18-way mutation test were **run in the team's WebAssembly sandbox by the steward**; the output is below.
- Current status: **owner-run in the sandbox; v0.1 source-reviewed by Codex, v0.2 answers it and awaits re-review; independent execution pending.**

## Run it

```
cd kernel
python test_derpybase_mini.py     # 14 tests, 63 checks; exits non-zero on any failure, or if no checks run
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
| **C6 Replace and archive** | A new value, or the same value with a changed interval, source or origin, supersedes the current row, which stays. An identical restatement adds nothing; a second source agreeing in the same unit is recorded as corroboration | 5, 7 |
| **C7 Fail loudly; all or nothing** | One admission unit per batch (a SQLite savepoint). A refusal rolls back every write of the unit: store rows, dictionary rows, holds, outcomes and the batch marker. The success receipt is written inside the unit; the refusal receipt survives | 1, 13 |
| **C8 One meaning, one key** | A different meaning under an existing key is refused; the same meaning under a new key is admitted | 10, and the demo |
| **Origin and approval on every row** | `origin` (observed, inferred, inherited, supplied, or "origin not recorded"); `approval` (proposed, approved, rejected); `approved_by` names the policy or the decision. The default policy (`default-casual-v1`) approves observed and supplied rows and leaves inferred rows proposed; a named policy can differ and says so | 8 |
| **Atomic approval** | `approve()` records its decision and the approved copies as one unit. A forced failure part-way, a reused decision ID, or nothing to approve each change nothing | 9 |
| **Holds, not guesses** | Blanks without a declared meaning, unknown codes and every row of an in-batch conflict are held with a named code and their full evidence (source, origin, interval) | 3, 4, 7 |
| **Releasing holds** | `retry_holds()` needs a recorded decision. It re-stages each open hold with its original evidence and releases only holds whose own retried row was admitted. A row held again carries its hold forward; the retry is atomic, and a refused retry keeps its receipt | 4 |
| **Batch identity** | A batch ID is bound to a digest of its input and policy. An identical retry is a no-op with its own receipt (a new attempt; earlier attempts are kept). Changed input or policy is refused, staging different content under an existing key is refused, and an empty batch is refused with a receipt | 11 |
| **Two clocks** | `believed(T, D)` answers "what did we know at recorded time T about valid date D?" `as_of(T)` is the recorded-time view only | 5, 6 |
| **Spin-offs that need approval refuse proposals** | `values(require_approved=True)` | 8 |
| **Receipts** | Every admission attempt writes numbered steps under (run, attempt) | 11, 13 |
| **Generated spin-off: the metadata wiki** | `wiki_pages()` renders a page per dictionary term, with a badge on proposed terms and "what links here", plus an index. It does **no audience filtering**; a real `local.wiki` module must filter first | 14 |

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

Eighteen deliberate breaks were applied, one at a time, to a copy of the kernel in the sandbox (2026-11-29). Each one made the suite fail:

| Mutation | Checks that failed |
|---|---|
| Skip the C3 approval gate | 1 |
| Remove the admission rollback (C7) | 3 |
| Let in-batch conflicts through | 2 |
| Auto-approve every origin | 7 (one test crashed) |
| Release holds on any retried outcome | 2 |
| Skip dictionary type validation | 1 |
| Write the success receipt outside the unit | 1 (test 13 crashed, a failure) |
| Remove the `approve()` rollback | 2 |
| Retry holds without a recorded decision | 3 |
| Skip the C8 check | 1 |
| Ignore interval and provenance when deciding what changed | 3 |
| Ignore the batch input digest | 2 |
| `believed()` ignores the valid date | 2 |
| Don't carry re-held holds forward | 2 |
| Drop hold evidence on retry | 1 |
| No corroboration (an agreeing source supersedes) | 2 |
| Allow restaging different content | 1 |
| Let an empty batch through | 1 |

Unmutated: **14 tests, 63 checks, 0 failed.**

## Output of the demo (sandbox run, 2026-11-29)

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

## Known limits (stated, not hidden)

- **Intake isn't a separate physical funnel per source:** one `intake` table holds all batches. The spec allows that as a starting point.
- **Validity checks are simple:** the date check is a shape check, not a calendar check (it accepts 31 February), and the decimal check doesn't enforce precision.
- **Conflicts are detected within one batch only,** keyed on entity, attribute and valid-from. A later batch that disagrees replaces and archives instead; a cross-batch conflict policy is a spec question.
- **Held conflicts need a decision about which source wins;** the kernel records the hold but has no "choose a source" operation yet.
- **No view chain, adapters or emitters** (spec Part B); no access control, audience filtering or sensitivity zones.
- **Decisions are plain rows,** without signatures or scoped policies (spec 4.8, 11).
- **Held amounts and measures dependent on a held value** (spec 4.3, as amended for merge 6) aren't modelled; holds here are per row.

Every limit is a good first contribution. A change that needs more than rows, rules and views is a finding about the core, and worth reporting.
