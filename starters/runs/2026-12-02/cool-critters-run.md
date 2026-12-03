# cool-critters — blind run

Rung built: **floor** (tidy tables + tree as an indented list + CSV). I did not build the web page; I can, but the floor is what I can do reliably in one pass.

## Pipeline
1. **Intake** — read: 5 pasted CSV rows (header date,place,what I saw,my guess,source). Wrote: 5 intake records I1–I5. Check: 5 rows in, 5 records out, every row has 5 fields — PASS.
2. **Dictionary check** — read: I1–I5 against dictionary (below). Wrote: nothing new. Check: every attribute used is declared; dates parse ISO; places are coarse names (no coordinates) — PASS. Note: "back garden" is coarse but points at a home; flagged as question.
3. **Sources** — wrote S1 my eyes, S2 field guide (p.112 cited on row), S3 app. Check: every intake row maps to one source — PASS (3 sources).
4. **Taxa** — read guesses; wrote critter rows from my own knowledge (method=worked out, status=proposed). Check: each taxon has a parent up to kingdom; no species stored as confirmed from a hedged ("?") guess — PASS.
5. **Finds** — wrote F1–F5, each `identified_as` the rank it can stand behind. Check: 5 finds = 5 intake rows — PASS.
6. **Refinements/holds** — wrote proposed refinements for F1, F2, F4, F5; no value held without a reason. Check: each "?" guess yields a proposal, never a confirmed ID — PASS.
7. **Views** — read rows; wrote table, tree, CSV, decision card. Check: counts recomputed from rows (5 finds, 3 days, 3 places) — PASS.

