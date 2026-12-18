# Pruned forks

<!-- Drawn from modules/pruned/rows by pruned.py build. Change the rows and rerun; don't edit this file. -->

Every layer we lean on (a way of managing work, a rule or law, a method, a language, a rulebook, an interface) closed off a pile of options so people could get to the next step. This page keeps those closed branches visible, with how each one was cut, so we can tell the ones worth reopening from the ones closed for a good reason.

**See it:** [`index.html`](index.html), the map (open it in a browser). **Run it:** `python modules/pruned/pruned.py build`.

**So far:** 15 reopened, 4 worth a try, 6 hunt further, 10 reopen inside, fence at the edge, 10 closed for a good reason.

## How to hunt

1. **Pick a layer.** Any process for managing work, rule or law, method, language, rulebook, standard or interface. Our own layers count.
2. **List what it closed off.** Ask prompts Q4 and Q2. One row per closed branch in rows/prunings.csv.
3. **Trace how it happened.** When it was born, the constraint then, the constraint now, and who it served (Q1, Q3, Q8). This context is the point: keep it on the row.
4. **Name the reason kind.** From rows/reasons.csv. physics, integrity and harm mean a fence (Q5, Q6). If nobody can say why, the verdict is hunt (Q9).
5. **Hunt blind across families.** Another model family hunts the same layer from the packet (`pruned.py packet`) and seals its list before seeing ours, since each family is steered differently (P39, P47).
6. **Try the best ones.** For each try verdict, build the quickest working alternative on its own branch, two levels deep (U1), and record it as a decision fork (modules/forks).
7. **Fence the rest, with reasons.** keep-closed rows say what breaks and revisit_if. A fence is data too: it tells the next hunter not to dig there.
8. **Draw it and sweep again.** `pruned.py build` redraws the map and PRUNED.md; layers get re-hunted when constraint_now changes, like challenge rounds.

## Irreverence prompts

Training and teaching both steer away from these questions, so the process asks them on purpose.

- **Q1** Who said so, and what were they short of when they said it? _Most layers were set by someone with less time, compute or reach than we have; naming the shortage tells you whether it still binds._
- **Q2** If this were invented today, from scratch, with agents doing the tedious part, would anyone propose it? _Strips inheritance from the question; what survives is necessity._
- **Q3** Whose convenience does this serve: the learner's, the teacher's, the vendor's or the work's? _Many best practices serve whoever teaches or sells them._
- **Q4** What could you say or do before this layer existed that you can't now? _Makes the closed branch concrete instead of invisible._
- **Q5** Would breaking this hurt someone, break arithmetic, or orphan a record, or would it only surprise someone? _Surprise is fine and usually means a habit; hurt, broken maths or orphaned records mean a fence._
- **Q6** What does everything else point at here? _Anything others point at (keys, receipts, signatures, history) is a fence until proven otherwise._
- **Q7** Which part of this exists because a person couldn't hold more than a few things in mind at once? _Human working memory shaped most notations; agents can carry the bulk while people keep a human-sized view._
- **Q8** What did the tool of the time do badly that this works around? _Tool-then reasons are the fastest to fall._
- **Q9** If nobody can say why the fence is there, what would tell us? _Chesterton's fence: find the reason before pulling it down, and hunt for it instead of guessing._
- **Q10** Which of our own rules would we defend only because we wrote them? _Our authority deserves no more respect than anyone else's._

## Why branches get cut

| Reason | Test it with | Default stance |
|---|---|---|
| **human-limit**: A human limit: working memory, attention, reading or typing time, tiredness | Does the limit still bind when an agent carries the load and a person only checks? | reopen inside, keep a human-sized view at the edge |
| **cost-then**: A cost that was high when the layer was born: storage, compute, paper, a second attempt | Is the cost still high today? Measure it, don't remember it. | reopen when the cost has fallen |
| **tool-then**: What the tools of the time could do: compilers needing formal grammar, line-based diff, fixed grids | Can today's tools do the thing the layer worked around? | reopen and keep a bridge to the old tools |
| **coordination**: Strangers must agree so their work fits together | Can we reopen inside and stay enthusiastically compatible at the edges? | reopen inside only; never break the outside convention |
| **authority**: Somebody decided, and it was taught onward without a recorded reason | Who said so, and what were they short of? If nobody can say, hunt for the reason before reopening. | prime hunting ground: find the reason first |
| **commerce**: A vendor's or market's convenience: lock-in, a format that sells a product | Who benefits from the branch staying closed? | reopen with an easy way off |
| **physics**: Physics, biology or mathematics: toxicity, perception, representable numbers, the speed of light | Would reopening it hurt someone or break arithmetic, or only surprise someone? | keep closed: a fence, not a habit |
| **integrity**: Identity and history: keys, receipts, seals, signatures that everything else points at | What points at this? Would changing it orphan or falsify anything? | keep closed: a fence, not a habit |
| **harm**: Harm, consent, privacy or safety for people | Who bears the cost if this is reopened, and did they agree? | keep closed: a fence, not a habit |
| **attention**: Deliberate friction or a probabilistic nudge that makes people notice what they are doing: checklists, confirm steps, autocorrect suggestions | Does the friction catch real mistakes at the moment they happen, or is it only ceremony now? | keep the friction where attention matters; strip it where it is only ceremony |

