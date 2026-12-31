# Bring your own AI

DERPYBase doesn't need any particular AI, and it doesn't need one at all: Studio plans dashboards with built-in rules when nothing else is set up. When you want a model's help, use the one you already have: a chat assistant, a coding agent, a model running on your own computer, or a cloud model with your own key. This page shows each way in, from no install at all to Studio's own ask box.

**Models were never the bottleneck. The process is.** Each way in below gives the model the same thing: the dictionary to check against, the rules as rows, and permission to say "held" instead of guessing. That's why a small model on your own computer can do useful work here, and why switching models changes the quality of the plans, not what's allowed.

## 1. In any chat, with nothing installed

Paste a [starter](../starters/README.md) into ChatGPT, Gemini, Claude, Le Chat, or a chat app running a local model (LM Studio, Jan, Open WebUI). Each starter is one prompt plus an invented sample, and it works the same in any of them. For your own work, [use the AI workflow anywhere](07-use-the-ai-workflow-anywhere.md) gives four habits that fit in any chat.

If the assistant can read files, give it [`DERPYBASE-ALL-IN-ONE.md`](../DERPYBASE-ALL-IN-ONE.md) (everything) or [`DERPYBASE-ESSENTIALS.md`](../DERPYBASE-ESSENTIALS.md) (the core). A chat follows the rules on the honour system: [the starters page](../starters/README.md) says what that means and how to check it.

## 2. With a coding agent on the repository

Any agent that can read and edit a folder can work on DERPYBase, because the work is mostly rows: CSV files that Studio, the kernel and the modules read. Point the agent at [`AGENTS.md`](../AGENTS.md) first. Codex reads it on its own; for Claude Code, Gemini CLI, Cursor, Aider and others, say "read AGENTS.md first" in your first message, or add a line to that tool's own instructions file. Many of these agents can run on a local model through Ollama or LM Studio: the tool's own docs say how.

This is how Groovy was built by talking: each ask wrote rows, and the page drew them ([Groovy](../modules/groovy/loft/README.md)).

## 3. Inside Studio: the ask box

The Dashboard tab's ask box ("Build it in front of me") has a picker beside it that chooses who plans the dashboard. The choices are rows in [`semantic-layer/ux/byom/providers.csv`](../semantic-layer/ux/byom/providers.csv):

