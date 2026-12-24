# PR 1069 | Reading only | d6f922e45f

One local mirror archive under /work. I excluded evidence/cold-reads at extraction. I saw the required wake assignments, used no bus history or outside commentary and based this assessment on the snapshot. This is a source review, before executing anything.

**Q1.** A team can keep a fact, its source, its effective and recorded dates, and the approved meaning of the field together, then build different reports from that history. The natural buyer is a steward or analyst with conflicting definitions and messy deliveries, including at a school or nonprofit. The most concrete pieces are the SQLite reference gate, file intake, demo semantic layer and selected native BI exports. Studio is a browser prototype. Brain Carnival is the team's working agent process. Chat starters are proposals, Derpish and lower-level targets experimental, the spec draft. Desktop examples do not establish deployment readiness. The healthcare Stage A comparison was retired without a result.

**Q2.** From the root run `python3 kernel/demo_two_meanings.py` with standard Python. Sales and Support both count three active customers. Cobalt and Birch swap places. A blank contract has a declared meaning. Reusing Sales' key for Support's definition should fail atomically. The script computes membership itself.

**Q3.** Drop a file in Home or use bring-in, review the proposed column definitions, approve the intended columns, then load. A readable source column need never be promoted. In kernel/derpybase_mini.py, admit checks staged rows against the dictionary. An undeclared blank or unknown code keeps evidence and a reason for review. A declared blank can pass as null. Wrong types or rewriting meaning can invalidate the batch. Decisions enable retry through the gate. Corrections append with two clocks. Field and join metadata drive projections from tall facts to stars, rollups and BI models. Compare candidate answers with the tall reference on witness questions before routing to an eligible view. File export readback is another check. These are separate mechanisms, with different coverage.

**Q4.** For a new code domain, supply term rows (type code and allowed values separated by |) and examples for both outcomes. For a type conversion see semantic-layer/rowkit/typemaps.csv and test_rowkit.py. A genuinely new admission invariant needs kernel review and tests. For a starter add starters/<name>.md and index it in starters/README.md, including prompt, sample, expected result, refusal and receipt. For a module add modules/<name>/ and its index entry in modules/README.md. Follow modules/bi-lint/{lint.py,test_lint.py,mutate.csv,mutate.py} for executable checks and deliberate failures. Keep the gate shared. Edit pages/rows and spec/footprint/rows then run their build.py scripts for the marked README blocks. Leave sealed Stage A artifacts alone.

**Q5.** The freshest visible change is bringing review records, incident reports, scale results and refreshed test counts into the reader's reach via EVIDENCE.md (Dec 24, figures based on ad6b9482). Recent records show work on SQL loan identity (#1065) and false readiness in prepass (#1053). Widening the meaning guard is named next. STATUS.md mixes a Dec 3 baseline with updates. I cannot reconstruct a live assignment queue or infer merges from review dates.

**Q6.** I can trace the blank branch to an actual condition and the refusal to a small executable example. The review corpus supplies failing inputs and competing interpretations. I hesitated at “complete semantic layer” and “nothing is lost”. A finite witness establishes agreement on its questions. It cannot certify arbitrary new filters, correct business intent or every export. I would want a changed definition replayed through a real downstream report with the old answer still recoverable.

**Q7.** Three ideas stand out. The dictionary goes through the same admission path as observations (kernel/demo_two_meanings.py). A generated acceleration structure must earn eligibility by matching reference answers (README.md, semantic-layer/README.md). The project preserves failed attempts to confirm its own bug claims alongside verification, down to individual reviewers (evidence/hostile-2026-12-13/README.md and verification ledger).

**Q8.** Put the hand-coded count caveat beside the demo and the editable approval label warning beside the first invitation to use chat. Those two details tell a newcomer exactly where enforcement starts.

**Q9.** Risks I found, ranked by consequence if adopted as described.

- High. A key can keep its wording while changing unit, anchor, blank interpretation or domain. Existing data can fall outside new allowed values. No check binds code to prose (kernel/README.md, kernel/demo_two_meanings.py).
- High. Chat approvals are editable, atomicity simulated and interchange unspecified (starters/README.md). Dangerous if used as an audit trail.
- High for financial use. Decimal precision and propagation from held amounts to dependent measures are incomplete (kernel/README.md).
- Medium. A malformed amount can stop the kernel batch where starter readers expect a hold. Resolving source conflicts is incomplete (kernel/README.md, starters/README.md).
- Medium. Five rolled operations stand in for dashboard performance in the summary. Live timings differ dramatically. The 336x comparison uses an extract time cap as denominator, without an equivalent timed competitor run (EVIDENCE.md, evidence/scale/*derpy.md).
- Medium. Review selection and shared assumptions limit independence. Eight deliberate breaks survived in the dlt tests and many browser checks missed basic authoring friction (pages/proof.md, testing/usability/what-went-wrong.md).
- Medium. Some targets only have local stand-in coverage, and installer launchers are unsigned (modules/README.md, installer/README.md).
- Low. Mixed dates, internal message identifiers and a long path from a claim to its scope make currency hard to judge (STATUS.md, modules/README.md).

**Q10. 4/5** for engineering process. Will directs and authorizes merges. Agents draft, other families challenge, authors repair and reviewers recheck. The Dec 13 ledger at 27e61d91 reports 26 claims independently reproduced at least once. Unassessed second checks are visible. #1065 supplies a concrete integer versus real key counterexample. #1053 shows new objections surviving green checks. Mutation and writer interruption tests complement review. These are meaningful checks within one project with shared incentives. Selected records cannot establish universal coverage or outside assurance.

**Q11.** I would pilot tens of millions for the measured analytical workloads. The Dec 22 report and CSV cover 44.48M valid NYC 311 rows plus 1.68M held, 37.1M synthetic claims with 16 sheets, and up to 1B wide synthetic claims on a 32-thread machine with a 64 GB DuckDB cap. The 1B case has 22.3M tall rows. Five rolled moves took 15–51 ms after preparation, with a 21.39 s build at 1B. Live open there took about 12 s and the time slider already failed the budget badly at 371M. The gate figure is 992,506 rows in about nine seconds. I would require representative ingestion, correction, concurrency, recovery and tail latency measurements before committing to full lifecycle service at tens of millions.

**Q12. 4/5** for taking it seriously. The strongest pitch is that two correct totals can conceal different populations and that a system can preserve the distinction and reject an illicit change. The evidence is specific enough to challenge, including where performance collapses. I would fund a bounded trial with a steward and a messy real delivery. I would withhold production reliance until the team demonstrates that changing a rule cannot silently change the meaning of past results.

**Q13.** README.md supplied the proposition and quickest test. kernel/README.md sharply narrowed the guarantees. kernel/demo_two_meanings.py exposed who actually computes the answer. EVIDENCE.md made the review process inspectable. evidence/scale/2026-12-22-bi-head-to-head-derpy-results.csv made timing scope and missing reference fields visible.

## After running code

The demo admitted 15 rows, printed the two distinct lists and reported refusal with the store untouched. The kernel run gave 25 tests, 193 checks, zero failed. The scale file contains 276 data lines. That increases confidence in the quick start and current counts. I did not rerun mutations, crash tests, Desktop or scale benchmarks. Both scores stand.

## P63

    when,path,bytes,kind,why,how_to_restore
    2026-12-24T09:45:57Z,/work/.sandbox/repos/codex-blind-read-1069,466123912,export,blind read complete,git archive d6f922e4 from workspace mirror excluding evidence/cold-reads
