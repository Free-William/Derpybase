# Blind judging sheet: task T01

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

Summarize this incident note for the team in at most two sentences.

`T01-note.txt`:

```
Incident note (synthetic). On Tuesday the nightly load for the claims feed stopped at step 4 of 7, because a file arrived with a new column name, paid_amount, where the feed used to send paid_amt. 3 of the 40 files that night were affected. Rosa rolled the load back at 06:10 and re-ran it after adding one context row that maps the new name to the old meaning. No number in any report changed after the re-run. The team wants an alert the next time a column name changes.
```

## Answers

### T01-d90d41

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 after a file renamed paid_amt to paid_amount; Rosa rolled it back, added one mapping row and re-ran it, and no reported number changed. The team wants an alert the next time a column name changes.
````

### T01-83eb86

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of 40 files renamed paid_amt to paid_amount. Rosa rolled it back at 06:10 and re-ran it with one context row mapping the new name to the old meaning, no report numbers changed, and the team now wants an alert for future column-name changes.
````

### T01-fbd059

````
On Tuesday the claims feed nightly load stopped at step 4 of 7 because 3 of 40 files arrived with a renamed column (paid_amount instead of paid_amt). Rosa rolled it back and re-ran it after adding a mapping row, and no reported number changed; the team wants an alert the next time a column name changes.
````

### T01-0e205d

````
Tuesday's nightly claims load stopped at step 4 of 7 because 3 of 40 files renamed paid_amt to paid_amount; Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it with no reported number changing. Next step: set up an alert that fires whenever a feed's column name changes.
````

### T01-80aa0f

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because a file arrived with the column renamed from paid_amt to paid_amount; 3 of 40 files were hit, Rosa rolled back and re-ran after adding a mapping row, and no report number changed. The team wants an alert whenever a column name changes.
````

### T01-40a0df

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files renamed a column from paid_amt to paid_amount; Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it with no change to any reported number. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-a4c004

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because a file used the new column name paid_amount instead of paid_amt; 3 of the 40 files were affected. Rosa rolled the load back, added a mapping row and re-ran it, and no report number changed, so the team wants an alert the next time a column name changes.
````

### T01-116b0a

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7: 3 of that night's 40 files used a new column name (paid_amount instead of paid_amt). Rosa rolled the load back at 06:10, added one context row mapping the new name to the old meaning, and re-ran it with no report numbers changing. Next step: an alert for when a column name changes.
````

### T01-14fe99

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files renamed paid_amt to paid_amount; Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it, and no report numbers changed. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-f41a37

````
Tuesday's nightly claims load stopped at step 4 of 7 because 3 of 40 files sent a renamed column (paid_amount instead of paid_amt); Rosa rolled it back at 06:10 and re-ran it after adding a context row mapping the new name to the old meaning, and no reported number changed. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-864743

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files arrived with the column renamed from paid_amt to paid_amount. Rosa rolled it back, added one mapping row, and re-ran it; no reported number changed, and the team wants an alert whenever a column name changes.
````

### T01-7afa41

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of that night's 40 files renamed the column paid_amt to paid_amount; Rosa rolled the load back at 06:10, added one context row mapping the new name to the old meaning, and re-ran it with no report numbers changing. Next step: set up an alert that fires the next time a feed's column name changes.
````

### T01-0976c1

````
On Tuesday the claims feed nightly load stopped at step 4 of 7, because a file arrived with a renamed column (paid_amount instead of paid_amt); 3 of the 40 files were affected. Rosa rolled the load back at 06:10 and re-ran it after adding one mapping row, no reported number changed, and the team wants an alert the next time a column name changes.
````

### T01-7568e6

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of 40 files renamed the column paid_amt to paid_amount; Rosa rolled it back at 06:10, added one context row mapping the new name to the old meaning, and re-ran it with no report numbers changing. Next step: set up an alert that fires whenever a feed's column name changes.
````

### T01-5645e6

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of that night's 40 files renamed the column paid_amt to paid_amount; Rosa rolled it back at 06:10, added one context row mapping the new name to the old meaning, re-ran it, and no reported number changed. Next step: the team wants an alert that fires the next time a column name changes.
````

### T01-64d015

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of that night's 40 files renamed the column paid_amt to paid_amount; Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it with no report numbers changing. Next step: set up an alert that fires whenever a feed's column name changes.
````

