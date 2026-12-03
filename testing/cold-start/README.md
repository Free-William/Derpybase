# Cold-start tests: real people, no help

**Goal:** find out where DERPYBase breaks for people who have never heard of it, before anyone else finds out for us. Every check so far has been by AI models that already know the project, or by fresh AI readers. None has been by a person who has never heard of Pinwheel, Saltmarrow or Team DERPY, working without help. That gap is what this kit closes.

It takes **about 45 minutes per person** and **three people**: one data person, one hobbyist who doesn't code, one developer. Nothing here needs the tester to know anything in advance, and the kit itself never explains DERPYBase: finding out whether the repository explains itself is the test.

| File | Who uses it | What it's for |
|---|---|---|
| [`invite.md`](invite.md) | You (the host) | The message to send, ready to paste. Three versions, one per tester |
| [`tasks.md`](tasks.md) | The tester | Four short tasks, no hints. Send the link, or paste it in the call |
| [`observer-sheet.md`](observer-sheet.md) | You, during a live call | What to write down, and the four rescue levels (every rescue is a finding) |
| [`feedback-form.md`](feedback-form.md) | The tester, at the end | Ten questions. Also on GitHub as an issue form: **New issue → Cold-start feedback** |
| [`results/`](results/README.md) | Whoever writes up | One row per finding, so findings become fixes and the next run can show what changed |

## The host's checklist

1. **Pick three people** who fit the rules below. One of each profile is ideal; two is still useful.
2. **Pick their track.** The data person and the developer take the *run* track (install DERPYBase, open Studio). The hobbyist takes the *chat* track (a starter with the AI assistant they already use; nothing to install). The chat track works on `master` today. The run track needs the installer and the Studio merge to land first; until then, give it only to the developer, on the preview branch named in [`tasks.md`](tasks.md#before-you-start-run-track).
3. **Send the invite** from [`invite.md`](invite.md). Don't add anything about what DERPYBase is.
4. **Run the session**, live or on their own:
   - *Live (best):* a video call with screen sharing, recorded if they agree. You keep the [observer sheet](observer-sheet.md) and mostly stay quiet.
   - *On their own:* they record their screen while thinking aloud (QuickTime, Loom or the Windows Game Bar all work) and send the recording with the form.
5. **Collect the form:** a GitHub issue, or the text pasted into an email reply.
6. **Hand over the notes.** Paste your observer sheet, the form and any recording link into the project thread, or drop them in [`results/`](results/README.md). An assistant turns them into finding rows and fixes, and every finding gets an answer: fixed, already fixed, or kept as a known limit with the reason.

## Who counts as "cold"

- Has never seen this repository, the README GIFs, a Team DERPY post or any of its invented worlds (Pinwheel, Saltmarrow, Bluebonnet).
- Isn't part of the team and hasn't been briefed by anyone on it. A friend is fine; a friend you've talked to about DERPYBase isn't.
- Would plausibly use a tool like this: a spreadsheet, a dashboard, a campaign, a dataset.
- Ideally the three use different computers (Mac, Windows, Linux) and different AI assistants.

## The rules for the host

- **Don't explain, demo or apologise** before or during the tasks. "There's no wrong answer, we're testing the project, not you" is the only framing.
- **Ask, don't answer.** When they ask what something means: "What do you think it means?" When they go quiet: "What are you looking for right now?"
- **Let them fail for two minutes** before any rescue, and log every rescue (levels on the [observer sheet](observer-sheet.md#rescue-levels)).
- **Stop at 45 minutes**, finished or not. Where they stopped is data.
- **Thank them properly.** A coffee or a small gift card is the norm for a session like this. Credit in the repository only if they want it.

## What counts as a good result

Not "they liked it". A good run produces specific lines that cost real people real minutes. We're after:
- the **5-minute answer**: can they say what it is and who it's for, in their own words?
- **time to first success**: something they could see or run, on their machine, without help;
- the **quit point**: where they would have closed the tab if we weren't watching;
- **words that failed**: jargon they had to ask about, or guessed wrong.

## Already done: AI stand-ins

Before asking real people, five fresh-context AI agents played a BI analyst, two tabletop game masters, a skeptical developer and three landing-page readers, and went through the same paths. What they hit, and what was fixed, is in [`results/2026-12-03-ai-stand-ins.md`](results/2026-12-03-ai-stand-ins.md). They aren't a substitute: they read faster than people, never get bored the same way, and already know what a semantic layer is. They're there so that real people spend their 45 minutes on the breaks we couldn't predict.
