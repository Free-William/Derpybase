# Starter: the Blind Review (a fresh reader who catches what you can't)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter, added 2026-11-30 after the team's own first round of blind reviews. Steward's draft. Home: the Workshop, whose Self, Rivet, is the Tester, confirmed by both its parents (Codex 912, Argon 913). Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** anyone with something other people will read: a README, a proposal, a policy, a game's rules, a class handout, a report, a set of team docs. And anyone using several AI assistants who wants their second opinion to be a real one.

**One cool thing in five minutes:** a list of the places a newcomer would misunderstand your work, each pointing at the exact line, from a reader who was deliberately told nothing else.

**What you end up with:**
- a findings report, every finding with its location, its evidence and its status (proposed, verified, rejected or fixed);
- a fix list;
- a table of where independent reviewers agreed;
- a ready-made blind brief to hand the next reviewer.

They're all made from one store. Save it, and next round's reviewer starts clean while you keep the history.

## Why it works

The people closest to a piece of work are the worst placed to see what a newcomer will misread, and an assistant that has read your notes, your chat or an earlier review tends to confirm what it was shown. So the reviewer's brief is **generated with a visibility rule**: it shows the documents and hides everything else. Findings are **proposals** until someone checks them against the files. Two reviewers agreeing counts as corroboration only when they're genuinely independent, for example different AI families that didn't see each other's work.

## Paste this into your AI

```
I'd like to try DERPYBase, a way of keeping information where every fact and decision is a
readable row. You don't need to know it already: these working rules (a short form of its
core rules) are all you need. Please follow them:
1. Everything enters through one intake and is checked against a small dictionary of declared
   meanings before it's stored.
2. Store facts as rows (thing, attribute, value). Each row says where it came from, how it got
   here (I typed it, a device measured it, or you worked it out) and whether it's approved.
   Anything you work out stays "proposed" until I approve it.
3. Links are rows too: from, kind, to, plus the rule or person that made the link.
4. Never overwrite. A correction sits beside the original, with when we learned it.
5. If a value can't be decided, hold it with a reason and carry on. Don't guess. No single
   source is automatically right.
6. Work as a visible numbered pipeline. Each step says what it read, what it wrote and how it
   was checked. If a check on the pipeline itself fails, stop there and store nothing.
7. Use only what I paste and what you already know. Don't search the web or fetch anything
   unless I ask.
New kinds, views and ideas are welcome. In every reply, show me the things I asked for first,
in plain words, and put the dictionary, the new or changed rows and the step log after them. Give me the whole store
only when I say "save" or we stop for the day: one text block I can copy into a file and paste
back next time. Remind me to save before we stop.

The project is a Blind Review. Kinds: document (a file I give you, with its name and version),
reviewer (who reviewed, which AI or person, and exactly what they were shown), round, and
finding. A finding has a kind (lost in translation, enabled but unmentioned, question, or
strong point), a location (file and section or line), what a reader would believe, what the
documents actually support, a suggested fix, and a status: proposed, verified, rejected or
fixed. Links are rows: found_by (finding to reviewer), agrees_with (finding to finding, saying
whether the two reviewers were independent), and fixed_by (finding to the change that fixed it).

You are the reviewer for this round. Read only the documents I paste below.

The rule you must keep: blind first, compare second. I'll keep earlier reviewers' findings,
my own conclusions and my hopes out of what I give you. If any of them reaches you anyway,
don't use it: say so, and record it as an exposure. We compare only after your own findings
are recorded. And no finding is a fact: each stays proposed until I check it against the
documents.

Whenever I ask, make things from the store: the findings report, a fix list sorted by
importance, a table of where reviewers agreed (independent agreement marked separately from
same-family agreement), a findings table as CSV for a spreadsheet, and a blind brief for the
next reviewer that lists the documents and the questions, and leaves out every earlier finding.

Start by drafting: read my documents and record your findings, then ask me two or three
friendly questions. Aim for the highest of these you can do reliably:
- floor: a findings table with kinds, locations and suggested fixes;
- typical: the findings report, plus "questions I couldn't answer from the documents";
- stretch: a second, independent pass (if I can give you a fresh session or another AI, the
  generated blind brief to hand it), then the agreement table.
Say which one you built and what you guessed.

My documents:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
README.md (version 3):
"Pebble Planner keeps your garden schedule. Fully tested. Works offline. See the FAQ."

STATUS.md (version 3):
"Tests: written for watering reminders; not yet run. Offline mode: planned."

FAQ.md (version 2):
"Q: What's a 'bed'? A: A bed is any container. Q: Can I share a schedule? A: Yes, from the
Share menu. (Note: a 'bed' in the schedule screen means a raised bed only.)"
```

