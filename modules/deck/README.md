# The Deck

Every way the team manages AI work is a **card**: decision forks, walking the terrain, challenge rounds, side-by-side takes, hostile readers, community voices, Hearth interpreting, the Common Tongue, little models trimmed by a bigger one, and the rest. Each card **fits** some **situations**, and every time a card is played, the **trial** is logged with its evidence. Asking "what should we use here?" **deals a hand**: the best cards on evidence for that situation, plus a **joker** from outside the favourites, leaning toward new and untested cards. So new ideas keep getting played, and what's best for which situation is learned from what happened rather than from who argued hardest.

**The point is gathering data, not crowning winners.** Nothing is rejected for good: a card that does badly today is *shelved* with the condition that should bring it back (a new model, a new tool), and it stays in the joker pool. Every trial names the setup it ran under, so a result under today's models can be told apart from one under tomorrow's. And every hand also deals a **combo**: one of its cards plus a card it has never been played with (say, walking the terrain with the asynchronous task workflow), so the pairings get data too.

**Open it:** [`views/deck.html`](views/deck.html) (a grid of cards by situation; pick a situation to deal) or [`views/DECK.md`](views/DECK.md). Both are drawn from the rows: change the rows, then `python modules/deck/deck.py build`.

## Is this a semantic layer?

Yes, the same shape as Studio's, pointed at how we work instead of at claims data:

| Studio's semantic layer | The Deck |
|---|---|
| measures and definitions, each with its origin and approval | cards and fits, each with a claim (`strong`, `some`, `joker`) and an origin |
| dimensions with hierarchies | situations in a tree (`build-ux` sits under `build` under `any`) |
| the fact table | `trials.csv`, append-only, every row with a receipt |
| the planner picking how to answer a question | `deal`: scores per situation, with evidence pooled up and down the tree |
| held values, not guesses | rookies and untested claims are flagged, not ranked as if known |

## Use it

```
python modules/deck/deck.py deal uncertain-idea        # what to play, plus a joker
python modules/deck/deck.py deal next-steps --setup qwen   # weigh trials run under that setup more
python modules/deck/deck.py try --card terrain-walk --situation next-steps --outcome helped \
    --measure "5 late finds" --evidence pr:233 --setup "claude + sonnet answerers" [--with async-tasks] [--origin claimed]
python modules/deck/deck.py add-card --card rubber-duck --family check --name "Rubber duck" \
    --does "explain it to a small model" --home "nowhere yet" --source "Will 2026-12-14" --fits correctness:joker
python modules/deck/deck.py check                       # D1-D10
```

**A new idea is one `add-card` call.** It needs a family, a home and a source, and at least one situation (D2), even if only as a `joker` fit. It starts as a rookie: until it has `rookie_trials` trials, the joker slot leans its way, so it gets played and tested instead of sitting in a doc.

**Why not both?** Each hand deals a combo: a hand card plus one it was never played with, across families when it can. Log a play of both with `--with a+b`; the deal then reports how that pairing went and offers a new one.

**Shelve, don't reject.** Set a card's `status` to `shelved` and fill `revisit_if` (D11 refuses a shelved card without one, and there is no retired status). It leaves the evidence hand but stays in the joker pool.

## How a hand is scored (all numbers are rows)

- A fit's claim is a prior (`claims.csv`); a card with no claim starts at even odds.
- Each trial adds `helped` and `missed` weights from `outcomes.csv`, times its origin weight (`origins.csv`: a result its author claims but no other family has reproduced counts half).
- Evidence from the same situation counts fully, from a situation up or down the same line of descent by `pool_up` per step, from elsewhere by `pool_across` (`settings.csv`).
- The hand is the top `hand_size` cards that fit or were tried on this line. A `joker` fit never enters the hand on its claim alone.
- `--setup` weighs trials run under a different setup by `pool_setup`.
- The joker is the best of the rest (shelved cards included) by score plus a curiosity term (bigger for cards played less), plus `rookie_bonus` for rookies and `joker_bonus` when the situation names the card as a joker. `--seed` rotates ties.

## Checks (rows/checks.csv)

D1 card complete · D2 every card fits a situation · D3 every situation has two or more cards (forks K1) · D4 references known · D5 every trial has a receipt · D6 rookies (note) · D7 a strong claim never tried after `stale_days` · D8 a strong claim its own trials contradict · D9 trials append-only (CI against the base branch) · D10 the situation tree ends at `any` with no loops · D11 a shelved card says when to revisit it · D12 every trial names its setup. Each has a planted break in `test_deck.py`.

## Seed

28 cards from what the team already runs, 13 situations, 41 fits and 21 trials reconstructed from pull requests, rows and the process log (each trial cites its receipt; one Antigravity challenge result is marked `claimed` until another family reproduces it). Every card is a rookie today: three trials each is the first bar. Fits marked `proposed` are Claude's reading and are there to be proved wrong.

## How it ties in

Decision forks record which roads were weighed for one decision; the Deck records which *ways of working* paid off across many. A fork's options can be cards, and a trial's evidence can be `fork:<id>`. Terrain, challenge rounds and side-by-side takes all produce trials. The rule that puts it in everyone's loop is P40 in the playbook.
