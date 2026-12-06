# Narrow, then explore: a tall-to-dashboard workbook

![Narrowing 119,390 real hotel bookings on the tall side, then exploring the key set on a star dashboard](../../docs/images/narrow.gif)

Open [`narrow.html`](narrow.html) in a browser. It's one self-contained page that works offline. It has two data sets, switched in the header: **Hotel bookings** (real, bookings are the keys) and **Member claims** (synthetic, members are the keys and claims are the fact, at a different grain).

**The idea, from our human:** use the tall side to narrow a population down to keys, then let those keys drive an
ordinary interactive dashboard. That way you can pick people (or bookings, or claims) by data and fields that never
made it into the star. Each part of the workbook does one job, and each job hands the next one something small and
exact: a set of keys.

| Step | What it does | What it hands on |
|---|---|---|
| **1 · Narrow on the tall side** | Every attribute of every key is a row (key, attribute, value). That's 3.1 million rows for 119,390 bookings across 27 attributes, and 21 of those attributes aren't in the star. Conditions combine with *and*, *or* and *and not*. Each value chip shows how many keys it would give *at that step* before you press it. | a key set |
| **2 · The key set** | A count, a funnel step by step, every key drawn as a pixel, the same set as a `key_filter` expression (the grammar from [doc 12 §18](../../docs/12-the-semantic-layer.md)), a receipt, and the keys as a plain one-column CSV, with ready-made Power BI (`TREATAS`), Tableau (set) and SQL (semi-join) snippets that carry the expression. Conditions run left to right. Because `and` binds tighter than `or` in that grammar, the expression puts brackets where they're needed, as in `(children = 1+ or babies = 1+) and parking in (1|2+)` | keys, nothing else |
| **3 · Explore on the star** | KPI tiles, arrivals by month, segment, country, hotel, and kept or canceled. They read the star's measures *only for those keys* (a semi-join on `booking_id`). Clicking a bar cross-filters the star, and it never changes the key set. An "everyone" ghost sits behind every bar. | back to step 1 |
| **…and back** | *What the tall side knows about these keys* lists tall-only values that are far more common in the set than for everyone. **+ narrow** adds one as a condition, so the dashboard feeds the next narrowing. | a new condition |

Undo and redo work (Ctrl+Z, Ctrl+Shift+Z), and the link holds the whole state. Every chart has a table view. Click any
booking (in the list, or a pixel in step 2) to see all its tall rows, each one marked *star*, *tall only* or *held*.

### Why the star alone can't do this

A booking dashboard keeps hotel, date, segment, channel and country, because those are what it sums by. Deposit type,
agency, special requests, parking, waiting-list days, earlier cancellations and room changes usually don't make the
cut. In a wide table they'd be nullable columns nobody sums by. On the tall side they're just more rows, and "which keys
have (or lack) this value" is exactly the question a tall store answers well. The hybrid uses each side for what it's
good at. The tall side picks *who*. The star says *how much*.

### Stories

**▶ Play a story** builds a key set one condition at a time, so you can watch the funnel narrow. It then writes one
sentence from the live numbers (nothing in the sentence is typed in by hand):

- *The non-refundable puzzle*: 14,587 bookings took a non-refundable deposit, and 99.4% of them were canceled,
  against 37.0% for everyone. Deposit type is a tall-only field. The workbook shows the oddity in one click. It
  doesn't explain it.
- *Families who drove*: children or babies, and a parking space. That gives 1,102 bookings with 0.0% canceled. In
  this file, all 7,416 bookings that asked for parking ended in Check-Out, and none were canceled, so parking looks
  like it was recorded only for stays that happened. That's a data-curation finding, not a
  travel insight, and it's the kind of thing the tall side turns up.
- *Waited, then came anyway*, *Loyal and particular*, and *What the gate held* (metadata as a value: the 187 bookings
  with a held value, the same 187 keys as [`holds.csv`](../../data/examples/hotel-bookings/holds.csv)).

### Feel (the gamer check)

