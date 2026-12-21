# Blind judging sheet: task T11

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

We are adding a new hospital's monthly claims feed to our warehouse. Give a short numbered plan (at most 7 steps) from the first file to the first report.

## Answers

### T11-1b6731

````
1. Receive the first file securely, preserve the original and record its checksum, row count and source totals.
2. Compare the file with the hospital’s specification. Check column names, types, dates, missing values and repeated rows.
3. Draft mappings for member IDs, claim lines, versions, cancellations and amounts. Agree on the report definition and get approval before loading.
4. Stage the approved transformations with source references. Hold unmatched or invalid rows with reasons.
5. Reconcile counts and dollars against hospital totals, explaining every adjustment and hold. Stop on unexplained differences.
6. Load the approved batch into the warehouse and verify that replaying it leaves totals unchanged.
7. Trace sample report figures back to claims, obtain sign-off and publish the first report with any exclusions. Set alerts for future file changes.
````

### T11-ca8281

````
1. Receive the file securely, preserve the original and record its checksum, reporting month and hospital control totals.
2. Profile headers, types, missing values and duplicate keys. Confirm what each row represents with the hospital.
3. Map fields, identifiers and codes to warehouse definitions. Agree on rules for revisions, cancellations and late files.
4. Stage a trial import, hold invalid rows with reasons and reconcile counts and payments to the hospital totals.
5. Review exceptions and obtain approval for the mapping and load.
6. Load the approved rows, verify that a rerun adds no duplicates and set alerts for missing files or changed columns.
7. Reconcile the first report to the approved totals, document exclusions and get the report owner’s sign-off before release.
````

### T11-c8b85d

````
1. Receive the first file securely, verify its source and totals, and save an unchanged copy with the receipt date.
2. Inspect the headers, data types, missing values and sample rows to learn what each row represents.
3. Agree with the hospital on field mappings, member and claim identifiers, corrections, cancellations and report definitions.
4. Test the mapping in staging, isolate invalid rows with reasons and flag unexpected column changes.
5. Reconcile counts and paid amounts against the hospital’s totals, explain differences and rerun the file to check for double counting.
6. Get approval, load the validated rows into the warehouse and schedule monthly checks.
7. Build the first report, trace sample figures back to the file and review the totals with the report owner before release.
````

### T11-7b73b1

````
1. Save the hospital’s first file unchanged in restricted storage. Record the hospital, reporting month, file ID and control totals.
2. Check column names, data types, required values, row count and paid total against the hospital’s specifications. Hold mismatches for review.
3. Map the hospital’s member IDs, claim lines, dates, amounts and status codes to warehouse fields. Confirm the mappings and correction rules with the hospital.
4. Load a staging table, trace each row to its source and flag unmatched members or conflicting claim versions.
5. Apply the agreed rules for resends, replacements and cancellations. Reload the same file to verify that counts and amounts stay the same.
6. Reconcile staged and final counts and dollars to the hospital’s totals, accounting for every adjustment and held row. Resolve unexplained differences before publishing.
7. Load the approved rows into the warehouse, run the first monthly report and check sample claims and totals with the report owner before release.
````

### T11-dab98c

````
1. Receive the first file securely, preserve an unchanged copy and record its checksum, month and hospital control totals.
2. Profile columns, data types, missing values, identifiers and repeated rows. Confirm what each row represents with the hospital.
3. Draft field mappings and rules for identity, dates, corrections, cancellations and report measures. Get the data owner’s approval.
4. Stage the file, quarantine exceptions with reasons and alert on unexpected column changes.
5. Reconcile counts and paid amounts against the hospital’s totals, explain differences and test that replaying the file adds no duplicates.
6. After sign-off, load approved rows with source references and version history. Verify warehouse totals against staging.
7. Build the first report, trace sample figures back to source claims and obtain owner approval before release.
````

### T11-d321c8

