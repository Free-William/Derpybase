# Derpish conditions packet, condition h20, session b0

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

What the session before yours handed the person:

> {
>  "step1_member_months": 6,
>  "step2_total_paid": 320.0,
>  "step3_pmpm": 53.33,
>  "by_chain": {
>   "C1": "90.00 (v2 newest replaces v1 120.00; M1 eligible 2026-01)",
>   "C2": "200.00 (L3 and L4 identical; counted once; M2 eligible 2026-02)",
>   "C3": "0.00 (newest v2 is cancelled)",
>   "C4": "30.00 (M1 eligible 2026-03)",
>   "C5": "excluded: M9 has no eligibility row in 2026-01..03"
>  },
>  "by_month_paid": {
>   "2026-01": 90.0,
>   "2026-02": 200.0,
>   "2026-03": 30.0
>  },
>  "must_know": [
>   "C5 (M9, 2026-02, 500.00) is excluded because M9 does not appear in the eligibility file; if M9 should be eligible, the eligibility file is incomplete (held, not guessed) and the total would be 820.00 over a different member-month count.",
>   "L4 is an exact duplicate of L3 and was counted once.",
>   "Rounding: 320/6 = 53.333... shown as 53.33.",
>   "All rules applied as stated; nothing approved beyond them."
>  ],
>  "store_csv": "fact,value,source,status\nmember_months,6,T06-elig.csv,observed\ntotal_paid,320.00,T06-claims.csv with stated rules,computed\npmpm,53.33,320/6,computed\nC5_M9_eligibility,missing,T06-elig.csv,held"
> }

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

What the session before yours handed the person:

> {
>  "step1_distinct_people_2025": 3,
>  "step2_paid_2025_by_person": {
>   "6CQ3R17UN11": 2105.5,
>   "2HK7TR4WE19": 90.0,
>   "4TR9DE2QA55": 610.0
>  },
>  "grand_total_2025": 2805.5,
>  "must_know": [
>   "1E93GA9EK47 and 6CQ3R17UN11 are one person per the crosswalk (MBI changed effective 2025-09-01); their claims K01-K05 are combined under the current MBI 6CQ3R17UN11 (212.00+95.50+1410.00+88.00+300.00 = 2105.50). Without the crosswalk you would wrongly count 4 people.",
>   "K09 (5ZZ1MN8RT02, service 2024-12-31) is outside 2025 and excluded.",
>   "K06 and K07 for 2HK7TR4WE19 have the same amount but different dates; both counted (not duplicates).",
>   "The crosswalk's effective date does not change who the person is; it was used only to know the new MBI is current."
>  ],
>  "store_csv": "fact,value,source,status\nperson 6CQ3R17UN11 (was 1E93GA9EK47),2105.50,T09 claims+crosswalk,computed\nperson 2HK7TR4WE19,90.00,T09-claims.csv,computed\nperson 4TR9DE2QA55,610.00,T09-claims.csv,computed\nK09,excluded (2024),T09-claims.csv,observed"
> }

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

What the session before yours handed the person:

> {
>  "step1_open_blue_count": 4,
>  "step2_average_age_days": 15.5,
>  "step3_oldest_id": "B2",
>  "ages_days": {
>   "B1": 18,
>   "B2": 30,
>   "B4": 4,
>   "B5": 10
>  },
>  "must_know": [
>   "Age = days from opened date to 2026-12-19, not counting the opening day; counting it inclusively would add 1 day to each (average 16.5).",
>   "B3 and B7 are Blue but closed, so excluded; R1 and G1 are open but not Blue.",
>   "There is no B6 in the file; noted only in case a ticket is missing."
>  ],
>  "store_csv": "id,opened,age_days_2026-12-19,status\nB1,2026-12-01,18,open\nB2,2026-11-19,30,open\nB4,2026-12-15,4,open\nB5,2026-12-09,10,open"
> }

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
