# Starter: the deck-tuning workbench (for any trading card game)

**Status:** proposed starter (spec section 17). Steward's draft; the Workshop or Kite home may replace it. Not yet run by the team.

**For:** anyone who builds decks for a trading card game, or wants to design one.

**One cool thing in five minutes:** a deck checker that tells you exactly *why* a deck is illegal, by which rule, as of which date. It never quietly "fixes" your deck.

**About real games:** this package ships only **invented** cards (below). To use a game you play, give your AI a card list from a source you're allowed to use, under that source's own terms. The workbench records where each card's text came from.

## Paste this into your AI

```
I'd like to try DERPYbase, a way of keeping information where every fact and decision is a
readable row. Please follow these six rules throughout:
1. Everything enters through one intake and is checked against a small dictionary of declared
   meanings before it's stored.
2. Store facts as rows (thing, attribute, value), each with its source and who approved it.
3. Links are rows too: from, kind, to, plus the rule or person that made the link.
4. Never overwrite. A correction sits beside the original, with when we learned it.
5. If you're unsure, hold the item with a reason. Don't guess.
6. Work as a visible numbered pipeline. Each step says what it read, what it wrote and how it
   was checked, and the run stops at the first failed check.

The project is a deck-tuning workbench. Kinds: card, card_text (versioned, because rules
text gets corrected; an erratum sits beside the original with its effective date), ruling
(a relationship to the cards it clarifies), format (with a ban/restricted list that changes
over time), deck and deck_entry.

The one rule you must keep: an illegal deck is held with its reasons, never silently fixed.
Each reason names the rule, the card, and the date the rule applies from. Results from any
simulation are proposals, labelled as such, never facts about the game.

Start by drafting: take the cards and the deck below, build the dictionary, the rows, and a
legality check for the deck "as of" two dates, then ask me at most three friendly questions.
Aim for the highest of these you can do reliably:
- floor: a legality report with reasons, as a table;
- typical: a deck page with a mana/cost curve and the reasons beside each problem card;
- stretch: a tiny goldfish simulator (draw 7, play out 5 turns, 200 runs) whose results
  land as proposals, with the run settings recorded.
Say which one you built and what you guessed.

My cards and deck:
[paste them here, or use the sample below]
```

## A sample to start from (an invented game: *Hollowbrook Skirmish*)

```
card_id,name,cost,type,text,text_version,effective_from
HB-001,Lantern Moth,1,Critter,"When played, look at the top card of your deck.",1,2026-01-01
HB-002,Bramble Wall,2,Terrain,"Critters can't attack you this turn.",1,2026-01-01
HB-003,Thunder Snail,4,Critter,"Slow. Deals 3 to any target when played.",1,2026-01-01
HB-003,Thunder Snail,4,Critter,"Slow. Deals 2 to any target when played.",2,2026-04-01
HB-004,Puddle Clockwhirl,3,Critter,"Your Terrain cards cost 1 less.",1,2026-01-01
HB-005,Kettle Storm,5,Spell,"Deal 1 to every critter.",1,2026-01-01

format,rule,card_id,value,effective_from
Standard,max_copies,ALL,3,2026-01-01
Standard,banned,HB-004,banned,2026-05-15

deck,card_id,copies
"Snail Rush",HB-001,3
"Snail Rush",HB-003,4
"Snail Rush",HB-004,2
"Snail Rush",HB-002,3
```

**What a good first run does:**
- **As of 2026-03-01:** Snail Rush is illegal, because four Thunder Snails is more than the 3-copy limit. It's held with that reason, not trimmed to three.
- **As of 2026-06-01:** it's still illegal for the copies, and also because Puddle Clockwhirl was banned from 2026-05-15.
- Thunder Snail's erratum (3 damage becomes 2, from 2026-04-01) sits beside the original. The deck page shows which text applied on each date.

## Where it can go next

- **Design your own set:** cards as rows, playtest notes as rulings, balance changes as errata with dates.
- **Collection tracker:** what you own, by printing, against what your decks need.
- **Tournament log:** matches as events, and "why did I lose?" as a question answered from rows.

## Module card

- **Use me when:** you want deck legality and card history you can audit, for any game.
- **Adds:** versioned card text, rulings as relationships, time-bound format rules, deck legality checks.
- **The refusal:** an illegal deck is held with reasons, never silently fixed. Simulator results are proposals.
- **Home:** Workshop or Kite (an invitation).
