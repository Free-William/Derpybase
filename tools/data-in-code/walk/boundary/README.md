# Where Derpish ends: our repo sets the boundary, other people's repos test it

Will (2026-12-20 22:01Z): making sure our whole repo, and if possible everyone else's, can be written in Derpish,
except things that can't be for easy-to-say reasons, should define the boundaries of Derpish. 22:02Z: we can still keep
things stored as not-Derpish for any number of reasons; the option just has to be there.

So the question here is not "how much must be converted" but "for every line, is there a Derpish way to say it, and if a
piece stays host code, can we say why in one plain sentence?" A reason that can't be said plainly counts as a Derpish gap.

## How it works (all rows)

| rows | what they decide |
|---|---|
| `../rows/host_reasons.csv` | one plain reason per kind of host code (files, the page, the clock...) and the Derpish option for it (an adapter word, a context row, a shared renderer). The walk writes `host-reasons.csv`; a kind with no reason row is written out as a gap, and `test_walk.py` fails. |
| `rows/repos.csv` | 15 other people's repos, pinned by commit, with the folders that are their product source (not bundles, docs or tests). `dev` repos (8) are used to choose words; `sealed` repos (7) are held out. |
| `rows/seal.csv` | a hash of the sealed rows. `boundary.py` refuses to run if a sealed repo, commit or folder changes without a new seal row. |
| `rows/rules.csv` | when a domain needs a word (0.1% of its lines), how many unrelated domains make a word core (3), what the sealed repos may show (totals only), and that unread library calls are reading gaps, not words. |

`python boundary.py` fetches each repo shallowly by commit into `~/.cache/derpish/repos`, walks it with `../walk.py`
(same rows as ours), and writes `out/repos.csv`, `out/words.csv`, `out/hosts.csv`. The sealed repos' per-word detail
is deleted after the walk; only their totals are kept, until `seal.csv` names the frozen word batch that unseals them.
`python test_boundary.py`: 13 checks, 3 of them mutants (moved commit, widened folders, core threshold).

## Results (2026-12-20)

| repo | domain | set | lines | rows now | rows once the word exists | card | host | unread calls |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Derpybase | data curation (ours) | ours | 136,416 | 56.8% | 17.9% | 6.4% | 16.4% | 0.3% |
| pallets/click | command-line tools | dev | 6,831 | 50.8% | 23.2% | 8.7% | 10.1% | 3.9% |
| psf/requests | http client | dev | 3,588 | 51.0% | 22.5% | 4.1% | 9.2% | 2.1% |
| Textualize/rich | terminal display | dev | 31,442 | 81.0% | 9.3% | 3.7% | 2.3% | 0.5% |
| networkx/networkx | graph science | dev | 41,520 | 68.1% | 18.1% | 4.7% | 4.9% | 2.2% |
| beetbox/beets | music library | dev | 42,448 | 59.8% | 20.4% | 4.5% | 8.6% | 5.7% |
| expressjs/express | web server | dev | 1,141 | 66.6% | 22.3% | 0.0% | 8.9% | 4.7% |
| iamkun/dayjs | dates | dev | 8,045 | 35.3% | 61.5% | 0.0% | 0.1% | 1.1% |
| d3/d3-shape | charts | dev | 1,876 | 67.8% | 10.2% | 0.0% | 8.7% | 0.0% |
| pallets/flask | web apps | sealed | 4,292 | 42.9% | 19.7% | 15.4% | 11.7% | 4.9% |
| scrapy/scrapy | web scraping | sealed | 26,887 | 48.5% | 17.6% | 5.9% | 15.7% | 3.9% |
| jazzband/tablib | tabular data | sealed | 2,541 | 51.7% | 19.2% | 10.4% | 12.6% | 2.2% |
| pyglet/pyglet | games and graphics | sealed | 80,342 | 72.3% | 7.1% | 4.6% | 10.7% | 1.4% |
| commonmark/commonmark.js | text parsing | sealed | 2,669 | 76.5% | 18.9% | 0.0% | 1.8% | 0.1% |
| jashkenas/underscore | utility functions | sealed | 1,823 | 57.4% | 9.5% | 0.3% | 1.8% | 0.1% |
| Leaflet/Leaflet | maps | sealed | 8,587 | 71.0% | 6.9% | 0.1% | 7.4% | 0.3% |

"With adapters" reading (as in `../README.md`); wiring (imports, exports) is the rest. Host code in every repo falls
into the same 14 kinds, each with a plain reason row, so every line has a stated route: rows, a card, or host code
with a reason and a named Derpish option. Unread calls (libraries our reading rows don't know) stay under 6%.

**Words.** 13 core, 9 pack, 4 watch (`out/words.csv`). Core, because our repo needs them and 3+ unrelated development
domains do too: says, text, part of, text pattern, as text, kind of, is missing, count from, fold, bits, take out,
remainder of, repeat until. Pack (ours, too few domains): round (dates), find place (web server), number each and read
number (graph science), geometry (charts), format number, pair up, middle of, matrix. Others only, in 1-2 domains (no
word for us): size of, to the power, whole part of, every pair. Watch (others need them in 3+
domains, ours barely): stop when (7 domains), one at a time (5), without (4), backwards (4).
`rows/word_map.csv` (from the Derpish thread, PR 611) marks the ones that already exist under a name: pair up (core),
middle of = median of, number each = numbered from, round = rounded to places / to nearest (numbers only, no dates),
without = not in or without repeats, stop when = until or up to n tries; `words.csv` carries them as `exists_as`.

**Sealed baseline.** Before any word is added, the held-out repos sit at 62-95% rows-or-word (median 70.9%), against
74.7% for ours. When the Derpish thread freezes the core batch, `seal.csv` gets its id and the sealed per-word needs are
read once: the test is whether the 13 core words free as large a share there as in the development set.

## Limits

- Our reading rows (`markers.csv`, `calls.csv`) were written for our code; other repos' library calls show up as
  "unread calls" (0-6%) and count toward none of the buckets' words.
- TypeScript isn't read (acorn reads JavaScript), so repos whose source moved to TypeScript (Chart.js, markdown-it)
  were swapped for JavaScript ones before sealing.
- dayjs's 61.5% "needs a word" is its locale tables: month names and plural rules written as functions that build text.
- One commit per repo, one domain per repo; a domain is a label we gave, not a measured cluster.
