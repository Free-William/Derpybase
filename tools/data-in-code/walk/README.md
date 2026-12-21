# The architecture walk: rows, Mad Libs card, or host code

Our human asked (2026-12-20): does our code have to be Python rather than Derpish, and how much of it could live in
the database as rows, fanned out Mad Libs style when needed? This walk answers with measurements. It reads every
hand-written Python and JavaScript file, every `<script>` and `<style>` in our pages and every stylesheet, from the
kernel upward, and sorts each line of code into one bucket:

| Bucket | What it is |
|---|---|
| `rows:data` | Plain values written as code: tables, maps, settings, command-line options, decision tables. |
| `rows:style` | CSS declarations: selector, property, value. |
| `rows:logic` | Plain logic where every piece already has a Derpish word (compare, add, keep, each, group, look up, either...). |
| `rows:needs-word` | Plain logic waiting only on a word Derpish doesn't have yet; `out/gaps.csv` and `out/word-order.csv` name them. |
| `card:proven` | Code that rebuilds exactly from one card plus fill rows (exact shapes from `tools/code-layer`). |
| `card:template` | Text that writes text: multi-line strings and template literals (HTML, SQL, C, prompts), plus SQL of any length. |
| `card:markup` | HTML markup outside scripts and styles. |
| `host` | Touches the outside: files, databases, network, processes, clock, randomness, the page (DOM), canvas, sound, libraries. |
| `wiring` | Imports, guards, class headers. Gone in a rows world; counted apart. |

Docstrings are prose and left out of the shares. Tests are counted apart.

```
python tools/data-in-code/walk/walk.py                 # out/ + the summary
python tools/data-in-code/walk/walk.py --show FILE     # one file, line by line, with its bucket and why
python tools/data-in-code/walk/test_walk.py
python modules/derpish/findings/walk/fork.py           # the conversion check (below)
```

**Data first.** Every decision is a row in `rows/`: the buckets and the order the rules apply (`buckets.csv`,
`rules.csv`), what counts as host (`markers.csv`, with a kind and a reason each), which Derpish word each piece of
code maps to (`constructs.csv`, `calls.csv`) and the architecture layers (`layers.csv`). Mapped words are checked
against `modules/derpish/rows/words.csv` on every run, so a new Derpish word moves lines from `needs-word` to
`logic` with no code change. The test proves a row drives it: drop the `print` marker and printing stops being host.

## Two bounds, not one number

- **With adapters (upper bound):** each statement on its own. A file read in the middle of a function is host, but
  the logic around it is rows, as it would be once host calls sit behind a few adapter words (read a file, run SQL,
  draw, play a sound).
- **As is (lower bound):** a function that touches the host anywhere stays code, whole. Nothing is restructured.

## What it found (master ff6a442, 2026-12-20)

135,167 product lines in 922 files (Python 68,720, JavaScript 38,416, HTML 22,388, CSS 5,643); tests 41,561 apart.

| | with adapters | as is |
|---|---|---|
| rows today | 56.7% | 34.1% |
| rows once Derpish has the missing word | 17.9% | 10.7% |
| Mad Libs card | 6.5% | 5.0% |
| host code | 16.4% | 47.8% |
| wiring | 2.5% | 2.3% |

By layer (with adapters: rows / needs a word / card / host; then the same as is):

| Layer | Lines | Rows | Word | Card | Host | As is |
|---|---|---|---|---|---|---|
| kernel | 7,264 | 57% | 22% | 8% | 10% | 30% / 12% / 4% / 51% |
| language | 7,679 | 46% | 19% | 13% | 16% | 25% / 10% / 10% / 49% |
| semantic engine | 6,517 | 58% | 17% | 4% | 14% | 33% / 11% / 3% / 46% |
| row apps | 6,516 | 53% | 23% | 6% | 12% | 47% / 20% / 5% / 23% |
| studio and viz | 53,229 | 61% | 15% | 4% | 17% | 40% / 9% / 3% / 45% |
| bi and data in/out | 16,036 | 55% | 20% | 5% | 14% | 33% / 12% / 4% / 46% |
| team and process | 13,443 | 53% | 19% | 8% | 15% | 31% / 12% / 6% / 46% |
| portable and install | 9,379 | 49% | 16% | 7% | 23% | 14% / 5% / 5% / 71% |
| tools and site | 15,104 | 54% | 17% | 7% | 17% | 29% / 8% / 6% / 52% |

