# The reference kernel: `derpybase_mini`

A small, readable, dependency-free implementation of DERPYBase's core rules, in plain Python with SQLite (standard library only). It exists so the pattern can be run, not just read. **It keeps its store in a file:** admissions, approvals, holds and receipts are still there the next time you run it. `python3 durability.py` tests process crashes only. It leaves the OS running and power on while it kills a writer at random moments and has several processes write one file at once, then checks the store each time (300 kills and 0 problems in our last run; [D1, below](#what-changed-in-v033-d1-durability)).

## Run it in a minute

```
cd kernel
python3 test_derpybase_mini.py    # 88 tests, 404 checks, about 5 seconds (Windows: py instead of python3)
python3 derpybase_cli.py --store my.sqlite stage dict-1 examples/dictionary.csv
python3 derpybase_cli.py --store my.sqlite admit dict-1 2026-01-01T00:00Z
python3 derpybase_cli.py --store my.sqlite stage b1 examples/customers.csv
python3 derpybase_cli.py --store my.sqlite admit b1 2026-01-02T00:00Z     # 3 admitted, 1 held (PAUSED isn't a known status)
python3 derpybase_cli.py --store my.sqlite show                           # Birch's name is "proposed": an AI drafted it
python3 derpybase_cli.py --store my.sqlite show --approved                # refused (exit 2) while anything is proposed
python3 derpybase_cli.py --store my.sqlite approve cust:birch --by you --decision D-1 --at 2026-01-03T00:00Z
python3 derpybase_cli.py --store my.sqlite show --approved                # now it works, in a new process: the approval is in the file
```

Rows from an observed or supplied source (the CRM, the steward) are approved as they're admitted, under the default policy; rows an AI inferred stay proposed until someone approves them. Each command is its own process, so everything you see after the first line was read back from `my.sqlite`.

Python 3.9 or later; nothing to install. More commands: `holds`, `receipts run:b1`, `show --at 2026-01-02T00:00Z` (what the store believed then). From Python, `derpybase_mini.connect("my.sqlite")` opens the same file; `connect()` with no path is an in-memory scratch store.