````
1. Receive the first file securely, preserve the original and record its checksum, row count and hospital control totals.
2. Profile the columns and values, then confirm field meanings, identifiers, corrections and cancellations with the hospital.
3. Draft the warehouse mapping and validation rules, including alerts for renamed or missing columns.
4. Test the mapping in staging, hold invalid rows with reasons and check that replaying the file creates no duplicates.
5. Reconcile counts and payments to the hospital totals, explain differences and obtain approval to load.
6. Load the approved rows with source and batch identifiers, then verify warehouse totals.
7. Build the first monthly report, trace sample claims to the file and review the figures with the hospital before release.
````

### T11-6a5354

````
1. Save the first file unchanged in restricted storage and record the hospital, reporting month, file ID and expected totals.
2. Check the headers, data types, required fields and row count. Hold unexpected changes for review.
3. Map hospital fields and codes to warehouse definitions. Confirm what each row represents and how to identify members, repeat submissions, corrections and cancellations.
4. Load a staging table, validate the mappings on sample claims and isolate rows that fail checks.
5. Apply the agreed rules and reconcile claim counts and paid totals to the hospital's figures. Resolve or document every difference.
6. Load the verified data into the warehouse and rerun the same file to confirm it adds no duplicates.
7. Build the first report, trace sample figures back to the file and get the hospital's sign-off before release.
````

### T11-0bf4d3

````
1. Receive the first file securely and confirm its reporting month, layout, row count and paid total with the hospital.
2. Save the original with a batch ID and load a copy into a staging table.
3. Check column names, data types, required IDs and dates. Set aside invalid rows and resolve discrepancies with the hospital.
4. Map fields and codes to the warehouse. Confirm how to identify claim lines, resends, replacements and cancellations.
5. Load a test batch twice and verify that the second run leaves counts and dollars unchanged.
6. Reconcile raw and final counts and paid totals, accounting for every exclusion or adjustment. Load the approved batch into production.
7. Build the first report, trace sample totals back to the file and get the report owner’s approval before publishing. Schedule monthly checks and alerts.
````

### T11-ef1139

````
1. Receive the first file securely, preserve the original, and record its reporting period, row count, and source payment totals.
2. Profile the columns, formats, missing values, identifiers, duplicates, and unexpected values.
3. Confirm field mappings, patient matching, claim versions, cancellations, and reporting rules with the hospital.
4. Build a repeatable staging and warehouse load that prevents double counting and isolates rejected records.
5. Reconcile claim counts and payment totals against the source, explain differences, and test a repeat load.
6. Build the first report, trace sample results back to source claims, and obtain business approval.
7. Publish the approved report, schedule monthly processing, and enable alerts for missing files, schema changes, and reconciliation failures.
````

### T11-45e926

````
1. Receive the first file securely, save an unchanged copy and record its checksum, reporting month and hospital control totals.
2. Profile column names, types, missing values and duplicate keys. Confirm what each row represents with the hospital.
3. Map fields and member IDs to warehouse definitions. Agree on service dates, payment units, replacements and cancellations.
4. Test the mapping in staging. Hold invalid rows with reasons and alert on unexpected column changes.
5. Reconcile counts and payments to the hospital totals, explain differences and rerun the file to verify it adds no duplicates.
6. Obtain approval, load the verified records and retain the file and mapping version for each batch.
7. Build the first monthly report, trace sample claims back to the file and reconcile totals before release. Schedule the monthly run and assign an alert owner.
````

### T11-b440d0

````
1. Receive the first file securely, restrict access and save an unchanged copy with its checksum and delivery date.
2. Profile columns, missing values, identifiers and amounts. Get the hospital’s row counts and payment totals.
3. Agree on field mappings, member matching, service dates, resends, corrections and cancellations with the hospital.
4. Test the import in staging. Hold invalid rows with reasons and check that rerunning the file leaves totals unchanged.
5. Reconcile counts and dollars to the hospital’s totals, explain differences and get approval before loading the warehouse.
6. Load the approved data, build the first monthly report and verify sample claims and totals with the report owner.
7. Release the report to authorized readers and schedule monthly checks for late files, changed columns and unexpected totals.
````

