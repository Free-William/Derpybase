# T1b · Your Tableau semantic layer, improved (draft)

**A blend module.** Most Tableau teams already have a semantic layer: their published data sources. DERPYBase reads one, keeps it as rows with **every Tableau field name kept**, shows it as pictures (the model, what's described and what isn't, what's in the way), proposes the rest from the semantic layer we hold for the same database and from plain rules, lets a person or an LLM fill in what's left, and writes **the same file back** with the approved metadata. Workbooks refer to fields by name, so every workbook built on it keeps working.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-02 in a Claude Code cloud container, not the team's sandbox. Roadmap: [doc 19](../../docs/19-bi-modules.md), which also lays out the whole seven-step loop this module starts. Invented data (a team-built "Claims (Heronwood)" source in `team_source.py`, numbered captions and flat folders as teams build them). The written file passes Tableau's 2026.3 schema and `tools/bi-check/tableau_shape_check.py`, and it **opened in Tableau Desktop 2026.2** with every sheet's numbers matching to the cent and the team's sheets still working after Replace Data Source (BEAST-Claude, Habitat 480; what that run found is in [STATUS.md](../../STATUS.md)). Desktop-local until T6: a person opens and publishes the result.

![Four scenes: the data source today, our semantic layer, plain rules, an LLM filling the rest](../../docs/images/bi-improve-your-tableau-semantic-layer.gif)

Open [`improve.html`](improve.html): the strip across the top is the seven-step loop with each step marked built, partly built or planned (hover a step for what does it). Below it, the team's data pane today on the left, ours in the middle (toggle each origin of proposals on and off), and the same data source after on the right, switchable between **Tableau** and **Studio**. Hover any field to see what changed and who proposed it. A 1280×760 video: [`docs/videos/bi-improve-your-tableau-semantic-layer.mp4`](../../docs/videos/bi-improve-your-tableau-semantic-layer.mp4).

## The pipeline

| Step | Command | Writes | Check (known-bad input in `test_improve.py`) |
|---|---|---|---|
| 1. Read | `improve.py read FILE OUT [--datasource NAME] [--ours metadata.csv --url DB]` | `rows.csv` (their facts, origin `tableau`, approved: it's their own) | Reads `.tds`, `.tdsx`, `.twb`, `.twbx`, including the feature-flag tags Desktop 2020.2 and later write (`_.fcp…object-graph`). Every field: Tableau name, caption, kind, formula, folder, description, value labels, the database column it reads; plus tables, relationships, drill paths, order. A workbook connected to a *published* data source is refused with the reason: improve the downloaded `.tdsx` instead |
| 2. Issues | (same) | `issues.md` | Number prefixes used to sort, no or thin description, database names showing, a ratio summed (read from the shared `L1` row in [`../bi-lint/rules.csv`](../bi-lint/rules.csv)), internal calculation names, a key shown twice, A to Z order, no drill paths |
| 3. Propose | (same) | rows appended, `proposed`; `review.md` | Our layer first (with `--ours`), then plain rules: a sort prefix ("01 Payer", "1. Measures", never "30 Day Readmits") becomes order, a database name becomes a readable caption ("Service Month"), a key listed twice is told apart by its table. Hiding a copy is proposed only for a true duplicate (the same column on both ends of a relationship) the team hasn't filed in a folder, and says to check workbooks first. A summed ratio is flagged in its description, not fixed: the formula is the team's. Each row carries its origin |
| 4. Fill | `improve.py accept fill.csv rows.csv` | rows appended, origin `fill`, `proposed` | `fill.csv` lists what's still blank, for a person or an LLM. Row-level security calculations (`USERNAME()`, `ISMEMBEROF()`…) are left out, formula and all. Every value is checked by type (hidden is true or false, position a number, value labels a JSON object); a wrong one is skipped and named. What comes back is a proposal like any other |
| 5. Write | `improve.py approve rows.csv SUBJECT [ATTR]` or `approve-all rows.csv [--origin O] [--kind captions descriptions pane hides]`, then `improve.py write FILE rows.csv OUT` | The same file, same container and name; `receipt.json`; `change-note.md` for the data steward | Only caption, description, folder, hidden, position and value labels can change; anything else is refused. Refused too: a duplicate caption, hiding a field a sheet in the same workbook uses, and any change to a field name, calculation, type, role, connection or relationship in **any** data source in the file. The data pane is edited in place: sets, groups, drill paths and folder settings nobody moved stay. Nothing approved gives the file back byte for byte; otherwise a `.tdsx` streams its extract across untouched, and line endings and byte-order mark are kept |

Approving in groups is the point: a team can take our layer's descriptions, look at the plain rules separately, and read what an LLM wrote before any of it reaches Tableau. `approve-all` takes captions, descriptions and the pane by default; **hides only when asked for by name**, because a hidden field shows as an error in every sheet that uses it.

## Publishing it back

`change-note.md` lists every new caption (axis titles, filter cards and legends change with them), every hidden field, and the steps:

1. Open the file in Desktop and enter the database sign-in (the file carries none).
2. Publish to the same project under the **same data source name**, Overwrite on. Server matches on that name, not the file name; you need to own the data source or lead the project.
3. Re-embed or re-enter credentials as before; check its certification afterwards.
4. To undo, the data source's revision history keeps the version before.

If the source has an extract made with "Hide all unused fields", newly hidden fields leave it at the next full refresh; the receipt warns when that can happen.

## What it can't do yet

- **Straight from Server or Cloud:** today it reads a downloaded file. Pulling through Tableau's REST API, a downstream-impact report from the Metadata API before any hide or caption change, and reading and writing Catalog descriptions come with T6.
- **Folder order:** Desktop lists folders A to Z whatever the file says, so folder names have to read well that way. Fields are ordered inside each folder; whether Desktop honours that custom order for a published source is in the Desktop kit.
- **Folders deeper than one level:** Tableau's format doesn't hold them. Studio shows them; Tableau gets "Cost / Paid" and drill paths inside folders (doc 19 section 6).
- **Real Desktop files:** the tests cover the shapes Desktop writes (feature-flag tags, unindented files, CRLF, extracts), built by hand. Files downloaded from two Desktop versions are the next check.
- **Calculations:** they're read and shown, never rewritten. A summed ratio gets a caveat in its description; fixing the formula is the team's call.
