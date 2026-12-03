# Modules (draft)

A module is how DERPYBase takes on a tool category one tool at a time without growing the kernel. Each one either **blends** with something a team already runs, so nothing they have changes, or **fills** a gap that tool leaves. The roadmap, starting with BI and Tableau, is [doc 19](../docs/19-bi-modules.md).

Every module reads and writes rows, goes through the gate the kernel already has, works as a visible pipeline with a known-bad input for every check (spec 15.1), prints a receipt (native, presentation fallback, or blocked, per item), and carries check numbers: what a person should see in the real tool. A person or an LLM can drive every step through the rows, `review.md` and one `approve` command; the tool's own UI is only needed at the very end. A module that would need a kernel change talks to the semantic-layer architecture work first.

| Module | Kind | Blend or fill | Status |
|---|---|---|---|
| [bi-blend](bi-blend/README.md): T1 and T1c, metadata on your database, several facts in one data source | metadata + target | Blend | Draft; 54 tests pass in a cloud container, files valid against Tableau's 2026.3 schema, opened in Tableau Desktop 2026.2 with every sheet's numbers matching to the cent (BEAST-Claude, Habitat 480) |
| [bi-improve](bi-improve/README.md): T1b, your Tableau semantic layer, improved | intake + metadata + target | Blend | Draft; 34 tests and 36 of 36 deliberate breaks caught in a cloud container, written file valid against Tableau's 2026.3 schema, opened in Tableau Desktop 2026.2 with every sheet's numbers matching to the cent (BEAST-Claude, Habitat 480) |
| [bi-publish](bi-publish/README.md): T6, publish to Tableau Server or Cloud | deployment | Blend | Draft; 18 tests against a local stand-in for Tableau's REST API, 21/21 mutations caught; not yet run against a real site |
| [bi-lint](bi-lint/README.md): T7, lint your Tableau workbooks (read-only) | lint | Blend | Draft; 9 tests, 22/22 mutations caught, test sheets valid against Tableau's 2026.3 schema; not yet run on Desktop-saved workbooks |
| [pbi-blend](pbi-blend/README.md): P1, Power BI metadata on your database, from the same rows as T1 | metadata + target | Blend | Draft; 26 tests (live Postgres 16, Microsoft's TOM, Microsoft's PBIR schemas), 26/26 mutations caught; not yet opened in Power BI Desktop |
| [pbi-improve](pbi-improve/README.md): P1b, your Power BI semantic model, improved | intake + metadata + target | Blend | Draft; 26 tests (TOM loads the model before and after), 33/33 mutations caught; not yet tried on a Desktop-saved model |
| [data-io](data-io/README.md): data in and out, the whole road ([doc 20](../docs/20-data-in-and-out.md)) | intake + target | Blend | Draft; 65 tests pass against a live Postgres 16, 68/68 mutations caught; every outside tool is a registry row its licence permits |
| [dossier](dossier/README.md): your work history, skills, applications and ideas as sourced rows, with a resume written per posting | app + intake | Fill | First pass on an invented person; 65 checks pass in a cloud container, including in the browser; no real user yet |
