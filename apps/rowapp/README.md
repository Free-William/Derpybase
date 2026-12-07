# rowapp: apps made of rows (first passes)

**Status: a draft experiment, 3 December 2026.** One generic engine plus six apps, each defined by about 50 lines of CSV. Every app uses invented sample data. Nothing here has had real users, more than one person editing at once, or production volume. A fresh-context engine review found eight problems, including a way past the transition gate and a script-injection hole. All eight are fixed and each now has a test (see below). Plain-prompt baselines now exist for Jira and for two rules-heavy categories; see [baseline/RESULTS.md](baseline/RESULTS.md). A third category's baseline and blend were withdrawn on 2026-12-05 when that example was retired.

**The question.** Will asked which apps would mostly stop needing code if you built them on the DERPYBase architecture. The test he set: give each category a quick first pass. If that pass gets disproportionately far compared with a plain "make an app like this" prompt, the category becomes a real target.

## What's here

| Part | Size | What it does |
|---|---|---|
| [`rowapp.py`](rowapp.py) | 509 lines | Builds an app from a pack folder. It stages every batch through the [reference kernel](../../kernel/README.md), which provides one door, the dictionary as the gate, holds, replace-and-archive and two clocks. It adds one gate of its own: a state change must match a row in `rules.csv`, and that row's `requires` must hold, or the change is held as `HOLD-TRANSITION`. Rules see the record as it would be after the change, including computed fields and links in the same batch. It then writes one self-contained page. |
| [`shell.html`](shell.html) | 589 lines | The one generic page every app uses. It has these view kinds: board, table, tree, timeline, bars, trend, flow, history, lanes, bubbles, tiles and doc. It also has a detail drawer showing each value's source, origin, approval and history, an as-of clock over recorded time with a replay button, a held queue and the gate receipts. "Propose a change" (or dragging a card) runs the same gate in the browser. **The app's own machinery is drawn from the same rows** ([doc 23](../../docs/23-drawn-from-rows.md)): *Rules, drawn* is rules.csv as a map, with a dot for each item in each state, each rule's width set by how many changes followed it, and held changes shown where they bounced; *Every change* is every recorded value as a mark by field and recorded time, coloured by source; *Fields* is the dictionary with each field's values, completeness, sources and rhythm as small charts; and an item's history is a strip of segments over recorded time. |
| [`test_rowapp.py`](test_rowapp.py) | 141 checks | Builds every pack. It recounts every change of a ruled field from the store rows and checks that the rules map draws each one once, on a rule, with every held change and every dot accounted for. It checks that each planted bad change is held for its own reason, and that nothing else is held. It checks that the browser and Python agree on every computed value (5,094 across six packs) and on 15 deliberately tricky expressions, and that the page's gate agrees with the kernel on types, blanks, domains and transitions. Adversarial packs show that a ruled change can't lean on a value the kernel holds, and that pack text can't inject script or stop the page. It also checks the rule features added from the blend test, in Python and in the page. It checks that each pack's synthetic depth reaches the gate with its sample, stays out of anyone's own rows, and can add fields or widen allowed values but never change a field's meaning. A page that won't run is a failure, never a skip. |
| `packs/<app>/` | about 50 lines of CSV each | `app.csv`, `dictionary.csv`, `rules.csv`, `computed.csv` and `views.csv`. That's the whole app. `make_sample.py` and `rows.csv` are invented sample data, not app code. |
| `packs/<app>/*.depth.csv` | 11 to 18 lines each | **Synthetic depth** for the sample (added 2026-12-05): the extra fields and views that go with the invented extra rows, so the sample is worth exploring. Kept apart from the app definition, like `make_sample.py` and `rows.csv`, and used only with the pack's own sample rows (see below). |

```
python apps/rowapp/rowapp.py apps/rowapp/packs/work-tracking   # writes packs/work-tracking/out/app.html
python apps/rowapp/test_rowapp.py                               # all packs; browser checks need node + Playwright
```

## Synthetic depth in the samples

The first samples had only a few fields and a dozen or so records each: enough to show a rule holding, not enough to group, filter or compare. On 2026-12-05 each sample got a synthetic layer. It's **invented and plausible, not accurate**, and each app's subtitle says so.

| Pack | Store rows before → after | Added records | Added fields |
|---|---|---|---|
| crm | 973 → 5,157 | 5 reps, 44 accounts, 99 contacts, 80 deals, 137 activities | employees, annual revenue, tier, lead source, product, competitor, contact role, call length |
| finance-close | 340 → 2,599 | 2 more companies, 26 accounts, 98 reconciliations (the September and October closes already signed off), 5 people | company, risk, team |
| data-catalog | 516 → 3,364 | 4 domains, 32 datasets in raw, staging, core and mart layers, 156 columns, 11 terms, 16 reports | layer, row count, quality score, null share, report views (and 3 more source systems) |
| work-tracking | 795 → 1,999 | a second team (Beacon) with 6 people, 3 sprints and 4 epics; a fifth epic for Lantern; a finished October sprint for Lantern too; 39 issues in all | team, customer impact, hours logged |
| service-desk | 1,716 → 4,386 | 6 second-line agents in 3 teams, 6 services, 106 tickets (77 before) | site, requester department, users affected, satisfaction score |
| equipment-loans | 1,038 → 3,261 | 36 items, 60 borrowers, 66 loans (38 before) | item location, purchase date, loan purpose |

