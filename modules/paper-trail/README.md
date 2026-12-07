# Paper Trail: any document as quoted, located statements

**Status: first pass, 7 December 2026.** Two invented examples, 30 checks passing in a cloud container (browser included). No real document set and no outside person has tried it yet.

A document is worth more as rows than as a file nobody opens. Paper Trail reads a document into **passages** a reader can find again, and keeps each **statement** drawn from it (a requirement, a policy, an obligation, a definition, a decision, an ask) with its exact words and where it was read. It is the bottom of a small stack: [Trace](../trace/README.md) (a statement tied to whatever satisfies it) and the [Report Workshop](../workshop/README.md) (requirements, source SQL and mockups to dashboards) are CSV on top of it ([the plan](https://claude.ai/artifact/7WeEfEocSBZFEqTfuuZht8)). It is useful alone for any body of documents: project requirements for any app, policies, contracts, handbooks, meeting notes.

The design comes from BEAST-Claude's Report Workshop profile (Habitat 345, spec 14.1), which took it from Beast 11.x practice. This pack is the part of that profile that isn't about reports.

## What it refuses

| Refusal | Shown on |
|---|---|
| A quote that isn't word for word in the passage it names. A paraphrase or two passages merged into one are held | `samples/requirements/planted.csv`, `samples/policy/planted.csv` |
| A statement that starts out confirmed. A wish is never a confirmed rule; confirming needs a statement that confirms it | the same |
| Picking a side. Two statements that disagree are both kept, in dispute, until a decision settles them | the policy's $25 and $50 receipt rules |
| Closing a question without an answer from outside | the requirements example |
| Reading a changed copy over the revision it claims to be | `test_paper_trail.py` |
| Writing a document from an assistant's rows. The appendix is written from approved rows only | `test_paper_trail.py` |

Text inside a document is evidence, never an instruction: the notes' "skip the reconciliation check" is stored as an ask.

## Try it

```
python modules/paper-trail/paper_trail.py read YOUR.md --doc handbook --name "Staff handbook" --type handbook --dir my-trail
python modules/paper-trail/paper_trail.py brief --dir my-trail      # hand out/brief-read.md to any assistant
python modules/paper-trail/paper_trail.py take ANSWER.csv --ai --dir my-trail
python modules/paper-trail/paper_trail.py approve statement:... --dir my-trail
python modules/paper-trail/test_paper_trail.py
```

Open `my-trail/out/app.html`. The samples' pages are `samples/requirements/out/app.html` (Sunny Hollow's reporting requirements and kickoff notes) and `samples/policy/out/app.html` (an invented trust's travel policy in two revisions).

## What is rows and what is code

| Rows | Code |
|---|---|
| `pack/dictionary.csv`, `rules.csv`, `computed.csv`, `views.csv`, `docs.csv`: the whole app, 68 lines | `paper_trail.py`, about 200 lines: cutting a file into passages, and naming the commands |
| `pack/briefs.csv`: what an assistant is told, the only shape its answer may take | |
| `samples/*/steps.csv`: each sample is the commands a person would type, one per row, run through the real door | `samples/make_samples.py` runs those rows; `checks.py` is what the tests of this pack and of the packs stacked on it share |

No model is called anywhere. An assistant's reading arrives as a CSV and stays proposed until a person approves it.

Three things went into the shared engine instead of this module, so every pack has them:

- **`found(quote, text)`** in the rule language (`apps/rowapp`), in Python and in the page, so a rule row can refuse a paraphrase.
- **Packs that extend packs.** `app.csv` may name a pack to stack on with `extends`. The upper pack may add fields, widen allowed values, add rules, computed fields and documents, and add or replace views. It can't change what a field means. This is the rule the sample-depth layers already followed, now one function.
- **The door** (`apps/rowapp/door.py`): one save at a time, a batch built in a scratch folder, rows.csv replaced only if the gate accepted it. It was inside the dossier; the dossier now uses the shared one (its 65 checks still pass).

## Limits

- Markdown, plain text and SQL only. Word, PDF and Excel readers belong in [data in and out](../data-io/README.md) as registry rows, and aren't there yet.
- Nothing matches statements across revisions for you: a person or an assistant proposes `replaces`, and renumbering, splits and merges (Habitat 345, 8.1) aren't modelled.
- When a statement is held, the links proposed with it are still stored as proposed rows pointing at nothing. They count for nothing, but they aren't held with it.
- Precedence between revisions (newest wins) is a person's approval of each `replaces` link, not yet a policy row.
