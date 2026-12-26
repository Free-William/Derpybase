# Every decision chain, checked when it is written (standard R9)

Standard R9 from [why-hard](../../../timelines/why-hard/README.md), the timeline where curation won: *every decision (either-chain, rule table) is checked complete and non-overlapping when written.* Its measure: *every either-chain in the repo passes a complete and non-overlapping check in CI.*

[`tries/lut`](../../../timelines/why-hard/tries/lut/lut.py) did this for the kernel gate alone. This folder does it for every Derpish program in the repo, from the step rows, with no hand-written list of chains.

## How it works

1. **Find the chains.** Every CSV in the repo whose header starts `program,scope,step,name,word,args` is a steps file (23 today). In each program, an `either` or `held when` step is a chain step; a branch that names another chain step continues the chain, anything else is an arm (an answer). A chain starts at a chain step that no other chain step names as a branch. The kernel gate's chain is written from `gate.csv` by `dkernel.chain_rows`, so it is added the same way the kernel adds it.
2. **Work out the tests.** Each test is opened up through `not`, `both`, `any of` and `either` down to plain tests (a field, a comparison, an input, a context row). The same plain test written twice is one test. These are the yes/no inputs.
3. **Try every combination,** minus the ones that can't happen: the rows in [`guarantees.csv`](guarantees.csv) (if X then Y, or then not Y, per program, each with a why) and the implied rules in [`rules.csv`](rules.csv) (one thing can't equal two written values; `at least 5` means `at least 2`).
4. **Report each chain** in [`chains.csv`](chains.csv): its steps, arms, tests, the combinations tried, whether it is **complete** (every step has its three parts and every name it uses is a step, an input, a caller's name, a context row, a program or a written value, so every combination reaches an answer or an honest hold) and its **dead arms** (no possible combination reaches them). First match wins in a chain, so the only overlap a chain can have is an arm shadowed by an earlier test: a dead arm.

The check fails CI on an incomplete chain, a dead arm not in [`known.csv`](known.csv), a chain over the test cap not in [`stops.csv`](stops.csv), a known or stops row that is no longer true, or a `chains.csv` that is out of date.

## What it found

84 chains in 68 programs: 80 clean, 3 with a dead arm, 1 over the cap.

- **Three dead arms, one shape** (order-disputes `agreed units`, receipt-replay `resolve receipt`, receipt-scope `latest units`): the answer tests `ready`, which already needs the inner test of `checked`, so `checked`'s else is never taken. The answers are right; the arm is dead weight. They are in `known.csv` with that why, because tidying a pack is its own change with its corpus re-run.
- **The kernel gate** is clean: 12 chain steps, 11 tests, 960 possible combinations, the same count `tries/lut` gets from `implied.csv` (the test checks this). The "one value" rule found the term's three states by itself; the two blank-value facts come from `guarantees.csv`.
- **Library circulation `loan status`** has 15 tests, one over the cap of 14, and is in `stops.csv`.

## What it does not do (yet)

- A plain test is treated as free to be yes or no unless a guarantee or rule ties it. So a dead arm it reports is really dead (given the guarantees are true), but an arm that is dead only because of a fact nobody wrote down is not found. Adding guarantee rows is how the check gets sharper.
- Rule tables that are not either-chains (for example door's `sort_rules.csv`) are outside this measure; the gate is covered because the kernel runs it as a chain.

## Run

```
python3 chains.py          # the check (exit 1 on any problem)
python3 chains.py write    # rewrite chains.csv, then check
python3 test_chains.py     # planted dead arms, missing parts, unknown names, the cap, the gate count
```
