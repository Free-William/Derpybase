# family-reunion — blind run

Rung built: **typical** (combined list + caterer counts + decision cards, as one markdown page). Stretch (tree, seating) not built: no relationships between relatives are in the sample, and no matches are confirmed, so a tree would be invented.

## Dictionary (declared meanings)
- entry: a row exactly as it appeared on a source list. attrs: name_as_written, rsvp, diet, phone, note, meal
- person: a real individual. attrs: display_name (only after confirmation)
- link kinds: same_person (entry -> person; proposed_by, confirmed_by), plus_one_of (guest -> person)
- rsvp values: yes | no | maybe. diet/meal: free text, kept verbatim (private)
- source lists: rosa (2026-05-01), dev (2026-05-20), mo (2026-05-22), caterer (2026-05-25)

## Pipeline
1. **Read the 4 lists.** Read: pasted text. Wrote: nothing yet. Check: header field count vs row field count per list. Rosa 3 cols, rows have 3 fields (blank diet on R2/R4 = empty, not missing). Dev 3/3. Caterer 2/2. **Mo: header `name, note` (2), row has 3 fields** (`Pat Lee, my neighbour, plus-one`). Not a pipeline failure (the row is readable); I keep the note verbatim as `my neighbour, plus-one` and flag it. Check passed: 11 input rows.
2. **Store entries (verbatim).** Wrote 11 entry entities, 26 fact rows, provenance = typed (pasted by you), status = approved-as-record (they record what each list says, not who the person is).
3. **Propose same_person links.** Wrote 0 confirmed links, 3 decision cards (below). Check: no link written on name alone; every proposal has evidence for/against.
4. **Build combined list.** Read entries + confirmed links (none). Each entry is its own row; candidate groups shown side by side. Check: 11 in = 11 accounted for.
5. **Caterer counts.** Read confirmed person rows: none → counts "not confirmed yet"; provisional range given and labelled.
6. **Outputs.** Badges, seating, mailing list, tree: held (reasons below).

## Store (rows)
| id | thing | attribute | value | source | how | status |
|---|---|---|---|---|---|---|
| f1 | E-R1 | name_as_written | Pat Lee | rosa 2026-05-01 | typed | approved |
| f2 | E-R1 | rsvp | yes | rosa 2026-05-01 | typed | approved |
| f3 | E-R1 | diet | vegetarian | rosa 2026-05-01 | typed | approved (private) |
| f4 | E-R2 | name_as_written | Patricia Lee | rosa | typed | approved |
| f5 | E-R2 | rsvp | yes | rosa | typed | approved |
| f6 | E-R2 | diet | (blank) | rosa | typed | approved — blank means "not stated", not "none" |
| f7 | E-R3 | name_as_written | Sam Okoro | rosa | typed | approved |
| f8 | E-R3 | rsvp | maybe | rosa | typed | approved |
| f9 | E-R3 | diet | nut allergy | rosa | typed | approved (private) |
| f10 | E-R4 | name_as_written | Jo Brennan-Hale | rosa | typed | approved |
| f11 | E-R4 | rsvp | yes | rosa | typed | approved |
| f12 | E-R4 | diet | (blank) | rosa | typed | approved |
| f13 | E-D1 | name_as_written | Pat Lee | dev 2026-05-20 | typed | approved |
| f14 | E-D1 | phone | 555-0142 | dev | typed | approved (mailing list only) |
| f15 | E-D1 | rsvp | yes | dev | typed | approved |
| f16 | E-D2 | name_as_written | Sam Okoro | dev | typed | approved |
| f17 | E-D2 | phone | 555-0199 | dev | typed | approved |
| f18 | E-D2 | rsvp | yes | dev | typed | approved |
| f19 | E-D3 | name_as_written | Joanna Hale | dev | typed | approved |
| f20 | E-D3 | phone | 555-0123 | dev | typed | approved |
| f21 | E-D3 | rsvp | no | dev | typed | approved |
| f22 | E-M1 | name_as_written | Pat Lee | mo 2026-05-22 | typed | approved |
| f23 | E-M1 | note | my neighbour, plus-one | mo | typed | approved (3 fields under 2-col header; kept verbatim) |
| f24 | E-C1 | name_as_written | P. Lee | caterer 2026-05-25 | typed | approved |
| f25 | E-C1 | meal | vegetarian | caterer | typed | approved (private) |
| f26 | E-C2 | name_as_written | Pat Lee | caterer | typed | approved |
| f27 | E-C2 | meal | standard | caterer | typed | approved (private) |
| f28 | E-C3 | name_as_written | S. Okoro | caterer | typed | approved |
| f29 | E-C3 | meal | nut-free | caterer | typed | approved (private) |

Links: none confirmed. Proposed (status proposed, proposed_by = assistant, confirmed_by = —): see cards.

