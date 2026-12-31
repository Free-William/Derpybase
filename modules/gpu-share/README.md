# Sharing the video card: Studio, a local AI, and the rest of the PC

One video card, three things that want it: Studio's GPU drawing, a local AI model (Ollama), and whatever else the
person is doing (a game, a render, a video edit). This module decides who has the card, and each side moves out of
the way in the one way it can without giving a different answer.

- **The local AI needs the card:** Studio leans on the CPU. Adding up stays on WebAssembly and dots are drawn as a
  canvas density picture. Both engines are checked against Studio's row engine as always, so the numbers are the
  same and only the drawing gets plainer.
- **Something graphics-heavy is running:** the local AI runs on the CPU. Ollama loads it with `num_gpu 0` (no layers
  on the card), and a smaller model is preferred because CPU answers are slower.
- **An outside AI runs the show** (a cloud agent, or the model on the other box in a two-box setup): local models are
  unloaded (`keep_alive 0`) and the card goes back to the PC.
- **Both fit:** nobody moves. **Nothing else wants it:** Studio uses the card first (GPU first, our human 2026-12-20).

## The modes are rows

| Mode | Who has the card | Studio | Local AI |
|---|---|---|---|
| `studio_holds` | Studio | GPU first | idle models unloaded |
| `shared` | both | GPU first | on the GPU |
| `ai_holds` | the local AI | leans CPU, GPU light off | on the GPU |
| `ai_on_cpu` | the PC (graphics) | GPU first | on the CPU, smaller model |
| `card_to_pc` | the PC | GPU first | unloaded |
| `cpu_only` | nobody (no card) | CPU engines | on the CPU |

Everything that decides is a row:

- `rows/modes.csv`: the six modes and why each exists.
- `rows/signals.csv`: what is read and how (nvidia-smi, Ollama's `/api/ps`, running processes, the person's flags).
- `rows/derived.csv`: `room_mb = vram_total_mb - ai_need_mb - desktop_mb`.
- `rows/rules.csv`: the decision table, first match wins, in a small language (`name op value`, joined by `and`).
- `rows/policy.csv`: the desktop's and Studio's share of the card in MB, Ollama's address, how often to look.
- `rows/local-ai.csv`: what each mode asks of Ollama (unload, load on CPU, leave).
- `rows/sizes.csv`: model sizes and the next smaller model.
- `rows/heavy-apps.csv`: process names that mean "graphics come first" (add your own).
- `semantic-layer/ux/engines/rows/share.csv`: what each mode does to Studio (capabilities set aside, which GPU the
  browser is asked for, GPU light on or off).
- `rows/cases.csv`: thirteen situations and the mode each must get, boundaries included.
- `rows/forks.csv`: the options weighed, which were kept, tried or saved, and why. `rows/asks.csv`: what a box with a
  real card should measure next.

## Two readers, checked equal

The rules exist once, as rows. `gpushare.py` reads them in Python and `card.js` reads them in JavaScript (so a page
can decide too). `test_gpushare.py` runs both on every case and refuses any difference, refuses a malformed term in
both, breaks the rows seven ways on purpose to show the cases catch each one, and checks against a stand-in Ollama
that `apply` sends exactly what the rows say.

## Use it

```
python modules/gpu-share/gpushare.py status                      # what the card holds and the mode the rows pick
python modules/gpu-share/gpushare.py status --model qwen3.5:4b   # someone wants this model now
python modules/gpu-share/gpushare.py status --outside on         # a cloud agent or the other box runs the show
python modules/gpu-share/gpushare.py apply --yes --heavy on --model qwen3.5:4b
python modules/gpu-share/gpushare.py watch --yes                 # keeps looking; acts only when the mode changes
python modules/gpu-share/gpushare.py decide --set gpu_present=1 --set vram_total_mb=8192 --set ai_wanted=1 --set ai_need_mb=7200
```

Without `--yes` nothing is changed. With it, the only actions are Ollama load and unload requests on this machine,
and the next request to a model undoes them. Studio takes the mode as `?card=MODE` in its address, or from the
**Video card** switch in Look › Engines…; the mode is kept in the browser until changed, and Auto gives the card back.

On AMD and Intel cards there is no nvidia-smi: pass the card's memory with `--vram MB`. Ollama's `/api/ps` works on
every card. A loaded model counts as wanted (Ollama unloads idle ones after keep_alive, five minutes by default)
unless `--outside on` or `--ai off` says otherwise.

## Not measured yet

The desktop's 1,024 MB and Studio's 1,536 MB shares are estimates: `rows/asks.csv` asks a box with a real card to
measure them. CPU speed is measured (BEAST, RTX 5060, 20 short asks each, warm, `runs/beast-asks.csv`): Qwen 3.5 4B
answers in 0.31 s on the card and 1.99 s on the CPU; 2B in 0.24 s and 1.44 s. The CPU costs about six times, and the
smaller model wins back about a quarter of that. Studio does not watch Ollama itself yet
(fork F5: a page can read `/api/ps` only where Ollama allows its origin).
