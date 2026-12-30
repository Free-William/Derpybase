# Doc truth: the docs say what we decided last

Docs drift when the work moves faster than the pages. This tool keeps the stable docs in step with the decisions
that replaced older approaches. Every decision is a row, every stale phrasing it replaced is a pattern, and where a
claim can be tied to the rows behind it, a tie checks those rows directly, so the same drift can't come back.

```
python3 tools/doc-truth/truth.py            # check every doc in scope; nonzero on any problem
python3 tools/doc-truth/truth.py --watch    # also print patterns on watch (waiting on an open change)
python3 tools/doc-truth/truth.py --unlink FILE...   # old pull request links become plain "PR N"
python3 tools/doc-truth/test_truth.py       # the checker's own tests, then the live check
```

## The rows

| File | One row is | Checked by |
|---|---|---|
| [`rows/truths.csv`](rows/truths.csv) | a decision that holds today: what it says, what it replaced, when, who decided, and the rows it lives in | every row has its text, date and source |
| [`rows/patterns.csv`](rows/patterns.csv) | wording the decision replaced, as a regular expression; `enforced` fails the run, `watch` waits on an open change | each names a real truth and compiles; a claim wrapped onto the next line of a paragraph is caught too; tests hold a stale and a current line for each |
| [`rows/ties.csv`](rows/ties.csv) | a claim tied to the rows it rests on: a rows file, a row selector and what the row must say | the selected rows meet it |
| [`rows/register.csv`](rows/register.csv) | one stale claim found: file, line, claim, the truth it broke, who found it, and what happened (`fixed`, `rows-fixed`, `routed`, `kept`, `frozen`, `open`) | ids are unique; a routed, kept, frozen or open row says why or where it went |
| [`rows/quotes.csv`](rows/quotes.csv) | a number a doc quotes from measured rows (the kernel suite's tests, checks and breaks): file, pattern, source rows and columns | every number in the pattern is captured and equals its row; when a suite grows, `truth.py --sync` rewrites the quotes from the rows, and refuses (changing nothing) if a quote row is unsafe |
| [`rows/scope.csv`](rows/scope.csv) | a glob of docs that must agree: front pages, pages, docs, module READMEs, spec, installer | |
| [`rows/frozen.csv`](rows/frozen.csv) | a glob of records left exactly as written: evidence, findings, runs, dated stories, bundles built elsewhere | |
| [`rows/pr-links.csv`](rows/pr-links.csv) | a pull request number on this repository that a doc may link to | |

Every link to a heading in this repository's markdown, from the docs in scope and from `site/*.html`, must land on a
heading that exists (GitHub's anchor rules, repeated headings included), so a renamed section can't strand its links.

## How a fix goes

1. A new decision gets a `truths.csv` row first, with its source.
2. The wording it replaces gets a pattern, and a stale and current pair in `test_truth.py`.
3. Each hit is fixed where the text is made: a generator's rows or code when the doc is generated
   (`pages/build.py`, `docs/gallery/build_gallery.py`, `derpish.tier_readme`, `tools/regen_bundles.py`), the doc
   itself otherwise. Each find is a `register.csv` row.
4. A claim is stated as what passes, scoped exactly. When a gap is real, it goes to STATUS or a tracking row, not
   into the same sentence as the claim. When the gap is one the whole field shares, the doc first says we meet what
   others do, then names the gap as field-wide and in progress (truths DT13 and DT15).
