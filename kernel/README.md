# The reference kernel: `derpybase_mini`

A small, readable, dependency-free implementation of DERPYbase's core rules, in plain Python with SQLite (standard library only, about 340 lines, plus about 310 lines of tests and demo). It exists so the pattern can be run, not just read.

**What it is not:** it isn't the flagship test's build, an ETL engine, a BI emitter or a product. It has no access control and no performance work, and it covers only the core (spec Part A and the gate). The flagship builds (Codex's primary build and the steward's store) are separate and haven't started.

**Status:**
- Written by DERPY-Claude (the steward) on 2026-11-29.
- Its 30 witness checks and a four-way mutation test were **run in the team's WebAssembly sandbox**; the output is below.
- **Codex reviewed the source (commons 890) and requested changes.** Codex accepted the refusal-rollback and one-meaning-per-key witnesses for the specific paths they test. It asked for fixes to: success receipts and `approve()` sitting outside the atomic unit, hold release evidence, retry identity, dictionary type checks, and the two-clock wording (`as_of()` is a recorded-time view only, so far). Current status: **owner-run in the sandbox; source-reviewed, changes requested; independent execution pending.**

## Run it

```
cd kernel
python test_derpybase_mini.py     # 30 witness checks; exits non-zero on any failure
python demo_two_meanings.py       # the five-row active-customer example, through the real gate
```

Python 3.9 or later; nothing to install.

## What it implements, and where

| Rule (spec section 2) | In the kernel | Proved by (test) |
|---|---|---|
| **C1 One door** | Rows reach `store` only through `admit()`; `stage()` puts them in `intake`, which is unvalidated | test 1 |
| **C3 The dictionary is the gate,** and the dictionary is data | Terms are `term:<attr>` rows admitted through the same gate; data under an undefined or merely *proposed* term is refused | tests 1 and 8 |
| **C5 Relationships are things** | A link is an `edge:` entity with from, kind, to and rule rows; `why()` answers "why is this here?" in one query | test 10 |
| **C6 Replace and archive** | A new value supersedes the old one, which stays, marked with when and by what | test 5 |
| **C7 Fail loudly; all or nothing** | One admission unit per batch (a SQLite savepoint); a refusal rolls back everything, including good rows | tests 1 and 2 |
| **C8 One meaning, one key** | A second, different meaning under an existing key is refused | test 8 and the demo |
| **Origin and approval on every row** | `origin` (observed, inferred, inherited, supplied, or "origin not recorded"); `approval` (proposed, approved, rejected). A named policy approves observed and supplied rows; inferred rows stay proposed | test 7 |
| **Holds, not guesses** | Blanks without a declared meaning, unknown codes and in-batch conflicts are held with a named code; `retry_holds()` releases them after a recorded decision | tests 3, 4 and 6 |
| **Two clocks** | `valid_from`/`valid_to` and `learned_at`; `as_of(T)` returns what the store believed at T | test 5 |
| **Spin-offs that need approval refuse proposals** | `values(require_approved=True)` | test 7 |
| **Receipts** | Every admission writes numbered steps, including a refused run | test 11 |
| **Generated spin-off: the metadata wiki** | `wiki_pages()` renders one page per term, with "proposed" badges and "what links here" | test 12 |
| **Idempotent retry** | Admitting the same batch twice changes nothing | test 9 |

## Can the tests fail? (spec 13.3: a check that can't fail is decoration)

Four deliberate breaks were applied to a copy of the kernel in the sandbox, and each one made the suite fail:

| Mutation | Result |
|---|---|
| M1: skip the dictionary gate (C3) | 2 checks failed |
| M2: no rollback on refusal (C7) | 2 checks failed, including "refusal leaves store untouched" |
| M3: let in-batch conflicts through | 1 check failed ("both conflicting rows held") |
| M4: auto-approve AI-inferred values | 6 checks failed |

## Output of the demo (sandbox run, 2026-11-29)

```
Admitted: {'run_id': 'run:load-1', 'admitted': 15, 'held': 0}
  step 1 read intake                batch is not empty                               pass 15 rows
  step 2 admit dictionary rows      seed attributes only; one meaning per key (C8)   pass
  step 3 gate data rows             attribute defined and approved; type; domain     pass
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
- **No view chain, adapters or emitters** (spec Part B); no access control or sensitivity zones.
- **Decisions are plain rows,** without signatures or scoped policies (spec 4.8, 11).
- **Held amounts and measures dependent on a held value** (spec 4.3, as amended for merge 6) aren't modelled; holds here are per row.

Every limit is a good first contribution. A change that needs more than rows, rules and views is a finding about the core, and worth reporting.
