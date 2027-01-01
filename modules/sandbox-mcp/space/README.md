---
title: DERPYBase sandbox
emoji: 🐯
colorFrom: yellow
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
license: apache-2.0
short_description: Try DERPYBase Studio with a small model or your own AI
---

# DERPYBase sandbox (Hugging Face Space)

One public box with three doors behind one port:

| Path | What it is |
|---|---|
| `/` | The entry page, the same one the preview site opens on: all five parts (Core, Brain Carnival, Derpish, Studio, Enterprise) as live windows, with a guide any AI can walk (`/guide.txt`, `/guide.json`). The deploy stages it into `_apps/_entry/` (`space.csv` row `front`); a plain checkout without it serves Studio here instead. |
| `/studio.html` | DERPYBase Studio. Its ask box starts on the small model in this Space, and falls back to Savant and the rules. Visitors can still pick their own AI, or the small model inside their own browser. |
| `/mcp` | The sandbox MCP endpoint ([modules/sandbox-mcp](../README.md)): paste `https://<space>.hf.space/mcp` into Claude (Add custom connector) or ChatGPT (Developer mode, no auth). Each conversation gets its own throwaway store. |
| `/apps` | Everything else running here, from [`site/apps.csv`](../../../site/apps.csv), the same rows the preview site ships: the Studio suite and demo gallery, patient journeys, talking by voice, the Tableau workouts rebuilt in Studio, a century of robot care, the Wrecking Ball WebAssembly dashboard, a million bills checked by Derpish rules in your tab, the mistake catalogue and Derpy Pocket's demo. The deploy builds the ones made from rows (`python3 site/build_site.py --apps-only` stages them into `_apps/`). |
| `/v1/chat/completions`, `/v1/models` | The small model (llama.cpp's server), rate-limited per visitor and capped at a plan's length. |

Every setting is a row in [`space.csv`](space.csv). Nothing a visitor types is kept: the sandbox stores live in memory for an hour, and the model keeps no history.

## Put it online (Will's steps, about five minutes)

1. On huggingface.co: your avatar, **Settings**, **Access Tokens**, **Create new token**, type **Write**. Copy it.
2. On a computer with this repo (BEAST):
   ```
   pip install -U huggingface_hub
   hf auth login                       # paste the token
   python modules/sandbox-mcp/space/push.py <your-hf-name>/derpybase-sandbox
   ```
   `push.py` creates the Space if it doesn't exist (public, Docker, free CPU basic, under your own name, no
   organization needed), then uploads it. Making it by hand at huggingface.co/new-space first works too.
3. Wait for the build (the first start downloads the 1.8 GB model), then open
   `https://huggingface.co/spaces/<your-hf-name>/derpybase-sandbox`.

## Keep it in step with master (once)

`.github/workflows/space-deploy.yml` pushes the Space on every merge to master that changes what it ships. It needs one
repo secret: on huggingface.co/settings/tokens make a **fine-grained** token with **write** access to this Space only,
then add it on GitHub under the repo's Settings, Secrets and variables, Actions, as `HF_SPACE_TOKEN`. Without it the
workflow skips the push and stays green.

`push.py` uploads only the paths the Dockerfile copies. Box agents can run steps 2 and 3 with a write token that Will creates for that one Space.
