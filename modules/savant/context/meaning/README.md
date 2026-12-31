# Meaning router (fork, 2026-12-30)

**Status: tried on three blind sets. Models that read meaning (an embedding model or a small chat model) roughly double the word cues on fresh asks; general word vectors don't help.** Blind set 2 showed that the context detectors' word cues find the right package for only 6 of 25 fresh one-pack asks. This fork tests whether reading meaning does better. The detectors stay as the cheap first pass, but they are not free of false positives. When they fire, they are often right but not always. On blind sets 2, 3 and 4 they fired on 11, 7 and 5 asks, and 5, 2 and 3 of those picks were not exactly the right packages. On no-pack asks (with the floor) they stayed silent on 6, 8, 7 and 8 of 8 on blind sets 1 to 4: they routed AG35 and AG36 on set 1 and q08 on set 3 (a gas-station question sent to the bike-station package). (Earlier versions of this line said they never routed a no-pack ask. Codex on DERPY caught it twice in review.) In the detectors-then-model arms the router is asked only when they're silent, and it only proposes rows (`origin` meaning-router, `status` proposed).

## Arm 1: general word vectors (spaCy `en_core_web_md`), in this container

Each package is described by text it already holds: title, cue rows (minus the ones written from blind set 1), Derpish term meanings, and what its samples and references are about ([`route.py`](route.py), word list as rows in [`pack-words.csv`](pack-words.csv)). The ask's mean word vector is compared with each package's (cosine). Settings were swept on blind set 1 and our own asks only ([`sweep.csv`](sweep.csv)) and committed before blind set 2 was scored.

How often the right package ranks first, for asks that need exactly one package (no thresholds):

| | Blind set 1 (25) | Our asks (28) | Blind set 2 (25) |
|---|---|---|---|
| Router, top pick | 15 | 20 | 7 |
| Router, right one in its top 3 | 17 | 26 | 14 |
| Savant card score, top pick | 13 | 21 | 9 |

As a fallback behind the detectors, every margin small enough to let the router pick lost more asks than it won on the tuning sets. The chosen margin (0.08) means it almost never fires. On blind set 2 it moved the detectors from 14 to 15 of 38 ([`../out/route-codex-derpy.csv`](../out/route-codex-derpy.csv)).

**Reading:** general-purpose word vectors don't separate these packages any better than the card score's word overlap. A tried idea, kept as data. The first scoring idea, averaging each ask word's best match inside a package, was worse (7 of 25 top picks on blind set 1) and is noted in `route.py`.

## Arm 2: a real model on a box, ready to run

[`ollama_route.py`](ollama_route.py) runs the same test with a model served by Ollama on BEAST or DERPY:

- `embed MODEL` uses a sentence-embedding model (for example `nomic-embed-text`, `mxbai-embed-large` or `bge-m3`) on the package text and the ask. Run `--sweep` first, which chooses `route_floor:MODEL` and `route_margin:MODEL` on blind set 1 and our asks only. Commit those before scoring anything else.
- `choose MODEL` has a small chat model (for example `qwen3.5:4b`) read the one-line pack cards and answer with package ids or `none`. Ids it invents are dropped and counted.

Both arms write proposed rows to `../out/route-<model>-<arm>-<asks>.csv`. The real score is a third blind set from a model family that hasn't written one yet.

Tests: `python test_route.py` (no weights needed).

## Arm 2 results: blind set 2 (Codex DERPY), run by Codex on BEAST

The Nomic settings were frozen on blind set 1 and our asks before scoring (`route_floor:nomic-embed-text` 0.20, margin 0.03). The rows are in `../out/route-*-asks-codex-derpy.csv`.

| Arm | Exactly right (38) | One-pack (25) | Two-pack (5) | No-pack (8) |
|---|---|---|---|---|
| Context detectors | 14 | 6 | 0 | 8 |
| Nomic embeddings (`nomic-embed-text`) | 23 | 17 | 0 | 6 |
| Detectors, then Nomic | 24 | 18 | 0 | 6 |
| **Qwen 3.5 4B reads the pack cards** | **27** | 15 | **5** | 7 |
| Detectors, then Qwen | 24 | 16 | 1 | 7 |
| Detectors plus Qwen (union) | 27 | 15 | 5 | 7 |
| Gemma 3 4B reads the pack cards | 5 | 3 | 1 | 1 (and it invented two ids) |

A 4-billion-parameter model reading one line per package nearly doubles the word cues, and it is the only arm that gets two-pack asks. Model size alone doesn't decide it: Gemma 3 4B, the same size, failed. Putting the detectors first threw away four of Qwen's correct two-pack answers. That points to the union.

## Blind set 3 (Qwen-written), pre-registered

The arms and the primary arm are fixed in [`../trials/dialect/plan-blind-3.csv`](../trials/dialect/plan-blind-3.csv) before any arm sees set 3. The primary is **detectors plus Qwen (union)**, chosen on blind set 2. Set 3 was written by a Qwen model, so the Qwen arms may be favoured there. Nomic and the detectors are the checks from other model families.

### Blind set 3 results (Qwen-written, seal `d929a61b`, matched)

Codex on BEAST ran the model arms at `ef95033b`, the commit that fixed the plan. The other arms were scored here. The rows are in `../out/*-asks-qwen.csv` and `../out/route-*-asks-qwen.csv`.

