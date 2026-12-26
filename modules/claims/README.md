# Claims

Independent checks are the default for any claim, scaled to its stakes. This is standard Q2 in
[`../timelines/why-hard/rows/responsible.csv`](../timelines/why-hard/rows/responsible.csv). Its measure: claims above a
stakes threshold get an independent check row automatically, and a check counts unchecked claims.

Before this, independent checks happened by habit: challenge rounds (P35), side-by-side takes (P39) and cross-family
pull request reviews. A small number in a README got no second look unless someone thought of it. P22 asks every agent
to label a claim observed, inferred or unverified; this module says which claims need more than a label.

## How it works

1. **A claim is a row** in [`rows/claims.csv`](rows/claims.csv): an id, the text, the file it is in, an exact quote
   from that file, its stakes kind and the model family that made it.
2. **The rules are rows.** [`rules/stakes.csv`](rules/stakes.csv) gives each stakes kind a number and the checks it
   needs. [`rules/policy.csv`](rules/policy.csv) holds the threshold (2 today). [`rules/families.csv`](rules/families.csv)
   says which family is an agent, a person or a tool. [`rules/needs.csv`](rules/needs.csv) says which checkers each
   need accepts. Every rule row has a why.

   | Stakes kind | Stakes | Needs |
   |---|---:|---|
   | aside | 0 | none |
   | label (a P22-labelled chat claim) | 1 | none |
   | number-in-docs | 2 | reproduction |
   | finding | 3 | other family |
   | release-note | 3 | reproduction and other family |
   | merge | 3 | other family |
   | security | 4 | other family and reproduction |

3. **`claims.py plan`** adds a pending row to [`rows/checks.csv`](rows/checks.csv) for every need of every claim at or
   above the threshold, naming the maker's family as the one that may not check it. It only appends.
4. **`claims.py reproduce`** reruns the recipe rows in [`rows/reproduce.csv`](rows/reproduce.csv) (count, sum or read a
   value from the rows a number came from) and fills the pending reproduction checks, signed `tool`.
5. **`claims.py sign CLAIM NEED FAMILY VERDICT EVIDENCE`** records a check by another family or a person: `stands`,
   `wrong`, or `refused` with the reason as evidence. It refuses the maker's own family, and it refuses a tool for a
   judgement check. It is append only: the first verdict fills the pending row, and any later verdict for the same
   check is a new row with its own id. A verdict is never overwritten.
6. **`claims.py check`** reads every verdict row of every check. A check is settled only when all its verdicts agree
   (all `stands`, or all `wrong`, which fails CL7); a refusal or a disagreement keeps the claim unchecked, and check
   prints each refusal with its reason. It counts unchecked claims at or above the threshold and fails on any. `check --stops` passes only
   if the unchecked claims are exactly the rows in [`rows/stops.csv`](rows/stops.csv), each with what is left and why.

## The checks

| Code | What fails |
|---|---|
| CL1 | No threshold row (every claim would slip through) |
| CL2 | A rule, recipe or stop row has no why |
| CL3 | A claim's stakes kind or family is unknown, or a stakes kind names an unknown need |
| CL4 | A claim at or above the threshold is missing a check row |
| CL5 | A check row is for an unknown claim, or names the wrong family to refuse |
| CL6 | A verdict (stands, wrong or refused) was given by the maker's own family, by a checker kind the need does not accept, or has no evidence or reason; or a verdict is unknown |
| CL7 | A check found the claim wrong |
| CL8 | A number signed by its recipe no longer reproduces; a number-in-docs claim has no recipe; a tool signed a check with no recipe; a recipe names an unknown claim or op |
| CL9 | An unchecked claim (without `--stops`: any; with it: any not listed, or a stop that is no longer needed) |
| CL10 | The claim's quote is no longer in its file (the doc changed, so the claim needs a fresh look) |
| CL11 | Two rows share an id: a claim id, a check id, a recipe's claim, a stop's claim and need, or a rule key |

## The first real set

20 claims from the why-hard README (read only, not edited), all made by Claude:

- 16 numbers (host lines, shares, era, gap, standard and change counts, lookup sizes) are reproduced by recipe from
  the rows and views they came from. All 16 match. When PR 1210 changed the README (30 standards, 4,096 lookup keys,
  15 rules), CL8 and CL10 caught five drifted numbers (WH08-WH10, WH14, WH15) and nine moved quotes; the claim rows and
  recipes were updated and the tool checks re-signed as new rows (K20 to K25), leaving the old verdicts in place.
- 3 headline findings need another family's reading. Codex (openai) read them on PR 1203 and refused to sign all
  three, each with a reason recorded as a `refused` verdict row (K17 to K19): WH17's top three roots total 96.574%,
  not 97%; WH18's "every data-first stall" is an overclaim from nine proposed explanations; WH19's hardware example
  caches decoded micro-ops, with machine code as the source. PR 1210 corrected the README (96.6%; a plausible
  contributing cause, not proven; machine code the source, micro-ops the cache) and the claim rows now quote the new
  sentences. The refusals stay as verdict rows, so the three stay unchecked, listed in `rows/stops.csv`, until another
  family signs the new wording.
- 1 timing, which the README itself calls "a note, not a claim", is an aside and needs none.

```
python modules/claims/claims.py check            # claims: 20, at or above threshold 2: 19, check rows: 25, unchecked: 3
python modules/claims/claims.py check --stops    # passes: the 3 unchecked are exactly the stops
python -m unittest modules/claims/test_claims.py # 32 tests
```

## What is still open

- The three findings were refused by Codex with reasons; the README and claim rows are now corrected, and they wait on a
  fresh other-family verdict on the new wording.
- The recipes were written by Claude, the same family that wrote the README. A tool recompute is independent of the
  writer's memory, but another family should read the recipes once.
- Claims are added by hand. Nothing yet turns a pull request's numbers or a merge into claim rows by itself, so
  "automatically" today means: once a claim is a row, its check rows follow from the rules without anyone deciding.
