# T1b · Your Tableau semantic layer, improved (draft)

**A blend module.** Most Tableau teams already have a semantic layer: their published data sources. DERPYBase reads one, keeps it as rows with **every Tableau field name kept**, shows it as pictures (the model, what's described and what isn't, what's in the way), proposes the rest from the semantic layer we hold for the same database and from plain rules, lets a person or an LLM fill in what's left, and writes **the same file back** with the approved metadata. Workbooks refer to fields by name, so every workbook built on it keeps working.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-02 in a Claude Code cloud container, not the team's sandbox. Roadmap: [doc 19](../../docs/19-bi-modules.md), which also lays out the whole seven-step loop this module starts. Invented data (a team-built "Claims (Heronwood)" source in `team_source.py`, numbered captions and flat folders as teams build them). The written file passes Tableau's 2026.3 schema and `tools/bi-check/tableau_shape_check.py`, but **hasn't been opened in Tableau Desktop** yet. Desktop-local until T6: a person opens and publishes the result.

![Four scenes: the data source today, our semantic layer, plain rules, an LLM filling the rest](../../docs/images/bi-improve-your-tableau-semantic-layer.gif)

Open [`improve.html`](improve.html): the strip across the top is the seven-step loop with each step marked built, partly built or planned (hover a step for what does it). Below it, the team's data pane today on the left, ours in the middle (toggle each origin of proposals on and off), and the same data source after on the right, switchable between **Tableau** and **Studio**. Hover any field to see what changed and who proposed it. A 1280×760 video: [`docs/videos/bi-improve-your-tableau-semantic-layer.mp4`](../../docs/videos/bi-improve-your-tableau-semantic-layer.mp4).

## The pipeline

| Step | Command | Writes | Check (known-bad input in `test_improve.py`) |
|---|---|---|---|
| 1. Read | `improve.py read FILE OUT [--ours metadata.csv --url DB]` | `rows.csv` (their facts, origin `tableau`, approved: it's their own) | Reads `.tds`, `.tdsx`, `.twb`, `.twbx`. Every field: Tableau name, caption, kind, formula, folder, description, value labels, the database column it reads; plus tables, relationships, drill paths, order |
| 2. Issues | (same) | `issues.md` | Number prefixes used to sort, no or thin description, database names showing, a ratio summed, internal calculation names, a key shown twice, A to Z order, no drill paths |
| 3. Propose | (same) | rows appended, `proposed`; `review.md` | Our layer first (with `--ours`), then plain rules: a prefix becomes order, a database name becomes a readable caption, the second copy of a relationship key is hidden. Each row carries its origin |
| 4. Fill | `improve.py accept fill.csv rows.csv` | rows appended, origin `fill`, `proposed` | `fill.csv` lists what's still blank, for a person or an LLM. What comes back is a proposal like any other |
| 5. Write | `improve.py approve rows.csv SUBJECT [ATTR]` or `approve-all rows.csv --origin O`, then `improve.py write FILE rows.csv OUT` | The same file, same container and name; `receipt.json`, `review.md` | Only caption, description, folder, hidden, position and value labels can change; anything else is refused. Refused too: a duplicate caption, any change to a field name, calculation, connection or relationship. Nothing approved gives the file back byte for byte. A `.tdsx` keeps its extract and other members byte for byte |

Approving one origin at a time is the point: a team can take our layer's descriptions, look at the plain rules separately, and read what an LLM wrote before any of it reaches Tableau.

## What it can't do yet

- **Straight from Server or Cloud:** today it reads a downloaded file. Pulling through Tableau's REST API and writing Catalog descriptions come with T6.
- **Folders deeper than one level:** Tableau's format doesn't hold them. Studio shows them; Tableau gets "Cost / Paid" and drill paths inside folders (doc 19 section 6).
- **Calculations:** they're read and shown, never rewritten. A summed ratio gets a caveat in its description; fixing the formula is the team's call.
