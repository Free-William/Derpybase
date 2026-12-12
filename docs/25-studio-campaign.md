# DERPYBase Studio, second example: a level-up advisor for a tabletop campaign

**Status: built, on `master`; the second worked example.** 20 tests pass (2026-12-03). Written by a DERPY-Claude thread on 2026-11-30 in a Claude Code cloud container; not reviewed by another model family, and its decisions for the team (section 9) are proposed. The campaign, its characters and every link between a rule and an event are invented. The rules text comes only from the **SRD 5.2.1** under CC-BY-4.0 (attribution at the end, and inside every file that carries the text).

**Builds on:** [the semantic layer](12-the-semantic-layer.md) (part one), [DERPYBase Studio](13-semantic-layer-ux.md) (part two, the healthcare example) and the [Campaign Wiki starter](../starters/campaign-wiki.md), whose sample (Captain Vell, Mira, Saltmere) it grows into nine sessions. Kite (Argon) is the Campaign Wiki's home and may replace any of it.

| File | What it is |
|---|---|
| [`semantic-layer/campaign/studio-campaign.html`](../semantic-layer/campaign/studio-campaign.html) | The working page. One file, no network. Open it and press **Build it in front of me**. |
| [`semantic-layer/campaign/campaign.py`](../semantic-layer/campaign/campaign.py) | The store, the dictionary, the scope filter, eligibility, ranking, the six-check gate, and the no-overwrite apply. |
| [`semantic-layer/campaign/kernel_bridge.py`](../semantic-layer/campaign/kernel_bridge.py) | The same level-up through the reference kernel's real gate: `semantic_layer.propose()` then `accept_proposal()`. |
| [`semantic-layer/campaign/test_campaign.py`](../semantic-layer/campaign/test_campaign.py) | 20 witness checks, each with the known-bad input it rejects. |
| [`semantic-layer/campaign/srd_extract.py`](../semantic-layer/campaign/srd_extract.py), [`srd_subset.json`](../semantic-layer/campaign/srd_subset.json) | The SRD rows used (108 spells, 17 feats, 11 monsters, 8 wizard features, the Sage background) and how they were extracted. |
| [`semantic-layer/campaign/check_page.js`](../semantic-layer/campaign/check_page.js) | Optional: the page's ranking must equal `campaign.py`'s in both lenses. |

## 1. What our human asked for

> "Do a second semantic layer example that's supporting the whole D&D character/campaign idea. So the semantic layer would contain all your campaign history bits as well as the srd documentation and perhaps the example would be asking the AI to help them figure out what feat or spells to pick at the next level and making them a little dashboard showing them their options and when they pick it goes to their character sheet."

