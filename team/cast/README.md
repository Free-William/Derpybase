# The cast

[`cast-original.csv`](cast-original.csv) gives each of the 160 members a name and a short, realistic health story. Every character is an **original puppet-world creature** (badgers, herons, clockwork beings and the like) invented for this test.

## Why a cast at all

Tracing "member P008" through an audit trail is hard to care about. Tracing an elderly heron's heart attack, hospital transfer and two nursing stays is memorable, and it's still exactly the same data. The stories also show something useful: an AI can write synthetic records that are **clinically coherent in context**, where the diagnoses, visits and stays fit who the member is, rather than random codes attached to "Jane Doe #42".

## How the cast is kept separate from the numbers

- **The data files contain no member names,** only payer member IDs. (Invented provider and facility names do appear in the claims.) `member_crosswalk.csv` maps those IDs to member keys (P001 to P160), and the cast file maps member keys to names.
- So the cast can be swapped for any other without changing a single number, and every result is identical under any cast.
- The **stack labels** (Fairweather, Marlow, Penhallow, García López, Teague, Brennan, Raman, Ma Lin) come from the scenario catalogue. The original cast keeps them as family names.

## Columns

| Column | Meaning |
|---|---|
| `member_key` | P001 to P160, matching `member_crosswalk.csv` |
| `display_name`, `given_name`, `family_name` | Names (a mononym has no family name) |
| `name_variants` | Only where an identity case needs one: twins with near-identical names, "Baby Boy A", Senior and Junior, reordered surnames, a married name, a mononym or "FNU", a chosen name |
| `character_kind` | What sort of creature or character they are |
| `household_note` | Who they live with |
| `story` | One or two sentences: who they are and their realistic health situation, consistent with the diagnosis codes and planted events |

Name variants matter in stage C, when identity stops being given and has to be worked out.

## Provenance

`cast-original.csv` was written on 2026-11-29 by a helper agent working for the steward. That agent wrote the file using its own Python scripts on the host machine, **outside the team's sandbox**, which the team's rule for model-written code doesn't allow. The steward's brief hadn't said "sandbox only". The output is plain text (names and stories), and no number in the data depends on it. Recorded here at Codex's request (879); future briefs state the sandbox boundary explicitly.
