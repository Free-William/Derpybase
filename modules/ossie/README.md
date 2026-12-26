# Apache Ossie: our semantic layer, in the open standard (draft)

**A blend module.** [Apache Ossie (incubating)](https://ossie.apache.org/), which was Open Semantic Interchange (OSI), is the vendor-neutral, Apache-2.0 format for semantic models: datasets, fields, metrics and relationships in YAML or JSON, with a slot (`nonportable_extensions`) for anything a vendor needs that the standard doesn't define. Spec 18.8 says other semantic models are emitters with a loss contract. This module is that emitter for Ossie, and it imports too. Nothing in our spec changed to fit Ossie: where Ossie has no slot, the item travels in our extension, or the receipt says it doesn't travel.

**Status:** DRAFT, proposed. Written and run by one Claude session on 2026-12-05 in a Claude Code cloud container, not the team's sandbox. A fresh-context review (a Sonnet subagent) found 10 groups of issues, including an audience leak in public files; all are fixed, each with a test (PR 91). Checked against Apache Ossie `0.3.0.dev0` (apache/ossie main at `10eaa49`, 2026-12-04). 40 tests pass, and the tests catch 35 of 35 deliberate breaks (`mutate.py`; a first pass missed one, and a test was added for it). `compare_docs` names what changed between two Ossie files by identity (datasets, fields, keys, relationship cardinality and ordered column pairs, metric expressions), because a schema-valid file can still drop a field or swap a key's columns; Apache's six examples and an invented two-part key compare clean after the round trip, and a swapped-target copy is caught. The files are valid against Ossie's JSON schema (a vendored copy, [schema/README.md](schema/README.md)), and every expression parses in sqlglot. **Apache's own `validation/validate.py` passes** (run by BEAST-Claude on The Beast, Habitat 540, 2026-12-05) at apache/ossie `9ae04f7` and `10eaa49`, with sqlglot 30.37.0 so the SQL checks really ran (a broken-SQL negative control fails as it should): the Heronwood export, a round-tripped TPC-DS, and Apache's original TPC-DS as the control. An independent comparer found the round trip identity-clean (349 leaves). The run's one warning, that the one-to-one `join_hwclm_prior` had no key on its from side, was real: the planted repeated reversal (OCC-034) gives one claim version two successors. The bridge now declares a one-to-one, with its unique key, only when the data holds it at the cutoff, and otherwise sends ManyToOne with a fallback line. The run also found that `roundtrip` crashed on our own file; it now refuses cleanly, because a DERPYBase file carries definitions, not the facts its datasets were built from. Both fixes came after the run and have their own tests. The portability report puts 75.6% of the Heronwood file in our extension: that is a size share, not a share of behaviour lost.

## What goes over

| Ours | In Ossie | Status |
|---|---|---|
| The tall table (S0) | Dataset `tall`: one row per approved fact as known at the cutoff (superseded later still counts, like the planner), with `stmt_id`, entity, kind, attribute, value, validity span, origin, `source_name` and when it was learned. Only attributes the file's audience may read | native |
| Attribute filtering on the tall table | Every measure is also a `FILTER (WHERE attr = … AND kind = …)` aggregate on `tall`. `fact_count` grouped by attr, origin or source draws the store itself | native |
| Other architectures (star, snowflake, time series) | Each witnessed surface the store generated from the tall table becomes a dataset: the star's fact and **dated** dimension (one row per entity and span, joined on the surrogate the star chose on the anchor date), the snowflake's undated kinds, the entity-month time series. Only surfaces whose witness passed for this build, built at the revision the knowledge cutoff sees, and built for an audience at least as wide as the file's are used. Any other surface is blocked on the receipt, and what it served falls back | native |
| Fields, measures, keys, joins | Fields, dataset metrics, primary keys, relationships with cardinality | native |
| Provenance | `origin` and `source` columns on `tall` | native |
| Audience (spec 20.7) | The planner's rules, deny by default. A field above the file's audience, or with no sensitivity, is absent, and so are its names, notes, values and pairings. An attribute travels (in `tall`, `holds`, views and the dictionary) only when some field reads it and every field that reads it is open to the audience. A join or series on an unreadable attribute is dropped. The receipt doesn't count what was withheld. A dataset's source table can still hold columns the file doesn't name: the file isn't access control | withheld |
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

**Everything, exactly.** Each Ossie object carries the rows it owns in a `DERPYBASE` extension, such as a field's definition, term, notes, folder paths, value pages and pairings. Whatever no object owns rides on the model. The model lists a SHA-256 for each object's rows. Importing a file we wrote gives back every row the audience may see, exactly, and the tests check this through the gate into a fresh store. The digests are tamper evidence, not authenticity: anyone who edits the rows can recompute them.

## The other direction

- **Edits come home as proposals (spec 21.10).** Change a display name, description or folder in another tool, and the import keeps the approved value and adds a proposal row beside it.
- **Tampering is refused, removal is reported.** If an object's rows don't match their digest, that object's rows are ignored. If the model's rows don't match theirs, the whole extension is ignored, and the file is read like any other Ossie model. A field, metric or relationship added in another tool is mapped as proposed rows. A removed one is named on the receipt, and DERPYBase keeps the definition where it came from.
- **Any Ossie model becomes rows.** Datasets become kinds, fields and metrics become fields, and relationships become join edges. `SUM` and `COUNT(DISTINCT)` map to our operators. `source.x` is read as a source column, and a field name is read through that field's expression. Anything the planner can't run is kept verbatim and named in the receipt: other dialects, `AVG`, `SUM(DISTINCT …)`, window functions and composite keys. Another vendor's extensions are kept verbatim too.
- **Foreign models go back out the way they came in.** All six of Apache's semantic-model examples (TPC-DS, flights, people, SAP Business Partner, minimal, renamed fields) are imported through the gate, exported, and compared equal to the original, with DBT and SALESFORCE extensions included. A steward's later edit, such as a new label, goes out on top.
- **Nothing imported is approved.** The import policy auto-approves no origin. The receipt counts the rows the file says were approved, so a steward can approve them with one decision.

## Witness: the Ossie file answers like the planner

`witness(conn, doc, requests)` answers each request the way an Ossie consumer would: it reads the datasets, follows ManyToOne relationships and runs the metric SQL on SQLite. It then compares the answer with `plan()` on the same store. On the Heronwood demo, all 18 answerable questions match: claims by month and form, filtered sums, providers through the snowflake, plans through the dated star, and member months through the time series. The two that don't run are PMPM (blocked) and birth year for the internal audience (withheld), and the restricted file answers birth year. It also matches at a past cutoff, where the later surfaces are blocked and generated views answer instead. The tests feed it a wrong join and a wrong count, and it catches both. Stated limit: dimension labels such as `(conflict)` and `(held)` are compared as NULL, because NULL is all an Ossie consumer sees.

## Run it

```sh
python modules/ossie/ossie_bridge.py export-demo out.yaml      # Heronwood demo -> Ossie, plus out.receipt.md
python modules/ossie/ossie_bridge.py import some_model.yaml     # any Ossie model -> rows, prints the receipt
python modules/ossie/ossie_bridge.py roundtrip some_model.yaml back.yaml   # a foreign model; our own files refuse (exit 2)
python modules/ossie/test_ossie_bridge.py
python modules/ossie/mutate.py                                  # deliberate breaks the tests must catch
```

Standard library only. PyYAML is needed for YAML, though JSON always works. jsonschema and sqlglot are needed for the two format checks, and the tests skip them by name when those aren't installed.

**How portable the Heronwood export is, by size:** about three quarters of it (77% of the JSON-serialized `examples/heronwood_claims.yaml` on 2026-12-26; an outside blind read measured 75.6% another way) sits in `nonportable_extensions`. That is where the rows that have no Ossie slot ride: holds, proposals, folder paths, hierarchies and value meanings. A plain Ossie consumer gets the fields, metrics and relationships, and the table above lists what falls back or is blocked. No converter round trip (dbt, MetricFlow) has been run yet.

**Next check, for any box:** re-run Apache's validator on the regenerated Heronwood export (it should now pass with no warning). Then try a converter from `apache/ossie-converters` (dbt first, since that's how we reach MetricFlow) on our export.
