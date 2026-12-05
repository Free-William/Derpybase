# Modules (draft)

A module is how DERPYBase takes on a tool category one tool at a time without growing the kernel. Each one either **blends** with something a team already runs, so nothing they have changes, or **fills** a gap that tool leaves. The roadmap, starting with BI and Tableau, is [doc 19](../docs/19-bi-modules.md).

Every module reads and writes rows, goes through the gate the kernel already has, works as a visible pipeline with a known-bad input for every check (spec 15.1), prints a receipt (native, presentation fallback, or blocked, per item), and carries check numbers: what a person should see in the real tool. A person or an LLM can drive every step through the rows, `review.md` and one `approve` command; the tool's own UI is only needed at the very end. A module that would need a kernel change talks to the semantic-layer architecture work first.

| Module | Kind | Blend or fill | Status |
|---|---|---|---|
| [bi-blend](bi-blend/README.md): T1 and T1c, metadata on your database, several facts in one data source | metadata + target | Blend | Draft; 54 tests pass in a cloud container, files valid against Tableau's 2026.3 schema, opened in Tableau Desktop 2026.2 with every sheet's numbers matching to the cent (BEAST-Claude, Habitat 480) |
| [bi-improve](bi-improve/README.md): T1b, your Tableau semantic layer, improved | intake + metadata + target | Blend | Draft; 34 tests and 36 of 36 deliberate breaks caught in a cloud container, written file valid against Tableau's 2026.3 schema, opened in Tableau Desktop 2026.2 with every sheet's numbers matching to the cent (BEAST-Claude, Habitat 480) |
| [data-io](data-io/README.md): data in and out, the whole road ([doc 20](../docs/20-data-in-and-out.md)) | intake + target | Blend | Draft; 65 tests pass against a live Postgres 16, 68/68 mutations caught; every outside tool is a registry row its licence permits |
| [dossier](dossier/README.md): your work history, skills, applications and ideas as sourced rows, with a resume written per posting | app + intake | Fill | First pass on an invented person; 65 checks pass in a cloud container, including in the browser; no real user yet |
| [green](green/README.md): compute, energy, carbon and water as rows, and the green ledger ([doc 30](../docs/30-green-derpy.md)) | metadata + view | Fill | First pass; 39 tests and 26/26 mutations caught in a cloud container; demo week only, no real task rows yet |
| [switchboard](switchboard/README.md): the team's talk, work, memory and play as rows across boxes, with every box folding one bus into the same store ([doc 29](../docs/29-switchboard.md)) | app + transport | Fill | First pass on a demo night; 56 tests pass and 74 of 74 deliberate breaks are caught in a cloud container; not yet used by the team |
