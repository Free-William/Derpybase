# Blind judging sheet: task T11

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

We are adding a new hospital's monthly claims feed to our warehouse. Give a short numbered plan (at most 7 steps) from the first file to the first report.

## Answers

### T11-19fe84

````
1. Get one sample monthly file and the feed's column list from the hospital; the column meanings stay proposed until the team confirms them.
2. Add a context row for each renamed or new column, so the old meaning carries over.
3. Load the sample to a staging table and check row count, file count and totals against the hospital's control figures; stop at the first failed check.
4. Remove exact duplicate rows and apply the newest-version and cancelled-chain rules, logging each rule used.
5. Match each member to eligibility; hold unmatched rows in a list rather than dropping them.
6. Build the first report (monthly paid and PMPM) and reconcile it to the step 3 totals.
7. Add an alert for any future column-name change, then send the first report to the team for review.
````

### T11-02e505

````
1. Get the file spec and a sample file from the hospital: layout, column names and types, delivery schedule, and how they send corrections, voids and replacements (versions/chains).
2. Land each raw file unchanged in a staging area with its file name, arrival time and row count, so any load can be replayed or rolled back.
3. Map the hospital's columns to the warehouse claims model (members, dates, amounts, codes), including member ID crosswalks, and set an alert that fires if a column name or type changes.
4. Add load checks: required fields present, dates parse, amounts in cents, exact resends dropped, newest version per claim chain kept and cancelled chains zeroed; hold failing rows with a reason instead of dropping them.
5. Load a backfill of a few months and reconcile it with the hospital's own control totals (row counts and paid amounts per month).
6. Join to eligibility so claims only land in months the member was covered; review the held rows with the business owner before approving.
7. Build the first report (e.g. paid and PMPM by month), have the analyst and the hospital contact sign it off, then schedule the monthly load with monitoring.
````

### T11-334640

````
1. Agree the feed contract with the hospital: file format, columns and meaning, IDs, delivery schedule, how corrections/cancels are sent; get a sample file.
2. Land the first file as-is in a raw/staging area with load date and file name, never edited.
3. Profile and validate it: row counts, required fields, date ranges, amounts, duplicates, unknown codes; set up a column-name/schema change alert.
4. Map to the warehouse model: column mapping, code crosswalks, member ID matching (incl. MBI crosswalk), claim versions (newest version wins, cancels net out).
5. Load into the claims tables with checks: control totals vs the file, re-sends counted once, rows that fail held with a reason rather than dropped.
6. Reconcile with the hospital's own totals and a few hand-checked claims; get sign-off from the business owner.
7. Build the first report (e.g. paid and PMPM by month using eligibility member months), document it, and schedule the monthly load with monitoring.
````

### T11-d6a7f2

````
1. Get the feed spec and a sample file from the hospital; agree file name pattern, delivery schedule, layout, and a contact for questions.
2. Profile the sample: columns, types, key fields (claim/line IDs, member IDs, dates, amounts), nulls, and how versions, cancels and replacements are sent.
3. Map the columns to the warehouse model, including member ID crosswalk and code sets, and document the mapping as reviewed config.
4. Build the load into a raw/staging area with checks at the gate: expected columns (alert on renames), row counts, control totals, duplicates, and dates in range; hold failing rows with a reason.
5. Transform staged data into the warehouse: dedupe, keep the newest claim version, apply cancels, and tie claims to eligibility.
6. Reconcile a test month against the hospital's control totals and have a business owner sign off on the differences.
7. Schedule the monthly load with monitoring and alerts, then publish the first report with notes on known gaps.
````

### T11-5933b7

````
1. Get a sample file, the data dictionary and the hospital's control totals; confirm column names, IDs, code sets, date formats and whether amounts are dollars or cents.
2. Land the raw file unchanged in staging and log file name, row count, checksum and load date.
3. Map the hospital's columns to the warehouse model in a mapping table, so any renamed column is caught and flagged.
4. Validate: schema, required fields, duplicate lines, chain and version handling, and cancellations.
5. Load the valid rows to the warehouse with versioning and cancel rules applied; quarantine rejected rows with a reason.
6. Reconcile row counts and paid totals against the hospital's control totals, and get sign-off.
7. Build the first monthly report on the validated tables and check one figure by hand before release.
````

### T11-afc1a8

