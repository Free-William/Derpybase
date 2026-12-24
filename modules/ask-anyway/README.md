<!-- Drawn from modules/ask-anyway/rows by ask_anyway.py build. Change the rows and rerun; don't edit this file. -->

# Ask it anyway (modules/ask-anyway)

The ideas people keep to themselves, and how a Derpied process invites them: why each kind goes unasked, the levers that make it cheap, two row-driven brief shapes that turn a raw hunch into something a team can run, a name-free idea-box drop command, and a ledger of what such asks became on this project. The page is [ASK-ANYWAY.md](ASK-ANYWAY.md).

Ledger now: 20 asks, 16 kept, 19 pointing at 29 pull requests (plus 15 held-out post-launch asks in `rows/eval_asks.csv`).

## Rows

| File | Holds |
|---|---|
| rows/page.csv | the page's text, by section |
| rows/kinds.csv | why ideas go unasked (K1-K8) |
| rows/levers.csv | what the process does about it (L1-L11), and where each lives |
| rows/signals.csv | row-driven cues that route a raw hunch to kinds (zero manual fields) |
| rows/probes.csv | smallest try, fast falsifier, status-quo bet, and data floor per kind |
| rows/asks.csv | the ledger: dated, never naming who asked |
| rows/eval_asks.csv | held-out post-launch real asks for routing and brief replay |
| rows/outcomes.csv | kept, kept as data, held, open |
| rows/brief.csv | Fork A: 9-part actionable brief |
| rows/invert_brief.csv | Fork B: 5-part Null-First Inversion micro-brief |
| rows/forks.csv | decision forks and P62 cross-field transfer trail |
| rows/checks.csv | AA1-AA8 |

## Use

```
python modules/ask-anyway/ask_anyway.py check
python modules/ask-anyway/ask_anyway.py build
python modules/ask-anyway/ask_anyway.py route "what if the dashboard could hum"
python modules/ask-anyway/ask_anyway.py brief "what if the dashboard could hum"
python modules/ask-anyway/ask_anyway.py brief --mode invert "what if our own rules bias us"
python modules/ask-anyway/ask_anyway.py drop "what if the dashboard could hum"
python modules/ask-anyway/ask_anyway.py replay
python -m unittest modules/ask-anyway/test_ask_anyway.py
```

To add an ask, run `drop` (which checks AA5 and routes kinds/levers) or add a row to rows/asks.csv (describe the idea as what it is, with its date, never who raised it), then build. A long shot that didn't land is still a row: kept as data, or held with what would make it worth another look.

## Checks

|  | Check | Why |
|---|---|---|
| AA1 | Every id is unique in its file, and every file has the columns the builder reads. | A duplicate id would let two rows claim the same name. |
| AA2 | Every kind's levers, every ask's and eval ask's kinds and outcome, and every signal and probe kind name rows that exist. | A dangling reference shows as a blank in the ledger or breaks routing silently. |
| AA3 | Every ask's and eval ask's date is a real day, and refs are blank or 'PR n' items. | The ledger and hold-out set are timelines, and refs are how a reader checks them. |
| AA4 | An ask or eval ask marked kept has at least one ref. | A kept outcome with nothing to point at is a claim without a receipt. |
| AA5 | No public row in any table names who raised an idea, none trips the history module's public-safety screen, and drop/brief screen incoming words. | The idea, not the person (L3): a long shot that missed must cost its asker nothing. |
| AA6 | ASK-ANYWAY.md and README.md match what the builder draws from the rows. | Change the rows, not the views. |
| AA7 | Every signal pattern compiles with positive integer weight, and every kind has a probe scaffold and at least one routing signal. | A broken regex or missing probe row would silently drop a kind during routing. |
| AA8 | Replay gate: Fork A (actionable) and Fork B (invert) both beat the blank incumbent on all 35 real asks and reach >=80% held-out kind-routing hit rate. | Prevents silent regressions in brief actionability or held-out routing accuracy. |