| Arm | Exactly right (38) | One-pack (25) | Two-pack (5) | No-pack (8) |
|---|---|---|---|---|
| Derpish word lookup | 8 | | | |
| Context detectors | 12 | 5 | 0 | 7 |
| Savant card score | 14 | | | |
| Detectors, then card | 17 | | | |
| Word vectors (spaCy), behind detectors | 12 | 5 | 0 | 7 |
| Nomic embeddings | 23 | **18** | 0 | 5 |
| Qwen 3.5 4B | **24** | 13 | 3 | **8** |
| Detectors, then Qwen | 23 | 14 | 2 | 7 |
| **Detectors plus Qwen (pre-registered primary)** | 23 | 13 | 3 | 7 |

- **The primary arm scored 23 of 38, against 12 for the detectors alone.** The union cost one ask against Qwen alone: a detector sent a gas-station question to the bike-station package, where Qwen rightly said none.
- **Qwen writing the asks didn't give Qwen much of an edge.** Nomic, from another model family, scored 23 against Qwen's 24. Across sets 2 and 3, the two model arms sit at 23 to 27 of 38, while word-based arms sit at 12 to 17.
- **Each model arm has a strength.** Nomic finds the single package best (17 to 18 of 25). Qwen is the only arm that gets two-package asks (5 of 5, then 3 of 5) and says "none" most reliably.
- **The detectors still fire wrongly on their own sometimes,** and the union inherits that. The next pre-registered idea: Qwen decides, Nomic fills in when Qwen says none on an ask the detectors flagged. Choose on sets 2 and 3, then score a fourth blind set.

### Blind set 4 results (written by Phi 4, seal `ca00f7ee`, matched; plan fixed at `fd722e25`)

| Arm | Exactly right (38) | One-pack (25) | Two-pack (5) | No-pack (8) |
|---|---|---|---|---|
| Derpish word lookup | 8 | | | |
| Context detectors | 10 | | | |
| Savant card score | 14 | | | |
| Detectors, then card | 14 | | | |
| Nomic embeddings | 21 | 16 | 0 | 5 |
| **Qwen 3.5 4B (pre-registered primary)** | **29** | 16 | 5 | 8 |
| Detectors plus Qwen | 29 | 16 | 5 | 8 |
| Qwen, then Nomic when Qwen says none | 26 | 16 | 5 | 5 |
| Llama 3.2 3B reads the pack cards | 14 | 9 | 4 | 1 |

## What four blind sets say

Four model families each wrote 38 asks blind: Antigravity (Gemini), Codex (OpenAI), Qwen and Phi.

- **Qwen 3.5 4B reading one line per package is the best router on every fresh set it has seen:** 27, 24 and 29 of 38. Word-based arms sit at 8 to 17. It is the only arm that reliably gets two-package asks right, and it says "no package" correctly 7 or 8 times out of 8.
- **"Qwen decides, Nomic fills in" was worse on all three sets** (26, 23, 26): Nomic's fill-ins undo Qwen's correct "none" answers.
- **It isn't small chat models in general.** Gemma 3 4B scored 5 and Llama 3.2 3B scored 14, and both said "none" badly.
- **The detectors add nothing on top of Qwen,** but they are cheap and run with no model at all. They stay as the floor for a machine without one.

Proposed shape: the detectors run first everywhere. Where a box has Qwen 3.5 4B, Qwen proposes the packages, its picks are written as proposed rows, and the loader applies them under the usual rules. Nomic is a fallback for a box that can run an embedding model but not a chat model.

## Size ladder (12-30, Codex on BEAST, settings frozen)

The same `choose` prompt on blind sets 2, 3 and 4 (38 asks each, 114 in all). The rows are `ladder.csv`, and each run is in `out/route-<model>-choose-<set>.csv`.

| Model | Quant | GB | Set 2 | Set 3 | Set 4 | Total /114 | No-pack right /24 |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen 3.5 0.8B | Q8_0 | 1.3 | 7 | 16 | 16 | 39 | 14 |
| Qwen 3.5 2B | Q8_0 | 2.7 | 10 | 20 | 21 | 51 | 3 |
| Qwen 3.5 4B | Q4_K_M | 3.3 | 27 | 24 | 29 | 80 | 23 |
| Qwen 3.5 9B | Q4_K_M | 6.6 | 25 | 27 | 30 | 82 | 24 |
| Gemma 4 E2B | Q4_K_M | 4.6 | 14 | 21 | 22 | 57 | 10 |
| Phi-4 mini | Q4_K_M | 2.5 | 3 | 10 | 13 | 26 | 2 |

- 4B is the knee: 9B adds 2 of 114 at twice the size. Below 4B, scores drop fast, and 2B almost never says "no package".
- Time on CPU (`cpu.csv`): 4B Q4 with 2 threads on BEAST takes about 20 s a warm ask and holds 3.7 GB. On the sandbox Space's own 2 vCPUs, one ask to its Qwen3 1.7B Q8 took 202 s (through `ROUTE_V1`), and it answered with ids that aren't packages. Space CPUs are much slower than BEAST's, so 4B there would likely take several minutes an ask.
- Not yet run: Qwen3 1.7B (the Space's model) and Qwen 3.5 4B Q8. Sizes and quants vary together, and sets 3 and 4 were written by the Qwen and Phi families.
- Qwen publishes no GGUF for 3.5 4B. The ggml-org conversion exists, but switching publisher for the Space's pinned file is its own decision.
