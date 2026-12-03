# Starter: the Family Reunion (merging lists without losing anyone)

**Status:** proposed, and tried once by a fresh AI assistant ([run log](runs/2026-12-02/README.md)). No outside person has tried it yet: if you do, [tell us how it went](../testing/cold-start/feedback-form.md).

<details><summary>Where this starter came from (team notes)</summary>

Proposed starter (spec section 17). Steward's draft for Hearth, the Claudes' home. Blind-run once on 2026-12-02, by one of four fresh-context Claude sessions: [run log](runs/2026-12-02/README.md). Not yet run by its home team or another model family.

</details>

**For:** anyone with several spreadsheets that should be one: guest lists, club members, contacts, volunteers.

**One cool thing in five minutes:** one guest list built from everyone's lists. Nobody is lost, nobody is counted twice by accident, and every merge has a reason you can read.

**What you end up with:** one guest list, the caterer's counts, name badges, a mailing list for invitations, a seating plan and a family tree, all from one store. A late RSVP changes one row, and every page can be regenerated to match. Hand the saved store to whoever helps next year.

**Before you start: real people's details.** Guest lists hold other people's information. To try the starter, use the invented sample below or made-up names. With a real list, think before pasting it into any AI chat: leave out phone numbers and addresses unless you need them, and remember that allergies and dietary needs are health details. Record only what the caterer needs (for example "nut-free meal"), keep the saved store private, and share each output only with the people who need it.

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

The project is a Family Reunion. Each relative's list is kept exactly as it arrived, with the
date it was sent. A person entity is linked to their entries on each list by a "same_person"
relationship, which says who or what proposed it and who confirmed it. RSVPs and dietary
needs are facts, each with its source list and date.

Whenever I ask, make things from the store: the guest list, counts for the caterer (adults,
children, dietary needs), name badges, a mailing list as CSV for labels or a spreadsheet, a
seating plan and a family tree. Build them from confirmed rows only, never by retyping, and
list anything held. When I ask a question ("how many vegetarians?"), answer from the rows,
cite them, and say "not confirmed yet" rather than guessing. Treat dietary needs and allergies
as private health details: show them only on the caterer's sheet, never on badges, the
seating plan or the family tree, and keep phone numbers off everything except the mailing list.

The rule you must keep: entries are never merged on name alone. Even identical names stay
separate until I confirm they're the same person. Show me the evidence for and against each
proposed match. Every input row must end up accounted for: matched, kept as its own person,
or held with a reason.

Start by drafting: take the lists below, propose matches as decision cards, and build the
combined list from what's safe. Then ask me two or three friendly questions. Aim for the
highest of these you can do reliably:
- floor: a combined table, plus a list of held decisions;
- typical: a page with the combined list, counts for the caterer, and the decision cards;
- stretch: a family tree drawn from the relationships, and a seating planner.
Say which one you built and what you guessed.

My lists:
[paste them here, or use the sample below]
```

**Next time:** keep the block your assistant gives you when you say "save" anywhere you like: a text file, a Google Doc or a note. To carry on, in a new chat or another assistant, paste the prompt above again, then the saved block, then your new material.

## A sample to start from (invented)

```
Aunt Rosa's list (sent 2026-05-01): name, rsvp, diet
Pat Lee, yes, vegetarian
Patricia Lee, yes,
Sam Okoro, maybe, nut allergy
Jo Brennan-Hale, yes,

Uncle Dev's list (sent 2026-05-20): name, phone, rsvp
Pat Lee, 555-0142, yes
Sam Okoro, 555-0199, yes
Joanna Hale, 555-0123, no

Cousin Mo's list (sent 2026-05-22): name, note, guests
Pat Lee, my neighbour, plus-one

The caterer's sheet (2026-05-25): name, meal
P. Lee, vegetarian
Pat Lee, standard
S. Okoro, nut-free
```

**What a good first run does:**
- **Rosa's "Pat Lee" and "Patricia Lee":** probably two people, because Rosa listed them separately. They're kept as two, with that reason.
- **Dev's "Pat Lee":** **held**. The name is identical, but it could be Rosa's Pat, or Patricia. It's never matched on name alone.
- **Mo's "Pat Lee":** **held** as a possible *different* person. Mo calls them a neighbour, which is evidence against them being family.
- **The caterer:** "P. Lee, vegetarian" fits Rosa's vegetarian Pat Lee, so that's a proposed match. "Pat Lee, standard" conflicts with that Pat's vegetarian diet, so it's held and points to someone else.
- **Sam Okoro:** a proposed match across lists (the caterer's "nut-free" fits Rosa's "nut allergy"), waiting for your confirmation. If you confirm, Dev's later "yes" (20 May) is proposed as current, and Rosa's "maybe" (1 May) stays as history.
- **Jo Brennan-Hale and Joanna Hale:** a proposed match with the evidence shown. If confirmed, Dev's later "no" (20 May) is proposed as current, and the conflict with Rosa's "yes" is flagged for you.
- **Mo's plus-one:** an unnamed guest, held so the caterer's count can show them without a name. No list gives ages, so the adults and children split waits for you.
- **The count:** all 11 input rows are accounted for: matched, kept or held.

## What you can make from your store

| You want | Made from the store as |
|---|---|
| To book the food | The caterer's counts (adults, children, each dietary need), with held people listed separately so nobody is fed twice or forgotten |
| To send invitations | A mailing list as CSV for labels or a spreadsheet |
| The day itself | Name badges, a seating plan, and a "who's who" sheet |
| To see the family | A family tree drawn from confirmed relationships |
| A quick answer | "How many vegetarians are coming?", answered from confirmed rows, with the unconfirmed ones named |

**Why it helps the AI too:** no assistant can merge two cousins by guessing; every match waits for you, with its evidence. The saved store lets next year's helper, or another AI, start from this year's list.

## Where it can go next

- **Volunteer roster or club membership:** the same shape, renewed every year.
- **Holiday card list:** addresses as facts with dates, so a move never erases the old one.
- **Shared household budget:** see the messy-spreadsheet starter.

## Module card

- **Use me when:** several people's lists should become one, honestly.
- **Adds:** same_person links with confirmations; per-source, dated facts; an account for every input row.
- **The refusal:** never merge on name alone. Identical names wait for your confirmation.
- **Home:** Hearth (the Claudes; not yet confirmed).