````
1. Get the new hospital's first monthly file and its data notes, and agree the column list with the hospital.
2. Check its column names against the warehouse feed definition; any new or renamed column gets a mapping row, held until the team approves it.
3. Load the file to a staging table and check the row count and total paid against the hospital's own control totals.
4. If a check fails, stop and name the check; fix it before loading more files.
5. Load the approved rows into the warehouse, tagged with the hospital as the source.
6. Run the existing claims report on the new rows and compare each total with the control totals.
7. Review the first report with the owner before it goes out, and set up the column-name alert.
````

### T11-b10890

````
1. Agree the basics with the hospital: file layout, delivery schedule, what each column means, how corrections and cancellations are sent, and who to call when something looks wrong.
2. Land the first file untouched in a raw area, and record what arrived (file name, date, row count, column names, totals).
3. Profile it: check column names and types, missing values, date ranges, duplicate rows, and that the paid total matches the hospital's own control total.
4. Map their columns and codes to our warehouse meanings, and write down each mapping and any open questions rather than guessing.
5. Load into staging with checks that hold rows instead of silently fixing them: repeated rows, new versions and cancellations of earlier claims, members we cannot match, and dates outside the month.
6. Have a person review the held rows and the reconciliation (rows in = rows loaded + rows held; paid in = paid loaded + paid held), then approve the load into the warehouse.
7. Build the first report from the approved data, compare its headline numbers with the hospital's figures, share it marked as a first run, and turn on alerts for late files, changed column names and totals that do not match.
````

### T11-56e6e8

````
1. Get the first file plus the hospital's file spec; profile it (columns, types, row counts, control totals) and note anything held (unknown codes, missing fields) instead of guessing.
2. Map their columns to our claims model, written as proposed mappings (e.g. their paid_amount -> our paid) and get them approved by the data owner.
3. Define the business rules with them: claim versions/replacements and cancels, how a resent row is detected, member ID matching (incl. ID crosswalks), and which date drives the month.
4. Land the raw file untouched in staging, then load to the warehouse with checks: row counts and paid totals reconcile to the file's control totals, required fields present, column names match the approved mapping (alert on any change).
5. Load to a test area and reconcile a sample of claims and one month's totals against the hospital's own report; fix and re-run until they match.
6. Schedule the monthly load with a rollback path, an owner, and alerts for failed checks, late files and schema changes.
7. Build the first report from the approved current-version view, have the business owner sign off on the numbers, and write down what was checked and what is still held.
````

### T11-60de9b

````
1. Get the hospital's file spec and a sample file, and agree on the delivery details: where files land, naming, schedule, and who to call when something breaks.
2. Land each file untouched in a raw area with its name, arrival time and row count, so any load can be re-run and traced back.
3. Profile the first file against the spec: column names and types, required fields, date and amount formats, IDs, and claim version/cancel codes.
4. Map the hospital's columns and codes to the warehouse model (members, claims, versions, cancellations), and match its member IDs to yours, including ID crosswalks.
5. Build the load with checks that hold bad rows aside with a reason: unexpected or renamed columns, exact repeats, unknown members, claims outside eligibility, and amounts that don't reconcile.
6. Reconcile the first loaded month against the hospital's control totals (row counts, paid amounts) and a few hand-checked claims, then get sign-off from the business owner.
7. Build the first report on the reconciled tables (for example paid and PMPM by month), schedule the monthly load, and add alerts for late files and column changes.
````

### T11-0fd343

````
1. Get the spec and a sample file: the layout, column names and meanings, file naming, delivery schedule, and a contact at the hospital. Agree what a correction or cancel looks like.
2. Profile the first file: row counts, data types, nulls, date ranges, duplicate keys and code values. Write down every surprise as a question, not a guess.
3. Map the columns to the warehouse model: member and provider IDs (including any ID crosswalk), claim chains and versions, paid amounts and dates. Mark each mapping proposed until the business owner approves it.
4. Build the load with checks: land the raw file unchanged, validate the schema (alert on renamed, added or missing columns), dedupe exact resends, keep the newest version of each chain, and hold failing rows with a reason instead of dropping them.
5. Reconcile: compare row counts and total paid against the hospital's control totals, and spot-check a few claims end to end.
6. Run it in parallel for one or two monthly cycles in staging, and fix what breaks. Then schedule it with monitoring and a rollback step.
7. Build the first report on the approved model, label the data as of the load date, and have the owner sign off before it goes out.
````

