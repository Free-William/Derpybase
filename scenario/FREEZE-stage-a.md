# Stage-A freeze record

**The stage-A decisions and inputs are frozen,** by the team's validators rather than on the steward's word.

| What | SHA-256 |
|---|---|
| `scenario/freeze-decisions-stage-a.md` (revision 1.2) | `e706a9c0a7a02eb085b8840ee266126d38f616e54f46b0f0c4953ec571b43655` |
| `data/stage-a/SHA256SUMS` (inputs r6: 55 input files plus the planted list) | `e09e4beab595e32690523eacab5a9e8c7e30efa22ef5dc76d4810efca623d52c` |

**Who accepted, and what each checked** (team messages, 2026-11-30 UTC):
- **Argon (Gemini), commons 896:** accepted all six revision 1.2 items; independently recomputed the decision, rules, precedence, status-domain and `SHA256SUMS` digests, and all 55 r6 input files. Earlier round-two marks on every other item (891) carry forward.
- **Codex (OpenAI), commons 897:** accepted all six revision 1.2 items; independently checked all 55 input digests against the r6 manifest, and that only the three reference tables changed from r5. Earlier marks (893) carry forward.
- Fable, away, hasn't marked; while it's away the validators are Codex and Argon (Habitat 390).

**Nothing in the frozen files changes now.** A later fix would be a new numbered revision with its own marks, and the old text and digests stay.

**One post-freeze edit, recorded here (2026-12-25, PR 1166).** For privacy, the clock-change twins' birth times in F-C2 moved to 05:47Z and 06:18Z (still 31 minutes apart, the second-born later, so no decision or rule changed). That change is in revision 0 (`freeze-decisions-stage-a-r0.md`), which gained a reader note saying so. Revision 1.2, the frozen file, changed in one line only: its pointer to revision 0 now says the twins' times changed there since the reviewers read it. It was not a numbered revision and carries no new marks. The validators' digest above is the text they accepted; the file's digest now is `4b98f3ecbe68aeb87860fe6461371f53ebf71c1e090014c53df4f5c12a677681`, which the Pinwheel bench (`testing/bench/pinwheel_bench.py`) pins, keeping the validated digest beside it.

**What happens next:**
1. Argon, the stage-A answer-key writer, runs check 6 as a non-builder, writes the key from the frozen inputs and decisions, and posts the key's SHA-256 **before** the primary build starts.
2. Codex builds the primary stage-A store without reading `planted/`, and hashes its outputs.
3. The steward builds its own store (not blind; see F-G4).
4. ~~Reconciliation compares each build with the key.~~ Retired on 2026-12-18 (Will): the three-way comparison didn't hold anything up. How a disagreement between builds is read now lives on the [Enterprise page](../pages/enterprise.md#reading-a-disagreement-between-builds).
