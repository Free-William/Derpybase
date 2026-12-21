# Blind judging sheet: task T12

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

Suggest three names for an alert that fires when a feed's column name changes, one line each, with a short reason.

## Answers

### T12-365e48

````
Column Drift Alert — plain and searchable; says exactly what changed.
Schema Tripwire — suggests it trips early, before a bad load goes through.
Renamed Column Watch — names the paid_amt → paid_amount case directly, so on-call knows what to check.
````

### T12-899ea2

````
Column Rename Alert: says exactly what happened, so nobody has to look it up.
Feed Schema Drift: the usual term for a feed's layout changing, and it still fits if a column is added or dropped.
Header Mismatch: short, and it names the check itself, the file's header not matching what we expect.
````

### T12-e6a3be

````
schema-drift-alert: says plainly what the alert catches, a feed's columns changing shape.
column-rename-watch: names the exact check, a column name that is no longer what the feed used to send.
feed-column-change-alarm: signals urgency, since a renamed column stopped the nightly load last Tuesday.
````

### T12-43039f

````
Column Rename Tripwire: it says exactly what trips it (a renamed column) and that it stops the load before damage spreads.
Schema Drift Alert: standard data-engineering wording that any on-call engineer will recognise straight away.
New Name, Old Meaning?: it poses the question the team has to answer (as with paid_amt becoming paid_amount), which is a nudge to add the mapping row rather than just re-run.
````

### T12-4cb37a

````
Column Drift: says plainly that a feed's columns have moved away from what we expect.
Rename Radar: names the exact case that broke Tuesday's load (paid_amt became paid_amount).
Schema Tripwire: fires at the gate, before a changed file can reach any report.
````

### T12-f9805c

````
Renamed Column Alert: plain and easy to search, and it names exactly what happened.
Column Drift Watch: says the problem is a slow change in the feed, so it fits a recurring check.
Schema Shift Alarm: short and memorable, and it signals that the feed's shape changed.
````

### T12-ae8010

````
Schema Drift Alert: the standard term, so anyone on the data team knows right away what fired.
Column Rename Watch: plain words that say exactly what it looks for, such as paid_amt turning into paid_amount.
Feed Shape Check: short and broad enough to also cover added or dropped columns, not just renames.
````

### T12-8598d6

````
ColumnDriftAlert - fires when a feed's column names change, because a silent rename stopped the claims load.
RenameTripwire - stops the load at the first renamed column, before any file is processed.
SchemaShiftWarning - warns the team the moment a feed's columns differ from its mapping, so the fix is one row.
````

### T12-51c0e6

````
Column Drift Alarm: says plainly that the feed's columns drifted from what we expect.
Header Change Watch: names exactly what it watches, the header row, so on-call knows where to look.
Schema Tripwire: short and memorable, and it suggests a cheap early warning that fires before bad data loads.
````

### T12-14fe6a

````
column-change-alert: names the event, and a changed column name is what stopped the nightly load.
schema-drift-watch: says what it watches for, so the team knows it fires when a feed's columns change.
feed-column-renamed: plain and easy to search, and it says exactly what happened.
````

### T12-5543d3

````
schema-drift-alert: fires as soon as a feed's column names change, so the load can pause before a bad file reaches a report.
column-rename-watch: a plain name for the check that compares each file's column names with the expected list.
header-change-alarm: flags a new or renamed column before the load runs, so someone can add the mapping row.
````

### T12-719d30

````
Column Drift Alert - says exactly what it watches: a feed's columns drifting from what we expect.
Renamed Column Tripwire - it trips the moment a name changes, before the load quietly breaks (like paid_amt -> paid_amount).
Schema Sentry - short and memorable; it stands guard over the feed's shape, and can later cover added or dropped columns too.
````

### T12-a62b76

````
Schema Drift Alert: the standard term data teams already use for column changes, so it needs no explanation.
Column Rename Watch: says exactly what triggers it (a renamed or new column), which is the paid_amt → paid_amount case.
Header Changed Tripwire: makes it clear the feed's header no longer matches what we expect, and that the load should pause until someone checks it.
````

### T12-edf3a3

````
ColumnDriftAlert: fires the moment a feed's column name changes, so the load stops before a report is affected.
SchemaDriftSentinel: watches each feed's column names against the approved mapping and flags any change.
RenamedColumnTripwire: trips as soon as a known column is renamed, so the team hears about it before the numbers move.
````

### T12-28e9d7

````
Schema Tripwire: it trips the moment the file's shape changes, before the load runs on.
Rename Radar: it spots a familiar column under a new name, like paid_amt turning into paid_amount.
Column Drift Alarm: plain and searchable; says exactly what changed and that someone should look.
````

### T12-796cd2

````
Header Shift Alert – plain and clear: it fires when a feed's column headers shift.
Schema Drift Watch – uses the common data-engineering term, so the team knows instantly what it guards.
Rename Radar – short and memorable: it catches renamed columns like paid_amt → paid_amount before a load breaks.
````

### T12-8e4133

