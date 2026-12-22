# How models put Derpish steps in order, and how they adapt mid-chat

Will (2026-12-22): choosing the order to write concepts into Derpish may be harder than understanding it. Is that a
worry, or does it get solved when Derpish is lowered to another language? Test HOW models do this, how they adapt
in-conversation, whether a tiny LLM is great at it, and whether it can be made deterministic. Let it count in
scoring, and measure the practical impact on the Python, Rust and other code we generate.

## Short answer

- **Inside Derpish, writing order does not matter.** Steps run by name (`Env.get` is lazy), so the only order a
  program has is what its rows say: a step that uses a name comes after it, and `then(a, b)` puts a before b.
- **The risk is one step earlier: English to rows.** The most common silent miss is a program whose lines sit in
  the right order while no name or `then` says so. It reads right and Derpish keeps no order (kind
  `order only in line order`).
- **Lowering did not hide or fix it, but it never made it worse.** Python and SQL ran scrambled programs unchanged;
  the metal back ends refused them until `lower.by_need` (below) sorted steps by what they name.
- **Tiny model:** Qwen3 1.7B can't write Derpish rows well (form slips dominate), but asked only "which of these
  steps comes first" it gets about half the blind order rules. Best: cue rows first, the tiny model only for the
  pairs no cue covers, and ask the person for the rest.
- **Deterministic:** cue words as rows ([rows/cues.csv](rows/cues.csv)) were perfect on asks they were tuned on and
  brittle on messy blind wording. Guessing from text order caused most silent errors; "cues only, else ask" halves them.

## 1. Scrambled step order (all programs, 4 seeds)

`scramble_steps.py` shuffles the `step` column of every program in rows/steps.csv and every pack.

| Path | Scrambled programs | Wrong answers |
|---|---|---|
| Interpreter + all 790 Derpish checks | 784-786 of 790 checks pass; the 4-6 misses are wording tests that number sentences by the step column (little voice, Pip, clerk skin, `learn()` source order) | 0 |
| Compiled Python (t21) and SQL (in the 790) | pass | 0 |
| Metal lowering (Rust, C, WASM, DuckDB), 47 lowerable programs x 6 scrambles | **191 of 282 refused** (KeyError on a name not lowered yet) | 0 |
| Same, after `lower.by_need` (stable sort by what each step names) | 282 of 282 lower; 36 of 36 runs on 5,000 rows agree with the interpreter on Rust, WASM and DuckDB | 0 |

`by_need` is stable: every program already in a working order lowers to byte-identical code (47 of 47). Left for the
metal thread: on scrambled programs the kernel's input column order follows the first use, so the same program
can get a different input signature. Ordering inputs by name or by `takes` would make it fixed.
Rows: [scramble-impact-before-fix.csv](scramble-impact-before-fix.csv), [scramble-impact.csv](scramble-impact.csv).

## 2. The order + adaptation test

Each task is an everyday workflow ask with order in it, then a follow-up turn in the same chat (late step in the
middle, swap who, reverse an order, parallel to ordered, ordered to parallel, drop and replace). Rules
([constraints.csv](rows/constraints.csv)) are `before` or `apart` per turn. The scorer builds the order from the
rows only (names used + `then`), never from line order, and tags every miss with a kind ([kinds.csv](rows/kinds.csv)).

| Set | Written by | Use |
|---|---|---|
| tuned (W01-W12) | Claude, this thread | the cue rows were written on it |
| heldout (H01-H12) | Claude Haiku, blind | cue rows v1 scored on it, then v2 tuned on its misses |
| blind2 (B01-B12) | Claude Sonnet, blind, asked for messy real wording | never tuned on: the honest number |

Results on **blind2** (order rules kept, turn 1 | turn 2 after the follow-up; tasks fully right in brackets):

| Route | Turn 1 | Turn 2 | Silent wrong orders* |
|---|---|---|---|
| Cue rows, guessing text order where no cue | 16/27 (5/12) | 25/33 (4/12) | 19 |
| Cue rows only, no guessing (misses become questions) | 12/27 (2/12) | 20/33 (2/12) | 6 |
| Qwen3 1.7B writes the Derpish rows | 1/27 (0/12) | 0/33 (0/12) | most misses are form slips |
| Qwen3 1.7B only says "A before B" / "A with B" | 13/27 (3/12) | 17/33 (3/12) | 5 (plus 6 rules lost in loud circles) |
| **Hybrid: cue rows only, Qwen pairs fill the gaps** | 16/27 (6/12) | 24/33 (4/12) | 9 |