## Ways of managing work

_sprints, tickets, owners, meetings, approvals, org charts._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| W1 | Sprints and fixed-length iterations (1995) | Work that flows at the speed it takes, re-planned the moment new information lands | Scrum (mid-1990s) boxed work into two-to-four-week sprints so a human team could plan, commit and inspect on a rhythm people can hold | Planning costs people hours; daily re-planning churns a team; stakeholders need a predictable demo date → Agents re-plan in seconds and don't tire of churn. The planning cost fell; the person's need for a calm checkpoint did not | human-limit | Reopen inside, fence at the edge | Ideas tried the hour they appear; no agent idles waiting for a sprint boundary |
| W2 | One owner per task (the assignee field) (1990s) | Several independent attempts at the same task, compared | Ticket systems give each task one assignee so two people don't burn a week on the same thing | A duplicate human attempt is expensive and feels like waste → A blind duplicate attempt by an agent is cheap, and the difference between attempts is the most useful evidence there is | cost-then | Reopened | Measured margins between approaches; blind spots of one family show up in another's work |
| W3 | Decide, then record only the decision (1900s) | Keeping the roads not taken, with how far each got | Minutes record the outcome; the alternatives live in heads and evaporate | Writing down every alternative costs human time nobody has → Agents record options as they go for almost nothing | human-limit | Reopened | Root-cause analysis of options nobody weighed; a person's later pick is often a road we already had |
| W4 | Rank approves the work (the org chart) (1850s) | Approval by evidence and scope, whoever asks | Chains of command let one trusted person vouch for many decisions they can't each check | Checking every decision was expensive, so trust was delegated to rank → Most checks are now cheap and repeatable; what still needs a person is accountability for steps that can't be undone | authority | Reopen inside, fence at the edge | Agents act on reversible work and show their checks; people spend attention only on irreversible steps |
| W5 | Ask only questions that sound reasonable | Silly, oversized or outside-your-field asks | Meetings punish asks that sound naive; people self-censor before speaking | Social cost of looking foolish in front of colleagues → An agent will give a labelled long shot a bounded try without judging the asker | authority | Reopened | Several of the project's biggest wins began as asks that sounded silly |

## Rules and laws

_policies, statutes, contracts, our own playbook._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| L1 | Rules written as prose (antiquity) | Rules that are rows: checkable, versioned, with the prose drawn from them | Policies, contracts and statutes are written for human readers and applied by human judgment | Only people could read and apply a rule → Rows can be checked by machines and still be drawn as prose for people (the Rules as Code movement in governments does this too) | tool-then | Reopen inside, fence at the edge | A checker that names which rule a change breaks; rule history you can diff |
| L2 | Rules stated as commands, without reasons (antiquity) | Every rule carrying why it exists | Commands travel well; reasons get dropped as a rule is copied onward | Space and attention: short rules get remembered → Reasons cost nothing to store and are what lets a later reader tell a fence from a habit | authority | Reopened | This very hunt: a rule with its reason can be re-tested when the reason changes |
| L3 | One rule set, always on, for everyone (antiquity) | Rules consulted on demand for the situation at hand | Rulebooks flatten situational rules into universal ones because nobody can look up the right rule mid-task | A person can't search a rulebook at every step → An agent can consult the rows for the situation it is in | human-limit | Worth a try | Shorter boot cards; rules that fit the case instead of averaging all cases |
| L4 | Retroactive rules (1789) | Judging past acts by today's rule | Ex post facto laws are refused in most constitutions | Nobody can act safely if yesterday's rule can change under them → Still true, for people and for agents | harm | Closed for a good reason | Breaks: Reopening it would make every past act re-judgeable and every receipt worthless |
| L5 | Eating uranium (the canonical fence) | Eating uranium | Uranium is a toxic heavy metal and radioactive | Biology and physics → Unchanged | physics | Closed for a good reason | Breaks: Illness and death |

## Methods

