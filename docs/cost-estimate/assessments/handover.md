# Handover thread: honest assessment

**What I built.** PR 67, squash-merged into the switchboard branch as 93f18c7. It's `modules/handover`: a kit generated from rows (memory, playbook, state, per-agent adapters, an all-in-one file, and DERPY.md, a one-page startup file for any LLM), plus `inbox`, and a usage-window budget that answers SPEND, SLOW or HANDOFF. Evidence: 29 tests, and 22 of 22 deliberate breaks caught. CI was green on every push. The kit is live in a private Drive folder, a nightly refresh task is scheduled, and the VM thread ships DERPY.md inside Derpy in a box (PR 60).

**Where it's genuinely above typical.** Most AI-assisted teams hand off between vendors with a pasted prompt or a README that goes stale. This one is generated from the same rows the work runs on. Each file carries its inputs' digests, and a test fails if the committed DERPY.md drifts from its rows. Two more things I haven't seen elsewhere: the agents' token windows are recorded as data and turned into routing advice, and other vendors' agents claim work through the same gated bus as Claude does.

**Where it's typical or weaker.**
- The budget's thresholds are guesses, and the usage numbers are self-reported.
- Every review so far has been Claude checking Claude.
- The memory export carried 33 of 49 notes only as summaries at first.
- The bus can't be mirrored cheaply from the cloud, so the live state depends on BEAST's scheduled task, which isn't set up yet.

**What a skeptic would rightly knock.** No ChatGPT, Codex or Gemini agent has used it yet. Both dry runs (`work:cloud/20` and `work:handover/1`) are posted but unanswered. Until another model family takes over cold, "any premium agent can pick up the work" is a design, not a result. I also leaked a private name into a squash commit message on the switchboard branch by accepting GitHub's default message.