````
column-drift-alert: fires the moment a feed's column name changes, before anything loads, because it says exactly what changed.
schema-shift-watch: watches each feed's columns and catches drift early, because it names the whole problem, not one column.
renamed-column-alarm: short and plain for whoever is on call, because it says what happened in three words.
````

### T12-b840f7

````
Column Drift Alert: fires as soon as a feed's column names change, so the drift is seen before a load stops.
Feed Rename Guard: flags any load whose columns were renamed, before any numbers move.
Schema Change Canary: an early warning that catches a renamed column at the first file, not at step 4 of the load.
````

### T12-4f70d7

````
ColumnRenameAlert: fires when a feed's column names change from the last load, so a new name is caught before the load stops.
SilentMeaningWatch: flags any new, dropped or renamed column, since a quiet rename can change what a number means even when the load runs.
HeaderTripwire: stops the load at the door when the header changes, because the claims-feed break was found only at step 4 of 7.
````

### T12-55504c

````
Column Drift Alert: plain and searchable, and it says exactly what happened.
Rename Tripwire: fires the moment a column is renamed, before the load breaks at step 4.
Schema Canary: an early warning for feed changes, like the canary in the mine (long shot: a playful name may stick better).
````

### T12-204eb6

````
Schema Drift Alarm: it says plainly that the feed's shape has drifted from what we expect.
Column Rename Tripwire: a cheap wire that trips before a renamed column like paid_amount breaks the nightly load.
Header Change Watch: anyone on the team can tell from the name that it watches the feed's header row.
````

### T12-905044

````
Column Drift Alert: plain and searchable, and it says exactly what changed.
Schema Tripwire: it fires the moment a feed steps over the agreed contract, before the load breaks.
Renamed Column Watch: it names the case we actually hit (paid_amt became paid_amount), so whoever gets paged knows what to check.
````

### T12-15117c

````
schema_drift_alert: fires when a feed's column names change, and says plainly what changed so the team knows where to look.
column_rename_guard: stops a renamed column at arrival, before the load step fails or the numbers go wrong.
header_change_alarm: flags any header change on arrival, so a new name is caught before it reaches the load.
````

### T12-7624d6

````
feed-schema-drift: catches renames like paid_amt to paid_amount before a load fails.
column-rename-alert: says plainly which column changed name, so the fix is quick.
header-change-sentinel: fires on any header change, so a renamed field is never missed silently.
````

### T12-c426b5

````
Column Rename Watch: says exactly what it catches, so anyone reading the alert knows what happened.
Schema Drift Alert: uses the standard data-engineering term, so it is easy to search for and fits alongside other pipeline checks.
Feed Header Change: points at the file header, which is where the change shows up and where someone should look first.
````

### T12-549447

````
Name Change Tripwire: it says what it does, firing the moment a column's name trips the wire.
Column Drift Alert: plain and searchable, and 'drift' is the usual term for a schema that changes quietly.
Paid_Amt Sentinel: named after the incident that prompted it, so the team remembers why it exists (long shot, labelled as one).
````

### T12-a82dd1

````
schema-drift-alert: fires as soon as an incoming feed's column names change, so the load can pause before bad data lands.
feed-column-rename-watch: flags renamed or missing columns on arrival, so the team can add a mapping before the load runs.
header-change-guard: blocks a load when the header no longer matches the expected names, so no report changes silently.
````

### T12-4f3b5f

````
Column Name Change Alert - says exactly what happened, so nobody has to look it up at 6 a.m.
Feed Header Drift - short, and "drift" signals the feed has moved away from the layout we agreed.
Unmapped Column Arrived - points at the action needed: someone has to map the new name before the load can go on.
````

### T12-28d61e

````
schema-drift-alert: fires whenever a feed's column names differ from the expected set, the same failure that stopped the load.
column-rename-guard: flags a load the moment a column is renamed, before any rows are read.
header-change-alarm: notifies the team on arrival, so a mapping row can be added before the nightly run.
````

### T12-0088db

````
schema-drift-alert: fires as soon as a feed's column name changes, so the team sees it before the nightly load breaks.
column-rename-watch: flags any renamed or missing column in an incoming file and holds the load for a person to check.
feed-schema-change-alarm: triggers on column-name changes in new files, giving time to add the mapping before the load runs.
````

### T12-386f06

````
1. Schema Drift Alert: fires whenever a feed's column names change, the term most teams already use for this problem.
2. Column Rename Alarm: says exactly what changed, so the cause is clear at a glance.
3. Feed Shape Change: covers renames too, and can grow to cover added or dropped columns later.
````

### T12-1a2dd0

````
Column Drift Alert - says exactly what happened (a column moved away from its expected name) in plain words anyone on call will recognize.
Schema Tripwire - suggests a cheap early warning that trips before a bad load reaches any report.
Rename Radar - short and memorable, and points at the most common cause, like paid_amt becoming paid_amount.
````

### T12-feea5a

````
Column Drift Alert: says exactly what changed, in the team's own words, so it is clear at a glance.
Schema Change Watch: fires on the change itself, before a load stops, so there is time to act.
Renamed Column Alarm: short and urgent, which suits a feed whose nightly load can stop on a rename.
````