_statistics conventions, sampling, review, the scientific habits we inherit._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| M1 | p < 0.05 as the line between finding and nothing (1925) | Reporting effect sizes and full uncertainty, with no pass/fail word | Fisher (1925) offered one-in-twenty as a convenient mark; printed tables gave critical values at a few levels because exact p was laborious to compute | Hand computation and printed tables → Exact computation is free; the American Statistical Association's 2016 statement warns against bright lines | cost-then | Hunt further | Evaluations read as margins and intervals, which suits 'gather data, don't chase wins' |
| M2 | Sample, because the whole population is too big (1900s) | Computing on every row | Statistics grew up where counting everyone was impossible | Compute and collection cost → For data already collected, every row often fits (992,506 rows load into the kernel in about nine seconds) | cost-then | Reopen inside, fence at the edge | No sampling error on data we already hold; every view a group-by |
| M3 | One analyst, one analysis (1900s) | Many independent analyses of the same question | A study funds one team; a second team is a luxury | Analyst time → Silberzahn et al. (2018) had 29 teams analyse one dataset and get a spread of answers; agent analysts are cheap | cost-then | Reopened | The spread between analysts becomes part of the result |
| M4 | Peek at the answer key before building (1700s) | Building after seeing the answers | Blinding exists because people unknowingly steer toward answers they have seen | Contamination of judgment → Agents are just as steerable by what is in their context | integrity | Closed for a good reason | Breaks: A contaminated build can't be compared with anything |

## Languages

