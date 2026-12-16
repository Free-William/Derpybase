# Every mammal species, as a tree

The [Mammal Diversity Database](https://www.mammaldiversity.org/) (American Society of Mammalogists, CC BY 4.0): 6,904
living and recently extinct species with the path subclass > order > family > genus, IUCN Red List category,
realm and year named. The 9 MB file is fetched once by `python build.py` from a pinned commit and checked by sha256.

- Holds: 2 species marked extinct whose IUCN category still says Near threatened (HOLD-CONFLICT).
- 286 species carry an IUCN category assessed under an older name ("CR (as Lepilemur jamesorum)"). That isn't an
  error, so the category is kept and the older name goes in `iucn_assessed_as`.
- Good for: trees, sunbursts, icicles and treemaps (fields with role `level`), threatened share by order,
  species named per decade. The dataset library (`modules/library`) draws the same tree four ways, and the
  Open Tree of Life and Catalogue of Life will take it past mammals.
