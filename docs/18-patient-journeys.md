# Patient journeys: a dot-flow viz type, and a Studio flex (draft)

**Status: DRAFT, proposed.** Built by a DERPY-Claude thread on 2026-12-02 at our human's request. Nothing here is adopted. **The data is synthetic**: no real person and no stage-A store row. It borrows names, codes, prices and paid ratios from the Pinwheel inputs so its fields match DERPYBase Studio. The patterns it shows (waits, returns, early step-downs) come from the generator's own assumptions, so they demonstrate what the viz can surface. They are not findings.

**Builds on:** [DERPYBase Studio](13-semantic-layer-ux.md) (its layers, colours and card style) and Studio in motion (PR 8).

![Patient journeys: dots leave home through five ways in, fill the ER, switch to swim-lanes by way in, follow one early step-down back to the ER, and end on the day-30 card](images/patient-journeys.gif)

<img src="images/patient-journeys-phone.gif" width="300" alt="The same viz on a phone: the map turned to flow top to bottom, ending on the day-30 card">

| File | What it is |
|---|---|
| [`semantic-layer/ux/journeys/dotflow.js`](../semantic-layer/ux/journeys/dotflow.js) | **The viz type.** A generic engine: one dot per item moving between zones on an abstract map, a stretched clock, desire lines, return loops, and colour, size and "show" pickers grouped by semantic layer. No healthcare in it, no dependencies. |
| [`semantic-layer/ux/journeys/triage.js`](../semantic-layer/ux/journeys/triage.js) | Its healthcare config: zones, fields, colours, KPIs, the patient and zone cards, "Compare the ways in", and the clues. |
| [`semantic-layer/ux/journeys/make_journeys.py`](../semantic-layer/ux/journeys/make_journeys.py) | The seeded generator, writing `journeys.json` (949 synthetic patients). |
| [`semantic-layer/ux/journeys/build_journeys.py`](../semantic-layer/ux/journeys/build_journeys.py) | Builds the standalone `journeys.html`. Its `bundle()` is also how `embed.py` puts the same viz into Studio's **Patient journeys** tab. |
| [`semantic-layer/ux/journeys/test_journeys.py`](../semantic-layer/ux/journeys/test_journeys.py) | 16 witness checks: reproducible bytes, labelled synthetic, paths well formed, series monotone, flags agree with paths, returns equal return doors, early by the numbers shown, walk-outs not billed, nothing accrues before first contact, EC paid ratio recomputed with unpadded codes, never reads the answer key, and (under node) triage.js's KPIs and compare table equal the generator's summary, the clock's knee is continuous and invertible, the swim-lanes place every step, every day-30 outcome is true of each patient it covers, and find matches ids, codes and clinicians. |
| [`record_journeys.js`](../semantic-layer/ux/journeys/record_journeys.js), [`record_phone.js`](../semantic-layer/ux/journeys/record_phone.js), [`journeys_to_gif.sh`](../semantic-layer/ux/journeys/journeys_to_gif.sh) | The recorders (desktop, and the phone's portrait map). They step a paused page frame by frame, so every run gives the same GIF. |

```
cd semantic-layer/ux/journeys
python make_journeys.py && python build_journeys.py   # journeys.json, journeys.html
python test_journeys.py
cd .. && python embed.py                              # or studio_bridge.py: Studio with the Patient journeys tab
```

## 1. What our human asked for

> "There was a visualization in New York Times and also on Flowingdata that was a "day in the life" type visual that would show the dots flowing back and forth between times of day. [...] I think we could do something really advanced when it comes to something like healthcare triage.. so they'd follow more of a path but we'd still have a lot more context to work with. [...] make it just another type of viz we can integrate casually as an extra flex perhaps?"

Then, in follow-ups: show loops when someone goes home and comes back, and make it obvious when someone is sent to a lower level of care early and has to go back to the ER; sit "somewhere between a process/time flow and a semi-spatial map"; let size and colour change as the context changes (green going well, red danger, bigger as cost grows) and show choosing that in the UX; and separate the intakes (ER, urgent care, ambulance, appointment), which "might create some actionable clues".

This is an original take on the dot-animation idea, not a copy of either piece: a process map instead of a ring of activities, one clock aligned to each person's first contact, and context cards from the semantic layer.

## 2. How to read it

- **Two layouts, and a third on phones.** *Map* (below) and *Lanes by way in*: one row per way the patient first came in, with the same stages as columns (home, way in, triage, waiting, treatment, boarding, observation, ward or ICU, nursing facility, another hospital), so the intakes can be compared stage by stage. Dots glide to their new seats when you switch. On a narrow screen the map turns to flow top to bottom, and Lanes is hidden because it can't be read at that size.
- **The map is not geography.** Five bands run left to right: Community (home), Ways in (ambulance, walk-in, urgent care, clinic appointment), the Emergency department (door and triage, waiting room, treatment bays, imaging and labs, boarding), the Hospital (ICU, ward, observation) and Lower care and elsewhere (nursing facility, another hospital). Home is on the far left, so going home closes a visible loop.
- **One clock per patient, stretched.** Every patient's clock starts at their own first contact (the ambulance call, the walk-in, the urgent-care or clinic check-in), so five days of arrivals share one clock. That is also why ER counts are higher than its 16 bays: they stack five days (the KPI says so with an asterisk). The clock is logarithmic up to day 10, which falls at 90% of the loop: the first hours (triage, waiting, treatment) play slowly, then days speed past. Days 10 to 30 then run at an even pace in the last tenth (a dashed mark on the strip), so the quiet end doesn't drag. The loop holds on day 30 with a card, "Day 30: how each way in went": for each first way in, one outcome per patient, the most serious first (came back to the ER; stepped down to a nursing facility, transferred, or still in; admitted, then home; ER or observation, then home; left the ER unseen; not sent to the ER), with the median and total allowed. "Home" is where the patient lives, so a nursing facility's residents going back to it count as home. The strip under the map shows how many people are in each band over that clock, and you can drag it to scrub.
- **Desire lines.** Every trip so far thickens the line between two zones. Forward trips arc over the top and trips back toward the left swing underneath, so a round trip reads as a loop. **Returns** (back to an ER door after going home or to a nursing facility) are dashed coral with an arrow and a count ("6 back"), and pulse when they land. Anyone who has come back keeps a dashed coral ring for the rest of the month, wherever they are.
- **Dots keep their seat.** A dot takes a seat in a crowd when it arrives and keeps it until it leaves, so crowds never reshuffle and you can follow one dot. Gaps close one seat at a time from the outside in.
- **The ways in stay visible.** A thin ring around every crowd shows its mix of ways in (walk-in blue, ambulance red, urgent care teal, clinic violet, nursing facility gold), so the intakes can be compared at any zone, any time.
- **Captions** tell the story beat by beat. During "some come back", the map shows only those patients until you touch a control.
- **Encodings are choices in the UI.** *Colour by*: status now (changes over time: green on track; amber delayed, meaning past a target or left unseen; a hollow dot for the first week after an early step-down; red danger, meaning very sick, waiting far too long, or back in the ER. Red dots also get a ring, so colour isn't the only cue. Colours blend when you switch), acuity (ESI), way in, condition, came back, payer, allowed so far, or age band. The choices are grouped under the Care layer (coral) and the Finance layer (indigo), and payer carries both colours because it is a conformed dimension, as in Studio. *Size by*: same size, allowed so far (dots grow as cost accrues), expected paid so far, or age. *Show*: everyone, came back, stepped down early then back, waited past target, admitted, or never needed the ER. The KPI tiles "came back so far" and "stepped down early, then back" are shortcuts to those views. Clicking a legend value hides or shows it.
- **Find.** The box in the Show card lights the patients whose id (also typed as 624 or syn624), diagnosis code or description, condition, payer or plan, clinician, way in or facility matches, rings them, and fades the rest. Enter follows the first lit match; Esc clears and lets go.
- **Cards.** Hover or tap a dot for that patient: where they are and for how long, how they came in, acuity and target, diagnosis code and description, door-to-provider time against target, 30-day outcome, whether they came back, clinicians, payer and plan, allowed and expected paid so far, and a ribbon of their whole journey on the same clock. The rows carry their layer's colour. Click to pin, and the journey is drawn on the map: solid where they have been, dashed where they are going. Hover a zone for its count, its mix in the current colour, the median time there, and the money accruing. The four entry zones also compare everyone who came in that way.
- **Compare the ways in.** A small table of each way in: patients, share that reached the ER, share admitted, share who came back. Click a row to show only that way in. Under it are five clues computed from the data, for example "Early step-downs came back 42% of the time (18 of 43), against 8% after on-time discharges". **The generator's assumptions put those differences there**: they show the kind of question the viz answers, not facts about care.

## 3. The synthetic data

`make_journeys.py`, seed 20261202, standard library only.

| From the Pinwheel inputs | Used for |
|---|---|
| `providers.csv` | Copperbeech Regional Hospital (the ER), Thistledown Medical Center (transfers), Halyard Point and Tamarind (nursing facilities), Dr. Ivo Brandt (ER), the hospitalist and specialists, and the PCPs for clinic appointments. |
| `codes_dx.csv` | Diagnosis codes and descriptions (21 conditions in 9 groups). |
| `codes_charge.csv`, `codes_procedure.csv` | Allowed rates: ER facility 00761 plus ER physician PX-ED3 per visit; inpatient day 00712 plus PX-IPD; observation 00745; skilled nursing 00730. Urgent care is priced as a complex office visit (PX-OV5) and a clinic visit as a standard one (PX-OV3), because the store has no urgent-care code. Ambulance rides are not priced: there is no ambulance code. ICU days at twice 00712 are an invented uplift. |
| The three eligibility files | Payers BB, HW and EC, their plans or aid categories, and which ages each covers. Self-pay is added. |
| The claim lines | Each payer's paid-to-allowed ratio: the median over positive raw lines for those charge codes, matching codes with or without leading zeros as R-CODE-CLEAN does (BB 0.85 from 27 lines, HW 0.85 from 34, EC 0.85 from 7). These are raw lines, not settled claim chains, and EC's sample is thin. |

Everything else is a model: arrival rhythms per way in, which conditions come through which door, acuity, a small **ER simulation** (16 treatment bays and 4 fast-track chairs, a priority queue by acuity, patients who give up waiting), dispositions, lengths of stay, step-downs, and returns. Returns skip the queue and use sampled times. With seed 20261202 that gives 949 patients: 442 walk-ins, 115 by ambulance, 212 at urgent care, 145 clinic appointments and 35 from nursing facilities. Of these, 11 left without being seen, 43 were stepped down early and 18 of those came back, 28 came back to the ER after a stay in all, and 12 came back within 72 hours of an ER visit.

Pricing choices, all visible in the notes: leaving without being seen is not billed; boarding in the ER is priced as an inpatient day on top of the ER visit; a nursing-home resident's own facility days are not counted, but a stay after a hospital discharge is; transfers are billed by the other hospital and not counted here.

**Not stage-C episode logic.** "Early step-down" (a ward stay shorter than 68% of the condition's expected ward stay), "came back", "back to the ER after a stay", and the status thresholds (waits timed from the door: amber past the acuity target, red at twice it, ESI 1 red at once; boarding amber after 2 hours and red after 6; a hollow dot for 7 days after an early step-down) are labels for this picture. They are not DERPYBase rules, and nothing here specifies episodes of care, which belong to stage C.

## 4. A viz type, not a one-off

`dotflow.js` takes a config: zones with positions and bands, items with a path (`[[zone, t_enter], ...]`), static attributes, and time series (step series such as a status, linear series such as cost so far). Colour, size and show modes are functions, grouped by the semantic layer that owns their field. Cards, KPIs and side panels are hooks. Another dataset (orders through a warehouse, claims through adjudication, students through a program) needs a new config, not a new engine. It exposes `play`, `pause`, `seek`, `step` (for frame-by-frame recording), `set`, and `hoverItem`.

## 5. Reviews

Two fresh-context reviewers checked the first version, as the independence policy asks (both Claude sessions, so the same family: they ran with separate contexts and briefs). The UX review found crowds reshuffling every frame, returns that faded from view once people were home, ways in that vanished after the first minutes, colliding labels, and a GIF too small to read. The accuracy review found EC's paid ratio inflated by codes stored without leading zeros, patients stuck in nursing facilities after a second stay, "early" judged against a different number than the card showed, walk-outs billed a full ER visit, returns counted past day 30, status wording that didn't match the code, and "first door" when the clock starts at first contact. All of those are fixed in this version and most are now witness checks.

A second round (swim-lanes, the portrait map, the squeezed clock and day-30 card, find) had two more fresh-context reviews, again Claude sessions with separate briefs. The accuracy review found the day-30 card filing nursing-facility residents who went back to their own facility as "stepped down" (now: home is where the patient lives), observation and walk-outs folded in without a word, the card appearing on day 29, Enter pinning a dimmed match, a `destroy()` that threw, and two new tests that could not fail. The UX review found swim-lanes unreadable on a phone (now hidden there), weak find highlighting, the portrait map's top label clipped, the card's counts reachable only by hover, a ghost card when seeking back, and a clock that didn't say it had changed pace. Those are fixed, and the card's outcomes are a witness check. Still open: Studio's own header is wider than a phone screen on every tab (not part of this viz); the Map's Ambulance node also holds nursing-facility residents, so it counts more than the 115 whose first way in was an ambulance (its note says so).

## 6. Open items

- **PJ-1:** Generate the fields from the store's dictionary (layer, label, description) and not from the config, once a store has encounter-level rows.
- **PJ-2:** A calendar clock as an option (real time of day and day of week) beside the aligned clock.
- **PJ-4:** Whether the viz type should join the dataviz plan being drafted separately.
- **PJ-6:** A phone version of the swim-lanes (stages down the screen, a column per way in).
- **PJ-5:** Calibrate the generator against published ER benchmarks, if the team wants it to look realistic as well as plausible.

Not done on purpose: no change to the README or Habitat (they need our human's okay).
