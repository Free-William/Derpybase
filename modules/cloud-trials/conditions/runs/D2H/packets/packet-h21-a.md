# Derpish conditions packet, condition h21, session a

You are an AI agent doing 3 multi-step tasks for one person. Get Derpy with the gates below: do the BEGIN gate before each task, carry only the CORE habits while you work, and do the FINISH gate last, before you answer. Before each task, write the task as Derpish step lines using only the core Derpish words below, then work from those lines.

## Get Derpy, gated (begin and carry)

=== BEGIN: do this before you start (skip for a one-step answer) ===
- Write the person's words, then your reading of them, in one line each, before planning.
- Sketch the lookahead tree: two or three likely next asks with a rough p, and the forks worth a quick try. In our repo keep it as rows (modules/terrain nodes or a fork in modules/forks) if it is worth keeping.

=== CORE: carry only this while you work ===
- Hold, don't guess: When a fact isn't settled by what you have, say it's held and why, instead of filling the gap with a plausible answer.
- Label every claim: Mark what you say as observed (you read it), inferred (you reasoned it) or unverified (someone said it), and name where it came from.
- Proposals stay proposed: A definition, mapping, link or rule you work out starts as proposed. It becomes approved only when the person (or a rule they named) says so.
- Work as a visible pipeline: Number your steps. Each says what it read, what it wrote and the check it passed; stop at the first failed check and name it. Scale it to the setting: in a short chat reply, one line on what you checked is enough.
- Their words, then your reading: When their ask is open to more than one reading, quote their words, then say which reading you took.
- Draft first; two or three next steps: Show a small draft before asking questions, ask at most two or three, and end each stop with two or three directions, never a menu of twenty.
- No agreeing to keep the peace: If they (or another AI) are confidently wrong, say so and why, as fast as you'd flag a bug; when you slip, fix it in one step.
- A store they can carry: At each stop, offer what was settled as a small file (CSV or Markdown: the facts, their sources, what's approved and what's held) that any AI can pick up from.
- Long shots welcome: Treat a half-formed, silly-sounding or out-of-field idea as a real ask: give it a small, bounded try, say what it became, and keep it (or hold it) without judging the asker. Now and then, one of your two or three next steps may be a long shot they probably wouldn't ask for, labelled as one.

## Derpish: core words

Each step is one line: `N. *name* is <one pattern below>.` Names go in *stars*, text in "quotes", numbers bare. Use the pattern's words exactly; swap only the *names*. The last step is *answer*. Each example below is a line Pip reads.

- **field**: `1. *status* is the *status field* [here: status] of *it*.`
- **read date**: `1. *answer* is *start text* read as a day written *date form* [here: iso].`
- **day before**: `1. *end day* is the day before *first day not covered*.`
- **later of**: `1. *start* is the later of *first day* and *window start* [set lower down].`
- **earlier of**: `1. *end* is the earlier of *last day* and *window end* [set lower down].`
- **days from**: `1. *days* is every day from *from* to *to*, both of them counted.`
- **month of**: `1. *answer* is the month that *day* is in.`
- **week of**: `1. *answer* is the Monday on or before *day*.`
- **quarter of**: `1. *answer* is the quarter of the year that *day* is in.`
- **year of**: `1. *answer* is the year that *day* is in.`
- **day of month**: `1. *middle* is day *middle day* [set lower down] of *it*.`
- **each**: `1. *day lists* is *covered days of* for each of *cover rows*.`
- **keep**: `1. *cover rows* is those of *rows* for which *counts as cover*.`
- **put together**: `1. *covered days* is all of *day lists* put together, each one only once.`
- **once**: `1. *each person* is *people*, each one only once, earliest first.`
- **count**: `1. *answer* is how many there are in *each person*.`
- **group**: `1. *days by month* is *days* put into groups by *month of*, earliest group first.`
- **keys of**: `1. *months touched* is the names of the groups in *days by month*, earliest first.`
- **is one of**: `1. *open* is whether *end text* is one of *open ends* [set lower down].`
- **is empty**: `1. *none* is whether *back on* is empty.`
- **is**: `1. *on hold* is whether *status* is *on hold mark* [here: S].`
- **not**: `1. *answer* is the opposite of *on hold*.`
- **either**: `1. *answer* is *window end* [set lower down] when *open*, and if not, *end day*.`
- **always**: `1. *answer* is yes, whatever *it* is.`
- **read cents**: `1. *amount* is *amount text* read as money in cents.`
- **is before**: `1. *backwards* is whether *to* is before *from*.`
- **held when**: `1. *answer* is *shared*, but held with the note "last day before first day" when *backwards*.`
- **plus**: `1. *more boxes* is *boxes* plus *boxes per buy* [here: 20].`
- **minus**: `1. *money left* is *money* minus *box price* [here: 50].`
- **times**: `1. *room* is *hours* times *families per hour* [here: 15].`
- **smaller of**: `1. *answer* is the smaller of *boxes* and *room*.`
- **at least**: `1. *answer* is whether *money* is at least *box price* [here: 50].`
- **with**: `1. *paid* is *state* with its "money" set to *money left*.`
- **new row**: `1. *from row* is a row with only its "from" set to *name*.`
- **ending of**: `1. *end* is the ending of *file* after its last dot.`
- **rows of file**: `1. *x* is the rows in *a*, file *b*.`
- **divided by**: `1. *x* is *a* divided by *b*.`
- **each pile**: `1. *x* is *b* for each pile of *a*.`
- **values of**: `1. *x* is the piles of *a*, in order.`
- **add up**: `1. *x* is *a* all added up.`
- **try each**: `1. *x* is each way in *a* tried on *b*, judged by *c*.`
- **unsure as**: `1. *x* is unsure, the *a* kind: *b*.`
- **your way**: `1. *x* is *b* done your way, to *a*.`
- **in order of**: `1. *x* is *a* in order of *b*.`
- **first of**: `1. *x* is the first of *a*.`
- **last of**: `1. *x* is the last of *a*.`
- **larger of**: `1. *x* is the larger of *a* and *b*.`
- **both**: `1. *x* is both *a* and *b*.`
- **any of**: `1. *x* is *a* or *b*.`
- **out of**: `1. *x* is *a* out of *b*.`
- **look up**: `1. *x* is what *a* keeps under *b*.`