How it's kept honest:
- Each `make_sample.py` appends the layer after the original rows with its own seed. Every original row is unchanged, so every planted bad change is still there and still held for its own reason, and nothing else is held: every synthetic move follows `rules.csv`.
- The app definitions are **byte for byte the ones measured** above and in [baseline/RESULTS.md](baseline/RESULTS.md). The new fields and views live in `*.depth.csv` beside them. A depth view with an existing id replaces that view (so a table can show the new columns), and a depth dictionary may only add fields or widen a field's allowed values. Anything else stops the build.
- Depth is used only with the pack's own sample rows. Point the engine at your own rows and you get the app definition without it.
- One engine fix came out of it: number columns now sort as numbers (with a dozen deals, string order had happened to look right).

## The six passes

| Pack | Stands in for | App definition | What its rules enforce (all held in the sample data) |
|---|---|---|---|
| [work-tracking](packs/work-tracking) | Jira | 57 lines | The workflow order. Starting work needs an assignee. Review needs a reviewer who isn't the assignee. Done needs a resolved date. Priority must be in its domain. |
| [crm](packs/crm) | Salesforce | 55 lines | A proposal needs a sized deal. A lost deal needs a reason and a won deal a close date. When two sources disagree about one email in the same load, it's held. Days in stage come from the store's own clock (`since(stage)`), with no extra field. |
| [service-desk](packs/service-desk) | ServiceNow | 46 lines | The SLA policy is rows, so its tightening on 16 November replays on the clock. Resolving needs a resolution. A closed ticket can't be silently reopened. Two sources assigning one ticket are held. |
| [finance-close](packs/finance-close) | BlackLine | 52 lines | Segregation of duties: the preparer can't review, the approver must be a third person, and whoever drafts a journal can't post it. Balances must tie or the difference must be explained. A late bank statement restates a balance after sign-off, and the clock shows both versions. |
| [equipment-loans](packs/equipment-loans) | Equipment and asset lending desks | 51 lines | An approval records who and when, and an item worth over 1,000 needs a desk lead. A check-out needs a due date, and a return needs the item's condition. A reminder bot's suggested due dates stay *proposed* and never decide. Loans past their due date show as late. |
| [data-catalog](packs/data-catalog) | Collibra, Alation | 43 lines | Certification needs an owner, a description and a sensitivity class. Lineage and glossary come from link rows. AI-drafted column descriptions stay proposed. Two scanners disagreeing about a column type are held. |

**The fresh review** (an agent with no other context) found and reproduced these, now fixed and tested:
- A ruled change could rely on a value the kernel then held. For example, a deal closed as lost while its reason was held for being outside the domain. The transition gate now predicts the kernel's holds and holds the rest of that source's change with them.
- A views.csv value could inject script into the page, and a data value such as `<!--<script>` could stop the page from running. All of `<` is now escaped in the embedded store.
- The browser and Python disagreed on chained comparisons, number parsing, impossible dates and number formatting. The browser's gate also disagreed with the kernel's type checks. Both now follow the kernel.
- The tests reported a broken page as a skip. That's now a failure.

**Rule features added from the blend test** (see [blend/finance-close](blend/finance-close/)):
- A `mode` column in `rules.csv`. A blank `mode` means the row is a path, and any matching path will do, as before. `guard` means the row must also hold, and it gives its own message.
- `(new)` in the `from` column says which values a new record may start with. Without any `(new)` rows, first values are not checked, as before.
- `param('name')` reads a tunable from `app.csv`, so thresholds stay out of rules. `abs(x)` takes an absolute value. `me()` returns the acting person, which is blank in a build.
- In Python, `requires` sees computed fields and links staged in the same batch.

Known limits:
- In the browser's gate, `since()` and computed fields use the state before the proposed change.
- The shared page still can't write. The blend apps carry their own writable in-page gate (`engine/rowcore.js`, a JavaScript port of `admit()`), and only tests keep it in step with Python.
- Rows that the transition gate holds in a batch can still leak into the after state that other rows in the same batch are judged on.

**Building the passes found three real design questions** (all fixed in the engine or noted):
- One batch is one recorded moment. A ticket opened and assigned in the same load is held as a conflict, so arrivals and updates need separate batches.
- A held change should hold the rest of *that source's* change to the entity, not other sources' rows.
- Python rounds halves to even and browsers round them up. The parity test caught it.

## Against the plain-prompt baseline (work tracking)

