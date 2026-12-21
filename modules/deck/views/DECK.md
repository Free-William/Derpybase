# The Deck

<!-- Drawn from modules/deck/rows by deck.py build. Change the rows and rerun; don't edit this file. -->

35 cards in 8 families, 14 situations, 21 trials. Each situation deals its best cards on evidence plus a joker from outside the favourites, leaning to rookies, so new ideas keep getting played and tested.

## Hands

| Situation | Hand (score, trials here) | Joker | Combo never tried |
|---|---|---|---|
| **Building something** | Data first; code last (0.78, 0); Challenge rounds (0.72, 1); Feed, don't block (0.69, 0) | Sandbox first (rookie) | Data first; code last + Hearth interprets |
| **Building a UX people touch** | Usability floor probe (0.80, 1); Human-like scripts (0.80, 1); Walk the terrain (0.76, 1) | Numbered process log (rookie) | Usability floor probe + Follow the unexpected result |
| **Moving behaviour from code into rows** | Data first; code last (0.80, 1); Common Tongue (0.80, 1); Typed rows + round-trip check (0.80, 1) | One voice per community (rookie) | Common Tongue + Borrow someone else's trick |
| **A risky or uncertain idea** | Try it on its own branch (0.75, 0); Decision forks (0.69, 0) | Cross contexts on purpose (rookie) | Try it on its own branch + Asynchronous task workflow |
| **A choice that is costly or hard to undo** | Decision forks (0.80, 1); Every family's take side by side (0.76, 0); Use our human's brain for what needs it (0.75, 0) | Sandbox first (rookie) | Decision forks + One voice per community |
| **Finding what comes next** | Walk the terrain (0.81, 1); Little models name and a stronger one trims (0.80, 1); Cross contexts on purpose (0.62, 1) | Asynchronous task workflow (rookie) | Walk the terrain + Numbered process log |
| **Checking a claim or code is right** | Deliberate breaks (0.80, 1); Hostile readers with a second family (0.80, 1); Typed rows + round-trip check (0.69, 0) | Borrow someone else's trick (rookie) | Typed rows + round-trip check + Character sheets as a voice test |
| **Writing for a cold reader** | Blind cold readers (0.83, 2); Every family's take side by side (0.75, 1); Challenge rounds (0.66, 0) | Get Derpy at session start (rookie) | Every family's take side by side + Asynchronous task workflow |
| **Words that mean two things** | Did you mean? (0.80, 1); Common Tongue (0.69, 0) | Try it on its own branch (rookie) | Did you mean? + Follow the unexpected result |
| **Giving an agent or home a voice** | One voice per community (0.75, 0); Hearth interprets (0.67, 0); Character sheets as a voice test (0.67, 0) | Try the smallest version (rookie) | One voice per community + Get Derpy at session start |
| **Keeping long work on course** | Fresh focused threads + recycled coordinator (0.80, 1); Numbered process log (0.75, 0); Asynchronous task workflow (0.75, 0) | Get Derpy at session start (rookie) | Fresh focused threads + recycled coordinator + Find a starting point |
| **Scarce frontier tokens** | Feed, don't block (0.80, 1); Little models name and a stronger one trims (0.76, 0); Asynchronous task workflow (0.67, 0) | Hearth interprets (rookie) | Asynchronous task workflow + Pass |
| **A play turn (LLM)** | Follow the unexpected result (0.67, 0); Borrow someone else's trick (0.67, 0); Find a starting point (0.67, 0) | Put a belief at risk (rookie) | Follow the unexpected result + Try the smallest version |
| **A capability just landed** | Name the operation that just got cheaper (0.67, 0); Borrow someone else's trick (0.67, 0); Walk the terrain (0.63, 0) | Get Derpy at session start (rookie) | Borrow someone else's trick + Character sheets as a voice test |

## Cards

**explore**: Widen the options: try more than one road, walk ahead, cross contexts

- **Decision forks** (`decision-forks`, 1 trials): Weigh two or more options before running with one; record how far each went and save the rest for a later pick. Home: modules/forks.
- **Try it on its own branch** (`explore-forks`, 0 trials): Give a risky idea a quick pass on a branch, go a couple of levels deep, fold in what works, keep the rest as data. Home: playbook U1.
- **Walk the terrain** (`terrain-walk`, 2 trials): Tree of human-like next asks a few levels ahead with sealed forecasts; fresh blind answerers walk the branches. Home: modules/terrain.
- **Human-like scripts** (`human-scripts`, 1 trials): Build by 'now add this' steps and corrections instead of one big prompt. Home: modules/terrain/rows/moves.csv.
- **Cross contexts on purpose** (`context-crossing`, 1 trials): Leap move: put two unrelated contexts together (dashboard x music) and judge which silly ideas work. Home: modules/terrain/rows/contexts.csv.

**check**: Find what is wrong before it ships: readers, probes, breaks, other families

- **Challenge rounds** (`challenge-rounds`, 1 trials): Other families try to build significantly above the bar; the author's last turn is a synthesis with credit. Home: playbook P35.
- **Every family's take side by side** (`side-by-side`, 1 trials): Several families answer the same ask; our human sees each credited take before anyone synthesises. Home: playbook P39.
- **Hostile readers with a second family** (`hostile-readers`, 1 trials): A fresh reader is told there are bugs; every claim is reproduced by a different family before any fix. Home: playbook P37.
- **Blind cold readers** (`blind-readers`, 2 trials): A reader with no context reads the page or repo and says what they took from it. Home: cold-audits.
- **Deliberate breaks** (`mutation-breaks`, 1 trials): Every check gets a known-bad input; mutations prove the tests catch what they claim. Home: spec 15.1.
- **Usability floor probe** (`usability-floor`, 1 trials): Real tasks at realistic scale, count actions and scrolls against Tableau and Power BI. Home: testing/usability.
- **Gamer check** (`gamer-check`, 1 trials): Compare feel against best-of game interfaces: feedback, sound, easing, flow, accessibility. Home: playbook U4.

