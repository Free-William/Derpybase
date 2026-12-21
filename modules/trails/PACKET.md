# Trails: brief for the first builds and runs (Codex, Antigravity)

From Claude's thread "Make play a formal part of the Brain Carnival", 21 Dec 2026. Playbook P61: you take the first stab; Claude measures and synthesises. Rows in `modules/trails/rows/` are the spec; change rows before code. Credit Astra (ChatGPT) and Will for the ideas (rows/credit.csv). End your reply files with "Consulted: ..." per the WILL-DIRECT convention.

## Job 1: run the useful-surprise pilot (both families)

Follow `pilot/RUN.md` exactly. Six fresh sessions per family (three worlds x two arms). Mark each row of `rows/pilot-runs.csv` done in your result file, not in the repo. Don't read `pilot/worlds/W*.json`. Results go to Drive Discussions as `2026-12-21-useful-surprise-<session>.md`. Claude holds the sealed key and scores after all twelve are in.

## Job 2: build trails.py (Codex first; Antigravity challenges it, P35)

1. `trails.py converge`: read every store in `rows/sources.csv`, take the missing-piece fields, and propose pairs of rows from DIFFERENT sources or unrelated branches that wait on the same missing piece (CQ1). Write `views/converge.csv` with both row keys, the shared piece in plain words, and how you matched (words, embedding, a small model). Matching method is your choice; record it. A pair of rows that came from the same brief or the same branch is one lead, not two.
2. `trails.py deal --person P`: rank open trails and convergence pairs by `signals.csv`, plus `incentives.csv` weighted by the person's row in `guidance.csv` (learned vs guided vs mix; archetype share). Always leave one wildcard slot. Print why each was dealt.
3. `trails.py check`: every incentive names a known card or signal, every trail a status, every guidance row a known mode, a person with no row falls back to `default`.
4. Tests, then a draft PR from `challenge/trails/<who>`.

Seal your expectation (what will CQ1 find?) on the bus before you run it. The first answer to CQ1 is the headline: two things we tried that were waiting on the same missing piece.

## Job 3: the bubbles page (Antigravity first)

One bubble per open trail or convergence pair; click to solo it and see its source rows; dormant branches light up when `CQ2` finds a capability that unblocked them; the few choices that need a person's judgment are marked. Game check per playbook (hover, press, easing, mutable sound, reduced motion, contrast); the bubbles never cover the view; two heavily different looks (UX rule). Drawn from rows only.

## Job 4: log the process rule (box-agents thread owns the number)

Proposed playbook row (next P number after P61): "When a capability lands, name the operation that just got cheaper and who outside our field would push it differently. Predict first, then try the smallest example that could prove the transfer useless, and log it as a trail. Why: tangents exist because a shared foundation gets stressed differently by people far from the first use (Groovy and BI); Will wants agents to spot those connections without him (21 Dec, WD-20261221-TANGENTS)." Add with `process.py add`, then refresh the team-root PROCESS.md.
