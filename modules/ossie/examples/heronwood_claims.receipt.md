# Ossie export receipt

ossie_bridge v0.1 (draft), Apache Ossie 0.3.0.dev0.

Counts: blocked 3, fallback 8, native 33, withheld 1

| Item | Kind | Status | Detail |
|---|---|---|---|
| audience | audience | withheld | built for the internal audience: anything above it (fields, their dictionary entries, notes, values, pairings, join keys, and facts or holds on attributes it can't read) is absent from the file. A dataset's source table can hold columns this file doesn't name: the file isn't access control, so grant its consumer this audience in the database |
| tall | dataset | native | the tall table (S0) as an Ossie dataset; attribute filtering is native FILTER (WHERE ...) |
| hwclm | dataset | native | Entity kind hwclm, the fact table of the star generated from the tall table (witnessed, built at revision 4212). |
| member | dataset | native | Entity kind member, the dated dimension of the star generated from the tall table: one row per entity and validity span (witnessed, built at revision 4212). |
| practice | dataset | native | Entity kind practice, a snowflake table generated from the tall table (witnessed, built at revision 4212). |
| provider | dataset | native | Entity kind provider, a snowflake table generated from the tall table (witnessed, built at revision 4212). |
| adj_type | field | native | adj_type on hwclm |
| bill_kind | field | native | bill_kind on hwclm |
| claim_count | metric | native | COUNT(DISTINCT source.hw_claim_id) on hwclm |
| claim_form | field | native | claim_form on hwclm |
| claimant_count | metric | native | COUNT(DISTINCT source.member_key) on hwclm |
| member_month | dataset | native | Entity kind member_month, one row per member and calendar month it holds plan_code in, generated from validity spans in the tall table (witnessed, built at revision 4212). |
| coverage_month | field | native | month on member_month |
| encounter_flag | field | native | encounter_flag on hwclm |
| member_months | metric | native | COUNT(*) on member_month |
| paid_amount | metric | native | SUM(CAST(source.paid_delta AS DECIMAL)) on hwclm |
| paid_month | field | native | SUBSTRING(paid_date, 1, 7) on hwclm |
| plan_code | field | native | plan_code on member |
| pmpm | metric | blocked | a ratio of measures on different kinds (paid_amount\|member_months) is stitched on conformed dimensions, each part on its own surface (spec 18.14); an Ossie metric across datasets would join them first and count wrong, so it isn't offered; the definition travels in the model's extension |
| practice_key | field | native | practice_key on provider |
| practice_name | field | native | practice_name on practice |
| prior_version | field | native | prior_version on hwclm |
| provider_key | field | native | provider_key on hwclm |
| provider_kind | field | native | provider_kind on provider |
| provider_name | field | native | provider_name on provider |
| service_month | field | native | SUBSTRING(service_from, 1, 7) on hwclm |
| sex | field | native | sex on member |
| specialty | field | native | specialty on provider |
| zip3 | field | native | zip3 on member |
| edge:join-hwclm-member | relationship | native | hwclm.dim_sk -> member.dim_sk (ManyToOne) |
| edge:join-hwclm-prior | relationship | fallback | hwclm.prior_version -> hwclm.entity (ManyToOne): declared one-to-one, but 1 value of hwclm.prior_version repeats at this cutoff (the rows stay visible, and held where the kernel holds them); sent as ManyToOne |
| edge:join-hwclm-provider | relationship | native | hwclm.provider_key -> provider.entity (ManyToOne) |
| edge:join-provider-practice | relationship | native | provider.practice_key -> practice.entity (ManyToOne) |
| holds | dataset | fallback | 1 open hold(s) travel as a dataset and in each held field's description; an Ossie consumer won't mark its answers partial on its own |
| tall table | feature | native | dataset `tall`: one row per approved fact with kind, attribute, value, span, origin and source |
| attribute filtering | feature | native | every measure is also a FILTER (WHERE attr = ... AND kind = ...) aggregate on `tall` |
| nested folders | feature | fallback | Ossie group_labels are flat: each display path goes as one label, "Claims/Claim type/Versions"; the extension keeps the path rows |
| hierarchies | feature | fallback | hierarchy_parent goes in the description ("Rolls up to ...") and the extension; Ossie has no hierarchy |
| dimension values | feature | fallback | value meanings go in the description and the extension; Ossie has no value labels |
| pairings | feature | fallback | use-with and don't-use-with go in ai_context.instructions; an Ossie consumer won't refuse them |
| result states | feature | fallback | (conflict), (held), (none on anchor date) and (not recorded) arrive as NULL; the model's instructions say NULL is not zero |
| two clocks | feature | fallback | datasets are the surfaces at their build revision and `tall` and `holds` read at the knowledge cutoff; asking an Ossie consumer for another cutoff needs DERPYBase |
| query receipts | feature | blocked | an Ossie consumer writes no DERPYBase receipt; this export's receipt digest rides in the extension |
| key sets | feature | blocked | has(), lacks(), via() and not over the tall table have no Ossie form; run them in DERPYBase |
| provenance | feature | native | origin and source are columns of `tall`, so any Ossie tool can filter on them |
