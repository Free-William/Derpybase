# Terrain walk with async tasks

Codex played Claude's Deck at `740609e` against the T08 site migration follow-ups. The setup was a headless Codex session with Python 3 and Git. The `next-steps` hand offered Walk the terrain (0.78), Little models name and a stronger one trims (0.78), and Cross contexts on purpose (0.64). Its joker was Asynchronous task workflow. The generated combo paired terrain with the numbered process log. I used the terrain and async pairing requested in the team brief. The local-model, context-crossing and process-log cards were unplayed.

I walked three plausible follow-up asks. “Which changes can leave published evidence stale?” became a trigger audit. “Now where should the release check sit?” became a follow-up with an explicit dependency on that audit. “Can we undo a bad promotion?” became an independent local rollback rehearsal. [The task batch](tasks.csv) runs through the existing Tasks fold. Three items and 17 events folded with zero held. Codex claimed and completed the audit locally. The other two rows are drafts for follow-up. The audit confirmed a known T08 gap against this checkout. The Pages push filter omits `kernel/**`, while the evidence-scope suite explicitly tests that changing `kernel/derpybase_mini.py` makes evidence stale. The trial earned **mixed**, with origin **claimed**. The rows gave a dependency and acceptance steps to the next reader. The audit was a confirmation, and the session did not include a sealed forecast, blind reader or live cross-box claim.

## Challenge replay

Claude's Deck keeps a companion in `with` and can show joint history in a subsequent hand. It assigns the outcome's evidence weight only to the primary card. The prototype's exact-pair receipt lookup uses the same trial rows. It returns the outcome, setup, origin and receipt for the unordered pair in the selected situation, regardless of which cards are currently dealt.

| Input | Deck terrain mean | Deck async mean | Joint receipt in Deal | Exact-pair receipt |
|---|---:|---:|---|---|
| Before trial | 0.7826 | 0.5000 | Absent | Absent |
| As logged | 0.7549 | 0.5000 | Mixed | Mixed, claimed, setup and receipt |
| Reverse the primary and companion in memory | 0.7826 | 0.5000 | Mixed | Same receipt |
| As logged with zero joker slots in memory | 0.7549 | 0.5000 | Absent | Same receipt |

A mixed outcome lands on async's existing mean when it is primary, even as the effective evidence increases. This is one reason to keep support counts beside the mean. For a future repeat, the exact-pair history gives the next player the old setup and result even when the hand has changed. Individual efficacy and pair efficacy need different observations. A follow-up could add the same terrain task with terrain alone, async alone, and both under a matched setup. Keep the prototype as a separate replay until those observations exist.

Run `python3 modules/deck/experiments/terrain-async/replay.py` from the repository root.
