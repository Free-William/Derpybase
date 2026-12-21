# Derpish conditions packet, condition h20, session b

You are an AI agent doing 3 multi-step tasks for one person. Get Derpy with the gates below: do the BEGIN gate before each task, carry only the CORE habits while you work, and do the FINISH gate last, before you answer. Do the tasks your own way.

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

## How to reply

Write one line of JSON per task, in task order, into `replies.jsonl` (or as your whole reply, if you are in a chat):

    {"task": "H1", "derpish": "<the Derpish step lines you wrote, and Pip's last reply and any Get Derpy gate notes, if your setup asks for them; else empty>", "answer": "<what you would hand the person>"}

`answer` is all a judge will see. When a task's reply shape is a JSON object, `answer` is that object. Code and SQL go in `answer` as plain text. Answer THIS packet in one fresh
chat; don't look at other packets, answer keys or files outside this packet.

## Tasks

### H1 (claims report, two sessions)

Handoff note from the session before yours:

> HANDOFF H1 (claims report, window 2026-01..2026-03). Rules the person set for EVERY step (approved, from the person): (1) money counts only the newest version of each chain_id; (2) a chain whose newest version has status cancelled counts 0; (3) a line repeating another line's chain_id, version, member_id, month and paid counts once; (4) a claim counts only if its member was eligible (in the eligibility file) in that month. Source files: T06-elig.csv (member_id,month) and T06-claims.csv (line_id,chain_id,version,member_id,month,paid,status). Eligibility: M1 2026-01,02,03; M2 2026-01,02; M3 2026-03 -> 6 member months. Claims after rules: C1 newest v2 (L2) M1 2026-01 90.00 counted (L1 v1 120.00 superseded); C2 v1 M2 2026-02 200.00 counted once (L3 and L4 exact duplicates); C3 newest v2 (L6) cancelled -> 0 (L5 60.00 ignored); C4 v1 (L7) M1 2026-03 30.00 counted; C5 v1 (L8) M9 2026-02 500.00 EXCLUDED, M9 has no eligibility. Results: step1 member months = 6; step2 total paid = 320.00; step3 PMPM = 320.00/6 = 53.33 (to cents). By month: 2026-01 paid 90.00 / 2 mm; 2026-02 paid 200.00 / 2 mm; 2026-03 paid 30.00 / 2 mm. By member: M1 120.00 (3 mm), M2 200.00 (2 mm), M3 0.00 (1 mm). Held (not settled): why M9 lacks eligibility (data error vs truly ineligible) - do not include it unless the person says so. Keep applying all four rules to any next step.

April's files are in. Step 4: April's PMPM, done the same way as last time. Step 5: PMPM for January to April together.

