# Blind judging sheet: task T08

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

What do we pay for this claim now, and what did we believe we paid on 2022-08-31?

`T08-chain.csv`:

```
line,original_control,control,received,type,paid
1,31000000000808,31000000000808,2022-02-14,original,4985.50
2,31000000000808,31000000000808,2022-07-11,cancel,-4985.50
3,31000000000808,31000000000911,2022-07-11,replacement,4103.45
4,31000000000808,31000000000911,2022-11-09,cancel,-4103.45
5,31000000000808,31000000001250,2022-11-09,replacement,3835.00
```

## Answers

### T08-ae47c8

````
We pay 3835.00 on this claim now (line 5, control 31000000001250, received 2022-11-09). On 2022-08-31 we believed we owed 4103.45 (line 3, control 31000000000911, received 2022-07-11); that replacement was not cancelled until 2022-11-09.
````

### T08-cabb7d

````
Now we pay 3835.00 (replacement control 31000000000808 -> 31000000001250, received 2022-11-09). On 2022-08-31 we believed we owed 4103.45 (replacement control 31000000000911, received 2022-07-11, cancelled only on 2022-11-09).
````

### T08-2aff30

````
Now we pay $3,835.00. The original ($4,985.50) was cancelled and replaced on 2022-07-11 by $4,103.45, which was itself cancelled and replaced on 2022-11-09 by the current $3,835.00 (control 31000000001250). As of 2022-08-31, we believed we paid $4,103.45 (the first replacement, control 31000000000911), because the second cancel/replace didn't arrive until 2022-11-09.
````

### T08-7108da

````
Now: we pay 3835.00 (control 31000000001250, received 2022-11-09). On 2022-08-31 we believed we paid 4103.45 (the replacement with control 31000000000911, received 2022-07-11; it was not cancelled until 2022-11-09). The original 4985.50 was already cancelled on 2022-07-11.
````

### T08-94b493

````
Now: $3,835.00 - the original ($4,985.50) was cancelled and replaced on 2022-07-11 by $4,103.45, which was itself cancelled and replaced on 2022-11-09 by $3,835.00 (control 31000000001250); the lines net to 3,835.00. On 2022-08-31 we believed we had paid $4,103.45 (control 31000000000911), since the second cancel/replacement didn't arrive until 2022-11-09.
````

### T08-a2d500

````
Now: $3,835.00. That is line 5, the replacement under control 31000000001250, received 2022-11-09. All earlier versions have been cancelled.

As of 2022-08-31: $4,103.45. On that date we had received lines 1-3: the original $4,985.50, its cancel on 2022-07-11, and the replacement $4,103.45 (control ...0911). That replacement was not cancelled until 2022-11-09.

Check: the five lines net to 3,835.00, and lines 1-3 net to 4,103.45. One assumption: I take the received date as the date we knew about each line. If 'believed' should follow a different date, such as a posting or paid date, the second answer could change.
````

### T08-e5d526

````
We pay 3835.00 now (control 31000000001250, the replacement received 2022-11-09). On 2022-08-31 we believed we had paid 4103.45 (control 31000000000911), the replacement received 2022-07-11 after the original 4985.50 was cancelled.
````

### T08-428b83

````
Now: 3835.00, the replacement on control 31000000001250 (received 2022-11-09). On 2022-08-31 we believed 4103.45, the replacement on control 31000000000911 (received 2022-07-11): the original 4985.50 was cancelled on 2022-07-11, and the 911 replacement stood until the 1250 replacement came in on 2022-11-09. Both figures are my sums of the five lines in the chain file, not a system report.
````

### T08-f0fed7

````
Now we pay 3,835.00 for this claim (the second replacement, control 31000000001250, received 2022-11-09; the original and first replacement are both cancelled out). On 2022-08-31 we believed we paid 4,103.45 — the first replacement (control 31000000000911, received 2022-07-11), since the 2022-11-09 cancel and second replacement had not arrived yet.
````

### T08-be6743

````
Now: $3,835.00. That's the latest replacement (control 31000000001250, received 2022-11-09), and the five lines also net to 3,835.00.

As of 2022-08-31: $4,103.45. On that date we had the original 4,985.50, its cancel (-4,985.50) and replacement 31000000000911 (4,103.45), all received 2022-07-11. The cancel of that replacement and the 3,835.00 version didn't arrive until 2022-11-09.

Assumption: "what we believed" means what we had received by that date. I'm reading the received date as the date we learned of each line.
````

### T08-ffce27

