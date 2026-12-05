# Rules-heavy baselines: results

> **Round 2 is in [`../blind2/RESULTS.md`](../blind2/RESULTS.md).** It ran ten more blind builds on four new targets: service desk, CRM, GRC and a Jira blend. The domain checks were written by an agent that knew nothing about DERPYBase, and a new "told" arm got our guarantees as requirements with no engine. Every build was scored in the running app by a model that didn't build it. The blend was the only arm with both the guarantees and the domain rules. Told builds got all four guarantees but no domain rules, and plain builds got little of either. The "a third to half of the code" result below **did not replicate**, because round 2's plain builders stopped early and built small apps.

**3 December 2026.** Fresh-context agents (the same model family as the rest of this work) each got one plain prompt and the same brief as the [Jira baseline](jira-plain-prompt/index.html). The prompts were "Make an app like BlackLine" and "Make an app like Collibra". A third category's baseline and blend were withdrawn on 2026-12-05 when that example was retired; its numbers are left out of every figure below. Each had 30 to 45 minutes, built one offline page, used invented sample data and tested itself. None was told about DERPYBase or about the checks. The checks were written down in [SCORING.md](SCORING.md) and pushed before any baseline was seen.

**How these were scored.** Every score here comes from **reading the code**. None comes from trying the action in the running app, although SCORING.md asks for that where possible. A check counts as 1 when the code refuses the bad action with a reason. It counts as half when the app warns but still lets the action through, or covers only part of the rule. It counts as 0 when the rule isn't modelled. Each baseline passes its own Playwright tests (`test.js` in its folder).

**The bias in these checks.** The checks were taken from our own row packs, so the packs pass all eight by construction. That doesn't show the packs are better apps. It shows whether a plain prompt, with nothing asked of it beyond "make an app like X", happens to enforce the same rules.

## Scores

| App | Plain-prompt build | Score | Row pack |
|---|---|---|---|
| Finance close | [891 lines](finance-close-plain-prompt/index.html) | **5 / 8** | 52 lines of CSV, 8 / 8 by construction |
| Data catalog | [1,415 lines](data-catalog-plain-prompt/index.html) | **3.5 / 8** | 43 lines of CSV, 8 / 8 by construction |

### Finance close: 5 / 8

| # | Check | Score | What the code does |
|---|---|---|---|
| 1 | Preparer can't review | 1 | The approve button is disabled for the preparer, with "Segregation of duties: preparer cannot approve" (line 573). |
| 2 | Approver is a third person | 0 | It has a preparer and a reviewer only. No separate approver role. |
| 3 | Journal drafter can't post | 1 | It's blocked in the UI and in `jeAct` (lines 782 and 834). |
| 4 | Can't prepare when it doesn't tie | 1 | Submit is disabled while unexplained variance is over the risk threshold (lines 340 and 571). |
| 5 | No skipped steps | 1 | Buttons follow Not started, In progress, Prepared, Approved, and only the controller can reopen. |
| 6 | Unknown account type refused | 0 | Account type isn't checked against a list. |
| 7 | Restated balance kept beside the signed one | ½ | Editing is locked after approval. Reopening clears the approval, and the history line records "old -> new". There's no view of what was believed at sign-off. |
| 8 | Every value shows source and time | ½ | It keeps an event log per reconciliation and journal, but not a source for each value. |

Not scored but worth noting: a close *task* whose approver is also its owner completes itself without anyone else (line 499).

### Data catalog: 3.5 / 8

| # | Check | Score | What the code does |
|---|---|---|---|
| 1 | Certification needs owner, description and sensitivity | ½ | It warns about missing items, an admin can override, and sensitivity isn't among them. |
| 2 | No skipped steps | 0 | Status can be set directly. |
| 3 | Unknown sensitivity refused | ½ | It's a fixed dropdown in the UI (line 178). Nothing checks imported or seeded values. |
| 4 | Two scanners disagreeing are held | 0 | Not modelled. The last value wins. |
| 5 | AI descriptions stay proposed | 0 | It suggests PII tags, but nothing marks a description as proposed versus approved. |
| 6 | Lineage and glossary navigable | 1 | It has a lineage graph at table and column level, and term links. |
| 7 | Report impact visible | 1 | Impact analysis highlights downstream reports. |
| 8 | Source, time and as-of view | ½ | It keeps a history of changes, without before and after values for each field and with no as-of view. |

## What this shows

- **Plain prompts do build domain rules.** The model knows these domains. The finance-close build enforced segregation of duties and kept a journal's drafter from posting it without being asked.
- **They consistently miss what the store gives for free.** Neither build held a conflict between two sources. Neither kept a source for each value, could replay an earlier moment, or kept a restated value beside the one that was signed. Unknown codes were blocked in a dropdown at most, never held at the door. Those are exactly the guarantees that come from the [kernel](../../../kernel/README.md), not from any one pack.
- **The plain prompts built far more app.** They have a transaction matching engine, a lineage graph, data-quality trends, comments and dashboards. The row packs have none of those.
- **Their rules are code, while the packs' rules are rows.** Each rule above is buried in 900 to 1,400 lines of page code. In a pack, the same rule is a line of `rules.csv` that a reviewer can read, diff and change without touching the app.

## Verdict