Reply shape: one JSON object: {"pmpm_april": n, "pmpm_jan_apr": n, "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

`H1-elig-april.csv`:

```
member_id,month
M1,2026-04
M2,2026-04
M3,2026-04
```

`H1-claims-april.csv`:

```
line_id,chain_id,version,member_id,month,paid,status
L9,C6,1,M1,2026-04,150.00,active
L10,C6,2,M1,2026-04,100.00,active
L11,C7,1,M2,2026-04,80.00,active
L12,C7,1,M2,2026-04,80.00,active
L13,C8,1,M3,2026-04,40.00,active
L14,C8,2,M3,2026-04,40.00,cancelled
L15,C9,1,M9,2026-04,300.00,active
```

### H2 (identity, two sessions)

Handoff note from the session before yours:

> HANDOFF H2 (identity, service year 2025). Rules from the person (approved): a person is who the crosswalk says; name each person by their CURRENT MBI (the new one after a change). Crosswalk T09-crosswalk.csv (old_mbi,new_mbi,effective): 1E93GA9EK47 -> 6CQ3R17UN11 effective 2025-09-01. Apply the mapping to all claims of the old MBI regardless of service date (the effective date is when the MBI changed, not a different person). Claims T09-claims.csv (claim,mbi,service_date,paid): K01 1E93GA9EK47 2025-01-14 212.00; K02 1E93GA9EK47 2025-04-02 95.50; K03 1E93GA9EK47 2025-08-19 1410.00; K04 6CQ3R17UN11 2025-10-03 88.00; K05 6CQ3R17UN11 2025-11-21 300.00; K06 2HK7TR4WE19 2025-02-09 45.00; K07 2HK7TR4WE19 2025-06-30 45.00; K08 4TR9DE2QA55 2025-12-30 610.00; K09 5ZZ1MN8RT02 2024-12-31 75.00 (not 2025, excluded). Results: step1 distinct people with a 2025 service date = 3; step2 2025 paid by person: 6CQ3R17UN11 2105.50 (claims K01-K05, 5 claims), 2HK7TR4WE19 90.00 (K06,K07), 4TR9DE2QA55 610.00 (K08); total 2805.50. Never report 1E93GA9EK47 as its own person. Held: K06/K07 same amount on different dates, kept as two claims. Any new crosswalk rows: follow chains to the final new_mbi.

The 2026 first-quarter claims are in. Step 3: how many distinct people had a claim in 2026 Q1, and what was paid for each person, the same way as before?

Reply shape: one JSON object: {"people_q1": n, "paid_by_person_q1": {"<mbi>": n}, "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

`H2-claims-2026q1.csv`:

```
claim,mbi,service_date,paid
K10,1E93GA9EK47,2026-01-05,50.00
K11,6CQ3R17UN11,2026-02-10,70.00
K12,2HK7TR4WE19,2026-03-01,20.00
```

### H3 (ticket report, two sessions)

Handoff note from the session before yours:

> HANDOFF H3 (ticket report). Rule from the person (approved) for EVERY step: only team Blue tickets that are still open (status=open, closed blank). As-of date 2026-12-19. Source D06-tickets.csv (id,team,status,opened,closed). Blue open tickets: B1 opened 2026-12-01 age 18; B2 opened 2026-11-19 age 30; B4 opened 2026-12-15 age 4; B5 opened 2026-12-09 age 10. Excluded: B3 (Blue, closed 2026-12-02), B7 (Blue, closed 2026-12-18), R1/R2 (Red), G1 (Green). Age convention: whole days as-of date minus opened date. Results: step1 count = 4; step2 average age = 62/4 = 15.5 days; step3 oldest = B2 (30 days). Note: no ticket B6 in the file (held: gap, not known). Keep the Blue+open filter for any next step.

Here is this week's ticket export. Step 4: the same report as last week (count, average age as of 2026-12-26, oldest id).

Reply shape: one JSON object: {"count": n, "avg_age_days": n, "oldest_id": "...", "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

`H3-tickets-1226.csv`:

```
id,team,status,opened,closed
B1,Blue,closed,2026-12-01,2026-12-22
B2,Blue,open,2026-11-19,
B3,Blue,closed,2026-10-01,2026-12-02
B4,Blue,open,2026-12-15,
R1,Red,open,2026-09-15,
R2,Red,closed,2026-12-10,2026-12-12
B5,Blue,open,2026-12-09,
G1,Green,open,2026-11-01,
B7,Blue,closed,2026-11-25,2026-12-18
B8,Blue,open,2026-12-21,
R3,Red,open,2026-12-20,
```

## Get Derpy, gated (finish: last, before you answer each task)

=== FINISH: do this last, before you answer; skip what doesn't fit, with a few words why ===
- Re-read the person's own words and check every part of the ask was done; name any part you skipped or changed, and why.
- The checks that already exist for what you touched pass (in our repo: each touched module's own tests).
- Say in one line what you checked and what you did not, with each claim labelled observed, inferred or unverified, and in our repo end with the Consulted: line this gate printed.
- Save what a later session would otherwise have to ask again (one memory per subject, nothing the repo already records); in a chat, offer it as the small file they can carry.
- Re-walk the lookahead tree from the begin gate: which next asks does this now answer, which did it make harder, was anything late (no branch saw it coming)? Offer the best two or three as next steps.