| Kind | Choices | Cost | What you set |
|---|---|---|---|
| Built in | The rules (the default), and Savant, DERPYBase's own small model | Free | Nothing for the rules; start Savant with one command |
| Your own AI chat | ChatGPT, Claude, Gemini, Copilot or any other chat you already use, by copy and paste ([relay](../semantic-layer/ux/relay/README.md)) | Free with their free plans | Nothing: no key, no install, no account of ours |
| In this browser | A small model that runs inside the tab through [WebLLM](https://webllm.mlc.ai) on WebGPU | Free, private, nothing to install | Nothing: pick a size from [`browser_models.csv`](../semantic-layer/ux/byom/browser_models.csv) if you want one other than Qwen3.5 2B |
| On this computer | Ollama, LM Studio, a llama.cpp server | Free, private | The model name, if you want one other than the default |
| Cloud, with your own key | OpenRouter, Claude (Anthropic API), OpenAI, Gemini | Your provider bills you | Your key and a model name |
| Anything else | Any server that speaks OpenAI's `/chat/completions` (vLLM, LocalAI, a company gateway) | Yours to say | Its address, and a key if it needs one |

**Your own AI chat (nothing to set up).** Pick "Your own AI chat" (on the public demo sites a **✨ Use your own AI** button beside the ask box does it in one press), type what you want to see and press the ask button. Studio writes the question, copies it, and opens the AI you choose in a new tab, with the question typed in where that site takes it from the link. Press Enter there, press the Copy button under its answer, come back and paste it. Studio checks the answer with the same gates as any model's before it builds anything, and an answer that isn't a plan is refused in the panel so you can paste again. There are two looks, chosen in the picker: **Three steps**, a panel on the right that walks you through, and **One button**, a pill in the corner where Ctrl+V anywhere on the page takes the answer. The AI sites, both looks and every word you read are rows in [`semantic-layer/ux/relay`](../semantic-layer/ux/relay/README.md). The entry page's guide uses the same rows to hand its walkthrough to your AI.

**Let your AI work the page (the public sandbox only).** On the [sandbox Space](https://freewilliam-derpybase-sandbox.hf.space/studio.html), a **🔗 Connect your AI** button beside the ask box shows an eight-letter pairing code, the connector address (`…/mcp`) and a message to paste to your AI. Add the address once as a connector in Claude or ChatGPT (same steps as in section 1's MCP note, below), paste the message, and talk to your AI as usual: it reads the board and the field list with `studio_look`, sends a dashboard plan with `studio_plan`, and with `studio_do` redraws a tile as another chart, switches a dictionary filter on a tile, focuses the whole board on one value (as a click on a bar does), takes tiles off, clears the board or leaves you a note. A change goes through the same rules as the menus: a donut of a ratio is refused with the chart menu's reason. Every plan goes through the same eight gates and is built in front of you, step by step; the AI reads back what built and what was held, and why. There are two looks: **Three steps**, a panel on the right with the steps and a list of what your AI did, and **Corner pill**, a small dark bar at the bottom with one Copy setup button, a bubble for each thing your AI does and a glow on the tile it changed. Smaller and ⤢ switch between them, and the page remembers your choice. It works only on the page that shows the code, the code ends when you press Disconnect or after 30 quiet minutes, and no data rows leave the page. What it can do is a list of rows ([`studio_actions.csv`](../modules/sandbox-mcp/rows/studio_actions.csv)); the limits are rows too ([`limits.csv`](../modules/sandbox-mcp/rows/limits.csv), the `link_` rows).

**A model in the tab (nothing to install).** Pick "A small model in this browser" and press Done. The first time, the browser downloads the model (about 1.1 GB for the default Qwen3.5 2B, 335 MB for Qwen3 0.6B) from Hugging Face and keeps it; later visits load it in seconds. It needs WebGPU: Chrome or Edge, Safari 26, or Firefox on Windows. While it downloads, asks don't wait: Savant and the rules plan them, the picker shows the percentage, and a toast says when it's ready. Nothing you type leaves the page. Every model in the list has a 4,096-token window, so Studio sends only your project set's fields. This is the choice for a public Studio: visitors get a real language model with no server and no key. Measured in Chrome on a desktop GPU: Qwen3.5 2B planned 5 of 5 test asks; the 0.6B and 1B sizes mostly didn't, so start with the default.

**Set one up in a minute (Ollama).**
1. Install [Ollama](https://ollama.com/download), then run `ollama pull llama3.2` (about 2 GB). A bigger model plans better if your computer has the memory.
2. Open Studio from [Derpy Home](../installer/README.md) (`derpy open studio`), or serve the folder with `python -m http.server` in `semantic-layer/ux` and open `http://localhost:8000/studio.html`. Ollama accepts calls from pages on localhost and 127.0.0.1 as it is. For `studio.html` opened straight from disk, start Ollama with `OLLAMA_ORIGINS=*` instead.
3. In the Dashboard tab, press the picker beside the ask box, choose Ollama, press **Test**, then **Done**. Ask for a dashboard.

LM Studio needs CORS switched on in its Developer tab. A cloud provider needs only your key.

**What happens to your ask.**
- **What is sent:** your words, plus the names, roles, grains and meanings of the fields in your project set (the field list's "N of M"), and the dictionary's "avoid" pairs. Keeping to the project set keeps the prompt small enough for a small local model. No data rows are sent. They go only to the address shown in the picker.
- **What comes back** must be one plan: a title and up to six tiles, each with fields to group by, numbers to show, a chart type and a reason. The keys and limits are rows in [`contract.csv`](../semantic-layer/ux/byom/contract.csv), and the prompt is written from those rows.
- **Eight gates** check every tile ([`gates.csv`](../semantic-layer/ux/byom/gates.csv)). They hold a field the dictionary doesn't have, a field on the wrong shelf, an unbuilt measure, a chart Studio doesn't draw, too many fields, a tile with no reason, and a number grouped by a field the dictionary says to avoid it with. A held tile is named in the build log with its gate; the tiles beside it still build.
- **Studio computes every number.** The model only chooses fields and charts. The passing tiles are built in front of you through the same field list and shelves you use, exactly as the rules build them.
- **When your AI doesn't answer** (not running, a bad key, a reply that isn't a plan), Studio tries Savant if it's running, then the built-in rules, and the log says why.
- **Your key** stays in your browser, and only for the tab, unless you tick "remember on this computer". It's sent only to the provider you chose.
- **Esc** stops a slow model, and nothing is built.

**Savant, the small fallback.** Savant is a small model made of rows, not a language model. It needs no download and no graphics card: `python modules/savant/fallback/serve.py` serves it at `http://127.0.0.1:8701/v1`. It plans simple bar and table dashboards from the field list, and it says plainly when an ask is beyond it. Its benchmark and results are in [`modules/savant/fallback`](../modules/savant/fallback/README.md).

## 4. On your own DERPYBase

Derpy Home serves Studio from 127.0.0.1, so a local model works without any settings. `derpy ai` lists the choices and says which local servers are running now, and `derpy doctor` shows a **Local AI** line. derpy itself never calls a model and never holds a key: it only checks the local addresses on your own computer.

Studio on your own data (`derpy studio`) keeps its own plain-words box, without a model. That page is cut off from the network on purpose, so your data can't leave through it. Letting it reach a model through Home is a security decision, and it waits for that review.

## Which model?

Measure it on your own asks. `BYOM_PROVIDER=ollama BYOM_MODEL=llama3.2 node semantic-layer/ux/byom/test_byom_live.js` serves Studio from 127.0.0.1, sends five asks to a real model, and reports how many tiles each built and which gates held the rest. A model that plans badly is a finding, not a failure.

What has run so far:
- Every provider path has been checked against stand-in servers in a real browser: 89 checks in `byom/test_byom.js`, and 25 deliberate breaks in `byom/mutations.js`, each one caught.
- **Ollama, live on BEAST** (Windows 11, RTX 5060, Ollama 0.40), five asks per model, no page errors in any run:

  | Model | Asks that built a tile | Tiles | What held the rest |
  |---|---|---|---|
  | gemma3:4b | 4 of 5 | 7 | the pairs gate, on PMPM by provider |
  | phi4-mini | 3 of 5 | 3 | an invented field (`total_revenue`) on one ask; it declined PMPM by provider itself |
  | llama3.2:3b | 2 of 5 | 2 | measures on the categories shelf, on three asks |
  | Savant | 3 of 5 | 3 | it declined one ask; the pairs gate held one |

  No model got PMPM by provider through. Since that run, a measure on the categories shelf (or a dimension on the numbers shelf) is moved to its own shelf and the log says so, instead of the tile being held, which was llama3.2:3b's only kind of miss. A model name that isn't installed (Ollama reads `llama3.2` as `llama3.2:latest`) now falls to the closest chat model the server has, and the Model box lists the installed ones. Embedding models are left out of both, and out of `derpy ai`.
- LM Studio and the cloud providers haven't been run live yet. The live check above is the way to try one.

**Our pick for now:** gemma3:4b on a computer with a graphics card, and Savant when nothing else is running. These are early numbers from five asks on one layer, so measure on your own asks.
