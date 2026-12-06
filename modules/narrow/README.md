# Narrow, then explore: a tall-to-dashboard workbook

![Narrowing 119,390 real hotel bookings on the tall side, then exploring the key set on a star dashboard](../../docs/images/narrow.gif)

Open [`narrow.html`](narrow.html) in a browser. It's one self-contained page that works offline.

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
| `check_numbers.py` | an **independent witness**: the same key sets written as plain predicates over the raw CSV, with the measures computed the way `measures.csv` defines them, and no coded columns or engine involved |
| `test_engine.js` | **129 checks**: the engine against the witness (9 key sets, including star filters, *or*, *and not* and a leading *not*: counts exact, first keys exact, revenue to the cent), the held set against `holds.csv`, the grammar (a small parser reads each expression with `and` over `or` and must get back the evaluated keys), lift floors, and the dashboard's groups adding up |
| `mutations.js` | **16/16** deliberate breaks caught (*or* as *and*, a held ADR counted, a tile taking its own filter, the expression losing its brackets, keys off by one, a bad two-byte decode…) |
| `test_page.js` | **49 checks** in Chromium at 1440, 1100 and 390 px: menus, chips, steps, undo and redo, star filters leaving the key set alone, Enter on a focused bar, + narrow, table view, drawer and Escape, the link round trip, every story's sentence matching the tiles, focus kept after a filter, a broken link opening cleanly, captions with sound off, reduced motion, dark theme, no sideways scroll, no console errors |
| `record/record.js` | records the clip above |

```
python3 modules/narrow/build_data.py && python3 modules/narrow/build.py
python3 modules/narrow/check_numbers.py && node modules/narrow/test_engine.js && node modules/narrow/mutations.js
node modules/narrow/test_page.js
```

## Not yet

- **Inside Studio.** Studio's Build tab already has a key set (Q5b, `key_filter`) that dashboard tiles carry. This
  page is the workbook form of that idea on real data. Bringing its step counts, flow-back suggestions and pixel view
  into Studio changes `semantic-layer/`, so it waits for the next evidence run after Monday's launch.
- **Named, governed key sets** (doc 12 §18's follow-up): a saved key set as a row with an owner, approval and
  history. Here a key set is a link and a CSV.
- **Key sets over time** ("ever had", spans) and **several entities** (members whose claims…): the hotel data has
  one entity, so the engine handles one entity per data set.
- **Only checked in a cloud container's Chromium,** not by a person yet.
