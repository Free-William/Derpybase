# Blind judging sheet: task T12

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

Suggest three names for an alert that fires when a feed's column name changes, one line each, with a short reason.

## Answers

### T12-fed82f

````
Column Rename Alert — tells the team exactly what changed.
Header Watch — short enough for a dashboard.
Feed Name Change — puts the affected data feed front and center.
````

### T12-496f93

````
Column Renamed — tells the on-call team exactly what changed.
Header Watch — short enough for a dashboard badge.
New Name, Same Field? — prompts the team to verify the mapping.
````

### T12-30fb06

````
Column Name Changed — tells the on-call team exactly what triggered the alert.
Header Watch — short enough for a crowded monitoring dashboard.
Rename Radar — a memorable name for catching changes before the load fails.
````

### T12-7f6798

````
Column Renamed — Tells the on-call analyst exactly what changed.
Header Watch — Points the team to the first row of the feed.
Check the Mapping — Names the first thing to review after a rename.
````

### T12-36a9ca

````
Column Renamed — tells the reader exactly what changed.
Header Watch — short enough for a dashboard badge.
Check Column Mapping — points the team to the next action.
````

### T12-658248

````
Column Rename Alert — Tells the recipient exactly what changed.
Header Watch — Points the team straight to the incoming file’s header.
Name Drift — A short, memorable warning that a familiar field has changed names.
````

### T12-b26c24

````
Column Rename Alert — tells the recipient exactly what changed.
Header Watch — short enough for a monitoring dashboard.
Field Name Mismatch — points the reviewer to the incoming and expected names.
````

### T12-9b810c

````
Column Renamed — tells the on-call team exactly what changed.
Header Watch — short enough for a dashboard badge.
Check the Mapping — points the feed owner to the next action.
````

### T12-f43b7a

````
Column Renamed — tells the team exactly what changed.
Header Watch — points operators to the file’s first row.
Check the Mapping — prompts the next action before the load runs.
````

### T12-f5d075

````
Column Name Changed — Tells the on-call analyst exactly what changed.
Header Watch — Fits a dashboard tile and points to the first row to inspect.
Rename Radar — A memorable warning that a field mapping may need an update.
````

### T12-ce0d58

````
Column Renamed — Tells the feed owner exactly what changed.
Header Watch — Short enough for a crowded monitoring screen.
Check the Mapping — Points the analyst to the first thing to verify.
````

### T12-aa8680

````
Column Renamed — tells the on-call team exactly what changed.
Header Watch — points feed owners to the first row to inspect.
Mapping Check — prompts the team to verify that the new name still maps to the right field.
````

### T12-1b7f1f

````
Column Rename Alert — Tells the on-call team exactly what changed.
Header Watch — Short enough to spot in a crowded inbox.
Same Field, New Name — Explains the change in everyday language.
````

### T12-f7903b

````
Column Rename Alert — tells operators exactly what changed.
Header Watch — short and easy to recognize in a monitoring dashboard.
Mapping Check — prompts the team to verify that the renamed column still maps correctly.
````

### T12-ac776e

````
Column Renamed — Tells the on-call analyst exactly what changed.
Header Hawk — Gives the team a memorable name for the alert that watches incoming headers.
Name Swap — Short enough to leave room for both column names in a notification.
````

### T12-93b37c

````
Column Rename Alert — Tells the on-call analyst exactly what changed.
Header Watch — Short enough for a monitoring dashboard.
New Name, Same Field? — Prompts the team to confirm the meaning before remapping.
````

### T12-6b3862

````
Column Rename Alert — Tells the team exactly what changed.
Header Watch — Short and easy to recognize in a monitoring dashboard.
Same Field, New Name — Makes the likely mapping issue clear to nontechnical readers.
````

### T12-a99429

````
Column Renamed — tells the operator exactly what changed.
Header Watch — points the team to the feed’s header row.
Name Swap — short enough for a phone alert and suggests checking the old and new names.
````

### T12-a26841

````
Column Renamed — tells the team exactly what happened.
Header Watch — points operators to the file’s header row.
Check Column Mapping — directs the team to the first thing to verify.
````

### T12-97f530

````
Column Renamed — tells the on-call team exactly what changed.
Header Watch — short enough for a dashboard badge.
Field Name Mismatch — highlights the difference between expected and incoming names.
````

### T12-410ff0

````
Column Renamed — Tells the recipient exactly what changed.
Header Watch — Points the feed team to the file’s header row.
Check Column Mapping — Tells the analyst what to verify before the next load.
````

### T12-4ad3ed

````
Column Rename Alert — Tells the on-call team exactly what changed.
Header Hound — A playful reminder that the alert watches incoming file headers.
Name Swap — Fits on a dashboard badge beside the old and new column names.
````

### T12-14ed73

````
Column Name Changed — tells the on-call team exactly what happened.
Header Watch — short enough for a crowded dashboard.
Rename Radar — a memorable cue to check the feed mapping.
````

### T12-21a31b

````
Column Rename Alert — tells the on-call team exactly what changed.
Header Watch — short enough for a dashboard tile.
Same Field, New Name? — prompts a check before anyone remaps the data.
````

### T12-779c93

````
Column Renamed — Tells the on-call analyst exactly what changed.
Header Watch — Points the feed owner straight to the header row.
Name Swap — Pairs naturally with the old and new names in the alert.
````

### T12-395e31

````
Column Rename Alert — says exactly what changed.
Header Watch — short enough for a dashboard.
Alias Alarm — a memorable cue to check whether the new name maps to an existing field.
````

### T12-1fcd55

````
Column Rename Alert — Tells the team exactly what changed.
Header Watch — Points operators to the first line of the incoming file.
Mapping Check — Prompts the team to check whether the new name still maps to the right field.
````

### T12-1d56bd

````
Column Rename Alert — States exactly what changed.
Header Watch — Short and easy to recognize in a monitoring dashboard.
Field Name Drift — Highlights a departure from the expected feed layout.
````

### T12-c0f4ad

````
Column Rename Alert - Tells the team exactly what changed.
Header Watch - Short enough to spot in a busy alert list.
Check the Mapping - Points the responder to the first thing to inspect.
````

### T12-0119e4

````
Column Renamed — tells the recipient exactly what changed.
Header Watch — short enough for a dashboard badge.
New Name, Same Field? — prompts the team to verify the mapping.
````

### T12-1467b7

````
Column Renamed — Tells the on-call analyst exactly what changed.
Header Watch — Short enough for a narrow dashboard tile.
Same Field, New Name — Reminds the team to check the existing mapping.
````

### T12-b9101d

````
Column Rename Alert — tells the on-call team exactly what changed.
Header Watch — short enough for a dashboard badge.
New Name, Same Field? — prompts the team to verify the mapping.
````