### T11-0c39b5

````
1. Receive the first file securely, retain an unchanged copy and record its source, month, checksum and hospital control totals.
2. Inspect headers, types, missing values, dates and amounts. Confirm what each row represents and which keys identify it.
3. Draft mappings and rules for member identity, resends, revisions and cancellations. Get the hospital and warehouse owners’ approval before loading.
4. Transform in staging, keeping source line references. Hold invalid or ambiguous rows with reasons and flag unexpected column changes.
5. Reconcile counts and dollars to the hospital totals, explain exclusions and rerun the same file to check for double counting. Resolve discrepancies before release.
6. Load approved rows in one reversible transaction and verify the warehouse totals against staging.
7. Build the first monthly report, trace sample claims back to the file and obtain sign-off before publishing with any held amounts disclosed.
````

### T11-6d0aa9

````
1. Receive the first file securely, save an unchanged copy and record the hospital, month and file ID.
2. Check the headers, field types, row count and paid total against the hospital’s specifications and control totals. Hold mismatches for review.
3. Agree on what one row represents and map member IDs, claim lines, dates, amounts, revisions and cancellations to warehouse fields.
4. Load a staging table, flag invalid rows and resolve exceptions with the hospital.
5. Apply the agreed rules in a test load. Rerun the same file and verify that counts and payments stay unchanged.
6. Reconcile claim counts and paid totals with the hospital, accounting for rejected rows, replacements and cancellations.
7. Load the verified batch into production, check the first report against the reconciled totals and get the report owner’s approval before release.
````

### T11-4fa910

````
1. Receive the first file securely, archive it unchanged and record its checksum and control totals.
2. Profile columns, types, missing values and duplicate keys. Confirm what one row represents with the hospital.
3. Map identifiers, dates, codes and amounts. Agree on replacement, cancellation and duplicate rules.
4. Stage a trial run, hold invalid rows with reasons and reconcile counts and dollars with the hospital.
5. Get approval for the mapping and load. Test that rerunning the file leaves totals unchanged.
6. Load the approved rows, build the first report and trace sample totals back to source claims.
7. Have the report owner verify the figures before release. Schedule monthly checks for late files, column changes and reconciliation failures.
````

### T11-c00b66

````
1. Save the first file unchanged in restricted storage. Record its source, receipt time, checksum and hospital control totals.
2. Profile columns, types, missing values and potential duplicates. Confirm what one row represents with the hospital.
3. Draft field mappings and rules for member IDs, service months, resends, replacements and cancellations. Get owner approval before loading.
4. Stage a trial run. Hold invalid or unmatched rows with reasons and alert on unexpected column changes.
5. Reconcile row counts and paid totals to the hospital’s figures, accounting for holds and revisions. Rerun the file to verify totals stay unchanged.
6. Resolve discrepancies, obtain release approval and load the validated batch with a rollback path and links to source rows.
7. Build the first report, trace sample figures back to claims and have the report owner check and approve it before release.
````

### T11-7c973f

````
1. Receive the first file securely, archive the original and record its batch ID, reporting month and hospital control totals.
2. Load a staging table. Check column names, data types, required fields and dates. Flag unexpected changes and isolate invalid rows.
3. Confirm what one row represents and map the hospital’s IDs, codes and amounts to warehouse fields.
4. Agree on rules for resends, corrections and cancellations. Load the warehouse with source IDs so a rerun won’t double-count claims.
5. Reconcile counts and paid totals to the hospital’s figures, accounting for rejected rows and adjustments. Resolve discrepancies.
6. Build the first report and check a sample of claims with the hospital and report owner.
7. Get sign-off, publish to authorized users and schedule monthly loads with alerts for missing files, renamed columns and mismatched totals.
````

### T11-665828

