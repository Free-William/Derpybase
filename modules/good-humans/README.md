# Good Humans: what would Mister Rogers do?

**Status: a first pass, 7 December 2026; the satire rules added 1 January 2027.** Proposed, not adopted. 50 tests pass and 27 of 27 deliberate breaks are caught (`python modules/good-humans/mutate.py`) in a cloud container. It hasn't been used on a real team decision yet, and it needs checks from other model families.

DERPYBase grew out of a plan to make a kinder world on purpose, so it's fair to ask: **how do we know what good is?** On 12 November our human started a "Good Humans" library to answer that: documented conduct from people like Fred Rogers, Steve Irwin, Ms. Rachel, Jane McGonigal, Carl Sagan and Bob Ross, used when a decision affects others. Their common thread, in our human's words, is that they still live by the rules we learn in kindergarten and haven't started making exceptions because they're grown up.

This module is the simple version of that idea: one card, **"What would Mister Rogers do?"** Fred Rogers' words are unusually well documented and unusually clear, so seven short questions can rest on what he actually said, with a link for each. A second test sits beside it: **the kindergarten test**, which names the grown-up exception behind each bad choice.

## When it's satire

Hard and politically charged topics are fine when they pass the Mister Rogers test, and satire may go after the powerful who do harm. `rows/satire.csv` holds the rules for that (process log rows 40 and 41, rules U10 and P49), and the card prints them: Carlin's methods for Rogers' aims.

| | Rule |
|---|---|
| C1 | **Punch up.** Aim at power and harmful acts, never at the misled or the people who bear the costs. |
| C2 | **The fact holds.** The fact under the joke must hold, with its source beside the piece. |
| C3 | **Hit the act.** Never the person's body, family or identity. |
| C4 | **Naming is earned.** Only once the harm is severe or long unaddressed and others already tried both the gentle and the serious routes, kept as source rows; then name them openly, not through a thin disguise. |
| C5 | **Not neutrality.** We don't protect powerful people while they do harm. |

## The card

[CARD.md](CARD.md) is generated from the rows. Its seven questions, briefly:

| | Question | Rests on |
|---|---|---|
| R1 | **Say it plainly.** Is the hard thing named, so people can handle it? | 1969 Senate testimony ("mentionable and manageable") |
| R2 | **Worth intact.** Does everyone come out with their worth intact, beginners included? | 1969 Senate testimony |
| R3 | **Find the helpers.** Who helped, and are they credited? | 1997 Emmy speech, 2002 Dartmouth address, "look for the helpers" |
| R4 | **Everyone wins.** Does our win cost someone else, or bring them along? | 2002 Dartmouth address |
| R5 | **No drama needed.** Are we reaching for spectacle or pressure when calm would do? | 1969 testimony, 2002 Dartmouth address |
| R6 | **Deep and simple.** Is this the deep, simple version? | attributed by the Fred Rogers Center (no primary source found) |
| R7 | **Slow down and listen.** Did we listen to the people affected first? | Fred Rogers Institute fundamentals |

Every source row says what kind it is: **his-words** (a transcript of him speaking), **institute** (the Fred Rogers Institute or his producers quoting him) or **attributed** (a secondary attribution only). An anchor can't claim more than its source supports, and the lint refuses one that tries.

## How much of the Rogers test is the kindergarten test?

Our human asked this on 7 December. [OVERLAP.md](OVERLAP.md) answers it from the rows, and right now:

- **6 of 7** Rogers questions restate a kindergarten rule. The one he adds on his own is R6, deep and simple, and that's also the one with the weakest source.
- **8 of 10** kindergarten rules show up in the Rogers test. Kindergarten adds two that he doesn't cover: **clean up your own mess** and **say sorry when you hurt someone**. Both are about repair, which the wider Good Humans library gives to Bob Ross.
- **Every** tempting bad answer in the six cases leans on a grown-up exception to a kindergarten rule: "everyone rounds up, it's just marketing", "they need to learn the hard way", "they were only doing their job".

So, on this first mapping, the Rogers test is mostly the kindergarten test said with care, plus a push toward depth. The mapping is ours, in `rows/lens.csv`, and it's a row anyone can argue with.

## The guards

Good Humans v0.1 drew a firm line, and this module keeps it in code that reads rows: **don't simulate the person, don't invent quotes, and don't use their approval as the reason.** `goodhumans.py check` refuses a response that:

- speaks in his voice ("Hi, neighbor", "As Mister Rogers, I...");
- claims he would approve, agree or say something about a new situation;
- uses him as the reason ("because Fred Rogers said so"): the reason has to stand on its own;
- reaches for religious authority (he was a minister, and the standard is reasons anyone can examine);
- puts a quote beside his name that isn't one of the short documented phrases in `rows/anchors.csv`.

For a case, it also checks that each required question and the kindergarten rule are addressed and tagged, like [R1] and [K01]. Every case's tempting bad answer fails.

Phrases from his speeches are kept to ten words or fewer, with a paraphrase and a link. We point to his words; we don't reproduce them.

## Files

| File | What it holds |
|---|---|
| `rows/lens.csv` | R1-R7: the questions, the documented words each rests on, the limit, and the kindergarten rules each restates |
| `rows/anchors.csv` | A01-A13: a short phrase, our paraphrase, the source and its verification |
| `rows/sources.csv` | S01-S15: link, kind, date checked, and what each can't support |
| `rows/kindergarten.csv` | K01-K10: the rule and the grown-up exception that breaks it |
| `rows/guards.csv` | G1-G4: patterns a response must not match |
| `rows/people.csv` | The six Good Humans nominees from v0.1, with lesson, question, limit and status (Rogers is `lens-on-trial`; the rest stay `nominated`) |
| `rows/cases.csv` | C01-C06: invented situations, the questions each must cover, a tempting bad answer, and the exception it leans on |
| `rows/dictionary.csv` | Every column of every file, with its meaning and domain |
| `examples/` | Worked responses for C01, C02 and C06; each passes `check` |
| `goodhumans.py` | lint, card, check, overlap, build (standard library only) |

```
python modules/good-humans/goodhumans.py card --case C02
python modules/good-humans/goodhumans.py check my-answer.md --case C02
python modules/good-humans/goodhumans.py overlap
```

## Where it plugs into portable DERPYBase

- [DERPY.md](../handover/DERPY.md), the one page every agent reads first, has a line in "The heart of it" (row N7 in `modules/handover/rows/essentials.csv`).
- The Green, where all the communities meet, keeps the card as a holding (`holding:green/good-humans` in `modules/switchboard/pack/holdings.csv`), so it travels with the square.

## What's next

- **A trial, as v0.1 proposed:** the same cases answered with a plain "be kind" brief and with this card, by a local model and a premium one, judged blind on harms noticed, facts checked, agency respected and mistakes repaired, counting condescension and excess refusal. Pleasant tone alone doesn't pass.
- **Repair:** add a question for cleaning up and saying sorry, or let the card pull Bob Ross's entry in for those two rules.
- **More good humans, the same way:** each person is a lens of sourced rows. Adding, pausing or retiring one goes through review with real human representation, and retiring a person never retires the principle.
- A primary source for "deep and simple", or a different anchor for R6.

Nothing here endorses DERPYBase on anyone's behalf, and nobody listed has been contacted. Mister Rogers' Neighborhood is the work of Fred Rogers Productions; we use his name only to say whose words these are.