*reversed or over-ordered: readable, runnable, wrong. "No order" misses are visible gaps the program can ask about.

Heldout (Haiku): cue rows v1 (before seeing it) 8/12 then 5/12 tasks fully right; v2 12/12 (tuned on it).
Qwen pairs-only on heldout: 11/12 | 13/20 rules (it never sees the cue rows, so this is blind for Qwen).
Tuned set: cue rows 12/12; Qwen writing 3/17 rules as written, 13/17 after the lint pass; Qwen pairs-only
10/17 | 9/24.

**Adapting mid-chat:** the tiny model's main turn-2 failure is `unchanged`: in pairs mode its turn-2 order
pairs were the same as turn 1 in 21 of 36 follow-ups (all sets), often after a reply that said it had
made the change. The cue route adapts by reading the ask plus the follow-up as one text with "the later sentence
wins", which handled every correction in the sets it was tuned on and most blind ones; its turn-2 misses on
blind2 are the same unknown cue words as turn 1.


### Other families and local models (box runs, packet 8ceef5e, pairs prompt v1)

Order rules kept, turn 1 | turn 2 (tasks fully right), as written. Codex = gpt-6.3-astra via Codex CLI on BEAST
and on DERPY, no repo context, no tools. Locals on BEAST through Ollama.

| Writer | Mode | tuned | heldout | blind2 |
|---|---|---|---|---|
| Codex (BEAST) | writes rows | 16/17 \| 19/24 | 6/12 \| 13/20 | 19/27 (7/12) \| 20/33 (5/12) |
| Codex (DERPY) | writes rows | 14/17 \| 14/24 | 11/12 \| 19/20 | 18/27 (7/12) \| 19/33 (5/12) |
| Codex (BEAST) | pairs only | 17/17 \| 23/24 | 12/12 \| 20/20 | **27/27 (12/12) \| 33/33 (12/12)** |
| Codex (DERPY) | pairs only | 17/17 \| 23/24 | 12/12 \| 20/20 | **27/27 (12/12) \| 33/33 (12/12)** |
| Gemma3 4B | writes rows | 2/17 \| 2/24 | 3/12 \| 2/20 | 4/27 \| 3/33 |
| Qwen3.5 0.8B | writes rows | 1/16 \| 0/21 | 2/11 \| 0/18 | 1/27 \| 0/33 |
| Gemma3 4B, Qwen3.5 0.8B | pairs only (v1) | echoed the "A before B" placeholder, as Qwen 1.7B did | | |

The finding holds across families: **even a strong model loses order when it writes the Derpish rows itself**
(Codex writing: 19/27 on blind2; its misses there are `no order`, `order only in line order` and names written
as "quoted text", plus 10 `missing step` that are mostly this scorer's word patterns not matching Codex's
paraphrase, e.g. "send the forms home" vs the pattern "goes home|sent out", so writing is somewhat undercounted), and **the same model is perfect when asked
only which step comes first** (27/27, 33/33 after the follow-up, on both boxes). So the order belongs to a
pair-judging step plus a sort (`by_need`), not to whoever writes the rows.

### Blind set 3 (written by Codex on DERPY, sealed before it saw cues.csv)

Cue rows, never tuned on it: 26/39 order rules on turn 1 (6/12 tasks fully right), 21/39 after the follow-up
(0/12): its asks and follow-ups reverse and serialize steps in ways the cue rows read as circles (7 programs, 16
rules lost inside them) or keep the old order (`regression` 4). Cues only: 28/39 (6/12) | 21/39 (0/12), with
silent wrong orders (reversed or over-ordered) down from 14 to 7. On this set, not guessing from text order wins
outright. (First published as 35/39 | 28/39 and 28/39 | 25/39: see "Scorer fix" below.)
Model runs on blind3 are in round 2 below.


### Round 2: small models with pairs prompt v2, Codex on blind set 3 (BEAST, packet 8b323db)

Pairs prompt v2 adds one worked example from another field. Order rules kept, turn 1 | turn 2 (tasks fully right).

| Writer | tuned | heldout | blind2 | blind3 |
|---|---|---|---|---|
| Gemma3 4B, pairs v2 | 15/17 \| 11/24 | 9/12 \| 13/20 | 14/27 (5) \| 18/33 (3) | 32/39 (7) \| 19/39 (1) |
| Qwen3.5 0.8B, pairs v2 | 5/17 \| 4/24 | 5/12 \| 1/20 | 9/27 (2) \| 5/33 (0) | 10/39 (1) \| 7/39 (0) |
| Codex, writes rows | | | | 37/39 (10) \| 34/39 (8) |
| Codex, pairs | | | | **38/39 (11) \| 39/39 (12)** |