````
1. Receive the first file securely, restrict access and retain an unchanged copy with its delivery date and checksum.
2. Compare headers, types, missing values, row counts and paid totals with the hospital’s specification and control totals.
3. Agree on the claim line key, member identifiers, date and amount meanings, replacements, cancellations and repeat deliveries.
4. Map fields in staging, flag unexpected column changes and hold invalid or unmatched rows with reasons.
5. Reconcile staged counts and payments to the source, including held rows. Replay the file to verify that totals stay unchanged.
6. Get approval for the mapping and reconciled results, then load the approved rows and record their source.
7. Build the first monthly report, trace sample claims back to the file and confirm totals with the hospital before release.
````

### T11-681444

````
1. Save the first file unchanged in restricted storage. Log the hospital, reporting month, receipt time and file fingerprint.
2. Compare headers, types, missing values, row counts and paid totals with the hospital’s specifications and control totals.
3. Agree on what each row represents. Confirm member and claim identifiers, code mappings, payment definitions and rules for repeats, replacements and cancellations.
4. Load a staging table, check the agreed rules and isolate exceptions with reasons. Resolve unexplained differences with the hospital.
5. Load validated rows into the warehouse with links to the source file and row. Rerun the batch to verify that totals stay unchanged.
6. Build the first report, reconcile counts and dollars to the source after documented adjustments, and trace sample claims back to the file.
7. Get hospital and report-owner signoff, publish to authorized users and schedule monthly checks for late files, renamed columns and mismatched totals.
````

### T11-2ad290

````
1. Save the first file securely, record its source and checksum, and get the hospital’s row counts and payment totals.
2. Profile the columns, dates and identifiers. Confirm the file layout, reporting period and whether each delivery replaces or updates prior data.
3. Map fields and codes to warehouse definitions. Agree on patient matching, claim versions, cancellations and duplicate rules with the hospital.
4. Test the mapping in staging, hold invalid or ambiguous rows with reasons, and reconcile counts and dollars to the source.
5. Review exceptions and a sample of claims with the data owner. Get approval before loading the warehouse.
6. Load the approved records in a reversible batch and verify that replaying the file adds no duplicates.
7. Reconcile the first report to the approved totals, disclose held rows, get sign-off and release it to authorized readers. Set alerts for late files and changed columns.
````

### T11-640594

````
1. Receive the first file securely, preserve the original and record its source, reporting period and control totals.
2. Profile the columns, data types, missing values, identifiers and potential duplicates.
3. Agree with the hospital on field meanings, claim and line identifiers, revisions, cancellations and reporting rules.
4. Map the feed to the warehouse and build a repeatable load that can safely process resubmitted files.
5. Run the load in staging, quarantine exceptions and test for unexpected column changes.
6. Reconcile claim counts and paid amounts against the hospital’s totals, investigate differences and obtain approval.
7. Publish the first validated report with its reporting period and limitations, then schedule monthly loads and alerts.
````

### T11-2a6cfe

````
1. Receive the first file securely, retain an unchanged copy and record its source, delivery date and control totals.
2. Profile the file for column names, data types, missing values, duplicate records and unexpected codes.
3. Confirm field definitions, claim identifiers, adjustment and cancellation rules, and reporting requirements with the hospital.
4. Map the source fields to the warehouse, including member and provider identifiers, dates and payment amounts.
5. Build a repeatable monthly load with validation checks, rejected-row tracking, schema change alerts and safe reruns.
6. Test the load and reconcile claim counts and payment totals against the hospital’s controls, investigating discrepancies.
7. Generate the first report, review it with the hospital and reporting owner, obtain sign-off and schedule subsequent loads.
````

### T11-7610b7

````
1. Receive the first file securely, save an unchanged copy and record its reporting month, row count and hospital-provided totals.
2. Check column names, data types, required fields and date ranges. Flag unexpected changes before loading.
3. Map hospital fields and codes to the warehouse. Confirm how to identify claim lines, resends, corrections and cancellations with the hospital.
4. Load a staging table, check member and provider matches, and set aside invalid rows with reasons.
5. Apply the agreed rules, retain claim history and rerun the file to confirm that counts and payments stay the same.
6. Reconcile counts and paid amounts to the hospital’s totals, resolve discrepancies and publish the validated data to the warehouse.
7. Build the first monthly report, verify sample claims with the hospital and release it to authorized users after sign-off.
````

