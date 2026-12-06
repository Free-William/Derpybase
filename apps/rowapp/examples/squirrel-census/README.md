# Central Park squirrel census, as a row app

Real data, the same engine as the six packs. Every one of the 3,023 sightings from the 2018 Central Park
Squirrel Census goes through the kernel's gate as rows, one batch per sighting session (22 sessions, recorded
at the end of each shift), so the time slider replays the census as it was collected.

```
python data/examples/squirrel-census/build.py         # tables from the raw file
python apps/rowapp/examples/squirrel-census/make_rows.py
python apps/rowapp/rowapp.py apps/rowapp/examples/squirrel-census
```

Measured on 2026-12-05: 46,777 rows in, 46,573 stored, 204 held.

- All five tags the census used twice are held (HOLD-CONFLICT): the entity is the census's own tag, so two
  sightings with different places reach the kernel as one squirrel with two stories.
- All four ages written as "?" are held (HOLD-UNKNOWN-CODE).
- The rest of the held rows wait with those (the rest of that sighting's batch for that squirrel).

Booleans (running, approaches, kuks...) are recorded only when seen, so a blank means "not seen".

`rows.csv` (6 MB) and `out/` (an 11 MB page) are rebuilt, not committed.

**Speed note.** The build takes about two minutes. Staging slows to about 1 ms a row near 46k rows
(`_term` and `_write` in `kernel/derpybase_mini.py` grow with the store), so it is close to quadratic.
The six packs are far smaller and don't notice. Reported to the kernel's owners rather than changed here.
