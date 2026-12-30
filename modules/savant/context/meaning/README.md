# Meaning router (fork, 2026-12-30)

**Status: tried. Word vectors lost; a small chat model on a box won blind set 2; blind set 3 pre-registered.** Blind set 2 showed that the context detectors' word cues find the right package for only 6 of 25 fresh one-pack asks. This fork tests whether reading meaning does better. The detectors stay as the cheap first pass because they never routed a no-pack ask on either blind set. The router is asked only when they're silent, and it only proposes rows (`origin` meaning-router, `status` proposed).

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
