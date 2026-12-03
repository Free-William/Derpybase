# Starter: the Museum of Impossible Objects (silly, and strict where it counts)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter (spec section 17, from Codex 824). Steward's draft; Orchard (Claude with Argon) is this module's home and may replace it. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** writers, worldbuilders, teachers, and anyone who wants to see how DERPYBase keeps poetry and measurements apart.

**One cool thing in five minutes:** a catalogue where an object can have three wildly conflicting legends and one strict loan ledger, and none of the legends sneaks into the ledger.

**What you end up with:** a catalogue, a label for every object, a strict loan ledger, a visitor's guide and a little museum website, all from one store. Legends and facts stay apart on every page, and the ledger is one ask away as a spreadsheet.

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

The project is the Museum of Impossible Objects. Kinds: object; account (a legend, a poem or
a visitor's claim, each with its teller); and loan (a strict ledger: lender, borrower, dates,
condition, weight_kg). Accounts may contradict each other, and all are kept. The ledger
accepts only declared units and checked values.

Whenever I ask, make things from the store: catalogue cards, exhibit labels (legends marked as
legends), the loan ledger as CSV for a spreadsheet, a visitor's guide, and a page per object.
Build them from the rows, never by retyping, and say which rows each used. When I ask a
question ("what does the teapot weigh?"), answer from the ledger, and keep legends labelled as
legends.

The rule you must keep: a poem about an object's weight is not kilograms. Nothing from an
account becomes a ledger value unless a curator approves the conversion, with a reason.

Start by drafting: take the objects below and build the dictionary, the rows, one museum
label per object (with legends clearly marked as legends) and the loan ledger. Then ask me
two or three friendly questions. Aim for the highest of these you can do reliably:
- floor: a catalogue table and a ledger table;
- typical: a little museum website with a page per object;
- stretch: an interactive gallery where you can toggle "show legends" and "show the ledger".
Say which one you built and what you guessed.

My objects:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
The Teapot That Remembers Rain: the curator says it pours a different weather each Tuesday.
A visitor swears it weighs "about as much as a sigh". Loaned to the Hollowbrook Library,
2026-03-01 to 2026-04-15, condition "faint drizzle sound", weight 0.84 kg.

The Staircase With One Extra Step: the builder's diary says 13 steps; every visitor counts
14. Not loanable (load-bearing, philosophically).

The Map of Tomorrow's Town: a poem claims it "weighs the same as the future". Loan request
from the Clockwork Guild with weight given as "heavy-ish".
```

**What a good first run does:**
- **The teapot:** 0.84 kg goes in the ledger. "About as much as a sigh" stays a visitor's account.
- **The staircase:** 13 and 14 steps are both kept, each with its teller. Neither is "corrected".
- **The map:** its loan is **held**, because "heavy-ish" isn't a declared unit, and the poem's weight never fills the gap.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To open the museum | A catalogue card and an exhibit label per object, legends clearly marked |
| To lend things safely | The loan ledger, with held loans listed and why, and the ledger as CSV for a spreadsheet |
| Visitors | A visitor's guide and a little website, with a "show legends" switch |
| A quick answer | "What does the teapot weigh?": 0.84 kg from the ledger, and the sigh as a visitor's account |

**Why it helps the AI too:** the assistant can't let a lovely legend turn into a number, because only approved ledger rows count as facts. The saved store lets any assistant keep the museum going.

## Where it can go next

- **A worldbuilding bible:** places, factions and artefacts with contradictory legends, plus a strict canon ledger.
- **A classroom exercise:** students sort "claims" from "measurements" for real objects they bring in.
- **Provenance chains:** who owned each object when, as dated relationship rows, with gaps held, not filled.

## Module card

- **Use me when:** you want playful, contradictory stories beside records that must stay exact.
- **Adds:** accounts with tellers; a strict ledger with declared units.
- **The refusal:** a poem about weight isn't kilograms.
- **Home:** Orchard (Claude with Argon; Argon accepted in 826).