### T01-ca9578

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files used a new column name (paid_amount instead of paid_amt); Rosa rolled it back at 06:10, added one context row mapping the new name to the old meaning, and re-ran it, and no report number changed. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-2da218

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because a file arrived with paid_amount where the feed used to send paid_amt; 3 of the 40 files that night were affected. Rosa rolled the load back, added one mapping row for the new name, and re-ran it with no report numbers changing, and the team wants an alert the next time a column name changes.
````

### T01-11f9ab

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files renamed the column paid_amt to paid_amount. Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran the load with no report numbers changing; the team now wants an alert for any future column-name change.
````

### T01-98603d

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files sent a renamed column (paid_amount instead of paid_amt); Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it, with no report numbers changing. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-38d37e

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 when a file arrived with a new column name (paid_amount instead of paid_amt), affecting 3 of the night's 40 files. Rosa rolled back at 06:10, re-ran the load after adding a mapping row, and no report number changed; the team wants an alert the next time a column name changes.
````

### T01-5fb0b5

````
The nightly claims-feed load stopped at step 4 of 7 on Tuesday because 3 of the 40 files arrived with a renamed column (paid_amount instead of paid_amt). Rosa rolled it back and re-ran it after adding a mapping row, and no reported number changed; the team wants an alert whenever a column name changes.
````

### T01-d2f39b

````
On Tuesday the claims feed's nightly load stopped at step 4 of 7 because a file arrived with the column renamed from paid_amt to paid_amount; 3 of 40 files were affected. After Rosa rolled back and re-ran the load with one mapping row, no reported number changed, and the team wants an alert whenever a column name changes.
````

### T01-5ec5b7

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because a file arrived with paid_amount instead of paid_amt; 3 of 40 files were affected. After Rosa rolled back and re-ran the load with one mapping row, no report numbers changed, and the team wants an alert the next time a column name changes.
````

### T01-ab7e1e

````
On Tuesday the nightly claims load stopped at step 4 of 7 because 3 of the 40 files sent a renamed column (paid_amount instead of paid_amt); Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it with no report numbers changed. The team wants an alert the next time a column name changes.
````

### T01-5624fd

````
On Tuesday the nightly claims load stopped at step 4 of 7 because 3 of 40 files arrived with a renamed column (paid_amount instead of paid_amt); Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it with no report numbers changing. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-a0cd54

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of 40 files renamed the column paid_amt to paid_amount; Rosa rolled it back at 06:10, added a context row mapping the new name to the old meaning, and re-ran it, and no report number changed. Next step: add an alert that fires whenever a feed's column name changes.
````

### T01-7a4885

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because a file arrived with the column renamed from paid_amt to paid_amount; 3 of the 40 files were affected. Rosa rolled back, added one mapping row for the new name, and re-ran it, and no reported number changed, so the team wants an alert whenever a column name changes.
````

### T01-366da5

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because a file arrived with the column renamed from paid_amt to paid_amount; 3 of the 40 files were affected. Rosa rolled the load back and re-ran it after adding one context row that maps the new name to the old meaning; no report number changed, and the team wants an alert the next time a column name changes.
````

### T01-2fc6a4

````
Tuesday's nightly claims load stopped at step 4 of 7 because 3 of the 40 files sent the column as paid_amount instead of paid_amt; Rosa rolled it back at 06:10 and re-ran it after adding a context row mapping the new name to the old meaning, and no report numbers changed. The team wants an alert for the next time a column name changes.
````

### T01-79ada2

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7, because a file arrived with paid_amount where the feed used to send paid_amt; 3 of the 40 files were affected. Rosa rolled it back and re-ran it after adding one mapping row, and no reported number changed; the team wants an alert the next time a column name changes.
````

### T01-bbc444

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because one file arrived with a new column name, paid_amount, instead of paid_amt; 3 of the 40 files were affected. Rosa rolled the load back, re-ran it after adding a mapping row, and no reported number changed, so the team wants an alert the next time a column name changes.
````

### T01-eebf70

````
On Tuesday the nightly claims-feed load stopped at step 4 of 7 because 3 of the 40 files arrived with a renamed column (paid_amount instead of paid_amt). Rosa rolled it back, added one context row mapping the new name to the old meaning, and re-ran it, and no report number changed; the team now wants an alert whenever a column name changes.
````
