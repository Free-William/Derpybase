# Savant as the context loader (fork)

**Status: EXPERIMENT, a fork.** Our human (2026-12-29): make part of Savant's core role recognising the context of a task and loading the right packages and support information into the environment, for everyone to use. Then: be clear where packages contradict each other, and adapt when an earlier decision was premature. This folder is a quick try of all three, with the losing arms kept as data. One Claude session (Opus) built and scored it; no second family has checked it yet.

## The shape

1. **Savant proposes a manifest as rows**: task, pack, action (read or install), why, confidence, origin `savant`, status `proposed`.
2. **A plain loader applies it** (`context.py load`). Reading a pack's card is approved by a rule in [`rows/load-rules.csv`](rows/load-rules.csv). An install is always **held** for a person or the gate. Nothing is installed from here.
3. **Everything loaded stays visible**, with its reason, so a wrong guess cannot steer quietly.
4. **The model is rows**: [`assoc.csv`](assoc.csv) (task word to pack), [`prior.csv`](prior.csv), [`co.csv`](co.csv) (packs needed together) and [`weights.csv`](weights.csv) (six numbers). `python context.py build && python context.py train && python context.py score` rebuilds all of it in seconds.

## Trial 1: which repo packs does a change need?

The truth was written by nobody: for each of 720 merged changes on master, the packs (a module, a tool, `kernel`, `docs`...) its files touched. Root files, workflows and the modules index change with nearly everything, so they are the always-on spine ([`rows/spine.csv`](rows/spine.csv)), not a guess. Savant trained on the oldest 470, floor and cap were picked on the next 100, and the newest 150 are the test. Only the change's title is the task text. Changes that touched nothing outside the spine are left out (36 of them, by Codex's count). The title-only Savant arm also uses what the last 10 changes touched (the `recent` feature), so it is not a pure title baseline. Results in [`out/results.csv`](out/results.csv); "all needed" is the share of changes where every needed pack was loaded, and "tokens" is the share of the cost of loading every pack card.

| Arm (test, 150 newest changes) | Precision | Recall | All needed | Tokens |
|---|---|---|---|---|
| Load everything | 0.03 | 1.00 | 1.00 | 100% |
| Names in the task + what recent work touched | 0.10 | 0.65 | 0.65 | 27% |
| Savant from the title alone | 0.34 | 0.32 | 0.31 | 7.4% |
| Savant, widened first picks (floor 0.3, cap 4), no revise | 0.23 | 0.37 | 0.39 | 11.1% |
| Savant opens its own top 2 picks and revises (counts the dropped reads) | 0.33 | 0.37 | 0.39 | 11.3% |
| ORACLE: Savant, revised after a free first look | 0.42 | 0.55 | 0.60 | 8.9% |
| ORACLE: revised, premature rows dropped | 0.74 | 0.47 | 0.52 | 4.5% |
| ORACLE: first look alone, plus packs usually needed with it | 0.76 | 0.43 | 0.43 | 3.6% |

What it says:

- **A guess from the title alone is weak.** Titles are short; recall 0.32. Context loading can't be a one-shot guess at the start.
- **Revising honestly adds nothing over picking wider.** In the revise arm the work opens Savant's own two most confident picks; each open says only whether that pick was needed (read from the held-out answer, standing in for an agent reading the pack). A needed pick pulls in its usual companions, an unneeded one is dropped. Codex's cross-family review (BEAST, 2026-12-29) showed that widening the first picks alone reaches the same 0.39, and that a dropped pack was still read, so it still costs: counted, revise costs 11.3%, not the 8.0% first reported. What revising buys is a cleaner set left loaded (precision 0.33 against 0.23), not more coverage.
- **The ORACLE arms show what a good first step is worth, not what Savant does.** They are handed one needed pack for free (picked by a hash of the change id). The gap between 0.39 and 0.60 is the value of the work's own first real step, so the next test is logging real agents' first opens and revising from those.
- **Names + recent work catches more but costs three times as much and is mostly noise** (precision 0.10). Feeding the recent-work signal into the honest revise loop is the obvious next arm.

## Trial 2: Dialect packs from everyday words

30 asks in everyday words, written and sealed ([`trials/dialect/seal.txt`](trials/dialect/seal.txt), committed before any run) by the same session that built the scorer, so not blind to the shelf's names. Results in [`out/dialect.csv`](out/dialect.csv).

| Arm | Exactly right |
|---|---|
| Word lookup (`pull_in` today: exact shelf words only) | 7 of 30 |
| Savant (pack text overlap, nothing trained on these asks) | 21 of 30 |
| Both | 21 of 30 |

