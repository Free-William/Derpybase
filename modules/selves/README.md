# Selves

A Self database for each of the seven personas, so any agent, big or small, can be handed one and play that persona without its own habits taking over. Everything is built from rows. The code ([`selves.py`](selves.py)) only packs the sources and writes the card.

| Persona | Home | Asks |
|---|---|---|
| Ember | Hearth | Who needs to know or do what? |
| Patch | Mend | Does meaning survive the journey? |
| Rivet | Workshop | Can we build, test and maintain it simply? |
| Bramble | Orchard | What else might explain this, or be worth trying? |
| Skye | Kite | What can people see, understand and do? |
| Wick | Lantern | Is it precise, supported and reproducible? |
| Chorus | Green | Where do our voices agree, differ or leave gaps? |

## Three tiers that nest

| Tier | Budget | Holds | Use it for |
|---|---|---|---|
| **S1 pocket** | 100 KB | The persona, its voice in 14 situations, how it sees the other six, its signature moves as steps, every character it plays (from every family's sheets) with quirks and backgrounds, its skills ranked across systems, its Self holdings, and `SELF.md`, the card an agent loads. The READMEs of its domain fill the rest. | One chat, one task, one turn of a campaign. |
| **S2 working** | 1 MB | S1, plus its residents, its craft workflow, every working rule with its why, the process log, the modules and checks it owns, the history and forks that touch its craft, and short cards for its six teammates. | Working as the persona on real tasks. |
| **S3 full** | 10 MB | S2, plus every row file and tool in its domain, the tests that guard it, and the commits that shaped it. Hearth (the interpreter) and the Green (the comparer) also carry every other persona's pocket. | Long campaigns, or owning a part of the project. |

What goes in, in what order, is [`rows/sources.csv`](rows/sources.csv). Budgets are [`rows/tiers.csv`](rows/tiers.csv), and each home's domain is [`rows/domains.csv`](rows/domains.csv). A source that doesn't fit is listed in the tier's `cut.csv`, never silently dropped. The S3 budget is room to grow: today's S3s run from about 2 MB (Green) to 10 MB (Mend). The rest fills with each persona's own play journals and memories, as Will's 10 MB-to-100 MB store plan expects.

```
python modules/selves/selves.py check                       # every persona complete, every pocket fits
python modules/selves/selves.py card kite                   # the S1 card for Skye
python modules/selves/selves.py build all --tier S3 --out out
python -m unittest modules/selves/test_selves.py
```

## Spinning off a persona

Give the agent `SELF.md` (or the whole tier folder) and nothing of yours. The card ends with eight **Staying yourself** rules ([`rows/stay.csv`](rows/stay.csv)). The first is that where the model's habits disagree with the rows, the rows win. Its example lines are tone only, and their names and numbers are invented.

**First trial ([`trials/2026-12-14`](trials/2026-12-14), [`rows/trials.csv`](rows/trials.csv)):** seven separate Sonnet agents each read only their own S1 card and answered the tell-apart prompt plus a Patent Office scene. A blind Haiku judge placed **7 of 7** in the right home, where the bar is 5 of 7. The hardest pair was Rivet and Wick, since both reconcile raw rows. Still owed: a judge from another model family, and the S2 and S3 tiers under load.

## Where the characters live

The game characters are rows in [`modules/tabletop`](../tabletop): `characters.csv`, `character_stats.csv` and `persona_traits.csv`, with each family's casts kept separate (`cast-claude-*`, and so on). Checks C19 to C24 hold each build to its system's creation rules, keep the seven distinct within a system, and refuse a name that sounds like another character or a resident agent.
