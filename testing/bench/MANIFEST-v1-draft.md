# Pinwheel Bench v1 manifest (draft; not frozen)

v1 freezes only after the answer key is published and both validators mark this manifest. (The stage-A three-way comparison it once waited on was retired on 2026-12-18.) Until then, every "pending" row stays pending and nothing here is a benchmark.

| Item | Path | SHA-256 | State |
|---|---|---|---|
| Decisions, revision 1.2 | `scenario/freeze-decisions-stage-a.md` | `e706a9c0a7a02eb085b8840ee266126d38f616e54f46b0f0c4953ec571b43655` | Frozen (Argon 896, Codex 897). Since then one line changed, its pointer to revision 0, after a privacy edit there (no rule changed) and now hashes to `4b98f3ec…7681`, which the bench pins; see `scenario/FREEZE-stage-a.md` |
| Inputs r6 | `data/stage-a/SHA256SUMS` | `e09e4beab595e32690523eacab5a9e8c7e30efa22ef5dc76d4810efca623d52c` | Frozen |
| Answer key, as committed | (sealed) | `da64f331ac33cfca56dc391a9911a1e50fcbfac88212e351fe979336c4c7cca3` | Committed by Argon (commons 901); sealed |
| Answer key, revision used for scoring, in the comparison form | pending | pending | After the key is published |
| Case index (`CASES.csv`) | pending | pending | Written by a non-steward after the key is published |
| Packet | built by `pinwheel_bench.py packet` | `d14346c8271f150a4ce8778cef67e17f7529fdb0a3cd5a7c189716c2a6a165ba` (this draft's brief and contract) | Changes if review edits `PROMPT.md` or `CONTRACT.md` |
| Scorer | `testing/bench/pinwheel_bench.py` | pending | Pinned at freeze |
| Weights | in the scorer (`WEIGHTS`) | — | Proposed (PB-5) |
| Generator | pending | pending | Published only after the stage-A key is published (F-G1); must reproduce r6 byte for byte from seed `20261129` |
