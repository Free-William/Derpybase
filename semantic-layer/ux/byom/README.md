# Bring your own AI: the ask box, any model

The Dashboard's ask box can send your words to a model you choose instead of the built-in rules: one on your own
computer (Savant, Ollama, LM Studio, llama.cpp), a cloud model with your own key (OpenRouter, Claude, OpenAI, Gemini),
or any OpenAI-compatible server. How to set each one up, and what is sent: [docs/32](../../../docs/32-bring-your-own-ai.md).

The choices, the reply contract and the gates are rows. `byom.js` only reads them.

| File | One row is |
|---|---|
| `providers.csv` | a choice: kind, API shape, address, default model, whether it needs a key, its fallback order, the note on letting a browser page call it, and how it is called: the cap (`max_tokens`) and the name the API takes it under (`cap_param`), how thinking is turned off (`thinking_off`: `chat_template_kwargs`, `reasoning_effort`, or blank when the API has no switch), and the models that refuse a temperature (`no_temperature`) |
| `contract.csv` | a key a plan or tile may carry: its type, allowed values, limit, and the line the prompt gives the model about it |
| `gates.csv` | a gate and what it refuses |
| `browser_models.csv` | a model that can run inside the tab (WebLLM): its download and memory size (WebLLM 0.2.89's own figure), what it's good for, and which is the default |
| `choice_aliases.csv` | a plain synonym a model may write for a choice (`bar` for `bars`), read as what it means and named in the log |
| `title_claims.csv` | a promise a tile's title can make (Top 5, sorted descending) and the setting it needs: a missing setting takes it, a contradicting one is held by the claims gate |
| `../relay/*.csv` | the provider row `relay`: a visitor's own AI chat (ChatGPT, Claude, Gemini…) by copy and paste, with its sites, two looks and words as rows ([relay](../relay/README.md)) |
| `not_chat.csv` | a name pattern for models that can't plan (embedding, reranking, speech), left out of the Model box and `derpy ai` |

How a plan travels: the prompt is written from `contract.csv`, the field list (names, roles, grains, approvals,
meanings of the fields in your project set, never data rows) and the dictionary's avoid pairs. The reply is read as one JSON object, each tile passes or
is held by the gates on its own, and the passing tiles go through Studio's own `agentSteps()`, so they're built exactly
as the rules build theirs. If the chosen model fails, the next ready built-in row that speaks a model API (Savant)
is tried, then the rules. `runAgent` is wrapped last, after the Flows, Hybrids, Adapt and Feel wrappers, and the
model's plan stands in for `agentPlan` only for that one build.

The in-browser model's code is a JavaScript module that `import()` runs inside Studio's page, so Studio imports only
an address that a `webllm` row in `providers.csv` names, with its version pinned in the URL (today
`https://esm.run/@mlc-ai/web-llm@0.2.89`). Any other address, typed in the picker or left in localStorage, is refused
and the ask falls back. `import()` has no integrity option, so there is no SRI hash; the exact-match pin is the guard.

## Evidence

- `node byom/test_byom.js`: 138 checks in a real browser against stand-in servers. Each gate has a known-bad tile it must hold.
- `node byom/mutations.js`: 47 deliberate breaks, each one caught.
- audit3 (2026-12-26): every call states its cap and its thinking from the provider row; a reply that ends with
  `finish_reason: length` (or Anthropic's `max_tokens`) is named as cut off after N tokens, apart from a reply that
  isn't a plan; `parse()` drops `<think>` blocks, closed, opened by the template, or cut off unclosed; Esc and the time
  limit call WebLLM's `interruptGenerate()`; a browser with WebGPU but no adapter is told so before the module is
  fetched; a title's claim ("Top 99") still meets the contract's limit. byom.js is embedded in `studio.html` by
  `embed.py`'s `byom_js` slot; this change re-filled that one slot (the full `studio_bridge.py` rebuild stops on an
  unrelated round-trip difference on master).
- Live in real Chrome on BEAST with WebGPU, the in-browser model on the public Space (12-16): Qwen3.5 2B was ready in 157 s and planned 5 of 5 asks (18 tiles, 1 held); Qwen3 0.6B built 0 (it writes `bar`, now read as bars) and gemma3 1B's replies were unreadable. The 2B titled tiles "Top 5" and "Sorted Descending" without the settings: the claims gate rows came from that.
- `BYOM_PROVIDER=savant node byom/test_byom_live.js`: the same page, served from 127.0.0.1, against a real model server.
  Against Savant (`modules/savant/fallback/serve.py`), 3 of 5 asks built a tile, one was declined, and the pairs gate
  held PMPM by billing provider.
- Live on BEAST with Ollama (Habitat 588): gemma3:4b built tiles for 4 of 5 asks, phi4-mini 3, llama3.2:3b 2. There were no page errors, and PMPM by provider never got through. Follow-ups in: `contract.csv` labels `rows` (categories) and `vals` (measures) with row-driven shelf aliases (`categories|dimensions`, `measures|values`), misplaced fields move to their own shelf, an empty or uninstalled local model reads `/v1/models` and skips non-chat models (`not_chat.csv`), prose with stray braces or trailing commas is recovered, empty silent plans (`tiles: []` with no `refusals`) fall back instead of leaving a blank board, and `derpy ai` / `derpy doctor` distinguish servers running with no chat models.
- `python -m unittest installer.test_installer.LocalAI`: `derpy ai` reads these rows and looks only at loopback addresses.

## The gamer check

Checked against Civilization VI's advisor (a suggestion says who made it and why, and can be ignored), Factorio's
quick bar (the choice sits where you work, one press away), and Hades' restraint (one cue, then quiet).

- The picker shows who plans right on the button: a grey dot for built in, green for your own computer, blue for the cloud. The dot grows on hover.
- The picker pops in with a short scale-and-fade, and **Test** answers with the time it took or a fix in plain words.
- While a model thinks, the button says who you're waiting on and that Esc stops it, with a light sweep across it.
- Sounds reuse Studio's Feel cues (open, toggle, done, refuse, close) and follow its mute.
- With reduced motion there is no pop-in and no sweep: the busy button gets a steady dashed outline instead.
- Held tiles are named in words with their gate, never shown by colour alone.

## What this does not show yet

- LM Studio and the cloud providers haven't been run live yet. The live check is ready for anyone who can run one.
- The picker covers the Dashboard's ask box. The adaptive workspace's proposals (`ADAPT.propose`) and the Flows and Hybrids routes still come from rules.
- Studio on your own data (`derpy studio`) has no model: that page is cut off from the network on purpose, and reaching a model through Home waits for a security review.
- The picker uses its own light colours, not the theme's.
