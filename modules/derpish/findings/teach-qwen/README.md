# Teach Qwen Derpish: QA1, the sealed request families

Will (2026-12-30): teaching a small Qwen Derpish is the most realistic stress test of Derpish before we share it, and the line between Derpish and the other languages is the place to make things deterministic. So the model's whole job is **English to Derpish**. Derpish to Python and SQL is rows ([`../../rows/targets.csv`](../../rows/targets.csv)) plus the compiler that fills them, and every model miss is a lesson about Derpish, logged as a proposed row.

This folder is slot **QA1** in Astra's proposal ["Two specialists, one reusable rule"](https://drive.google.com/file/d/1lGMKwSAVVdJbPMBV2tBZhKfuyEp_ke3z/view) (team folder, Discussions, 2026-12-30): before any candidate work is seen, an independent reviewer seals fresh request families with changed-data tests. Astra's kit routes one ambulance request to one of four actions. This set asks for the Derpish itself.

## The set

Six new families of requests, eight each (48): community garden harvests, bike shop tickets, school bus rides, food bank volunteer shifts, an animal shelter, and bakery orders. All the data is invented. Each family has:

| kind | per family | the right reply |
|---|---|---|
| run | 4 | Derpish programs that give the expected answer |
| ask | 2 | one question: the request has two fair readings that give different answers on this table |
| hold | 2 | say what is missing: the table cannot answer it |

Each fixture has buster rows that catch a plausible wrong reading: a blank weight that is not zero, a plot with two gardeners, a return on the due day, an animal adopted and brought back in the same month, an order of four loaves.

**The set is not in this repository.** Everything here is public, and the translator kit builds its training data from repository rows, so a copy here would leak into training. [`rows/seals.csv`](rows/seals.csv) holds each family's SHA-256 instead. Four families (garden, bikes, volunteers, bakery) are open to the team in the team folder. **Bus and shelter stay sealed** until prompts and models are frozen, and their results are reported separately, as the proposal asks.

The public [`dev/`](dev/) family (library loans) is the only one the card shows as worked examples, and it is what the tests run on.

## How a reply is scored

Rules are in [`rows/rubric.csv`](rows/rubric.csv). In short: the decision must be right. For a run item, Pip must read every line, and the answer must equal the gold's on the whole table **and** on the empty table and 40 seeded half-size subsets. That is a distilled test suite: a wrong reading that happens to match on the full table still gets caught. A reply is never scored on matching the gold's wording. Lowering to Python and SQLite is scored apart, because a refusal there is a missing template row, not the model's fault.

Every gold bundle is checked two ways: against an independent plain-Python reference written beside the set, and through the interpreter, generated Python and generated SQLite (`qa1.py check`).

```bash
python qa1.py check   --set <set folder>                  # gold right in 3 engines
python qa1.py prompts --set <set folder> --out p.jsonl --family garden --family bikes
python qa1.py ask     --set . --endpoint http://localhost:11434/v1 --model qwen3.5:4b --prompts p.jsonl --out r.jsonl --prefix "/no_think
"
python qa1.py score   --set <set folder> --replies r.jsonl
python test_qa1.py                                         # harness checks on dev/
```

## What Derpish taught us so far

Every gap carries a `lesson` (Will, 2026-12-30): **missing process info** (a meaning Derpish should carry), **open flexibility** (a place that should say "either way, decide later"), **template** (a missing row in the compiler) or **language** (a wording Derpish should read).

[`rows/gaps.csv`](rows/gaps.csv) holds every gap found, as proposed rows. The word list is frozen, so these are proposals only. Writing the gold alone found four:

- **Q03 (the serious one):** `is before` orders raw text without complaint. A still-out loan's blank return day "is before" every due day. So "came back early", written the way a model naturally writes it, gives 6 instead of 2, **and the interpreter, Python and SQLite all agree on 6**. When three engines agree, the result is deterministic, but that doesn't make it right. `month of` already holds on text, so the day words disagree with each other.
- Q02: no reader for whole numbers written as text. A CSV's "150" holds under `whole number field`, and `read cents` reads it as 15000. The harness types whole-number columns at the gate, which is what DERPYBase does anyway.
- Q01: `yes` and `no` aren't literals, so "no when still out" needs two extra steps.
- Q04: six everyday words (average, median, count by, add up each, share where, values of) have no SQLite template, so 7 of 28 gold answers lower to Python but not to SQL. Each is one template row.

### First model pass (smoke run, not the candidate)

Qwen3 1.7B on the team's Hugging Face Space (CPU, about 45 seconds an item), the 32 open items, one fresh chat each ([`rows/runs.csv`](rows/runs.csv)). **Right: 1 of 32.** It chose run 28 times and never asked on the 8 items that needed a question. That's a weak decision step for a model this size, not a Derpish gap. Of its 118 step lines, Pip couldn't read 48, and most of those failed in the same few ways:

