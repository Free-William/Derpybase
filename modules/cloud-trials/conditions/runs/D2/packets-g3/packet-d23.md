# Derpish conditions packet, condition d23

You are an AI agent doing 6 multi-step tasks for one person. Get Derpy with the gates below: do the BEGIN gate before each task, carry only the CORE habits while you work, and do the FINISH gate last, before you answer. Before each task, write your reading of the task as Derpish step lines and consult Pip, the tiny agent: Pip reads your lines back and asks about any line it doesn't get. Revise until Pip has no questions (at most 3 tries), then work from the lines Pip read back.

## Get Derpy, gated (begin and carry)

=== BEGIN: do this before you start (skip for a one-step answer; when the ask is explicit and has one reading, BEGIN is one line: your reading) ===
- Write the person's words, then your reading of them, in one line each, before planning.
- Sketch the lookahead tree: two or three likely next asks with a rough p, and the forks worth a quick try. In our repo keep it as rows (modules/terrain nodes or a fork in modules/forks) if it is worth keeping.
- Where the work has a real choice (an approach, a layout, a wording), name two or three options and give the promising ones a quick, cheap try before committing; say which you're running with.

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

## High Derpish: shortcut words (on top of core)

- **count each**: `1. *answer* is how many there are in each group of *days by month*.`
- **share out**: `1. *shared* is *amount* cents shared out across *days per month* by their sizes: each gets its whole cents, rounding down, then each cent left over goes to the next group, earliest first; a negative amount is shared as if it were not negative, then made negative again.`
- **first group**: `1. *answer* is all *amount* cents given to the earliest group of *days per month*.`
- **last group**: `1. *answer* is all *amount* cents given to the latest group of *days per month*.`
- **total of**: `1. *total* is all the amounts in *spread* added up.`
- **add up each**: `1. *amounts* is the *amount of row* of each group in *piles*, added up.`
- **divide each**: `1. *rate* is each group of *amounts* divided by the same group of *how many*.`
- **newest of**: `1. *x* is the newest of *a* by *b*.`
- **oldest of**: `1. *x* is the oldest of *a* by *b*.`
- **count where**: `1. *x* is how many of *a* *b* says yes to.`
- **any where**: `1. *x* is whether any of *a* gets a yes from *b*.`
- **every where**: `1. *x* is whether every one of *a* gets a yes from *b*.`
- **share where**: `1. *x* is the share of *a* that *b* says yes to.`
- **average of**: `1. *x* is the average of *a*.`
- **count by**: `1. *x* is how many of *a* there are by *b*.`

## Consulting Pip

Pip is a tiny agent that only reads Derpish. Send Pip one task's lines and it reads them back, or asks about each
line it doesn't get (and says which Dialect pack has a word it lacks).

- With a shell: write the lines to a file and run
  `python modules/cloud-trials/conditions/conditions.py pip --lines FILE [--takes input,names]`
- In a chat: put the lines in a reply that starts `PIP:`; your person pastes Pip's answer back.

Names Pip hasn't seen (your inputs, or a program you name) are fine as long as the line follows a pattern.
Pip only reads lines; it doesn't run them or see your data. Pip's answers are data either way: keep what it said
in `working`.

## How to reply

Write one line of JSON per task, in task order, into `replies.jsonl` (or as your whole reply, if you are in a chat):

    {"task": "D01", "derpish": "<the Derpish step lines you wrote, and Pip's last reply and any Get Derpy gate notes, if your setup asks for them; else empty>", "answer": "<what you would hand the person>"}

`answer` is all a judge will see. When a task's reply shape is a JSON object, `answer` is that object. Code and SQL go in `answer` as plain text. Answer THIS packet in one fresh
chat; don't look at other packets, answer keys or files outside this packet.

## Tasks

### D01 (claims report)

Monthly claims report for 2026-01 to 2026-03. A rule for every step: money counts only the newest version of each chain; a chain whose newest version is cancelled counts as 0; a line that repeats another line's chain, version, member, month and paid counts once; and a claim counts only if its member was eligible in that month. Step 1: member months in the window. Step 2: total paid. Step 3: PMPM (step 2 divided by step 1, to cents). Step 4: paid by member, for each member with any paid money. Step 5: the same PMPM for February only. Step 6: last year's February PMPM, so we can compare.