v2 fixed the placeholder echo: Gemma3 4B went from 1-2 rules kept to 14/27 on blind2.

**Who should win when the model and the cue rows disagree?** Two hybrids, both on sets the cue rows never saw:

| Pairs from | blind2: cues win | blind2: model wins, cues fill gaps | blind3: cues win | blind3: model wins |
|---|---|---|---|---|
| Codex | | 27/27 \| 33/33, silent 0, loud 0 | 38/39 \| 29/39, silent 7, loud 4 | **39/39 \| 37/39, silent 2, loud 0** |
| Gemma3 4B | 17/27 \| 25/33, silent 10, loud 0 | 19/27 \| 24/33, silent 5, loud 5 | 33/39 \| 26/39, silent 8, loud 4 | 34/39 \| 23/39, silent 6, loud 8 |
| Qwen3 1.7B | 16/27 \| 24/33, silent 9, loud 0 | 14/27 \| 22/33, silent 9, loud 6 | | |
| Qwen3.5 0.8B | 15/27 \| 20/33, silent 9, loud 0 | 17/27 \| 19/33, silent 6, loud 3 | 27/39 \| 21/39, silent 9, loud 4 | 27/39 \| 20/39, silent 10, loud 0 |

"Loud" = rules lost because the order pairs form a circle: `by_need` refuses and names the circle, so the
person gets asked. "Silent" = reversed or over-ordered: runs, reads fine, wrong.

So **a strong model judges and the cue rows only fill pairs it leaves open**: Codex model-first is best on every
count, and cue rows cost it rules. For small models the picture is a trade, not a win: letting the model lead
roughly halves silent wrong orders (Gemma blind2 10 to 5) but its pairs often contradict each other after a
follow-up, so more rules end in a loud circle and fewer are kept on turn 2. Cues first keeps more rules; model
first is safer. Either way a circle must become a question, never a guess. The 0.8B model is too weak to lead.

**Scorer fix (Antigravity, DERPY, Morning Terrain 12-22).** The first version of this table scored a `before`
rule as kept whenever the closure had b after a, and inside a circle every step is after every other, so rules
there passed for free (16 on blind3 cue rows alone). [order.py](order.py) now counts a rule only when the order
is strict, and marks the rest `cycle`. Every run was rescored; Codex pairs and writing, and all heldout/tuned cue
numbers, did not move. The same review found `rules_route.py` walked a Python set (hash-seed order); it now walks
in first-seen order. Re-running every cue route under two hash seeds changed no output.

## 3. Miss kinds and what fixes them

Qwen writing Derpish, all three sets, as written: unnamed steps, reused names, copied example rows, names
written as "quoted text" (the link and its order vanish), then `order only in line order`. A no-model
lint pass ([order.py](order.py) `lint_fix`) fixes the form slips. On the tuned set that took it from 3/17 to
13/17 rules kept; on the blind sets it barely helped (4/27), because there the steps were missing outright.

Turn 2 adds two kinds: `unchanged` (Qwen often repeated turn 1 word for word) and `regression` (a turn-1 rule
broken by the change). The cue route handles corrections by letting the later sentence win.

## 4. Running it

    python order.py prompts                     # packet/prompts*.jsonl (ORDER_SET=heldout|blind2 for the others)
    python order.py run --endpoint URL --model M --run NAME      # writing mode, two turns
    python order.py pairs --endpoint URL --model M --run NAME    # pairs mode (PAIRS_PROMPT=v1 for the old prompt)
    python order.py import replies.jsonl NAME                    # box/cloud replies, see packet/README.md
    python order.py score runs/NAME.jsonl out.csv                # as written + after lint
    python rules_route.py                        # cue rows (CUES_ONLY=1: no text-order guessing)
    python hybrid.py runs/rules-strict-SET.jsonl runs/MODEL-pairs-SET.jsonl runs/hybrid-SET.jsonl   # cues win
    python hybrid.py runs/MODEL-pairs-SET.jsonl runs/rules-strict-SET.jsonl runs/modelfirst-SET.jsonl   # model wins
    python scramble_steps.py SEED shuffle|reverse rows/steps.csv packs   # in a copy of modules/derpish
    python scramble_impact.py ../metal out.csv

Qwen runs used the sandbox Space (llama.cpp, temperature 0, thinking off). Cloud and box runs: [packet/README.md](packet/README.md).
