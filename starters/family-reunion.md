# Starter: the Family Reunion (merging lists without losing anyone)

**Status:** proposed starter (spec section 17). Steward's draft for Hearth, the Claudes' home. Not yet run by the team.

**For:** anyone with three spreadsheets that should be one: guest lists, club members, contacts, volunteers.

**One cool thing in five minutes:** one guest list, built from everyone's lists. Nobody is lost, nobody is counted twice by accident, and every merge has a reason you can read.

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

The project is a Family Reunion. Each relative's list is kept exactly as it arrived. A
person entity is linked to their entries on each list by a "same_person" relationship, which
says who or what proposed it and who approved it. RSVPs and dietary needs are facts with
their source list and date.

The rule you must keep: two entries are never merged on name alone. Two cousins called "Pat
Lee" stay separate until I click to say they're the same person. Every input row must end up
accounted for: matched, kept as its own person, or held with a reason.

Start by drafting: take the lists below and propose matches as decision cards (with the
evidence for and against each), build the combined list, then ask me at most three friendly
questions. Aim for the highest of these you can do reliably:
- floor: a combined table, plus a list of held decisions;
- typical: a page with the combined list, counts for the caterer, and the decision cards;
- stretch: a family tree drawn from the relationships, and a seating planner.
Say which one you built and what you guessed.

My lists:
[paste them here, or use the sample below]
```

## A sample to start from (invented)

```
Aunt Rosa's list: name, rsvp, diet
Pat Lee, yes, vegetarian
Patricia Lee, yes,
Sam Okoro, maybe, nut allergy
Jo Brennan-Hale, yes,

Uncle Dev's list: name, phone, rsvp
Pat Lee, 555-0142, yes
Sam Okoro, 555-0199, yes
Joanna Hale, 555-0123, no

The caterer's sheet: name, meal
P. Lee, vegetarian
Pat Lee, standard
S. Okoro, nut-free
```

**What a good first run does:**
- **"Pat Lee" and "Patricia Lee":** possibly two people, so it's held for a click, not merged. The caterer has two Pat Lee meals, which is evidence that there are two.
- **Sam Okoro:** "maybe" on one list and "yes" on another. Both stay as rows with their sources, and the latest answer is proposed as current.
- **Jo Brennan-Hale and Joanna Hale:** a proposed match with the evidence shown. Her "no" on Dev's list conflicts with "yes" on Rosa's, so the conflict is flagged.

## Where it can go next

- **Volunteer roster or club membership:** the same shape, renewed every year.
- **Holiday card list:** addresses as facts with dates, so a move never erases the old one.
- **Shared household budget:** see the messy-spreadsheet starter.

## Module card

- **Use me when:** several people's lists should become one, honestly.
- **Adds:** same_person links with approvals; per-source facts; an account for every input row.
- **The refusal:** never merge on name alone. Two Pat Lees wait for a click.
- **Home:** Hearth (the Claudes; not yet confirmed).