We checked it against the interfaces of strategy and management games. *Civilization* and *Factorio* tooltips
showed us how to give exact numbers on hover. *Slay the Spire* card previews led to the chips that show their
count before you press them. *Mini Metro* and *Cities: Skylines* info views gave us a visible flow from one stage to
the next.

- **Flow lines** join the three panes. A change sends a pulse from Narrow to Keys to Explore. A suggestion taken
  from the dashboard runs back the other way in the tall side's colour.
- **Every press answers.** Chips lift on hover and squash on press, buttons ripple, the key count eases to its new
  value and bumps, and the KPI tiles flash in turn.
- **Sound is off until you press ♪.** When on, every sound is made in the page by the Web Audio API (no samples).
  It plays at 12% volume through a 1.9 kHz low-pass filter, like Studio's feel layer. A narrowing plays a falling
  pair and a widening a rising pair, both pitched by how big the set is. An empty set gives a low double knock. A
  star filter gives a three-note wave. **CC** shows a caption for each sound and works with the sound off too. Both
  settings are remembered.
- **Less motion** turns animation off. It starts on when the system asks for reduced motion. Muting and less motion
  are separate switches.
- **Dark theme** uses its own set of colours, not an inverted copy. Text stays in text colours, never a series colour.
  Kept and canceled use blue and orange from the reference palette, and every chart has a legend and a table view.

## Members as keys, claims as the fact (synthetic)

![Narrowing members by a social-needs field, then exploring their claims per member month](../../docs/images/narrow-claims.gif)

This is how the hybrid is used in population health. The key is a member and the fact is a claim, so the grains differ.
The tall side picks members by things a claims star rarely carries: conditions, the latest A1c, pharmacy classes,
social needs from screening, care management status, the attributed PCP group, language, risk band and enrollment
channel. That's 12 tall-only attributes. The star keeps payer, plan, age band, sex and ZIP3 on its member dimension,
plus month, care setting, specialty and paid on the claim. The semi-join keeps every claim of a member in the set.

- **Every rate is per member month.** Member months come from each member's coverage span, so the "everyone" ghost
  is in the same unit as the set and needs no scaling.
- **A filter only applies where it can.** A care-setting or specialty filter narrows the claims but not who is
  covered, so its PMPM is over every member month. A month, payer or age filter narrows both the claims and the
  member months.
- **Clicking a claim opens its member's tall rows.** A member with two conditions has two condition rows, which is
  what tall means.

The data is **synthetic**. [`gen_claims.py`](gen_claims.py) invents 12,000 members of the three Pinwheel payers (from
[the Pinwheel world](../../docs/02-the-pinwheel-world.md)) and 94,771 claims from 2024-01 to 2025-06, with seed 1206.
It's not the flagship test data, and nothing in it describes real people or plans. It has no prior authorization
anywhere. Gaps are values, not guesses: an A1c not on file is `(not recorded)`.

**The generator plants these effects, and the stories find them.** Each one multiplies a member's monthly rate of ER
or inpatient claims:

- care management: ×0.75 for both ER and inpatient;
- a transportation barrier: ×1.6 for ER;
- CHF: ×1.5 for ER and ×1.8 for inpatient;
- COPD: ×1.5 for ER and ×1.4 for inpatient;
- an A1c over 9: ×1.5 for inpatient.

What the workbook measures differs from these multipliers because members also differ in age, conditions and payer
mix. That's why the stories compare like with like where they can, and every sentence says what the mix is.

- *Does care management show up?* compares one risk band (high), enrolled against not enrolled. Enrolment is more
  likely at higher risk, so mixing bands would hide the effect.
- *The ride problem*.
- *Heart and lungs, no care manager*.
- *A1c over 9* compares against the 7-to-9 band.
- *Nobody's patient* has no planted effect.

Every story sentence ends by saying it's the workbook finding planted effects, not a finding about care.

*ER visits* on the tall side is derived from the claims. Narrowing on it and then reading ER claims per 1,000 is
circular by design: it shows the round trip, not a result. The KPIs count claim lines (ER claims, inpatient claims),
not visits or admissions.

## Data