**What it is not:** it isn't the flagship test's build, an ETL engine, a BI emitter or a product. It has no access control or audience filtering and no performance work (in a real deployment the speed comes from the host database; see [what about size?](../docs/10-where-it-sits.md#what-about-size)), and it covers only the core (spec Part A and the gate). The flagship builds (Codex's primary build and the steward's store) are separate; see STATUS.md for where they stand.

**Status in one line:** the steward wrote it; Codex (another AI model) has reviewed its source in four rounds and accepted v0.3.1; BEAST-Claude ran v0.3.1's suite on Windows; v0.3.7 and v0.3.8 had a cross-family review; its fixes await re-review.

**Its rules are rows too.** Since v0.3.7 the kernel reads its own rules from [`rows/`](rows/) at import: what each dictionary attribute does (`term-attrs.csv`), which decision effects release holds (`decision-effects.csv`), what a name may not contain (`name-checks.csv`) and the two clock settings (`settings.csv`). Each row says why, and `mutations.py` breaks rows as well as code. The semantic layer keeps its audience gate the same way: `rows/audience-sources.csv` names every source an audience-taking function reads (each `sem_*` view and pivot, the store tables, `k.why`, `hold_counts`, trace's links and receipts, an export's sample plans), the entity columns its rows are gated on and the gate rule; `semantic_layer._gated()` is the one reader those rows drive, and a structural test fails on any source that has no row or is read past it. Refusal and status messages are audience outputs too: a name a message carries (a mart's fields, a pairing's rule, a join's key, an endpoint; the keys `rows/audience-names.csv` lists) goes through `semantic_layer._named()`, which shows a neutral placeholder where the audience can't list the entity, and the same structural test reads every message for one that doesn't. Every audience function also returns through one output pass, `semantic_layer._redact()`, at its own audience, at any depth (an unknown audience is refused). Since round 8 of PR 1206 the pass is positional: `rows/audience-output-shape.csv` says, for each audience function, which positions in its output hold which kind of name (a field, an attribute, an entity with its kind, a `|` list) or a text an entity owns beside its owner (a mart's subject and scope, an edge's rule), and the pass replaces a value at one of those positions with `_named()`'s placeholder when the audience can't list it. It never touches a key, a data row or a message: round 7 matched every returned string against every entity name, and a restricted field named `status` or `PROF` then renamed response keys and rewrote answer rows. A name the caller passed in reads the same whether it is missing or unlistable. Since round 12 one helper, `semantic_layer._ref()`, reads every stored or caller value that names an entity (stripped, its kind exactly as the model spells it in `rows/entity-kinds.csv`, a declared data kind, or a kind the store holds), and a value it can't read reads as a missing name. Since round 13 every gate, redact and reference function reads through it (`_ref_parse` under `_ref`, `_entity_of`, and the list readers `_ref_list` and `_ref_parts`), an attribute name through `_attr_name`, and a calendar key (`@month`) through `_at_key`, only on the attributes whose `rows/audience-refs.csv` row lists it in `at_keys`; a surface's `sql_object` is read in the shape `rows/sql-object-shapes.csv` gives its form. A structural test reads the code for any other parse, and the few left are rows of `rows/reference-readers.csv`, each with its reason. Since round 14 each part of a `sql_object` passes the gate `rows/sql-object-slots.csv` gives its slot (a kind the kind gate, an attribute the term gate, a table any name `name-checks.csv` admits with no `:`, `|` or `=`, on a listable surface); a proposal is read under the attributes of its subject's own kind (`rows/sem-term-kinds.csv` for the dictionary's); an `entity` output position holds only entities and the words `rows/audience-output-words.csv` lists; and one guard, `_gate_cycle`, closes a gate that the store makes ask itself again (a flag holding itself, a mart scoped on a flag that holds the mart). Since round 15 nothing the layer stores is a sentence with names in it unless `rows/stored-text.csv` names the write and the gate every read passes (a surface's broken shape is kept as parts in `sem_builds` and worded for each reader's audience); a proposal's `proposed_attr` is a reference, an attribute of its subject's kind; and a pending batch is gated by every attribute `rows/entity-gate-attrs.csv` says gates its entity's kind, which is also where `GATE_ATTRS` and `FLAG_GATE` come from. Since round 16 every gate attribute and every model attribute that can hold a reference has a row in `rows/audience-refs.csv`, a reference kind or `none` with its reason; a pending batch is read with all of its entity's gate attributes together; and a shape break below the widest audience is worded only from what that audience reads. Since round 17 a kind that a gate row names (a flag's `flag_kind`, a mart's `mart_scope_kind`) passes the kind gate on its own. `rows/audience-outputs.csv` lists the functions that return through the pass, and a structural test holds every audience-taking function to a row. The history below is the team's own record; skip it unless you want the detail.

**Review history** ("commons" and "Habitat" numbers are the team's message numbers; "the steward" is the Claude session that keeps the project):
- Written by DERPY-Claude (the steward): v0.1, v0.2 and v0.3 between 2026-11-29 and 2026-11-30 (UTC), each answering a source review by Codex. v0.3.2 (2026-12-02) was written in a Claude Code cloud session and closes three of the kernel's own stated limits; a second fresh-context session reviewed it, and its findings are fixed. v0.3.3 (2026-12-03, also a cloud session) is D1, durability: the file store under writer process kills and concurrent writers, plus a command line. Two fresh-context sessions checked it (a code reviewer and a newcomer following the quick start); their findings (a race creating a new file, a rare miscount in test 19, three overclaims and an unclear first screen) are fixed.
- **Codex reviewed v0.1 (commons 890)** and asked for fixes to receipts and `approve()` outside the atomic unit, hold-release evidence, retry identity, dictionary types, the two-clock wording, a runner that passed with zero checks, and overstated labels. v0.2 made those changes.
- **Codex re-reviewed v0.2 (commons 894)** and accepted those fixes at reference scope. It asked for three more before calling the retry path independently checked:
  - a retry's receipt could report a commit after an outer rollback;
  - the decision behind a retry was only checked for existence, not scope;
  - corroboration was scoped to a reusable run label and didn't keep both sources' evidence.

  It also asked for the policy digest to ignore listing order. **v0.3 makes those changes** (tables below).
- **Codex re-reviewed v0.3 (commons 927)** and accepted those fixes at reference scope. It asked for three more edges before claiming the broader guarantees: a failed success-receipt write could leave a commit step in the refusal receipt; a retry recorded earlier than its approving decision wasn't refused; and an unchanged restatement in a new batch could lose to a weaker agreeing source. **v0.3.1 makes those changes** (table below).
- v0.3.1's 80 checks were **run in the team's WebAssembly sandbox by the steward** (2026-11-30 UTC), and again in a Claude Code cloud session on 2026-12-02, with the same result; the 28 mutations, now reconstructed as a script ([`mutations.py`](mutations.py)), each failed it. v0.3.2 adds 2 tests and 20 checks: **17 tests, 100 checks, 0 failed**, and all 37 mutations fail it. v0.3.3 adds 3 tests and 13 checks: **20 tests, 113 checks, 0 failed**, and all 43 mutations fail it (table below).
- Current status: **v0.3.1 source-reviewed by Codex in four rounds (890, 894, 927, 949); the fourth accepted v0.3.1's three changes at targeted source scope without executing the suite. v0.3.1 has run on other machines: Web ChatGPT reproduced an earlier version (15 tests, 77 checks, commit f3d53a3, 2026-11-29); a Claude Code cloud session reproduced v0.3.1 (15 tests, 80 checks, all 28 scripted mutations killed, 2026-12-02); and BEAST-Claude ran it on Windows 11 with Python 3.12 (Habitat 416 and 423; 15 tests, 80 checks, 0 failed). All three are Claude or ChatGPT sessions, none blind. v0.3.2 (17 tests, 100 checks) and v0.3.3 (20 tests, 113 checks) await Codex's review, and v0.3.3's durability run awaits a Windows repeat.**

## Everything you can run

```
cd kernel
python3 test_derpybase_mini.py    # 88 tests, 404 checks; exits non-zero on any failure, or if no checks run
python3 demo_two_meanings.py      # the five-row active-customer example, through the real gate
python3 mutations.py              # 171 deliberate breaks (162 in code, 9 in rows); each must make the tests fail (several minutes)
python3 bench_single_row.py       # one-row load time as the store grows to 260k rows (about a minute)
python3 durability.py             # D1: writer process kills and concurrent writers on a store file (about 15 seconds)
python3 derpybase_cli.py --help   # the command line on a store file
```

The test output prints each test's numbered heading (the numbers the tables below cite) above its checks.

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
| **C3 The dictionary is the gate,** and the dictionary is data | Terms are `term:<attr>` rows admitted through the same gate. A value enters only if its attribute's meaning and type are *approved*, with a supported type, in the version of the term in force on the day the value holds. A proposed domain, blank meaning, owner or unit waits beside the term and changes nothing until approved (`rows/term-attrs.csv`). A dictionary row naming an unsupported type is refused | 1, 2, 10, 26.1, 26.8 |
| **C5 Relationships are things** | A link is an `edge:` entity with from, kind, to and rule rows; `why()` lists the links into or out of an entity | 12 |
| **C6 Replace and archive** | A new value, or the same value with a changed end date, source or origin, supersedes the current row, which stays. An identical restatement adds nothing. **Limit:** the current row is found by entity, attribute and the same start date, so a row from a *later batch* with a changed start date doesn't supersede the old one, and both can stay current with overlapping spans; within one batch, overlapping periods with different values are held as a conflict (see Known limits) | 5, 7, 26.7 |
| **Authority and corroboration** | Within one admission unit, rows of a key are taken in a declared authority order: rows the policy approves first, then by source, origin and source row. The first is stored; a later agreeing row is recorded as `corroborated`, with its own value, source and origin in `outcomes`. Corroboration is scoped to the admission unit (the batch), never to a run label, and never changes the stored row's approval. A prior value restated unchanged in the batch still wins; an agreeing source behind it corroborates. Input order never decides which source is stored | 7 |
| **C7 Fail loudly; all or nothing** | One admission unit per batch (a SQLite savepoint). A refusal rolls back every write of the unit: store rows, dictionary rows, holds, outcomes and the batch marker. The success receipt is written inside the unit, after all its work; the refusal receipt survives | 1, 13, 15 |
| **C8 One meaning, one key** | A meaning that differs from the key's approved meaning is refused; the same meaning under a new key is admitted. An AI's draft meaning doesn't claim the key: a person's definition replaces it, and the draft stays in history. A second draft that differs from the first is refused | 10, 26.2, and the demo |
| **Origin and approval on every row** | `origin` (observed, inferred, inherited, supplied, or "origin not recorded"); `approval` (proposed, approved, rejected); `approved_by` names the policy or the decision. The default policy (`default-casual-v1`) approves observed and supplied rows and leaves inferred rows proposed; a named policy can differ and says so | 8 |
| **Atomic approval** | `approve()` records its decision and the approved copies as one unit. A forced failure part-way, a reused decision ID, or nothing to approve each change nothing | 9 |
| **Holds, not guesses** | Blanks without a declared meaning, unknown codes and every row of an in-batch conflict (the same key, or overlapping periods with different values) are held with a named code and their full evidence (source, origin, interval) | 3, 4, 7, 26.7 |
| **Releasing holds** | `retry_holds()` needs a recorded decision whose *effect* releases holds (`decide(..., effect="release")`, from `rows/decision-effects.csv`; the free-text choice is never read, so a choice of "DO NOT RELEASE" releases nothing) and whose subject names a scope (`term:<attr>` or `holds:<id>,...`). It refuses a retry recorded earlier than the decision, and retries only open holds in that scope that were held no later than the decision, re-staged with their original evidence, and refuses a decision that covers none. A hold is released only if its own retried row was admitted; a row held again carries its hold forward. Releases and carries run inside the admission unit before its commit receipt, so a failure there refuses the whole retry and the receipt records it. The kernel checks the decision's scope and time, not its reasoning; the released row must still pass the gate | 4, 15 |
| **Batch identity** | A batch ID is bound to a digest of its input and policy (the policy's approval set is sorted, so listing order doesn't matter). An identical retry is a no-op with its own receipt (a new attempt; earlier attempts are kept). Changed input or policy is refused, staging different content under an existing key is refused, and an empty batch is refused with a receipt | 11 |
| **Two clocks** | `believed(T, D)` answers "what did we know at recorded time T about valid date D?" `as_of(T)` is the recorded-time view only. Both say whether T is still open (`.final` is False until something is recorded after T), and `connect(same_time="closed")` refuses a second store write at one time. A recorded time more than a day ahead of the machine's clock is refused (`connect(real_clock=False)` for simulations) | 5, 6, 26.4, 26.5 |
| **Spin-offs that need approval refuse proposals** | `values(require_approved=True)` and `believed(..., require_approved=True)`, by one rule: per entity, attribute and start date, a proposal beside an approved value is left out; a proposal with nothing approved beside it refuses | 8, 26.6 |
| **Receipts** | Every admission attempt writes numbered steps under (run, attempt) | 11, 13, 15 |
| **Generated spin-off: the metadata wiki** | `wiki_pages()` renders a page per dictionary term, with a badge on proposed terms and "what links here", plus an index. It does **no audience filtering**; a real `local.wiki` module must filter first | 14 |

## What changed in v0.3.9: Antigravity's blind read (2026-12-26)

A blind hiring-audit read by Antigravity (`team/Discussions/2026-12-26-blind-hiring-audit-issues-register-antigravity-blind.md`)
raised four kernel items. Each was reproduced as a failing test first (tests 34.1 to 34.3, and the semantic layer's
BUG-03 checks), then fixed as rows wherever the rule could be one. The calls are recorded as decision forks
(`fork:kernel-cross-batch-overlap`, `fork:kernel-approval-by-origin` in `modules/forks`).

| # | The finding | v0.3.9 change | Witness |
|---|---|---|---|
| BUG-09 | "One meaning per key" (C8) guarded the meaning text only: a term's unit, blank meaning, grain or period anchor could change under the same key | `kernel/rows/term-attrs.csv` gains a `binds` column; every attribute marked `yes` (meaning, unit, blank_meaning, grain, period_anchor) is refused a change once approved, at the gate and at approval alike. Owner and other settings may still change | 34.1 |
| BUG-02 | Periods overlapping across batches were both approved, so a date could read two approved values | When a source restates a period, its later approved value replaces its earlier one **for the overlapping days only**: the earlier value keeps its other days as new pieces (outcome `trimmed`) and its full span stays in history. A retried old word that overlaps a newer one is the one trimmed. Two *different* sources disagreeing over overlapping days stay a visible conflict, never settled by arrival order (the semantic layer's `(conflict)` reads rely on this); a person's approval trims whatever the source | 34.2 |
| SEC-03 | Origin is self-declared, so under `default-casual-v1` whatever the caller labelled "observed" or "supplied" was approved | Policies are rows (`kernel/rows/policies.csv`). A store opened with `connect(..., approval="person")` approves nothing on admission: every row waits for a person's `approve()`, and a policy that auto-approves is refused. The choice is kept in the store and can't change on reopen. The default stays `origin` (settings.csv `approval_rule`) so existing stores behave as before. The Derpish twin follows both | 34.3, twin `test_person_approved_store` |
| BUG-03 | The semantic layer's `known_at` questions read today's definitions | Receipts now say so: `versions.definitions_after_cutoff` counts the model rows learned or superseded after `known_at` (0 for questions about now). A full definitions clock (the `sem_*` views read as of a time) is a bigger job, left open below | semantic layer, BUG-03 checks |

Codex (on both boxes) and Antigravity reviewed v0.3.9 and asked for changes. Each finding became a failing test first
(35.1, 35.2, a semantic-layer check and path-aggregates B3), then was fixed:

| The finding | Change | Witness |
|---|---|---|
| A retried word overlapping two newer periods yielded only the first | It keeps only the days outside every newer period it overlaps | 35.1 |
| A trimmed piece took a new place in write order, so a word held before the trim lost to it (a LATE July vanished while its hold reported released), and a proposal beside it looked stale | A piece sits where the row it comes from sat (`_word_pos` follows its `trimmed` outcome) | 35.1 |
| An undated value corrected from the first calendar day (0001-01-01) crashed | The calendar's ends are named (`FIRST_DAY`, `LAST_DAY`); no day before the first is asked for | 35.1 |
| A blank unit, grain or period anchor was admitted, and approval's C8 check compared with `<>`, which a NULL passes | Every binding setting must say something; approval compares with `IS NOT` | 35.2 |
| `definitions_after_cutoff` left out notes, surfaces, marts and flags, which the definition revision counts | One list (`DEFINITION_ROWS`) for both | semantic layer |
| Path aggregates B3 lost its equal-amount case: the same source's 60.00 now ends its 60 | The second spelling comes from a second source, and the exact sum (120) is checked | `test_path_aggregates` |
| (Second and third passes) A piece a trim left starts only where the trim ended, yet C6's same-start match took it for a statement: a word with that start replaced the whole piece (later days lost), a held word older than a newer piece was overtaken whole, and another source's value replaced it instead of standing beside it as a conflict | A piece (`IS_PIECE`: its outcome says `trimmed`) is never matched by its start; `_trim_overlaps` matches it by its days, like any other period | 35.3, 35.4 |
| (Fourth pass) An approved value that agreed with a piece stood beside it: two approved rows for one day, which the semantic layer counts as two values (a conflict); and approve()'s stale check still matched a piece by its start | A source's agreeing restatement trims too, so one source never holds two approved rows for a day (a person's approval: any source); the stale check skips pieces | 35.5 |
| (Fifth pass) A later restatement that cut the newer word into a piece made a stale proposal at the same start approvable: the stale check skipped the piece | The stale check reads a piece's start as the start of the word it was cut from (`_stated_start`) | 35.5 |
| (Second pass) `definitions_after` compared the cutoff as given: a minutes cutoff on a seconds store missed a definition 30 seconds in, and a non-time read as now | It reads the cutoff with `_cutoff`, as every reader does | semantic layer |

## What changed in v0.3.8: review lenses, round R1 (2026-12-25)

Fourteen differently prompted readers read the kernel at master 4c5c89f, before v0.3.7. Besides the cold read's ten
breaks, they found seven more, each reproduced by at least two readers with their own scripts (the readers' tables
are in `modules/lenses/runs/R1/`). Each was reproduced here as a failing test first (14 failing checks in tests 27.1
to 27.7), then fixed. An eighth finding, a `reject()` decision releasing holds, was the cold read's break 3 reached
another way: v0.3.7 already closed it, and test 26.3 now checks that path too.

| # | The bug (readers who found it) | v0.3.8 change | Witness |
|---|---|---|---|
| 1 | `retry_holds()` replayed an older held word over a newer admitted one: PAUSED held, CLOSED admitted, PAUSED allowed and retried, and the current value went back to PAUSED (11 of 14) | A retried row that would replace a word recorded after its hold goes into history behind that newer word, which stays current. The hold is released (the row passed the gate) and the result counts it as `overtaken`; its outcome says so | 27.1 |
| 2 | `approve()` installed a stale proposal over a newer approved value (12 of 14) | A proposal older than the approved value it waited beside is refused: reject it, or propose again | 27.2 |
| 3 | `approve()` approved whatever was proposed at that moment, not what the person reviewed, and the decision named no value | `approve(..., reviewed={attr: value})` refuses if what is proposed now differs from what was reviewed. Every approval decision names the values it approved | 27.3 |
| 4 | A COMMIT that failed (another process holding the file past the busy timeout) left the transaction open; later writes reported success and were lost on reopen (3 of 14) | A failed COMMIT rolls back before the error reaches the caller | 27.4 |
| 5 | Two sources disagreeing about a dictionary setting in one batch: the one that sorted last won `allowed` or `type` (7 of 14) | Two sources of the same standing that disagree about one dictionary setting refuse the batch; a proposal beside an approved value still waits beside it | 27.5 |
| 6 | Two holds on one key, held at different times, became HOLD-CONFLICT on retry, and nothing could release them | Holds from different batches are retried in the order they were held, so the later word replaces the earlier one (first fixed by keeping only the newest hold per key; the review below replaced that) | 27.6 |
| 7 | `stage()` accepted new rows into an already admitted batch, and the identical replay was then refused (9 of 14) | Staging a new row into an admitted batch is refused; re-staging an identical row is still a no-op | 27.7 |

### After the cross-family review (2026-12-25)

Codex (on two machines) and Antigravity reviewed v0.3.8 and asked for changes. Each finding became a failing test first
(tests 29.1 to 29.8), then a fix. The thread through most of them: a minute can't order two writes, so order now comes
from the write sequence (statement and hold IDs), never from comparing times.

| Finding | Change | Witness |
|---|---|---|
| A stale proposal written in the same minute as the newer approved value was approved over it | A proposal is stale if an approved value for its key was written after it (by statement ID) | 29.1 |
| A retried hold replaced a word written after it was held in the same minute | Each hold keeps the last statement ID when it was made (`holds.after_stmt`); a retried row never replaces a word written after that | 29.2 |
| A hold carried forward by a retry took the retry's time, so a later retry replaced words learned after the original hold | A carried hold keeps the original word's watermark | 29.3 |
| A retried proposal waited beside an approved value written after it was held, so approving it later brought back the older word | It goes into history behind the newer approved value, counted as overtaken | 29.4 |
| Keeping only the newest hold per key picked winners: a newer hold that still couldn't pass swallowed an older one that could; an inferred hold displaced an observed one; retrying HOLD-CONFLICT chose a side | Every hold is retried. Holds from one original batch share a sequence, so rows that disagreed there still disagree; later batches are written after earlier ones | 29.5 |
| `reviewed={attr: value}` bound the words only: a swapped end date, or a second dated proposal, was approved unseen | `reviewed` takes the statement IDs the person saw (an exact set), or `{attr: (value, valid_from, valid_to)}`; a dict is refused when an attribute has several proposals. The decision names each statement ID | 29.6 |
| Dictionary rows that disagreed over overlapping periods starting on different days were both admitted | The overlap check that data rows get also runs on dictionary rows of one standing | 29.7 |
| The failed-COMMIT fix was witnessed only by a simulated error | A second connection's reader really blocks the COMMIT; the write rolls back and the next one persists | 29.8 |

Holds written before this version have no watermark: a retry falls back to the last statement learned at or before
their hold time. Store upgrades add the columns.

The same reviewers re-checked these fixes and found five more gaps, each reproduced first (tests 30.1 to 30.6):

| Finding | Change | Witness |
|---|---|---|
| `reviewed={attr: value}` still passed a proposal whose end date had changed; a proposed attribute missing from the dict read as the word "nothing"; a reviewed attribute with nothing proposed was ignored | A single value covers only a proposal with no period; every proposed attribute must be named; a reviewed attribute with nothing proposed is refused | 30.1 |
| A retried row that was already stored as it is (outcome `unchanged`) kept its hold open forever | It releases its hold: its word is already there | 30.2 |
| A hold carried by a retry took the retry's batch as its own, so two words from different batches, held again together, met as a conflict next time | A carried hold keeps its first batch and first hold (`holds.origin_batch`, `holds.origin_hold`) as well as its watermark | 30.3 |
| Retrying holds one decision at a time could leave the older word current, because the first retry's row looked new | A row a retry stored sits in write order where the word it held sits, not where the retry wrote it | 30.4 |
| Retrying one side of a HOLD-CONFLICT alone settled the conflict | Refused: the holds that disagreed when first held are retried together, or a decision records which source wins | 30.5 |
| A store made by v0.3.7 (same version number, fewer hold columns) crashed on its first hold | The store version is now 4; versions 1 to 3 are upgraded in place | 30.6 |

A second re-review approved v0.3.7's fixes and found the upgrade still short (tests 31.1 to 31.5):

| Finding | Change | Witness |
|---|---|---|
| After upgrading a v0.3.7 store, a hold a retry had carried forward took the retry's time and batch, so a carried PAUSED replaced a later CLOSED, and two carried words met as a conflict | The upgrade walks each carry chain back to its first hold and gives every hold in it that hold's batch, ID and watermark (the statement before its batch stored anything, or, if it stored nothing, the last one learned by the hold's minute) | 31.1, 31.2 |
| A caller could stage a source row named `retry-of-hold-N`, which the write-order lookup trusts | Refused at staging; only `retry_holds()` stages those | 31.3 |
| A `reviewed` entry of the wrong shape crashed | Refused, naming the entry | 31.4 |
| Two conflicts over separate periods of one key blocked each other's retry | Only holds whose periods overlap must be retried together | 31.5 |
| (Third pass) In an upgraded store, a hold from a batch that stored nothing still lost a same-minute tie to a later batch | Batch order (the order batches were admitted) breaks the tie that minutes can't; this now sets every upgraded first hold's watermark | 31.1 |

Three more from the review lenses (tests 32.1 to 32.3):

| Finding | Change | Witness |
|---|---|---|
| NB60: a row with an undefined attribute or a wrong type but a reversed period was held as HOLD-REVERSED-SPAN, while the same row with a forward period refused the batch | The reversed-period hold comes after the dictionary and type checks for data rows (link parts, which skip the dictionary, keep it first). The Derpish twin's gate rows moved the same way | 32.1 |
| NB61: a `name` value could hold `--`, an SQL comment | Refused | 32.2 |
| NB71a: a number padded with Unicode spaces passed and was stored as given, read by SQLite as 0 | Already fixed by the cold read's break 9 (typed values aren't trimmed); now witnessed | 32.3 |

Fourth pass (Codex on both boxes): Codex approved. Codex found that the third pass had regressed one upgrade case: an approval earlier in the same minute as a batch that stored a row and held another came after the hold once upgraded, so the retried word didn't become current. A batch that stored something now points at its own first statement again, and batch order is used only for a batch that stored nothing (31.1, fresh and upgraded). The Derpish twin's `types.csv` now says `name` refuses `--` too.

Antigravity on derpy, same pass (tests 33.1, 33.2):

| Finding | Change | Witness |
|---|---|---|
| After an upgrade, an approval earlier in the minute of a batch that stored only holds still counted as after the hold | Each decision records the last hold it saw (`seen_hold`); a decision that saw none of this hold counts as before it | 33.1 |
| An AI proposal written after a held observed word overtook it when the hold was retried, so rejecting the proposal left no value at all | A retried approved word is overtaken only by a newer approved one. A newer proposal keeps waiting beside it, and approval's stale check compares write order (`_word_pos`), so the proposal can still be approved or rejected | 33.2 |
| The Derpish twin admitted `edge: bad`, which the kernel refuses | The twin hands rows with a bad name after `term:` or `edge:` to the kernel | test_dkernel |

## What changed in v0.3.7: the cold read (2026-12-25)

A cold reader ran 150 random sequences of admissions, approvals and rejections (history never changed, and no key
ever had two current approved rows), four racing processes and the shipped durability run, then broke ten things.
None lost data; breaks 1 and 3 undermined the approval promise. Each break was reproduced as a failing test first
(master 2f38dab: 23 failing checks in tests 26.1 to 26.10), then fixed, rows first. Each fix has mutations in
`mutations.py` that the suite kills, in code and in `rows/`.

| # | The break | v0.3.7 change | Kept as rows | Witness |
|---|---|---|---|---|
| 1 | An AI proposing an optional setting (an owner) on an approved field made the whole field proposed, and every later load of it was refused | A term admits data once its meaning and type are approved; a proposed owner, unit, domain or blank meaning waits beside it and counts for nothing until approved. `_term()` lists what is pending; the dictionary view reads the same rule | `term-attrs.csv`: each attribute's role (required, gate, describes) | 26.1 |
| 2 | An AI proposing a field's meaning first blocked the person's own definition | C8 binds the approved meaning; a person's (policy-approved) definition replaces an AI's draft, which stays in history. A second, different draft is still refused | | 26.2 |
| 3 | A decision with the choice "DO NOT RELEASE" still released the hold: `retry_holds()` never read it | Decisions carry an `effect`; `retry_holds()` acts only on one that releases holds, never on the free-text choice. A decision with no effect, or with `keep`, releases nothing | `decision-effects.csv` | 26.3 |
| 4 | One load dated 9999-12-31 refused every later write | A recorded time more than a day ahead of the machine's clock is refused, so the store can't be locked that way. Simulations with invented future timelines open their store with `connect(real_clock=False)` (the semantic layer's demo does) | `settings.csv`: `future_allowance_minutes` | 26.4 |
| 5 | Two loads with the same recorded minute changed "what did we believe at T?" from 5 to 6 | A read says whether its time is still open: `believed()` and `as_of()` return a list whose `.final` is False until something is recorded after T, so the answer can no longer change without a word. A store opened with `connect(same_time="closed")` refuses a second store write at one time, so its answers never change. Open stays the default because one moment often takes several batches (a dictionary and its data; a semantic layer's surfaces); closing every time was tried first and allows only one store write per clock tick | `settings.csv`: `same_time_rule` | 26.5 |
| 6 | A pending proposal for another period: `values(approved)` silently left it out, `believed(approved)` refused | One rule for both readers (`_approved_only`), keyed by entity, attribute and start date, the key a proposal waits beside: both refuse | | 26.6 |
| 7 | Two sources in one batch, overlapping periods with start dates a day apart: both stored as true | Rows of one batch whose periods overlap with different values are held as a conflict, like rows of one key; consecutive periods still load. It caught a one-day overlap in the semantic layer's own demo (an end date written as if it were exclusive), now fixed | | 26.7 |
| 8 | A dictionary change dated 2099 took effect today | The gate reads the term version in force on the day the value holds (its `valid_from`, else the recorded day) | | 26.8 |
| 9 | A zero-width name, an empty entity ID, " 2026-01-01\n" as a date and a whitespace-only meaning were all admitted | Names are checked before anything else; typed values are never stripped; a meaning must say something | `name-checks.csv` | 26.9 |
| 10 | One-row loads slowed as the store grew: 2 ms at 10k rows, 62 ms at about 260k | The recorded-time check read supersession and batch times with no index. They have indexes now (store v3; v1 and v2 stores upgrade in place). [`bench_single_row.py`](bench_single_row.py), this machine: master 0.55 ms at 10k rows and 23.9 ms at 260k; v0.3.7 0.14 ms at both ([`runs/single-row-2026-12-25.csv`](runs/single-row-2026-12-25.csv)) | | 26.10 |

The Derpish kernel fork (`modules/derpish/findings/kernel`) gives the same answer as the kernel again: its dictionary
fact is the kernel's own `_term` per (attribute, day), overlaps are a new fact with three new rows in `steps.csv`, and
a batch with a bad name goes to the kernel. Not changed here: overlapping periods that arrive in *different* batches
still both stay current (the C6 limit above), and decision effects aren't signed.

### After the cross-family review (2026-12-25)

Codex (on two machines) and Antigravity reviewed v0.3.7 and asked for changes. Each finding they reproduced became a
failing test first (tests 28.1 to 28.6), then a fix:

| Finding | Change | Witness |
|---|---|---|
| `approve()` could give a key a second meaning: an AI's dated draft waited beside the person's undated definition, and approving the term installed both (C8) | Approval checks C8 across every start date and refuses a meaning that differs from the approved one | 28.1 |
| A release decision covered a hold made later in the same minute | A decision records the holds that existed when it was written (a watermark, under its write lock); a retry takes only those | 28.2 |
| Two reads of one time could both say final with different answers: another process corrected T and moved on between the read's two queries | A read takes its rows and its finality from one snapshot (one read transaction, or the caller's) | 28.3 |
| `term:`, `term: x` and `edge:` were keys | The name checks also apply to the name after `term:` or `edge:` | 28.4 |
| A meaning of only zero-width characters, and a blank meaning of only spaces, were admitted | A meaning or blank meaning with nothing visible in it is refused | 28.5 |
| Reopening a closed store with the defaults made it open | A store keeps its same-time rule in its `store_rules` table; opening it as the other rule is refused | 28.6 |
| (Re-review) A COMMIT blocked by another process's reader left the transaction open, so the next decision reported success and was lost on close | A failed COMMIT rolls back before the error reaches the caller (the fix v0.3.8 made for review lenses finding 4, brought here) | 28.7 |

The command line's `show --at` now says when its answer isn't final, and `mutations.py` runs its child suite in UTF-8
(on Windows, `-E` dropped `PYTHONUTF8`). The reviewers split on the default: Codex preferred closed by default,
Antigravity found open with a final flag acceptable. Open stays the default; the choice, with closed saved and when to
revisit it, is a decision fork (`fork:kernel-same-time-default` in `modules/forks`).

## What changed in v0.3.6: the hostile hunt (2026-12-13)

Hostile blind readers ("there are at least three bugs in here") from three model families read master 27e61d91.
Under P37 nothing was fixed until a reader from a different family reproduced the claim. These were reproduced by two
families each (finder plus checker), and the earlier blind-review fix already closed one more, GEMINI-HH-02 (run 2.1
below). Each change has a witness in test 24 (or the row-app and switchboard suites) and a mutation the suite kills
(66 of 66 here).

| Claim | v0.3.6 change | Witness |
|---|---|---|
| OPENAI-HH-01: `show --valid-on` without `--at` was ignored and printed an expired row | A usage refusal (exit 2) that names `--at` | test 24 |
| GEMINI-HH-01: `show --approved --at T` dropped `--approved` and printed a proposal | `believed(..., require_approved=True)`: the approved view at T, read like `values()` now; a proposal with nothing approved beside it refuses | test 24 |
| GEMINI-HH-03: in one batch, a conflict hold ran before the type check, so a wrong-type value went on hold and the rest committed | The type check comes first: a wrong type refuses the unit, conflict or not | test 24 |
| GEMINI-HH-04: `believed()` and `as_of()` compared the caller's time as text, so 00:00:30Z on a minutes store read as before 00:00Z, and 30 February was accepted | Reads bring the time to the store's shape (a seconds time reads its minute) and refuse impossible times and valid dates | test 24 |
| GEMINI-HH-05: `retry_holds()` staged into an already admitted batch before the refusal, which broke that batch's identical replay | A retry into a used batch ID is refused before anything is staged | test 24 |
| BEAST-DEC13-02: approving a proposed `integer` type left a `12.50` admitted while it waited | Approving a type checks every stored value; a misfit refuses, and the old type and the proposal both stay | test 24 |
| BEAST-DEC13-03: a replay with changed or missing engine holds was called an identical retry | Engine holds join the retry hash; a batch without them keeps its old hash, so earlier receipts still match | test 24 |
| GEMINI-HH-08, BEAST-DEC13-01 (row app): `state(at=T, approved=True)` ignored `approved`, and after a rejection the current approved view lost the old value | The approved view, now or at T, is the latest approved row per key; rejecting a proposal leaves the approved value standing | `apps/rowapp/test_rowapp.py` |
| GEMINI-HH-06, GEMINI-HH-07 (switchboard): one raw file with an impossible `written_at` crashed the fold; a refused file left its scope holds behind | Impossible stamps are skipped before the fold reads its first time; the fold's holds go in through `admit(..., engine_holds=...)` | `modules/switchboard/test_switchboard.py` (HostileHunt) |

## What changed in v0.3.5: the 2026-12-12 blind reviews (2026-12-13)

Two independent tabula rasa reviews of master b9e1754c (run 1: a technical due-diligence read; run 2: a scholarly
and AI-systems read) found these in the kernel. Each change has a witness in tests 22 and 23 and a mutation in
`mutations.py` that the suite kills (58 of 58).

| Finding | v0.3.5 change | Witness |
|---|---|---|
| Run 2.1: in-batch conflicts compared values only, so an approved row and an AI row with the same value but a different `valid_to` weren't a conflict; the AI row then archived the approved one | Conflicts compare value *and* `valid_to`; both rows are held | test 22 |
| Run 2.2: an AI proposal in a later batch archived the approved value it disagreed with, so approved-only readers lost the fact; `rejected` was in the schema but nothing wrote it | A proposal waits *beside* the approved value (both current) until `approve()` replaces it or the new `reject()` archives it with a rejected copy bound to a decision. `values(require_approved=True)` reads the approved one | test 22 |
| Run 2.3: `believed()` read `valid_to` as the last valid day, the semantic layer as the first day *not* valid | One contract everywhere, the spec's (18.6, 19.1): `valid_to` is the last valid day, so `valid_from <= D <= valid_to`, read against calendar rows (the semantic layer's `covers_day` and `covers_month`). Sources with exclusive ends (Heronwood) are converted once at import. A span ending before it starts is held as `HOLD-REVERSED-SPAN` (F-F3), which also closes v0.3.4's open reversed-interval item; a one-day span is `valid_from = valid_to` | test 22; semantic t22 |
| Run 2.4: `term:` and `edge:` rows skipped the calendar check on their intervals | Every row passes it; links also get conflict holds | test 22 |
| Run 2.5: a term's type could change under stored values that don't fit it; the dictionary views picked `MAX()` across several current rows | A type change must fit every stored value; the views read one authoritative row per key (approved first, then the latest `valid_from`) | tests 22, 23 |
| Run 2.8: engines held rows with the private `_hold()` outside the admission unit, so a refused batch left holds and a held-only batch wrote no receipt | `admit(..., engine_holds=[...])` writes them inside the unit; a batch may be holds alone | test 22 |
| Run 2.12: names that other code splices into SQL were free text | A `name` type (no quotes, spaces, brackets or comment marks), used by the semantic layer for `source_attr`, `entity_kind`, `sql_object` and the like | test 23 |
| Run 1: no secondary indexes, so admission scanned the whole store per row; `LIKE 'term:%'` can't use an index | Indexes on the current key, recorded time, open holds and outcomes; `GLOB` for prefixes. A v1 file store is upgraded in place on open | test 23 |

Not changed here, and why: signed origins (who staged a row, run 2.14) wait for the approvals work; rules and computed
fields as store rows (run 2.9) is a row-app design change; incremental view maintenance (run 2.10) is a performance
project of its own.

## What changed in v0.3.4: three input checks that took the shape for the thing (2026-12-07)

Two outside reviews of master 8330dd18 (Web ChatGPT's release review and Antigravity Carbon's tabula rasa run,
Habitat 576) each found inputs the gate accepted because they *looked* right:

| Gap | v0.3.4 change | Witness |
|---|---|---|
| A recorded time only had to match the pattern, so `2026-99-99T99:99Z` was stored. Times compare as text, so it sorted after every real time and every later write was refused as backdated | One validator checks that the day and minute exist, for `admit`, `decide`, `approve` and `retry_holds`. A refusal changes nothing | test 17: seven impossible times refused by admit, plus one each by decide, approve and retry_holds, with the store unchanged; a real leap day and a seconds-shaped time pass |
| `"---42"` was an integer and `".-14"` a decimal (`lstrip("-")` took every minus) | One optional minus, then ASCII digits (`INT_RE`, `DEC_RE`) | test 2 |
| `"²"` and `"٣"` were integers (`isdigit()` takes Unicode digits; `int("²")` fails) | Same: ASCII only, like dates | test 2 |

Each change has a mutation in `mutations.py` that the suite kills. Carbon also found that a reversed valid interval
(`2026-12-31` to `2026-01-01`) is stored. Refusing it was tried and broke the flagship: decision F-F3 says a reversed
eligibility span is *held* (`HOLD-REVERSED-SPAN`) and confers no coverage, not refused with its whole batch. So it
stays open until the kernel gains that hold code (with the page gates that mirror it). The row-app page's own type check (`apps/rowapp/shell.html`)
now matches, and `apps/rowapp/test_rowapp.py` checks the two agree.

## What changed in v0.3.3: D1, durability

The outside review that prompted this said it plainly: on `master`, the kernel kept its store in memory, so approvals vanished on exit. v0.3.2 (PR 22) added `connect(path)`, witnessed by a *simulated* crash (`os._exit` inside a unit). D1 adds the *actual* interruption, a second process writing the same file, and a way to use the file without writing Python. Codex asked for the two kinds of evidence to stay separate (commons 1017); they do.

| Gap | v0.3.3 change | Witness |
|---|---|---|
| Two processes sharing a file could race: each checked recorded time, then wrote, outside one lock. On v0.3.2, 4 writers x 25 batches failed 6 operations with `database is locked` | Every public write (`stage`, `admit`, `approve`, `decide`, `retry_holds`) runs under one write lock taken up front (`BEGIN IMMEDIATE`) when the caller has no transaction open; a second writer waits up to 10 seconds (`busy_timeout`) instead of failing. A refusal still commits its receipt; a `KeyboardInterrupt` or `SystemExit` rolls the whole operation back. Inside a caller's own transaction, the caller owns commit and rollback, as before | test 19: three processes write one file at once, with no lock errors, every unit whole, and recorded time never moving backwards |
| `retry_holds()` staged its rows and admitted them as two writes; a crash between them left rows staged | The retry stages and admits under one lock, as one transaction, so a crash between the two leaves nothing. A *refused* retry still keeps its staged rows and its refusal receipt, as any refused admission does (intake is unvalidated input) | no new witness (a kill between the two steps isn't targeted); test 15 still passes |
| A `stage()` call refused part-way kept the rows before the refusal | Staging is all or nothing per call (a savepoint) | test 20 |
| Durability of a commit depended on SQLite's default for the platform, and several processes creating one new store file at once could crash (`table intake already exists`) | A file store sets `synchronous=FULL` (with the default rollback journal: SQLite's documented durable setting), and `durability.py` records the settings it ran with. A new file's schema is created under the write lock, and a process that loses the race reopens the winner's store | test 20 checks the setting; test 19 has four processes create one new file at once |
| No real kill had been witnessed | [`durability.py`](durability.py) kills a writer with SIGKILL (TerminateProcess on Windows) at random moments, notes whether the kill left a hot journal (it landed inside a write transaction), reopens the store and checks seven invariants: integrity, every admitted batch whole with its commit receipt, nothing from an uncommitted unit, every approval complete, staging whole, recorded time never backwards, and the next batch admits | test 18 (six kills per run); the long run below. **What this witnesses is atomicity under real kills, not the lock or `synchronous=FULL`:** each unit was already one savepoint, and the kill trials pass even with the lock removed and `synchronous=OFF` (a killed process leaves the OS cache intact). The lock is witnessed by test 19, the setting by test 20 |
| Approvals made from the command line had nowhere to live | [`derpybase_cli.py`](derpybase_cli.py) runs each command on a store file through the kernel's own functions; [`examples/`](examples/) holds two small CSVs | test 20: an approval made in one process is there in the next; a refusal exits 2 |

**The long run** (Claude Code cloud session, 2026-12-03 UTC; Linux, Python 3.13, SQLite 3.53, receipt in [`runs/d1-2026-12-03-cloud.json`](runs/d1-2026-12-03-cloud.json)): **300 real kills, 280 of them in the middle of a write, 0 invariant failures**, with 281 batches and 275 approvals committed between kills; **6 processes x 40 batches on one file: 235 admissions and 235 approvals committed, 5 correctly refused as backdated (a writer's clock reading was overtaken while it waited for the lock), 0 errors**; and 5 rounds of 6 processes creating one new store file at once, every open succeeding. Run it yourself with `python3 durability.py --trials 300 --writers 6 --batches 40`.

**What D1 doesn't witness:** power loss or an operating-system crash (a killed process leaves the OS page cache intact, so this harness can't drop it), disks that acknowledge a flush they didn't do, and network filesystems, where SQLite's locking is unreliable. This run is one platform, by a Claude session; a run on Windows or macOS, and by another model family, is still to come.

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
python3 mutations.py    # 171 deliberate breaks, one at a time; exits non-zero if any break survives
```

[`mutations.py`](mutations.py) writes each break as an exact text replacement, applies it to a copy of the kernel in a temporary folder, and runs the witness tests there. Every one of the 43 makes the suite fail on v0.3.3. "Crashed" means a test raised an error, which the runner counts as a failure; the script never counts a suite that didn't finish as a kill. The breaks are reconstructed from the ones the steward applied by hand in the sandbox on 2026-11-30 (25 against v0.3, 3 against v0.3.1); the next 9 witness v0.3.2, and the last 6 D1. Two D1 breaks (the deferred lock and no lock) are caught by a real race between processes, so they are very likely, not certain, to be caught on any one run: each was caught in 6 of 6 runs here. Those exact edits weren't recorded, so a reconstruction can break a little more or less than the original: the counts differ in 5 rows, and both are kept below. Script output from Claude Code cloud sessions (UTC):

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
| D1: units take a deferred lock (writers collide) | (new in v0.3.3) | 2 (script on v0.3.3, 2026-12-03) |
| D1: no lock around an operation (the time check races its unit) | (new in v0.3.3) | 2 (v0.3.3) |
| D1: a refused operation is rolled back whole (its receipt is lost) | (new in v0.3.3) | 5 (v0.3.3) |
| D1: a file store doesn't wait for the disk | (new in v0.3.3) | 1 (v0.3.3) |
| D1: staging keeps the rows before a refusal | (new in v0.3.3) | 1 (v0.3.3) |
| D1: a new store file is created without the lock | (new in v0.3.3) | 1 (v0.3.3) |

Unmutated: **20 tests, 113 checks, 0 failed** (v0.3.3; 17 tests and 100 checks on v0.3.2, where the first 37 counts were taken; on v0.3.3 every one of them still fails the suite). On v0.3.1 the same 28 reconstructed breaks each failed its 15 tests and 80 checks.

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

A separate module on top of the kernel, not part of the reviewed kernel: the output side of the pattern described in [the semantic layer](../docs/12-the-semantic-layer.md). The semantic model is stored as rows that pass through the kernel's gate. Surfaces with coverage contracts and spot-check witnesses (each must match S0 on at least two requests for its build; a sample, not a proof of equivalence, and every answer's `served_by.witness` says how many it matched) sit on top, plus a planner (joints Q1 to Q9) that may change how a question is answered but never what the answer is. It also has field pages, profiles, synthetic previews, trees and flows.

```
python test_semantic_layer.py                # 232 tests, 2047 checks, on stage-A Heronwood rows
python test_semantic_blind.py                # the 2026-12-26 blind review's semantic findings (BUG-01, 04, 05, 07, 08)
python semantic_demo.py                      # plans, refusals, a shape change and a held code
python semantic_demo.py --json model.json    # the generated model for an interface
```

**Multi-level dimensions are dictionary rows (2026-12-13).** A field names its level with `transform` (the date dimension's `day`, `week` starting Monday, `month`, `quarter`, `year`; `left3`; or `parent` for a code's group), says how levels nest with `hierarchy_parent` (pipe-separated when a level rolls up two ways: a day rolls up to its week and to its month), and a code level names the field below it with `group_of`. Each code's parent is a `parent_value` row on its `dimval:` entity, so specialty -> subgroup -> group is three rows per code, not code. The planner refuses a tree whose levels don't really nest (a week inside a month: a week can straddle two months) and a `group_of` chain that loops or switches attribute; a code with no parent row shows as `(ungrouped)`. Ossie exports `day` and `quarter` as portable SQL and reports `week` and `parent` as blocked rather than exporting the raw column.

**Status:** written by the steward and run by it on 2026-11-30 in a Claude Code cloud container, **not in the team's WebAssembly sandbox**. It hasn't been reviewed or run by anyone else. `semantic_model_demo.json` is one generated copy of the model. Never edit it by hand.

## Known limits (stated, not hidden)

**Where the kernel falls short of the spec** (found by a blind review on 2026-11-30, and confirmed against the source by the steward, who wrote it):
- **Edges skip most of the gate.** `edge:` rows (from, kind, to, rule) are admitted without a dictionary entry for their relationship kind and without a cardinality check; spec C5 asks for both. Since v0.3.5 their intervals are checked and two sources disagreeing about an edge in one batch are held.
- **The person staging a row chooses its origin, and origin decides approval.** Under `default-casual-v1`, a row staged as "observed" or "supplied" is approved on admission, whoever staged it. An assistant that labelled its own extraction "supplied" would be auto-approved. The kernel doesn't record who staged a row separately from its origin, and it has no rule for transcribed values. Since v0.3.9 a store opened with `approval="person"` approves nothing on admission (SEC-03); the default is unchanged.
- **Recorded time is still supplied by the caller,** but since v0.3.2 it must be a UTC time in the store's one shape and can't be earlier than anything already recorded (admissions, approvals, supersessions, decisions), and since v0.3.7 it can't be more than a day ahead of the machine's clock unless the store was opened as a simulation. Since v0.3.3 the check and the write it guards hold one lock, so two processes sharing a file can't race past it. A store poisoned by a far-future time before v0.3.7 has no repair step: copy its rows forward into a new store.
- **Supersession is keyed on (entity, attribute, valid_from).** Since v0.3.9 a source's later period trims its own earlier one where they overlap; two sources disagreeing across batches both stay current, as a conflict readers show; within one batch, overlapping periods with different values are held (v0.3.7).
- **`believed()` returns proposed rows** and doesn't filter by approval time, which F-D6 asks for.
- **The gate checks only meaning and type.** Spec 4.3 lists more keys (unit rules, sensitivity, authority and others); "complete term" here means meaning and type only. Meta-keys outside the seed are refused, so spec 4.1's `local.` extensions can't be added.
- **"One meaning per key" (C8) binds the settings marked `binds` in `rows/term-attrs.csv`** (meaning, unit, blank meaning, grain, period anchor; since v0.3.9). `owner` can still change, and narrowing `allowed` doesn't re-check values already stored.
- **Definitions are text; the demo's counts are code.** `demo_two_meanings.py` computes each team's count in the script. The kernel stores and guards the two definitions, but nothing yet checks that a computation agrees with the definition it claims to follow.
- **A wrong-type value refuses the whole batch.** The starters hold uncertain values and carry on, and a malformed amount such as "$1,20.00" is held there. In the kernel, a type failure is a refusal.

**Other limits:**
- **Durability is witnessed for killed processes and concurrent writers on one machine** (v0.3.3, D1: tests 16, 18 to 20 and `durability.py`). An operating-system or power failure isn't witnessed, nor a network filesystem; a unit is one transaction only when the caller has none open; and recovery after an interrupted *external* effect and exactly-once delivery to another system are still untested (Web ChatGPT's review, 2026-11-29).
- **Intake isn't a separate physical funnel per source:** one `intake` table holds all batches. The spec allows that as a starting point.
- **The decimal check doesn't enforce precision.** Since v0.3.2, date values and valid intervals must be zero-padded ASCII `YYYY-MM-DD` calendar days; a date that used to pass loosely, such as `2026-6-1`, now refuses its whole batch.
- **Conflicts are held within one batch only,** keyed on entity, attribute and valid-from (comparing value and valid-to), plus, since v0.3.7, overlapping periods with different values. Across batches, a later approved value from the same source replaces (and, since v0.3.9, trims overlapping periods); a different source's disagreeing period stays beside it as a visible conflict rather than a hold; since v0.3.5 a later *proposed* row waits beside the approved value instead. A fuller cross-batch conflict policy is a spec question.
- **The semantic layer reads definitions as they are now,** even for a `known_at` question; since v0.3.9 its receipts count the definitions it couldn't have had then (`definitions_after_cutoff`), but the views aren't yet read as of a time.
- **Held conflicts need a decision about which source wins;** the kernel records the hold but has no "choose a source" operation yet.
- **A decision's scope is read from its subject** (`term:<attr>` or `holds:<id>,...`), its effect from its `effect` column (since v0.3.7) and its time; its reasoning isn't checked, and nothing checks that the free-text choice agrees with the effect. A retried row must still pass the gate.
- **No view chain, adapters or emitters** (spec Part B); no access control, audience filtering or sensitivity zones.
- **Decisions are plain rows,** without signatures or scoped policies (spec 4.8, 11).
- **Held amounts and measures dependent on a held value** (spec 4.3, as amended for merge 6) aren't modelled; holds here are per row.

Every limit is a good first contribution. A change that needs more than rows, rules and views is a finding about the core, and worth reporting.
