# Modules (draft)

A module is how DERPYBase takes on a tool category one tool at a time without growing the kernel. Each one either **blends** with something a team already runs, so nothing they have changes, or **fills** a gap that tool leaves. The roadmap, starting with BI and Tableau, is [doc 19](../docs/19-bi-modules.md).

Every module reads and writes rows, goes through the gate the kernel already has, works as a visible pipeline with a known-bad input for every check (spec 15.1), prints a receipt (native, presentation fallback, or blocked, per item), and carries a witness: the numbers a person should see in the real tool. A module that would need a kernel change talks to the semantic-layer architecture work first.

| Module | Kind | Blend or fill | Status |
|---|---|---|---|
| [bi-blend](bi-blend/README.md): T1, metadata on your database | metadata + target | Blend | Draft; tests pass in a cloud container, not yet opened in Tableau Desktop |
