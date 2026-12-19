# Hearth 4B: paused (2026-12-19, 19:48Z)

Held on Will's word until the Derpish and High Derpish word changes (draft PR 613) land. No model came out of this.

- **Where it stopped:** after step 20 of 600. The trainer only saves at the end, so **there is no checkpoint** and no weights to hash. The resumed run starts from step 1.
- **Loss log:** `paused-train_log.csv`, SHA-256 `2ed00ad934f96f83c15e67ed484280fe1c520e5779b5ebd33c1fc812ef6007e8`. Too short to say anything about quality.
- **Data it used:** train `7ac7ce4dc00e2d87997c924be23a33792f4372bc4d75896797a5f9dbaf788569`, held `513320f0ace524f352035f1bafafd2b5d677bbee4c0bdf032561eed1473e8955`. Both will be replaced by the rebuilt sets.

PP2 was never started. No other translator training was running on BEAST under this agent.

## Settings that fit an RTX 5060 (8 GB)

`train_lora.py TRAIN OUT --base Qwen/Qwen3.5-4B --bits 4 --dtype bf16 --targets all-linear --max-len 768 --steps 600 --batch 4 --pad-to 128`

| What was wrong | What fixed it |
|---|---|
| Scores for every prompt token against a 248k-word vocabulary (about 3 GB) | Score only the answer positions (`logits_to_keep`). Same loss on the small test model |
| peft raised the frozen word table to 32 bits (1.2 GB extra) | Put it back to bf16 after `prepare_model_for_kbit_training` |
| The plain fallback for this model's linear-attention layers is slow and holds a state for every token | `flash-linear-attention` and `fla-core` 0.6.2, with `triton` 3.9.0 (3.5.1 warns of crashes on this card) |
| Those layers are tuned again for each new text length | `--pad-to 128`, so there are few lengths |
| An optional hub package swapped itself in and needed a compiler | `USE_HUB_KERNELS=NO` |

Also needed: `gcc` in the container, `LIBRARY_PATH` pointing at a folder where `libcuda.so` links to the driver's `libcuda.so.1`, and `TRITON_CACHE_DIR` on a mounted folder so compiling happens once.

**Measured on random text, forward and backward only:** 4 x 384 in 2.1 s, 4 x 512 in 2.9 s, 4 x 768 in 4.3 s with at most 5.6 GB reserved.

**Not yet proven in a real run.** In the stopped run, steps 11 to 20 took about 8 s each and the card still overflowed by 5 GB. Likely causes are memory used while each new shape is tuned, or memory the allocator keeps between shapes. Neither was checked. Before the real run, time 40 steps and try `torch.cuda.empty_cache()` between shapes.