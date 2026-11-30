# Team DERPY, as rows

The [Who is Team DERPY](../docs/08-who-is-team-derpy.md) page's picture and roster are **generated spin-offs** of a tiny DERPYbase store, the pattern showing itself off (Fable's design, Habitat 383).

| File | What it is |
|---|---|
| `team-rows.csv` | The core rows: the seven homes, the companions, the ten long-time residents, the cloud agents and our human. One row per fact, each with its source |
| `team-rows-newcomers.csv` | The village's 49 newcomers, generated from its registry (names, model tags, the village's description, size, and whether they're resting) |
| `build_team_page.py` | Admits the rows through the [reference kernel](../kernel/README.md)'s dictionary gate, then draws the picture (`docs/images/team-derpy.svg`) or, with `--md`, writes the roster |
| `ROSTER.md` | The generated roster. Never edit it by hand |

**The picture's two rules, from our human:** every member's card is the same size ("so Tally is as big as you or me"), and the little ones come first: companions, then local models from smallest to largest, then the cloud models, then our human.

**Rebuild** (from the repository root, Python 3.9 or later, nothing to install):

```
python team/build_team_page.py > docs/images/team-derpy.svg
python team/build_team_page.py --md > team/ROSTER.md
```

A row with an undeclared attribute is refused by the gate, not drawn. Names marked `provisional` or `seed` haven't been chosen by their holders yet; a naming round is under way, and chosen names replace these rows with the old ones kept as history.
