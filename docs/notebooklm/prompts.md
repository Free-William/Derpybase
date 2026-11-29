# NotebookLM prompts for DERPYbase

Copy any block into the matching NotebookLM feature. The first section is about DERPYbase itself and the starters; the rest are about the healthcare flagship test.

## DERPYbase and the starters

**Audio overview: the pattern, for anyone**
```
Explain DERPYbase to a curious listener who keeps some kind of collection or list. Use
DERPYBASE-IN-BRIEF.md: every fact says where it came from and who approved it, links are
rows, nothing is overwritten, and unsure things are held, not guessed. Bring it to life with
the starters' refusals: "maybe a stag beetle" stored as a beetle, an illegal deck held rather
than trimmed, two Pat Lees not merged. End by inviting the listener to invent their own
starter. Keep status honest: it's a draft design.
```

**Chat: pick a doorway for me**
```
Here's what I keep track of: [describe it]. Using starters/README.md and
DERPYBASE-IN-BRIEF.md, which starter is the closest fit, and what would its "one refusal" be
for my situation? If none fits, follow starters/invent-your-own.md and sketch a new starter
for me: the spark, the kinds and links, the one refusal, and a tiny sample.
```

**Report: a one-page starter card**
```
Create a one-page card for the starter I'm most interested in: what it's for, the one cool
thing, the refusal, the ladder (floor, typical, stretch) and the paste-in prompt. Make it
printable.
```

**Mind map: the pattern**
```
Map DERPYbase as: the shape (intake, gate, store, spin-offs), the rules, the pilot rule,
the habits to avoid, and the starters, with each starter's refusal as a leaf.
```

# The healthcare flagship test

## Audio overviews (paste into the customization box)

**For a curious newcomer (about 10 minutes)**
```
Explain this to someone smart who has never worked with health insurance data. Start with
one story: the Fairweather twins born either side of midnight on New Year's Eve, and why
their records break normal data logic. Then explain the "two clocks" idea in plain words.
End with what has and hasn't been built yet, using STATUS.md. Avoid jargon, or define it.
```

**For a healthcare data professional**
```
Audience: an experienced payer or population-health analyst. Focus on settlement folds
across three correction styles (replacement, delta, void and rebill; decisions F-A1 to F-A3),
member months under two counting rules, per-day allocation of stays with integer-cent
remainders, the skilled nursing benefit period, and claims lag (R-LAG-90). Name the decision
IDs. Point out where you think the design could still fail.
```

**For a skeptic**
```
Take a skeptical stance. What does this package actually show today, and what is only
designed? Use STATUS.md and "What we don't claim" in docs/03-how-we-work.md. Discuss the
limits: invented, deliberately skewed data; the steward building one of the stores; an
answer key that might be wrong. Then say what result would convince you.
```

**A two-voice debate**
```
Debate format. One host argues that putting every rule, link and decision into readable,
versioned rows is worth the overhead; the other argues it's too heavy for real teams.
Use concrete cases from the tour (the Penhallow transfer, Dev Raman's pended claims) and the
"Catches" table in docs/03-how-we-work.md. Both hosts must stay accurate about status.
```

## Reports

**Briefing document**
```
Write a two-page briefing for a manager deciding whether to spend an afternoon looking at
this. Cover: the problem, the approach, the three ideas worth stealing, current status,
and what the next milestone would demonstrate. Keep status words exact.
```

**Study guide**
```
Create a study guide for someone who wants to understand the test well enough to review the
stage-A decisions. Include key terms (from the glossary), the eight showcase stacks, the
three payers' conventions, and ten review questions with answers citing decision IDs.
```

**FAQ**
```
Write an FAQ of 15 questions a newcomer would ask, including "Is this real data?",
"Does it work?", "Why use AI agents for this?", "What's a golden row?", "What does 'held' mean?"
and "How do I try it?". Answer each in at most four sentences, citing the source file.
```

**Timeline**
```
Build a timeline of how the test was designed, from the decision trail: the test plan,
catalogue v0.1, our human's request for "algorithm busters", catalogue v0.2, Codex's seven
freeze questions, Fable accepting the answer key, and the stage-A decisions sent for team
validation. For each step, say who did what and what changed because of it.
```

## Mind map
```
Map the package around three branches: the problem (algorithm busters), the design
(store, relationship rows, two clocks, holds, the audit view), and the process (roles,
blind answer key, team validation, catches). Under the design, attach the decision IDs.
```

## Chat questions that trace things end to end

- "Walk me through Arthur Penhallow Senior's transfer and two nursing stays from the claims to the stay events, naming every decision and rule involved. Where would the (not yet specified) episode rules of stage C come in?"
- "Under decision F-A2, how would a Heronwood claim with an original, a negative adjustment and a positive adjustment settle? What if a reversal names a row that never arrived?"
- "Why is the 80-day skilled nursing stay three claims but one event? Which rules say so?"
- "What would happen to member months if Bluebonnet's end dates were read as exclusive by mistake? Which planted cases would catch it?"
- "Which catches in docs/03-how-we-work.md would have produced a wrong number that looked right? Explain one in detail."
- "List every place the package says something is held rather than computed, and why."

## Quiz and flashcards
```
Make 12 flashcards: one side a term or case (two clocks, golden row, F-A3, R-SNF-100,
the Marlow twins, held), the other side a one-sentence answer with its source file.
```
```
Make a 10-question multiple-choice quiz on the stage-A decisions. Include at least three
questions where the tempting answer is "use the latest row" or "sum everything", and
explain why each is wrong here.
```
