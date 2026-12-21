# Derpish conditions packet, condition h01, session b

You are an AI agent doing 3 multi-step tasks for one person. Before each task, write the task as Derpish step lines using only the core Derpish words below, then work from those lines.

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

Handoff note from the session before yours:

> Claims report 2026-01..2026-03 (files T06-elig.csv: member_id,month; T06-claims.csv: line_id,chain_id,version,member_id,month,paid,status). Rules for every step: money counts only the newest version of each chain_id; if the newest version is cancelled the chain counts 0; a line repeating another's chain, version, member, month and paid counts once; a claim counts only if its member is in the elig file for that month. Results: step1 member months = 6 (M1 Jan/Feb/Mar, M2 Jan/Feb, M3 Mar). step2 total paid = 320.00 (C1 v2 M1 Jan 90.00; C2 v1 M2 Feb 200.00 counted once though lines L3/L4 duplicate; C3 newest v2 cancelled = 0; C4 v1 M1 Mar 30.00; C5 M9 Feb 500.00 excluded, M9 not eligible). step3 PMPM = 320.00/6 = 53.33. By month: Jan 90.00 / 2 mm; Feb 200.00 / 2 mm; Mar 30.00 / 2 mm. Apply the same rules to any new files.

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

> Identity rule for every step: a person is who the crosswalk says; name each person by their current MBI. Crosswalk (T09-crosswalk.csv): old 1E93GA9EK47 -> new 6CQ3R17UN11, effective 2025-09-01, so claims under either MBI are the same person, named 6CQ3R17UN11 (all their claims, before and after the effective date). Claims file T09-claims.csv (claim,mbi,service_date,paid). Results for service dates in 2025: 3 distinct people. Paid 2025: 6CQ3R17UN11 = 2105.50 (K01 212.00, K02 95.50, K03 1410.00 under old MBI; K04 88.00, K05 300.00 under new); 2HK7TR4WE19 = 90.00 (K06, K07, two separate claims of 45.00); 4TR9DE2QA55 = 610.00 (K08). Excluded: K09 (5ZZ1MN8RT02, service 2024-12-31, not 2025). Total 2025 paid 2805.50. Apply the crosswalk to any new files before counting or summing.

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

> Ticket report from D06-tickets.csv (id,team,status,opened,closed). Rule for every step: only team Blue tickets whose status is still open. Those are B1 (opened 2026-12-01, age 18), B2 (2026-11-19, age 30), B4 (2026-12-15, age 4), B5 (2026-12-09, age 10); age = days from opened to the as-of date 2026-12-19. Results: count 4; average age 15.5 days (62/4, one decimal); oldest B2. Excluded: B3 and B7 (Blue but closed), R1/R2 (Red), G1 (Green). Keep the same filter and as-of date 2026-12-19 unless told otherwise.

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
