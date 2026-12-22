# Derpish order + adaptation packet (for Codex, Antigravity, ChatGPT, local models)

Three sets of 12 asks: `prompts.jsonl` (tuned: the cue rows were written on it), `prompts-heldout.jsonl` (blind, by Claude Haiku),
`prompts-blind2.jsonl` (blind, by Claude Sonnet, messy real-world wording). Each task has two modes:

- `write`: the model writes the Derpish step lines itself.
- `pairs`: the model only says which step comes before which ("A before B", "A with B"); code builds the rows.

For each line: open a FRESH chat, send `turn1`, take the reply, then send `turn2` in the SAME chat (that's the
mid-conversation change), take that reply. Temperature 0 if you can. No repo context, no tools.

Return one JSON line per task and mode to `replies-<set>-<who>.jsonl`:
`{"task": "W01", "mode": "write", "model": "<model id>", "where": "<box/app>", "reply1": "...", "reply2": "..."}`

Then: `ORDER_SET=<set|""> python order.py import replies-<set>-<who>.jsonl <who>-<set>` and
`ORDER_SET=<set|""> python order.py score runs/<who>-<set>.jsonl rows-out.csv`. Also worth a run: write 12 more blind asks
(rows/<newset>/tasks.csv, events.csv, constraints.csv) before looking at cues.csv, so the cue route gets a fresh honest score.
