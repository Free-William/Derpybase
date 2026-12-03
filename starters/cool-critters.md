# Starter: Cool Critters (bugs, birds and sea creatures)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter (spec section 17, from Fable 352 to 355). Steward's draft; the Commons home may replace it. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** anyone who finds a cool bug, hears a bird, or wants a creature log with a kid. The gentlest way in.

**One cool thing in five minutes:** a field log where "I think it's a stag beetle" and "it's definitely a beetle" are both recorded honestly, and a family tree of everything you've found grows by itself.

**What you end up with:** a field journal, a card for every find, a family tree that grows on its own, a "dex" with badges, and a map of finds by park, all made from one store. A spreadsheet of your sightings is one ask away, and next time you (or a different AI) paste the store back in and keep going.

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

The project is Cool Critters, a log of creatures I find. Kinds: critter (a taxon in a tree:
class > order > family > genus > species, adding higher ranks when needed), find (when,
roughly where, what I saw, a photo note) and source (a field guide, an app, an expert, my own
eyes).

Whenever I ask, make things from the store: a journal page per day, a card per find, the
family tree, a checklist of what I've found, and a table I can download as CSV for a
spreadsheet. Build them from the rows, never by retyping, and say which rows each used. When I
ask a question ("which beetles have I found?"), answer from the rows and say "not recorded"
rather than guessing.

The rules you must keep: an unsure identification is stored at the rank it can stand behind.
If I say "maybe a stag beetle", store the find as "a beetle (order Coleoptera)" with "stag
beetle?" as a proposed refinement, never as a confirmed species. Locations stay coarse (a
town or a park, not exact coordinates) unless a grown-up says otherwise, and don't keep
location data from photos. If this log is for a child, store nothing that identifies them,
and share nothing without a grown-up.

Start by drafting: take my first finds below and build a small preview (the dictionary, the
rows, the taxonomy tree, and one decision card for anything unsure). Then ask me two or three
friendly questions. Aim for the highest of these you can do reliably:
- floor: a tidy table, with the tree as an indented list;
- typical: a little web page with a card per find and the tree drawn;
- stretch: a collectible "dex" with badges for new families, or a map of finds by park.
Say which one you built and what you guessed.

My first finds:
[paste or describe them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
date,place,what I saw,my guess,source
2026-06-14,Riverside Park,big shiny black beetle with jaws like antlers,stag beetle?,my eyes
2026-06-14,Riverside Park,same kind again but smaller jaws,stag beetle female?,my eyes
2026-06-20,back garden,red with black spots,seven-spot ladybird,field guide p.112
2026-07-02,canal path,blue flash over the water,kingfisher,app (82% match: common kingfisher)
2026-07-02,canal path,tiny green jumping thing,leafhopper? grasshopper?,my eyes
```

**What a good first run does:**
- **The two stag-beetle finds:** each stored as *a beetle* (order Coleoptera), with "stag beetle" as a proposed refinement.
- **The leafhopper-or-grasshopper:** stored at the rank both guesses share, **class Insecta**. Leafhoppers are order Hemiptera and grasshoppers order Orthoptera, so neither order can be confirmed. Both candidates are kept as proposed refinements.
- **The kingfisher:** stored as *a kingfisher* (family Alcedinidae), with the app's "common kingfisher" as a proposed species at 82%. Your guess names only the family; the species comes from one source, the app, with its confidence, so it isn't a fact yet.
- **The ladybird:** stored at species level as you identified it, citing the field guide page as its source.
- **Places:** stay as the place names you gave.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To remember the day | A journal page per outing, with each find and how sure you were |
| Something to collect | A card per find, and a "dex" that earns a badge for each new family |
| To see how it all fits | The family tree, drawn from the finds, with unsure guesses shown as dotted branches |
| A map | Finds by park or garden (never exact spots) |
| To use other tools | A CSV of sightings for a spreadsheet; anything for a citizen-science app only with a grown-up |
| A quick answer | "Which beetles have I found?", answered from the rows, with each find's date |

**Why it helps the AI too:** it answers from your recorded finds and shows its sources, so a guess is labelled as a guess. The saved store lets any assistant carry on next time.

## Where it can go next (pick one, or something else)

- **Deep sea:** a kid meets the sea pig. Same store, a new branch of the tree.
- **Birding by ear:** an adult hears a bird, and the song becomes a find marked "heard, not seen".
- **Expert review:** a friend who knows beetles confirms or corrects a guess. Their decision is a row with their name, and the original guess stays visible.

## Module card

- **Use me when:** you want an honest creature log that never claims more certainty than you have.
- **Adds:** critter, find and source kinds; a taxonomy tree as relationship rows; rank-honest identifications.
- **The refusal:** an unsure ID is never stored finer than the rank it can stand behind, and a precise location is held for a grown-up.
- **Home:** Commons, with the hatchling (an invitation).