### T11-1c6fd2

````
1. Get the first file, the hospital's data dictionary and control totals; agree on the layout, the delivery schedule and a contact for questions.
2. Store each file untouched in a raw area, logging its name, arrival time and row count so any load can be re-run.
3. Map their columns to our claims model (IDs, dates, amounts, versions and cancels) and keep the mapping as reviewable config, not code.
4. Add checks at the gate: expected columns and types (alert on renamed columns), row counts, totals, duplicates and unknown members. Hold failing rows with a reason instead of loading them.
5. Load to staging: keep the newest version of each claim chain, drop cancelled chains, map member IDs through the crosswalk and join to eligibility.
6. Reconcile the first month against the hospital's control totals and a hand-checked sample, and get sign-off.
7. Promote to the warehouse, publish the first report with notes on known gaps, and schedule the monthly load with alerts.
````

### T11-ba977d

````
1. Get the first monthly file and its data dictionary from the hospital; confirm the columns, keys and date formats.
2. Propose a column mapping to our warehouse fields and get it approved before loading.
3. Load the file to a staging table; stop and alert if any column name is new or renamed.
4. Check row counts and paid totals against the hospital's control totals, and remove exact duplicate rows.
5. Apply the version rules: newest version per chain, and a chain whose newest version is cancelled counts nothing.
6. Match members and check eligibility; hold unmatched rows with a reason.
7. Build the first report, with each number traceable to the file and a list of what was held.
````

### T11-db4831

````
1. Agree the feed with the hospital: file layout, column meanings, delivery day, how corrections and cancellations are sent, and a named contact; get one sample file.
2. Land the first file untouched in a raw area with its receipt date and a checksum, so every later step can be re-run from the original.
3. Profile it: row counts, column names and types, date and amount ranges, empty fields, and rows sent twice; compare against the agreed layout.
4. Map its columns and codes to the warehouse's meanings (member identity, service dates, paid amount, claim versions), and write the mapping down as data, not buried in code.
5. Load through a gate into staging: rows that fail a check are held with a reason rather than dropped or guessed; keep only the newest version of each claim and count resends once.
6. Reconcile with the hospital: row counts and paid totals by month against their control totals, plus a spot check of a few claims end to end; fix the mapping and re-run until it ties.
7. Publish to the reporting tables, build the first report with its caveats stated, have a person sign off, then schedule the monthly run with alerts for late files, changed column names and totals that move.
````

### T11-7016cd

````
1. Get one sample monthly file from the hospital and check its column names, code formats and date formats against the feed spec.
2. Add a mapping row for any renamed or new column, plus a check that alerts when the column set changes.
3. Land the raw files unchanged in staging, one folder per month, with a load log.
4. Check row counts and paid totals per file against the hospital's control totals.
5. Map the hospital's member, provider and plan codes to warehouse keys, and hold unmapped rows.
6. Load the tables for the first month and confirm they reconcile to the controls.
7. Build the first report from those tables and compare it with the hospital's own figures.
````

### T11-9d2890

````
1. Get the file spec and a sample file from the hospital: columns, types, delimiter, file naming, delivery schedule, and how they send adjustments and cancellations.
2. Land the raw files unchanged in a staging area with load date and file name, and keep every original.
3. Map their columns to the warehouse claim model (member ID crosswalk, codes, dates, paid amounts, claim chain and version fields), and document the mapping.
4. Add validation at the gate: schema and column-name checks, row counts, control totals, duplicate and version handling, and unknown-member checks. Hold bad rows with a reason instead of dropping them.
5. Load the first month into a test environment and reconcile it against the hospital's control totals and a hand-checked sample.
6. Schedule the monthly load with alerts for late files, schema changes and failed checks, and write a short runbook.
7. Build the first report (e.g. paid and PMPM by month) on the clean tables, review it with the business owner, and sign off before it goes live.
````

### T11-93fb6c

````
1. Read a sample file and the feed spec from the hospital; check column names and types against the spec, and list any mismatch.
2. Write the column mapping as a context row, marked proposed until the data owner approves it.
3. Land the raw files in a staging table unchanged; check the file count and row count against the sender's control totals.
4. Apply the mapping and load to the warehouse; check for rejected rows and stop at the first failed check.
5. Add an alert for any future change in a column name, which the team has asked for.
6. Reconcile one month's paid total and member count against the hospital's own report.
7. Build the first report from the reconciled data, and check its totals against the reconciliation before it goes out.
````

