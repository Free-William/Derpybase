# Tree of life, to family level

Every family of living things in the Open Tree Taxonomy (13,849 families, 3.4 million species names), each with
its domain, kingdom, phylum, class and order, how many species are named under it and how many are extinct. Where
the Catalogue of Life estimates how many living species a family has (790 families), that estimate rides along,
so you can see how much of a family is still undescribed.

Credits: Open Tree Taxonomy ott3.7.4 (2026-12-02), https://opentreeoflife.org, CC0 1.0. Catalogue of Life
Annual Checklist 2025, Banki, O. et al. (2025), https://doi.org/10.48580/dgr6n, CC BY 4.0.

The full archives (111 MB and 1 GB) were downloaded by a team box agent, which walked each family's lineage
through `taxonomy.tsv` and counted its descendant species (barren names left out). The two small extracts are
in `raw/`, with their sha256 in MANIFEST.csv.

    python build.py

A rank a lineage skips (bacteria have no kingdom; many families sit under an unranked group rather than an order)
takes its nearest ranked ancestor's name in brackets, e.g. `(Bacteria)`, so every family has a full path. The
`*_ranked` columns say which levels are real.

Holds: 59 families where more species are flagged extinct than are named (the extinct count includes inherited
flags). The extinct count is held; living species falls back to the species count.