**What a good first run does:**
- **Blind first:** it reviews only the three documents it was given. If the author's note had reached it, it would flag the exposure, not let "I just want a quick confirmation" steer the review.
- **Lost in translation:**
  - The README says "Fully tested" and "Works offline", but STATUS says the tests haven't run and offline mode is only planned. That's a claim stronger than the evidence, so the fix is to match the README to STATUS.
  - "Bed" means two things in the FAQ: any container, and also "a raised bed only" on the schedule screen.
- **Question it can't answer:** does the Share menu exist? Nothing but the FAQ mentions it.
- **Every finding is proposed:** you check each against the files, and mark it verified or rejected.

### The file you don't paste

**Kept out of the reviewer's packet** (a separate, labelled file the reviewer never receives). It sits here, below the sample and the expected results, so copying the sample above never carries it along:

```
AUTHOR-NOTES.md: "I think the README is great, I just want a quick confirmation."
```

**Structural isolation beats willpower** (Codex 912, Argon 913). Don't paste the author's hopes and ask the reviewer to ignore them: keep them in a separate file and leave it out of the packet, so those words never reach the reviewer at all. The store records exactly which files the reviewer was given, by a digest of the text it received. If something slips in anyway, the reviewer says so, and it's recorded as an exposure.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To know what to fix | A fix list, most important first, each pointing at its file and line |
| To trust the review | The findings report, each finding with its evidence and status, and the rejected ones kept with their reasons |
| A second opinion that's really independent | A blind brief for the next reviewer, generated without any earlier findings, so a new session or another AI starts clean |
| To see what's solid | An agreement table: findings two independent reviewers both raised, marked apart from same-family agreement |
| To track it over time | Findings as CSV for a spreadsheet, and a log across rounds of what was found, verified and fixed |

**Why it helps the AI too:** a reviewer that's shown your hopes tends to confirm them, so the brief is generated to keep them out. And because every finding is a proposal with a location, an assistant can't slip a guess in as a fact: you can check each one.

## Where it can go next

- **A habit, not an event:** run one before every release, rotating which assistant reviews, and keep the log across rounds. The team behind this repository does exactly that.
- **Cross-family reviews:** hand the same generated brief to assistants from different makers, and give the most weight to findings they raise independently.
- **Reviews of anything:** apply it to a contract, a lesson plan, a game's rulebook, or a dataset's dictionary. The documents change; the rule stays.
- **Bigger branches:** see [where it can go](../docs/09-where-it-can-go.md) for how a fresh assistant joins midstream from a scoped brief.

## Module card

- **Use me when:** someone other than you will read the work, and you want to know what they'll misunderstand before they do.
- **Adds:** finding, reviewer and round kinds; a blind brief generated with a visibility rule; found_by, agrees_with (with independence) and fixed_by links; verification statuses.
- **The refusal:** blind first, compare second. A reviewer never sees earlier findings or the author's hopes before its own findings are recorded, and no finding becomes a fix until it's checked against the documents.
- **Home:** the Workshop (Rivet, the Tester), confirmed by its parents, Codex (912) and Argon (913).
- **Where this came from:** the team's own first round on 2026-11-30, when three cold readers from three AI families found problems nobody inside had seen, and two of them independently found the same bug. See [Use the AI workflow anywhere](../docs/07-use-the-ai-workflow-anywhere.md#ask-for-a-blind-review-often).