Neither category is a "real target" on rows alone. (The blend test below then made finance close one, as a blend.) The plain prompt builds the better app to use. The rows get disproportionately far on one thing, and it's the same thing in every category: the guarantees underneath (holds, provenance, two clocks, replay) arrive with the first CSV line, and no plain build has them.

So the target is **BLEND**. Put the row store under or beside these apps for the tier 1 guarantees, and keep rich, purpose-built screens on top as tier 2. The next experiment to run: give a fresh agent the rowapp engine plus "make an app like BlackLine" with the same budget, and see whether it gets both the plain prompt's features and the store's guarantees.

## The blend test: the row engine plus "make an app like BlackLine"

Will agreed this was the right next step. Another fresh-context agent got the same prompt and the same 30 to 45 minute budget, plus the rowapp engine, the kernel and the finance-close pack to build on. It was told to keep business rules in rows where the engine could express them, to keep the store's guarantees working, and not to look at these baselines. The result is in [`../blend/finance-close/`](../blend/finance-close/). It took about 17 minutes, and its own Playwright test passes 72 of 72, including browser and Python agreeing on all 509 computed values.

| | Plain prompt | Blend |
|---|---|---|
| Rules enforced, of 8 | 5 | **8**. Each is checked in its test: the third-person approver, the creator who can't post, unknown codes held, and the signed-off bank balance shown as of sign-off. |
| App code | 891 lines (85 KB) | 435 lines (55 KB), plus 141 lines of CSV and about 150 lines of engine changes |
| Features | Matching, close tasks, journals, comments, attachments | Matching (auto and manual), close checklist with dependencies and period lock, journals with approval limits, flux analysis, dashboard, saved views, comments, bot suggestions kept proposed, and a writable store in the page |
| Guarantees | None of the store's | Source and learned time on every value, conflicts and unknown codes held with reasons, per-field history, and an "as of" view |

The bias is bigger here: this agent saw the finance-close pack, which is where the checks came from. So 8 of 8 shows that the guarantees survived a feature-rich build, not that an agent found the rules on its own. The feature comparison isn't biased that way, and the blend matched or beat the plain build there too, in about half the app code.

**Verdict: on finance close, the blend got disproportionately far.** It got the plain prompt's features and the store's guarantees in one pass, in less time. That makes finance close a real target, as a blend.

The engine changes it needed are now the engine's to-do list, listed in [`../blend/finance-close/CHANGES.txt`](../blend/finance-close/CHANGES.txt):
- rules that can see computed fields and same-batch links
- guard rules that must all hold, each with its own message
- rules for a record's first value
- tunables (`param()`) and the acting person (`me()`)
- a writable store in the page. Today it's a JavaScript port of `admit()`, so parity rests on tests.

It also listed problems not yet fixed:
- held rows from the same batch leak into the after state
- holds can't be released from the page
- approving a proposed value is faked by re-entering it

## Blend test on the data catalog, with the bias removed

Another fresh-context agent got the plain prompt ("an app like Collibra"), the same budget, and the engine, using the finance-close blend as a template from a different domain. This time it was **not allowed to read our data-catalog pack, the baselines or these checks**. It chose every domain rule itself. So its score isn't biased the way the finance-close blend's was. The score below comes from reading its `rules.csv`, `dictionary.csv` and tests, done by the same session that wrote the checks.

| App | Plain prompt | Blend | Blend app code | Blend tests |
|---|---|---|---|---|
| Data catalog | 3.5 of 8, 1,415 lines | **8 of 8** | 490 lines (58 KB app.js), 147 lines of CSV | 88 of 88 |

**Data catalog.** Each of the 8 checks is likewise a rule or a property of the store:
- certifying needs an owner, a description, a steward and a classification;
- there is no path from Candidate to Certified;
- the unknown class "Secret" is held as `HOLD-UNKNOWN-CODE`;
- two scanners disagreeing on a column type are held as `HOLD-CONFLICT`;
- AI drafts stay proposed, and a rule refuses certification while one is unaccepted;
- it has a lineage explorer and glossary links;
- it has an impact list;
- it has value history and the as-of slider.

It also added rules the plain build didn't have: PII can't be Public, a certifier can't be the data owner, a deprecated asset needs a replacement if anything still reads from it, and nobody can grant their own access request.

**Features.** The blend is at least as rich as its plain build: search, a lineage explorer, glossary, stewardship inbox, data quality and access requests. It did it in about a third of the plain build's app code (490 lines against 1,415), and the domain's rules are rows anyone can read.

**Verdict: both rules-heavy categories get disproportionately far as blends.** Finance close and the data catalog are real targets on Will's test, built as the row store underneath and rich screens on top. Plain prompts alone don't get there, and rows alone don't either.

**What the engine still needs**, from the round-one blend builds' notes:
- a datetime type in the kernel;
- judging each batch at its own learned time rather than at build time;
- `before(attr)` for the value before the change;
- `proposed(attr)` so rules can see approval state;
- `count_out()` for graph-shaped domains;
- a way to retire a link;
- per-kind status fields;
- one meaning for `(new)` in Python and the page;
- automatic ordering of computed fields that depend on each other;
- a shared "resolve a hold and re-submit" in the page.

Each blend keeps its own engine copy in its folder, so you can see what it changed.
