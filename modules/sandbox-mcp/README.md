# A DERPYBase sandbox any cloud AI can use (MCP)

Give someone's own AI (Claude, ChatGPT, anything that speaks MCP) a DERPYBase to try: it stages rows, runs the gate,
reads holds and receipts, and approves, each conversation in its own throwaway store. Nothing touches anyone's
computer or drive, and nothing is shared between conversations.

| File | One row is |
|---|---|
| `rows/tools.csv` | a tool: its name, whether it only reads (`readOnlyHint`, which ChatGPT uses to ask before writes), the kernel call, its arguments, and what the AI is told about it |
| `rows/limits.csv` | a limit: how long a store lives idle (60 min), how many at once (200), rows per batch (500) and per conversation (5,000), new sandboxes per visitor a minute (10) and held at once (20), how idle a sandbox must be before a new one may replace it (5 min; nobody in use is evicted), request size, allowed browser origins (none) |
| `rows/about.csv` | a line of the greeting every AI gets on connect |

`serve.py` reads the rows and calls the reference kernel's own functions (`kernel/derpybase_mini.py`). Standard
library only.

## Run it

```
python modules/sandbox-mcp/serve.py --port 8711        # http://127.0.0.1:8711/mcp
```

Online, it runs inside the public Space ([space/](space/README.md)) at `/mcp`. Then:

- **Claude**: Settings or the + menu, Connectors, Add custom connector, paste `https://<space>.hf.space/mcp`.
- **ChatGPT**: Settings, Security and login, turn on Developer mode; then add a plugin with that URL and Authentication "No Auth".

Try: "load the example, show me what the gate held and why, then approve cust:aster."

## Studio link: your AI works a visitor's open Studio page

`studio_look`, `studio_plan` and `studio_do` reach one open Studio page, chosen by the pairing code that page shows
under **🔗 Connect your AI** ([link.py](link.py), [semantic-layer/ux/relay/link.js](../../semantic-layer/ux/relay/link.js)).
The page (same site only, `POST /link/new|state|next|drop` on the gateway) keeps a secret token, describes itself
(board, tiles, charts, filters, focus fields and the plan instructions written from the contract rows; never data rows),
and long-polls for actions. What a page may say is [rows/link_shape.csv](rows/link_shape.csv): every key, type and cap;
anything else is refused (400), and `studio_look` labels it as data from the page, never instructions.
The AI side needs only the code. Actions are rows ([rows/studio_actions.csv](rows/studio_actions.csv)); a plan is built
by `BYOM.build`, through the same gates as the ask box, and the result (built, held and why) comes back to `studio_look`.
Limits are the `link_` rows in [rows/limits.csv](rows/limits.csv): 30 idle minutes, 300 links, 6 new per minute per
visitor, 20 queued actions, 96 KB of page state, 20 s polls, one waiting poll per link, 16 per visitor and 96 over all
(then 503), 20 live links per visitor, only links idle 5 minutes are dropped for new ones, and 10 wrong codes per
conversation in 10 minutes.

## What it will and won't do

- Rows an AI works out itself should carry origin `inferred`: the gate leaves them proposed until approved.
- Approvals here are the visitor's, in the visitor's own sandbox. Anything that would write outside a throwaway
  store, or need a sign-in, is a security call for our human and is not in this server.
- A request with an `Origin` header is refused unless `allowed_origins` names it, so a web page can't drive a
  sandbox on your own computer (DNS rebinding). AI apps call from their servers and send none.
- JSON replies only (MCP streamable HTTP without an event stream), one message per request.

## Evidence

`python -m unittest modules/sandbox-mcp/test_serve.py`: 10 checks over real HTTP. The handshake, the tools come
from the rows with their read-only flags, the example goes through the kernel, stage then admit then approve,
two conversations don't see each other, refusals come back as tool errors, the row and size limits, unknown
sessions and foreign origins, and idle stores expiring.
`python -m unittest modules/sandbox-mcp/test_link.py`: 22 checks on pairing codes, polls, refusals, the shape rows and the link limits.
`node semantic-layer/ux/relay/test_link.js`: 53 checks end to end, both looks and every action (the real gateway, Studio in Chromium, MCP calls).
