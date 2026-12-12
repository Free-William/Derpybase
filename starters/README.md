# Starters: pick a doorway, or invent one

**Start from what you want to walk away with.** Each starter builds a small store, then makes the things you actually use from it: documents, sheets, pages, spreadsheets you can download, and answers that cite their sources. Ask for any of them by name, and ask again whenever a fact changes. Save the store at the end, and you (or any AI) can pick up next time exactly where you left off.

**Then it can grow.** Each starter's first result leaves records the next, bigger job can reuse. [Where it can go](../docs/09-where-it-can-go.md) maps two or three branches for every starter, a campaign's five, and applications at work. Start by asking whether you want to discover something, extend a hobby you love, or invent something of your own.

**An honest note about chat.** In a chat, nothing enforces the rules: the assistant follows them on the honour system, and "all or nothing" is something it simulates. A saved store is plain text in whatever layout that assistant chose, and anyone can edit an "approved" label in it. So read what the saved store actually says (each step's note of what it read, wrote and checked is its receipt), and keep your own copy. The [reference kernel](../kernel/README.md) shows the same rules enforced in code; a standard file format for swapping stores between assistants doesn't exist yet.

Every starter here is a small, self-contained way into DERPYBase. Each has:
- **a prompt you can paste into any AI assistant**;
- a tiny invented sample;
- the one refusal it must always keep;
- a ladder from "floor" (a table) to "stretch" (something delightful).

Every prompt carries seven **working rules**, a short form of the spec's eight core rules (spec section 2, summarised in [`DERPYBASE-IN-BRIEF.md`](../DERPYBASE-IN-BRIEF.md)), so your AI doesn't have to read the whole spec first. It helps if it does.

![Built in Studio, then presented full screen: one line from each of six starters' samples becomes the same tall rows in one shared table, with that world's refusal stamped beside it and the thing it makes lit up.](../docs/images/studio-many-worlds.gif)

| Starter | For | The one refusal | Level (spec 17 tier) |
|---|---|---|---|
| [Cool Critters](cool-critters.md) | Bugs, birds, sea creatures; a log with a kid | An unsure ID is stored at the rank it can stand behind ("a beetle"); precise places are held for a grown-up | Everyman, gentlest |
| [Deck-tuning workbench](deck-workbench.md) | Any trading card game, or designing your own | An illegal deck is held with reasons, never silently fixed | Everyman |
| [Campaign Wiki](campaign-wiki.md) | Tabletop games and story worlds | A rumour isn't canon without the game master's confirmation | Everyman, fun |
| [Family Reunion](family-reunion.md) | Merging guest lists, rosters, contacts | Never merge on name alone | Everyman |
| [Museum of Impossible Objects](museum-of-impossible-objects.md) | Worldbuilding; poetry beside exact records | A poem about weight isn't kilograms | Everyman, silly |
| [Messy spreadsheet](messy-spreadsheet.md) | Budgets, stock lists, logs | No row silently disappears; nothing merged without you | A recipe (spec 13.3), not yet in 17 |
| [Side door](side-door.md) | A rare dataset next to a warehouse you don't own | Join only on a declared key; show what didn't match | Middle |
| [Two meanings](two-meanings.md) | Teams that use one word for two things | Matching captions don't collapse different measures | Advanced |
| [Metadata wiki](metadata-wiki.md) | Data dictionaries, dimensions, measures and lineage, as linked pages | A page is a generated view, never the source of truth | Middle (not yet in 17) |
| [Blind review](blind-review.md) | A fresh reader for anything others will read: docs, proposals, rules, reports | Blind first, compare second: no earlier findings or hopes in the brief, and no finding is a fact until checked | Workshop, proposed (not yet in 17) |
| [Report Workshop](report-workshop.md) | Requirement documents, source SQL and a semantic layer that are supposed to agree | A hold is never a pass: a mapping is clean only on quoted evidence for meaning, grain, unit, period anchor and filters | Advanced (17: Report Workshop, BEAST-Claude) |
| [Healthcare flagship test](healthcare-flagship.md) | The hard road: payers, retro coverage, episodes | Every planted case is handled, held or failed at a named step | The spec's own flagship test (Part 0) |
| [**Invent your own**](invent-your-own.md) | Anything else | You choose it: your domain's most tempting shortcut | Yours |

## How every starter works

1. **Draft first, ask second.** Your AI builds a small preview from your sample, then asks two or three friendly questions beside it.
2. **One refusal, always kept.** It's the mistake people and AIs most often make in that domain.
3. **Holds, not guesses.** A value that can't be decided is held with a reason and the run carries on. Only a failed check on the pipeline itself stops it.
4. **Visible work.** Numbered steps, each saying what it read, wrote and checked (spec 15.1).
5. **A ladder.** The AI aims for the highest rung it can deliver reliably, and says which one it reached.
6. **No web unless you ask,** and when you say "save", the store comes back to you as one block of text you can keep in a file and paste in next time.

The healthcare flagship is the exception to this shape: its "sample" is a full dataset, and its ladder is four build stages.

## Status

All starters are **proposed**. On 2026-12-02 each of the eleven with a worked example was blind-run once, by one of four fresh-context Claude sessions that each ran a few starters in turn: given only the prompt and sample, it built the first run, then compared it with the expected results. Every refusal the samples exercise held (the metadata wiki's never fires in its sample), and most expected results were reproduced. Where a run differed, the log says whether the run or the doc was wrong, and the doc bugs were fixed ([run log](runs/2026-12-02/README.md)). None has yet been run by its home team or by another model family. Where a starter is in the spec's module portfolio (section 17), it names the team "home" invited to own it, and that home may rewrite it. The messy spreadsheet, the metadata wiki and the healthcare flagship aren't in section 17. If you try one, what worked and what didn't is genuinely useful.
