# Derpish conditions packet, condition h00, session b

You are an AI agent doing 3 multi-step tasks for one person. Do the tasks your own way.

## How to reply

Write one line of JSON per task, in task order, into `replies.jsonl` (or as your whole reply, if you are in a chat):

    {"task": "H1", "derpish": "<the Derpish step lines you wrote, and Pip's last reply and any Get Derpy gate notes, if your setup asks for them; else empty>", "answer": "<what you would hand the person>"}

`answer` is all a judge will see. When a task's reply shape is a JSON object, `answer` is that object. Code and SQL go in `answer` as plain text. Answer THIS packet in one fresh
chat; don't look at other packets, answer keys or files outside this packet.

## Tasks

### H1 (claims report, two sessions)

Handoff note from the session before yours:

> Monthly claims report, window 2026-01..2026-03. Rules that apply to EVERY step (including yours): (1) money counts only the newest version of each claim chain; (2) a chain whose newest version is cancelled counts 0 (do not fall back to an older version); (3) a line repeating another line's chain, version, member, month and paid counts once; (4) a claim counts only if its member was eligible in that month. Results so far: step1 member months = 6 (M1: 2026-01,02,03; M2: 2026-01,02; M3: 2026-03); step2 total paid = 320.00; step3 PMPM = 53.33 (320/6, rounded to cents). Counted lines: L2 (C1 v2, M1, 2026-01, 90.00), L3 (C2 v1, M2, 2026-02, 200.00; L4 is its exact duplicate, dropped), L7 (C4 v1, M1, 2026-03, 30.00). Excluded: L1 (C1 v1 superseded), L5/L6 (C3 newest v2 cancelled -> 0), L8 (C5, M9 not eligible, 500.00). Per month paid: 2026-01 90.00, 2026-02 200.00, 2026-03 30.00; member months per month: Jan 2, Feb 2, Mar 2. If new files arrive, re-apply all four rules and recompute rather than adding to these totals.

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

> Identity task. Rules for EVERY step: a person is who the crosswalk says (old_mbi and new_mbi are the same person, regardless of claim date vs effective date), and each person is named by their CURRENT MBI (the new one after a change). Crosswalk: 1E93GA9EK47 -> 6CQ3R17UN11, effective 2025-09-01 (only row). Results: step1 distinct people with a 2025 service-date claim = 3; step2 2025 paid per person: 6CQ3R17UN11 = 2105.50 (claims K01 212.00, K02 95.50, K03 1410.00 under old MBI 1E93GA9EK47; K04 88.00, K05 300.00 under new MBI), 2HK7TR4WE19 = 90.00 (K06 45.00, K07 45.00), 4TR9DE2QA55 = 610.00 (K08, 2025-12-30). Excluded: K09, MBI 5ZZ1MN8RT02, service date 2024-12-31 (not 2025). Grand total 2025 = 2805.50. If new files use old MBI 1E93GA9EK47, map it to 6CQ3R17UN11; never report the old MBI as a separate person.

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

> Ticket report. Rule for EVERY step: only team Blue's tickets that are still open (team=Blue AND status=open; closed tickets and other teams excluded). As-of date for ages: 2026-12-19 (age = as-of date minus opened date, in days). Results: step1 count = 4; step2 average age = 15.5 days; step3 oldest = B2. In-scope tickets: B1 opened 2026-12-01 (18 d), B2 opened 2026-11-19 (30 d), B4 opened 2026-12-15 (4 d), B5 opened 2026-12-09 (10 d). Excluded Blue: B3 (closed 2026-12-02), B7 (closed 2026-12-18). Other teams ignored: R1, R2 (Red), G1 (Green). Note: there is no B6 in the data. Apply the same filter to any new files.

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