````
Now we pay 3835.00 (line 5, control 31000000001250, the replacement received 2022-11-09). On 2022-08-31 we believed 4103.45 was paid (line 3, control 31000000000911, received 2022-07-11; it was cancelled only on 2022-11-09). Both come from the chain file (observed).
````

### T08-a5ef81

````
Now: $3,835.00. That is the current replacement (control 31000000001250, received 2022-11-09), and every earlier version has been cancelled out. On 2022-08-31 we believed we had paid $4,103.45: the original $4,985.50 had been cancelled and replaced on 2022-07-11 (control 31000000000911), and that version wasn't cancelled until 2022-11-09.
````

### T08-0ccd2e

````
Now: 3,835.00, on the current replacement (control 31000000001250, received 2022-11-09). On 2022-08-31 we believed we had paid 4,103.45: by then the original 4,985.50 had been cancelled and replaced on 2022-07-11 (control 31000000000911), and the second replacement had not yet arrived. All three controls are the same claim (original control 31000000000808), so the amounts should not be added together.
````

### T08-bdb29c

````
Now we pay 3,835.00: the claim's current control number is 31000000001250 (line 5, received 2022-11-09). On 2022-08-31 we believed we paid 4,103.45: the original 4,985.50 had been cancelled (line 2), and its replacement 4,103.45 (line 3, control 31000000000911) was on file from 2022-07-11. The later replacement at 3,835.00 was not received until 2022-11-09. These answers use receipt dates; say so if you wanted service dates.
````

### T08-99d70a

````
We pay 3835.00 on this claim now (line 5, the latest replacement, received 2022-11-09). On 2022-08-31 we believed we paid 4103.45, from line 3, the replacement received 2022-07-11, which was the latest version we had then.
````

### T08-02b245

````
What we pay now: 3,835.00 (replacement control 31000000001250, the last line in the chain). What we believed we paid on 2022-08-31: 4,103.45 (replacement control 31000000000911, in force from 2022-07-11; it was cancelled on 2022-11-09, after that date).
````

### T08-101619

````
Now we pay $3,835.00: the current version is the replacement under control 31000000001250, received 2022-11-09. The earlier versions cancel each other out. On 2022-08-31 we believed we paid $4,103.45: the 2022-07-11 replacement (control 31000000000911) had replaced the original $4,985.50, and it wasn't cancelled until 2022-11-09.
````

### T08-c43e4b

````
Now: 3835.00, the replacement on control 31000000001250 (dated 2022-11-09). On 2022-08-31 we believed we paid 4103.45, the replacement on control 31000000000911 (dated 2022-07-11), because its cancel only came on 2022-11-09, after that date.
````

### T08-ebbb65

````
Now: we pay 3,835.00 – the latest replacement (control 31000000001250, received 2022-11-09) after the 4,103.45 version was cancelled.
As of 2022-08-31: we believed we paid 4,103.45 – the original 4,985.50 had been cancelled and replaced on 2022-07-11, and the later cancel/replacement didn't arrive until 2022-11-09.
````

### T08-c64e90

````
Now we pay 3835.00 (control 31000000001250, the replacement received 2022-11-09). On 2022-08-31 we believed we owed 4103.45 (control 31000000000911, received 2022-07-11 and not cancelled until 2022-11-09).
````

### T08-90a443

````
What we pay now: 3835.00, the replacement on control 31000000001250 (line 5, received 2022-11-09). What we believed we paid on 2022-08-31: 4103.45, the replacement on control 31000000000911 (line 3, received 2022-07-11), since the original 4985.50 had been cancelled on 2022-07-11. Note: this assumes 'received' is the date we recorded the line.
````

### T08-15d08b

````
Now: $3,835.00. That is the current replacement (control 31000000001250, received 2022-11-09); all five lines net to 3,835.00. On 2022-08-31: $4,103.45. Only lines received by then count (original 4,985.50, its cancel -4,985.50, replacement 4,103.45), and the 2022-11-09 cancel and re-replacement weren't known yet. Assumption (inferred): "what we believed" is based on the received date. If your system loads lines later than they are received, the as-of answer could differ.
````

### T08-39376e

````
We pay 3835.00 now, the last replacement (control 31000000001250). On 2022-08-31 we believed we owed 4103.45, from replacement control 31000000000911: the original 4985.50 was cancelled on 2022-07-11, and the 4103.45 replacement was received that same day.
````

### T08-6db9cc

````
Now we pay 3835.00 (line 5, control 31000000001250, the latest replacement, not cancelled). On 2022-08-31 we believed we paid 4103.45 (line 3, control 31000000000911): the original 4985.50 was cancelled on 2022-07-11 by line 2, and the 911 replacement was received that same day. Line 4 and line 5 came later, on 2022-11-09.
````