### T11-149e85

````
1. Get a sample file, the data dictionary and the delivery schedule from the hospital, and confirm the file format and naming.
2. Land the raw files unchanged in a staging area, one folder per file, recording the file name and load date.
3. Check each file's header against the expected column list and alert on any new or renamed column; map new names through a documented context row.
4. Validate contents (row counts, required fields, duplicate line IDs, date and amount checks) and hold failing files instead of loading them.
5. Map the hospital's codes and member IDs to the warehouse's standard keys and load to the claims table in a versioned, re-runnable way.
6. Reconcile totals against the hospital's control totals and a test run, and sign off with the hospital and the team.
7. Build the first monthly report from the loaded data and compare it with expected figures before release.
````

### T11-191bdb

````
1. Get the first monthly file from the hospital and list its column names against the feed spec; hold any name that does not match.
2. Write the column mapping as proposed, and have the data owner approve it.
3. Load the file to a staging table and check the row count and paid total against the hospital's own control total.
4. Apply the agreed rules for versions, cancellations and duplicate rows, and check that a duplicate counts once.
5. Add an alert that fires when a column name changes, so a renamed column stops the load.
6. Build the first report from the warehouse table and check its totals tie back to the staged load.
7. Show the report with its checks and open items; publish once the mapping is approved.
````

### T11-0267dc

````
1. Get the hospital's first monthly file, a sample, and its data dictionary, and agree on what one row means.
2. Land the raw file unchanged in staging, with its name, date received and row count.
3. Map its columns to the warehouse model in a mapping table, and set an alert for any column name change.
4. Check for duplicates, resent rows and replaced or cancelled claims (version chains), and write down the rule for each.
5. Load to the warehouse and reconcile row counts and paid totals against the hospital's own control totals.
6. Join to eligibility and roster, confirm member IDs match, and count only covered member months.
7. Build the first report, check one month by hand, and get sign-off before it is shared.
````

### T11-00966d

````
1. Get the feed spec and a sample file from the hospital. Agree on layout, column names and types, delivery schedule, and how they send corrections, cancels and replacements.
2. Land the first file untouched in a raw/staging area and profile it: row counts, nulls, keys, date ranges, totals. Compare against the hospital's control totals.
3. Map their columns and codes to our warehouse model in mapping rows (claim/version keys, member IDs, provider, dates, paid). Keep the mappings proposed until the data owner signs off.
4. Build the load with gates: schema/column-name checks (alert on any rename), duplicate detection, newest-version and cancel logic, and member ID crosswalk to eligibility. Rows that fail are held with a reason, not dropped.
5. Test on the sample month: reconcile loaded totals and counts back to the file and to the hospital's own totals, and fix the mismatches.
6. Schedule the monthly load with monitoring and alerts (late file, schema change, volume or total swings), plus a rollback/re-run procedure.
7. Publish the first report (e.g. paid and PMPM by month). Have the business owner review it against a known figure before it goes wider.
````

### T11-bcacc2

````
1. Agree the feed contract with the hospital: file layout, column names and meanings, delivery schedule, a sample file, and who to call when it breaks.
2. Land the first file untouched in a raw/staging area, and profile it: row counts, column types, blanks, date ranges, key duplicates.
3. Map each column to your warehouse's meanings (e.g. paid_amt -> paid) and write the rules as reviewable rows; keep unmapped columns held, not guessed.
4. Build the load with checks that stop or hold on failure: schema/column-name change, row-count swing, duplicate lines, claim versions (keep newest, honour cancels), members without eligibility.
5. Load into a test schema and reconcile against the hospital's own control totals (claim count, total paid by month); have a person sign off on the differences.
6. Promote to production on the monthly schedule with alerts (including column-name changes) and a rollback step.
7. Build the first report from the approved tables, show where each number comes from, and review it with its users before it goes out.
````

### T11-cd3bbd

