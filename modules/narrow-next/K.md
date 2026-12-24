# Lane K intent

After narrowing, offer views fitted to the selected keys and a layer for follow-up questions.
Save a proposed snapshot with provenance. Compare distinct members and their claims against all members.
Keep the proposal separate from approved rows. Exercise Q1c only on a disposable synthetic copy.
Compare against raw Cedar Valley data and try to ask for an excluded field.

## Reproduce

Run from the repository root with a new scratch directory in place of TABLES.

    python data/examples/cedar-valley/build.py --out TABLES
    python modules/narrow-next/check.py
    python modules/narrow-next/witness.py TABLES

The witness builds a disposable in-memory layer. A second argument can point to a matching Cedar layer SQLite snapshot, copied read-only to memory. The independent reader accepts .csv.gz files or compresses the generator's plain CSVs in memory. It derives cohorts from covered months, eligibility episodes and the condition dictionary and joins claims to eligibility by month. It checks the resulting numbers against each profile and never reads a star to make its reference. The planner comparison asks all kept measures together, overall and by each kept dimension, with a further member filter on the grouped questions. It also attempts an unpublished diagnosis.

## Using the draft

Call save_flag(conn, "member", expr, label, made_by, from_view) or supply keys= with fully qualified identities instead of an expression. The flag id indexes nn_flags and nn_keys. Duplicate marks count once. Only internal-audience approved data is used. The caller owns the connection and any additional row-level entitlements. Treat the draft tables as internal. The first recipe profiles member flags against the Cedar Valley claim star. Other declared kinds can be saved but require their own recipe before profiling.

Pass the id to profile(conn, flag), then pass those rows to picks(profile) and make_mart(conn, flag, profile). A profile stores its parameterized source query, bound by the flag id, along with the statistic and rule inputs. Every pick refers to the producing profile row. Activity shares use claim lines with a matched dated member segment. Coverage counts nonblank lines, and small-cell support counts distinct members. The time window uses the whole population's calendar. Rows in cedar.csv declare the candidate fields, and limits.csv supplies numeric thresholds for the signal descriptions. M9 records why a readable candidate with no keep rule fell out. Restricted candidates leave anonymous notes. Only the recipe's candidates are considered.

nn_marts and nn_notes are proposals. The kernel never sees an approved mart from this API. For expression flags the scope is the text Q1c evaluates. A marks-only proposal carries its flag id as a reference (`flag:<id>`). Call `flag_rows(conn, flag, sensitivity=...)` to emit the DERPYBase store rows (`flag_kind`, `flag_label`, `flag_sensitivity`, `flag_keys`, `flag_revision`, `flag_from_view`, `flag_made_by`, optional `flag_fields`) that bind the marks-only key list once admitted and approved through the kernel gate (`sl.admit_rows` + `k.approve`). Unapproved, restricted, mixed-kind or unresolved references fail closed in `sl.keyset()` and Q1c/Q5b. A changed store revision fails closed against `flag_revision` and requires a fresh flag, while historical `known_at` replay at the bound revision stays reproducible. The witness exercises both expression marts and marks-only governed key-list marts on its disposable synthetic copy.
