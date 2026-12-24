# A DERPYBase sandbox any cloud AI can use (MCP)

Give someone's own AI (Claude, ChatGPT, anything that speaks MCP) a DERPYBase to try: it stages rows, runs the gate,
reads holds and receipts, and approves, each conversation in its own throwaway store. Nothing touches anyone's
computer or drive, and nothing is shared between conversations.

| File | One row is |
|---|---|
| `rows/tools.csv` | a tool: its name, whether it only reads (`readOnlyHint`, which ChatGPT uses to ask before writes), the kernel call, its arguments, and what the AI is told about it |
| `rows/limits.csv` | a limit: how long a store lives idle (60 min), how many at once (200), rows per batch (500), request size, allowed browser origins (none) |
| `rows/about.csv` | a line of the greeting every AI gets on connect |

`serve.py` reads the rows and calls the reference kernel's own functions (`kernel/derpybase_mini.py`). Standard
library only.

## Pilot a Studio tab a person watches

`pilot.py` adds five tools (`pilot_verbs`, `pilot_open`, `pilot_join`, `pilot_send`, `pilot_read`) and the tab's side over
plain HTTP (`POST /pilot/new`, `GET /pilot/CODE`, `POST /pilot/CODE/state`, `POST /pilot/CODE/report`). An AI opens a code
and hands the person a link, or joins the code the person's tab shows; then it sends the coach's own steps
([semantic-layer/ux/suite/trainer](../../semantic-layer/ux/suite/trainer/README.md)), never state, and the tab plays them on
the real controls where the person can rewind them or do them themselves. Only the conversation that opened or joined a
code can send to it. Codes and their queues live in memory and go after `pilot_minutes` idle. The tab's routes accept
only pages from the sandbox itself. `python -m unittest modules/sandbox-mcp/test_pilot.py` runs its checks over real HTTP.

Try: "Open a DERPYBase pilot, give me the link, then make bars of attendance by school and keep only the middle school."

## Run it

```
python modules/sandbox-mcp/serve.py --port 8711        # http://127.0.0.1:8711/mcp
```

Online, it runs inside the public Space ([space/](space/README.md)) at `/mcp`. Then:

- **Claude**: Settings or the + menu, Connectors, Add custom connector, paste `https://<space>.hf.space/mcp`.
- **ChatGPT**: Settings, Security and login, turn on Developer mode; then add a plugin with that URL and Authentication "No Auth".

Try: "load the example, show me what the gate held and why, then approve cust:aster."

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