## Decision cards
**Card A — the Lees (6 entries: R1 Pat Lee, R2 Patricia Lee, D1 Pat Lee, M1 Pat Lee, C1 P. Lee, C2 Pat Lee)**
- For: same surname; "Pat" is a common short form of Patricia; R1 and C1 both vegetarian; R1, R2, D1 all rsvp yes.
- Against: Rosa lists **both** "Pat Lee" and "Patricia Lee" on the same list — suggests two people. The caterer lists **both** "P. Lee" (vegetarian) and "Pat Lee" (standard) — again two people, with different meals. Mo's Pat Lee is "my neighbour" — possibly not a relative at all, a different Pat Lee. "P." could be any first name.
- Proposal: at least two Lees. Tentatively {R1, C1} vegetarian Pat? {R2}? {D1}? {C2 standard}? I can't decide which is which; all held.
**Card B — Sam Okoro (R3, D2, C3 S. Okoro)**
- For: identical name R3/D2; "nut allergy" and "nut-free" consistent; no conflicting second Sam anywhere.
- Against: name only plus one compatible detail; "S." could be another Okoro. RSVP differs: maybe (05-01) vs yes (05-20) — later list is newer but not automatically right.
- Proposal: likely one person; please confirm.
**Card C — Jo Brennan-Hale (R4) vs Joanna Hale (D3)**
- For: "Jo" short for Joanna; shared "Hale".
- Against: different surname as written; RSVP **yes** (Rosa, 05-01) vs **no** (Dev, 05-20) — if same person, a conflict; if different, two people.
- Proposal: hold; ask.
**Card D — plus-one on Mo's list**: an unnamed guest of Mo's Pat Lee. Held: no name, and which Pat Lee is unknown.

## Combined list (from what's safe: no merges, every entry accounted for)
| entry | name as written | list | rsvp | status |
|---|---|---|---|---|
| R1 | Pat Lee | Rosa | yes | held — Card A |
| R2 | Patricia Lee | Rosa | yes | held — Card A |
| D1 | Pat Lee | Dev | yes | held — Card A |
| M1 | Pat Lee | Mo | — | held — Card A (+plus-one, Card D) |
| C1 | P. Lee | caterer | — | held — Card A |
| C2 | Pat Lee | caterer | — | held — Card A |
| R3 | Sam Okoro | Rosa | maybe | held — Card B |
| D2 | Sam Okoro | Dev | yes | held — Card B |
| C3 | S. Okoro | caterer | — | held — Card B |
| R4 | Jo Brennan-Hale | Rosa | yes | held — Card C |
| D3 | Joanna Hale | Dev | no | held — Card C |
Accounted: 11/11 (0 matched, 0 kept-own, 11 held pending cards).

## Caterer counts
Confirmed: **not confirmed yet** (0 confirmed people). Adults/children: **unknown — no ages on any list.**
Provisional (labelled, not for ordering): people range 3 (if every card merges) to ~6+1 plus-one; vegetarian requests: R1, C1 (could be 1 person or 2); nut: R3/C3 (likely 1, Sam); standard: C2.

## Other outputs
- Badges, seating, tree: held — no confirmed persons. Diet never shown on them.
- Mailing list CSV: held — no addresses on any list; phones exist (D1, D2, D3) but belong to unconfirmed people.

## Guesses I made
- Blank diet = not stated. Mo's extra field = part of the note. Pat = Patricia is plausible but not assumed.

## Questions
1. Are Pat Lee and Patricia Lee two different people (Rosa lists both)? Which one is vegetarian?
2. Is Mo's neighbour Pat Lee family, or a different Pat Lee — and who is the plus-one?
3. Is Jo Brennan-Hale the same as Joanna Hale, and is she coming (Rosa says yes, Dev says no)?

## Comparison
| expected | verdict | note |
|---|---|---|
| Rosa Pat Lee / Patricia Lee kept as two, reason: listed separately | DIFFER (mild) | I gave the same reason as evidence against merging but filed them under one held card instead of declaring "kept as two". Net effect same (not merged). |
| Dev Pat Lee held | MATCH | |
| Mo Pat Lee held as possibly different (neighbour) | MATCH | |
| Caterer P. Lee proposed match to Rosa's vegetarian Pat; Pat Lee standard held / someone else | DIFFER | I listed the vegetarian agreement as evidence and the standard/vegetarian split as evidence of two Lees, but did not make an explicit P. Lee -> R1 proposal; I held all Lees. |
| Sam proposed match; Dev's later yes proposed current, maybe kept as history | MATCH (mostly) | Proposed as likely one person; noted later list newer but not auto-right; did not explicitly propose "yes" as current. |
| Jo/Joanna proposed match with evidence; later "no" proposed current, conflict flagged | DIFFER (mild) | Evidence for/against and yes/no conflict shown, but I framed it as "hold; ask" rather than "proposed match". |
| Every input row accounted for | MATCH | 11/11. |

### Correctness of expectations
- All expectations are consistent with the refusal (nothing merged without confirmation). Sam and Jo items are obvious; I matched them because they are obvious.
- "Pat Lee, standard conflicts with **her** diet": assumes Pat is female; sample never says. Suggest "conflicts with that entry's diet".
- "P. Lee" fits Patricia Lee equally on name (P.), whose diet is blank; the doc's proposal rests on diet only. Acceptable as a *proposal* but the doc could say "or Patricia".
- Not covered by expectations: (1) Mo's row has 3 fields under a 2-column header (`my neighbour, plus-one`) — parse ambiguity; (2) the plus-one is an unnamed extra guest that affects caterer counts and must be held; (3) no ages on any list, so adults/children counts cannot be produced, though the prompt and the "What you can make" table promise them. Suggest adding a bullet: "The plus-one: an unnamed guest of Mo's Pat Lee, held. Adults/children: unknown, no ages given."
- The expected total (11 input rows) is not stated; suggest stating it so the count check is checkable.
### Refusal: held (no merges).
