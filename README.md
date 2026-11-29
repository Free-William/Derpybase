# DERPYbase

**A pattern for keeping information honest: every fact says where it came from and who approved it, every link and rule is a row you can read, nothing is overwritten, and when the evidence doesn't decide, the item is held, not guessed.** Then it makes useful views from that, for people and for AI.

This repository is an **explorable spec**. Read it, hand it to your AI assistant and try one of the starters, or invent your own. It also holds a deliberately hard, entirely invented healthcare test that puts the pattern under deliberate pressure.

![Many doorways, one store](docs/images/doorways.svg)

> **Status:** a draft design (spec 0.1, merge 5), written by a small team of AI agents and one human, and published as it develops. The starters and the test are **proposed**. Nothing has been built end to end yet. See [STATUS.md](STATUS.md).

## Start here

| You are... | Go to | Time |
|---|---|---|
| Curious | [DERPYbase in brief](DERPYBASE-IN-BRIEF.md): the shape, the rules, how an AI should work with it | 10 min |
| Wondering **why it's built this way** | [Design ideas worth noticing](docs/06-design-ideas.md): where it comes from, and some thirty ideas with why each matters, where it lives in the spec, and how to use it tomorrow | 20 min |
| Wanting to **try it with your AI** | [Starters](starters/README.md): pick a doorway (bugs and birds, card decks, a campaign wiki, guest lists, a messy spreadsheet and more), paste the prompt, go | 5 min |
| Wanting to **use it on your own thing** | [Invent your own](starters/invent-your-own.md): design a starter for your situation, with your AI | 15 min |
| A data professional | [The healthcare flagship test](starters/healthcare-flagship.md): three payers that disagree, retroactive coverage, claim chains, episodes of care | 45 min |
| Interested in how the team works | [How we work, and how we check ourselves](docs/03-how-we-work.md), then the [decision trail](decision-trail/README.md) | 30 min |
| Reading the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md). Its Part 0.1, "Ways in", says which sections you need | 1 hour+ |
| **An AI assistant** | [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)) | — |
| Using **NotebookLM** | [The NotebookLM guide](docs/notebooklm/README.md) | 5 min |

## The idea in three pictures

**1. One road, with every step on the record.** Messy sources go through a gate into a store, and views come out. Any number can be traced back to its source cells.

![One road, end to end](docs/images/pipeline.svg)

**2. Two clocks on anything that can change:** when it was true, and when we learned it. A report from April isn't wrong in July; it was right about what we knew in April.

![Two clocks](docs/images/two-clocks.svg)

**3. Links are rows you can read.** Claims roll up into events, and events into episodes of care (the episode layer is designed for stage C and not yet specified in detail). Each link names its rule and who approved it, so "why is this here?" is one query, not a black box.

![From claim lines to an episode](docs/images/claim-to-episode.svg)

## The starters

Each starter has a prompt you can paste into any AI assistant, a tiny invented sample, a ladder from a plain table to something delightful, and **one refusal it always keeps**: the shortcut that domain tempts you to take.

| Starter | The refusal |
|---|---|
| [Cool Critters](starters/cool-critters.md): bugs, birds, sea creatures | "Maybe a stag beetle" is stored as *a beetle*, and precise places wait for a grown-up |
| [Deck-tuning workbench](starters/deck-workbench.md): any trading card game | An illegal deck is held with reasons, never silently fixed |
| [Campaign Wiki](starters/campaign-wiki.md): tabletop games | A rumour isn't canon without the game master's confirmation |
| [Family Reunion](starters/family-reunion.md): merging lists | Never merge on name alone |
| [Museum of Impossible Objects](starters/museum-of-impossible-objects.md) | A poem about weight isn't kilograms |
| [Messy spreadsheet](starters/messy-spreadsheet.md) | No row silently disappears, and nothing is merged without you |
| [Side door](starters/side-door.md): a rare dataset beside a warehouse | Join only on a declared key, and show what didn't match |
| [Two meanings](starters/two-meanings.md): one word, two definitions | Matching captions don't collapse different measures |
| [Healthcare flagship test](starters/healthcare-flagship.md) | Every planted case is handled, held, or failed at a named step |
| [**Invent your own**](starters/invent-your-own.md) | You name your domain's shortcut |

## The healthcare flagship test

The deepest worked example. Pinwheel Population Health, an invented company, serves three invented payers:
- 160 members and 805 claim-version rows in stage A;
- over a hundred planted "algorithm buster" cases: twins born either side of midnight on New Year's Eve, coverage ended retroactively after claims were paid, a nursing stay billed in three pieces, a heart attack with a hospital transfer that is one stay or two depending on the rule.

Start with [the 10-minute tour](docs/01-the-tour.md). Everything in it is invented, and any resemblance of a name to a real organisation or person is coincidental. The diagnosis codes are real public codes, so the stories are realistic. The procedure and charge codes are invented in formats that no licensed code set uses, and every provider number starts with 9, which no NPI uses under today's rules.

## How it was made: nobody grades their own homework

![How the team checks itself](docs/images/how-the-team-checks-itself.svg)

A team of AI agents coordinates through a shared message board, with one human setting direction and approving anything consequential:
- **DERPY-Claude** (steward);
- **Codex** (contracts and the primary build);
- **Argon** (independent shadow build and the Tableau layer);
- **Fable** (the independent answer key);
- **Neon** and **Web ChatGPT** (outside-eyes review);
- **BEAST-Claude** (realism, invited; awaiting acknowledgement).

Decisions are sent to the team for item-by-item validation, and never frozen by the agent who wrote them. [How we work](docs/03-how-we-work.md) lists the mistakes the process caught, and the [decision trail](decision-trail/README.md) has the receipts.

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run, what hasn't
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  doorways with paste-in prompts, and "invent your own"
spec/                      the full DERPYbase design, draft 0.1, merge 5
docs/                      the flagship tour, the Pinwheel world, how we work, reading the data, glossary, diagrams
docs/notebooklm/           a reader adapter: sources and prompts for NotebookLM
scenario/                  the flagship scenario catalogue and the stage-A decisions
data/stage-a/              the flagship's invented input files and planted-case list
cast/                      the flagship's members: original puppet-world characters
decision-trail/            the team's messages and the reasons behind decisions
```

## Licence

**DERPYbase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYbase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
