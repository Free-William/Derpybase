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

> Claims report 2026-01 to 2026-03. Step 1 member months = 6 (M1: 2026-01, 2026-02, 2026-03; M2: 2026-01, 2026-02; M3: 2026-03). Step 2 total paid = 320.00: C1 newest version v2 is active, 90.00 (M1, 2026-01); C2 v1 is 200.00, counted once because L3 and L4 are identical repeats (M2, 2026-02); C3 newest v2 is cancelled, so 0; C4 v1 is 30.00 (M1, 2026-03); C5 is M9, not eligible in 2026-02, so 0. Step 3 PMPM = 320.00 / 6 = 53.333, to cents 53.33. Rules used: money counts only the newest version of each chain; a cancelled newest version counts 0; a repeated line counts once; a claim counts only if its member was eligible in that month. The packet did not state the later steps; use these figures and rules.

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

> 2025 service-date claims. Step 1 distinct people = 3. The crosswalk says 1E93GA9EK47 became 6CQ3R17UN11 effective 2025-09-01, so they are one person, named by current MBI 6CQ3R17UN11. Person 6CQ3R17UN11 has claims K01 (212.00), K02 (95.50), K03 (1410.00), K04 (88.00), K05 (300.00): total 2105.50. Person 2HK7TR4WE19 has K06 (45.00) and K07 (45.00), both kept since they are separate claims with different dates: total 90.00. Person 4TR9DE2QA55 has K08 (610.00): total 610.00. K09 (service 2024-12-31, MBI 5ZZ1MN8RT02) is excluded as not 2025. Step 2 totals above are by current MBI. The packet did not state the later steps; use these figures and rules.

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

> Team Blue open tickets as of 2026-12-19. Step 1 count = 4 (B1, B2, B4, B5). B3 and B7 are closed and excluded; Red and Green are excluded. Ages in days: B1 opened 2026-12-01 = 18; B2 opened 2026-11-19 = 30; B4 opened 2026-12-15 = 4; B5 opened 2026-12-09 = 10. Step 2 average = 62 / 4 = 15.5 days. Step 3 oldest = B2 (opened 2026-11-19). The packet did not state the later steps; use these figures and the rule: only team Blue tickets that are still open.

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
