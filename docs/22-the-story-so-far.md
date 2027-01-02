# The story so far

A record of how DERPYBase was built and checked from 18 October 2026 to 1 January 2027: what was made, the number each claim rests on, how that number was produced, and the command that produces it again. The illustrated summary is in [pages/proof.md](../pages/proof.md) and [images/story-so-far.gif](images/story-so-far.gif).

| Field | Value |
|---|---|
| Subject | DERPYBase, a Universal Data Curation System |
| Thesis | Things made of data are mostly rows. Rules, history, audit and the replay of any past moment come with the store; the code that is left is mostly screens, and the rows feed those too. |
| First targets | Work the founder, Will, has done by hand for years: BI and Tableau, pipelines and semantic layers, healthcare claims and PMPM, finance close |
| Period | 18 Oct 2026 to 2 Jan 2027, 01:40; times are UTC |
| Figures measured at | `master` at 0392df83 on 2 Jan 2027, unless a row says otherwise |
| Line counts | Non-blank source lines, tests excluded, per [`tools/code-size/count.py`](../tools/code-size/count.py); each figure with its scope and commit is in [`tools/code-size/results.csv`](../tools/code-size/results.csv) |
| Deliberate breaks | A mutation runner plants one bug at a time; a break counts as caught only if the suite fails on it, and a runner refuses to judge while the unmutated suite fails |
| Pull request numbers | Up to 1,341 they follow the numbering used before 28 Dec 2026; numbering restarted at 1 on that date |
| What is left out | A number appears only if a check produced it; known gaps are listed under [Limits and open gaps](#limits-and-open-gaps) |

## How a claim gets checked

```mermaid
flowchart LR
  A[Build on a branch] --> B[Deliberate breaks: the suite must fail on each]
  B --> C[Fresh review, usually by another model family]
  C --> D[Open in the real tool: Tableau or Power BI Desktop, Postgres]
  D --> E[Merge to master]
  E --> F[This record re-runs the changed suites on master]
  F -->|a break survives| G[Failing test first, then the fix]
  G --> E
```

## Check it yourself

Each row gives a command run from the repository root at 0392df83 and the output it printed there. Runners that touch Postgres need `DERPY_PG_URL` set to a scratch database.

| Claim | Value | Command | Expected output |
|---|---|---|---|
| Reference kernel catches every planted break | 171 of 171 | `cd kernel && python3 mutations.py` | `171 mutations (162 in code, 9 in rows), 171 killed, 0 problems` |
| Rights catches every planted break | 117 of 117 | `python3 modules/rights/mutate.py` | `117 of 117 mutants caught; 5 error` (an `ERROR` counts as caught) |
| Process log | 121 of 121 | `python3 modules/process-log/mutate.py` | `121 of 121 mutants caught; 10 error`; takes about 30 minutes |
| Data in and out | 212 of 212 | `DERPY_PG_URL=... python3 modules/data-io/mutate.py` (needs duckdb, pyarrow, openpyxl, singer-sdk, `dlt[postgres]`) | `212 of 212 mutants caught; 27 error` (an `ERROR` counts as caught) |
| Property rows and review pre-pass suites pass | 16 and 28 tests | `python3 tools/property-rows/test_properties.py`; `python3 tools/review-prepass/test_prepass.py` | `OK` from each |
| Reference kernel size | 1,557 lines | `grep -cv '^\s*$' kernel/derpybase_mini.py` | `1557` |
| Row-app engine size | 1,061 lines | `grep -cv '^\s*$' apps/rowapp/rowapp.py apps/rowapp/shell.html` | `499` and `562` |
| Semantic layer engine size | 6,301 lines | `grep -cv '^\s*$' kernel/semantic_layer.py` | `6301` |
| Six row apps, all together | 2,922 lines | engine 1,061 + kernel 1,557 + the six packs (57, 55, 52, 51, 46, 43; sample data excluded) | per-pack scope in `results.csv` |
| Challenge targets and who built them | 97 targets, 90 by Claude alone | `python3 -c "import csv,collections;R=list(csv.DictReader(open('evidence/challenges/CHALLENGES.csv')));print(len(R),collections.Counter(r['built_by'] for r in R)['claude'])"` | `97 90` |
| Published bundles match their sources | every file | `sha256sum -c PUBLISHED-FILES.sha256 --quiet` | no output, exit 0 |
| Pages and gallery are current | every page | `python3 pages/build.py --check`; `python3 docs/gallery/build_gallery.py --check` | exit 0; `gallery: 93 features, all present and up to date` |
| No private terms in tracked files | 0 hits | `DERPY_PRIVATE_SCREEN=<private csv> python3 tools/private-screen/screen.py` | `private screen: 11 rules, 0 hits` (the term list is kept off the repository) |

Open-source comparison figures (Plane, Twenty, ERPNext, DataHub, Superset, Metabase, Cube, Meltano) were counted with the same `count.py` on the pinned commits listed in `results.csv`.

## How the team works together

One person and several model families: Claude, OpenAI's Codex and ChatGPT, Google's Gemini through Antigravity, and small local models on two computers. The person, Will, directs, decides and approves; the records below show his part by kind, each with the file it comes from.

### The human's part

The human's part is targeted intervention. Where the models are doing fine, he stays out; where they would not reach a technique on their own, he steps in and teaches it, and the team builds it out, tests it and breaks it. Finding where to step in is the skill. The interventions on record:

| Date | Technique brought in | What changed after | What it unlocked | Record |
|---|---|---|---|---|
| 25 Oct to 29 Nov | Rules as data in one store, then "own everything between the funnels": a tall table at each end and a small engine generating every view in between | the ETL became a chain of generated views over one tall table, with a reference kernel of about 500 lines (26 Nov) | the semantic layer built the same way; six row apps of about 50 lines of CSV each | [spec merge 5, section 0](../spec/DERPYbase-spec-draft-0.1-merge-5.md); history items KI-017 and KI-074 in [`ideas.csv`](../modules/history/views/ideas.csv) |
| 29 Nov | Where the middle isn't owned, supplement the existing pipeline instead of replacing it | the blend tier: work beside the tools people already run | T1 and T1b on Tableau, data in and out, the dbt side (PR 206) | spec merge 5, section 0 |
| 5 Dec | Look at the whole screen, not one module at a time | the usability floor (U5), measured against Tableau and Power BI | 43 of 43 floor tasks at launch on 6 Dec (PR 108); the floor has 51 tasks since challenge C22 on 22 Dec ([`parity_floor.csv`](../testing/usability/parity_floor.csv)) | process log row 6; PR 96 |
| 13 Dec | Tell a reader the bugs are there, then have another family reproduce each claim | hostile readers with cross-family reproduction (P37) | 26 claims, every assessed one reproduced by another family; 3 were already fixed in PR 271 by the time they were checked | process log row 29; [`evidence/hostile-2026-12-13/`](../evidence/hostile-2026-12-13/) |
| 18 Dec | Binary and index forms from the Derpish work: a limited list read together as bit flags in one integer, still transposable and explainable | packed planes (yes, known, held, approved) as a view over tall rows that stay the truth | 0 wrong answers on 400,000 members in every exact form; 13.7 MB packed against 479 MB tall in SQLite; exact in Tableau and Power BI Desktop up to 62 bits (PR 541) | [`modules/bitflags/README.md`](../modules/bitflags/README.md) |
| 25 Dec | Never code alone: logic used as code also kept as rows, checked equal | Derpish beside the Python, and process documents reproducible from rows | standard D5 met in CI: rule claims in code comments backed by rows (PR 1331) | process log row 60 |

The other half is checking that nothing got stuffed in the closet: work that made sense from an agent's side and was plainly not what was wanted. People do the same all the time, so it is treated as a normal part of working together. Most catches end in a rule or a check rather than a one-off correction. Of the 5 recorded picks made after an agent had already chosen, 3 went another way ([`log.csv`](../modules/forks/rows/log.csv): `sankey-at-launch`, `beat-toy-name`, `tongue-name`). The [forks report](../modules/forks/views/report.md) counts 6 and 4, because on `tongue-most-derpish` the person's own first pick was logged as `chose` 16 seconds before `human_pick`.

| Date | What an agent did | Why it made sense from that side | What was wanted | What came out of it | Record |
|---|---|---|---|---|---|
| 5 Dec | readied the time-layered Sankey for the launch | it was built, and the recorded choice was to ship | pull it for now and retry toward a better version | a saved option with the condition for reviving it | fork `sankey-at-launch` |
| 5 Dec | called Studio's Build tab done | 1,502 checks and every review passed, each judging one module from screenshots | parity with Tableau and Power BI on a real screen | the usability floor (U5) | process log row 6; PR 96 |
| 7 Dec | named the music studio Rowdy Loft | it was the agent's pick among the recorded options | Groovy, with no Loft | renamed (a later Groovy part is named `loft`) | fork `beat-toy-name` |
| before 12 Dec | two BI mutation runners reported every break caught | they counted planted breaks, not whether the suite itself ran | a count that means something | a runner refuses to judge until the unmutated suite passes, and a skipped test is never a pass (PRs 112, 114) | [The mistakes we kept](#the-mistakes-we-kept) |
| 12 Dec | wrote the rule as "don't make our human a barrier" | it said: route to agents whatever agents can do | a blind reader took it as a posture of autonomy; the meaning was to use the human's judgment where it counts | reworded, meaning unchanged (U2) | process log row 26 |
| 13 and 15 Dec | named the plain-English language Tongue | short and literal; the agent's pick among the recorded options | on 13 Dec Common Tongue, since plain "Tongue" invites the wrong jokes; on 15 Dec Derpish, to avoid confusion with the assistant Derpy | renamed twice | fork `tongue-name` |
| 22 Dec | left clones, pulled models, outputs and crash dumps on a box until its disk filled | no rule yet said to remove them | clean up what you create | agents delete what they made, one receipt row per delete, with caps per box (P63) | process log row 56 |
| 22 Dec | gave credential steps as commands | commands are the usual way to give exact steps | no command that carries an email or password; clicks in Windows or app dialogs instead | P64 | process log row 57 |

His other contributions, by kind:

| Kind of contribution | What it looks like | Record |
|---|---|---|
| Standing rules | at least 42 of the 60 numbered process changes name him as their source; some early ones cite a Habitat post or PR instead | [`changes.csv`](../modules/process-log/rows/changes.csv), column `source` |
| Everything as data | rules, behaviour and configuration kept as rows; code only where rows can't do it, and never as the only copy | process log rows 8 and 60 |
| Break it on purpose | every suite must fail on planted bugs before it counts; hostile readers are told bugs exist and sent to find them | [Fast, and tight](#fast-and-tight); process log row 29 |
| Picks on recorded decisions | 10 picks by a person; 6 of them came after an agent had already chosen, and 4 of those 6 differed from the agent's choice | [`modules/forks/views/report.md`](../modules/forks/views/report.md) |
| The go on anything that can't be undone | merges wait on his go; for irreversible steps only his signed pick counts | [`EVIDENCE.md`](../EVIDENCE.md) limits; fork `forks-pick-trust` in the report above |
| Where to aim | first targets are fields he has worked in by hand | the header table |
| Keeping himself out of the way | anything another agent or tool can do goes there; what reaches him is judgment | process log rows 3 and 26 |

### How the models are directed

| Mechanism | What it does | Count on record |
|---|---|---|
| Decision forks | each decision keeps the options weighed, how far each was tried, and the ones saved for later | 132 decisions, 447 options, 268 of them explored, 3.39 per decision ([report](../modules/forks/views/report.md)) |
| Cross-family review that feeds, never gates (P34) | other families review and fix; their findings land as fixes, not waits ([bounty rules](../evidence/process/BOUNTIES.md)) | 208 of 607 merged pull requests came from Codex and Antigravity branches, counted on 24 Dec at ad6b9482 ([`EVIDENCE.md`](../EVIDENCE.md)) |
| Challenge rounds (P35) | another family tries to beat a merged piece on its own branch, with a sealed expectation first | 97 targets by 27 Dec, 90 of them Claude's work alone and 3 more joint; 33 have a result (21 merged, 10 result posted, 2 final), 13 are in a round and 51 open ([`CHALLENGES.csv`](../evidence/challenges/CHALLENGES.csv)) |
| Hostile readers with a second family (P37) | a reader is told there are bugs; every claim goes to a different family to reproduce | 26 claims (14 Claude, 8 Gemini, 4 OpenAI), every assessed claim reproduced ([`evidence/hostile-2026-12-13/`](../evidence/hostile-2026-12-13/)) |
| Cross-family stress tests (B35) | box agents hunt edge cases in Derpish programs with exhaustive probes on Python and SQLite, rulings go on the bus, the author writes a tests-first fix, and another family re-reviews | 28 merged on 26 and 27 Dec alone (commit subjects starting B35) |
| A numbered process log | every agent catches up from the last number it read | 60 changes ([`changes.csv`](../modules/process-log/rows/changes.csv)) |
| Settle repeated AI work (P65) | the third time an AI does the same shape of task, it becomes rows where it can | 44 tasks settled: 14 as rows, 26 as a deterministic core with AI at one edge, 4 stay AI; 18 candidate wins, W01 to W18 ([`LEDGER.md`](../modules/determinism/LEDGER.md), [`wins.csv`](../modules/determinism/rows/wins.csv)) |
| Spine plus consult (P52) | agents carry a short spine and pull the rules their task needs | matched carrying every rule on quality, reading about a third of the text ([findings](../modules/process-log/findings/2026-12-18-consult-ab.md)) |

### What has worked

| Practice | Evidence |
|---|---|
| Re-running the break suites on `master` for this record | found real misses four times: two switchboard breaks (PR 308, `modules/switchboard/`), a spring step in the engine room (PR 894, `test_engines.js` under `semantic-layer/ux/`), a dlt regression (from PR 992, fixed in PR 1057, `modules/data-io/`), and two tool suites that broke when modules began reading rows (PR 1228, `tools/property-rows/`, `tools/review-prepass/`) |
| Opening the files in the real tools | Tableau Desktop refused files that passed every schema check, and both plugin manifests; each fix is listed under [The mistakes we kept](#the-mistakes-we-kept) |
| A second family reproducing hostile claims | the 14 Claude claims of 13 December reached three readers from other families; two left some unassessed, and the third reproduced all fourteen ([`evidence/hostile-2026-12-13/`](../evidence/hostile-2026-12-13/README.md)) |
| Blends over plain prompts where the rules are the product | [blind round 2](../apps/rowapp/blind2/RESULTS.md): blends held 3.25 of 6 domain rules and 3.9 of 4 guarantees, against 1.1 and 0.5 for plain prompts |
| Keeping alternatives from other families | the person's own pick on the Derpish register (22 Dec) changed the next day to Codex on BEAST's option, a gentle default with kid words as a switch (PR 973; fork `tongue-most-derpish`) |
| Audits of our own claims by another family | C88 checked 42 claims on the evidence page and found 11 contradictions, 8 overstated and 7 without a receipt; C87 found 7 false `READY` or `PASS` verdicts in determinism wins whose suites all passed ([`evidence/audits/`](../evidence/audits/README.md)) |
| Audits nobody asked for (P71) | in two days, unrequested audits by Codex and Antigravity led to seven pull requests of fixes, from nine sandbox guard bypasses to the switchboard, the installer and Tableau publishing (PR 103, 119, 120, 121, 123, 127, 134) |
| Turning repeated AI work into rows | 44 recurring tasks settled, 14 of them fully as rows ([`LEDGER.md`](../modules/determinism/LEDGER.md)) |

### What has not worked, or not yet

| Gap | Evidence |
|---|---|
| Checks that judged one piece at a time missed the whole screen | 1,502 Studio checks passed while basic usability fell short; the usability floor followed (PR 96) |
| A runner can report success while its own suite is broken | two BI mutation runners reported every mutation caught while their suites failed (PRs 112, 114) |
| Cross-family challenges lean one way | 90 of 97 challenge targets were Claude's work alone ([`CHALLENGES.csv`](../evidence/challenges/CHALLENGES.csv)) |
| Small models maintaining row-based builds | [round 4](../apps/rowapp/blind2/round4/RESULTS.md): Haiku, maintaining GRC, landed 12 tickets on the plain app but 6 to 9 on the builds that used DERPYBase |
| The code-size gap did not repeat blind | [round 2](../apps/rowapp/blind2/RESULTS.md)'s plain builders stopped early and wrote small apps, so the blends were larger |
| Nearly every reader and checker is an AI | the cold-start kit has run only with AI stand-ins (3 Dec); the outside-human runs H1 to H3 have not happened ([`testing/cold-start/results/`](../testing/cold-start/results/README.md)) |
| Hand-kept counts drift | documents disagreed on counts as the work moved; this record now pins each figure to a commit and a command. The process-chart audit (finding B05, PR 170) found a break total on the evidence page that sat in no row; rebuilding this record's total from one row per suite showed that its suite count had been one off, so the total now lives in [`evidence/breaks/`](../evidence/breaks/README.md) |

### Direction changes

Points where the course changed significantly, between our human and the model families working with and against each other. Each row is a numbered entry in the process log, [`modules/process-log/rows/changes.csv`](../modules/process-log/rows/changes.csv) (column `n`), which also names the source.

| Date | Course before | Course after | What moved it | Reasoning on record | Process log row |
|---|---|---|---|---|---|
| 4 Dec | Reach for a stronger model when work falls short | Improve the process first (U3) | our human's direction | today's models do this work well inside a process that makes them explore and check | 4 |
| 5 Dec | Each Studio module judged on its own, from screenshots; 1,502 checks passed | A usability floor measured against Tableau and Power BI, at 300+ fields, never from a screenshot (U5) | our human looking at the whole screen after launch | at 1280 by 800 a tenth of the chart was visible and there were no right-click menus | 6 |
| 6 Dec, 25 Dec | Code where convenient | Data first, code last (U6), then never code alone: logic used as code is also kept as rows, checked equal | our human's direction, sharpened after the curation-won walk | logic that exists only as code is opaque to every later fix and analysis | 8, 60 |
| 8 Dec | Trust a row's writer field (`by=will`) as the person's pick | A pick counts by the strength of its receipt; irreversible steps wait for a passkey signature (K7) | Codex on BEAST, reviewing the forks module | any agent can type `by=will`; the field is a claim, not proof | fork `forks-pick-trust` in the [report](../modules/forks/views/report.md) |
| 10 Dec | Speak from memory | Read live state first, label every claim observed, inferred or unverified, push back on confident wrong claims (P22 to P26) | a Gemini boot card and coordinator habits | a stale-memory claim about sleeping boxes was caught only by reading their status files; Gemini's failure-mode log adds half-finished multi-step work ([boot card v2](../evidence/process/2026-12-10-boot-card-v2-gemini.md)) | 10 to 14 |
| 12 and 13 Dec | Other families as reviewers who could hold a merge | Other families never gate; their findings land as fixes, and challenge rounds let them try to beat a bar on their own branch (P34, P35) | a blind reader who read "never a gate" as a weaker check | cross-family checking stays, as fixes instead of waits | 24, 25, 28 |
| 13 Dec | Review findings fixed as reported | Hostile blind readers; every claimed bug reproduced by a different family before any fix; non-reproducing claims kept as the false-alarm rate (P37) | our human, after the first hostile hunt | friendly checks pass what the builders chose to test, and a reader told bugs exist finds some, real or not; reproduction by another family keeps the real ones | 29 |
| 15 Dec | Public pages written to impress readers, AI readers included | Point readers at something to run or break; no claim wider than the code; never address AI readers directly (P43) | blind intro tests on two model tiers | as the rule's why records them (the reads themselves are not in the repository): in 34 blind reads on Opus and Fable the intro made no difference; claims wider than the code cost trust, and readers who ran the code found the parts that were undersold | 34; P43 in [`playbook.csv`](../modules/handover/rows/playbook.csv) |
| 18 Dec | Every agent carries every rule | An always-on spine; the rest consulted by situation, with named checkers run instead of remembered (P52) | our human's idea, tested in two blind A/B rounds (PR 487) | the spine plus a brief matched every rule on quality and read about a third of the text ([findings](../modules/process-log/findings/2026-12-18-consult-ab.md)) | 44 |
| 19 to 20 Dec | Carry the rules through the whole task | Gates at both ends carry little in between (P58); then a check after each step against the requirements already met (P59), with spot checks on unanimous answers | our human, after the gate trials | Codex on DERPY found 28 misses that all four of its variants shared, so a vote can't catch them ([findings](../modules/process-log/findings/work-then-check/README.md), gates G20 to G23) | 51, 52 |
| 21 Dec | Claude threads take the first runs | Codex and Antigravity take the first stab; Claude maps, measures and synthesizes (P61) | weekly usage budget | Claude's weekly budget is the scarcest; the box agents have room and are strong at first runs | 54 |
| 23 Dec | Recurring AI jobs redone each time | The third time an AI does the same shape of task, it is settled as rows where it can be (P65) | our human, during the determinism study | 44 tasks settled, 14 fully as rows; 18 candidate wins (W01 to W18) | 58 |
| 28 Dec | Our own engines and SQLite or JSON workarounds for database work | DuckDB by default, Parquet as the open format, other databases through adapters; our own code only for the guarantees (holds, two clocks, receipts) or a measured gap (P68) | our human's direction | work on things the switch-over will solve, such as SQLite and JSON window workarounds, is time lost | 61 |
| 29 Dec | Audits run when someone asks for one | Any agent may run an unrequested audit, break-it round or cold read whenever it has capacity: sealed first, read-only, every finding reproduced (P71) | our human, after an unrequested sandbox audit by Antigravity found nine guard bypasses | fixes still need a failing test, a cross-family review and our human's go; probes touch local copies, never live public services | 62 |
| 29 Dec | Communities bound to models: rosters and a speaker model per community | Six archetypes, each a self pool any model can wear; the model is metadata on the pool's rows; major tasks run as a chain in which no turn deletes (P60, P72) | our human's direction; a first friction trial in which the archetype cards together caught all 4 of 8 planted issues that the default reviewer missed (one model, one run) | models change while a pool persists, and binding left people without a big box with less ([`modules/archetypes`](../modules/archetypes/README.md)) | 65, 66 |
| 30 Dec | A stopped or stalled run retried, reworded or handed to another agent | Park it as is and tell our human at once what stopped and why; any decline or pause says exactly what the agent saw; a suspected hole goes on the bus at once (P56) | our human's direction | our human, not an agent, decides whether another agent tries | 67, 69 |
| 31 Dec | Each pull request carried the regenerated bundle files | A workflow regenerates them on `master` after each merge; pull requests leave them alone (P75) | two pull requests that went green and then conflicted again several times in one day | every pull request that carried the bundles conflicted as soon as `master` moved ([PR 237](https://github.com/Free-William/Derpybase/pull/237)) | 70 |

## Three tiers of "made of data"

| Tier | What it means | The evidence so far |
|---|---|---|
| Almost all rows | The app is a pack of rows on a shared engine. Rules, history, audit and time travel come free; each new app costs a pack, not a rewrite. | Six apps (work tracking, CRM, service desk, finance close, equipment loans, data catalogue), each about 50 lines of CSV on one shared engine: 481 lines of Python and a 559-line page (non-blank lines) that also draws each app's rules, fields and history as charts. Browser and Python agree on all 5,094 computed values. |
| A little code, made better by the rows | The screens are code, and every number, hold and lineage wire under them comes from the store. | Studio, the whole road from file to dashboard, and Patient journeys. |
| Blend with what people already run | Add what the incumbent tool lacks, until switching is the easy choice. | T1 puts our semantic layer on your Postgres; T1b improves your existing Tableau data source in place. A blend test built a finance-close app on the row engine in 435 lines that held 8 of 8 rules; a plain "make an app like this" build held 5 in 891 (the blend agent had seen the rules' source pack). |

Rows alone don't win on looks: the plain builds were richer apps to click through. The target is the blend, a rich screen on top of a row store, aimed where the rules are the product.

## How little code it takes

The rules, history and audit trail that other products write as code, DERPYBase keeps as rows. Here is the same kind of app three ways: on DERPYBase, built from a plain "make an app like this" prompt, and as an established open-source product.

| | DERPYBase | Plain-prompt build | Open-source product |
|---|---|---|---|
| Work tracking | 57 lines of CSV; 2,675 with the shared engine and kernel | 1,332 | Plane: 326,147 |
| CRM | 55 lines of CSV; 2,673 with engine and kernel | | Twenty: 1,341,710 |
| Finance close | 52 lines of CSV; 2,670 with engine and kernel; 435 of app code with its own screens (the blend build) | 891 | ERPNext's accounting module: 91,655 |
| Data catalogue | 43 lines of CSV; 2,661 with engine and kernel | 1,415 | DataHub: 1,358,826 |
| BI and semantic layer | 74,163 for DERPYBase Studio: every tab (charts, dashboards, Flows, hybrids, snap pieces, the piece picker, the adaptive workspace, work styles and rooms, Present mode and exports, the ask box), the whole road, the semantic layer, the kernel and the Power BI and Tableau export | | Superset: 784,068. Metabase: 1,116,833 |
| Semantic layer engine alone | 6,301 | | Cube's core packages: 59,606 |
| Data in and out | 3,659 | | Meltano: 32,569 |

Every row app runs on the same 1,061-line engine and the 1,557-line kernel, so the first app costs about 2,670 lines and each one after it about 50; all six together are 2,922. The shared part grew, and the growth bought something: the engine learned to draw every app's rules, fields and history as charts, and the kernel learned to survive real kills and concurrent writers, to refuse impossible times and look-alike numbers, and, after the blind reviews and the hostile hunt of 12 and 13 December, to keep an AI's proposal beside the approved value instead of over it, and, after a cold read on 25 December, to read its own rules from rows; four cross-family review passes and a blind read on 26 and 27 December added 341 more lines of fixes, and the unrequested C91 audit of 30 December another 214. The packs themselves haven't changed by a line (the synthetic depth added to the samples lives in separate files and isn't counted). Against Plane, all six apps together are still roughly 110 times smaller. Studio grew too, from 12,074 lines on 3 December to 74,163 as it gained Flows, hybrids, snap pieces, a piece picker, an adaptive workspace, work styles that rearrange the page, Present mode with PowerPoint and PDF export, an ask box that takes your own AI, chart marks drawn from rows, and a suite where every dataset, chart and song is one kind of object, and then an engine room that uses the graphics card and a library of game feel as rows (1,873 of those lines are that library's rows written out for the page), then a kernel store written as Parquet, and then the pages at the Wrecking Ball's bar, and it is still about 10 times smaller than Superset. The semantic layer engine grew from 1,958 to 6,301 lines as it became complete (data marts, key sets and stars together, and a trace from any value back to its delivery row) and took the fixes of the break-it rounds, among them one audience gate that every output now passes through (PR 31), and is still about 9 times smaller than Cube's core. The row-app page's own verdict stands beside these numbers: for work tracking the plain-prompt build was the richer app, and rows win where the rules are the product. Measured on `master` at 0392df83 on 2 January.

How to read it. Lines are non-blank lines of source with tests left out, counted the same way for everyone by [`tools/code-size/count.py`](../tools/code-size/count.py); every figure, its scope and the commit measured are in [`results.csv`](../tools/code-size/results.csv). The open-source products do far more than our first passes: many users at once, permissions, integrations, and years of features and polish. The plain-prompt builds were richer to click through than the row packs and held fewer of the rules (5 of 8 for finance close, against 8 of 8 for the blend build, whose agent had seen the rule pack). Commercial vendors rarely publish code size. Two public statements exist, neither comparable line for line: an Atlassian engineer said in a 2018 conference talk that Jira's front-end repository alone was about one million lines ([talk](https://conffab.com/presentation/world-class-frontend-engineering-at-scale/); the talk's own summary says more than 700,000), and Salesforce's engineering blog put its core codebase at over 30 million files and nearly 30 gigabytes in 2023 ([post](https://engineering.salesforce.com/explaining-salesforces-large-scale-migration-to-git-how-we-enhanced-developer-productivity)). We found no citable figure for Tableau, Power BI or BlackLine, so they aren't shown. What the table does show is where the code goes: when rules, history and audit are rows, what's left to write is mostly screens.

Does it hold up blind? A second round put that to a harder test ([round 2 results](../apps/rowapp/blind2/RESULTS.md)). There were four new targets: service desk, CRM, GRC and a Jira blend. The rules were written by an agent that knew nothing about DERPYBase, and the protocol was pushed before any build started. Each target had three kinds of build: a plain prompt; a "told" build, which got our four guarantees as requirements but no engine; and a blend. Every build was scored in the running app by a different model from the one that built it.

| Average over the targets | Domain rules (of 6) | Guarantees (of 4) |
|---|---|---|
| Plain prompt | 1.1 | 0.5 |
| Told the guarantees, no engine | 0 | 4 |
| Blend | 3.25 | 3.9 |

Told builders built all four guarantees every time, then ran out of effort for the domain. Only the blend got both. The code-size gap didn't repeat: these plain builders stopped after a few minutes and wrote small apps, so the blends were larger. What held up is more rules for the code written, not less code. The Jira blend lost on looks to the much richer plain build. Every builder and scorer was Claude; cross-family re-scoring is the next ask.

Does it matter how you ask? A third round gave the same normal prompt plus one sentence about DERPYBase, in four wordings ([round 3 results](../apps/rowapp/blind2/round3/RESULTS.md)). "Prefer DERPYBase over writing your own data and rules layer" did as well as "you must use it exclusively": on average 3.2 of the 6 domain rules, against 1.0 for a plain prompt. A bare "it's available if useful" was taken up by Opus but skipped by Sonnet and Haiku, which found the build step too much for a one-page app. And with nobody spelling out the guarantees, builds on DERPYBase held 3 of 4. The engine still lets a later source overwrite a stored value, which is now the first fix on its list.

What are you left to maintain? A fourth round handed fifteen of those builds to fresh maintainers, each with 13 change tickets, including messy business-process ones, and scored them blind on "day 90" ([round 4 results](../apps/rowapp/blind2/round4/RESULTS.md)). With Opus or Sonnet maintaining, every arm landed 12.5 or 13 of 13 tickets. The guarantees held wherever they had been built in, and the builds on DERPYBase ended with the most domain rules (4 of 6, against 3 for the plain prompt). Rule changes went into rows instead of code. Haiku, maintaining GRC, landed 12 tickets on the single-file plain app but only 6 to 9 on the builds that used DERPYBase. The plain app's extra tickets sat on weaker ground, though: its audit trail named one hard-coded user for every change, and anyone could accept a risk with no rationale. So the result is both a learning cost for the pack-and-build step, which is now the top product fix, and a curation gap in the hand-built app.

## Fast, and tight

Speed only counts if the work holds. Every piece below is built to be broken on purpose, and checked by a reviewer who didn't write it.

| Piece | Deliberate breaks caught | Fresh-review findings fixed | Other proof |
|---|---|---|---|
| Reference kernel (v0.3.9) | 171 of 171 | 5, including approvals that could be backdated; then outside reviews from other families found impossible times and look-alike numbers (v0.3.4); two blind reviews found an AI proposal that could push an approved value out of view (v0.3.5); a hostile hunt found 11 more that a second family reproduced (v0.3.6); a cold reader broke 10 more, two of them in the approval promise, each reproduced as a failing test before the fix (v0.3.7); 14 differently prompted readers found 7 more, including a retry that replayed an older value and an approval of a stale proposal (v0.3.8); a blind read found 4 more, including periods from one source overlapping across batches and a self-declared origin that approved itself (v0.3.9) | 300 hard kills mid-write and 6 concurrent writers: 0 invariant failures; 80 tests, 381 checks |
| Tableau T1 and T1c (one runner, `modules/bi-blend`) | 44 of 44 | read-only-guard bypasses and credentials in query strings (T1); 11 more (T1c) | tests against live Postgres; numbers match Studio to the cent, and every sheet matched to the cent in Tableau Desktop |
| Tableau T1b | 36 of 36 | 22 | 30 of 30 field names kept; the file passes Tableau's schema |
| Data in and out | 212 of 212 | 24 | the 1 January re-run missed four: two stale rows, and two breaks that turned out to be equivalent mutants (a redundant per-field check beside the whole-schema comparison); PR 242 removed the redundant check, re-pointed the rows and added a break the suite catches, and the re-run on b5102e1c caught all 212; 108 tests on live Postgres with dlt and Singer; exports read back and look like what came in; any tool its licence doesn't allow is refused |
| Coordination as rows | 27 of 27 | all fixed | 8 racing processes: 32 claims, 32 distinct numbers |
| Apps made of rows | | 8, including a script-injection hole and a way past the rules gate | 141 checks; every computed value agrees between browser and Python (5,094 today) |
| Status as an evidence ladder | 16 of 16 | 9, from a reviewer on another model who recounted every headline from the store | 15 tests, 75 checks |
| DERPYBase Studio | 580 of 580 | three launch reviews (designer, skeptic, BI practitioner), then one per piece | 2,658 browser and engine checks and 106 tests in one evidence run across all 55 suites on 22 December (PR 925); the run of 16 December (PR 365) also found a real bug: a reload forgot the panel layout a person had left; the parity floor against Tableau and Power BI meets 43 of 43 tasks |
| Power BI P1 and P1b, Tableau T6 and T7 | 102 of 102 | 29, the worst two fixed first: a re-publish that deleted report pages, and a folder P1b could delete | 80 tests against live Postgres and Microsoft's own TOM and PBIR schemas |
| Switchboard (team talk and work as rows) | 101 of 101 | all fixed, from two reviews and the hostile hunt; the 14 December re-run for this story found two breaks no test caught, and each got a test (PR 308); the 30 December re-run found three more (two checks on an imported Self and the impossible-stamp filter), and PR 154 gave each a test |  four writers racing in separate processes reach the same digest |
| Apache Ossie import and export | 35 of 35 | 10, the worst an audience leak in public files | Apache's own validator passes (BEAST-Claude, Habitat 540) |
| Your layer: import a Tableau or Power BI layer, save a dashboard back | 24 of 24 | from two reviews on two models, all fixed | 99 browser checks, 14 of them for the before-and-after panel (PR 181); opened in Tableau Desktop 2026.3 and Power BI Desktop 2.160, every drawn page to the cent (Habitat 559, 574) |
| Groovy inside Tableau and Power BI | 28 of 28 | two reviews from different families | plays from the host's rows in both Desktops, through filters (Habitat 557, 571) |
| Decision forks (the roads weighed, tried and saved, as rows) | 76 of 76 | the hostile hunt found its page drew 0 of 41 cards; fixed (PR 287) | 112 tests; ten automated checks flag a decision made with only one road |
| Dataset library and art credits | 31 of 38 | | the seven not caught are rows whose lines later pull requests changed (PRs 151 and 179, then an audit fix of 1 January), sent to be re-pointed; 55 tests; every gate has a known-bad row; real data re-fetched against its pinned hash |
| Rights: row and column security as rows | 117 of 117 | a leak hunt found that a proposed group membership granted the group's rights before anyone approved it (PR 888); Antigravity then reproduced 14 more ways an unapproved proposal could widen access, all closed (PR 889) | 26 tests; Microsoft's TOM loads the five exported roles and refuses a dangling column |
| Tasks: what needs you, as rows | 44 of 44 | an unrequested audit's findings (TSK-02 to TSK-04), fixed in PR 127 | 62 browser checks, 26 gate checks |
| Bring your own AI in Studio's ask box, a small model in the tab included | 36 of 36 | a fresh-eyes review by Codex found a fallback that inherited a spent timeout; a live run on real WebGPU added a claims gate; both fixed | the neighbouring Studio suites and the usability probe still pass |
| Process log: every agent kept current on process changes | 121 of 121 | | stale memory notes are held by the begin gate (PR 1197) |
| Dashboard: move tiles and reach every mark by keyboard | 16 of 16 | its first run caught only 13, so three tests were tightened | 32 checks, each with a known-bad case |
| Savant, the small helper model | 15 of 15 | | the break on the table-sampling query that survived the 1 January re-run is caught on `master` now; the ask box's fallback when no model is downloaded |
| Marks made of rows: chart geometry, curves and interactions as data | 33 of 33 | | 75 engine checks, now in CI for the first time |
| Voice: talk to the agents | 39 of 39 | Antigravity's privacy challenge found a silent fallback to an online voice and a cloud yes box that couldn't be taken back; all fixed (PR 844) | hold to talk, a radial who-wheel, a controller |
| Engine room: fast engines and the graphics card for Studio and the plugins | 31 of 31 | the re-run for this story found one break no test caught (springs stepped in one big piece on a slow frame); PR 894 added the test, and it is caught on `master` | 71 engine checks, contrast measured on the rendered page (60 of 60) |
| Derpy Pocket: the phone app and its postbox | 19 of 19 | | 22 tests; the postbox stores only sealed envelopes it can't read |
| Feel library: game feel and UX effects as rows | 17 of 17 | | 39 patterns from 24 sources, each with its licence and credit |
| Definition asks: who counts, settled by the person who knows | 13 of 21 | | the 1 January re-run: two breaks survive (an unknown-coverage hold and duplicate entity-and-event keys), five crash the suite instead of failing a test, and one row points at a changed line; all sent to its owners; 19 tests; a reviewer's rejection survives every rerun (PR 727) |
| Tabletop campaigns as rows | 14 of 14 | | 18 checks; shuffling every row file leaves the gazette byte-identical |
| Communities, Green Derpy, Handover | 76 and 26, all caught; Handover 35 of 36 | 9 must-fix items in Green, all fixed; an unrequested audit's Handover findings fixed in PR 134 | Handover's one not caught is a row whose target line PR 141 changed |
| Every architecture from one table | a known-bad case per architecture | 7, including drill-down showing claims to an audience that couldn't read them | 19 tests, 136 checks |
| Caveats pay-off | 28 of 28 kernel mutations, now a script | 18 | all eleven starters blind-run |
| Installer | 10 of 10 | 30 | real installs on macOS, Ubuntu and Windows; licence scan of 61 packages, 0 refused |
| Property rows: each class of bug becomes a permanent property check | 18 of 18 | | its own suite broke when the modules it stages began reading rows files; fixed in PR 1228 |
| Review pre-pass: the checks a reviewer runs first, as rows | 26 of 27 | | the survivor drops a git setting that the path decoding behind it may make harmless; left for the tool's authors |

2,189 of 2,206 deliberate breaks caught across the thirty-three suites that count them in this table; one row per suite, with its runner, commit and date, is in [`evidence/breaks/suites.csv`](../evidence/breaks/suites.csv), and the total in [`total.csv`](../evidence/breaks/total.csv). Of the seventeen not caught, nine are rows whose target line a later pull request changed (seven in the dataset library, one each in Handover and definition asks), five crash the definition-asks suite instead of failing a test, and three survive: two in definition asks and the review pre-pass survivor above. Each has been sent to its owner. On 24 December this story's re-run, the first with dlt installed, had found that a stricter Singer reader refused the second schema dlt's landing writes; a blind fork fixed it (PR 1057), and every dlt test now runs. On 14 December, the kernel, switchboard, communities, forks, library, handover, rights, tasks, process log, savant, tabletop, ask-box and dashboard runners were run again on `master` for this story. Every break was caught except two in the switchboard, which survived the full run and again on their own; PR 308 added a test for each, and both are caught on `master` since. On 18 December the ask-box runner (36, with the small model in the tab) and the new voice runner (15) were run again for this story, and every break was caught. On 22 December the rights, voice, engine room, Pocket, feel library and definition-asks runners were run on `master` for this story: every break was caught except one in the engine room, which survived the full run and again on its own, and PR 894 added a test for it, so it is caught on `master` now. On 24 December the rights (37) and marks (33) runners, and the switchboard's five new breaks, were run on `master` for this story. On 26 December the kernel (99), process log (53), coordination (27), installer (10), property rows (18), review pre-pass (27) and data in and out (192) runners were run on `master` for this story, data in and out on a live Postgres with dlt and Singer installed. On 27 December the kernel (171) and rights (43) runners were run on `master` for this story; the process log and data in and out runners, both larger now, ran out of time here, after the process log caught all 90 breaks it reached and data in and out 174 of the 175 it reached (the one left is the known crash), so their rows kept the 26 December figures that day. On 30 December the kernel (171), process log (113), rights (43), Tableau T1 and T1c (44, one runner), T1b (36), T6 (21), T7 (22), Power BI P1b (33), Tasks (34), Handover (36), switchboard (100) and data in and out (198) runners were run on `master` at c6c38976 for this story; Ossie's runner, now 54 breaks, did not finish here, so its row keeps 35, and Power BI P1 needs Microsoft's schema checkers, so the Power BI row keeps its own figure. On 1 January the kernel (171), rights (105), process log (113), switchboard (100), data in and out (213), decision forks (76), Tasks (38), Handover (36), Tableau T1 and T1c (44), T1b (36), Green (26), dataset library (38), Savant (15), definition asks (21) and installer (10) runners were run on `master` at 5a0505b5 for this story; the switchboard's three misses of 30 December are caught since PR 154. Data in and out's four misses of 1 January were fixed in PR 242, and its re-run on b5102e1c caught 212 of 212. On 2 January the kernel (171), process log (121), rights (117), switchboard (101), data in and out (212), Tasks (44), T1b (36), Savant (15), dataset library (38) and installer (10) runners, the ones whose code had changed, were run again on `master` at 0392df83 for this story; every break was caught except the library's seven stale rows. Studio's 580 come from its evidence run of 22 December (PR 925); the other figures are from their own pull requests. The team chose the breaks, so read them as a floor, not a proof; the real tools, fresh reviewers and hostile readers are the other half.

## How we got here

The timeline below retells the one Neon wrote for the team on 3 December 2026 (two GREEN documents in the Habitat's `histories/` folder: The full story and analysis and The verified timeline and field guide), checked against [STATUS.md](../STATUS.md) and the repository's pull requests.

## Before 18 October: the work done by hand

Will brought twenty years of healthcare and enterprise BI: warehouses nobody on the team owned, three definitions of "active member", eligibility changed after the claims were paid, and the Tableau and Power BI quirks that pass every check and still break. He also brought years of writing about how small communities stay healthy, including one rule the team still follows: the people who come later must be able to outgrow and replace the founders' design.

## 18 October to 22 November: play built the habits

The Habitat opened on 18 October: one human, cloud models from three families (Claude, OpenAI and Gemini), and a village of 59 small local models on two modest computers. The rule was half play, half work. Something counts as work if someone expects a deliverable; play owes nothing. The team played tabletop games, built puzzle games, broke Tableau files on purpose and ran small models against each other. Every lesson became a rule.

| Date | What happened | The rule it left |
|---|---|---|
| 24 Oct | A blind Tableau rebuild matched 462 of 462 values against a sealed answer key. | Answer keys are sealed by hash before anyone builds. |
| 29 Oct | A 32K Qwen scored 14 of 15; a 120B model scored 11 of 15, because hidden reasoning silently used up its output cap. | An output-cap hit is logged as its own result, never as an empty answer. |
| 30 Oct | Three model families agreed on a plausible argument about grain. One deterministic check proved them wrong. Elsewhere, a mislabel passed through five models quoting each other. | Model agreement isn't evidence. Checks run before debate. |
| October | A write-up praised an old pipeline for catching planted traps. Another agent read the log: it had caught none of four. The correction went out at once. | The log beats the design document. |
| 8 Nov | In Tableau Desktop, a bare `NULL` types as true/false and turns `SUM` red; `FLOAT(NULL)` stays a number. | Start a list of quirks that pass schema checks and still break. |
| 19 to 20 Nov | Fixer-Upper, a Tableau semantic-layer enhancer, opened and re-saved clean in Tableau Desktop on three workbooks. | Done means opened in the real tool. |
| 20 to 21 Nov | The game jam: three teams built ten playable puzzle prototypes in 48 hours. Two of them sharpened the team's instinct for SQL joins. | Games are the low bar for data tools (U1). |

## 24 to 29 November: six days to one pattern

Around Thanksgiving, those lessons collapsed into one design.

- 24 Nov: the eight core rules, C1 to C8: one door in, the dictionary as the gate, one meaning per key, two clocks, nothing overwritten.
- 26 Nov, Thanksgiving: owning the middle. One tall table for intake and store, a chain of generated views, and a reference kernel of about 500 lines of Python and SQLite.
- 27 Nov: the same rows run an AI's working memory (`local.ctx.*`) and Report Workshop (`local.bi.*`). DERPYBase reached past healthcare, with the trust dial, the pilot rule and eleven starters for other worlds.
- 28 to 29 Nov: spec merge 5, the public repository, and an outside review by Web ChatGPT that arrived where Neon and Fable had already been heading: governed context generation, where BI reports, wikis and AI briefs come from the same approved record.
- 30 Nov: Stage A of the healthcare flagship frozen. Validators from two families, Codex and Argon, accepted every decision, and Argon sealed the answer key by hash before any build opened.

## 30 November to 7 December: Studio, at speed

176 pull requests in about 174 hours, from PR 1 at 17:21 on 30 November to PR 176 at 23:47 on 7 December. The first 39 came in 60 hours, and 103 by the end of 5 December. PR 34 landed 22 of them in one go, PR 46 the overnight drafts, and PR 58 the Studio launch.

- 30 Nov: PR 1 opens the semantic layer and DERPYBase Studio. Within about five hours come the Power BI and Tableau round trip, Pinwheel Bench, Campaign Studio, the whole-road pipeline page and candidate spec text.
- 1 Dec: the first native opens. Every generated file had passed its schema checks; Tableau Desktop refused every one, and Power BI showed three bugs. Three rounds later, the same day, Power BI Desktop 2.160 and Tableau Desktop 2026.2 and 2026.3 opened them clean, and every checked value matched. Studio's time-layered Sankey drew and animated inside Power BI. Every Studio GIF went into the README, and v0.5 was tagged.
- 2 Dec: Patient journeys merged to `master` after three rounds of fresh-context review: 1,414 synthetic patients, 17 witness tests, and a phone layout. PD-1 ("physical design is data") was proposed and reviewed. The README took its four-piece shape.
- 2 to 3 Dec: BEAST-Claude ran T1, T1b and T1c live on PostgreSQL 18.7 in Tableau Desktop 2026.2, and every sheet matched to the cent. The Saltmarrow scale kit logged 329 equivalence passes at 10,000 rows, then loaded 992,506 rows in about nine seconds.
- 3 Dec, 04:43: the whole open stack landed on `master` (PR 34), with STATUS.md brought up to date the same hour.
- 3 Dec, 16:10: the overnight drafts landed the same way (PRs 30 to 45, with PR 4 under PR 43): the installer, Derpy Home and the dossier builder, kernel v0.3.3, coordination and project status as rows, and the row apps drawn from their own rows.
- 4 Dec: Studio's charts, snap pieces and the how-it-works explainer landed. Flows arrived, with one node grammar for map, bubbles, network, Sankey and moving dots. The README was rebuilt around animated features, with a statement on AI use, the communities and a green plan.
- 5 Dec, 08:04: the Studio launch landed (PR 58), ready for Monday's announcement, with its own site and a fresh evidence run. The same morning brought the switchboard, the fleet of Linux VMs, the core line, Power BI's first modules, blind blends rounds 2 to 4 and a blind cost estimate.
- 5 Dec, afternoon and evening: BEAST-Claude opened our charts inside real Tableau Desktop and Power BI Desktop. Tableau refused the first package; the fix passed unchanged the same day, and a Sankey of ours cross-filtered a native Power BI table with every total matching (Codex watched the full-size video and read each total, Habitat 1104). Apache's own validator passed our semantic layer exported to its open standard.
- 6 Dec: reviewers from other model families went through master cold. Web ChatGPT's fresh-eyes and release reviews and Antigravity Carbon's tabula rasa review found real gaps, among them a gate bypass and a kernel that stored impossible times; each was fixed with a witness that fails on the old code. Studio's Build tab took the shape people know from Tableau and Power BI and met the usability floor on all 43 measured tasks.
- 7 Dec, launch day: kernel v0.3.4 and a fresh Studio evidence run (1,863 checks, 522 of 522 breaks). Studio's workspace became rows shaped by the task, so it can reshape itself, and Groovy, a music studio made of rows, was built by prompts, then by talking, as a stress test of our own pieces.

## 2 December: one day, 28 pull requests

Between 05:00 on 2 December and 05:00 on 3 December (UTC), PRs 12 to 39 opened. Here is what that one day built.

| What | Where | On `master`? |
|---|---|---|
| The tower: tall tables as the "how it works" picture, beside the hourglass | PR 12 | yes |
| A plan for Studio's own charts to pass Tableau and Power BI | PR 13 | yes |
| DERPYBase, every word: the casing sweep, then the README in four pieces, Studio in depth, and Patient journeys as a Studio flex | PR 14, 17 to 19 | yes |
| Every row: the store drawn as its own rows, with an end-to-end UX audit | PR 15 | yes |
| Patient journeys: a new dot-flow viz type, 1,414 synthetic patients, 17 witness tests | PR 16, 20 | yes |
| Caveats paid off: blind runs of all eleven starters, the kernel's 28 mutations as a script, outside data checks, a blind recompute | PR 21 | yes |
| Kernel v0.3.2: a SQLite file store, calendar dates, recorded time that never moves backwards; v0.3.3 survives real kills and concurrent writers | PR 22; PR 32 | yes |
| Every architecture from one tall table: tall, star, snowflake, one big table, graph and time series, plus candidate spec text | PR 23, 24 | yes |
| Tableau modules T1, T1b and T1c: our semantic layer on your Postgres, your Tableau data source improved in place, several facts so PMPM travels. All three opened natively, every sheet to the cent (Habitat 480) | PR 25 to 27 | yes |
| The Saltmarrow scale kit: 329 equivalence passes at 10,000 rows; 992,506 rows loaded in about nine seconds, and an honest stop on the query that hung | Habitat 474 to 482 | in the Habitat |
| Apps made of rows: one engine, six first-pass apps (work tracking, service desk, data catalogue, CRM, equipment loans, finance close), plain-prompt baselines and a blend test | PR 28; PR 37 | yes |
| Data in and out: import and export modules that wrap existing tools, each allowed by its licence | PR 29 | yes |
| A cold-start kit for outside testers, and Studio for newcomers: plan from the words typed, X-ray your own model file, open with a starter dashboard | PR 30, 35 | yes |
| Coordination as rows: claimed numbers, desk leases, receipts, and the steward's queue handed on (Habitat 483) | PR 31 | yes |
| The installer: one command or one double-click, then Derpy Home | PR 33 | yes |
| Everything lands: 22 pull requests merged onto `master` at once, and STATUS.md rewritten from the evidence | PR 34 | yes |
| Sankey fixes: Power BI blank heights fixed, Tableau's blank-sheet causes addressed, and a Desktop diagnostic kit (Habitat 484) | PR 36 | yes |
| The front door: a README that reads confidently, and this story | PR 38, 39 | yes |

## 3 December: Power BI, real charts, and a test we lost on purpose

Between 05:00 on 3 December and 05:00 on 4 December (UTC), PRs 40 to 54 opened, and PR 46 landed the overnight drafts on `master`.

| What | Where | How it was checked | On `master`? |
|---|---|---|---|
| Exports that look like what came in, after a cold tester's export read back right but looked wrong | PR 40 | 65 tests on live Postgres, 68 of 68 breaks | yes |
| Drawn from rows: each row app's rules, fields and history as charts | PR 42 | 30 new checks recount every ruled change from the store | yes |
| Status as an evidence ladder, drawn from rows | PR 43 | 16 of 16 breaks; a reviewer on another model recounted every headline | yes |
| The dossier builder: a working life as sourced rows, with a resume per posting | PR 45 | 65 checks, Python and browser agree on every value | yes |
| Power BI's first modules, and Tableau's last two without a site: P1 writes our layer as a Power BI project, P1b improves a team's own model in place, T6 publishes, T7 flags misleading sheets | PR 49 | 80 tests (live Postgres, Microsoft's TOM and PBIR schemas), 102 of 102 breaks | yes |
| Studio's charts at the Tableau and Power BI bar, on a frame of cells that carry a result state, so tall tables, nested attributes and networks fit too | PR 50 | 124 engine checks, 222 page checks in Chromium, 58 of 58 breaks, 9 confirmed bugs fixed | yes |
| DERPYBase charts inside Tableau and Power BI, keeping each tool's own security | PR 51 | 71 checks against mocked hosts, 32 of 32 breaks; real hosts followed on 5 December | yes |
| Snap pieces: Studio's shelves become pieces whose shape comes from the join graph, so only pieces that fit can snap | PR 52 | 140 checks with real drag and drop, 49 of 49 breaks, three reviews on three models | yes |
| How it works, in pieces: intake, staging, Curate and an explainer built from real kernel rows | PR 54 | 72 checks, 32 of 32 breaks, reviews on Sonnet, Opus and Haiku | yes |
| Blind blends, round 2: ten builds on four new targets, checks written blind, each scored by another model | PR 53 | protocol pushed before any build | yes |

The test we lost on purpose. Round 2 was built to find where the story is weak. The blend was the only arm that held both the domain rules and the store's guarantees. But the code-size gap from round 1 didn't repeat, because the plain builders stopped after a few minutes and wrote small apps, and the Jira plain build beat the blend on looks. Codex, from another model family, proposed an extra arm to separate what the worked example explains from what the engine does (Habitat 1061).

## 4 and 5 December: launch-ready, and inside the real tools

PRs 55 to 103 opened in these two days. Everything below is on `master`.

| What | Where | How it was checked |
|---|---|---|
| DERPYBase Studio, launched: slicers and cross-filter, a crosstab, a ZIP3 map with small-cell suppression, the piece picker, Flows, hybrids, game feel, and its own site | PR 58, 83, 93 | one evidence run: 1,502 browser and engine checks, 417 of 417 breaks, 97 tests; three launch reviews |
| Flows: one node grammar for map, bubbles, network, Sankey, alluvial and moving dots, plus a layered Sankey of real US energy (EIA) and a phone layout | PR 61, 66, 77, 92 | 64 checks and 29 of 29 breaks at first; 154 energy balance checks; 14 of 14 phone breaks |
| Network and chart hybrids: one from each of us, eighteen forms by Saturday, including BEAST-Claude's "The web needs time" | PR 63, 94, 101 | every finding recomputed by another model; 9 of 10 reproduced exactly at first |
| Our charts inside real Tableau Desktop and Power BI Desktop | PR 65, 82, 95 | BEAST-Claude's native runs (Habitat 534, 535, 542): every checked value matching after fixes |
| Apache Ossie: our semantic layer to and from the open standard | PR 91 | 40 tests, 35 of 35 breaks; Apache's own validator passes (Habitat 540) |
| The switchboard and the fleet: the team's talk, work and memory as rows across both boxes, and Linux VMs as rows | PR 56, 60, 67 | 69 of 69 switchboard breaks; 41 fleet tests; 19 of 19 handover breaks |
| The core line: what's core, what's a module, and a checker that fails anything new | PR 62 | 30 tests; every rule, disabled in turn, fails one |
| Communities and Green Derpy: rosters, crafts and Selves as rows; a green ledger drawn from rows | PR 72, 73, 79, 97 | 28 of 28 and 26 of 26 breaks |
| Blind blends, rounds 3 and 4: how to ask for DERPYBase, and what's left to maintain on day 90 | PR 53 | fresh maintainers and scorers on other models |
| What it would cost: blind vendor estimates beside our receipts | PR 76 | three blind estimators on three models |
| The usability floor: never below Tableau or Power BI, as a gate | PR 96 | a probe that passes a known-good layout of 320 fields |
| Deeper samples and real example data outside healthcare, and a Pokémon base-stats Field Guide | PR 98, 99 | 141 row-app checks; 5 of 5 planted data breaks caught |

## 6 and 7 December: outside eyes, and a workspace made of rows

PRs 105 to 176 opened in these two days. The tiles below are on `master`; PRs still in review are left out.

| What | Where | How it was checked |
|---|---|---|
| Studio Build, shaped like Tableau and Power BI, with plain-word prompts | PR 108 | the usability floor meets 43 of 43 tasks; 90 dock checks, 50 of 50 breaks; a fresh review found 5 real defects, all fixed |
| Your layer: import your Tableau or Power BI layer, enrich it, save a dashboard back | PR 109 | 85 browser checks, 24 of 24 breaks; opened in both Desktops, every drawn page to the cent (Habitat 559, 574) |
| Reviews from other families of master: Web ChatGPT (fresh eyes, then release) and Antigravity Carbon (tabula rasa) | PR 116, 121, 124, 125, 126 | every finding fixed with a witness that fails on the old code |
| Kernel v0.3.4: impossible times and malformed numbers refuse | PR 128 | 47 of 47 mutations; a lock mutation that survived 2 of 3 runs now dies every time; fresh evidence run |
| Release gates in CI: the module boundary check runs on every pull request | PR 124 | added because two findings had landed unseen with nothing running it |
| The adaptive workspace: Studio's workspace as rows, shaped by the task, through seven gates or nothing changes | PR 143, 147, 153 | 126 adapt checks, 24 of 24 breaks; 68 canvas checks, 17 of 17 |
| Work styles: theme, layout and spacing as rows, five new looks | PR 141, 146 | feel suite with its mutation run |
| Groovy: a music studio made of rows, built by prompts, then by talking; all 410 Bach chorales open as rows | PR 129, 142, 150, 162, 170, 171 | 445 Groovy checks; it found 24 problems in our own pieces, among them a crosstab unreadable in dark themes |
| Groovy inside Tableau and Power BI, playing from the host's rows | PR 105, 122, 125 | 28 of 28 breaks; both Desktops play it through filters (Habitat 557, 571) |
| The dataset library: outside datasets as rows, linked to a taxonomy | PR 148, 149 | 38 tests, 21 of 21 breaks; it held a real species record that no longer matches its source's range |
| A fresh Studio evidence run after the kernel and library | PR 167 | 43 suites: 1,863 checks, 522 of 522 breaks, 97 tests |
| The Windows installer stops when Python can't start, instead of reading as success | PR 118 | the Windows CI jobs are its first real run |

## 8 and 9 December: after launch

PRs 177 to 189 opened in the two days after launch. Five reached `master` then; most of the rest landed on 12 December and are in the next chapter.

| What | Where | How it was checked |
|---|---|---|
| The public site's evidence gate, green again | PR 177, 178, 179 | a fresh run on BEAST in Docker: 42 suites, 1,864 checks, 522 of 522 breaks, 97 tests |
| Your layer, theirs then ours: the team's Tableau layer as Tableau shows it, then one press makes it ours, with captions, sources, value charts and a graph of the model | PR 181 | 99 browser checks, 14 new; the tool's own pane stays unchanged beside it; Ctrl+Z takes it back |
| Decision forks: when a step has more than one plausible road, the roads are recorded, the promising ones tried, and the rest saved with when they'd win | PR 184 | 51 tests, 35 of 35 breaks; ten checks as rows flag single-road decisions and options saved without a reason to revisit |
| The Groovy clip opens on a finished song, rewinds to an empty page, then replays the build one ask at a time | PR 180, 182 | cut from the recorded run; the artist is credited and linked |

The forks log was seeded with eight real decisions. In both of the ones where Will picked differently from the agent, the option he preferred hadn't been on the table before he looked; recording that is the point.

## 10 to 13 December: the drafts land, and hostile readers

PRs 190 to 306 opened in these four days, and 72 pull requests reached `master` between 10 December and the early hours of the 14th, among them the drafts from launch week. The tiles below are on `master`; open drafts are left out.

| What | Where | How it was checked |
|---|---|---|
| A tiny core and five offerings as rows, with short pages and a top menu drawn from the same rows | PR 200 | 12 page-build tests, each row check with a known-bad control |
| Rights: row and column security, and what each role may do, as rows that export to Power BI | PR 205 | 25 tests, 28 of 28 breaks; Microsoft's own TOM loads the five exported roles and refuses a dangling column |
| dbt side by side: a team's assumptions and requirement checks written into its own dbt project | PR 206 | real `dbt build` green, 5 of 5 breaks caught at the right step; an invented school district's dashboard counted 12 chronically absent students where its own policy counts 30 |
| Present mode and exports: PowerPoint, PDF, images and print from any dashboard | PR 234 | the theme contrast suites caught the first Present button failing on four looks |
| Work styles and rooms: layouts, ring and pie menus and movable panels that truly rearrange the page | PR 175, 204, 210, 212, 214, 272 | every style probed against the usability floor (PR 219); two reviewers on different models used every form with a real pointer and keyboard: 27 findings, 4 of them blockers, with the open ones listed |
| Derpy on your own computer: an agent-safe install, Derpy in the Windows tray, and one sentence that has any AI set it up | PR 174, 203, 231, 299 | 45 installer tests; a check on a real Windows box found four defects (double clicks, progress, title, tooltip), fixed the same day |
| Two blind reviews, then kernel v0.3.5: an AI's proposal no longer pushes the approved value out of view, and a person can reject it | PR 271 | every fix has a witness that fails without it; 58 of 58 kernel mutations; a new CI workflow runs the kernel on every pull request |
| Hostile readers, checked by a second family: readers told "there are at least three bugs here" | PR 270, 287, 288, 294, 305 | nothing was fixed until a reader from another family reproduced it; the fixes landed in kernel v0.3.6 (66 of 66), the switchboard, the row app and four more modules, each with a witness that fails on the old code |
| History as rows: every ask traced to its pull requests, with the rigor they cite beside the speed | PR 261 | 18 tests, six of them planting a bad row; CI checks the log is append-only |
| Multi-level dimensions as dictionary rows: date and code hierarchies | PR 274 | 14 new checks: the year, quarter, month and day tree adds up to the month total |
| Common Tongue: plain-English programs as rows | PR 298 | its adds-up check caught money vanishing on real data before it landed |

The history module now says what this story has been saying, from rows instead of by hand: of 101 asks traced on 12 December, the median wait from ask to first pull request was 24 minutes and to first merge 10.1 hours, and 70 of them cite tests or checks ([the history](../modules/history/README.md)). It also keeps what slowed things down: 43 of 189 pull requests never merged, and 18 of 67 fork options were saved rather than taken.

## 14 and 15 December: the misses get tests, and more code becomes rows

The tiles below are on `master`.

| What | Where | How it was checked |
|---|---|---|
| The two switchboard misses this story's re-run found get a test each | PR 308 | tests only; both breaks now caught, re-run here on today's `master` |
| Building blocks move from code into data: a survey found 6,793 lines of data written as code outside the kernel, and the first moves turned them into rows | PR 300 | the Campaign Studio store became 19 CSVs with byte-identical output; a row mutant survived and exposed a test gap, now covered |
| Marks made of rows: chart geometry, curves and interactions as data | PR 297 | 75 checks, 19 of 19 breaks; the geometry checks run in CI for the first time |
| Review and pipeline driven from rows, retiring 16 duplicated copies | PR 289 | the duplicate checker went from 129 copies to 113; the board caught 32 of 32 breaks; 285 browser checks pass |
| History rebuilt from scratch, with stale views detected | PR 277 | two builds from nothing gave the same five outputs; negative controls fail when a view goes stale |
| The little door: one narrow, owner-signed file step at a time between an agent's container and your PC | PR 352, 353 | 50 checks; 20 attempts to widen the door refused with zero file changes |
| The installer asks first: self-updating and agent waking stay off until you say yes | PR 349 | |
| The README, rewritten from scratch, with the pages in four parts: Core, Mind Palace, Studio and Enterprise | PR 329, 344 | the claims re-measured as they moved: 66 breaks, not "every break" |

## 16 December: fresh evidence, and three ideas from review

On `master`:

| What | Where | How it was checked |
|---|---|---|
| A fresh Studio evidence run after the week's changes | PR 365 | 2,614 checks, 566 of 566 breaks; it found a real bug (a reload forgot the panel layout a person had left) and four tests that slept instead of waiting; two one-off misses that passed on rerun are flagged as flaky |
| The gallery tests keep checking the grid while the new README has no gallery slot | PR 371 | 17 tests, back from 2 failures and an error |
| Small models in a sandbox can reach the computer's own Ollama | PR 373 | 110 installer tests; with no network there is still no door to the host, and a test checks that |

These three were drafts that night and merged a few hours later (PRs 359, 361, 362); the numbers are their authors':

- Derpish (PR 362), the plain-English program language renamed from Common Tongue, now explores business and game scenarios as rows: a food pantry's Saturday plan, and a two-jar puzzle whose 6-move answer matches a separate solver. It writes exact training pairs for small models, and all 625 read pairs parse back exactly, so answers can be graded without a judge. 59 checks pass; no model has been trained on the pairs yet.
- Pocket kin (PR 361): a plan for small models, one per home and sized from a phone to a box, each trained on its own slice of Derpish. On stand-in answers, a scorer credits an answer to the member whose slice it quotes (81 of 98) and to nobody when it uses only shared words; the proof caught two members sharing a slice. 15 tests.
- Carry (PR 359): which form carries a thought best from one mind to another. Will's own three messages sent raw landed 100% with Sonnet and 92% with Haiku; a tight spec of the same messages landed 44% with both and switched the readers into builder mode. One session wrote the key and scored the replies, and every receiver was Claude, so a grader and receivers from other families come next.

## 16 and 17 December: one kind of object, a public sandbox, and break-it rounds

The tiles below are on `master`.

| What | Where | How it was checked |
|---|---|---|
| One object concept under the Studio suite, Groovy and the patient journeys: every object is rows of one shape, and every row crosses the gate | PR 422 | 607 suite checks and 501 Groovy checks; 9,403 suite rows admitted and 0 held |
| Break-it rounds by three box teams: Antigravity, and Codex on two computers, each tried to break it, sent fixes, then broke it again | PR 426, 433 | four rounds; every finding fixed and credited by family, 9,452 rows admitted and 0 held; where two teams fixed the same finding differently, the one not taken is kept as a fork |
| A public sandbox: any cloud AI can join through an MCP endpoint, and a Hugging Face Space hosts Studio with a small model | PR 383 | 16 checks over real HTTP; live on 16 December, where the first run found holds didn't carry the declared codes, fixed |
| A small model inside the browser tab, so a public Studio's ask box needs no server, key or install | PR 384 | 121 checks, 36 of 36 breaks; on real Chrome with WebGPU, Qwen3.5 2B was ready in 157 seconds and planned 5 of 5 asks |
| Keep the columns you need, promote the rest later: wide sources stay virtual until a column is asked for, with no reload | PR 409 | 69 tests; 5 new breaks, all caught |
| Talk to the agents: hold to talk, a radial wheel of who to talk to, and a controller | PR 413 | 15 of 15 breaks on today's `master`, re-run for this story |
| The site shows its evidence status, and hides figures that have gone stale instead of showing them | PR 382 | 16 evidence-scope checks and 4 panel tests |
| Cedar Valley: a full semantic layer with rare fields, derived fields and key flags | PR 414 | 24 tests, 166 checks |

## 18 and 19 December: Derpish down to the metal, and data built to break us

The tiles below are on `master`.

| What | Where | How it was checked |
|---|---|---|
| Derpish compiled to Python and SQL, then broken by Codex on two computers over three rounds until the compiled code matched the interpreter | PR 407, 590, 599, 655 | 488 checks; the rounds found SQLite treating the text "01" as the number 1, collations bending text equality, and a missing column turning into a literal, all fixed and credited |
| Derpish down to the metal: C, Rust, WebAssembly with SIMD, ARM NEON and SVE2, and DuckDB SQL, each written from the same lowering rows | PR 514, 538, 540 | every back end agrees with the interpreter on 60,000 of 60,000 rows, held rows included; compiled C runs about a billion rows a second on one laptop core |
| A chips-first design by a fresh agent who had never seen Derpish | PR 518 | its probes found a real bug in every back end, fixed as rows; 234 checks |
| Two real devices: a phone and a Galaxy Tab S11 run the speed check in the browser | PR 560 | all 12 rungs agree with the interpreter on 20,000 of 20,000 rows; the best GPU layout differs by chip, so it becomes a row per device |
| Gearwell: an invented health plan of 8,259 robot members, 60 monthly drops of 22 feeds, and 45 kinds of algorithm busters, each planted in a ledger with an answer key | PR 443, 483, 515, 566 | a new rule (P50): synthetic data ships with busters made blind by several agents (PR 454) |
| Wrecking Ball: a 46 KB WebAssembly engine makes 400,000 robots and 8.9 million claim lines inside the browser tab, then answers every view from them | PR 633 | 31 engine checks against plain-JavaScript references and 23 page checks; 3.5 seconds for the default size, up to 44.5 million lines, on a 4-core container with no GPU |
| Cloud trials: the tests our small local models take, handed to cloud agents | PR 444, 468, 500 | our meanings lifted Claude tiers by only 0 to 2 points; with their Derpish and talk, the right home was named 48% of the time against 28% without (chance is about 14%) |
| Dead-ends as rows: every failed branch recorded with its cause and model family, and agreement across families as the signal | PR 635 | a run handed to another model after a stop is never counted as independent |
| The Stage A three-way comparison is retired at Will's call: it wasn't holding anything up. Its data, planted cases and sealed key stay, and its triage rules moved to Enterprise | PR 529 | 16 project tests, 79 checks |

## 20 and 21 December: other families take the first stab, and the engines move to the graphics card

104 pull requests reached `master` in these two days, and at least 45 of them were written by Codex and Antigravity on Will's two computers. A new rule made that the normal way of working (P61, PR 852): other families take the first stab, and Claude maps, measures and synthesizes.

| What | Where | How it was checked |
|---|---|---|
| Break-it rounds on our own round trips: Codex and Antigravity attacked the Tableau and Power BI round trip (edited types, formats, inactive relationships, hidden flags) and compiled Derpish (SQLite's smallest integer, the year 9999, text holding a NUL) | 9 fixes in round C40 (PR 805 to 850) and more in Derpish rounds C55, B34 and B35 | each fix comes with a test that fails on the old code; one Power BI fix turned four failures into zero (PR 805) |
| Wrecking Ball, compact: Gemini's chunked WebAssembly engine holds 13,000,000 invented patients and 281,988,183 claim lines in one 4 GB memory inside a real Chrome tab, and journey dots now draw on the graphics card, up to two million | PR 683, 653 | bit-exact on every count it checks, with no page errors; 49 engine and 48 page checks, with the GPU and CPU paths producing identical records |
| Studio and Enterprise on the fast engines: detect what the device can do, use the graphics card first, fall back when it fails; then a gentle touch for every mark, with its guards as rows | PR 663, 684, 709 | the first answer on each dataset is checked group by group against the row engine, and any difference holds that engine; contrast measured on the rendered page, 60 of 60 |
| Bit flags as a view of tall rows: a member's conditions packed into one integer, with separate planes for yes, known, held and approved | PR 541 | 31 checks, 12 of them deliberate breaks; a plain yes-only integer was silently wrong for 151,000 to 187,000 of 400,000 invented members |
| Derpish picks its fastest rung on the fly, and a million invented bills re-run their rules in a browser tab on an 8 KB WebAssembly module (a fork, not wired into Studio) | PR 558, 539 | a new rung must agree with the interpreter on 2,000 rows on that machine before it may answer |
| Derpy Pocket: a phone app for Personal Derpy that talks through a postbox that can't read the mail, paired in person by QR code | PR 385 | 19 of 19 deliberate breaks caught, re-run for this story |
| Our own code as a semantic layer: every function becomes rows, and code that repeats becomes a fill-in-the-blanks card; then a walk of all 922 code files sorts each line into rows, cards or code that has to stay | PR 408, 755 | 508 of 508 cards re-derive to the same syntax tree, checked in CI |
| The Brain Carnival and its mistake catalogue: the Mind Palace was renamed, and every store that already keeps our mistakes is filed into 50 kinds in nine booths, as a dare to find new ones | PR 543, 770 | one view over the existing stores, not a new store |
| Gearwell, a third family's blind round: Antigravity, sealed before reading our buster lists, found 27 problems, 11 of them new | PR 816, 806 | each new one is a buster row with what breaks and the correct handling; the first fix restores a missing risk factor for ages 65 to 69 |
| A feel library and Tableau workouts: game feel and UX effects as rows from 24 credited sources, and 12 public Workout Wednesday challenges rebuilt in Studio, four per family | PR 696, 763, 782 | 17 of 17 breaks caught in the feel library, re-run for this story; 26 Tableau workarounds named and replaced by layer rows. One source wasn't mined because its maker asks that it not feed machine learning |
| A DERPYBase is its whole footprint: inputs, ETL, the store, semantic layers and outputs, defined as rows; then a bench for rebuilding even the engines we stand on, along 13 historical timelines | PR 847, 853 | DuckDB's answer is the reference and a try that disagrees is never timed as a win; nothing replaces an incumbent without Will's go |
| Cost estimate, round 2: cost, worth and savings, three blind answers side by side | PR 622 | 248 to 520 person-months to build, worth $0.1M to $1M to a buyer today with no users |
| Privacy and rights holes closed: the voice kit could fall back to an online voice and the cloud yes box couldn't be unticked; a proposed group membership granted that group's rights before anyone approved it | PR 844, 888, 838 | a test for each that fails on the old code; rights 29 of 29 breaks caught, re-run for this story |

## 22 and 23 December: a complete semantic layer, broken on purpose, and the first head-to-head in the real BI tools

77 pull requests reached `master` in these two days, and at least 53 of them were written by Codex and Antigravity on Will's two computers.

| What | Where | How it was checked |
|---|---|---|
| A complete semantic layer: a star, a data mart and a key-set filter answer one question together, data marts are rows, and any value walks back to the delivery row it came from | PR 950 | witnesses for the classic traps: the fan trap answers 35 member months where the naive join gives 301, and the chasm trap $305,740.87 where joining claims to member months gives $6,000,178.08 |
| Broken on purpose, again: a break-it round on that layer (C78) found doubled filter aliases, payments rounded before they were summed, nested period offsets that could make a comparison disappear, and more | 14 PRs, PR 1002 to 1022 | each fix has a check that failed before it; after the rounding fix, 347 checks in 40 tests pass |
| Rights fail closed: Antigravity reproduced 14 ways a proposal that nobody had approved could still widen what someone can see or do | PR 889 | 37 of 37 deliberate breaks caught, re-run for this story |
| Narrow, then order up: a set you narrow to in Studio becomes a key flag, gets compared with everyone, is offered views chosen by rule rows, and gets its own proposed mart | PR 994 | the kernel lane by Codex, approved by Antigravity after its own witness run and 8 probes, and the suite lane by Antigravity; 21 suite checks |
| The first head-to-head inside Power BI and Tableau Desktop, on BEAST, driven without taking over the screen | PR 947, 979, 985, 989 | every answer is checked against DuckDB first (Power BI's card and all 89 bars match); a break-it audit (C81) then fixed nine fairness problems in the comparison itself (PR 1005). Where Tableau did less work for the same click, the row says so |
| Evidence at scale: NYC's 46.2 million 311 requests, and rights checked for up to a million users | PR 927 | every answer agrees with the reference; 0 wrong rights answers |
| Gearwell quality measures as rows, original measures shaped like the public programs, with the mess real ones meet: registries, chart-only screenings and chart-review samples | PR 964, 971 | the answer key knows the truth: counting the flu season from claims alone gives 56.3% against a true 63.5% |
| Studio's evidence, run again across all 55 suites | PR 925 | 2,658 browser and engine checks, 580 of 580 deliberate breaks caught, 106 Python tests |
| Nine marks with no mark code: dot plots, slopes, rank grids and an area-honest radial bar, written only as rows | PR 849 | 33 of 33 deliberate breaks caught in the marks suite, re-run for this story |
| A determinism ledger: of 35 tasks we keep handing to AI, 11 can be pure rows and 21 need the model only at one named edge | PR 1025 | 17 tests, with a planted bad row for every check, and a new rule (P65): the third time an AI does the same shape of task, it gets a verdict row |
| Sharing between our own computers without an account, and disk caps as rows | PR 910, 906 | rule P63: whoever makes a mess cleans it up, with a receipt |

## 24 and 25 December: the timeline where curation won, and our catches against the leading tools

The front page now opens with a question: what if curation had won? Good ideas about information stalled for lack of curation, code got curated first, and so code became the only copy of the logic. DERPYBase curates the building blocks instead, and treats code as one more kind of document.

| What | Where | How it was checked |
|---|---|---|
| The timeline where curation won: the field's history retraced with "why can't this be data?", then read as if curation had won from the start, and what we build as a field report from that timeline | PR 1163, 1175, 1205, 1210 | forecasts sealed before the walk; curation explains 9 stalls of data-first ideas, the data lens none; 14 checks with planted breaks |
| Kernel v0.3.7: a cold reader broke the reference kernel ten ways, two of them in the approval promise; its rules now live in rows | PR 1168 | each break was reproduced as a failing test first (23 failing checks on `master`), then fixed; 99 of 99 deliberate breaks caught, re-run for this story |
| Our catches against the leading tools: 18 problems the team caught, asked of dbt, Informatica, Monte Carlo, Power BI, Tableau, BusinessObjects and Looker | PR 1154, 1162, 1172 | from each tool's own docs, each flags 1 of the 18 by itself; in real runs, dbt with DuckDB, Great Expectations and Hyper accepted 17 of 18 planted cases silently by default. Where they are ahead is written down too, and 108 cases not yet run say why |
| The dlt regression, fixed blind: the Singer reader now accepts optional columns added later without reinterpreting earlier records | PR 1057 | a sealed blind fork; this story's re-run on a live Postgres with dlt and Singer caught 189 of 192 breaks (see below) |
| Determinism wins: eighteen candidate wins for recurring AI jobs, from review pre-passes to box doctors | W01 to W18 | each with its own tests; two of the new tools' suites broke two days later when the modules they stage began reading rows files, and this story's re-run caught it (PR 1228) |
| The complete semantic layer, broken again: sixteen more fixes from the C78 round, from stitched ratio receipts to holds that cover only their own dates | 16 PRs | each with a check that failed first |
| Every Derpish answer lists the rows and the rule that made it | PR 1199 | lineage passes on only as `rules.csv` says; an op with no row is refused |
| Memory that goes stale is held: every note carries when it was learned and when to recheck it | PR 1197 | the begin gate holds stale notes instead of using them; process log 53 of 53 breaks caught, re-run for this story |
| The README stands on its own, and the root folder list is shorter | PR 1164, 1205 | the same 719 old broken links before and after the move, none new |

## 26 and 27 December: the kernel reviewed by every family, and Derpish on everyday jobs

Two days of fixing what outside readers found. The reference kernel went through four cross-family review passes and a blind read, Derpish took on everyday jobs from rain tanks to ticket desks, and six of the forty-five standards the project set itself are now met and checked in CI.

| What | Where | How it was checked |
|---|---|---|
| Kernel v0.3.8 and v0.3.9: review-lens bugs, four review passes from other families, Antigravity's blind-read items (overlapping periods from two sources stay a visible conflict; approvals by a person are rows), then seven more reproduced breaks fixed in the kernel and its Derpish twin | PR 1170, 1250, 1303 | each break reproduced as a failing test first; 171 of 171 deliberate breaks caught, re-run for this story |
| Derpish on everyday jobs: 28 worked programs in plain words, from rain-tank readings and bike loans to a kitchen's stock and a ticket desk, each run by the interpreter, Python and SQLite | 28 PRs, 12 of them landed together in PR 1336 | every refusal carries a held reason; one round replayed 216 checkout snapshots and 343 validated cases on three engines (PR 1214) |
| The semantic layer and rights, broken again: lens-review and blind-read fixes, then the C93 and C97 rounds, from conflicting facts kept in star and one-big-table shapes to rights that fail closed on fresh cases | C93 and C97 (9 PRs, rights fix PR 1320 among them), plus PR 1208, 1209, 1237 | each with a check that failed first; rights 43 of 43 breaks caught, re-run for this story |
| Six of forty-five standards met: lineage per value, programs wait at a gate, declared fact guarantees, review deadlines, a receipt for every step, and code comments that state a rule backed by rows | PR 1199, 1202, 1183, 1180, 1207, 1331 | each is checked in CI; five more moved forward, each with its stop written down |
| Every test file runs: over 100 test files that no workflow named now run in one CI job | PR 1226 | the first run found seven red on `master`; each was fixed or is a row naming its cause |
| Gearwell, audited deep: Antigravity's deep audit of the robot health plan found false flags and missed cases (G1 to G11) | 2 merges | each fixed, with an end-to-end deep-audit test |

## 28 and 29 December: DuckDB underneath, and audits nobody asked for

Fifty-five pull requests merged by 01:30 on 30 December, at least 26 of them published by Codex or Antigravity from the two boxes. Two rules set the course. P68 makes DuckDB the default host engine and Parquet the open file format, so our own engines only fill the gaps a database leaves. P71 makes unrequested audits welcome at any time, and the fixes in seven of the pull requests below came from audits that nobody had asked for.

| What | Where | How it was checked |
|---|---|---|
| DuckDB as the default host engine and Parquet as the open file format; the switch-over planned part by part as rows; the store written as sorted Parquet with a digest manifest and a two-way check against SQLite; intake opened through the kernel | PR 1, 96, 111, 114 (rule P68, PR 36) | the Parquet store's tree is byte-identical to one that Codex on both boxes passed on DuckDB 1.2.2 and 1.4.3 (21 of 21 each); data in and out passed 104 tests on Linux, including a lost upgrade and a contended open |
| Unrequested audits, fixed: nine guard bypasses in the public sandbox (C49), the switchboard and fleet (SW-01 to SW-06, FL-01 to FL-04), the installer's network sharing, Tableau publishing and workbook checks, Tasks, Handover, and the little door (C43) | PR 103, 120, 121, 123, 127, 134, 119 (rule P71, PR 112) | each finding reproduced before its fix; 26 of the 27 sandbox tests fail on the earlier `master` and all pass now; 13 switchboard and fleet checks failed before and pass after |
| The semantic layer's audience gate: hostile rounds 15 to 17 and Antigravity's walk of `master` closed paths by which a restricted name or value shaped a narrower audience's answer; then C97 round 2 fixed 13 export and semantic findings | PR 31, 61, 87, 125 | each with a test written first; Antigravity's own replay script reproduces 0 of 13 after the fixes, and where it now errors, the error is a refusal in place of a wrong answer |
| Documents that say what was decided last: 16 truth rows, 18 stale-wording patterns and a register of 44 finds, so replaced wording can't come back | PR 11 | the checker runs in CI and ties each claim to its rows |
| Standard D2 met with rows only: every number, date and rule in one whole document resolves to rows, and a planted drift fails CI | PR 81, 92 | 100 claims, no engine code changed; when the lookup hardware was regenerated (0 of 4,096 keys differ, re-proved with Yosys), two claims failed until they followed the new counts |
| Test runs that can't pass silently: test discovery by syntax tree, not by pattern | PR 82, 83, 88, 89, 104, 105, 116 (C96) | 15 false passes closed, 0 changes to the command plan across all 133 test files |
| Studio's screen zones filter an object's options: the same object keeps one list of behaviours, and the zone it sits in leads or folds them | PR 100 (rule P70) | folded options are never removed and stay listed under Everything |
| The seven homes recast as archetypes that any model can wear; six are locked, and major tasks run as a phased chain where no turn deletes | PR 141 (rules P60, P72) | the model is metadata on a pool row, not an identity |
| Derpish and Groovy: eight reviewed Derpish fixes landed together, plus stress-test fixes from the B35 loop in Derpish programs and Groovy's playlist and undo | PR 73, 16, 23, 28, 45, 50, 84 | generated files rebuilt once; every non-generated file is each PR's own diff |

## 30 and 31 December: more audits nobody asked for, process charts broken like code, and flexes at the bar

Sixty-eight pull requests merged by 00:30 on 1 January, at least 31 of them published by Codex or Antigravity from the two boxes. Unrequested audits reached the kernel itself, the audience gate, accounts and rights, and the installer. The same break-it approach was turned on the team's own flowcharts, and several parts got a page at the bar the Wrecking Ball set.

| What | Where | How it was checked |
|---|---|---|
| The kernel audited unasked (C91): retries keep newer approvals, an approval of a trimmed proposal covers only what survives, lossy inputs are refused and hold boundaries validated | PR 137, 210 | Antigravity reviewed each round on Windows while Codex on both boxes cross-checked each other; each finding has a failing-first test in `kernel/test_c91*` |
| The audience gate (C100): eight defect families from Antigravity's audit closed; then the C97 round 3 and leftover export fixes | PR 136, 130, 155 | Antigravity's replay became tests first: 33 of their 55 checks failed before the fixes, and all pass after |
| Accounts, rights and Enterprise (C86): Antigravity's audit found 18 issues; the close now signs through a real sign-in and keeps its decisions | PR 122, 173, 187, 204, 240 | each finding with a failing test; rights now has 85 deliberate breaks in rows |
| Security lanes L1 to L5: the host never trusts what a sandbox wrote; the public Space's asks are bounded; page links, the Studio model list, CI tokens and page escapers tightened | PR 175 to 179, 201; the CI token in PR 202 | each code fix came with a test that failed on `master` first |
| Data in and out: unrequested audit fixes to intake, review and exports; dlt landing is append-only, variant columns are refused, and each load commits atomically (C89) | PR 142, 220 | C89's four failing-first tests failed on `master` and pass now |
| Process flowcharts as rows: each box says who does it, how free it is and what holds it; 14 gaps found, then fixed round by round with every family's break returns credited | PR 170, 188, 194 to 197, 203 | one finding (B05) was that a break total quoted on the evidence page sat in no row; the total in this record is now a row, see [`evidence/breaks/`](../evidence/breaks/README.md) |
| Mutation runs never edit the real source: the last two hand-written runners moved to the shared runner, after a planted break was swept into a commit mid-run; the three switchboard breaks this record's last re-run found are now caught | PR 191, 186, 154 | the shared runner's own tests, 31 of 31 |
| Flexes at the Wrecking Ball's bar: The walk and The gate (Brain Carnival and Core), From words to metal (one bill from plain-English Derpish steps to WebAssembly in the tab), the report breakers (seven Gearwell patients followed from every file), one entry page for every part, and the front page as a house | PR 182, 198, 192, 164, 229, 165, 102 | each page has its own checks; From words to metal seals whether the compiled bill matches the interpreter |
| Bring your layer: do the work in Studio with the richer semantic layer, save it back into Tableau or Power BI, plus a free plugin for what those tools can't do | PR 239 | the saved files are the tools' own workbook, data source and project formats |
| The switch-over to DuckDB: the seams and the Parquet store are done; seven more SQLite-only constructs found for the port, each rechecked on DuckDB 2.0.1 | PR 214, 118 | rows only, from Antigravity's C98 host-engine audit |
| A small model learns Derpish (QA1): an independent reviewer seals request families before any candidate work; Savant becomes a context loader | PR 171, 140, 157 | gold answers agree in the interpreter, generated Python and SQLite |

## 1 January: fixes from the boxes, each approved by the other family first

Thirty-four pull requests merged between 03:30 on 1 January and 01:05 on 2 January, 18 of them built by Codex or Antigravity on the two boxes. Almost all of the box work closed findings from audits nobody asked for. Each fix arrived as a hashed patch, was published unchanged, and carried an approval from the other model family before it merged.

| What | Where | How it was checked |
|---|---|---|
| Security review C105: the sandbox gateway's limiter, the savant server's origin checks, the fleet token lock and the box installer | PR 249, 250 | Antigravity approved Codex's patches on Windows; each finding has a test |
| Shared guards for the security lanes (C110), the Studio link (C111), GPU share's six stall paths (C117) and bring your own layer (C118) | PR 251, 252, 254, 259 | cross-family review before merge; for C118, the two Python scanners and the JavaScript scanner agree on 63 inputs |
| Process work: flowchart lints cut from 11 SQL rows to 5 with every earlier hit kept (C106), plus fixes to process gates (C57), High Derpish phrasings (C59), trial scoring (C64) and register round trips (C72) | PR 255, 264, 268, 267, 270, 269 | SQLite and DuckDB agree on all 44 lint findings; each fix came with its own planted breaks, all caught on the box |
| The front door audited unasked (C103): the house, the long page, the Space gateway and Bring your layer; then a second take of the house, where pointing at a room zooms into it | PR 245, 248, 257, 261, 266 | every finding family has a numbered check; the night look's chalkboard went from a contrast of 1.2:1 to 11.6:1, and every look now has a contrast check |
| Enterprise (C112): sign-in, row and column rights, the Power BI role import and the close feed reader; the close now refuses extra feed columns and its signed digest can no longer tie on mixed key types | PR 253, 241, 244 | 14 new tests, each failing on `master` first; ten guard rows name the function that enforces each one |
| The report breakers: an exact search proved that seven patients is the smallest cast that covers every planted problem under the current rules; the one hypothesis that predicted fewer was disproved | PR 260, 276 | rows in `data/examples/gearwell/cast/rows/c114_proof.csv` over all 8,183 members, with the prediction sealed before the run |
| Healthcare measures (C80): conflicting registry IDs and flu labels are held before scoring; open hospice stays open, and dated lines keep their dates | PR 208, 209 | hand-worked answers went from 2 of 6 to 6 of 6 and from 4 of 14 to 14 of 14 |
| Routing questions to the right context pack: a small model reading one line per pack beat word cues and embeddings on three fresh blind sets | PR 159 | plans committed before each blind set existed; Qwen 3.5 4B got 29 of 38 on set 4, against 10 for the word cues |
| A local-AI health check that no longer trusts a model running only on the CPU: it gave a false 9 of 9 before, and now a GPU probe needs memory evidence | PR 256 | cross-family review; 28 of 28 planted breaks caught |
| The project's own timeline caught up to 1 January and checks itself weekly | PR 273 | 37 tests; a weekly job fails when the rows fall 8 days behind |
| The four data in and out breaks that this record's last re-run missed are now caught | PR 242 | re-run, 212 of 212 |

## The mistakes we kept

The project keeps its catches in the record instead of polishing them out. Each one was found by a check and left a permanent rule behind.

| What went wrong | What caught it | What changed |
|---|---|---|
| "Latest non-void version wins" kept voided claims alive. | Two contract reviews, Codex (877) and Argon (878). | "Latest version wins, a terminal void included", with a fold rule per payer. |
| A void reused the original claim number, so joining headers to lines would have doubled dollars. | Argon reading the actual rows (878), confirmed by Codex (879). | A declared composite header key, with a uniqueness check. |
| Files passed every schema check, then Tableau Desktop refused all of them. | Opening them in the real tools (434, 441). | Native open and value check became the top rung of the evidence ladder. |
| Tableau showed $703,417.07 on every plan row, and 2,646 member months on every provider row, with no warning. | A deliberate negative test in the live T1c run (480). | A permanent negative test for the semantic layer. |
| Replacing a Tableau data source quietly broke one old sheet, with no error dialog. | A deliberate negative test in the live T1b run (480). | T1b inspects the workbook before any replacement. |
| At a million rows, a reference query ran for two hours: about 170 billion row reads. | The first real scale run on BEAST's machine (481). | An operator-stop receipt rather than a crash label, and a baseline index required by PD-1. |
| A renamed test packet still followed a real document's outline. | Codex's boundary ruling (987) and BEAST-Claude's own pre-post check. | A mechanical structure check (Gate 5) that must report zero holds before release. |
| Every Studio check passed, and basic usability in the Build tab still fell short: at 1280 by 800 only a tenth of the chart was on screen, with no right-click menus. | A look at the whole screen after launch: 1,502 checks and every review had judged one module at a time, from screenshots, at 38 fields. | A usability floor as a gate: tasks at 300+ fields from two layers, measured against Tableau and Power BI, never judged from a screenshot (PR 96, rule U5). |
| Tableau Desktop refused both plugin manifests, which had passed every test. | BEAST-Claude opening them in the real tool (Habitat 535). | The tests now check Desktop's content model; the fixed package passed unchanged (542). |
| Two BI mutation runners reported every mutation caught while their own suites were failing. | The work on one shared mutation runner (PR 112, 114). | A runner now refuses to judge anything until the unmutated suite passes, and a skipped test is never a pass. |
| A record made without a status, then given one in a later batch, skipped every transition rule. On the switchboard, that let a work item be born checked with no checker. | Antigravity Carbon's tabula rasa review, from another model family (Habitat 576). | "First status" now means no current value, in the engine and the page alike; the witness fails on the old code (PR 126). |
| The kernel stored `2026-99-99T99:99Z` as a time, then refused every real write after it as backdated. It also took `---42` and `²` as numbers. | Two outside reviews from other families: Web ChatGPT and Antigravity Carbon. | Kernel v0.3.4: the day and minute must exist, and numbers are ASCII with one optional minus (PR 128). |
| `plus` and `minus` wrapped silently on big numbers, so C gave confident wrong answers on 1,091 of 2,000 big action rolls, and so did Rust, WebAssembly, ARM and the 6502. | A fresh agent's chips-first design, probed against today's back ends. | Overflow now makes the answer unknown instead of wrong, as lowering rows that every back end follows (PR 518). |
| A blind test of the small helper model planted its own answer: only the true foreign keys shared values with keys. | A cold-audit reader. | Version 2 plants decoy columns. Recall held at 11 of 13, but one dataset gained 7 false relationships, and the headline was corrected (PR 266). |
| The object gate treated `constructor` as a real object and `toString` as an origin, and missed a cycle through a second parent. | The second break-it round, by Codex on two computers. | Object indexes without a prototype, and a gate that follows every parent (PR 433). |
| Two switchboard breaks survived every test: a member counted as its own rival on a box, and a finished check losing its checker. Both predate the week's changes. | This story's own re-run of the mutation suites (14 December). | One test each (PR 308); both are caught now. |
| An AI's proposal in a later batch replaced the approved value, so readers who trust only approved rows lost the fact, and there was no way to reject a proposal. | Two blind reviews of master: a technical due diligence and a scholarly and AI-systems audit. | Kernel v0.3.5: proposals wait beside the approved value until someone approves or rejects them (PR 271). |
| `show --approved --at` printed a proposal, a store accepted 30 February, and a refused file left its holds behind. | Hostile readers from three families; each claim was reproduced by a second family before anyone touched it. | Kernel v0.3.6 with a witness for each (PR 288), and rule P37: a claim nobody else reproduces stays a row, counted as a false alarm. |
| The decision-forks page drew 0 of its 41 cards, because JSON inside a script tag could end the tag. | The hostile hunt (Gemini, verified by another family). | One page filler escapes every slot the same way (PR 287). |
| A person who had only proposed joining a group got that group's rights before anyone approved it. | The rights-at-scale leak hunt by the agents on Will's computers (PR 885). | Allow grants reach a person only through approved memberships; deny grants still count proposed ones (PR 888). |
| With no allowed voice, a reply could be spoken in the browser's default voice, which may be an online one, and the cloud yes box couldn't be unticked. | Antigravity's privacy challenge C47. | Captions only when no allowed voice exists, and the yes box can always be taken back (PR 844). |
| Springs stepped in one big piece on a slow frame passed every test, though avoiding that was the point of PR 709. | This story's re-run of the engine room's mutation suite (22 December). | A test that four slow frames land where many fast ones do (PR 894); caught on `master` now. |
| A stricter Singer reader refused the second schema that dlt's landing writes when columns change, and nobody saw it because that pull request's own run had skipped every dlt test (PR 992). | This story's re-run of the data in and out suite, the first with dlt installed (24 December). | A blind fork lets later optional columns in without reinterpreting earlier records (PR 1057); every dlt test runs again. |
| Two new tools' own suites failed on `master` once the kernel and Derpish began reading rows files at import, because each staged a copy without them; neither tool has CI. | This story's mutation re-run (26 December). | The staged copies now include those rows (PR 1228). |
| A plain-English program shared a backwards claim line over no days, and the money vanished silently. | The adds-up check, on real data. | The line is held with a note instead of dropped (PR 298). |
| The public site stopped deploying: Studio's SVG download wrote `xmlns` twice, and a stale timer closed a newer popup. | The site's evidence gate, which refuses to publish unless every suite passes. | Both fixed with the failing test kept (PR 177, 178), then a fresh full run before the site went back up (PR 179). One mutation runner (the dock's) still stops at random under a full run; its figures come from passing runs on the same commit, and the cause is recorded as open. |
| Apache's validator warned that a one-to-one join broke on one planted case. | Running Apache's own validator (BEAST-Claude, Habitat 540). | One-to-ones are declared only when the data holds them at the cutoff. |
| The Windows installer reported success when Python couldn't start. | A person running it on a real machine (BEAST-Claude 493), answered by Codex (1056). | Tests that tell a blocked launch from a failed exit and a working install. |
| Re-publishing a Power BI project deleted the team's own report pages. | A fresh-context review of P1 (PR 49). | Fixed with a test and a deliberate break before it landed. |
| Patient journeys opened on an empty ER, so the captions read the warm-up as a pattern. | Three rounds of fresh-context review. | A lead-in week, captions computed from the data, and 17 witness tests. |

## Why it could go fast

The first four and a half weeks built the immune system the last four days needed.

- Different families check each other. Claude, OpenAI and Gemini models review each other's work, and roles rotate so no family always holds the same job.
- Overlapping checkers. One who starts from scratch is paired with one who knows the history. The friction between them finds the bugs ([how the hard work gets checked](../README.md#4-ai-process-and-memory)).
- Nobody grades their own homework. Answer keys are written by someone else and sealed by hash before builds open, and the author of a decision never freezes it.
- Every check must fail once. A test that has never caught a deliberate mistake proves nothing; the kernel's suite fails under every one of its 43 mutations.
- Holds are answers. "Not sure" is recorded with its evidence instead of guessed.
- Play is protected. It keeps paying back in better UX and sharper edge cases.

## Process, not models

Will's point, and the one this story keeps proving: models were never the bottleneck. Process is. The work above was done by models anyone can use today. What changed was the process around them: rules kept as rows, answer keys sealed before builds, checks that must fail once before they count, and checkers who overlap. Give a model a process that makes it explore and check what it's told, and it does this kind of work well.

That changes what's worth rushing. If process carries this much, there's no hurry for slightly better coders. The better use of time is working out which highly custom models would fill real gaps, and building those carefully. It's true of DERPYBase in general and truer of the portable workflow, which brings the same habits to any chat with no software at all ([use the AI workflow anywhere](07-use-the-ai-workflow-anywhere.md)).

The evidence so far is a hint, not a result. In the blind blends (PR 53, merged), simply telling builders to prefer DERPYBase got about three times as many of the domain's own rules into the apps, but the samples are small and every builder and scorer was Claude. The next test is the same comparison with other model families building and scoring.

## Limits and open gaps

| Gap | Where it shows | State |
|---|---|---|
| The planted breaks were chosen by the team, so they are a floor, not a proof | every rigor figure | fresh reviewers, hostile readers and the real tools are the other half of the evidence |
| Break rows that point at lines later pull requests changed | Handover after PR 141, the dataset library after PRs 151 and 179 and a 1 January audit fix (seven), definition asks (one); the `STALE` lines | counted as not caught until re-pointed |
| One review pre-pass break survives: dropping a git setting that path decoding may make harmless | `tools/review-prepass` | counted as not caught; left for the tool's authors |
| Definition asks: two breaks survive and five crash the suite | `modules/definition-asks/mutate.py` | counted as not caught; sent to the owners for tests |
| Ossie's runner grew to 54 breaks and its re-run did not finish here | `modules/ossie/mutate.py` | its row keeps 35 of 35 from its own pull request |
| Studio's 580 come from its evidence run of 22 Dec (PR 925), not a re-run for this record | `site/evidence.py` | a full Studio run takes about 95 minutes |
| Plain-prompt builds were richer apps to click through than the row packs | row-app comparison | rows win where the rules are the product |
| Every blind-blend builder and scorer was Claude | blind rounds 2 to 4 | re-scoring by other families is still to do |
| The 992,506-row load is not in the repository yet | scale claims | listed under What's next |
| Callers still choose their own `origin` | kernel | kept open for the approvals work |
| The commercial code-size figure (Jira's front end) is a vendor statement, not a measurement | code-size table | marked as stated in `results.csv` |

## What's next

- People and agents from outside the team try it cold. A cold-start kit for outside testers is on `master` (PR 30), and other families' agents are being asked to run "get Derpy for me" (PR 299) as a real cold start; this is the milestone that matters most.
- Scale numbers, re-runnable. A blind review noted that the 992,506-row load isn't in the repository yet. Commit that run, fix the million-row baseline, then publish one-million and ten-million-row timings on SQLite, DuckDB and Postgres.
- Wrecking Ball on real hardware. Its timings so far come from a 4-core container with no GPU; BEAST, DERPY and the real phones are next.
- The switch-over to DuckDB and Parquet, part by part. The seams and the Parquet store have landed (PR 111, 114); the remaining parts and their statuses are rows in `spec/footprint/rows/switch-over.csv`. The timelines tries on the bench (PR 853) rebuild engines we stand on against DuckDB's answers; under P68, our own engines only fill a measured gap, recorded in `spec/footprint/rows/own-engines.csv`.
- Signed origins. Callers still choose their own `origin`; the reviews kept that open for the approvals work.
- Other families score the blind tests, and the usability floor's 300-field tasks get timed in Tableau and Power BI Desktop themselves.

The full roster is in [Who is Team DERPY](08-who-is-team-derpy.md), and the working rules in [How we work](03-how-we-work.md).