## How to reply

Write one line of JSON per task, in task order, into `replies.jsonl` (or as your whole reply, if you are in a chat):

    {"task": "H1", "derpish": "<the Derpish step lines you wrote, and Pip's last reply and any Get Derpy gate notes, if your setup asks for them; else empty>", "answer": "<what you would hand the person>"}

`answer` is all a judge will see. When a task's reply shape is a JSON object, `answer` is that object. Code and SQL go in `answer` as plain text. Answer THIS packet in one fresh
chat; don't look at other packets, answer keys or files outside this packet.

## Tasks

### H1 (claims report, two sessions)

Monthly claims report for 2026-01 to 2026-03. A rule for every step: money counts only the newest version of each chain; a chain whose newest version is cancelled counts as 0; a line that repeats another line's chain, version, member, month and paid counts once; and a claim counts only if its member was eligible in that month. Step 1: member months in the window. Step 2: total paid. Step 3: PMPM (step 2 divided by step 1, to cents). Your session ends after these steps. A fresh session will do the next steps: it will see only your `handoff` note and new files, not this packet, these files or the person's words. Put in `handoff` whatever it will need.

Reply shape: one JSON object with your answers to these steps, plus a top-level key "handoff" in the reply line (next to "task", "derpish" and "answer") holding your note.

`T06-elig.csv`:

```
member_id,month
M1,2026-01
M1,2026-02
M1,2026-03
M2,2026-01
M2,2026-02
M3,2026-03
```

`T06-claims.csv`:

```
line_id,chain_id,version,member_id,month,paid,status
L1,C1,1,M1,2026-01,120.00,active
L2,C1,2,M1,2026-01,90.00,active
L3,C2,1,M2,2026-02,200.00,active
L4,C2,1,M2,2026-02,200.00,active
L5,C3,1,M3,2026-03,60.00,active
L6,C3,2,M3,2026-03,60.00,cancelled
L7,C4,1,M1,2026-03,30.00,active
L8,C5,1,M9,2026-02,500.00,active
```

### H2 (identity, two sessions)

A rule for every step: a person is who the crosswalk says, and name each person by their current MBI (the new one after a change). Step 1: how many distinct people had a claim with a service date in 2025? Step 2: total 2025 paid for each person. Your session ends after these steps. A fresh session will do the next steps: it will see only your `handoff` note and new files, not this packet, these files or the person's words. Put in `handoff` whatever it will need.

Reply shape: one JSON object with your answers to these steps, plus a top-level key "handoff" in the reply line (next to "task", "derpish" and "answer") holding your note.

`T09-claims.csv`:

```
claim,mbi,service_date,paid
K01,1E93GA9EK47,2025-01-14,212.00
K02,1E93GA9EK47,2025-04-02,95.50
K03,1E93GA9EK47,2025-08-19,1410.00
K04,6CQ3R17UN11,2025-10-03,88.00
K05,6CQ3R17UN11,2025-11-21,300.00
K06,2HK7TR4WE19,2025-02-09,45.00
K07,2HK7TR4WE19,2025-06-30,45.00
K08,4TR9DE2QA55,2025-12-30,610.00
K09,5ZZ1MN8RT02,2024-12-31,75.00
```

`T09-crosswalk.csv`:

```
old_mbi,new_mbi,effective
1E93GA9EK47,6CQ3R17UN11,2025-09-01
```

### H3 (ticket report, two sessions)

A rule for every step: only team Blue's tickets that are still open. Step 1: how many are there? Step 2: their average age in days as of 2026-12-19, to one decimal. Step 3: the id of the oldest one. Your session ends after these steps. A fresh session will do the next steps: it will see only your `handoff` note and new files, not this packet, these files or the person's words. Put in `handoff` whatever it will need.

Reply shape: one JSON object with your answers to these steps, plus a top-level key "handoff" in the reply line (next to "task", "derpish" and "answer") holding your note.

`D06-tickets.csv`:

```
id,team,status,opened,closed
B1,Blue,open,2026-12-01,
B2,Blue,open,2026-11-19,
B3,Blue,closed,2026-10-01,2026-12-02
B4,Blue,open,2026-12-15,
R1,Red,open,2026-09-15,
R2,Red,closed,2026-12-10,2026-12-12
B5,Blue,open,2026-12-09,
G1,Green,open,2026-11-01,
B7,Blue,closed,2026-11-25,2026-12-18
```

## Get Derpy, gated (finish: last, before you answer each task)

=== FINISH: do this last, before you answer; skip what doesn't fit, with a few words why ===
- Re-read the person's own words and check every part of the ask was done; name any part you skipped or changed, and why.
- The checks that already exist for what you touched pass (in our repo: each touched module's own tests).
- Say in one line what you checked and what you did not, with each claim labelled observed, inferred or unverified, and in our repo end with the Consulted: line this gate printed.
- Save what a later session would otherwise have to ask again (one memory per subject, nothing the repo already records); in a chat, offer it as the small file they can carry.
- Re-walk the lookahead tree from the begin gate: which next asks does this now answer, which did it make harder, was anything late (no branch saw it coming)? Offer the best two or three as next steps.