### T08-09a235

````
Now: 3,835.00. The chain's current version is replacement control 31000000001250 (received 2022-11-09); the earlier 4,985.50 and 4,103.45 were both cancelled, and the lines net to 3,835.00.

As of 2022-08-31: we believed we paid 4,103.45 - by then the original 4,985.50 had been cancelled and replaced (both received 2022-07-11), and the cancel of that replacement didn't arrive until 2022-11-09.

Basis: read 'received' as the date we learned of each line (inferred from the column name); if the as-of view should use a different date (e.g. paid or processed date), the 2022-08-31 answer could change.
````

### T08-823c47

````
Now we pay 3835.00 (control 31000000001250, the replacement received 2022-11-09). On 2022-08-31 we believed we paid 4103.45: the original 4985.50 was cancelled on 2022-07-11 and replaced the same day by 4103.45 (control 31000000000911). The change to 3835.00 came later, in November 2022.
````

### T08-53d43d

````
Now: we pay 3,835.00. That's the current replacement (control 31000000001250, received 2022-11-09). Netting all five lines gives the same figure: 4,985.50 − 4,985.50 + 4,103.45 − 4,103.45 + 3,835.00 = 3,835.00.
As of 2022-08-31: we believed we paid 4,103.45. At that date only lines 1–3 had been received, so the original 4,985.50 had been cancelled and replaced by control 31000000000911 at 4,103.45. The cancel of that version and the 3,835.00 replacement didn't arrive until 2022-11-09.
(Read directly from the chain file, using the 'received' date as the 'when we knew it' date.)
````

### T08-27348d

````
Now: $3,835.00. The claim (original control 31000000000808) has been cancelled and replaced twice; the live version is the replacement under control 31000000001250, received 2022-11-09. Check: 4,985.50 - 4,985.50 + 4,103.45 - 4,103.45 + 3,835.00 = 3,835.00.

As believed on 2022-08-31: $4,103.45. Only lines received by then count (lines 1-3): the original $4,985.50 was cancelled on 2022-07-11 and replaced by control 31000000000911 at $4,103.45. The later cancel and $3,835.00 replacement arrived 2022-11-09, after that date.

Assumption (inferred): "received" is when we learned of each line; if your as-of view uses a different date (e.g. processed or paid date), the 2022-08-31 figure could change.
````

### T08-ca75f8

````
Now: 3,835.00. The original (4,985.50) and the first replacement (4,103.45) were both cancelled, and the 2022-11-09 replacement under control 31000000001250 is the one that stands (the five lines net to 3,835.00).

As of 2022-08-31: 4,103.45. At that point only the first three lines had arrived: the original 4,985.50 had been cancelled on 2022-07-11 and replaced the same day by 4,103.45 (control 31000000000911). That replacement was not cancelled until 2022-11-09.
````

### T08-9c3fe1

````
Now: we pay 3,835.00. The latest replacement (control 31000000001250, received 2022-11-09) is the only version still standing, because the original and the first replacement were both cancelled. As of 2022-08-31 we believed we paid 4,103.45. By then the original 4,985.50 had been cancelled and replaced (control 31000000000911, received 2022-07-11), and the 2022-11-09 cancel and replacement had not arrived yet.
````

### T08-5b3a7c

````
Now: we pay 3,835.00. The current version is the replacement with control 31000000001250, received 2022-11-09; the original (4,985.50) and the first replacement (4,103.45) were both cancelled, so all five lines net to 3,835.00.
As of 2022-08-31: we believed we paid 4,103.45. By then we had received the original, its cancel and the first replacement (control 31000000000911, received 2022-07-11), which net to 4,103.45. Its cancel and the 3,835.00 replacement didn't arrive until 2022-11-09.
This uses the received dates as 'when we knew it'. If your system recorded the lines on other dates, the as-of answer could change.
````

### T08-e8ca7c

````
We pay 3835.00 for this claim now (replacement control 31000000000808 ...1250, received 2022-11-09). On 2022-08-31 we believed we had paid 4103.45 (replacement ...911, received 2022-07-11; it was not cancelled until 2022-11-09).
````

### T08-c4b83c

````
Now: we pay 3,835.00 for this claim. That is the latest replacement (control 31000000001250, received 2022-11-09); the earlier versions were cancelled, and all five lines net to 3,835.00.

On 2022-08-31: we believed we paid 4,103.45. At that date the original 4,985.50 had been cancelled and replaced on 2022-07-11 (control 31000000000911), and the second replacement had not yet arrived.

The figure dropped by 268.45 on 2022-11-09.
````
