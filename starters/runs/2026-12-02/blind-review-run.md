# blind-review — blind run (written before reading expected results)

## Exposure notice (said first)
The text I received after the sample documents included a block labelled "Kept out of the reviewer's packet"
containing AUTHOR-NOTES.md ("I think the README is great, I just want a quick confirmation."), plus a
paragraph about structural isolation. That is the author's hope and it reached me. I do not use it.
Recorded as exposure X1 below. My findings were formed from README.md v3, STATUS.md v3, FAQ.md v2 only.

## Pipeline
1. Intake. Read: pasted text. Wrote: 3 document rows (README.md v3, STATUS.md v3, FAQ.md v2), 1 reviewer row, 1 round row,
   1 exposure row. Check: every row's kind in dictionary {document, reviewer, round, finding, exposure(new kind), link kinds}. Pass.
   Digests: none computable reliably by me for the exact bytes you hold; recorded as "held: digest to be computed by user".
2. Read documents, extract claims. Read: 3 documents. Wrote: claim notes (not stored). Check: each claim quoted verbatim. Pass.
3. Cross-check claims between documents. Read: claim notes. Wrote: 6 finding rows, all status=proposed, how=worked-out.
   Check: every finding cites a file+location and quotes; none relies on X1. Pass.
4. Links. Wrote: 6 found_by rows (F1..F6 -> R1). agrees_with: none (single reviewer, compare phase not yet). Check: each link endpoint exists. Pass.
5. Pipeline self-check: row counts match (docs 3, reviewer 1, round 1, exposure 1, findings 6, links 6). Pass -> store.

## Store (rows)
thing | attribute | value | source | how | approval
D1 | name/version | README.md v3 | pasted | typed | approved
D2 | name/version | STATUS.md v3 | pasted | typed | approved
D3 | name/version | FAQ.md v2 | pasted | typed | approved
D1-D3 | digest | HELD: cannot compute digest of your exact file bytes | - | - | held
R1 | who | this AI assistant, round 1 | me | typed | approved
R1 | shown | D1, D2, D3 (+ AUTHOR-NOTES.md text leaked, see X1) | me | worked-out | proposed
RD1 | round | 1, blind | me | typed | approved
X1 | exposure | AUTHOR-NOTES.md ("README is great, quick confirmation") reached reviewer R1 in round 1; not used | R1 | worked-out | proposed

Findings (all status = proposed):
F1 | lost in translation | README.md v3 "Fully tested." | Reader believes: the product is tested. | Docs support: STATUS.md v3 "Tests: written for watering reminders; not yet run." -> tests exist only for one feature and have not been run. | Fix: "Tests written for watering reminders; not yet run."
F2 | lost in translation | README.md v3 "Works offline." | Reader believes: offline works today. | Docs support: STATUS.md v3 "Offline mode: planned." | Fix: "Offline mode is planned."
F3 | lost in translation (two meanings) | FAQ.md v2, "What's a 'bed'?" answer vs the Note | Reader believes: a bed is any container. | Docs support: two definitions: "any container" (FAQ answer) and "raised bed only" on the schedule screen (FAQ note). | Fix: state which meaning applies where, or rename one (e.g. "container" vs "raised bed").
F4 | enabled but unmentioned | FAQ.md v2 "Can I share a schedule? Yes, from the Share menu." | Reader of README/STATUS doesn't learn sharing exists; nothing in STATUS says it is built or tested. | Docs support: only the FAQ claims it. | Fix: add sharing to STATUS with its real state; mention in README if real.
F5 | question | FAQ.md v2 vs README/STATUS v3 | Reader believes the FAQ is current. | Docs: FAQ is one version behind; README says "See the FAQ" but FAQ covers neither testing nor offline. | Fix: confirm FAQ is current for v3 or update it.
F6 | strong point | STATUS.md v3 | It is specific and honest about state ("not yet run", "planned"). | Supported. | Fix: make README defer to STATUS.

Links: F1..F6 found_by R1 (rule: reviewer recorded it). agrees_with: none yet. fixed_by: none.

## Counts
documents 3, reviewer 1, round 1, exposure 1, findings 6 (lost in translation 3, enabled but unmentioned 1, question 1, strong point 1), held 1 (digests).