Word lookup almost never fires on plain asks ("Can we still hand out the yogurt from the back fridge?"); Savant finds food safety. Savant's misses: two ties it refused to break (kitchen, library loans), one near-miss between healthcare and population health, and three wrong picks on short receipt and scan asks. It also cannot say "no pack" well: an unrelated ask scores as high as a real one, so "none" came out right only by ties. Next: a second family writes a blind ask set, and the score learns a floor for "no pack".

## Context packages with their own detectors

Our human (2026-12-29): each context package should carry its own context-identifying rows (different for PMs, developers and testers, and for languages or business vs code contexts), plus sample data, so the terminology lives outside the core. That's now [`modules/contexts`](../../contexts/README.md). `context.py detect` reads only the packages' `detect.csv` files (2.3% of the bytes of the packs they bind) and never holds a field's words. `context.py cards` writes one line per package that a small model can carry instead of the pack ([`out/pack-cards.csv`](out/pack-cards.csv)).

On the 30 asks above the detectors get 25 right, but their cues were written after those asks were seen, so that is not evidence ([`out/detect.csv`](out/detect.csv)). The real test is a blind ask set from another family. `python context.py detect asks-<family>.csv` scores word lookup, the card score and the detectors side by side.

**Blind set 1: Antigravity (Gemini, DERPY box), 38 asks.** Written without reading Savant or the context packages, sealed before any run ([`trials/dialect/seal-antigravity.csv`](trials/dialect/seal-antigravity.csv), sha256 `bf9ea7c2...`, matched here). The asks include 8 that need no pack and 4 that need two. Results in [`out/detect-antigravity.csv`](out/detect-antigravity.csv); Antigravity's own run got the same counts.

| Arm | Exactly right (of 38) |
|---|---|
| Derpish word lookup | 15 |
| Savant card score | 16 |
| Context detectors | **21** |
| Detectors, then the card when they're silent | 20 |

Detectors beat the other arms blind, but by far less than the contaminated 25 of 30 suggested. Where they miss:

- **Too many packs** (6 asks): the right pack plus a neighbour on one generic cue ("dock", "box", "chart"). A cue shared by neighbours needs a `not` row or a phrase.
- **Nothing fires** (4): cues didn't cover the asker's words ("checkout barcode", "payment slip", "queued in the lobby").
- **No-pack asks** (4 of 8 wrong): sourdough pulled in healthcare and a licence question pulled in library loans. Two more are label disagreements, not misses: a PM status update and a tester's edge cases go to `pm-status` and `tester-breaks`, which have no Derpish, so the ask set (written for Derpish packs) says none.
- **Two-pack asks** (1 of 4): the detectors usually find only the stronger pack.

A wrong pick here costs a load, not a wrong answer, but a "no pack" floor and per-package `not` rows are the next work.

**After blind set 1: a no-pack floor and new cue rows** (`python context.py detect floor`, [`out/detect-floor.csv`](out/detect-floor.csv)). Each change on and off, on both ask sets:

| Arm | Blind set 1 (38) | No-pack asks (8) | Own asks (30) |
|---|---|---|---|
| Before: floor 1 | 21 | 4 | 25 |
| Floor 1.5: one lone word is no longer enough | 22 | 6 | 26 |
| Floor 1.5, a phrase counts 1.5 | 22 | 6 | 26 |
| Floor 1.5, a phrase counts 1.5, plus the new cue rows | 30 | 6 | 26 |
| **Floor 1.5, plus cue rows from the misses (kept)** | **30** | 6 | 26 |

- **The floor** (`detect_floor` 1.5 in [`rows/settings.csv`](rows/settings.csv)) is one number chosen after seeing blind set 1, so the gain from 21 to 22 is lightly tuned. On blind set 1 it fixes the sourdough and software-licence asks and loses a bike hand-out ask that one cue used to get right; on our own asks it gains two and loses the Toad ask. It is a trade, not a free win.
- **Counting phrases more** changed nothing (22 without the new rows, 30 with them), so `phrase_weight` stays at 1, the simpler choice. The setting is kept with its result.
- **The new cue and `not` rows** (14 rows, for example `patron` and `barcode` for library loans, or `cistern` for the rain tank, and "play-by-post means tabletop, not The Willows") were written from blind set 1's misses. Their origin says so, which is why the arms above can switch them off. The rise from 22 to 30 is tuned on that set, so **it is not evidence**. Blind set 1 is now spent for detectors, and the next real measure is a fresh blind set.
- A hyphenated cue is now matched as a phrase: `b-roll` no longer fires on "roll the dice".

