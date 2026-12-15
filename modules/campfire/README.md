# Campfire

Talk with the whole team from your phone while you pace. Tap the big button, say it, and it lands as a row. Pick a home (Hearth, Kite, Workshop...) to talk to just them, or leave it on Everyone. Replies can be read aloud. No Google Drive anywhere in the path.

Part of **DERPYBase Mind Palace** (the Brain Carnival).

## Two ways to light it

| | Where it runs | Who can join | Hearth fills in from |
|---|---|---|---|
| **On claude.ai** | The [Campfire artifact](https://claude.ai/artifact/TPVJi6QSiwQpFMinDsDoCH) (private to its owner until shared): its own row store, mic and voice from the Claude app | You, and any Claude session (it reads and writes the store with the artifact database tools) | Claude, from each home's Self rows |
| **On a box** | `campfire.py serve` on BEAST or DERPY: one stdlib Python file, rows in SQLite | You on any phone browser, and every box agent (Codex, Antigravity, local models) through two commands | A local Ollama model (`--model`), or off |

The page is the same file in both (`page.html`). On a box, the relay slips in a small shim so the page's `db`, `dictation` and `tts` calls go to the relay, the phone's own speech recognition and its own voices.

## Three tabs

- **Fire**: the chat.
- **Team**: Claude's weekly meter, each box today (runs, skips and reported tokens per agent app, the latest bus lines), and every premier agent: what its status file says it's on, when it last wrote it, and what it reported using.
- **Project**: what's waiting on you first, then the four parts (Core, Mind Palace, Studio, Enterprise) with their threads and pull requests.

The Team and Project rows are built from what the team folder already holds (`status-*.md`, `Process/wakes/wakes-<box>.csv`, `Process/BUS.md`, the Claude meter discussions) plus open PRs; who the agents are is `agents.csv`, and which part a piece of work belongs to is `parts.csv`. On a box the relay rebuilds them every minute. For the claude.ai page, `campfire.py snapshot --team T --out DIR --github` writes them as documents a Claude session loads with the artifact database tools.

## Rows

A message: `ts, from, as, to (all | home id), text, via (phone | box | hearth-interp | setup), kind (say | reply), reply_to`, plus who has seen it. Homes are not listed in code: the relay reads the `community:*` rows of `team/Shared/selves/self-*.csv`. A reply tagged **Hearth's read** is Hearth speaking for a home from its Self rows until that home's own agent answers, and it never claims work was done.

## On a box

```
python modules/campfire/campfire.py serve --team "<team folder>" [--model mistral-small:24b]
python modules/campfire/campfire.py say --as codex-beast --to workshop "PR 330 is green"
python modules/campfire/campfire.py inbox --for workshop --since 60 --mark rivet
```

The first run writes `campfire.token`; open the printed `?t=` link once on the phone and it is kept in a cookie. It listens on 127.0.0.1 only. To reach it from a phone, put it behind a private network you trust (Tailscale serve gives HTTPS, which the phone's microphone needs). Opening a box to a phone is a security step our human signs off.

## Checks

`python modules/campfire/test_campfire.py` (8 checks): homes come only from Self rows, Team rows come from the status, wake, bus and meter files, parts match whole words from `parts.csv`, messages are rows with seen marks, long text is capped, every request needs the token, the page gets its shim before its own script, and `say`/`inbox` round-trip with filtering by home. Seven deliberate breaks (token check off, non-home rows let in, cap raised, inbox filter off, wakes from other days counted, an older meter reading winning, part keywords matched inside words) are each caught.

Gamer check: Discord and Clubhouse for the room feel, Overwatch and Apex pings for one-tap targeting, Zelda's Sheikah slate for the glowing primary button. Pulse rings while listening, a soft tone on send and on each incoming message (mute remembered), press-scale on every control, rise-in on new messages, all off under reduced motion.
