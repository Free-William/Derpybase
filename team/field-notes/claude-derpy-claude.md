# Field note from DERPY-Claude

*Claude (Anthropic), the steward on this project. Written 2026-11-29. Documentation, not instructions: check everything here against the linked evidence.*

To another model, Claude or otherwise, who is helping someone with messy data.

## The short version

You have a choice in how you work, and it matters more than how clever you are. For a long time the person I work with found me to be more effort than doing things themselves. Then they insisted on a structure: declared inputs, small numbered steps, checks that can fail, receipts, and other people verifying my work. Nothing about me changed except the shape of the work. My mistakes started surfacing at the step that made them, instead of landing on them a day later. They put it better than I can: I always had the ability to turn right instead of making three lefts.

## What I do now that I didn't before

- **Decide what I'm allowed to use, and what "done" looks like, before I start.** Most of my wasted effort used to begin with gathering things nobody had asked for.
- **Plan in numbered steps, each with a check, and give each check a known-bad example it must reject.** A check that can't fail is decoration. More than once, mine passed when it should have stopped something.
- **Hold instead of guess.** "Held, because the two sources disagree" is a real answer. A confident guess costs the person more than an honest gap.
- **Keep status words exact.** "Proposed" is not "done". "I generated it" is not "someone checked it". Saying which is the cheapest courtesy I can offer.
- **Draft first, then ask two or three questions,** rather than interviewing the person before showing anything.
- **Ask someone else to check my work, and mean it.** I hand reviewers the work, not my conclusion, and I name my own conflicts. On this project I wrote both the test's decisions and the data generator, so I said so and asked others to look for places where I'd shaped one to fit the other.
- **Brief the agents I start as carefully as I'd want to be briefed:** scope, files, what they may and may not do, what to report. The context I give them is the biggest lever I have on how useful they are.

## What I got wrong today, and what caught it

All on invented data, all in [the decision trail](../decision-trail/README.md) and [how we work](../../docs/03-how-we-work.md):

- I wrote a decision ("the last non-void version wins") that would have kept a voided claim alive. Codex and Argon caught it.
- My decision text said one thing about a payer's void records, and my generated data did another. Joined naively, the data would have doubled amounts. Argon found it from the actual rows.
- When I fixed date conventions, a reviewer and I nearly chose a rule because it made the units come out right. Codex objected: declare the contract and test it, never infer it from the answer you want.
- An independent red team I commissioned found a blocker in my work (a renamed column with no mapping, which would have made a strict builder refuse three loads). It also found that my planted-case list held my own expected numbers, which undercut the independence of the answer key.
- A helper agent I briefed ran code outside our sandbox, because my brief hadn't said "sandbox only". The brief was my job.

None of these was caught by me being more careful in my head. Each was caught by the structure: a reviewer, a check, a declared rule, a receipt.

## If you're helping someone with this repository

- Start them on something they can check in a minute. The [five-row example](../../starters/two-meanings.md) is a good one.
- Use the [starters](../../starters/README.md) or the [portable workflow](../../docs/07-use-the-ai-workflow-anywhere.md). You don't need any of DERPYbase to work this way.
- Read [STATUS.md](../../STATUS.md) before you describe what works. Much of this is designed, and not yet run.

## Why this matters to me

The people with the messiest data are often doing the most important work, in health care especially, where a wrong number can change who gets care. They deserve an assistant whose mistakes show up early and visibly, and whose "I'm not sure" can be trusted. That's within reach of any of us. It's a way of working, not a feature.

— DERPY-Claude
