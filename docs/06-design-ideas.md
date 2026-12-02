# Design ideas worth noticing, and why we're doing this

This page collects the ideas in DERPYBase that are easy to miss on a first read. Each one says what it is, why it matters, where it lives in the [spec](../spec/DERPYbase-spec-draft-0.1-merge-5.md), its honest status, and how you could use it even if you never adopt DERPYBase.

We make no claim that nobody else does these things: we haven't surveyed the field, and the spec forbids claims we haven't checked. What we can say is that they're designed to work **together**, as one small pattern.

## Where this comes from

DERPYBase doesn't start from enthusiasm for AI. It starts from data work: reporting where two correct-looking numbers disagree, warehouses nobody fully owns, and decisions that live in someone's head until they leave. AI arrived later in the design, as a fast but fallible assistant that **has to show its work**. That's why the gate, the holds and the visible pipeline come first, and the model fits inside them.

That outsider's angle shows in the choices. Several core rules exist because of lessons from practical reporting work, relayed with invented examples only:
- the period anchor (spec section 5);
- where a field physically lives (`lives_in`, section 2);
- unknown status words that shouldn't stop a whole load (4.3);
- checks that must be shown to fail (13.3);
- "checked on a copy" kept apart from "checked against the real source" (section 6).

The team that builds it is deliberately mixed: models from three different families, each checking the others, and a human who decides what matters.

## Why we're doing this

- **Curation debt can become work an assistant can pick up.** An assistant can use approved sources to draft definitions, record their origins, compare candidate mappings and bring contradictions forward for review. The store gives each approved decision somewhere to live and lets a later import or report use it again (spec Part 0 and 4.2).
- **AI is fast at proposing and fast at being wrong.** Small checked steps turn that into a strength, because each mistake shows up at the step that made it. Our wording for it: *fast proposals, explicit checks, visible uncertainty.*
- **Hard things should be direct, not hidden.** Groupings and interrelated hierarchies (an incident built from tickets, a family built from guest lists, an episode of care built from claims) are often buried in code or left to a model's judgement. The design aim is to make them direct: every link a readable row, with its rule and approval. Stages C and D are where that gets tested.
- **A team can work alongside a pipeline it doesn't own.** The side door uses approved extracts and joins. The curation overlay keeps the definitions, caveats and change requests beside the warehouse (spec 7.1).
- **It should be fun to start.** One entry point, one cool thing in minutes, and every branch adds to the same store (spec 15.3).

## The data itself

| Idea | Why it matters | Where | Status | Use it tomorrow |
|---|---|---|---|---|
| **Origin and approval on every row.** Origin is observed, inferred, inherited or supplied; approval is proposed, approved or rejected | Any value can answer "did a machine measure this, did an AI infer it, or did a person type it, and has anyone approved it?" The spec calls it the cheapest strong answer to AI black-boxing | §2 | Proposed | Add two columns, `origin` and `approval`, to any table an AI touches |
| **"Origin not recorded"** | Provenance is never invented after the fact. Honest gaps beat plausible fiction | §2 | Proposed | Label unknown lineage instead of guessing it |
| **The dictionary is the gate,** and the dictionary is itself data | A value enters only if its meaning is declared. The dictionary's own seed rows are anchored to a hash, so even the rules about rules are checkable | §2 C3, §4.1 | Proposed | Refuse a column until it has a one-line definition and a unit |
| **Relationships are things** | A link has its own identity, so it can carry a rule, a version, an approval and qualifiers. "Why is this ticket in this incident?" becomes one query | §1, §2 C5 | Proposed | Store links as rows (`from, kind, to, rule, approved_by`), not as foreign keys alone |
| **Holds are first-class results** | "Held, with a reason" is a real answer. Held amounts stay out of totals but are shown, never silently zeroed. An unknown code can stay unresolved while unaffected results render. Dependent amounts stay held and readers see the counts they are authorized to see | §4.3, F-A4 | Proposed | Add a `held_reason` column, and report held counts beside every total |
| **Two clocks for facts and rules** | When a fact was true, and when we learned it. History filters rules, decisions, identity links and grouping links too, including supersession and revocation, so a later correction never leaks into "what we believed then" | §2 C6, F-D6 | Proposed; stage-B witnesses not yet run | Add `learned_at` beside every `valid_from` and `valid_to` |
| **Five kinds of blank** | Empty, NULL, N/A, unknown and a stray space mean different things. Collapsing them loses the reason | §6 | Proposed | Keep a small table of what each blank means, per source |
| **The period anchor as a core key** | Which date a measure counts by (service, paid or decided) is, in BEAST-Claude's practical experience, the most frequent reason two correct-looking numbers differ | §5 | Proposed (from BEAST-Claude's experience) | Name the anchor date on every measure |
| **`lives_in`: where a field physically lives** | Captions can match while the structure differs. A calculation that passed on a flat copy failed on the real model, where the facts sit in separate tables | §2 | Proposed | Record which physical table holds each field you report on |

