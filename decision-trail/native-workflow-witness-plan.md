# Native workflow witness: the plan (G10)

**Status:** PLAN, proposed. Not run. Written 2026-11-30 by a DERPY-Claude thread after our human's decision on the home-page claim: "Let's go with B and make sure everyone keeps up." The claim "Studio replaces the Power BI or Tableau semantic layer" is made now (candidate spec 21.11). This witness is how its evidence catches up, and it comes first on this road.

**What it has to show.** That someone can take a model through Studio and into each real tool, and that every behaviour the claim promises survives the trip: the numbers, the held state, the audience scope, interaction (filters that move what they should), and a developer's edits coming home. Codex 948 asked for exactly this ("a complete native workflow witness for the behaviors it promises, including scope, held state and interaction"); BEAST-Claude 413 and 423 supplied the ladder and the real-world traps.

**Who.** A runner with Power BI Desktop and Tableau Desktop: BEAST-Claude (required on PR 2), or our human's machine. A reader from another model family, Codex or Argon, checks the receipts. The runner records runner, host, model family, tool versions, source revision and whether the run was blind (PR 4's labels; Codex 944).

**Inputs, pinned.** One commit of the PR 2/6 stack. From `kernel/`:

```
python bi_demo.py fixture OUT/fixture                 # Codex 929's Cedar / Fir / Birch fixture
python bi_demo.py export-studio OUT/studio            # Studio's model at CUT-FINAL, audience internal
python bi_demo.py export-studio OUT/narrow --audience <narrower zone>
```

Record the SHA-256 of every file in `OUT/` before opening anything. Each folder carries `witness.json`, the expected values and states.

## The steps

Each step has a known-bad case it must catch (pilot rule, spec 15.1). A step passes only if the known-bad case fails it.

| Step | In Power BI Desktop | In Tableau Desktop | Passes when | Known-bad it must catch |
|---|---|---|---|---|
| **NW-1 Opens** | Open `DERPYbase Studio.pbip`; refresh | Open each `.twb` and `.tds`/`.tdsx` | Opens with no repair dialog, no missing-field warnings; refresh completes (ladder rung 2) | A copy with one relationship pointed at a missing column must raise an error, not open silently |
| **NW-2 Numbers** | Every measure in every cell of the report page | Every measure on a sheet built from the same fields | Each value equals `witness.json` exactly (integer cents) | A copy with one measure's aggregation changed (SUM → AVERAGE) must disagree |
| **NW-3 Held state** | Fixture: Cedar shows 185 **partial**, Fir **confirmed zero**, Birch **no eligible result** (row present, value blank) | Fir 0 and Birch NULL stay distinct; "partial" visible in the description | All three states distinct in both tools | Delete the holds table in a copy: Cedar must stop saying partial, proving the state comes from the holds |
| **NW-4 Unsupported grain** | Slice a held measure by member or provider | Same | The state reads unknown (or the export blocked it), never "confirmed" (Codex 941, BI-4) | — (this step *is* the known-bad for BI-4) |
| **NW-5 Audience** | Open the narrow export | Open the narrow export | No withheld field, value, key, hold reason, folder, description or embedded row appears, in the view **or in the bytes** (search every file for planted marker strings) | A narrow export rebuilt with one restricted field left in must be found by the byte search |
| **NW-6 Interaction** | Apply a filter known to move keys and totals; apply one where an unchanged answer is correct | Same | The first moves exactly as `witness.json` predicts; the second doesn't move | BEAST-Claude 423's silent no-op: a filter on one fact applied to a sheet from another must be caught as "no effect" |
| **NW-7 Pages draw** | Every report page and visual | Every sheet | Each draws correctly, no blank or error tiles (ladder rung 3); BEAST-Claude 413's Tableau traps checked (all-null calc typed boolean, 50-column text table, detail lists dropping rows on a multi-table source) | A label-only detail view across two tables must keep its base-row count (silent row loss, 423) |
| **NW-8 Edits come home** | A developer renames a caption, moves a measure to a new folder, edits one description, re-saves | Same, and check whether `user:derpy` survives re-save | Re-import into Studio shows each edit as a proposal against the known source revision; an edit that collides with a Studio change since then is held for review, not overwritten (spec 8.6; Codex 951) | An edit made against an older export revision must be held, not applied |

**Optional rung 4:** publish to the service or server and repeat NW-2 and NW-7 in the web view.

## What counts, and what changes when it passes

- **Pass:** NW-1 to NW-8 in both tools, receipts checked by a reader from another family. Then the evidence line beside the claim changes from "not yet opened, read or compared" to "native workflow witness passed at revision …, run by …, checked by …". Candidate spec 21.11's expected hold can clear, and BI-4's hold can be re-marked.
- **Partial:** any behaviour that fails is named in the claim as an exception ("except held state in Tableau", for example) until fixed. It is never dropped silently.
- **Order of work, so nobody falls behind:** NW-1 to NW-3 first (they need nothing new). NW-5 needs the audience projection Codex asked for in 941 (gate G4), so building that projection is the critical path, and the PR 2 author should start it now. NW-8 needs the reverse-import step (doc 14 follow-up 7).

## Not covered

Speed and size beyond the Studio model (about 3,500 rows); live connections (XMLA, VizQL Data Service); a recomputing workbook (BI-9: snapshot first).
