# Relay: your own AI chat does the demo's AI part

On the public demo sites, the AI parts can't lean on the small model the site runs beside it: on two shared CPUs it
took over three minutes for one ask and named things that don't exist (12-30). Most visitors already have a far better
AI in another tab. The relay lets them use it, with no key, nothing to install and no account of ours:

1. **Pick your AI.** The page writes the question, copies it and opens ChatGPT, Claude, Gemini, Copilot or any other chat
   in a new tab, with the question typed in where the site takes it from the link.
2. **Ask it.** Press Enter there (or paste first, if the box is empty).
3. **Bring the answer back.** Press the Copy button under its answer and paste it on the page.

The page checks the answer exactly as it checks any model's: in Studio's ask box the reply contract and the gates
(`../byom/contract.csv`, `../byom/gates.csv`) pass or hold every tile, and Studio computes every number. Nothing a
chat says is trusted, and nothing is sent by the page itself.

The deterministic path stays first: the built-in rules are still the default planner, and the relay is offered beside
them, not instead of them.

| File | One row is |
|---|---|
| `sites.csv` | an AI chat: its name, the mark on its button, where it opens, the link that types a question in (`{q}`) and the longest question it carries, whether that link has been tried live, and the account it needs |
| `looks.csv` | a look: **card** (three steps in a panel on the right) or **baton** (one pill in the corner), which is the default, and who each suits |
| `steps.csv` | the words of each step in each look |
| `tasks.csv` | a job a page hands over (`studio-ask`, `guide`): what it expects back, how long a person may take, the opening and closing lines of the question, and what to say when a paste is or isn't the answer |
| `where.csv` | a site where the offer shows by itself (the Hugging Face sandbox, GitHub Pages, preview.derpybase.org); any page shows it with `?relay=1` |

`relay.js` reads the rows; `RELAY.ask({task, system, user, accept, signal})` is the one entry point and returns the
pasted text once `accept` says it's the answer. Studio's ask box uses it through the provider row `relay` in
`../byom/providers.csv`. The entry page's guide (`site/entry.py`, marker `<!--ENTRY:RELAY-->`) draws one button per
`sites.csv` row and hands over the walkthrough: the short ask typed into the link, the whole of `guide.txt` on the
clipboard for a chat that can't open links.

## Two looks

| | Three steps (card) | One button (baton) |
|---|---|---|
| Where | A panel on the right; the board stays visible | A pill in the bottom corner |
| Path | Numbered steps that tick off, a line fills between them | One press copies and opens your usual AI |
| The answer | A paste box and a big Paste button | Ctrl+V anywhere on the page, or Paste |
| Suits | A first time | Everyone after that |

Gamer check: checked against Hades' boon pick (big, labelled choices, one press), Mario Kart's item roulette (one button,
the last pick remembered) and Celeste's assist menu (the help is there, plain, never in the way). Each press has a cue
from Studio's Feel rows (open, snap, done, refuse, close) under its mute; the current step breathes, a finished step
pops to a tick, a wrong paste shakes once and says what to do in words, and coming back to the tab pulses the Paste
button. Reduced motion (or Studio's calm setting) drops every animation and marks the current step with an outline.

## Evidence

- `node relay/test_relay.js`: 49 checks in a real browser on the real Studio page, with the visitor's AI tab recorded
  and the paste a real paste: rows, where the offer shows, both looks, the copy (field names, no data rows), the link,
  a wrong paste refused, a chatty answer in a code block built through the gates (which still hold an invented field),
  Ctrl+V anywhere, a paste into the page's own box left alone, Esc and close, the clock, reduced motion.
- `node relay/mutations.js`: 11 deliberate breaks, each caught.
- `python3 site/test_entry.py`: the guide's AI buttons come from `sites.csv`.

## Not checked yet

- The typed-in links (`prefill_tried` = `no`): `chatgpt.com/?q=` and `claude.ai/new?q=` are the sites' own link forms,
  but this sandbox can't reach either site. Until a person or a box tries them, `prefill_max` stays at 3,500
  characters, so Studio's longer question (about 4,700) is copied and pasted rather than typed in, and the guide's short
  ask (about 850) is typed in. Either way the question is on the clipboard.