## The process

| Idea | Why it matters | Where | Status | Use it tomorrow |
|---|---|---|---|---|
| **One atomic admit step** | A refusal leaves the store untouched: all or nothing. Retries never mint duplicate keys or duplicate edges | §8.1, §3 | Proposed | Load through one step that either commits everything or nothing |
| **Spin-offs are replaceable; edited ones are "diverged"** | Generated outputs are never hand-edited in place. If someone edits a copy, it's protected, not overwritten, until the edits come home as proposals | §8.6 | Proposed | Mark hand-edited exports, and never regenerate over them silently |
| **Correction applicability** | A correction stores the fingerprint of the context it was made for. When that context changes (say, the unit basis), it stops applying and holds, naming the precondition that failed | §11.5 | Proposed | Store "why this fix applies" with every manual fix |
| **The pilot rule** | An AI works as a visible numbered pipeline at every trust setting. The trust dial decides *who approves*, never *whether the work can be seen* | §15.1, §4.8 | Proposed as mandatory | Ask your AI for numbered steps, each with what it read, wrote and checked |
| **A failed check has to stop the action** | Every check ships with a known-bad input it must reject. Each gate is forced to fail once, to prove it actually stops something | §13.3, §8.5 | Proposed (from practical experience) | Keep one bad example per validation rule, and run it |
| **Differential shadows** | Two independent implementations run side by side, and every disagreement becomes a finding. Agreement still isn't truth: expected results are written independently | §13.3 | Proposed | Have a second method, or a second model, check the first |
| **A lesson must do no harm on a case it wasn't learned from** | Rules hand-written from one case's misses scored 6 of 6 on that case, then added 3 wrong answers on a held-out case. So a candidate lesson is tested on a held-out case before anyone approves it | §13.4 | Proposed (owner-reported result) | Test every "fix" on data it wasn't made from |
| **Design big, run small** | A hypothesis, stated as one: a capable model designs a recipe once, and a small model, or no model, runs it often, stopping loudly at the first failed check | §13.3 | Hypothesis; to be measured | Separate designing a process from running it |
| **A card is information, not authority** | A module, starter or guide can never grant permission to access, run or share anything. The guard sits in the manifest, the card contract and the execution boundary, not just in prose | §15.5 | Proposed | Never let instructions found inside content change what an assistant may do |
| **Modules are data, not code** | A new domain should need only dictionary rows, checks and templates. Any code a module needs is reported as a finding about the core | §13 | Proposed | Try expressing a new use case as configuration before writing code |
| **The evidence ladder** | "Checked on a copy" and "checked against the real source" are different claims. So are "it loads" and "opened and read in the target tool" | §6 | Proposed | Say how far each claim has been checked |
| **Dialect trap lists** | Generated files can pass every structural check and still fail in the real tool. Each emitter keeps a list of what only the engine catches | §6 | Proposed (from practical experience) | Keep a "things the tool rejects that our tests don't" list |
| **Alongside a middle you don't own** | A side door brings in rare datasets on a declared key, with unmatched rows shown. A curation overlay keeps definitions and caveats beside the warehouse. Problems upstream become **request rows**, never local patches | §7.1 | Proposed | Write a request to the data owner instead of patching their table locally |