**The host floor is mostly two things.** Of the 22,135 host lines, files and the console (`io`) are 45% and the
page (`dom`) 31%; formats (JSON and the like) 5%, randomness 4%, the clock 2%, then canvas, raw bits, libraries,
processes, sound, network. Databases are almost all reached through `io` methods (`execute`, `commit`).

**The missing words are few and mostly about text.** Freed lines, each word given the ones before it
(`out/word-order.csv`): *says* (a text with blanks filled from a row) 8,736; *text* (split, join, trim, case) 4,630;
*part of* 1,349; *text pattern* 1,176; *as text* 1,028; *kind of* 816; *is missing* 767; *round* 739. Fifteen words
free 21,919 of the 24,260 waiting lines.

**Exact Mad Libs repeats stay small** (0.5% proven by rebuild); the card share is mostly text templates and markup.
The looser idioms (`tools/code-layer` idioms.csv: 198 ideas in 1,309 places) are the next pass.

## Where Derpish ends (boundary/)

Will (12-20 22:01Z): our repo, and if possible everyone else's, sets Derpish's boundary; whatever stays host code needs
an easy-to-say reason (22:02Z: keeping code as not-Derpish is fine for any reason; the option just has to exist). Every
kind of host code now has a plain reason row and a named Derpish option (`rows/host_reasons.csv`, written out as
`out/host-reasons.csv`; a kind without one is a gap and fails `test_walk.py`). `boundary/` walks 15 other people's repos
(8 to choose words, 7 sealed as a held-out test) and sorts each missing word into core (ours + 3 unrelated domains),
pack, or watch: 13 core words, the same top words as ours. See [boundary/README.md](boundary/README.md).
`out/` was refreshed on this branch (136,416 lines with the walk's own tools; shares unchanged to 0.1 point).

## Is the estimate right? Converted and run (fork walk-to-rows)

`modules/derpish/findings/walk/` takes random "rows today" functions (seed 20261220, 6 to 25 lines), says each again
as Derpish rows and runs both on the same inputs. Results in `results.csv`:

- 4 of 6 agree on every case as is (campaign `visible`, skin `fg_var` on 400 random colours, blend `_measure` on 200
  random catalogs, connect `helper_row`).
- `headroom` parts on 72 of 81 cases: `is empty` only reads text, and 0 counts as empty. With a proposed
  `is missing` word all 81 agree. The walk now maps `x is None` to that missing word.
- `bi_flex` `look` can't be said: it is a fold (each step feeds the next). The walk now marks such loops `fold`.
- `_measure` also parts when a table has no `measures` key: there is no field-with-default word.
- With the top missing word `says` added for a run, the kernel's own `table` and `column` lookups and the trials
  `suite_row` agree on 407 cases, held notes included.

So about two thirds of what the walk calls "rows today" moved exactly as is, and the rest needed one small word.
The rows are longer, not shorter: 84 step rows for about 39 lines of Python. What they buy is that every step is one
checked word that reads as English and lowers to C, Rust, WASM and SQL (P54), not brevity. Decision tables are the
exception, as the kernel gate found (PR 533: 4x smaller).

## Limits

- It reads code, it doesn't run it: a call to one of our own functions counts as a call to a program, whatever that
  function does. Host is found by name (`markers.csv`), so a host call hidden behind a local helper counts where
  the helper lives.
- JavaScript method calls on unknown objects are looked up by method name (`calls.csv`); 447 lines stay unmapped
  and count as waiting on a word.
- One HTML page doesn't parse (`out/errors.csv`).