````
1. Get the hospital's file spec and a sample file, and agree on the delivery details (format, schedule, file naming, contact) plus a data-use agreement.
2. Profile the first file: row counts, columns, types, nulls, date ranges, key uniqueness, and claim versioning (originals, cancels, replacements).
3. Map the hospital's columns and codes to the warehouse model, including member IDs (crosswalk to existing members), and document the mapping.
4. Build the load into a staging area with validation gates: schema/column-name checks that alert on any change, row-count and control-total reconciliation, and duplicate detection. Bad rows are held, not dropped.
5. Load the first file to production tables, applying newest-version and cancel logic, and reconcile totals against the hospital's own control report.
6. Schedule the monthly run with monitoring, alerts and a rollback/re-run procedure.
7. Build the first report, have a business owner sign off on the numbers, then publish it.
````

### T11-871089

````
1. Agree the feed contract with the hospital: file format, column names and meanings, the claim ID/version/cancel rules, the member ID, delivery schedule, and a named contact.
2. Land the first file untouched in a raw/staging area, with a load log (file name, row count, checksum, received date).
3. Profile it and gate it: check columns against the contract, types, nulls, duplicates and date ranges. Hold anything that doesn't fit, with a reason; don't drop it silently.
4. Map it to the warehouse model: column mappings, member ID crosswalk, and claim versioning (newest version, cancels, resends counted once). Mark the mappings as proposed until the business owner approves them.
5. Load to a test schema and reconcile: row counts and paid totals against the hospital's control totals, and member months against eligibility.
6. Automate the monthly load, with alerts for schema/column-name changes, row-count swings and failed checks, plus a rollback path.
7. Build the first report (e.g. paid and PMPM by month), have the owner sign off on the numbers against the reconciliation, then publish it.
````

### T11-a6f7d5

````
1. Get sample files, a column dictionary, and the feed's keys and control totals from the hospital.
2. Land the raw files unchanged in staging, logging file name, arrival time, and row counts.
3. Map the hospital's columns to our standard names in a versioned mapping, and alert when a column name changes.
4. Validate types, required keys, duplicates, and version/cancellation rules; hold bad rows with a reason instead of dropping them.
5. Load into the warehouse with the same rules used for existing feeds, and reconcile row counts and dollars to the control totals.
6. Build the first report on the loaded data and check its numbers against the reconciled totals.
7. Review the first run and its holds with the team before the report goes out.
````

### T11-60c7fa

````
1. Get the hospital's file spec and a sample file. Agree on the delivery schedule, file naming and contacts, and write down each column's meaning and type.
2. Land the first file as it arrives, in a raw area, and keep it unchanged. Record the file name, row count and a checksum.
3. Map its columns to the warehouse's claim model: member ID crosswalk, dates, paid amounts, claim versions and cancels. Treat each mapping as proposed until the data owner approves it.
4. Add load checks: expected columns and names (alert on any rename), row counts against the control totals, no duplicate resent rows, valid member IDs and dates. A file that fails is held, not loaded.
5. Load into staging and reconcile. Paid totals by month should match the hospital's control report, members should match eligibility, and newest-version logic should give the right net paid.
6. Promote to the warehouse tables, and schedule the monthly load with alerts on failed checks.
7. Build the first report, such as paid and PMPM by month, and have the business owner sign off on the numbers against the hospital's own figures before anyone else sees it.
````

### T11-4c7c72

````
1. Get one sample file from the hospital and list its column names, date formats and row count (read only).
2. Write a column map from each name to the warehouse field, marked proposed until the data owner approves it.
3. Load the sample into a staging table and check its row count and total against the file's control totals.
4. Check for repeat rows, versions and cancellations, and write down the rule for each.
5. Check each row's dates and member against eligibility, and hold any row that fails, with the reason.
6. Write the first report as a query, run it on staging, and compare its totals with the control totals.
7. Publish the first report once the mapping is approved, and add a column-name alert before the next monthly file.
````

### T11-730433

````
1. Get the file spec and one sample file from the hospital: layout, column names and meanings, file naming, delivery schedule, and how corrections and cancels are sent (versions or chains).
2. Land the raw files untouched in a staging area, recording the file name, received date and row counts.
3. Map each column to our warehouse meanings (e.g., paid_amt to paid, member ID to our member key via the MBI crosswalk) as proposed mappings, and get the data owner to approve them.
4. Add load checks that stop or hold bad files: expected columns present (alert on any rename), types and dates parse, control totals match, no exact repeat rows, members found in eligibility.
5. Apply claim logic: keep only the newest version per chain, zero out cancelled chains, collapse rows sent twice, and assign service months.
6. Reconcile a first month against the hospital's own totals and a hand-checked sample, and write down any differences.
7. Publish to the reporting tables and build the first report (e.g., paid and PMPM by month), noting its data-as-of date and any held rows.
````