Real data: [hotel bookings](../../data/examples/hotel-bookings/), 119,390 bookings at two hotels in Portugal,
2015-07 to 2017-08, CC BY 4.0 (Antonio, Almeida and Nunes 2019, *Data in Brief* 22, by way of TidyTuesday). The raw
file's sha256 is checked before anything is read. Keys are `B000001`… in file order, the same keys as
`data/examples/hotel-bookings`. Held values follow that set's `build.py` exactly. A held value isn't guessed. It
becomes a value of the metadata attribute *Held*, and a held ADR is left out of revenue and ADR, as `measures.csv`
says.

## Files and checks

| File | What it is |
|---|---|
| `build_data.py` | raw CSV → `data/hotels.json`: one coded column per attribute (with its `star: true/false`) and per measure, gzipped |
| `engine.js` | the pure engine (no DOM, same file in the page and in Node): atoms, step-by-step evaluation, value counts, `key_filter` text, the star's measures under cross-filters, lift, one key's tall rows, the keys CSV |
| `narrow.src.html` → `build.py` → `narrow.html` | the workbook, with the engine and data inlined |
| `gen_claims.py` | the synthetic claims set: members, claims and the coded columns (`data/claims.json`), plus plain CSVs for the witness (`data/claims_raw/`, gitignored, rebuilt the same) |
| `check_numbers.py` | an **independent witness**: the same key sets written as plain predicates over the raw CSV (and, for claims, over the generator's plain CSVs: members, member months, claims, paid, ER and admits under star filters), with the measures computed the way `measures.csv` defines them, and no coded columns or engine involved |
| `test_engine.js` | **230 checks**: the engine against the witness (9 key sets, including star filters, *or*, *and not* and a leading *not*: counts exact, first keys exact, revenue to the cent), 6 claims key sets (members, member months, claims and paid exact, PMPM and per-1,000 rates, and every tile's paid, claims and member months per value), each tile's groups adding up, each month's member months, the planted care-management effect, the held set against `holds.csv`, the grammar (a small parser reads each expression with `and` over `or` and must get back the evaluated keys), lift floors, and the dashboard's groups adding up |
| `mutations.js` | **24/24** deliberate breaks caught (member months one short, a setting filter ignored on claims, ER counted as admits, *or* as *and*, a held ADR counted, a tile taking its own filter, the expression losing its brackets, keys off by one, a bad two-byte decode…) |
| `test_page.js` | **69 checks** in Chromium at 1440, 1100 and 390 px: menus, chips, steps, undo and redo, star filters leaving the key set alone, Enter on a focused bar, + narrow, table view, drawer and Escape, the link round trip, every story's sentence matching the tiles, focus kept after a filter, a broken link opening cleanly, captions with sound off, reduced motion, dark theme, no sideways scroll, no console errors; for claims: its own attributes and tiles, a social-needs field narrowing members, the planted ER effect, hovering a pixel, a claim-column filter leaving the members alone, the claim list following it, each data set keeping its own work when you switch, the link carrying the data set, every story saying it's synthetic, and no prior authorization on the page |
| `record/record.js` | records the clips above (`node record/record.js OUT` and `node record/record.js OUT claims`) |

```
python3 modules/narrow/build_data.py && python3 modules/narrow/gen_claims.py && python3 modules/narrow/build.py
python3 modules/narrow/check_numbers.py && node modules/narrow/test_engine.js && node modules/narrow/mutations.js
node modules/narrow/test_page.js
```

## Not yet

- **Inside Studio.** Studio's Build tab already has a key set (Q5b, `key_filter`) that dashboard tiles carry. This
  page is the workbook form of that idea on real data. Bringing its step counts, flow-back suggestions and pixel view
  into Studio changes `semantic-layer/`, so it waits for the next evidence run after Monday's launch.
- **Named, governed key sets** (doc 12 §18's follow-up): a saved key set as a row with an owner, approval and
  history. Here a key set is a link and a CSV.
- **Key sets over time** ("ever had", spans), and **conditions on the fact** ("members with an ER claim in Q1") written as tall atoms: here the claims side offers one derived member attribute (ER visits, banded).
- **Only checked in a cloud container's Chromium,** not by a person yet.
