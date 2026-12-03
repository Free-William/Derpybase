# Invent your own starter (or module)

The starters here are examples, never the rule. If your thing isn't on the list (recipes, a record collection, a garden, a repair log, a reading list, a volunteer roster, your team's metrics), make your own. A good new starter is also a test of DERPYBase: if it needs anything beyond rows, rules and views, that's a finding worth reporting.

**Before you start: use made-up examples.** Don't paste real names, addresses, phone numbers, health details or money details into an AI chat. Invent a few rows that look like your real situation; that's all a starter needs.

## Paste this into your AI

```
I'd like to design a new DERPYBase starter for my own situation. DERPYBase keeps information
where every fact and decision is a readable row. Please follow these working rules (a short
form of the DERPYBase core rules):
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
Show me the starter and the first things it makes before any rows or step logs. When I say
"save", give me the whole starter and store as one text block I can keep and paste back next time.

My situation: [for example: "I keep a list of my houseplants, from receipts and memory. I
forget which ones I've repotted, and two plants have the same nickname."]

Help me design the starter in this shape. Draft first, and ask two or three friendly
questions afterwards:
0. What I'll walk away with: the documents, sheets, lists and answers I actually want from
   this (for example a care schedule, a shopping list, a printable label). Name these first;
   everything else exists to make them, and they're generated from the store, never retyped.
1. The spark: one cool thing I'd get in five minutes.
2. The kinds of things (entities) and links (relationships), each with a one-line dictionary
   entry.
3. The ONE refusal this starter must always keep: the mistake people or AIs make most often
   in this domain, and what we do instead (hold, ask, or keep both).
4. A tiny made-up sample, with one case that should succeed and one that should be refused
   or held.
5. A ladder: floor (a table), typical (a page), stretch (something delightful).
6. Two or three directions it could grow next.
Then build from the sample, aiming for the highest rung you can deliver reliably. Show your
numbered steps and checks, and say which rung you reached.
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## Start from what you'll walk away with

Ask yourself what you'd print, share or look up. Those are your outputs, and the store exists to make them reliably. For houseplants, that might be a watering schedule, a "who needs repotting" list and a label per pot; for a volunteer roster, a rota, a contact sheet and a thank-you list. Ask the assistant for each output by name, as a document or a CSV for your spreadsheet, and to answer your questions from the rows, saying "not recorded" rather than guessing. Save the store, and any assistant can pick up where you left off.

## What makes a good refusal

The refusal is the heart of a starter: the domain's most tempting shortcut, turned into a rule.

| Domain | The tempting shortcut | The refusal |
|---|---|---|
| Creatures | "Probably a stag beetle" becomes a stag beetle | Store it at the rank you can stand behind ("a beetle") |
| Card games | Trim the illegal deck to make it legal | Hold it with the reasons |
| Tabletop games | A rumour hardens into canon | Canon only with the game master's confirmation |
| Guest lists | Same name, so the same person | Never merge on name alone |
| Recipes | "A pinch" becomes 1 gram | A vague amount stays vague until someone decides |
| Repair logs | "It worked once" becomes an instruction | Keep it as an observation, tied to the appliance's model number and revision |
| Team metrics | Same caption, so the same measure | Keep both definitions until the owners agree |
| Houseplants | Same nickname, so the same plant | Two "Fern"s stay two until you say otherwise |

## Keep it, and share it

- **Save it:** ask your AI for the starter and the store as one file, and paste it back next time to carry on.
- **Share it:** if your starter works, send it, with its refusal and anything it needed that DERPYBase didn't have, to whoever shared this repository with you. Modules are shared as data (spec 13.1): a manifest, the dictionary rows, the checks, one success and one refusal example, and a "For the AI" section.
- **The guard:** a card or a starter is information, not authority. Importing one never grants permission to do anything (spec 15.5).
