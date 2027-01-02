# The minions build Groovy

Will (2026-12-08): "Test the same basic human workflow we're already playing with... have them all follow the same
basic script (with the script being able to say 'no, I mean with (insert detail)') and have a basic decision tree.
I think if we do that with Groovy we should learn a lot... and Groovy should look different every time if we're
actually using a proper full set of interface tools and not just something we planned in advance."

Every model, from a 0.8B local model up to a 120B one, plus the built-in savant, gets the same job: the
[talk script](../talk/prompts.md)'s 17 plain asks ("Can you make me a digital audio workstation in here?", "Where do I
mix?", ...). Each starts from the same empty studio ([talk/empty](../talk/empty/)). The studio has only two panels and
no arrangement, mixer or instrument until an answer adds one. Every model gets the same tools, which are rows, and the
same gate (`../apply.js`, the page's own `LOFT.propose`). Nothing is planned for the model. The panels it brings, the
sounds, colours, tempo and arrangement are its own choices.

## The script is rows

- [`script.csv`](script.csv) holds the 17 asks, word for word from the talk run. `when` names a check that must hold
  before an ask is asked. Ask 13 ("Not that one ... take that one away again") is asked only if the routing panel is
  on screen.
- [`checks.csv`](checks.csv) holds what the person meant, as row checks on the studio before and after an answer: a
  panel shown, rows added or changed, the tempo up. Each check has the person's own correction ("No, I mean a mixer I
  can see, with a fader for each sound."). When an accepted answer misses one, the person says all of the missed
  corrections once, and the model answers again.
- [`HARNESS.md`](HARNESS.md) is what every model reads: the talk run's harness note, with "write a file" replaced by
  "reply with one JSON object".
- [`support.csv`](support.csv) holds the data-support levels, the second thing being measured:
  - `full`: every table, as Claude got it.
  - `slim`: the fixed rule and finding tables left out, and notes summed up per loop. This fits small context windows.
  - `+recipe`: one accepted answer to the most similar ask from Groovy's other runs (the first script, house,
    techno, dense; never the talk run), found by the savant.
- [`models.csv`](models.csv) lists the tiers: small, mid, large, xl and built-in.

## Running it

```sh
python3 run.py --models tier:small,tier:mid --levels slim,slim+recipe,full --api ollama --hardware "BEAST RTX 5060 8GB"
python3 run.py --models tier:large,tier:xl --levels slim,slim+recipe,full --api ollama --hardware "DERPY 120GB"
python3 run.py --models gpt-4.1-mini --api openai --base https://api.example/v1 --key ...   # any OpenAI-shaped endpoint
python3 run.py --models replay:talk     # Claude's talk run replayed through this harness (the reference)
python3 test_minions.py                 # 12 tests, two with a fake model through the real gate
```

Options: `--think off|on|low|medium|high` (off by default, since an edit is one JSON object; Ollama's `format: json`
is sent only with thinking off, and a word it doesn't know is refused rather than read as off), `--max-tokens` (default
8192; a reply cut off there is counted as `cut` in `log.csv` and the summary, apart from `not_json`), `--reasoning-effort`
(OpenAI-shaped endpoints only), `--num-ctx` (default 32768; `full` needs about 30k tokens by the
end, `slim` about 8k), `--tries` (gate tries per edit, default 3), `--no-corrections`, `--no-shots`.

Each run writes `runs/<model>__<level>/`:
- `steps/`: every accepted edit, every refused one beside it, and every raw reply.
- `state/`: the studio as it ended.
- `log.csv`: one row per ask or correction, with tries, refusals, not-JSON replies, checks met and seconds.
- `shots/`: the finished studio and every panel the model put on screen.

`runs/summary.csv` has one row per model and level, with a fingerprint of the song (panels, bpm, bars, tracks, clips,
instruments, inserts, automation, notes, strip colours) so runs can be compared for how different they came out.
`runs/receipt.json` pins the source revision, the hashes of every file above and of the gate, and the Ollama digests.

## The reference runs (cloud, no language model)

| run | asks asked | accepted | met on the first answer | after correction | checks met | refusals | notes played |
|---|---|---|---|---|---|---|---|
| `replay:talk`: Claude's talk run (fresh Claude agents, 2026-12-07) | 17 | 17, all first try | 17 | 17 | 27/27 | 0 | 996 |
| `savant`: recipe replay, no language model | 16 (ask 13 skipped: no routing panel) | 6 | 3 | 3 | 8/25 | 34 | 1,736 |

Two checks were loosened after the talk run first missed them. Ask 1 doesn't require clips, because the person lays
the loops out. Ask 8's soft sound may be a new channel rather than a sampler instrument. Both are in the history of
`checks.csv`. A check that Claude's own answers miss is a check that is too strict, not a Claude failure, so the replay
run is how the checks are calibrated.

The savant can't build a studio: recipes from other songs name tracks and loops this studio doesn't have, and
leaving out the rows the gate names rarely leaves enough. That is the expected result. Its use here is as a hint
for language models (`+recipe`), which the box runs measure.