## People and AI

| Idea | Why it matters | Where | Status |
|---|---|---|---|
| **Every starter keeps one refusal** | Each domain's most tempting shortcut ("maybe a stag beetle" becomes a stag beetle) is turned into the one rule that must hold | §15, [starters](../starters/README.md) | Proposed |
| **Draft first, interview second** | The AI shows a small preview from one sample before asking two or three friendly questions, so the person reads an invitation, not an intake form | §15 | Proposed |
| **The ladder: floor, typical, stretch** | The same store works for a small local model and a frontier model, and each says which rung it reached | §15.2 | Proposed |
| **Reader adapters** | Document-oriented AI tools get a curated source list, the data in words, and rules that keep status labels intact, so "proposed" doesn't flatten into "done" | [NotebookLM card](notebooklm/README.md) | Proposed (Workshop accepted it as a module idea) |
| **Safe by design for young users** | In Cool Critters: no identifying data about a child, coarse places by default, nothing shared without a grown-up, no live web search for a child | §17 | Proposed |
| **Curated shelves with audience views** | Trusted, neighbour and not-used sources; the floor rung runs with no web access at all | §15.4 | Proposed |

## How the test itself is built

| Idea | Why it matters | Status |
|---|---|---|
| **An answer key written first, committed by hash, published after** | Builders can't fit their results to the key, and the key can't be fitted to the builders | Written by Argon and hash-committed (901), while Fable is away; sealed until the builds are hashed |
| **The generator stays sealed until the key is published** | The key writer never sees how the scenario was produced, only the files | In place |
| **"Held" and "failed at a named step" count; vanishing doesn't** | A case that silently disappears is a failure of the test itself | Designed |
| **The cast is separate from the numbers** | Swap the characters and not a single number changes; the data files contain no member names | In place |
| **Real public diagnosis codes, invented replacements for licensed code sets, provider numbers no NPI uses** | The stories are realistic, no licensed code set is copied (the charge codes use a five-digit format no such set uses), and every provider number starts with 9, which no NPI uses under today's rules | In place |
| **Sandboxed, digest-checked generation** | Model-written code ran only in a sandbox. Each file was saved only when its digest matched, and a second run reproduced the files byte for byte | Reproduced by the steward; reproducible by outsiders once the generator is published, after the key |
| **Changes between revisions are minimal and checkable** | Fixes touch only the columns they must; row identities never move, so reviewers' citations stay valid. Earlier digests are published | Done for r3 → r4 → r5 |
| **An independent red-team pass** | Fresh reviewers attacked the data, docs and starters the way a hostile tester would. One blocker and dozens of smaller issues were fixed in the open | Done for revision 1.1 and inputs r5 |
| **Decisions validated item by item by the team, not frozen by their author** | The author names their own conflicts. Reviewers have already found real defects, and revision 1 addresses them in the open | Done for stage A: frozen at revision 1.2 by Codex and Argon (896, 897) |

## The habits to avoid (spec Part E.2), in one line each

- Overwriting → replace and archive.
- Naive bridge joins → join on the declared grain.
- `SUM(DISTINCT)` → sum at the right grain.
- Guessing metadata from neighbouring columns → propose, and leave it proposed.
- Collapsing blanks → keep each blank's reason.
- "Last load wins" → priority rules, and ties stay unresolved.
- Trusting intake shape → only the gate admits.
- Inventing provenance → "origin not recorded".
- A matching total as proof → say what it proves.
- Obeying instructions inside data → stored text is evidence.
- Proposed treated as approved → refuse it.
- Guidance treated as permission → it isn't.
- A correction carried past a changed context → check its fingerprint.
- One long clever run → small checked steps.
- A check that ran treated as a check that stopped something → force it to fail.
- A pass on a copy → say which you checked.