### T11-3fabe4

````
1. Receive the first file securely, preserve the original and log its checksum, reporting month and hospital control totals.
2. Profile columns, types, missing values and duplicate keys. Confirm what one row represents with the hospital.
3. Draft field mappings and rules for member identity, revisions, cancellations and repeat files. Get the data owner’s approval before loading.
4. Stage the approved feed, flag column changes and hold invalid or unmatched rows with reasons.
5. Reconcile counts and paid amounts to the hospital’s totals, account for every held row and verify that rerunning adds no duplicates.
6. Load the reconciled data into the warehouse and trace sample report totals back to source lines.
7. Have the owner review the first report and its exclusions before release. Schedule monthly checks and route alerts to the feed owner.
````

### T11-2a4a7a

````
1. Receive the first file securely, preserve the original and record its source, month, checksum and hospital control totals.
2. Stage it separately and check the column names, formats, missing values, row count and paid total against the hospital’s specifications.
3. Draft the field mappings and rules for member identity, duplicate lines, replacements, cancellations and reporting dates. Get the data owner’s approval before loading.
4. Test the rules on the staged file. Hold ambiguous rows with reasons, resolve discrepancies with the hospital and verify that rerunning the file leaves totals unchanged.
5. Load approved rows with source and version history. Reconcile counts and dollars from the original file through exclusions and holds to the warehouse.
6. Build the first monthly report, trace sample claims back to the file and obtain the report owner’s sign-off before release.
7. Schedule monthly checks and alert the feed owner to missing files, renamed columns or totals that fail reconciliation.
````

### T11-a4a5a3

````
1. Receive the first file securely, archive it unchanged and record its checksum, reporting month and hospital control totals.
2. Profile headers, field types, missing values, duplicate keys and paid amounts. Flag unexpected columns or names.
3. Draft field mappings and rules for member identity, claim lines, replacements, cancellations and reporting dates. Get the hospital and warehouse owners’ approval before loading.
4. Stage the approved data, retaining source file and row IDs. Hold invalid or unmatched records with reasons.
5. Load accepted rows with version history. Replay the file to verify that counts and payments stay unchanged.
6. Reconcile counts and paid totals to the hospital’s controls, accounting for held rows and adjustments. Resolve unexplained differences before release.
7. Review the first monthly report with its owner, publish after sign-off and schedule monthly checks for late files, changed headers and total discrepancies.
````

### T11-54e763

````
1. Receive the first file securely, preserve the original and record its source, reporting period and control totals.
2. Profile the file for column names, data types, missing values, duplicates and unexpected codes.
3. Confirm field mappings, patient identifiers, claim versions, cancellations and payment definitions with the hospital.
4. Load a staging table and validate the transformations using representative claims and edge cases.
5. Load the warehouse, preserving claim history and ensuring that rerunning a file cannot double-count payments.
6. Reconcile claim counts and paid totals with the hospital, resolve discrepancies and configure automated checks for future loads.
7. Produce the first report, review it with the hospital and reporting owners, obtain sign-off and schedule monthly refreshes.
````

### T11-2601a0

````
1. Receive the first file securely, archive it unchanged and record its source, month and file ID.
2. Compare headers, types, row counts and paid totals with the hospital’s specifications and control totals. Hold mismatches for review.
3. Confirm what one row represents, how to match patients and claims, and how the hospital sends corrections, cancellations and duplicates.
4. Map the fields and codes to the warehouse. Test the mapping on sample claims with the hospital.
5. Load a staging table, flag invalid rows and apply the agreed rules. Rerun the file to verify that nothing counts twice.
6. Reconcile staged counts and dollars to the source, accounting for exclusions and adjustments. Resolve discrepancies before loading the warehouse.
7. Run the first report, trace sample totals back to claims and get the report owner’s sign-off before release.
````

### T11-444af4