**Blind set 2: Codex (DERPY), 38 asks.** Sealed before Codex read any detector code or package ([`trials/dialect/seal-codex-derpy.csv`](trials/dialect/seal-codex-derpy.csv), sha256 `99744b81...`, matched here); 25 need one pack, 5 need two, 8 need none. The `card_fallback_floor` was chosen on blind set 1 and our own asks and committed before this run. Results in [`out/detect-codex-derpy.csv`](out/detect-codex-derpy.csv); Codex's own run got the same counts.

| Arm | Exactly right (of 38) | One-pack asks (25) | Two-pack (5) | No-pack (8) |
|---|---|---|---|---|
| Derpish word lookup | 10 | 2 | 0 | 8 |
| Savant card score | 11 | 8 | 0 | 3 |
| Context detectors (floor 1.5, with blind set 1's cue rows) | 14 | 6 | 0 | **8** |
| Detectors, then the card | **16** | **13** | 0 | 3 |
| Detectors, then the card only when it's sure (0.4) | **16** | 11 | 0 | 5 |

What this says, without tuning on it:

- **On fresh wording, hand-written cues find the right pack for only 6 of 25 one-pack asks.** Blind set 1's 30 of 38 was the cues learning that set's words. The 14 cue rows written from blind set 1 changed none of blind set 2's answers (Codex checked each).
- **The floor is a real trade.** Codex reran it: at floor 1 the detectors get 9 one-pack asks and 5 of 8 no-pack asks; at 1.5 they get 6 and 8. Same total.
- **The card fills gaps the cues miss, but over-routes.** The sure-card floor sits between the two, as expected, and doesn't beat either on the total.
- **No arm gets a two-pack ask right.**
- **Some labels may be wider than the packs** (Codex's note: opening hours vs equipment meters, gate scans vs seat allocation). Those are scope questions to settle before anyone tunes on this set.

So a context router built from words alone tops out around 16 of 38 on asks it has never seen. The next fork is not more cue rows. It is a router that reads meaning: a small embedding or a small model over the pack cards, scored on a third blind set, with the detectors kept as the cheap first pass. They are not free of false positives: with the floor they stay silent on 6, 8, 7 and 8 of the 8 no-pack asks on blind sets 1 to 4 (see [`meaning/README.md`](meaning/README.md)). First try: [`meaning/`](meaning/README.md). General word vectors don't beat the card score (blind set 2: 14 to 15 of 38), and a harness for a real model on a box is ready.

Also found: Derpish's `pull_in` re-checks the whole language each time it loads a pack, so one blind trial takes about 2.5 minutes. That's a speed issue for the Derpish module, not a scoring one.

## Clashes between packs, three ways

[`clash.py`](clash.py) on the Dialect shelf ([`out/clashes.csv`](out/clashes.csv)):

| Arm | Finds |
|---|---|
| Packs declare their own clashes | 0: no pack declares any today ([`rows/declared-clashes.csv`](rows/declared-clashes.csv) is empty) |
| Savant spots every name two packs share | 18 shared names |
| Both: spotted, then compared row for row | 9 names that mean different things in different packs (`action roll` in Ironsworn vs the tabletop pack, `scan state` in parcel returns vs order disputes...), 9 that agree. Codex (BEAST) checked all 9: each sits in packs with different scopes, so none is yet a contradiction inside one scope. They matter only when one ask loads both packs |

So on who should do it: **both**, in a loop. Savant spots, a plain row check confirms, and a confirmed clash becomes a row the packs carry, so the packages-only arm gets better every round. Scopes already keep most of these apart; a clash matters when one ask pulls in both packs, which word lookup did on 1 of 30 asks (healthcare + tabletop).

## Premature decisions

Two pieces, both already rows: the revise step above drops or flags manifest rows the work didn't back, and [`modules/forks/revival`](../../forks/revival/README.md) watches saved fork options' `revisit_if` triggers. Its blind trials found structured preconditions as rows (the blocker graph) gave reviewers about 8 times the useful revivals per hour of browsing, and a small model on that structure kept 100% precision. So the packages and forks should declare their triggers as rows, and Savant watches them.

## Known limits

- Packs are folders, so a module's optional kits count as needs. Packs now declare `needs` in `module.csv`, which wins over the import scan, but those needs mix pip names with apps (`node`, `tableau`); a `kind` column is the next row to add.
- Truth from git is what a change touched, not what it had to read. Reading-only context is missed.
- Everything here is one family's work. The 30 asks were written by the builder.

## Precedents

Agent Skills (short descriptions, full files only on a match), tool retrieval (Gorilla and tool RAG), model routers (RouteLLM), language servers and dependency solvers, and our own `process.py brief --task` (consult rows), Derpish `find_packs`/`pull_in`/`advise`, and GET-DERPY at session start.

Decision: `fork:savant-context` in [`modules/forks`](../../forks/README.md).
