# Network and chart hybrids: honest assessment (thread "Explore network and chart hybrid vizzes")

**What was built, in about 6 hours on 2026-12-04:**
- 10 network-plus-chart hybrids were designed by five agent personas across Opus, Sonnet and Haiku.
- Each one was then rebuilt as a recipe of snap pieces with refusals and fixes, and gets a deterministic prompt planner and a workbench.
- 7 hand-written README visuals were rebuilt the same way: tower, hourglass, tall to star, hybrid layer, pivot, same total and many worlds.
- These went into Studio for Monday: a Hybrids tab, plus routes for crosstab, map, KPI, heat, box, histogram, hybrids and Flows.
- The patient-journey dot flow became a Flows mode (draft PR 75).
- Receipts:
  - PR 63 (hybrids-gallery, 9 commits); launch-hybrids, merged into studio-launch; launch-flows-routes.
  - check_slots walks 2,534 two-step piece changes and applies 365 refusal fixes.
  - check_scenes matches 69 counts against the originals.
  - Route mutations: 30/30 caught. Journeys mutations: 56/56 caught.
  - Fresh reviews by Haiku (as a first-time user) and Sonnet (code and numbers) produced 27 findings, all fixed.

**Above typical:**
- Every number is recomputed independently.
- Refusals are tested so that every offered fix itself fits.
- One recipe format is shared by the gallery, Studio and the Tableau and Power BI plugin thread.
- Data comes from the real model, not mock arrays.

**Typical or weaker:**
- The data is invented, a synthetic model of 785 claims.
- The "AI prompt" is keyword rules, not a language model.
- Checks were mostly same-family Claude. There has been no human or cross-family review yet.
- Several forms are less rich than the originals: no hover cards, and replays that only fade in.
- Three visuals were judged not data-backed and left as illustrations.
- Opus subagents hit the spend limit midway, so later work ran on Sonnet only.

**What a skeptic would rightly knock:**
- A planner that passes its own paraphrase tests has mostly been tested by the agent that wrote it.
- 52 paraphrases is not real users.
- No human has tried to break it yet.
