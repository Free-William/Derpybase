<!-- Drawn from modules/ask-anyway/rows by ask_anyway.py build. Change the rows and rerun; don't edit this file. -->

# Ask it anyway (modules/ask-anyway)

The ideas people keep to themselves, and how a Derpied process invites them: why each kind goes unasked, the levers that make it cheap, a brief that turns a hunch into something a team could act on, and a ledger of what such asks became on this project. The page is [ASK-ANYWAY.md](ASK-ANYWAY.md).

Ledger now: 20 asks, 15 kept, 18 pointing at 28 pull requests.

## Rows

| File | Holds |
|---|---|
| rows/page.csv | the page's text, by section |
| rows/kinds.csv | why ideas go unasked (K1-K8) |
| rows/levers.csv | what the process does about it (L1-L8), and where each lives |
| rows/asks.csv | the ledger: dated, never naming who asked |
| rows/outcomes.csv | kept, kept as data, held, open |
| rows/brief.csv | the parts of a brief |
| rows/checks.csv | AA1-AA6 |

## Use

```
python modules/ask-anyway/ask_anyway.py check
python modules/ask-anyway/ask_anyway.py build
python modules/ask-anyway/ask_anyway.py brief "what if the dashboard could hum"
python -m unittest modules/ask-anyway/test_ask_anyway.py
```

To add an ask, add a row to rows/asks.csv (describe the idea as what it is, with its date, never who raised it), then build. A long shot that didn't land is still a row: kept as data, or held with what would make it worth another look.

## Checks

|  | Check | Why |
|---|---|---|
| AA1 | Every id is unique in its file, and every file has the columns the builder reads. | A duplicate id would let two rows claim the same name. |
| AA2 | Every kind's levers, and every ask's kinds and outcome, name rows that exist. | A dangling reference shows as a blank in the ledger and hides the gap. |
| AA3 | Every ask's date is a real day, and refs are blank or 'PR n' items. | The ledger is a timeline, and refs are how a reader checks it. |
| AA4 | An ask marked kept has at least one ref. | A kept outcome with nothing to point at is a claim without a receipt. |
| AA5 | No public row names who raised an idea, and none trips the history module's public-safety screen. | The idea, not the person (L3): a long shot that missed must cost its asker nothing. |
| AA6 | ASK-ANYWAY.md and README.md match what the builder draws from the rows. | Change the rows, not the views. |
