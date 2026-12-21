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
>  "notes": "Member months: M1 has 3 (Jan-Mar), M2 has 2 (Jan-Feb), M3 has 1 (Mar), total 6. Paid by chain, newest version only: C1 v2 = 90.00 (M1, 2026-01); C2 v1 = 200.00 (M2, 2026-02; L3 and L4 are the same line repeated, so counted once); C3 newest v2 is cancelled = 0.00; C4 v1 = 30.00 (M1, 2026-03); C5 = 0.00 because member M9 has no eligibility in 2026-02. Total 90 + 200 + 0 + 30 + 0 = 320.00. PMPM = 320.00 / 6 = 53.333..., rounded to 53.33. Please know: C5 (L8, 500.00) is excluded only because M9 is not in the eligibility file; if M9 is eligible in a source not given here, the total would change. Eligibility was taken exactly as the two files show it."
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
>  "step1_distinct_people_with_2025_claim": 3,
>  "step2_paid_2025_by_person": [
>   {
>    "current_mbi": "6CQ3R17UN11",
>    "paid_2025": 2105.5,
>    "claims": [
>     "K01",
>     "K02",
>     "K03",
>     "K04",
>     "K05"
>    ],
>    "note": "old MBI 1E93GA9EK47 is linked to 6CQ3R17UN11 by the crosswalk; K01-K03 are under the old MBI and counted for this person"
>   },
>   {
>    "current_mbi": "2HK7TR4WE19",
>    "paid_2025": 90.0,
>    "claims": [
>     "K06",
>     "K07"
>    ]
>   },
>   {
>    "current_mbi": "4TR9DE2QA55",
>    "paid_2025": 610.0,
>    "claims": [
>     "K08"
>    ]
>   }
>  ],
>  "notes": "K09 (service date 2024-12-31) is outside 2025 and is excluded. 5ZZ1MN8RT02 has no 2025 claims and is not counted. The crosswalk's effective date is 2025-09-01, but the rule says a person is who the crosswalk says, so K01-K03 (service dates before 2025-09-01) are still assigned to the same person. If you want claims before the effective date kept under the old MBI, the step 1 count stays 3 but step 2 for that person would split into two figures."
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
>  "step1_open_blue_tickets": 4,
>  "step2_avg_age_days_as_of_2026-12-19": 15.5,
>  "step3_oldest_id": "B2",
>  "notes": "Open Blue tickets: B1 (opened 2026-12-01, age 18 days), B2 (2026-11-19, age 30 days), B4 (2026-12-15, age 4 days), B5 (2026-12-09, age 10 days). Sum 62 / 4 = 15.5. Closed Blue tickets B3 and B7 and all non-Blue tickets are excluded."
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
