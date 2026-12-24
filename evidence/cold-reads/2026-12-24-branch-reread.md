# Cold re-read of the evidence branch, 24 December 2026

Two fresh Claude readers with no memory and no network read the branch head of PR 1069 with the same twelve questions as [the three-arm baseline](2026-12-24-three-arms.md), plus a thirteenth: which files most shaped your view.

| Reader | Process trust (Q10) | "Take it seriously" (Q12) | Baseline on master |
|---|---:|---:|---|
| Reads files only | 3 | 3 | 3.5 / 3.5 |
| Can run the code | 3.5 | 3 | 3 / 3.5 |
| Codex on BEAST, blind (cold-reads folder removed first), read then ran the demo and kernel tests | 4 | 4 | none |

**The Claude readers' scores did not move.** One or two readers per arm is noise at half a point, so read this as "no gain", not "worse". The OpenAI family's blind reader scored both 4 ([its full answers](2026-12-24-blind-read-1069-codex-beast.md)). It weighed the review records as "meaningful checks within one project with shared incentives", would pilot tens of millions of rows for the measured workloads, and would "fund a bounded trial with a steward and a messy real delivery". It also caught an overreach in a copied scale record (see [`evidence/scale/README.md`](../scale/README.md)). A second, non-blind Codex reader on DERPY, which saw the earlier scores, also gave 4 and 4.

## Baseline red flags that went away

- "Independent review is cited from private messages." Both readers read the claim sheets, verification sheets and review write-ups and quoted from them (the `1` vs `1.0` key and `straße`/`STRASSE` in PR 1065; B01 to B14).
- "The 26 bugs line has no rows behind it." Both found the ledgers and repeated the exact counts.
- "Scale is about a million rows." Both now say querying is shown into the hundreds of millions to a billion, and gated admission at about a million.

## What the readers flagged instead

| Flag | Both readers? | What changed after |
|---|---|---|
| The billion rows are wide DuckDB claims beside a 22-79M-row tall table, and the reference that checks them is DuckDB too | yes | EVIDENCE.md and README now say exactly that, and that 16 ms is one display frame |
| AGENTS.md still said "Studio hasn't been timed against Tableau or Power BI" and "speed measured at small scale only" | yes | Corrected |
| The ledger marks Claude's 14 claims "pending" while the verification sheets say reproduced | reads only | `evidence/hostile-2026-12-13/README.md` explains which file is the verdict |
| STATUS.md header said "updated 2026-12-07"; kernel review state differed between files | yes | Corrected |
| Provenance: the other families' records were picked and copied by the project, so a reader can't tell who wrote them | yes | Not fixable from the repo alone |
| The project is tuning its docs against cold LLM reads (this folder shows it) | reads only | Kept: hiding it would be worse |
| Sprawl: 55 modules, music, games, fleets beside a data kernel | yes | docs/35 explains why; readers still counted it |
| `.claude/settings.json` runs repo hooks in any Claude Code session that opens the repo | yes | Not changed; it's the owner's call |
| The mascot is a film character | yes | Not changed; it's the owner's call |
| One person approving about 20 merges a day | yes | Stated in EVIDENCE.md; not changed |

## What they credited

Both put the kernel, the mutation harness (the code-running reader re-ran 66/66 mutations, 25/193 tests, 56/535 semantic-layer checks and 60 real SIGKILLs with 0 failures) and the witness-gated planner at the top, rated the kernel-level process "4 or more", and called the published losses (`nope.csv`, Hyper beating Studio, the row-app loss) a buried gem.

## Reading it

Bringing the records in removed the "you can't check this" flags and moved the conversation to what the records do and don't prove. Readers still cap the score at 3 for reasons the repo can't settle by adding evidence: no outside party has reproduced anything, AI checks AI, and the project is wide. The code-running reader's own gate benchmark (about 25,000 rows a second, linear to 400,000) agrees with the published figure.
