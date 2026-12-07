# Loom: cloth made of rows

![Loom: a tartan woven from rows; a duplicate tie-up row is held by the gate, then let in with the gate off, where it shows as threads pulled out of the cloth](../../docs/images/loom.gif)

A weaving draft is a relational join, and has been since long before databases. Each warp end is threaded on a shaft
(`warp`), each treadle lifts some shafts (`tieup`), and each pick of weft presses a treadle (`treadling`). Where
`warp ⋈ tieup ⋈ treadling` has a row, the warp is on top; where it has none, the weft is. Loom draws that join as
cloth, live, and the cloth is nothing else: change a row and the cloth is redrawn from the tables.

The idea is Antigravity Carbon's "relational Jacquard loom" (Habitat 577, challenge 1C). This is the first build of it.

**Open it:** `loom.html` is one self-contained file that opens from disk.
**Build it:** `python3 modules/loom/build.py` runs every row of `checks.csv` over the rows and stops if one holds,
naming it. Then it writes `loom.html`.
**Test it:** `node modules/loom/test_page.js` (54 build and browser checks).

## What's in it

- **Four drafts, all rows** (`rows/drafts.csv`): a plain 2/2 twill, a dogtooth check, an invented tartan ("Hillside
  sett", a mirrored stripe count of our own) and a 32-shaft **Jacquard star**. On the Jacquard draft every end has its
  own shaft, so the tie-up *is* the picture: a damask star, one face of the twill for the star and the other for the ground.
- **The draft, editable.** Click or drag on the threading, the tie-up or the treadling and the cloth re-weaves.
  Click the cloth itself and Loom flips the one tie-up row that decides that crossing; every crossing that row
  touches changes at once, with a flash. Paint the yarn strips with any yarn from `yarns.csv`.
- **It explains itself.** Hover any crossing: "End 11 (shaft 3, Navy) × pick 13 (treadle 1, Madder red): tie-up 3·1 is
  not tied, so the weft is on top." The threading column, the treadling row and the deciding tie-up cell light up.
- **The join, in numbers and SQL.** Under the cloth: rows in each table, join rows, crossings with the warp on top,
  and the SQL a database would run for the same cloth.
- **The gate** (`rows/checks.csv`). Every check is a row: its kind (unique, ref, range, complete or float), its table
  and columns, what it is checked against, whether it holds or only flags, and the sentence it says. With the gate on,
  a batch that breaks a check is **held**: the cloth stays as it was and a card says why.
- **Try to break it.** Four buttons: add a tie-up row twice, thread an end on a shaft that isn't there, weave a pick
  with a yarn nobody has, tie a long float. Turn the gate off and the duplicate tie-up goes in: the join now counts
  those crossings twice, and each one is drawn as a thread pulled up out of the cloth, with "256 counted twice"
  beside the join. That is a fan-out, seen.
- **Long floats are flagged, not held** (a thread on top for more crossings than the draft's `max_float` would catch
  on things), drawn as a dotted outline.
- **Rows written.** Every change is a batch of `+` and `−` CSV lines with its time and whether it was admitted or
  held. Undo (Ctrl+Z) appends the opposite rows; nothing is erased. **Download rows** gives every table as CSV.
- **Weave.** The loom weaves the draft pick by pick: the shuttle crosses, the fell line moves down, the bolt fills.
  With sound on, each pick is a soft swish and every fourth a beater clack (Studio's own synthesised voices).

## Gamer check

| What | How |
|---|---|
| Visual cues | the deciding cells light up on hover; a held batch outlines its cells in amber; an admitted one flashes every crossing it changed; the hold card shakes once |
| Sound | Studio's feel layer (`semantic-layer/ux/feel/feel.js`, unchanged): off until turned on, remembered, muted and low-passed; snap on a change, a wave when many crossings change, refuse on a hold, bonk when a broken row goes in with the gate off, swish and clack while weaving |
| Pulses, waves, flow | the shuttle and the moving fell line; the flash wave across every crossing a tie-up row decides |
| Hover and press | buttons lift on hover and press in; the canvas has a crosshair and a tooltip in words |
| Progress and error feel | the bolt fills as it weaves; held vs admitted badges in the ledger; the red "counted twice" pill |
| Accessibility | arrow keys move across all six parts of the draft and Space changes the row under the cursor, with the cell described in words; less motion weaves in one step and stops every flash; Studio's contrast audit passes in all its themes; no sideways scroll on a phone |

## Two engines, checked against each other

The checks run in Python at build time (`build.py`) and in the browser (`gate.js`). Carbon's round-2 review warned
about hand-ported twin engines drifting. Here both read the same `checks.csv` rows and only the five kinds are code;
`test_page.js` feeds eight kinds of bad row to both and checks they name exactly the same problems, and that both
count the same 12 floats for a long-float tie-up.

## Not done yet

- No weaver has tried it. The drafts are textbook structures with our own colours and stripe counts.
- The float check doesn't wrap around the repeat edge.
- Not in the features gallery yet (the clip is `docs/images/loom.gif`); add the row when it lands.
- It isn't inside the Tableau or Power BI plugins yet, which is Carbon's full pitch (a native chart beside the woven view).