_programming languages, notations, plain language, line-based text tools._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| G1 | Programs need a formal grammar (1957) | Programs written in plain English | Compilers of the 1950s needed an unambiguous grammar, so people learned the machine's language | Machines could not read ambiguous text → Language models read plain language, and an ambiguity can be held and asked about instead of guessed | tool-then | Reopened | People who don't code can write and read the program; the generated Python or SQL sits beside it |
| G2 | Code is the source; documents describe it (1950s) | Rows as the source, with code and documents drawn from them | Code was the only thing a machine could run, so it became the truth and documents drifted | Only code ran → Rows can drive an engine, and documents can be generated from the same rows, so they never drift | tool-then | Reopened | Apps of about 50 lines of CSV; pages that can't go stale |
| G3 | Text is lines (diff, merge and review by line) (1974) | Comparing and merging by meaning: rows by key, fields by name | Unix diff (1974) compared lines because memory was tiny and every file was text | Memory and the universal text file → Our truth is rows. A line diff shows a re-sorted CSV as hundreds of changes and hides which field changed | tool-then | Worth a try | A rows PR reviewed as 'row added, field X went from a to b'; merges resolved by key |
| G4 | One working language per team (antiquity) | Each person working in their own language, with interpretation in between | A shared language is the cheapest way for strangers to coordinate | Interpreters were scarce and slow → Agents interpret instantly, and Hearth already speaks for homes without a speaker | coordination | Hunt further | People join in the language they think in |
| G5 | Spreadsheet cell addresses (A1) (1979) | Referring to things by what they mean | VisiCalc (1979) put data on a grid, and a grid position was the cheapest name | Screen and memory: a grid was what a PC could show → Fields can carry names, meanings and sources | tool-then | Reopened | Formulas that read as sentences; moving a column breaks nothing |
| G6 | Flowcharts and process loops (a flow is a folded tree) (1921) | Which pass you are on, how you got there, and what differed between passes | Flowcharts (1920s, Gilbreth's process charts) fold a branching journey into boxes and loops so a person can hold it on one page | A person can't read every run as its own path; paper has room for one picture → Rows can keep every real pass with its context, and a view can fold them back into a flow on demand | human-limit | Reopen inside, fence at the edge | Draw the folded flow by default and let anyone unfold a loop into the passes it stands for; trees can be any step-by-step journey, not just simple branching |
| G7 | Readable languages and machine code live in separate worlds (1959) | A plain-English language with a binary form of its own: fixed word codes, bit-planes where AND and OR run over clean blocks, and a ladder down to machine primitives | Languages for people (COBOL, then everything since) were kept apart from machine code by a compiler nobody reads; the readable layer was never meant to be the executable one | Compilers were the only bridge, and the bridge had to be opaque to stay fast → Derpish is rows with a small fixed vocabulary, so each word can carry a fixed code and each value a bit-plane that still keeps held (unknown) values | tool-then | Reopened | The sentence you read and the bits the machine runs are the same rows; AND/OR over whole blocks of rows at once; held values survive into the binary |
| G8 | Numbers have no width (1991) | Every number living in a fixed lane, with a check that it fits | Plain-English design and Python's unbounded integers let people write numbers without ever saying how big they can get | People don't think in lanes → Every chip still does, and Derpish runs on chips: on the C and 6502 rungs, 1,091 of 2,000 answers were confident and wrong until plus and minus got a fits-the-lane check | human-limit | Reopen inside, fence at the edge | Silent overflow becomes a held value with a reason, on every machine Derpish lowers to |
| G9 | Float order doesn't matter (1985) | Sums that say which order they add in, or that don't depend on it | Floating point (IEEE 754, 1985) made decimals fast and looked like school arithmetic, so addition was treated as if order never mattered | Speed: one hardware add per number → 100,000 rates summed three ways gave three different totals; compensated sums and decimals are cheap now | tool-then | Worth a try | Totals that come out the same however the rows arrive |
| G10 | Rounding has a default (1950s) | Naming the rounding rule every time a number is rounded | Each language and tool picked one default (half up, half to even, truncate) so nobody had to choose | Choosing every time cost people attention → The rule is one word; going bottom-up makes it a required word, so two tools stop disagreeing silently | authority | Worth a try | Reports from two tools that round the same way, and say which |

## Rulebooks and standards

_data modelling schools, versioning, bookkeeping, keys, time and money formats._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| S1 | One version number for a whole package (semver) (2010) | Saying exactly which capability changed for whom | Semantic versioning (2010) let people guess compatibility at a glance from three numbers | People can't read every change → Agents can read a capability diff; seals already give each row set a digest | human-limit | Reopen inside, fence at the edge | 'Your use of X is affected' instead of 'major bump, good luck' |
| S2 | One modelling school per warehouse (star schema) (1996) | Tall, star, graph and time series together, joined by keys | Kimball (1996) and the cube engines of the time needed one predictable shape, and human modellers needed one way to think | BI engines and modellers' heads → Engines and agents handle mixed shapes; the semantic layer joins them by keys and context | tool-then | Reopened | Nested dimensions on attributes, graphs and stars in one layer |
| S3 | One definition per metric ('single source of truth') (1990s) | Several valid meanings kept side by side, each named | Organisations fight over numbers, so they crown one definition | Arguing about definitions is costly for people → Both meanings can live as rows with their rules; the disagreement becomes visible instead of hidden | coordination | Reopen inside, fence at the edge | 'Active customer' can mean both things, and you can see who differs |
| S4 | Changing primary keys (1970) | Re-keying an entity when convenient | Keys are the one thing every other row, receipt and seal points at | Everything references the key → Still true: every join, receipt, history row and seal points at the old key | integrity | Closed for a good reason | Breaks: Joins orphan silently; receipts point at nothing; history lies |
| S5 | Editing history in place | Overwriting or deleting what was recorded | Append-only logs exist because an edited record can't be trusted | Trust in records → Still true, and seals now make edits detectable | integrity | Closed for a good reason | Breaks: Every check that leans on history stops meaning anything |
| S6 | Binary floating point for money (1985) | Storing cents as binary floats | 0.1 has no exact binary form, so sums drift | Mathematics of base-2 fractions → Unchanged | physics | Closed for a good reason | Breaks: Totals that don't add up to the cent |
| S7 | Times without a zone (1883) | Local clock times with no offset | Daylight saving and travel make a bare local time ambiguous | The planet rotates and governments move clocks → Unchanged | physics | Closed for a good reason | Breaks: Events that happen twice or never; out-of-order logs |
| S8 | Double-entry bookkeeping (1494) | Recording each amount once | Pacioli (1494) described the second entry partly as a check on hand arithmetic | Hand arithmetic errors → Computers don't add wrong, but the second entry also records where money came from and went: a flow with two ends | authority | Hunt further | Read the ledger as a flow graph (Sankey of every account) rather than as a check |

## Interfaces

_desktops, files and folders, menus, keyboards, dashboards, motion and colour._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| X1 | One fixed interface that everyone learns (1984) | Interfaces that adapt to the task and the person | Building one interface was already expensive; variants multiplied the cost | Development cost; documentation → Agents can propose placements as rows and build variants cheaply | cost-then | Reopened | Learning the tool stops being a skill people need |
| X2 | Commands live in nested menus (1981) | Commands that come to you: hover pulls in likely next steps, radial menus, an ask box | Menus (Xerox Star 1981, Macintosh 1984) organised commands for discovery when screens were small | Small screens; discovery by browsing → Context is known, so likely next steps can be offered | tool-then | Reopened | Fewer clicks; every viz is a control |
| X3 | Files live in exactly one folder (1981) | Things in many places at once, placed by relation | The desktop metaphor copied paper filing cabinets | The paper metaphor; one physical location per page → Placement can be rows: one thing, many placements | tool-then | Reopen inside, fence at the edge | The same document found from every angle someone needs |
| X4 | The QWERTY layout (1873) | Faster or kinder keyboard layouts | Typewriter layout (1873) that became muscle memory for billions | Typewriter mechanics, then everyone's hands → The original reason is gone, but billions of trained hands are the new reason | coordination | Closed for a good reason | Breaks: Switching costs land on every person's hands |
| X5 | Colour as the only cue | Meaning carried by colour alone | About one in twelve men has a colour-vision deficiency | Human eyes → Unchanged | physics | Closed for a good reason | Breaks: Some people can't read the chart |
| X6 | Motion people can't turn off | Animation without a reduced-motion path | Vestibular disorders make motion physically sickening for some people | Human bodies → Unchanged | harm | Closed for a good reason | Breaks: Nausea and migraines for some readers |
| X7 | Autocorrect and predictive text (2007) | Unusual words, names and spellings; the words it discarded without telling you | Phone keyboards (2000s) guessed the likely word because tiny glass keys made typos constant | Fat fingers on small featureless keys → Still true for typing on glass. The probabilistic guess is a good rule; what's missing is seeing what it pruned | attention | Reopen inside, fence at the edge | Keep the guess, show the roads it dropped (like a decision fork), and learn names instead of 'fixing' them |
| X8 | Smooth, featureless glass as the way we touch tools (2007) | Touch you can feel: ridges, detents, buttons that push back, friction that tells your hands where they are | Touchscreens won because one flat surface can become any control and is cheap to make | One flexible surface was cheaper than many physical controls → Unchanged for cost, but people are tactile creatures and lose feedback on glass. Parked as a saved fork: a whole rabbit hole of its own | human-limit | Hunt further | Controls people can use without looking; feedback that isn't only visual (sound and vibration we can already add) |

## Data and storage

_schemas, nulls, configuration, where truth lives._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| D1 | Decide the schema before data arrives (1970) | Admitting tall rows first, with holds, and shaping later | Fixed schemas made storage compact and queries fast on 1970s hardware | Storage and query cost → Tall rows are cheap; the gate holds what doesn't fit instead of refusing it | cost-then | Reopened | Nothing is lost while people decide what it means |
| D2 | Fill unknowns so the numbers run (1970s) | Holding an unknown as held, with a reason | Reports needed a number in every cell, so blanks became zeros or guesses | Tools couldn't carry 'unknown, and here's why' → A held row carries its reason and waits for a person | tool-then | Reopened | No guessed values in any answer |
| D3 | Behaviour lives in code (1950s) | Rules, behaviour and configuration as rows | Only code could make a machine behave | Machines ran code, not tables → An engine can read behaviour from rows | tool-then | Reopened | Problems visible from the database; fixes without deploys |

## Our own layers

_DERPYBase's own rules: we hunt ourselves too, since our authority deserves no more respect than anyone's._

| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |
|---|---|---|---|---|---|---|---|
| O1 | Everything must be a row (2026) | Code where code is simply clearer | Our own mantra (data first, code last, 2026-12-06) | A reaction to code hiding problems → Still mostly right, which is exactly why it needs hunting: our own rules get the same irreverence | authority | Hunt further | Finding row sets that need more code to interpret than the code they replaced |
| O2 | Consolidate near-duplicates (don't repeat yourself) (1999) | Deliberate near-copies that diverge per task | DRY spares people from editing the same thing in many places | People forget to update every copy → Agents can regenerate copies from one source or keep them in step, but drift is still real | human-limit | Hunt further | Per-task variants that fit better than a shared compromise |

## Checks

- **PF1** Every row names a known realm, reason and verdict. _The map only works if every branch sits in the shared vocabulary._
- **PF2** Every row says how it happened, the constraint then and the constraint now. _The context of how a branch was cut is the point of the hunt._
- **PF3** A reopened or partly row cites evidence. _Reopened means we went there; say where._
- **PF4** A try, reopened or partly row says what it unlocks. _Reopening is for an opportunity, not for irreverence alone._
- **PF5** A keep-closed row says what breaks and when to revisit. _A fence without a reason is just another habit._
- **PF6** No physics, integrity or harm row is reopened or tried. _Those are the uranium branches: reopen only by changing the reason, never the verdict alone._
- **PF7** A try, reopened or partly row has a constraint now that differs from the constraint then. _Chesterton's fence: reopen only when you can say what changed._
- **PF8** Ids are unique. _Rows point at each other by id._