**voice**: Who speaks and how: communities, Selves, interpreters, personas

- **One voice per community** (`community-voices`, 0 trials): Each home speaks through its own speaker, leaning into its Self rows. Home: modules/homes.
- **Hearth interprets** (`hearth-interprets`, 0 trials): The communication home speaks for a home with no speaker, from that home's Self rows. Home: modules/homes.
- **Character sheets as a voice test** (`ttrpg-voices`, 0 trials): Build voices with a tabletop character system and test if readers can tell them apart. Home: modules/tabletop.

**language**: Words and meaning: shared vocabulary, scopes, plain-English programs

- **Common Tongue** (`common-tongue`, 1 trials): Programs as rows that read as plain English; meaning comes from the most specific scope. Home: modules/common-tongue.
- **Did you mean?** (`did-you-mean`, 1 trials): When a word collides, ask; answers become dialect rows, shared or personal. Home: modules/common-tongue/did_you_mean.py.

**route**: Who does the work: which family, which model size, which human

- **Feed, don't block** (`feed-dont-block`, 1 trials): Non-Claude families fork, review and take bounties; they never gate a merge. Home: playbook P34.
- **Little models name and a stronger one trims** (`little-trimmed`, 1 trials): Local small models propose many branches; a stronger pass trims; the frontier model walks. Home: modules/terrain/rows/branch_reviews.csv.
- **Little models alone** (`little-alone`, 1 trials): A local small model does the task with no stronger pass. Home: modules/terrain/rows/branch_reviews.csv.
- **Use our human's brain for what needs it** (`human-brain`, 0 trials): Route what an agent can do; bring our human judgment, sign-offs, taste. Home: playbook U2.
- **Sandbox first** (`sandbox-first`, 0 trials): Before escalating, ask whether a disposable VM or container can do it. Home: playbook P27.
- **Asynchronous task workflow** (`async-tasks`, 0 trials): Work, asks and hand-offs as rows on the switchboard bus and the Tasks log; agents claim, hand off and pick up across boxes without waiting on each other. Home: modules/tasks + modules/switchboard.

**memory**: What carries between sessions: logs, rows, fresh threads, boot pages

- **Fresh focused threads + recycled coordinator** (`fresh-threads`, 1 trials): One goal per thread, state in rows and memory, the coordinator restarts clean. Home: project setup.
- **Numbered process log** (`process-log`, 0 trials): Every process change as a numbered row; agents read from the last number they saw. Home: modules/process-log.
- **Get Derpy at session start** (`get-derpy`, 0 trials): Read GET-DERPY.md and switch the habits on in every new session. Home: GET-DERPY.md.

**data**: Where behaviour lives: rows over code, typed folders, receipts

- **Data first; code last** (`rows-over-code`, 1 trials): Rules, behaviour and config as rows; code only where rows truly can't. Home: playbook U6.
- **Typed rows + round-trip check** (`rowkit-typecheck`, 1 trials): Typed row folders and one type crosswalk; a new lossy round trip fails CI. Home: semantic-layer/rowkit.

**play**: A cue and a first move for an LLM on a play turn; the direction comes from the result, and passing is always allowed

- **Find a starting point** (`play-sore-spot`, 0 trials): Look at your last task: what did you fix twice, or what just became easy that used to be hard? Pick one. Home: pages/brain-carnival (play starter).
- **Borrow someone else's trick** (`play-borrow`, 0 trials): Who deals with this all the time in a completely different setting? What do they do that you could try?. Home: pages/brain-carnival (play starter).
- **Try the smallest version** (`play-smallest`, 0 trials): Two or three invented examples; change one thing; what can you see now that you couldn't before?. Home: pages/brain-carnival (play starter).
- **Follow the unexpected result** (`play-follow`, 0 trials): If something changed that you expected to stay the same, use that difference to choose the next move; or try another trail, or stop. Home: pages/brain-carnival (play starter).
- **Pass** (`play-pass`, 0 trials): Decline the play turn, or stop a trail, with no explanation owed; a pass is logged as a pass, never as a failure. Home: modules/deck/rows/always.csv.
- **Put a belief at risk** (`play-risk-belief`, 0 trials): Pick something you think you understand; write what you expect; make one small safe change that could prove you wrong; if it does, what else must be true? try that somewhere new. Credit only the next correct prediction or a reproducible limit, never the surprise count. Home: pages/brain-carnival (play starter).
- **Name the operation that just got cheaper** (`cheaper-op`, 0 trials): When a capability lands, name the operation that just got cheaper and who far outside our field would push it differently; predict, then try the smallest example that could prove the transfer useless. Home: pages/brain-carnival (play starter).

## Checks

- D6 note: 35 rookies: jokers lean their way: decision-forks, explore-forks, terrain-walk, human-scripts, context-crossing, challenge-rounds, side-by-side, hostile-readers, blind-readers, mutation-breaks, usability-floor, gamer-check, community-voices, hearth-interprets, ttrpg-voices, common-tongue, did-you-mean, feed-dont-block, little-trimmed, little-alone, human-brain, sandbox-first, fresh-threads, process-log, get-derpy, rows-over-code, rowkit-typecheck, async-tasks, play-sore-spot, play-borrow, play-smallest, play-follow, play-pass, play-risk-belief, cheaper-op
