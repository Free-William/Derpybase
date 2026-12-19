# Hearth's own model

Will (2026-12-19): "Let's go ahead and do a 4B one that knows both High and regular Derpish for Hearth. And then we can make the other six after that."

[`hearth.py`](hearth.py) builds the training data from Derpish's own rows. There is no hand-written example in it. Every example carries Hearth's persona as its system prompt, habits included ("okay okay!", "who else").

| part | trains on | held out for the check |
|---|---|---|
| slices | every Derpish slice pair (word, read, write, say little), all scopes, because Hearth speaks for everyone | Derpish's own `split=test` pairs; an input held in any task stays out of all of them |
| high | each High word's example line said the core way, and back (`tiers.csv` "said in core"; gaps skipped) | every third High word, both ways |
| steps | plans that cloud agents wrote and Pip read whole (cloud-trials round D1), as the picked-step JSON pairing p3 asks for | the "ours" task family, so the check is on unseen tasks |

Today that is 760 examples to train on and 218 held out, about 245k tokens an epoch. The High part covers 13 words both ways (26 pairs, 8 of them held out), and it grows as Derpish adds High words.

## Run it (BEAST)

```bash
pip install torch transformers peft bitsandbytes accelerate
cd modules/pocket-kin/train
python hearth.py build --out work/hearth
python ../../savant/lora/train_lora.py work/hearth/train.jsonl work/hearth/run \
    --base Qwen/Qwen3.5-4B --bits 4 --dtype bf16 --targets all-linear --max-len 768 --steps 600 --batch 4
python hearth.py answer --held work/hearth/held.jsonl --out work/hearth/base-answers.jsonl              # base alone
python hearth.py answer --held work/hearth/held.jsonl --adapter work/hearth/run/adapter --out work/hearth/run/answers.jsonl
python hearth.py check --held work/hearth/held.jsonl --answers work/hearth/base-answers.jsonl
python hearth.py check --held work/hearth/held.jsonl --answers work/hearth/run/answers.jsonl
```

600 steps at a batch of 4 is about 3 epochs. `run.json` records the base, its revision, the data's SHA-256 and the seconds taken. `hearth.py check` scores exact matches for the slice and High pairs, and for the plans, whether Pip reads the picked steps whole.

Then run pairing p3 (`modules/cloud-trials/conditions/pairing.py`) on the tuned model, so the score is on the same tasks as D1. For that, the adapter has to be served over an OpenAI-shaped endpoint, such as llama.cpp's server or vLLM, or merged and imported into Ollama.

`test_hearth.py` checks the parts. Every part must have examples to train on and examples to check. No held-out input may appear in training. The checker must give the held set's own answers full marks and a chatty non-answer none.

The other six homes come after Hearth, the same way: one shared Pip-steps layer, plus a small layer per home on its own words (row b7 in [`train-options.csv`](../../cloud-trials/conditions/rows/train-options.csv)).
