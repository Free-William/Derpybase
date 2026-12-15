# Process rows: slices and their trees

The rows behind Studio's "Slices and their trees" scene (`semantic-layer/ux/hybrids/entries/scene-forest.js`). The trees themselves are not here: they are the decision-fork rows in `modules/forks/rows/log.csv`, read as they stand. These two tables add only what the forks log doesn't hold.

- `slices.csv`: one row per slice of work that wrote fork rows (its `lane` is the `by` on those rows), with the pull request that joined it to master, who else checked it, and our human's words that let it merge when the team's notes record them. Times come from GitHub.
- `waits.csv`: a saved option whose revisit condition names another slice. The `said` words must appear in the option's `revisit_if` exactly, and the check refuses the row otherwise.

Column types are in `columns.csv` (read with `semantic-layer/rowkit`). To add a slice, add its row; the scene picks it up the next time `studio.html` is rebuilt (`python3 semantic-layer/ux/studio_bridge.py`).