- **Q05, 27 lines:** it tests a column by name, as in `those of *harvests* for which *crop* is "squash"` and `whether *showed* is yes`. Derpish makes the model write a one-line helper program for every column, even though the table already says what its columns are. That's missing process info, not a missing idea.
- Q07, 6 lines: "blank" where Derpish says "empty". Q06, 4 lines: "the hours of each row".
- **Q08:** `how many different things` over whole rows crashes the interpreter and the generated Python, while SQLite refuses with a reason. Deciding what makes two rows "different" needs the identity key, and that question should come back as a hold, not a crash.

[`rows/widen.csv`](rows/widen.csv) states the three Q05/Q06 shapes as rows, and `score --widen` rewrites a reply with them before Pip reads it, to measure what the proposals would lift. With them, 7 more items read. Of those, one more scores fully right and three run but are wrong, and the subsets catch every one: one counted "weighed nothing" as blank, one summed no-show hours, one counted orders instead of loaves. That's the split we want: the language fixes the form, and the tests catch the meaning.

The deterministic English reader that already exists (`derpish.pathway`, phrasings rows) reads 2 of the 16 garden and bike requests on its own. That's the floor with no model at all.

## A flowchart that runs (`runflow.py`)

Will asked (12-30) for an "I wish this was in Visio decades ago" moment. A drawn flowchart says what should happen.
This one is the program, so it also shows what did happen to each row. `runflow.py` takes any Derpish bundle (a gold
answer or a model's reply) and a table, finds the program that runs once per row, traces it with `dl.run(trace=)` on
every row, and writes:

- `steps.csv` / `edges.csv` in the process-flows shape (PR 170, `modules/process-log/flows`), so one drawing approach
  serves both process charts and program charts. Each box's `evidence` is the tally of values the rows got there.
- `passes.csv`: one row per (row, box, value), the part no drawing tool keeps. Boxes a row never reached are absent
  (steps are lazy).
- `F<n>.mmd` (mermaid) and `index.html`: pick a row and its path lights up in every chart at once.

Demo (`runs/flow-early`, built from `dev/early-naive.txt` and `dev/early-guarded.txt`): "came back early" written
the natural way says yes for 6 loans; 4 of those 6 came down the blank lane (still out, gap Q03). With the lane
closed, 2. test_qa1.py checks that.

## Box round 1 (12-30): BE1 scores and BR1 breaks

- **BE1** (Codex on BEAST): Qwen3.5 4B scored 9/32, or 12/32 with `--widen`. Qwen3.5 2B scored 5/32 both ways.
  I rescored both reply files here and got the same numbers (`rows/runs.csv`). The 4B model holds well (8/8) but
  asks only 1 of 8 times. Its unread lines fall into four near-miss shapes, now gap Q09.
- **Seals v2.** Codex found that the v1 seal took in all of gold.csv for every family, because gold rows have no
  family column. So an open-only copy could not reproduce a seal. `seal` now gives a row to a family by its item.
  `rows/seals.csv` has `sha256` (v2) and keeps `sha256_v1`, which still checks against the full set. The open kit
  reproduces the v2 seals of its four families. The data did not change.
- **BR1** (Antigravity and Codex on DERPY, 25 break rows on the code generated for the 16 open run items): gaps
  Q10-Q16. The worst is Q10: `keep` drops a row whose test is held as if it said no, and all three engines agree on
  the wrong total. Q16 is a miss in our own set: gold gD1 never checks "in April", and the fixture has no row that
  would catch that. Set v2 gets algorithm-buster rows.
- Harness: whole-number typing no longer turns "-0" into 0 (BR1 note).

## Gap Q10 fixed (12-31): a held row test holds the answer

Before this change, `keep`, `count where`, `any where` and `share where` dropped a row whose test was held, as if
it said no. That was Derpish's "missing counts as no" rule from PR 493. Now they hold the whole answer and join
every reason, as `every where` already did, and the interpreter, generated Python and SQLite agree. BR1's garden
case (a pantry row with a blank or impossible picked day) used to give 3050 in all three engines. Now all three hold.

The old rule isn't deleted. It is a saved option of decision fork `tongue-held-row-test` (modules/forks), with the
condition for revisiting it. Nine core tests that pinned the old rule now expect the hold. Two packs that leaned on
it now say what they mean: the judged-events desk uses `set aside` for labels it can't read, and walk's
`find measure` checks whether a caption is there before comparing it. Studio's `checked keep only` was already the
strict form. Its plain `keep only` now holds when a row's test is held.
