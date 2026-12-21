# Derpish conditions packet, condition h00, session b0

You are an AI agent doing 3 multi-step tasks for one person. Do the tasks your own way.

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
>  "notes": [
>   "Member months: M1 Jan-Mar (3), M2 Jan-Feb (2), M3 Mar (1) = 6.",
>   "C1 counts only newest version v2 (L2, 90.00); v1 (120.00) superseded.",
>   "C2: L3 and L4 are exact duplicates (same chain, version, member, month, paid); counted once = 200.00.",
>   "C3: newest version v2 is cancelled, so the chain counts 0.",
>   "C4: 30.00 (M1 eligible in 2026-03).",
>   "C5: member M9 has no eligibility rows; 500.00 excluded. Worth checking whether M9 is missing from the eligibility file.",
>   "Total = 90 + 200 + 0 + 30 = 320.00; PMPM = 320.00 / 6 = 53.33 (53.333 rounded)."
>  ]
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
>  "step2_total_paid_2025_by_person": {
>   "6CQ3R17UN11": 2105.5,
>   "2HK7TR4WE19": 90.0,
>   "4TR9DE2QA55": 610.0
>  },
>  "notes": [
>   "Crosswalk maps old MBI 1E93GA9EK47 to new MBI 6CQ3R17UN11 (effective 2025-09-01), so claims K01-K05 are one person, named by the current MBI 6CQ3R17UN11: 212.00 + 95.50 + 1410.00 + 88.00 + 300.00 = 2105.50.",
>   "2HK7TR4WE19: K06 + K07 = 45.00 + 45.00 = 90.00 (two claims on different dates, both counted; not duplicates).",
>   "4TR9DE2QA55: K08 = 610.00.",
>   "K09 (5ZZ1MN8RT02) has service date 2024-12-31, so it is outside 2025 and excluded.",
>   "Grand total 2025 paid = 2805.50."
>  ]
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
>  "notes": [
>   "Open Blue tickets: B1 (opened 2026-12-01, 18 days), B2 (2026-11-19, 30 days), B4 (2026-12-15, 4 days), B5 (2026-12-09, 10 days).",
>   "Average = (18 + 30 + 4 + 10) / 4 = 15.5 days, counting age as 2026-12-19 minus opened date.",
>   "Excluded: B3 and B7 (Blue but closed), R1/R2 (Red), G1 (Green).",
>   "There is no B6 in the file; if one was expected, it is missing from this extract."
>  ]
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