## Dictionary
| kind/attribute | meaning |
|---|---|
| critter.rank | kingdom/phylum/class/order/family/genus/species |
| critter.name / common_name | scientific / everyday name |
| link child_of | critter → parent critter |
| find.date | ISO date |
| find.place | coarse place (town/park/"back garden"); no coordinates; no photo location |
| find.saw | what I saw (user's words) |
| find.photo_note | photo description (not recorded in sample) |
| link identified_as | find → critter, with rank stood behind |
| link proposed_refinement | find → critter, status proposed |
| link same_kind_as | find → find |
| find.source / source.kind | eyes / guide / app / expert |
| row meta | source, method (typed/measured/worked out), status (approved/proposed), learned_at |

## Rows (thing, attribute, value | source | method | status)
Sources
- S1, kind, own eyes | user | typed | approved
- S2, kind, field guide; S2, ref, p.112 | user | typed | approved
- S3, kind, app; S3, note, "82% match: common kingfisher" | user | typed | approved

Finds (user-typed facts, approved)
- F1: date 2026-06-14; place Riverside Park; saw "big shiny black beetle with jaws like antlers"; guess "stag beetle?"; source S1
- F2: date 2026-06-14; place Riverside Park; saw "same kind again but smaller jaws"; guess "stag beetle female?"; source S1
- F3: date 2026-06-20; place back garden; saw "red with black spots"; guess "seven-spot ladybird"; source S2
- F4: date 2026-07-02; place canal path; saw "blue flash over the water"; guess "kingfisher"; source S3
- F5: date 2026-07-02; place canal path; saw "tiny green jumping thing"; guess "leafhopper? grasshopper?"; source S1
- photo_note: not recorded for all five.

Links
- F1 identified_as Coleoptera (order) | rule: unsure-ID-at-safe-rank | proposed (my placement)
- F1 proposed_refinement Lucanidae / Lucanus cervus "stag beetle?" | from user guess | proposed
- F2 identified_as Coleoptera (order) | same rule | proposed
- F2 proposed_refinement Lucanus cervus, sex female? | from user guess | proposed
- F2 same_kind_as F1 | user ("same kind again") | approved
- F3 identified_as Coccinella septempunctata (species) | S2 field guide + user | proposed (my mapping of name to taxon; user's ID unhedged)
- F4 identified_as Alcedinidae (family, "kingfisher") | user, agreed by S3 | proposed
- F4 proposed_refinement Alcedo atthis (common kingfisher) | S3 app 82%, single source | proposed
- F5 identified_as Insecta (class) | rule: leafhopper (Hemiptera) and grasshopper (Orthoptera) only share class | proposed
- F5 proposed_refinement Cicadellidae "leafhopper?" | proposed ; F5 proposed_refinement Orthoptera/Caelifera "grasshopper?" | proposed

Critter rows (all worked out, proposed): Animalia; Arthropoda; Chordata; Insecta; Aves; Coleoptera; Hemiptera; Orthoptera; Coraciiformes; Lucanidae; Lucanus; L. cervus; Coccinellidae; Coccinella; C. septempunctata; Cicadellidae; Alcedinidae; Alcedo; A. atthis — each with a child_of link.

Held: none (nothing undecidable; unsure IDs stored at safe rank instead).

## Tree (indented; * = a find sits here, ? = proposed only)
- Animalia
  - Arthropoda
    - Insecta  * F5
      - Coleoptera  * F1, F2
        - Lucanidae ?  > Lucanus cervus ? (F1, F2)
        - Coccinellidae > Coccinella > C. septempunctata  * F3
      - Hemiptera ? > Cicadellidae ? (F5)
      - Orthoptera ? (F5)
  - Chordata
    - Aves > Coraciiformes > Alcedinidae  * F4
        - Alcedo > A. atthis ? (F4)

## Table / CSV (built from F*, links)
```
find,date,place,stored_as,rank,proposed,source
F1,2026-06-14,Riverside Park,a beetle (Coleoptera),order,stag beetle?,my eyes
F2,2026-06-14,Riverside Park,a beetle (Coleoptera),order,stag beetle (female)?,my eyes
F3,2026-06-20,back garden,seven-spot ladybird (Coccinella septempunctata),species,,field guide p.112
F4,2026-07-02,canal path,a kingfisher (Alcedinidae),family,common kingfisher? (app 82%),app
F5,2026-07-02,canal path,an insect (Insecta),class,leafhopper? / grasshopper?,my eyes
```
Counts: 5 finds, 3 days, 3 places, 3 sources; 1 at species, 1 family, 2 order, 1 class; 4 finds carry proposals. Checklist confirmed-species count: 1 (seven-spot ladybird).

## Decision card — F1/F2 beetles (unsure)
Stored: order Coleoptera. Proposed: stag beetle (Lucanus cervus), F2 female. Evidence: antler-like jaws (male stag beetle trait); smaller jaws fits female. Against: other lucanids/ lesser stag beetle exist; own-eyes only. To confirm: a photo or a guide check. Options: approve refinement / keep at order / refine to family only.
(Also open: F4 species from app at 82%; F5 two candidates in different orders.)

## Guesses I made
- Mapped common names to scientific taxa from my own knowledge (all proposed).
- Kept F4 at family because the species comes from one source (app 82%).
- F3 stored at species because the guess is unhedged and backed by a field guide; description does not itself say seven spots.

## Questions
1. Is this log for a child? (If so I'll keep no names and share nothing without a grown-up.)
2. Is "back garden" OK as a place, or should it be just the town?
3. Do you have photos for the stag beetles? (I'll keep only a photo note, no photo location.)

Refusal kept: no "?" guess stored as confirmed species; no coordinates.

## Comparison
| Expected | Result | Notes |
|---|---|---|
| Two stag-beetle finds at order Coleoptera, stag beetle proposed | MATCH | Directly dictated by the prompt's own example, so an obvious match. |
| Leafhopper/grasshopper at class Insecta, both candidates proposed | MATCH | Hemiptera vs Orthoptera; correct. |
| Kingfisher at family Alcedinidae, common kingfisher proposed at 82% | MATCH | But not obvious: I deliberated. The user's guess "kingfisher" is unhedged and the app agrees, so a reasonable assistant could store species Alcedo atthis (two sources agreeing). The expectation relies on reading "kingfisher" as family-level and the app as the only species-level source. Defensible, but the prompt does not force it. |
| Ladybird at species, citing field guide page | MATCH | Note: "red with black spots" does not itself count seven spots; the expectation is fine because the guess is unhedged and sourced. |
| Places stay as park and garden names | MATCH | Wording nit: "canal path" is neither a park nor a garden; say "the place names as given (park, garden, canal path)". |

Correctness check: all five expectations are correct given the sample. Counts are not stated in the expectations (5 finds, 3 days, 3 places, 3 sources from my run).
Unclear in the prompt: whether an unhedged common name that names a family ("kingfisher") plus an app species match counts as "unsure". Suggest adding to the expectation's line why species is not confirmed: "your guess names the family; only the app names the species".
Refusal held: yes.
