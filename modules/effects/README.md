# Effects as intake

Every outside input a script takes (a file it reads, the time on the clock, a chance draw) comes in the way any other
outside fact does: as intake, with its source and when it was learned, kept in an append-only log. A replay then
re-admits the logged answers instead of asking the world again, so the run comes out byte for byte the same.

This is standard R13 of the timeline where curation won ("every run can be replayed exactly, because every outside
input came in as intake") and path P1, effects as rows. It is not a new runner: a script keeps its shape and asks a
small adapter for its files, its clock and its chance.

## Rows first

| File | What it says |
|---|---|
| `rows/kinds.csv` | The kinds of effect (read, now, random in; write, append, say out), what each asks and answers, how it is logged and how a replay answers it. |
| `rows/modes.csv` | off (the default, nothing changes), live (serve from the world, log it), replay (answer from the log, write aside). |
| `rows/settings.csv` | The environment settings: mode, log, root folder, a pinned clock and seed for live runs. |
| `rows/log-columns.csv` | The log's columns: a request row and a response row per effect, with source, learned_at, sha256 and a chain. |
| `rows/checks.csv` | The refusals EF1 to EF8: an unknown kind, a replay that diverged, an edited value, a broken chain, a run that did more or less than the logged one, a replay with nowhere safe to write, an output that differs. Each says `fatal`: every one is `yes`, so a refusal ends the run with a non-zero exit (its `why` says why the run cannot go on). |
| `rows/converted.csv` | The scripts converted so far. |
| `rows/bypass.csv` | The ways an effect can slip past the adapter (open, print, the clock, chance), checked against every converted script. |
| `stops.csv` | What is left and why. |

`effects.py` only serves the kinds the rows name, in the mode the environment names.

## Use

```
DERPY_EFFECTS=live DERPY_EFFECTS_LOG=/tmp/run.csv python modules/deadends/deadends.py build
python modules/effects/effects.py show /tmp/run.csv
DERPY_EFFECTS=replay DERPY_EFFECTS_LOG=/tmp/run.csv DERPY_EFFECTS_ROOT=/tmp/again python modules/deadends/deadends.py build
python -m unittest modules/effects/test_effects.py
```

In a script:

```python
FX = effects.from_env()       # off unless DERPY_EFFECTS says live or replay
text = FX.read_text(path)     # was open(path).read()
day = FX.today()              # was datetime.date.today()
seed = FX.random()            # then random.Random(seed) for every draw
FX.write_text(path, text)     # was open(path, "w").write(text)
FX.say(line)                  # was print(line)
sys.exit(FX.finish(main()))   # last line: a replay that left logged effects unused is refused (EF6)
```

EF6 is found only at the end of a run. `finish()` raises it like any other refusal; for a script that never calls it,
an atexit backstop ends the process with exit 1 (Python alone would print the error and still exit 0).

The log keeps small answers (the time, a seed) in the row and big ones (a file's bytes) beside it in `LOG.blobs/`,
named by their sha256. Each row carries a chain hash over the row before it, so an edited, dropped or reordered row is
refused before anything is re-admitted.

## What the test shows

`modules/deadends/deadends.py` is the first script converted: it reads 13 files (its eight row files, the forks log, the terrain
nodes, its page template and the shared stylesheet and script), reads the clock for its stale check, and writes three
views and a console report. The test copies what it needs into a sandbox and:

1. runs it live with the clock pinned at 2026-12-20 and seed 11: the three views equal the committed ones, and the
   log holds every read, the clock, every write and every line printed;
2. changes three input files (a cause row added, the forks log's last row dropped, the stylesheet edited), moves the
   clock to 2031-06-01 and the seed to 99;
3. replays from the log: the three views and the console report are byte-identical to the live run, while a fresh
   live run on the changed world gives different bytes, so the changes were real;
4. plants a mutant that reads its rows with `open()`, past the adapter: its replay sees the changed world and the
   adapter refuses the first differing output (EF8); the bypass rows also flag it before it runs;
5. replays with a copy that stops before its last line, one logged effect unused: the run exits non-zero with EF6,
   and mutants that make EF6 non-fatal (the row set to `fatal=no`, or the old bare atexit wiring) exit 0 and are caught.

Before the change, the walk (`tools/data-in-code/walk`) counted 42 host lines of kinds io and clock in deadends.py
(40 io, 2 clock, no random); 21 of them reached the world directly. All 21 now go through the adapter and the bypass
check finds none left. The walk still counts 33 lines as io, because it reads the adapter's calls and path joins as
io (stops.csv, S3).