A fresh-context agent (the same model family) got only "Make an app like Jira", with a 30 to 45 minute budget. Its result is in [`baseline/jira-plain-prompt/`](baseline/jira-plain-prompt/index.html): one HTML file of 1,332 lines (127 KB), passing its own 44 Playwright checks.

| | Plain prompt | rowapp work-tracking pack |
|---|---|---|
| Size of the app | 1,332 lines of app code | 57 lines of CSV, on a 1,019-line engine shared by all six apps (plus the 567-line kernel), so about 1,650 lines for the first app and about 50 more for each one after. Sizes on this page are non-blank lines |
| Jira look and feel | **Much richer:** JQL-style search, sprint lifecycle with velocity, comments, sub-tasks, timeline drag, bulk edit, undo, keyboard shortcuts, saved in the browser | Board, tables, epics tree, due-date timeline, burndown, workload. No comments, search language, sprint lifecycle or undo |
| Workflow rules | None: "any status can move to any other" (its own report) | Enforced from `rules.csv`, with reasons; bad changes are held, not lost |
| Who said what, and when | A field history log | Every value carries source, origin and approval; the page time-travels to any recorded moment |
| AI-suggested values | Not modelled | Stay *proposed* until approved |
| The next app | Start again | About 50 more lines of CSV; five more were built the same way |

**Verdict, honestly:** for Jira on its own, the first pass did **not** get disproportionately far. The plain prompt built a much better Jira to look at and click through. Where the row pass gets disproportionately far is somewhere else: rules, audit and time travel come free, and each extra app costs a pack instead of a rewrite.

## Against the rules-heavy baselines (finance close, data catalog)

The same test was then run where the rules are the product. The checks were written down before any baseline was seen ([baseline/SCORING.md](baseline/SCORING.md)), and the full scoring is in [baseline/RESULTS.md](baseline/RESULTS.md). The scores came from reading the code.

| App | Plain prompt | Rules enforced (of 8) | Row pack |
|---|---|---|---|
| Finance close ("like BlackLine") | 891 lines | 5 | 52 lines of CSV |
| Data catalog ("like Collibra") | 1,415 lines | 3.5 | 43 lines of CSV |

The checks come from our own packs, so the packs pass all eight by construction. Read the scores as "what a plain prompt enforces unasked".

The plain prompts **do** build domain rules, such as segregation of duties and a journal drafter who can't post, because the model knows the domains. What none of them has is the store's guarantees. None holds a conflict between two sources, keeps a source for each value, replays an earlier moment, keeps a restated value beside the signed one, or holds an unknown code at the door. They also built far more app than the packs: a matching engine, a lineage graph and data-quality trends.

**So no category is a real target on rows alone. The target is BLEND:** the row store under or beside the app gives the tier 1 guarantees, and rich, purpose-built screens on top are tier 2. **The blend test then ran** ([blend/finance-close](blend/finance-close/), scored in [baseline/RESULTS.md](baseline/RESULTS.md)). A fresh agent with the rowapp engine and the prompt "make an app like BlackLine" took about 17 minutes. Its build enforced all 8 rules, against 5 for the plain build. It also matched or beat the plain build on features in about half the app code (435 lines against 891), and kept every store guarantee. It had seen the pack the checks came from. **Finance close is a real target, as a blend.**

The blend test was then repeated on the data catalog ([blend/data-catalog](blend/data-catalog/)). The builder was barred from our packs and the checks, so it chose the rules itself. It enforced 8 of 8, against 3.5 for the plain build, with at least as many features in about a third of the app code (490 lines against 1,415). **Both rules-heavy categories are real targets, as blends.** The engine work the blends surfaced is listed in [baseline/RESULTS.md](baseline/RESULTS.md); the first round of it (guards, `(new)` rules, `param()`, rules that see computed fields) is already in the shared engine.

**Added with the [dossier module](../../modules/dossier/README.md):** five more view kinds (`flow`, a Sankey read from an attribute's history; `history`; `lanes`; `bubbles`; `doc`, documents written from approved rows by an optional `docs.csv`), a history strip (`~attr`) and meter (`%field`) for any card or table column, an empty state with a first step for every view (`extra` `empty=...`), new items and links from the page, `count_out` and `month`, and a way for a host page to save what the page's gate passed. Proposed links no longer count in any pack, and a rule's `today()` now means the day of its batch.

**What the engine needs to close the gap with the baseline:** comments as rows, a search language over rows (the expression language is most of one already), saved filters, a writable store behind the page (today the page can only hand you CSV rows to paste into a new batch), and the polish of a dedicated UI. Those are engine work, done once for every pack.

**Added with the [Report Workshop](../../modules/workshop/README.md):** a `tiles` view kind, which lays entities out by a slot field (left, top, width, height as fractions) and draws each one's value as bars, a number, a table or chips by its mark field; an entity with no value shows the field named by `held=` instead. Values read `label | number; label | number`. The page's parser also no longer mistakes a quoted bracket or comma for punctuation.
