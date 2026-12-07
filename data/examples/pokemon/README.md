# Pokémon base stats (TidyTuesday 2025-04-01)

A real, public dataset curated the DERPYBase way: raw files kept byte-for-byte and hashed, a deterministic build to
tables, the semantic layer as rows, and values the source leaves blank **held, not guessed**. The
[Field Guide explorer](../../../apps/field-guide/README.md) is built from these tables.

> Unofficial and unaffiliated. Not endorsed by Nintendo, Game Freak, Creatures Inc. or The Pokémon Company; Pokémon and
> character names are trademarks of their owners. Only numbers and names are used. The source's image links and colour
> columns stay in `raw/` for hash fidelity and are dropped before any table or page is built (check T5, and
> `apps/field-guide/build.py` refuses a page that contains an image link).

## Sources and licences

| File in `raw/` | From | Licence |
|---|---|---|
| `pokemon_df.csv.gz` | [TidyTuesday 2025 week 13](https://github.com/rfordatascience/tidytuesday/tree/main/data/2025/2025-04-01), curated by Frank Hull from the [{pokemon}](https://github.com/williamorim/pokemon) R package by William Amorim | TidyTuesday repo CC0-1.0; {pokemon} MIT |
| `pokeapi_pokemon_species.csv.gz` | [PokeAPI](https://github.com/PokeAPI/pokeapi) `data/v2/csv/pokemon_species.csv` (evolution links, legendary flags) | BSD-3-Clause |
| `pokeapi_type_efficacy.csv.gz`, `pokeapi_types.csv.gz` | PokeAPI type chart | BSD-3-Clause |

`raw/MANIFEST.csv` pins each URL to the commit fetched on 2026-12-05; `raw/SHA256SUMS` holds the hashes, and check R1
fails if a file changes.

## What the build makes

```
python3 build.py          # build + check (deterministic)
python3 build.py --check  # fail if tables/ is stale
python3 test_build.py     # every check rejects a known-bad input (33 cases)
```

| Output | Rows | What it is |
|---|---|---|
| `tables/pokemon.csv` | 949 | every form in the source: 802 default forms (Gen 1-7) + 147 others (48 mega, 2 primal, 18 regional, 8 totem, 12 costume, 59 alternate) |
| `tables/species.csv` | 802 | species with `evolves_from`, `chain_id` and derived `stage` |
| `tables/type_efficacy.csv` | 324 | attacker x defender multiplier for the 18 battle types |
| `tables/coverage.csv` | 17 | evolution lines that continue past this dataset (it stops at Gen 7) |
| `holds.csv` | 147 | values held: see below |
| `semantic/` | | the shared shape every real set uses: `dictionary.csv` (meaning, type, allowed values, role, what a blank means, source field per column), `relationships.csv`, `measures.csv` (aggregations), `hierarchies.csv` (one row per level), plus `functions.csv` (M1-M5, comparisons between rows that are not one aggregation) |

**The hold.** The 147 non-default forms have `generation_id = NA` in the source. Copying the species' generation down
would be wrong (Mega Venusaur is a Gen 1 species but arrived in Gen 6), so `generation` stays blank and each row is in
`holds.csv` with its reason and source line. `species_generation` is kept beside it, from PokeAPI.

**Checks.** R1 hashes (every file in MANIFEST), R2 columns, R3 types, R4 stats 1-255, R5 unique ids, R6 species known, R7 full 18x18 chart with no repeats, R8 positive height and weight;
S1 evolution links stay inside the set, S2 no loops; T1 total = sum, T2 species resolve, T3 stage 1-3, T4 one default
form per species, T5 no link or image path in any table.

Layout follows the other real sets under `data/examples/` (raw + SHA256SUMS + MANIFEST, build.py, tables/, semantic/,
holds.csv), so the Studio and hybrids threads can treat every real set the same way.
