# Starter: the Campaign Wiki (tabletop games, with continuity)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter (spec section 17; continuity from Codex 843). Steward's draft; Kite (Argon) is this module's home and may replace it. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** game masters and players of tabletop role-playing games, and anyone keeping a story world straight.

**One cool thing in five minutes:** a wiki where rumours, canon and secrets never get mixed up, and each player sees only what their character could know.

**What you end up with:** the whole campaign binder, generated from one store. Character sheets, session recaps, NPC and faction pages, a loot ledger, a timeline, a handout for each player, and a GM view, plus spreadsheets you can download for any other tool. Change one fact and every page can be regenerated to match. Next session, or with a different AI, you paste the store back in and carry on where you left off.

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
back next time. Remind me to save before we stop. That full file is the GM's copy: it holds every secret.
When you make anything for a player (a handout, a recap, a page, a briefing for another
assistant), filter first: build it only from rows whose knowledge scope includes that
character, and check titles, citations, backlinks and "see also" links for anything from
outside it before you show it.

The project is a Campaign Wiki. Kinds: character, place, faction, item, session and claim.
Every claim has a status (rumour, canon, disproved, house rule or alternate timeline), who
said it, and a knowledge scope (GM only, everyone, or particular characters). Relationships
such as allied_with, rules, owes and knows_secret are rows, each with the session it came
from.

Whenever I ask, make documents from the store: character sheets, session recaps, an NPC
roster, a faction tracker, a loot ledger, a timeline, and a handout per player that shows only
what that character knows. Also make tables I can download as CSV for a spreadsheet or another
tool. Build every document from the rows, never by retyping, and tell me which rows it used.
When I ask a question about the campaign, answer from the rows, cite them, and say "not
recorded" or "only a rumour" rather than inventing an answer.

The rules you must keep: events I narrate and my GM notes are canon; what any character says
is a rumour until I, the game master, confirm it ("maybe" means rumour). A disproved rumour
stays in the players' recaps as history ("we believed this in session 2"). GM-only secrets
never appear in a player's view.

Start by drafting from my session notes below. Show me first: a short recap of each session,
one page per character, player and non-player alike (what each player character knows,
then my GM view), and one decision card for me (a question I can answer with a choice).
Put the dictionary and the rows after those. Then ask me two or three friendly questions.
Aim for the highest of these you can do reliably:
- floor: a table of claims with status, teller and scope, plus a character list;
- typical: linked wiki pages, with a player view and a GM view;
- stretch: a relationship map and a timeline that shows what each character believed when.
Say which one you built and what you guessed.

My session notes:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
Player characters: Mira (rogue) and Bren (cleric). Everyone else is a non-player character.
Session 1: The party meets Captain Vell at the Gull's Rest. Vell says the lighthouse keeper
vanished a month ago. (GM note: Vell is secretly paying the smugglers.)
Session 2: A fisherman claims the keeper was seen in Saltmere. Mira pickpockets a brass
key from Vell and tells the party; Vell hasn't noticed yet. The party agrees to treat Saltmere as "maybe".
Session 3: In Saltmere, the keeper's sister says he never left the lighthouse. GM confirms:
the Saltmere sighting was false. House rule agreed: short rests take 10 minutes.
```

**What a good first run does:**
- **The Saltmere sighting:** a rumour (the fisherman's), then **disproved** by the GM in session 3. It still shows in player views as what the party believed in session 2.
- **Vell's "the keeper vanished" and the sister's "he never left":** both stay **rumours**, each with its teller. The GM hasn't confirmed either, and Vell has a secret.
- **Vell's secret:** GM-only. Mira's and Bren's views show the brass key Mira took, and no view says Vell knows it's gone; Vell's secret doesn't appear anywhere in a player view.
- **The 10-minute short rest:** a **house rule**, kept apart from the game's published rules.

## What you can make from your campaign store

| You want | Made from the store as |
|---|---|
| To run the next session | A recap of last session, open threads, and who owes whom, all from the rows |
| To give players their own material | One handout per character, built only from that character's knowledge scope. The filter runs before the handout is written, and the result is checked for secrets in titles, citations and links. **A player-facing assistant gets only that player's packet, never the full store.** (The reference wiki generator in `kernel/` does no audience filtering, so it isn't safe for this as it stands.) |
| Character sheets | A sheet per character, with every level-up a dated change you can trace |
| To keep the world straight | NPC and faction pages, a loot ledger, a timeline, and a relationship map |
| To use other tools | CSV tables for a spreadsheet, Markdown pages for a wiki or notes app, a file shaped for a virtual tabletop's import (if you tell the assistant the format) |
| A quick answer at the table | "Who knows about the brass key?" answered from the rows, with the session each fact came from |

## Why it helps the AI too

- **Less room to make things up.** The assistant answers from recorded rows and cites them. Anything never recorded is "not recorded", and an unconfirmed claim is labelled a rumour, so you can see when an answer is a guess. That's what the design aims for; it reduces quiet invention but can't rule it out, so keep checking the citations.
- **Easy to hand over.** The saved store holds the facts, statuses, secrets and decisions, not the conversation. A new chat, a co-GM's assistant or a different AI can pick it up from the file, with no long history to re-read and nothing that depends on one model's memory.

## Where it can go next

- **Character sheets as rows:** level-ups as dated changes, never overwrites.
- **Alternate timelines:** "what if we'd sided with Vell?" as a branch that never contaminates canon.
- **Player handouts** generated per character, from their own knowledge scope.
- **Bigger branches:** a rules-research desk and a continuity desk, a playable scene built from an approved character, a shared world for several tables, a living world between sessions, and an illustrated atlas. Each lets more assistants join without drifting, and each catches one specific mistake. See [where it can go](../docs/09-where-it-can-go.md#the-campaign-five-branches-from-one-session).

## Module card

- **Use me when:** a story world has rumours, secrets and canon that must stay straight.
- **Adds:** claim status, teller and knowledge scope; session lineage; per-character views.
- **The refusal:** a rumour isn't canon without the GM's confirmation, and GM secrets never reach a player's view.
- **Home:** Kite (Argon, accepted in 826).
