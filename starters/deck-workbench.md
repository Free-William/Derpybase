# Starter: the deck-tuning workbench (for any trading card game)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter (spec section 17). Steward's draft; the Workshop or Kite home may replace it. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** anyone who builds decks for a trading card game, or wants to design one.

**One cool thing in five minutes:** a deck checker that tells you exactly *why* a deck is illegal, by which rule, as of which date, and never quietly "fixes" it.

**What you end up with:** a printable legal decklist, a cost curve, the reason beside every problem card, a sideboard plan, and a change log for every tune, all from one store. Export the list in whatever text format your deck-building app imports, and pick it up next week, or in another AI, from the saved store.

**About real games:** this starter ships only **invented** cards, below. To use a game you play, give your AI a card list from a source you're allowed to use, under that source's own terms; the workbench records where each card's text came from.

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

The project is a deck-tuning workbench. Kinds: card; card_text (versioned, one row per text
version, because rules text gets corrected: an erratum sits beside the original with its
effective date); ruling (a relationship to the cards it clarifies); format (with a ban list
and copy limits that change over time); deck; and deck_entry.

Whenever I ask, make things from the store: a printable decklist, a cost curve, a legality
report for any date, a sideboard plan, a change log of every edit with its reason, and the list
as CSV or in a text format I name for my deck-building app. Build them from the rows, never by
retyping, and say which rows each used. When I ask a question ("is this legal on 1 June?"),
answer from the rows, cite the rule and date, and say "not recorded" rather than guessing.

The rule you must keep: an illegal deck is held with its reasons, never silently fixed. Each
reason names the rule, the card, and the date the rule applies from. Results from any test
game are proposals, labelled as such, never facts about the game.

Start by drafting: take the cards and the deck below, build the dictionary and the rows, and
check the deck's legality as of 2026-03-01 and as of 2026-06-01. Then ask me two or three
friendly questions. Aim for the highest of these you can do reliably:
- floor: a legality report with reasons, as a table;
- typical: a deck page with a cost curve, and the reasons beside each problem card;
- stretch: only if you can actually run code, a solo test game (no opponent: draw an opening
  hand of 7, play 3 turns, 200 runs) whose results land as proposals, with the settings and
  any turn or resource rules you had to assume recorded beside them. If you can't run code,
  say so and stop at typical.
Say which one you built and what you guessed.

My cards and deck:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (an invented game: *Hollowbrook Skirmish*)

```
card_id,name,cost,type,text,text_version,effective_from
HB-001,Lantern Moth,1,Critter,"When played, look at the top card of your deck.",1,2026-01-01
HB-002,Hedgerow Snarl,2,Terrain,"Critters can't attack you this turn.",1,2026-01-01
HB-003,Thunder Snail,4,Critter,"Slow (can't attack the turn it's played). Deals 3 to any target when played.",1,2026-01-01
HB-003,Thunder Snail,4,Critter,"Slow (can't attack the turn it's played). Deals 2 to any target when played.",2,2026-04-01
HB-004,Puddle Clockwhirl,3,Critter,"Your Terrain cards cost 1 less.",1,2026-01-01
HB-005,Kettle Storm,5,Spell,"Deal 1 to every critter.",1,2026-01-01

format,rule,card_id,effective_from
Open Meadow,max_copies=3,ALL,2026-01-01
Open Meadow,banned,HB-004,2026-05-15
(Open Meadow has no minimum deck size.)

deck,card_id,copies
"Snail Rush",HB-001,3
"Snail Rush",HB-003,4
"Snail Rush",HB-004,2
"Snail Rush",HB-002,3
```

**What a good first run does:**
- **As of 2026-03-01:** Snail Rush is illegal, because four Thunder Snails exceeds the 3-copy limit. It's held with that reason, not trimmed to three.
- **As of 2026-06-01:** it's still illegal for the copies, and also because Puddle Clockwhirl has been banned since 2026-05-15.
- **Thunder Snail's erratum** (3 damage becomes 2, from 2026-04-01) sits beside the original. The deck page shows which text applied on each date. HB-003 appearing twice is two text versions, not a duplicate.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To bring a deck to game night | A printable decklist, checked for the date you'll play |
| To tune it | A cost curve, the reason beside each problem card, and a change log of every swap and why |
| To plan for opponents | A sideboard plan, with the matchups you wrote down |
| To use other tools | The list as CSV, or in the text format your deck-building app imports |
| A quick answer | "Is this deck legal on 1 June?", answered with the rule, the card and the date it applies from |

**Why it helps the AI too:** legality comes from recorded rules and dates, not from the assistant's memory of a game, and an erratum is never quietly forgotten. The saved store lets any assistant pick the deck up later.

## Where it can go next

- **Design your own set:** cards as rows, playtest notes as rulings, balance changes as errata with dates.
- **Collection tracker:** what you own, by printing, against what your decks need.
- **Tournament log:** matches as events, with "why did I lose?" answered from the rows.

## Module card

- **Use me when:** you want deck legality and card history you can audit, for any game.
- **Adds:** versioned card text, rulings as relationships, time-bound format rules, deck legality checks.
- **The refusal:** an illegal deck is held with its reasons, never silently fixed. Test-game results are proposals.
- **Home:** Workshop or Kite (an invitation).
