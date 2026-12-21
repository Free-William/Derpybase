# Dead-ends

Every way a branch stopped, as rows, and what agreement across model families says about it.

A branch can die many ways: a test or tool refuses it, the answer is wrong, the feature it needs isn't there, it times
out, the model can't do it, a safety check stops it, we cut the scope, or our own harness or setting failed. Each one
is a row in [rows/deadends.csv](rows/deadends.csv): when, which branch, the cause, the model family and model, the
run, whether it is independent, what happened and the evidence.

**One model once is a witness, not a verdict.** It may be the branch, or it may be that model's quirk, so it is a
reopen candidate. **Families agreeing on their own is the strong signal:** the branch really is dead (fence it), a
missing feature is a confirmed gap (build it), or, for safety stops, a bigger rule that holds across models, which our
human hears about with the rows as evidence ([P56](../handover/rows/playbook.csv)). A cause that is ours (harness,
setting, flaky) says the branch may be fine. A run handed to another model after a stop is never a second witness.

For DE8, reuse the original run ID when adding a note or tracing an existing failure. Give each actual
retry a new run ID, even if it used a prior answer. The last independent pass in log order resets the
clock for that branch. Among subsequent failures, DE8 takes the earliest date for each run and uses
the most recent of those dates. This works even when reports arrive out of order. The `last` column
in `views/calls.csv` still shows the date on the last row in log order.

The calls are rows too: [rows/signals.csv](rows/signals.csv), first row that fits wins. Branches hang on the trees we
already keep: `fork:<decision>/<option>` in the [forks log](../forks/README.md), `terrain:<node>` in
[terrain](../terrain/README.md), and `ci:` or `task:` paths ([rows/refs.csv](rows/refs.csv)).

```
python modules/deadends/deadends.py build     checks, then views/calls.csv, DEADENDS.md and index.html
python modules/deadends/deadends.py check     checks DE1-DE8 (exit 1 on an error)
python modules/deadends/deadends.py reopen    reopen candidates, for the hunt in modules/pruned
python modules/deadends/deadends.py seal "note"   deadends.csv is append-only; a branch that comes back gets a revived row
```

The map ([index.html](index.html)) draws the trees twice, as the UX rule asks: **Trail**, an indented outline with an
end cap and family bars per branch, and **Canopy**, a drawn tree where a cross grows with the families that agree.
Details sit in a panel on the right that folds away. Sound is optional and remembered (the shared feel layer), with
captions, and reduced motion stops the flowing edges.

Seed (2026-12-19): 30 rows on 25 branches, from the forks log's dropped and data options, the terrain walks' failure
finds and Antigravity's blind forecasts, CI runs on PR 510 and the flaky cross-filter test, and the safety stop that
started P56. Two branches are confirmed gaps across families (move a tile, mark to ticket), and most are one-witness:
the honest state of a record where a single family usually saw each failure.

First blind reopen round (2026-12-19, 26 rows): Codex on DERPY (evidence/codex-derpy), Gemini on DERPY
(findings/2026-12-19-gemini-derpy, sealed 12c2d6ae before the fold) and Codex on BEAST (findings/2026-12-19-codex-beast,
marked not independent because it had seen Gemini's summary). Six forks are now dead across families, eight terrain
asks and the cross-filter test revived (built since the walk, or our harness), and sharing a live dashboard with a
colleague (s.1.6) joined the confirmed gaps. The glass option stays a one-witness: Codex's ramp could not judge it.
