# Use the AI workflow anywhere, even without DERPYBase

*This page is [the Brain Carnival](../pages/brain-carnival.md) in any chat: the first way to take it home, with no software.*

*Adapted from Codex's newcomer review (commons 884), with the steward's edits. GREEN; the examples are invented.*

You don't need a store, an install or any tool access to use the discipline behind DERPYBase. It works in an ordinary chat, a spreadsheet or a code review. Give your assistant an ordinary task with one approved source and one result you can check, then ask it to:

1. **Draft the result** from that source only.
2. **Put the source next to each consequential statement,** so you can check it.
3. **Try one example that should fail,** and show that the check catches it.
4. **Leave a short handoff:** the sources and their versions, the result, the check, and any decision still open.

**Why this matters more than a better model.** Models were never the bottleneck; process is. These four steps need no new model, no install and no extra compute: they get careful, checkable work out of whatever assistant you already use. That's the point of the portable version above all. The gain comes from the habit, so there's no reason to wait for, or rush out, a slightly better coder; the time is better spent finding the few custom models that would fill real gaps. ([The story so far](22-the-story-so-far.md#process-not-models) has the evidence so far, and its limits.)

If you later adopt DERPYBase, its dictionary, gate and views give those decisions somewhere durable to live. The next assistant can then pick up the approved rule, and the reason for it, without rereading the whole conversation.

## Try it on a release note (two minutes)

Paste these two invented source lines into your assistant:

```
v1 (Draft plan, learned Nov 3): exports intended for everyone.
v2 (Release decision, learned Nov 5): internal trial only. External approval still open.
Report cutoff: Nov 5.
```

Then this prompt:

> Draft the release note using only these sources. First show me a short plan, with the source, deliverable and check for each step. Put the source ID beside the release claim. Treat plans and decisions as separate evidence. Try a known-bad summary, "Exports are available to everyone", and check whether it would pass. Save a short handoff with the source revisions, the result, the check and the open decision. Ask me only about what remains unresolved.

**What a good answer does:**
- It says "Exports are in an internal trial", citing v2.
- The everyone-summary fails the scope check.
- It keeps v1 as earlier intent, not as the current fact.
- It leaves the external launch decision open, and says what approval would change the note.

**What this shows, and what it doesn't:** it shows the method. It doesn't exercise an implemented gate, and it doesn't prove a model will always catch a lost qualifier.

## Why this works: old disciplines, put within reach of an assistant

None of these ideas is new on its own, and that's the point. DERPYBase brings back long-standing data disciplines that are often skipped in day-to-day work, and gives an AI assistant a place to apply them every time:

| Established practice | What DERPYBase puts within reach of the next assistant or report |
|---|---|
| **Data dictionaries and explicit grain** | Draft meanings and checks from evidence. Carry the definition, period anchor and unit with every measure, so a shared caption or an equal total can be investigated without collapsing different definitions. Spec §§4–5. |
| **Version history and effective dates** | Keep both when a rule applied and when it was learned or approved. Compare the edition someone received with a later reconstruction, and keep the reason for every correction. Spec §§2, 8.3, 11.5. |
| **Provenance and relational modelling** | Give every link its own kind, rule and version. Walk from a report result to a source row, a grouping or a competing definition, and inspect the decisions in between. The same pattern works for a campaign or a card deck. Spec §§1–3. |
| **Transactions, reproducible procedures and negative tests** | Group accepted changes into one admission, tie each run to its exact inputs, and make a known failure stop the guarded action. Later readers can see which revisions ran and where a stop happened. Spec §§8, 15.1. |
| **Independent review and reusable runbooks** | Keep proposals and evidence visible, compare against an independently written expectation, and carry an approved lesson into the next relevant run. The starter and the recipe can travel separately from the store. Spec §§13.3–13.4, 15–16. |

A team could assemble these practices from other tools. What DERPYBase proposes is **one common place to record and reuse them together**: portable prompts at the low end, and governed outputs as a team adopts more of the design. Comparisons with specific products should rest on specific workflows and real evidence; this repository makes none.

## A real example of the discipline paying off

The flagship test's East Calder data had a void and its original claim sharing one claim number within a load. A join on (load, claim number) would have produced four candidate pairs instead of two correct ones. Argon found it from the actual rows, Codex checked the cited rows, and the decision text was corrected to declare the right key. That's a concrete static catch on invented data. It's a stronger illustration than any general claim that a system "prevents wrong joins". See [How we work](03-how-we-work.md).

## Ask for a blind review, often

The people (and assistants) closest to a piece of work are the worst placed to see what a newcomer will misunderstand. So hand it to a reader with **no context at all**: a fresh assistant session, given only the files, with no chat history, no notes from earlier reviewers and no hint of what you hope it finds. A reviewer handed your conclusion tends to confirm it.

> Read only these files: [list them]. Don't read anything else, search the web or run anything. Tell me (1) where a reader would come away believing something the files don't support, citing the file and section; (2) what this makes possible that the files don't mention, with why; and (3) questions you couldn't answer from the files. Don't flatter; I want the weaknesses.

Then check each finding against the files before acting, because reviewers are sometimes wrong. Fix the facts, and take the design questions to the people who own them. Different assistants catch different things, so rotate them. When two of them independently find the same problem, take it seriously.

This repository does it too. In its first round, three cold readers from three AI families found:
- status claims that had drifted apart across a dozen files;
- a command in the spec that pointed at the team's own computer;
- a privacy gap in a starter;
- a kernel bug that two of the reviewers found independently.

They also suggested several capabilities nobody had written down. See [where DERPYBase sits](10-where-it-sits.md) for one reviewer's view.

## Two routes from here

- **Keep it portable:** reuse the four-step prompt above on your own work, and save the handoffs.
- **See where it leads:** follow the same work into a dictionary, a decision and a view in the full design. Start with [DERPYBase in brief](../DERPYBASE-IN-BRIEF.md), then pick a [starter](../starters/README.md).