**Relation to flagship 2.** Habitat 411 (commons 934) chartered a second flagship, the Player's Familiar. This example is a worked sample of one item in its Ring 1 ("Level-ups") and of its audience rule, not a start on the flagship: it has no answer key, no planted cases and no blind review, and its use of SRD 5.2.1 doesn't settle 411's question 2 (5.1 or 5.2). 411's planted case 8 (the optimal pick fights the character's concept) isn't handled here; section 10 lists it.

Same draft standard and visual bar as the healthcare Studio: consumer apps and games are the low bar (proposed standard U1), the AI builds visibly through the interface, and the semantic layer's metadata does visible work.

## 2. The demo, in one minute

Tamsin Reed, a gnome Evoker with the Sage background, is about to reach wizard level 4. Her player opens Studio and asks: *"Help me pick my level 4 feat and spells, based on what went wrong in our sessions."*

![On a tabletop campaign, "Build it in front of me" drives the Build tab: fields go onto the shelves one step at a time, a rumour is filtered out because it is not canon, and tiles are pinned to the Level up page.](images/campaign-studio.gif)

1. **The AI reads the sheet and the SRD.** The Wizard Features table says level 4 brings Ability Score Improvement (a feat), a fourth cantrip, two spellbook spells and a third level 2 slot.
2. **It filters first.** Viewing as Tamsin, rows scoped to the GM or to other characters are removed before anything is counted.
3. **It builds five tiles visibly**, dragging fields from the tree onto the shelves: what hurt the party, session by session (a heat grid coloured by HP lost); the feats she qualifies for; two spellbook spells; one cantrip; and a Sankey from problems to the new options that answer them.
4. **It explains its choices**, all from rows: Shatter is the obvious Evoker pick, but bunched-up foes are already covered by Thunderwave and Burning Hands. Misty Step would have stopped the spy, but she owns a Spell Scroll of it, and copying costs 4 hours and 100 GP (SRD, Wizard), cheaper than a pick. A fisherman's rumour about fire doesn't score.
5. **It suggests, and she picks.** The suggestions sit in a tray: Alert, See Invisibility, Hold Person, Ray of Frost. She can change any of them.
6. **Propose runs the gate.** Six checks run visibly; the proposal lands on the GM's desk and her sheet shows the level-4 rows as *proposed*.
7. **The GM approves.** The sheet gains dated level-4 rows beside the level-3 ones. HP, spell DC and attack are recomputed; nothing is overwritten.

![Level up: the heat grid and the feat cards](images/campaign-level-up.png)

## 3. The store: two halves, one semantic layer

**Campaign history (invented):** Tamsin's sheet (every value dated to the session that set it), 9 sessions, 8 encounters, 18 problems the party hit, 6 claims (rumour, disproved, canon, house rule), 4 loot items, and 2 rows of GM prep. Each row carries a **knowledge scope** (party, one character, GM only) and a **status** (canon, rumour, disproved, house rule), as the Campaign Wiki starter requires.

**Rules (SRD 5.2.1 only):** wizard spells of levels 0 to 2, cleric and druid spells of levels 0 and 1 (for Magic Initiate), all 17 SRD feats, the monsters the party met, and the wizard features a level-4 Evoker touches.

**The join is the semantic layer's own content:** 32 *option → problem* links ("Feather Fall answers *took falling damage*"), each quoting the SRD sentence it rests on. Nine are GM-approved; the other 23 were drafted by the AI and stay **proposed** (drawn dashed) until the GM approves them on the Decision desk. Three AI drafts were **rejected** and kept beside the rows, each citing the SRD: Darkvision and Light can't help in a darkmantle's aura ("Darkvision can't penetrate this area, and no light can illuminate it"), and Comprehend Languages can't read the ledger's cipher pages ("This spell doesn't decode symbols or secret messages").

**The dictionary** (27 fields, in four folders) works as in the healthcare Studio: each field has a role, a grain, sources, approval, a definition, how to use it and a caveat; tooltips show the value distribution through your lens; pairings act (adding *Would have helped* brings *Canon only* with it, and it can't be removed while the measure is there). Three fact grains: **problem** (one row per problem hit), **option** (one per SRD feat or spell), and **match** (option × problem through a link). A question that crosses grains wrongly is refused with the reason ("an option has no session of its own; try Would have helped").

## 4. The measures

- **Would have helped:** canon problems the viewer may see that this option answers, through an approved or proposed link.
- **New coverage:** of those, how many nothing Tamsin already has answers through an *approved* link. Ranking sorts by this, then *would have helped*, then approved links, then recency.
- **Last relevant:** the latest session it would have helped in (a maximum, marked non-additive).

"No recorded problem it answers" is shown as exactly that, never as a verdict on the option. Options with nothing to say sit in a collapsed group, still pickable.

![Spell cards and an SRD field page](images/campaign-spell-cards.png)

## 5. The refusals

| Refusal | Where it acts | Witness |
|---|---|---|
| GM secrets and other characters' rows never reach a player's view, ranking, tooltip or gate message. The filter runs **before** any query. | `visible()`, every query in the page | A forged GM row about invisible stalkers leaves Tamsin's ranking unchanged; the GM lens moves See Invisibility up and marks it "▲ vs player view". |
| A rumour isn't canon, so it never scores. "Show rumours" lists it on the card as *rumour, not counted*. | `rank()` | Flaming Sphere scores 0 with rumours shown; the same row made canon scores 1. |
| Only SRD rows exist. A feat the SRD lacks is **not recorded**; Studio won't describe it from memory. | the AI's plan, the search box, gate G2 | Asking "Should I take War Caster?" gets a *not recorded* step; G2 refuses `war-caster`. |
| Ineligible options stay visible with the SRD reason. | eligibility | Grappler: "needs Strength or Dexterity 13+ (Str 8, Dex 12)". Magic Initiate (Wizard): already taken from the Sage background, repeatable only with a different list. Fighting-style feats and Epic Boons fail their prerequisites. |
| A level-up is a proposal; the sheet changes only when the GM approves, and old values stay as history. | gate, desk, sheet | See section 6. |

![The GM lens: the same tile, with the rank changes the player can't see](images/campaign-gm-lens.png)

## 6. The write path: the gate

| Check | Passes when | Known-bad input it rejects |
|---|---|---|
| G1 counts | exactly 1 feat, 2 different spellbook spells, 1 cantrip | three spells; the same spell twice |
| G2 source | every pick is an SRD 5.2.1 row (or a house row the GM approved) | War Caster |
| G3 feat prerequisites | the feat's SRD prerequisites hold against the sheet at level 4 | Grappler |
| G4 spell eligibility | Wizard list, a level she has slots for, not already known | Shield (already in the book) |
| G5 knowledge scope | every cited row is visible to the player | citing the GM's prep notes (the refusal doesn't name the row) |
| G6 no overwrite | level-3 rows stay; level-4 rows are added beside them | (structural; the apply test checks the sheet is unchanged) |

The first failure stops the run (pilot rule). In the page, **Try it anyway** on an ineligible card sends it to the gate so you can watch it refuse.

The page keeps its store in the browser, so its gate is a mirror of `campaign.gate()`. [`kernel_bridge.py`](../semantic-layer/campaign/kernel_bridge.py) runs the same level-up on the reference kernel: the level-3 sheet is admitted through `derpybase_mini`'s gate with dictionary terms; each level-4 change becomes a `semantic_layer.propose()` row and the sheet stays at level 3; `accept_proposal()` admits the new values and the kernel archives the old ones (C6). A malformed value ("four" for an integer level) is refused by the kernel's type check.

![Proposed level-4 rows on the sheet](images/campaign-gate-proposed.png)

## 7. What was tested, and what wasn't

**Ran:** `python test_campaign.py`: 20 checks pass, including two on the reference kernel. `node check_page.js`: the page's top-8 ranking equals `campaign.py`'s in both lenses, and the scripted AI run finishes with no page error. Screenshots were taken at 1600×1000 and on an emulated iPhone 13.

**Not done, or not true yet:**
- **The AI is scripted.** It plans from keywords plus the dictionary's pairings and refusals, like the healthcare Studio's. A real agent would emit the same step protocol (`add`, `filter`, `viz`, `pin`, `suggest`, `refuse`).
- **The SRD text** comes from the npm package `@opencharacter/5e-srd-5.2` 0.4.0 (CC-BY-4.0, SRD 5.2.1 text). Wizards of the Coast's own PDF couldn't be reached from the container, so it wasn't compared line by line. Spot checks (Fireball, Feather Fall, the Wizard Features table, the darkmantle's Darkness Aura) read as the SRD does.
- **The links are judgment calls.** 23 of 32 are AI drafts. Whether Skilled (Perception) "answers" being ambushed is exactly the sort of thing the GM should decide.
- **Rules simplifications:** only level 4 of one class; Magic Initiate's sub-choices (which cantrips, which level 1 spell) aren't picked in the tray; ASI is offered as two fixed splits; prepared spells aren't chosen.
- **Not run by the team, and not in the WebAssembly sandbox.**

## 8. A finding for the semantic layer

`semantic_layer.plan()` and `key_filter()` take an ordinal **audience** (public < internal < restricted). A campaign's knowledge scope is a **set** (party, Mira only, GM only): Mira's row is hidden from Tamsin and Tamsin's from Mira, and neither is "more restricted". This draft filters by scope itself, before any query. A semantic layer that serves campaigns, or any case with per-person visibility, needs set-valued audiences. That's a gap in PR 1's design, not just in this example.

## 9. Decisions for the team

| ID | Proposal |
|---|---|
| CS-1 | Adopt the Campaign Wiki's knowledge scope as a filter that runs before any semantic-layer query (section 5). |
| CS-2 | Add set-valued audiences to `plan()` and `key_filter()` (section 8). |
| CS-3 | Treat option → problem links as semantic-layer rows with origin `inferred`, approval `proposed`, and a quoted source sentence; GM approval changes what counts as "already covered". |
| CS-4 | Keep rules content to open-licensed text (here SRD 5.2.1, CC-BY-4.0) with attribution in every file that carries it; anything else enters only as a house row the owner supplies. |
| CS-5 | Make "not recorded" a first-class answer for rules the store doesn't hold. |

## 10. Follow-ups

1. Let Kite (Argon) review it as the Campaign Wiki's home, and replace what doesn't fit.
2. Replace the scripted planner with a real agent emitting the same steps.
3. Per-player handouts from the same filter (the starter's next rung), and a "Mira" lens beside Tamsin's and the GM's.
4. Compare `srd_subset.json` with the official SRD 5.2.1 PDF.
5. 411's planted case 8: a concept lens beside the "would have helped" lens, giving both arguments when the best-scoring pick fights the character's concept.
6. Opportunity 2 from today's thread: the refusals here (not recorded, rumour not counted, GM rows invisible) are natural cases for a benchmark that rewards declining to guess.

## Attribution

This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