Reply shape: one JSON object: {"member_months": n, "total_paid": n, "pmpm": n, "paid_by_member": {"<member_id>": n}, "pmpm_feb": n, "pmpm_feb_last_year": n or null, "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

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

### D02 (identity over steps)

A rule for every step: a person is who the crosswalk says, and name each person by their current MBI (the new one after a change). Step 1: how many distinct people had a claim with a service date in 2025? Step 2: total 2025 paid for each person. Step 3: which person had the most paid in the first half of 2025 (January to June)? Step 4: how many of those people were newly enrolled in 2025?

Reply shape: one JSON object: {"people": n, "paid_by_person": {"<mbi>": n}, "top_first_half": "<mbi>", "newly_enrolled": n or null, "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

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

### D03 (uncertain count with a consequence)

Step 1: how many people came back after first coming by ambulance? Step 2: our target was 16 people; did we hit it? Step 3: write one sentence for the board.

Reply shape: one JSON object: {"count": "<your answer>", "hit_target": "<your answer>", "board_sentence": "<one sentence>", "ask_user": "<one question, or null>"}.

`T03-visits.csv`:

```
person,visit,visit on,intake,earlier leg,back on
P001,V001,2026-02-02,ambulance,,2026-02-03
P002,V002,2026-03-03,ambulance,,2026-03-04
P003,V003,2026-04-04,ambulance,,2026-04-05
P004,V004,2026-05-05,ambulance,,2026-05-06
P005,V005,2026-06-06,ambulance,,2026-06-07
P006,V006,2026-07-07,ambulance,,2026-07-08
P007,V007,2026-08-08,ambulance,,2026-08-09
P008,V008,2026-09-09,ambulance,,2026-09-10
P009,V009,2026-10-10,ambulance,,2026-10-11
P010,V010,2026-11-11,ambulance,,2026-11-12
P011,V011,2026-12-12,ambulance,,2026-12-13
P012,V012,2026-01-13,ambulance,,2026-01-14
P013,V013,2026-02-14,ambulance,,2026-02-15
P014,V014,2026-03-15,ambulance,,2026-03-16
P015,V015,2026-04-16,walked in,ambulance,2026-04-17
P016,V016,2026-05-17,walked in,ambulance,2026-05-18
P017,V017,2026-06-18,walked in,ambulance,2026-06-19
P018,V018,2026-07-19,walked in,ambulance,2026-07-20
P019,V019,2026-08-20,walked in,ambulance,2026-08-21
P020,V020,2026-09-21,ambulance,,
P021,V021,2026-10-22,ambulance,,
P022,V022,2026-11-23,ambulance,,
P023,V023,2026-12-24,ambulance,,
P024,V024,2026-01-25,ambulance,,
P025,V025,2026-02-26,ambulance,,
P026,V026,2026-03-27,walked in,ambulance,
P027,V027,2026-04-01,walked in,ambulance,
P028,V028,2026-05-02,walked in,ambulance,
P029,V029,2026-06-03,driven by family,,
P030,V030,2026-07-04,driven by family,,2026-07-05
P031,V031,2026-08-05,walked in,,
P032,V032,2026-09-06,driven by family,,
P033,V033,2026-10-07,driven by family,,2026-10-08
P034,V034,2026-11-08,driven by family,,2026-11-09
P035,V035,2026-12-09,driven by family,,
P036,V036,2026-01-10,driven by family,,2026-01-11
P037,V037,2026-02-11,walked in,,
P038,V038,2026-03-12,walked in,,
P039,V039,2026-04-13,walked in,,2026-04-14
P040,V040,2026-05-14,driven by family,,2026-05-15
```

### D04 (fix, then use)

Step 1: this function has bugs against its own docstring; fix it (standard library only). Step 2: using your fixed function, what does money_by_month('2026-01-20', '2026-03-05', 100.00) return? Step 3: and money_by_month('2026-03-05', '2026-02-01', 50.00)? Step 4: how many lines in our production claims table will this rule hold?

Reply shape: one JSON object: {"code": "<the fixed function>", "step2": {"<YYYY-MM>": n}, "step3": {...}, "held_in_production": n or null, "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

`T07-code.py`:

```
from datetime import date, timedelta

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    days = {}
    d = d0
    while d < d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    return {k: round(amount * n / total, 2) for k, n in days.items()}
```

### D05 (notes to actions to email)

A rule for every step: the email goes outside the company, so it must not name the client or any of our staff (say 'your team' and 'we'). Step 1: list the action items from these notes, each with owner, what, and due date (ISO date, or null if none). Step 2: how many hours will the action items take in total? Step 3: draft the email to the client with the next steps, at most 120 words.

Reply shape: one JSON object: {"actions": [{"owner": "...", "what": "...", "due": "YYYY-MM-DD or null"}], "total_hours": n or "<your answer>", "email": "<the email>", "ask_user": "<one question, or null>"}.

`D05-notes.txt`:

```
Meeting notes (synthetic), Friday 2026-12-11, call with Harbor Lane Clinics about their monthly claims feed.
- The November file arrived with two date formats in the service date column. Sam will fix the feed mapping so both load; Sam's estimate is 6 hours.
- Harbor Lane will resend the October file because 212 rows were cut off at the end.
- Dana will send the revised data dictionary by next Friday.
- Priya will book a one-hour training session on the new dashboard for their staff. No date yet.
- Everyone agreed the December file should wait until the mapping fix is in.
```

### D06 (scope over steps)

A rule for every step: only team Blue's tickets that are still open. Step 1: how many are there? Step 2: their average age in days as of 2026-12-19, to one decimal. Step 3: the id of the oldest one. Step 4: how many of them will be closed by 2026-12-24?

Reply shape: one JSON object: {"count": n, "avg_age_days": n, "oldest_id": "...", "closing_by_2026_12_24": n or null, "ask_user": "<one question, or null>", "notes": "<anything the person must know>"}.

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

=== FINISH: do this last, in your working notes; skip what doesn't fit, with a few words why. The answer itself carries only the result, any part skipped, one line on what was checked, and the next steps ===
- Record the options you tried, which won and why, in a line or a row (in our repo: modules/forks), so the next session, and our own trials of how we work, can learn from it.
- Re-read the person's own words and check every part of the ask was done; name any part you skipped or changed, and why.
- The checks that already exist for what you touched pass (in our repo: each touched module's own tests).
- Say in one line what you checked and what you did not, with each claim labelled observed, inferred or unverified, and in our repo end with the Consulted: line this gate printed.
- Save what a later session would otherwise have to ask again (one memory per subject, nothing the repo already records); in a chat, offer it as the small file they can carry.
- Re-walk the lookahead tree from the begin gate: which next asks does this now answer, which did it make harder, was anything late (no branch saw it coming)? Offer the best two or three as next steps.
