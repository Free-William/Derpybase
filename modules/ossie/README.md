# Apache Ossie: our semantic layer, in the open standard (draft)

**A blend module.** [Apache Ossie (incubating)](https://ossie.apache.org/), which was Open Semantic Interchange (OSI), is the vendor-neutral, Apache-2.0 format for semantic models: datasets, fields, metrics and relationships in YAML or JSON, with a slot (`nonportable_extensions`) for anything a vendor needs that the standard doesn't define. Spec 18.8 says other semantic models are emitters with a loss contract. This module is that emitter for Ossie, and it imports too. Nothing in our spec changed to fit Ossie: where Ossie has no slot, the item travels in our extension, or the receipt says it doesn't travel.

**Status:** DRAFT, proposed. Written and run by one Claude session on 2026-12-05 in a Claude Code cloud container, not the team's sandbox, and not yet reviewed. Checked against Apache Ossie `0.3.0.dev0` (apache/ossie main at `10eaa49`, 2026-12-04). 27 tests pass, and the tests catch 20 of 20 deliberate breaks (`mutate.py`; one was missed on the first run, and the test was tightened). The files are valid against Ossie's JSON schema (a vendored copy, [schema/README.md](schema/README.md)), and every expression parses in sqlglot. **Apache's own `validation/validate.py` hasn't been run on our output yet**: this session wasn't allowed to run downloaded code. That's the next check, and any box can do it (see below).

## What goes over

| Ours | In Ossie | Status |
|---|---|---|
| The tall table (S0) | Dataset `tall`: one row per approved fact, with `stmt_id`, entity, kind, attribute, value, validity span, origin, source and when it was learned | native |
| Attribute filtering on the tall table | Every measure is also a `FILTER (WHERE attr = … AND kind = …)` aggregate on `tall`. `fact_count` grouped by attr, origin or source draws the store itself | native |
| Other architectures (star, snowflake, time series) | Each witnessed surface the store generated from the tall table becomes a dataset: the star's fact and **dated** dimension (one row per entity and span, joined on the surrogate the star chose on the anchor date), the snowflake's undated kinds, the entity-month time series. Only surfaces whose witness passed for the current revision are used | native |
| Fields, measures, keys, joins | Fields, dataset metrics, primary keys, relationships with cardinality | native |
| Provenance | `origin` and `source` columns on `tall` | native |
| Audience (spec 20.7) | A field above the file's audience is absent, names, notes, values and pairings included | withheld |
| Proposed definitions | Not offered as fields; their rows ride in the extension | withheld |
| Holds | A `holds` dataset at the knowledge cutoff, plus a line in each held field's description. Ossie can't mark answers partial | fallback |
| Nested folders | `group_labels` are flat, so each display path goes as one label (`Claims/Claim type/Versions`). The extension keeps the path rows | fallback |
| Hierarchies, value meanings | In the description ("Rolls up to claim_form", "CAP = …") and the extension | fallback |
| Pairings | In `ai_context.instructions`. An Ossie consumer won't refuse them | fallback |
| Result states | `(conflict)`, `(held)`, `(not recorded)` arrive as NULL. The model's instructions say NULL isn't zero | fallback |
| Two clocks | Surfaces as of their build revision, and `tall` and `holds` at the cutoff. Another cutoff needs DERPYBase | fallback |
| Stitched ratios (PMPM) | Not offered: an Ossie metric across two datasets would join them first and count wrong (spec 18.14) | blocked |
| Key sets, query receipts | No Ossie form. The export receipt's digest rides in the extension | blocked |
| A dated kind with no witnessed star | Not a dataset of its own (one row per entity would collapse its spans). Its facts are still in `tall`. This is also what happens when a shape change retires the star | blocked |

**Everything, exactly.** Each Ossie object carries the rows it owns in a `DERPYBASE` extension, such as a field's definition, term, notes, folder paths, value pages and pairings. Whatever no object owns rides on the model, with a SHA-256 over all the rows. Importing a file we wrote gives back every row exactly, and the tests check this through the gate into a fresh store.

## The other direction

- **Edits come home as proposals (spec 21.10).** Change a display name, description or folder in another tool, and the import keeps the approved value and adds a proposal row beside it.
- **Tampering is refused.** If an extension's rows don't match their digest, the extension is ignored, and the file is read like any other Ossie model.
- **Any Ossie model becomes rows.** Datasets become kinds, fields and metrics become fields (`SUM` and `COUNT(DISTINCT)` map to our operators), and relationships become join edges. Anything the planner can't run is kept verbatim and named in the receipt: other dialects, `AVG`, window functions and composite keys. Another vendor's extensions are kept verbatim too.
- **Foreign models go back out the way they came in.** All six of Apache's semantic-model examples (TPC-DS, flights, people, SAP Business Partner, minimal, renamed fields) are imported through the gate, exported, and compared equal to the original, with DBT and SALESFORCE extensions included. A steward's later edit, such as a new label, goes out on top.
- **Nothing imported is approved.** The import policy auto-approves no origin. The receipt counts the rows the file says were approved, so a steward can approve them with one decision.

## Witness: the Ossie file answers like the planner

`witness(conn, doc, requests)` answers each request the way an Ossie consumer would: it reads the datasets, follows ManyToOne relationships and runs the metric SQL on SQLite. It then compares the answer with `plan()` on the same store. On the Heronwood demo, all 18 answerable questions match: claims by month and form, filtered sums, providers through the snowflake, plans through the dated star, and member months through the time series. The two that don't run are PMPM (blocked) and birth year for the internal audience (withheld), and the restricted file answers birth year. The tests also feed the witness a wrong join and a wrong count, and it catches both.

## Run it

```sh
python modules/ossie/ossie_bridge.py export-demo out.yaml      # Heronwood demo -> Ossie, plus out.receipt.md
python modules/ossie/ossie_bridge.py import some_model.yaml     # any Ossie model -> rows, prints the receipt
python modules/ossie/ossie_bridge.py roundtrip some_model.yaml back.yaml
python modules/ossie/test_ossie_bridge.py
python modules/ossie/mutate.py                                  # deliberate breaks the tests must catch
```

Standard library only. PyYAML is needed for YAML, though JSON always works. jsonschema and sqlglot are needed for the two format checks, and the tests skip them by name when those aren't installed.

**Next check, for any box:** clone apache/ossie, then run `uv run validation/validate.py out.yaml --report` on the demo export and on one round-tripped Apache example. Then try a converter from `apache/ossie-converters` (dbt first, since that's how we reach MetricFlow) on our export.