### T11-bdac52

````
1. Get the feed spec and a sample file from the hospital: layout, column names and types, code sets, delivery schedule, and the contact for questions.
2. Land the raw files unchanged in a staging area, with a load log (file name, received time, row count, checksum) so any load can be re-run.
3. Map their columns and codes to the warehouse model (member IDs and crosswalks, claim and version/cancel fields, paid amounts, dates), and write the mappings down as context rows.
4. Add gate checks before loading: schema/column-name drift alerts, required fields, row counts against the control totals, duplicate and cancel/replacement handling, and eligibility matches.
5. Load the history or first month into the warehouse tables, holding rows that fail the checks with a reason instead of dropping them.
6. Reconcile with the hospital: compare claim counts and paid totals by month against their control report, and resolve the differences.
7. Build and review the first report (for example paid, PMPM and member months), get sign-off, then schedule the monthly load with alerts.
````

### T11-d9ca6d

````
1. Get a sample file and the feed's column list and delivery schedule from the hospital.
2. Land the raw file unchanged in staging, logging its name, date and row count.
3. Add a schema check against the expected column names and types, and alert on any new or renamed column.
4. Map the hospital's columns to the warehouse model, with a context row for any renamed field.
5. Load to staging and reconcile row counts, totals and duplicate lines against the hospital's control totals.
6. Apply the business rules (newest version, cancellations, duplicate lines, eligibility) and build the agreed measures.
7. Build the first report, check it against a known sample with the team, then publish.
````

### T11-6a981f

````
1. Get one sample file from the new hospital and record its columns, row count, and date format.
2. Propose a mapping from each source column to the warehouse field; the data owner approves it before use.
3. Load the sample into a staging table and check for duplicate lines, unknown codes and totals; hold any failing row with a reason.
4. Add a column-name check so a renamed column stops the load and raises an alert, as the claims incident showed is needed.
5. Run a full monthly file through staging and compare its totals with the hospital's own control figures.
6. Once the mapping and checks are approved, promote the loads to the warehouse.
7. Build the first monthly report from the approved tables, check its totals against step 5, and send it with its source and check notes.
````

### T11-ff5352

````
1. Get a sample file, the field list and the delivery schedule from the hospital, and agree the keys (person, visit) and how resent or corrected files arrive.
2. Land each file unchanged in staging with its file name and load date, and check its column names against the expected list; alert on any change.
3. Map the columns to the warehouse model, agreeing the definitions of intake, earlier leg and return date with the hospital.
4. Check each load: row counts, duplicate rows from resends, date ranges, and totals against the hospital's own summary.
5. Load into the model, keeping only the newest version of each claim chain and marking cancelled chains.
6. Build the first report on the agreed measures and reconcile it to a sample of source rows.
7. Review it with the team and the hospital contact, then schedule the monthly load with alerts.
````

### T11-853f23

````
1. Get one sample monthly file from the new hospital and its column list; read the header and the row count.
2. Record the column names and types, and add a check that fails the load when a column is renamed, added or missing.
3. Write a crosswalk from each hospital field to the warehouse meaning; hold every mapping as proposed until the data owner approves it.
4. Load the file into a staging table, not production; check the row count and the sum of paid against the file's own totals.
5. Apply the rules: repeats count once, the newest version of each chain counts, and cancelled chains count nothing; note each rule in the log.
6. Build the first report with one total that reconciles to the source file total, and have the data owner sign off the numbers.
7. Schedule the monthly load with an alert on any failed check or column change, then publish the first report.
````

### T11-1dbf93

````
1. Get a sample monthly file from the hospital and confirm its columns, encoding and layout with their contact.
2. Land the raw file unchanged, recording the file name, arrival date and row count.
3. Map the hospital's columns to the warehouse claim fields, with a context row for each renamed column, and fail the load on any new or missing column name.
4. Load into a staging table and run the shared checks: repeated lines, newest chain version, cancelled chains, member IDs against eligibility.
5. Reconcile totals against the control totals in the file or cover note; hold the batch if they differ.
6. Promote the staged rows to the warehouse tables and rerun the existing monthly reports against them.
7. Publish the first report with a reconciliation note, and get it signed off before it goes out.
````
