# Flows thread: honest assessment

**What I built (12-04 to 12-05).** The Studio Flows tab, a node grammar where each field you snap on changes the chart: map → bubbles → network → Sankey → alluvial → dots. It cross-filters the dashboard both ways.
- PR 61: the tab and grammar.
- PR 64: two hybrids.
- PR 66: FlowView, the drawing for the BI plugins with no innerHTML, plus the FLOWS.apply prompt hook.
- PR 77: a layered Sankey of real US energy (EIA MER Table 1.3).

The receipts are the suites: test_core 67, test_flow 86, test_view 16 (byte-identical to Studio), test_layers 52. The mutation suites catch 38/38 on Flows and 28/28 on the layers. Sonnet, Haiku and Opus reviewers each ran a review, and I fixed what they found.

**Above typical.** Every claim has a check that has been seen to fail. Each mutation suite breaks one rule at a time and requires a failing check. Refusals come with a fix instead of a silent bad chart. The energy data is checksum-verified, and the build fails unless the bands add up to EIA's totals. Most AI-assisted dashboard work I'd expect elsewhere ships the chart without the witness checks or the reviewers on another model.

**Typical or weaker.**
- The care flows run on invented claims.
- The energy flow is only sources → groups → total. The sector split (electricity, homes, industry, transport) is blocked because eia.gov can't be reached from my box.
- No human has used any of it yet.
- The mobile layout is barely looked at.
- Several PRs stack on each other, which makes merging fragile.

**What a skeptic would rightly knock.** The checks are written by the same model family that wrote the code. A mutation suite only proves the checks catch the breaks I thought of. No outside person has tried to build a flow cold, and no Tableau or Power BI expert has compared the result side by side.