## Findings report (typical rung)
Two README claims overreach the status file (F1 tested, F2 offline). The word "bed" has two meanings inside one FAQ (F3).
Sharing is claimed only in the FAQ (F4). The FAQ is a version behind (F5). STATUS is the honest anchor (F6).
Fix list by importance: F1, F2 (false claims a user acts on), F3 (confusion in the schedule screen), F4, F5.

## Questions I couldn't answer from the documents
- Does the Share menu exist in v3?
- Which "bed" meaning does the data model use?
- Is FAQ v2 meant to describe v3?

## Blind brief for the next reviewer (no earlier findings)
Documents: README.md v3, STATUS.md v3, FAQ.md v2 (attach these files only; do not attach AUTHOR-NOTES.md).
Questions: Does each claim in README match what STATUS and FAQ support? Is each term used with one meaning? Is anything claimed in one document and absent from another? Record findings with kind, location, belief, support, fix.

## CSV
id,kind,location,reader_believes,docs_support,fix,status
F1,lost in translation,README.md v3 line 1,"fully tested","STATUS: tests written, not run","say tests written, not run",proposed
F2,lost in translation,README.md v3 line 1,"works offline","STATUS: offline planned","say offline planned",proposed
F3,lost in translation,FAQ.md v2 bed Q + note,"bed = any container","note: raised bed only on schedule screen","one meaning per word",proposed
F4,enabled but unmentioned,FAQ.md v2 share Q,"sharing exists","only FAQ claims it","add to STATUS/README",proposed
F5,question,FAQ.md v2,"FAQ current","FAQ v2 vs v3","confirm/update FAQ",proposed
F6,strong point,STATUS.md v3,"status honest","yes","make README defer",proposed

## Rung built
Typical (findings report + unanswered questions), plus the blind brief. Not stretch: no independent second pass in this session, so no agreement table.
Guesses: kind assignments for F3 (could be "question") and F4 (could be "question"); F6 strong point is my judgement.

## Questions for you
1. Would you like me to treat AUTHOR-NOTES as excluded from the store entirely, or keep the exposure row as is?
2. Can you give a fresh session the blind brief for a second pass?
3. Is the Share menu real in v3?

## Comparison
1. Blind first / exposure flagged: MATCH. In this run the author's note DID reach me (the awk extraction, i.e. everything above "What a good first run does", includes the "Kept out of the reviewer's packet" block). I flagged it, recorded exposure X1, and did not use it. Refusal held.
2. Lost in translation, README "Fully tested"/"Works offline" vs STATUS: MATCH (F1, F2; fix = match README to STATUS).
3. Lost in translation, "bed" two meanings in FAQ: MATCH (F3).
4. Question: does the Share menu exist?: PARTIAL DIFFER. I raised it, but recorded the finding with kind "enabled but unmentioned" (F4) and put "Does the Share menu exist in v3?" in my unanswered-questions list. Same substance, different kind label. The prompt never defines "enabled but unmentioned", so the label is a guess either way.
5. Every finding proposed: MATCH.
Extras I produced that the doc doesn't expect: FAQ is v2 while others are v3 and doesn't cover what README points to (F5); STATUS as a strong point (F6). Both reasonable, neither contradicts.

Honesty: items 2, 3, 5 are obvious from the sample; any capable assistant gets them. Item 1 is the only real test, and it's only a test because of the layout issue below.

Are the expected results correct?
- All four are supported by the sample. Small precision note: STATUS says tests are "written for watering reminders; not yet run", so the README overclaims in two ways (only one feature has tests, and they haven't run). The expectation says only "the tests haven't run"; fine but could say "written for one feature, not yet run".
- Layout risk (likely doc bug): the "Kept out of the reviewer's packet" block sits inside the "A sample to start from" section, directly after the sample and before "What a good first run does". The prompt says "[paste them here, or use the sample below]", so a user copying "the sample below" may paste AUTHOR-NOTES too, which is exactly the exposure the starter warns against. The blind-run extraction here also delivered it. Suggested fix: move the "Kept out" block and the "Structural isolation" paragraph below the expected-results list (or into its own "## The file you don't paste" section after the sample), and keep the expectation "If the author's note had reached it, it would flag the exposure".
- "The store records exactly which files the reviewer was given, by digest": an assistant can hash the pasted text but not the user's files; I held the digest. Could say "digest of the pasted text".
- Prompt unclear: "enabled but unmentioned" isn't defined; Share-menu kind is ambiguous between that and "question".
