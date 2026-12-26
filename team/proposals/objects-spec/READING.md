# Reading the spec before the suite (objects-spec fork)

Written **before** opening any file under `semantic-layer/ux/suite/` (other than its folder listing), so the
design below is drawn from the DERPYBase way rather than from the competitor-shaped code. Every quote names its
file and line or section at master `c7252f3`. Labels: *observed* (read here), *inferred* (my reasoning),
*held* (not settled by what I have).

## 0. One thing the brief named that isn't there (held)

The brief asks me to read "the newest rules P46 and P47" in `modules/process-log/PROCESS.md`. At `c7252f3` the
log ends at **#36, P45** ("Latest: **#36** (2026-12-15)"), and `grep -rn "P46\|P47"` finds them only as probe ids in
`testing/usability/probe_map.csv` (export slides and PDF), which are unrelated. *Held:* I don't invent their text.
The owner's words relayed with the brief ("consult the DERPYBase spec before copying a competitor's structure;
assume their foundation is flawed and overcomplicated; beat them on elegance and feature richness; data first,
code last") are treated as the intent those rules would carry, and are quoted as the owner's words, not as P46/P47.

## 1. Principles that bear on "one object concept"

| # | Principle (quoted) | Where | What it means for the suite (inferred) |
|---|---|---|---|
| R1 | "**Each funnel is one simple tall table.** The four core tables are **views** of the store: **Header:** rows that say what kind of thing an entity is. **Values:** rows whose object is a value. **Relationships:** rows whose object is another entity. ... **Dictionary:** rows whose subject is an attribute. Metadata about attributes is ordinary data" | spec merge 5, §1, lines 177-181 | There is exactly one row shape: *(entity, attribute, value)* plus the fixed columns. "What kind of thing it is" is itself a row (`kind`). A calc, a set, a sheet and a dashboard are not different file formats; they are entities of different kinds. |
| R2 | "universal facts about every row are fixed columns, not rows about rows: **identity, time, status, came from, origin and approval.**" | §2, C5 made precise | Every object row carries origin and approval the same way. Per-feature files each re-inventing `status`/`note` columns is the thing to collapse. |
| R3 | "**C5 Relationships are things,** each with a kind that has its own dictionary entry." and "a relationship's identity is from, kind and to ... qualifiers on it (weight, time, meaning) are rows about that identity" | §2 table and C5 | Nesting (a sheet *in* a dashboard, a field *in* a folder, a member *in* a group) and connection (a calc *reads* a field, a set *filters* a sheet) are both edges with a kind. The "connective tissue" the owner asked about is edges, and an edge is an object too (fractal: it can have rows about it). |
| R4 | "**C3 The dictionary is the gate.** A value enters only if its attribute is defined well enough" and "Changes to the dictionary itself also cross the gate" | §2, §4.1 | Every attribute an object row uses must have a `term:` entry. The object store must be checkable against its own dictionary, in code (a check that can fail). |
| R5 | "**C4 The store is fixed; every spin-off is generated, checked against the store, and replaceable.**" and 8.6: "A spin-off known to be edited outside is marked **diverged**" | §2, §8.6 | The per-feature CSVs the suite reads today should become *spin-offs* of the object store (or disappear). If a spin-off is kept for old code, it's generated and checked, never hand-edited. Page state a person changes (sheets, dashboards) is the "spin-off people edit" case: its edits come home as rows. |
| R6 | "**Origin and approval on every row** ... origin: `observed`, `inferred`, `inherited` (from a versioned policy, a source or a zone), or `supplied`" | §2 | A behaviour an object gets *from its kind* is origin `inherited`. A behaviour listed on the object itself is `supplied`. The distinction the brief wants measured (by kind/inheritance vs listed per holder) is literally the spec's origin column. |
| R7 | "**Standing rules and scoped overrides** ... Represent the default rule, the scoped exception and their relationship as versioned records. Name the target, grain and precedence policy ... Refuse cycles before admission. Declare whether each rule has one parent or whether multiple parents are allowed, and resolve competing parents explicitly." | §2, last paragraph (proposed, Neon 379; Codex 869) | This is the spec's inheritance rule. Kinds form a parent chain (`isa`); a kind's behaviours are the standing rule; an object's own row is the scoped override; precedence is "nearest wins"; cycles are refused; one parent per kind (declared). |
| R8 | "So a person *authors* almost nothing on the default path. They *approve* ... and *see* the effective defaults in the same digest. Inherited defaults are versioned policies, not facts." | §4.3 | Objects should carry only what differs from their kind. The UI shows the *effective* behaviours with each one's origin (inherited from which kind, or supplied). |
| R9 | "The meta-dictionary is a short list of metadata keys ... A seed of meta-keys is fixed ... Everything else can be extended. Module additions use a prefix (`local.<module>.`)" | §4.1 | Suite-only attributes take a prefix (`local.suite.` in principle). *Inferred:* inside the suite's own row files, a bare attribute name is read as `local.suite.<name>` so the files stay readable; the dictionary says so. |
| R10 | "## 9. The process is data ... Because everything lives in one tall store, the process is itself data, connected by relationships ... 'which outputs depend on this rule?' become ordinary queries." | §9 | "What uses this calc?" and "what breaks if I delete this group?" must be a walk over edges, not code per feature. |
| R11 | "A module adapts DERPYBase to a domain **with data, not code:** entity and relationship kinds, each with a dictionary entry; `local.<module>.` meta-keys; check rows ... **Code a module turns out to need is a finding**" | §13 | The suite is a pack (CM-3). Kinds and edge kinds go in rows with dictionary entries; any JS that only exists to read one feature file is a finding to remove. |
| R12 | "**18.1 The model is rows (SL-1).** Fields, roles, grain, additivity ... are the dictionary and relationship rows the store already keeps. The new pieces are rows too: surfaces, pairing edges (`use_with`, `needs`, `avoid_with`), hierarchies (`hierarchy_parent`), display paths (`in_folder`)" | candidate-semantic-layer.md §18.1 | Hierarchies are `hierarchy_parent` edges, folders are `in_folder` edges, pairings are edges with a reason. The suite's hierarchy/folder/pairing files map onto these names, not onto Tableau's. |
| R13 | "The tall store is the only source of truth ... Three things connect them, all rows: **keys** ..., **context** ... and **relationships** ... There is no cube object" | candidate 18.13 | No object kind needs a special container format. "Context" (meaning, notes, sensitivity) attaches to an object the same way for every kind. |
| R14 | "Studio is not the spec and holds no meaning of its own: a fact Studio shows is a row the core holds." | candidate-core-and-modules.md CM-5 | Page state in JS (sheets, dashboards, overlays, board layouts) is meaning held by the viewer. It should be rows. |
| R15 | "Every view the default viewer draws ... is described in the spec by the rows it reads, the result states it shows and the refusals it makes, so that a different viewer could draw the same thing from the same rows." | CM-2 | The objects view must be drawable from the rows alone: each object's tiny graph is its edges, nothing computed in hidden code. |
| R16 | Kernel row shape: `store (entity, attr, value, source, origin, approval, approved_by, valid_from, valid_to, learned_at, superseded_at, ...)`; "a link is an `edge:` entity with from, kind, to and rule rows"; "Terms are `term:<attr>` rows admitted through the same gate" | kernel/derpybase_mini.py lines 70-116; kernel/README.md, C3 and C5 rows | The object rows should be shaped so they can be staged through `derpybase_mini.admit()` unchanged: `entity,attr,value,origin,approval` plus edges as `edge:` entities with `from/kind/to`. The kernel is the source of truth for whether the rows pass the gate; the suite's check should actually run them through it. |
| R17 | The studio bridge already does this for the semantic model: "puts the drafted dictionary through the kernel's gate as ordinary rows: term:, field:, note:, kind: and edge: entities, using the local.sem.* meta-keys" | semantic-layer/ux/studio_bridge.py docstring, lines 5-10 | Precedent on our own ground: field objects as `field:` entities, folders as `in_folder` edges, kinds as `kind:` entities. Reuse those prefixes and edge names (C8: one meaning, one key) instead of inventing new ones. |
| R18 | "**C8 One meaning, many fields:** one shared key, one check, one dimension." and §13 limit 3 "A module reuses core meta-keys where the meaning is the same" | §2, §13 | Where the suite's files say `caption`, `label`, `name`, `title` for the same meaning, one attribute name wins. |
| R19 | P44: "every object says what it is with varied cues (shape, icon, colour, motion, words on hover), and every semantic source shows where it came from with its metadata and context" | PROCESS.md P44 | The objects view gives each object a glyph by kind, its origin and approval, and its own small graph (what it's in, what it holds, what it reads, what reads it, what it can do and from where). |
| R20 | U6: "rules, behaviour and config are rows per the DERPYBase spec, with code only where rows truly can't do it." U5: "never less than Tableau or Power BI, and nothing nested more deeply." U8: "a matched baseline is the floor" | PROCESS.md | Behaviours by kind are rows. The redesign must not lose any feature the parity tests check, and should name what goes above the competitor's model. |
| R21 | "Tree or document: Path, parent, cardinality, ordering" (spin-off meta-keys) | §5 table | Nesting needs ordering as well as parent; a containment edge carries `seq` (an edge qualifier, C5). |
| R22 | "**C6 Replace and archive, never fix in place.**" | §2 | Out of scope for a browser suite's session state, but the object rows keep `origin`/`approval` so they can enter a store that applies C6. *Held:* whether in-session UI edits need history. |

## 2. The answer to the owner's question, as the spec would give it (inferred)

> "do all the little individual objects have the same foundation but contain a hierarchy of other connective
> tissue ... a nesting doll or a fractal perspective?"

**Both, and they are the same thing.** By R1-R3 every object is an entity with rows of one shape; by C5 the
connective tissue is edges, which are entities too, so they have rows about them (a fractal: zoom into a link and
it's another object). Containment (sheet in dashboard, field in folder, member in group) is one edge kind among
others, which gives the nesting doll. Behaviours and rules come from the object's **kind**, through a parent chain
of kinds (R7), so an object inherits nearly everything and supplies only its exceptions (R8). The UX role, the
connections, the data and the schema are not four layers of different stuff: they are four *kinds of edge* around
one entity.

## 3. What the spec does not say (expected gaps, to check against the code)

- **Kind inheritance (`isa`)**: R7 covers rules with parents, but the spec has no "kind has a parent kind" row,
  no precedence wording for behaviours, and doesn't say whether an instance may *remove* an inherited behaviour.
- **Containment as a named edge kind**: `hierarchy_parent` (18.1) and `in_folder` are special cases; the spec has
  no general `in` / `part_of` edge with an order qualifier.
- **Interface state as rows**: CM-5 says Studio holds no meaning, but nothing says how layout (positions, sizes,
  which sheet is on which dashboard) is stored, or whether it's a spin-off (8.6) or data.
- **Behaviour/affordance rows**: what you can *do* to an object (drill, sort, swap, keep-only) isn't a spec concept.
  The closest are section 9's "process is data" and 13's "spin-off templates".
- **A bare attribute inside a module file**: 4.1 asks for `local.<module>.` prefixes; nothing says a module's own
  files may elide the prefix.
