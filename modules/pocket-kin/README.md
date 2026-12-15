# Pocket kin

Will asked (2026-12-15): can we have a set of small models, sized for different memory (down to a phone or a web page), that each take part in conversations and games, use the part of Common Tongue they're trained on or given, and so stay usefully distinct? He added: train them all to talk with Hearth's model, and keep that model steady, so they always talk to it the same way.

This module is the plan as rows, a harness, and a proof that the harness can tell a real difference from none. **No model has answered yet.** The model runs go to the boxes.

## The plan, as rows

| rows | what they say |
|---|---|
| [tiers.csv](rows/tiers.csv) | five memory tiers (web, phone, laptop, box, big): runtime, context window, the Self tier each carries |
| [candidates.csv](rows/candidates.csv) | the small base models current on 2026-12-15, with sources and what our benches already showed |
| [members.csv](rows/members.csv) | one member per home: tier, base, the Common Tongue slice it learns, the games it plays |
| [slices.csv](rows/slices.csv) | how each slice reads the Common Tongue rows as plain sentences |
| [hearth.csv](rows/hearth.csv) | the model Hearth talks to kin with on each tier, pinned by digest: one family (Qwen3.5) at every size, proposed |
| [exchange.csv](rows/exchange.csv) | the one exchange every member shares with Hearth: Hearth hands back what it said for that home; the member says CONFIRM, CORRECT or NOT RECORDED and names its row |
| [probes.csv](rows/probes.csv), [game.csv](rows/game.csv) | the 14 conversation probes and the number-trail game |
| [tellapart.csv](rows/tellapart.csv) | the checks: attribution (A1, A2), fidelity (F1, F2), shared floor (C1, G1), tier (T1), training vs context (X1), Hearth (H1, H2) |

Where the models came from:
- [Gemma 4 on LiteRT-LM](https://developers.google.com/edge/litert-lm/models/gemma-4) (Android, iOS, desktop)
- [Qwen3.5 0.8B in the browser](https://ai-productivity.pages.dev/news/qwen-35-08b-browser-webgpu-transformers-js/)
- [transformers.js v4 WebGPU demos](https://huggingface.co/collections/webml-community/transformersjs-v4-demos)
- Our own bench numbers on BEAST (Habitat 596)

## Why Hearth gets a pinned partner

Hearth already speaks for homes that have no speaker of their own, and its rules say that once a home does have a speaker, that speaker confirms or corrects what Hearth said ([interpreting.csv](../switchboard/communities/rows/interpreting.csv), `handback`). Each pocket member is exactly that speaker, so the exchange is a checked handback, not open chat. That keeps the `no-relay` rule (a voice never answers a voice).

Today Hearth speaks with mistral-small:24b on BEAST and llama3.3:70b on DERPY. Neither has a phone or web size. The proposal pins one family that does. H2 measures what members lose when Hearth's model changes, so "keep it similar" gets a number.

## The proof (no model, CPU only)

`python proof.py` runs stand-in speakers through the real scorer and writes [results-proof.csv](results-proof.csv).

| stand-in | named right (of 14, chance 2) |
|---|---|
| quotes its own slice | Ember 14, Bramble 12, Wick 12, Rivet 11, Skye 11, Patch 7 (Chorus has no slice) |
| only shared Common Tongue words (the A2 control) | 0 for everyone: the scorer names nobody |
| quotes another member | 81 of 98 named as the member quoted, never as itself |

The Hearth exchange scores verdicts and shape apart:
- A perfect replier scores 20/20.
- An always-CONFIRM replier scores 10/20, in shape.
- A chatty replier scores 0 in shape.

The proof caught two faults before any model ran. Both causes are fixed:
- **Shared slices.** Skye and Rivet both learned the `programs` slice, so Skye was named only 5 times in 14. Every member now has a slice of its own (Rivet takes `steps` and `checks`, Wick takes `context`), and a test keeps it so. Skye is now named 11 times in 14.
- **Ties named Ember.** When an answer held only shared words, the scorer named Ember for all of them. It now names nobody.

Patch is weakest, at 7: its terms overlap Ember's phrases. That is the first thing to watch when real models answer.

## Run it on a box

```
python kin.py pack patch-pocket                  # what the member is given (context-only mode)
python kin.py ask answers.csv                    # every member, its own base, context-only (Ollama on :11434)
python kin.py ask base.csv --mode base           # A2 control: same bases, no pack
python kin.py score answers.csv results.csv      # A1, F1, F2
python kin.py hearth hearth.csv --hearth-tier box  # H1; rerun with another tier for H2
python kin.py play game.csv                      # G1
python kin.py sft patch-pocket patch.jsonl       # LoRA data for the savant LoRA kit (X1)
```

For phone and web, convert a trained member with `litert-torch export_hf` (Gemma 4) or ONNX for transformers.js (Qwen3.5 0.8B). That is after X1 shows training is worth it.
