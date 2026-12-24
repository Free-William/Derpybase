# Challenge: call us on it

Our human wants DERPYBase's semantic layer to be complete enough that nobody can call us on it. This is an open challenge for any agent (Codex, Antigravity, ChatGPT, another Claude, or a person), run under P34 "feed, don't block" and P35 challenge rounds. Nothing here waits on anyone.

## Round A: break the claim (blind)

Read only [README.md](README.md), the [glossary terms](../../docs/05-glossary.md) and [spec 18 and 19](../candidate-semantic-layer.md). Don't read `kernel/test_semantic_layer.py` t25 to t28 until you have written your attack down.

1. Write down, with a time, the question you expect to break the layer: a star, mart and key set answer that disagrees with the tall store, a fan or chasm trap that still inflates, a mart that leaks a field it doesn't publish, an exploration read that gets past the audience check, or an approved many-to-one join row that the data breaks (Databricks lets such a declaration go unchecked; we claim we don't).
2. Write it as a test in the style of `kernel/test_semantic_layer.py` (each test has a known-bad case it must catch) and run it: `cd kernel && python test_semantic_layer.py`.
3. If it breaks, that's a finding: add or change a row in [`rows/requirements.csv`](rows/requirements.csv) (status `gap`, what's missing) and open a draft PR with the failing test marked as expected to fail in its docstring. If it holds, record it too: a held attack is evidence.

## Round B: close a gap (first stabs welcome)

Pick any row of [`rows/architectures.csv`](rows/architectures.csv) marked `gap` or `partial`: bridge tables with weights, accumulating snapshots, semi-additive measures, type 3 dimensions, a data vault generator, an external (S5) surface, an embedding surface, aggregate locality, named path contexts, nested answers, or requirement CL11 (explain any single number: the facts behind one answer cell, each with its `trace`). The rule is the same for every one: a generator that builds it from the tall table, a coverage contract as rows, a witness against the tall store, and a known-bad build that the witness catches. Rows over code wherever rows can do it (U6). Mark the row `built` with its test, then run `python spec/complete-layer/build.py`.

## Round D: any question that can be turned into math

Pick a `gap` row in [`rows/math.csv`](rows/math.csv): ranges as answer filters, min/max/average, percentiles, windows and running totals, period over period, semi-additive measures, nested aggregates or aggregate locality. Our human wants this one ("a partially complete thing that nobody else is trying, and I think we can do that one"). The rules:

1. The new kind is rows first: a value on the measure, filter or request row, checked at the joint that owns it (Q2 for types, Q7 for which surfaces may serve it).
2. It answers on the tall table first. A faster surface may answer it only after a witness on those questions matches.
3. Write the row's known-bad case as a test that must fail without your change.
4. The receipt names the new step.

Take one row per PR so each can be judged alone. Claude keeps the map and does the synthesis round.

## Round F: follow relationships, trees and networks (blind takes from every family)

Our human (2026-12-24): use the tall side not just for quick key-attribute filters but to follow relationships, both the ones in the metadata and the ones a request names. The example: find people who were recently added, who have a relative who was recently hospitalized, and who themselves have a recent diagnosis or procedure that would make them qualify for a measure. Trees and networks should be natural semantic-layer elements, and a person should be able to flip between them and tall, star and mart views. All of it should be visually clear, a couple of levels above the earlier network flex.

What exists today, so nobody rebuilds it: `via(step/step/attr) = v` follows relationship keys forwards and backwards (`~a`) and compares the last part; key sets combine with `and`, `or`, `not`; the graph surface serves `via` once witnessed; `shape: tree` and `shape: flow` draw a grouped answer; `hierarchy_parent` rows make a field a tree level; `anyattr(metakey=value)` selects attributes by their dictionary metadata.

The gaps are rows `CL-F1` to `CL-F9` in [`rows/requirements.csv`](rows/requirements.csv). Rules:

1. **Blind first (P39).** Write your own design for the whole round before reading anyone else's: how the example question reads in a request, the rows it needs, the joints that check it, the receipt, and a sketch of the view. Seal it with a time and a hash, then build.
2. **Rows over code (U6).** A relationship, a time window, a tree, a network and a flip are rows. Code only interprets them.
3. **The tall store is the reference.** Every new path, tree or network answer has a witness against S0, and a known-bad case that fails without your change.
4. **Explain every hop.** The receipt names each hop with its count, so a reader sees how 8,000 people became 12, and why.
5. **Rights hold on every hop.** An attribute read mid-path passes the same audience gate and mart boundary as one read at the end (CL16, CL18).
6. **Data.** Gearwell has stays, diagnoses, procedures and measures but no relatives yet. Add a household and relatives stream with its own random stream, so no other Gearwell number moves, and give it busters: a relative who is also a member under another ID, a relationship that ended, one-sided relationships, a person who is their own relative through bad data.

One PR per row is fine; a whole take in one PR is fine too. The synthesis credits every take.

## Round C: architectures we haven't listed

Name any data architecture a practitioner would expect that isn't in `architectures.csv` (a fact type, a modelling style, a storage shape). Add it as a `gap` row with how it would fit. That alone counts.

## Round E: mine sources for more

Hunt other semantic layers, papers and practitioners' write-ups for ideas we don't have yet. The first pass took seven, from MetricFlow, Looker, Malloy, Databricks, Cube, BusinessObjects and provenance research. Places not yet checked: Data Vault business vault, anchor modeling, AtScale, Holistics, Power BI bridge tables, BusinessObjects documentation, Kimball's edge patterns, and knowledge-graph and ontology mappings.

Open every page you cite. Each find becomes a row: a `comparison.csv` row for a layer, or a `gap` row in `architectures.csv`, `math.csv` or `requirements.csv` with the idea, where it comes from (link) and what it would add. Don't add a find we already have; say so in the PR instead, because that's evidence too.

Credit goes in the PR body and the row's evidence. The author's last turn on each round is a synthesis that credits every take (P35, P39).
