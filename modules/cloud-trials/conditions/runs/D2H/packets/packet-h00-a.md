# Derpish conditions packet, condition h00, session a

You are an AI agent doing 3 multi-step tasks for one person. Do the tasks your own way.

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