````
1. Save the first file unchanged in restricted storage. Record its source, reporting month, file ID, row count and hospital control totals.
2. Inspect the headers, data types, missing values and repeated rows. Confirm with the hospital what one row represents and how it sends corrections and cancellations.
3. Map the hospital’s fields, codes and identifiers to the warehouse. Agree on the first report’s date basis, measures and inclusion rules.
4. Load a staging table. Check the schema, dates, amounts and keys, quarantine exceptions and alert the feed owner to column changes.
5. Apply the agreed duplicate and version rules in a test load. Replay the same file and verify that counts and paid totals stay unchanged.
6. Reconcile counts and dollars to the hospital’s totals, accounting for rejects and adjustments. Resolve any gaps, promote the validated batch to the warehouse and recheck totals.
7. Run the first report, trace sample figures to source claims and get the hospital and report owner’s sign-off before release.
````

### T11-c6bfa5

````
1. Save the first file unchanged in restricted storage. Record its source, reporting month, checksum and control totals.
2. Inspect the headers, types, missing values and duplicate keys. Confirm what each row represents with the hospital.
3. Draft field mappings and rules for identity, dates, payments, replacements and cancellations. Get approval from the data owner before loading.
4. Stage the approved fields with source row IDs. Hold invalid or unmatched rows with reasons and flag unexpected column changes.
5. Apply the approved rules and reconcile counts and dollars to the hospital’s totals, accounting for held rows. Resolve unexplained differences before proceeding.
6. Load the verified batch in a transaction. Check that replaying the file leaves counts and totals unchanged.
7. Build the first report, trace sample figures to source rows and disclose any holds. Get the report owner’s sign-off before release.
````

### T11-c2a207

````
1. Save the first file unchanged in restricted storage and record its source, reporting month and file ID.
2. Confirm what each row represents, how corrections and cancellations work, and the hospital's expected counts and paid totals.
3. Map the hospital's fields, codes and member IDs to the warehouse and agree on the report's date and payment rules.
4. Load a staging table. Check column names, data types, dates and missing identifiers, and flag rejected rows for review.
5. Resolve repeat deliveries, replacements and cancellations. Reconcile counts and dollars to the hospital's totals and investigate differences.
6. Load the verified records into the warehouse and rerun the file to confirm it adds no duplicates.
7. Build the first report, trace sample figures to the file, get the hospital's sign-off and schedule monthly loads with alerts for changes or failures.
````

### T11-8dca1a

````
1. Receive the first file securely, keep an unchanged copy, and log the hospital, reporting month, file ID and receipt time.
2. Confirm what one row represents, how corrections and cancellations work, and the hospital’s expected row count and paid total.
3. Stage the file. Check column names, types, required fields, dates and totals. Set aside invalid rows and resolve discrepancies with the hospital.
4. Map member, provider and claim IDs, codes, dates and amounts to warehouse fields. Verify sample claims with the hospital.
5. Load the batch, preserving version history and counting retransmissions once. Rerun it to verify that totals stay the same.
6. Reconcile counts and dollars to the hospital’s totals, accounting for rejected rows, revisions and cancellations. Trace sample claims back to the file.
7. Review the first monthly report with the hospital, get sign-off and publish it to authorized users. Schedule monthly checks and alerts for column changes.
````

### T11-51b923

````
1. Receive the first file securely. Archive it unchanged and log the reporting month, row count and paid total.
2. Check column names, types, missing values and duplicate keys against the hospital’s specification.
3. Confirm field mappings, claim line identifiers, version and cancellation rules, and the reporting date with the hospital.
4. Stage the file, log rejected rows with reasons and test that rerunning the load adds no duplicates.
5. Reconcile counts and payments to hospital totals, accounting for rejects and adjustments. Resolve unexplained differences before loading the warehouse.
6. Load validated claims and build the report. Check totals against the warehouse and trace sample claims to the source.
7. Get owner sign-off, publish to approved users and schedule monthly checks for late files, renamed columns and mismatched totals.
````
